"""The per-task checks of a bulk action (packet 087, BK-02, spec 065 section e, step 4).

The preview and the write use the same checks with the same inputs, so the preview shows the
refusal that the write gives. For each selected task, in request order:
- visibility: a task that the fresh actor cannot read now is `not_found`, as a missing one
- the action rule, which includes LIF-03 (AC-19): `denied`. A team change uses the rule of the
  single team write (AC-08, AC-17). A replacement uses the assignee add and remove rule
- destination eligibility: an added person who is not eligible on that task now is `invalid`
  (TK-03.P, AC-17).
- an archive (packet 161): the rule of the single task archive (AC-14, AC-17), then BK-01: a task
  that is not Done is `invalid`. A Done task that is already archived is a no-op item (DEC-58.3).
One failed item refuses the whole batch (BK-02). The answer names positions and classes only.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import user
from pm.common.problems import BULK_REJECTED_TYPE, ConflictError, bulk_problem
from pm.modules.tasks.bulk_schemas import (
    Archive,
    AssigneeReplacement,
    BulkItem,
    BulkResult,
    TeamChange,
)
from pm.modules.tasks.enums import DISPLAY_PREFIX, WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import TeamRef, UserRef
from pm.modules.tasks.service import assignees_of, card_statement
from pm.policy.actions import (
    Action,
    ProjectRecord,
    TaskRecord,
    TaskUpdateRecord,
    authorize,
)
from pm.policy.actor import Actor
from pm.policy.selectors import eligible_assignees

NOT_FOUND, DENIED, INVALID = "not_found", "denied", "invalid"
Body = AssigneeReplacement | TeamChange | Archive


@dataclass(frozen=True)
class Plan:
    """What the action does to one selected task. `added` is the person that a replacement adds
    (None: X is only removed). `changed` is False when the action leaves the task as it is."""

    position: int
    row: Any
    changed: bool
    team: TeamRef
    assignees: list[UserRef]
    added: uuid.UUID | None = None


async def read_rows(
    connection: AsyncConnection, actor: Actor, task_ids: list[uuid.UUID], *, lock: bool
) -> dict[uuid.UUID, Any]:
    """The selected tasks that the actor can read now, in ID order. `lock`: DEC-29.4 step 4, the
    task rows FOR NO KEY UPDATE in ID order (C, DEC-29.4), before any UPDATE."""
    statement = card_statement(actor).where(task.c.id.in_(task_ids)).order_by(task.c.id)
    if lock:
        statement = statement.with_for_update(of=task, key_share=True)
    return {row.id: row for row in (await connection.execute(statement)).all()}


async def _person(connection: AsyncConnection, user_id: uuid.UUID) -> UserRef | None:
    statement = select(user.c.id, user.c.name).where(user.c.id == user_id)
    row = (await connection.execute(statement)).one_or_none()
    return None if row is None else UserRef(id=row.id, name=row.name or "")


class _Eligibility:
    """Whether one person is an eligible assignee of a (project, team) scope, read once each."""

    def __init__(self, connection: AsyncConnection, user_id: uuid.UUID) -> None:
        self._connection, self._user_id = connection, user_id
        self._found: dict[tuple[uuid.UUID | None, uuid.UUID], bool] = {}

    async def __call__(self, project_id: uuid.UUID | None, team_id: uuid.UUID) -> bool:
        key = (project_id, team_id)
        if key not in self._found:
            statement = eligible_assignees(project_id, team_id).where(user.c.id == self._user_id)
            found = (await self._connection.execute(statement)).one_or_none()
            self._found[key] = found is not None
        return self._found[key]


def _record(row: Any, projects: Mapping[uuid.UUID, ProjectRecord]) -> TaskRecord:
    project = projects.get(row.project_id) if row.project_id is not None else None
    return TaskRecord(row.id, row.team_id, row.archived, project)


def _team_ref(row: Any) -> TeamRef:
    return TeamRef(id=row.team_id, name=row.team_name)


def _by_name(people: list[UserRef]) -> list[UserRef]:
    return sorted(people, key=lambda person: (person.name, str(person.id)))


def _team_plan(
    actor: Actor,
    body: TeamChange,
    destination: TeamRef,
    position: int,
    row: Any,
    record: TaskRecord,
    people: list[UserRef],
) -> tuple[Plan | None, str | None]:
    """AC-08, AC-17 and LIF-03: the rule of the single team write (`_task_update()`)."""
    new_team = body.team_id if row.team_id != body.team_id else None
    if not authorize(actor, Action.TASK_UPDATE, TaskUpdateRecord(record, new_team)):
        return None, DENIED
    team = destination if new_team is not None else _team_ref(row)
    return Plan(position, row, new_team is not None, team, people), None


def _archive_plan(
    actor: Actor, position: int, row: Any, record: TaskRecord, people: list[UserRef]
) -> tuple[Plan | None, str | None]:
    """AC-14, AC-17: the rule of the single task archive (packet 157). BK-01 (C): Done tasks only,
    so any other state is `invalid`. DEC-58.3: a task that is already archived does not change."""
    if not authorize(actor, Action.TASK_ARCHIVE, record):
        return None, DENIED
    if row.workflow_state != WorkflowState.DONE:
        return None, INVALID
    return Plan(position, row, not row.archived, _team_ref(row), people), None


async def _replacement_plan(
    actor: Actor,
    body: AssigneeReplacement,
    position: int,
    row: Any,
    record: TaskRecord,
    people: list[UserRef],
    added: UserRef | None,
    eligible: _Eligibility | None,
) -> tuple[Plan | None, str | None]:
    """AC-08 and LIF-03: the assignee add and remove rule. TK-03.P: the added person must be an
    eligible assignee of this task now. A task without X is left as it is."""
    adds = body.add_user_id is not None
    if not authorize(actor, Action.TASK_UNASSIGN, record) or (
        adds and not authorize(actor, Action.TASK_ASSIGN, record)
    ):
        return None, DENIED
    current = {person.id for person in people}
    if body.remove_user_id not in current:
        return Plan(position, row, False, _team_ref(row), people), None
    kept = [person for person in people if person.id != body.remove_user_id]
    if not adds or body.add_user_id in current:  # remove X only. Y gets no notification
        return Plan(position, row, True, _team_ref(row), kept), None
    if added is None or eligible is None or not await eligible(row.project_id, row.team_id):
        return None, INVALID  # a missing Y gets the class of an ineligible one
    return Plan(position, row, True, _team_ref(row), _by_name([*kept, added]), added.id), None


async def plan_batch(
    connection: AsyncConnection,
    actor: Actor,
    body: Body,
    rows: Mapping[uuid.UUID, Any],
    projects: Mapping[uuid.UUID, ProjectRecord],
    destination: TeamRef | None,
) -> list[Plan]:
    """Check every selected task. Raise `bulk_rejected` (422) with every failed position."""
    people = await assignees_of(connection, list(rows))
    added = eligible = None
    if isinstance(body, AssigneeReplacement) and body.add_user_id is not None:
        added = await _person(connection, body.add_user_id)
        eligible = _Eligibility(connection, body.add_user_id)
    plans: list[Plan] = []
    failures: list[dict[str, Any]] = []
    for position, task_id in enumerate(body.task_ids):
        row = rows.get(task_id)
        if row is None:
            failures.append({"position": position, "reason": NOT_FOUND})
            continue
        record = _record(row, projects)
        if isinstance(body, Archive):
            plan, reason = _archive_plan(actor, position, row, record, people[task_id])
        elif isinstance(body, TeamChange):
            assert destination is not None  # nosec B101: the caller read the team first
            plan, reason = _team_plan(
                actor, body, destination, position, row, record, people[task_id]
            )
        else:
            plan, reason = await _replacement_plan(
                actor, body, position, row, record, people[task_id], added, eligible
            )
        if reason is not None:
            failures.append({"position": position, "reason": reason})
        elif plan is not None:
            plans.append(plan)
    if failures:
        raise ConflictError(bulk_problem(BULK_REJECTED_TYPE, failures))
    return plans


def result(body: Body, plans: list[Plan], revisions: Mapping[uuid.UUID, int]) -> BulkResult:
    """The answer, in request order. `revisions`: the `change_revision` of each task."""
    items = [
        BulkItem(
            task_id=plan.row.id,
            display_id=f"{DISPLAY_PREFIX}{plan.row.display_number}",
            change_revision=revisions[plan.row.id],
            changed=plan.changed,
            team=plan.team,
            assignees=plan.assignees,
        )
        for plan in plans
    ]
    changed = sum(1 for plan in plans if plan.changed)
    return BulkResult(action=body.action, count=len(items), changed_count=changed, items=items)
