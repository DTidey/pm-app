"""Packet 019: the general task update (KX-07, D-05, CON-01): title, description and the
responsible team, with the expected detail revision from `If-Match`.

No project field: a project-link change needs its own authority (AC-15). The move endpoint does
not change. Lock order (DEC-29.4): `disclosure_revision`, the project row, the columns of the new
team board, then the task row.

Packet 036 (AC-25 rule 20, Decision 16 A): a team change is an access change. Every update
starts with `disclosure_revision` FOR SHARE. When the body names another team, that transaction
rolls back and the update restarts once as an access change: `disclosure_revision` FOR UPDATE
first, then the same locks, and the increment in the same transaction. No lock is upgraded.

Packet 026 (spec 025, sections c and d3): a text change adds `column.changed {detail}` and
`task.changed {detail}`. A team change adds `column.changed {scope}` and `task.changed {scope}`
with the old team, and the increment adds `access.changed` with the old and new team.
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.enums import Change
from pm.live.outbox import OutboxEvents, column_changed, task_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import edited_details, record_task_activity, team_details
from pm.modules.tasks.detail import read_detail
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.errors import RevisionConflictError
from pm.modules.tasks.models import task
from pm.modules.tasks.ranks import Board, Column, bottom_rank, lock_columns
from pm.modules.tasks.schemas import TaskDetail, TaskUpdate
from pm.modules.tasks.service import _lock_task, _read_row, _reference_team
from pm.policy.actions import Action, ProjectRecord, TaskRecord, TaskUpdateRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.write import (
    LockMode,
    WriteAuthority,
    bump_disclosure_revision,
    lock_projects,
    run_protected_write,
)

TEXT_FIELDS = ("title", "description")
Work = Callable[[AsyncConnection, WriteAuthority], Awaitable[TaskDetail]]


def _new_team(body: TaskUpdate, row: Any) -> uuid.UUID | None:
    """The destination of a responsible team change, or None when the team stays."""
    if "team_id" in body.model_fields_set and body.team_id != row.team_id:
        return body.team_id
    return None


def _changed_fields(body: TaskUpdate, row: Any) -> list[str]:
    """The text fields whose new value differs from the stored one, in a fixed order."""
    sent = body.model_fields_set
    return [
        name for name in TEXT_FIELDS if name in sent and getattr(body, name) != getattr(row, name)
    ]


async def _new_team_columns(connection: AsyncConnection, actor: Actor, team_id: uuid.UUID) -> None:
    """A usable new team (422 otherwise), then the locks of all four of its board columns.

    The task can move to another column before its row lock (a concurrent move), so the write
    holds the lock of every column where it can land (DEC-29.4 step 3, in key order).
    """
    await _reference_team(connection, actor, team_id)
    await lock_columns(connection, [Column(Board.TEAM, team_id, state) for state in WorkflowState])


async def _apply(
    connection: AsyncConnection,
    actor: Actor,
    locked: Any,
    body: TaskUpdate,
    new_team: uuid.UUID | None,
    events: OutboxEvents,
) -> None:
    """Write the changed values and one event for each kind of change (ACT-01)."""
    fields = _changed_fields(body, locked)
    values: dict[str, Any] = {name: getattr(body, name) for name in fields}
    if new_team is not None:
        # KX-04: the card enters the new team board at the bottom of its current column. The
        # project board rank stays: the task stays on its project board.
        column = Column(Board.TEAM, new_team, WorkflowState(locked.workflow_state))
        values["team_id"] = new_team
        values["team_board_rank"] = await bottom_rank(connection, column)
        values["scope_revision"] = task.c.scope_revision + 1  # CON-01: a team change
    if not values:
        return
    values.update(
        detail_revision=task.c.detail_revision + 1, updated_at=func.now(), updated_by=actor.user_id
    )
    await connection.execute(task.update().where(task.c.id == locked.id).values(**values))
    event = {"actor_id": actor.user_id, "task_id": locked.id, "project_id": locked.project_id}
    if fields:
        details = edited_details(fields)
        await record_task_activity(
            connection, action=ActivityAction.TASK_EDITED, details=details, **event
        )
    if new_team is not None:
        details = team_details(locked.team_id, new_team)
        await record_task_activity(
            connection, action=ActivityAction.TASK_TEAM_CHANGED, details=details, **event
        )
    _live_events(events, locked, fields, new_team)


def _live_events(
    events: OutboxEvents, locked: Any, fields: list[str], new_team: uuid.UUID | None
) -> None:
    """Spec 025, section c: the detail events, then the scope events with the old team."""
    column = locked.workflow_state
    if fields:
        column_changed(events, locked, column, Change.DETAIL)
        task_changed(events, locked, Change.DETAIL, fields)
    if new_team is not None:
        moved = _Scope(locked.id, locked.project_id, new_team)
        column_changed(events, moved, column, Change.SCOPE, old_team_id=locked.team_id)
        task_changed(events, moved, Change.SCOPE, ["team_id"], old_team_id=locked.team_id)


@dataclass(frozen=True)
class _Scope:
    """The task after a team change, for the event payloads."""

    id: uuid.UUID
    project_id: uuid.UUID | None
    team_id: uuid.UUID


def _team_change(locked: Any, new_team: uuid.UUID) -> dict[str, Any]:
    """The `access.changed` payload: the hub reads the old and the new team (spec 025, d3)."""
    return {
        "kind": ActivityAction.TASK_TEAM_CHANGED.value,
        "task_id": locked.id,
        "project_id": locked.project_id,
        "from_team_id": locked.team_id,
        "to_team_id": new_team,
    }


class _AccessChangeNeeded(Exception):
    """The body names another team: restart the update as an access change (packet 036)."""


async def _update(
    connection: AsyncConnection,
    actor: Actor,
    task_id: uuid.UUID,
    expected: int,
    body: TaskUpdate,
    access_change: bool,
    events: OutboxEvents,
) -> TaskDetail:
    """One attempt of the update, after the `disclosure_revision` lock of `run_protected_write()`.

    In the shared mode, no team change can commit during the transaction (each one holds the row
    exclusively), so the unlocked first read shows the committed team. A different team then
    restarts the update before any other lock.
    """
    seen = await _read_row(connection, actor, task_id)  # no lock yet: it names the locks
    new_team = _new_team(body, seen)
    if new_team is not None and not access_change:
        raise _AccessChangeNeeded()
    projects: dict[uuid.UUID, ProjectRecord] = {}
    if seen.project_id is not None:
        projects = await lock_projects(connection, actor, {seen.project_id: LockMode.SHARE})
    if new_team is not None:
        await _new_team_columns(connection, actor, new_team)
    locked = await _lock_task(connection, actor, task_id)
    if (locked.project_id, locked.team_id) != (seen.project_id, seen.team_id):
        raise RevisionConflictError(await read_detail(connection, actor, task_id))
    record = TaskRecord(locked.id, locked.team_id, locked.archived, projects.get(seen.project_id))
    if not authorize(actor, Action.TASK_UPDATE, TaskUpdateRecord(record, new_team)):
        raise ForbiddenError()
    if locked.detail_revision != expected:
        raise RevisionConflictError(await read_detail(connection, actor, task_id))
    await _apply(connection, actor, locked, body, new_team, events)
    if new_team is not None:
        # AC-25 rule 20: old-team access ends
        await bump_disclosure_revision(connection, events, _team_change(locked, new_team))
    return await read_detail(connection, actor, task_id)


async def update_task(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, expected: int, body: TaskUpdate
) -> TaskDetail:
    """AC-08 and AC-17: any Contributor or administrator who can view the task. LIF-03. A stale
    `If-Match` (`expected`) gives 409 with the current detail, and nothing changes.

    A body without another team runs once in the shared mode. A team change restarts once in
    the access-change mode, where every check runs again (DEC-29.4: no lock upgrade).
    """

    def attempt(access_change: bool) -> Work:
        async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskDetail:
            return await _update(
                connection,
                authority.actor,
                task_id,
                expected,
                body,
                access_change,
                authority.events,
            )

        return work

    try:
        return await run_protected_write(engine, actor.user_id, {}, attempt(False))
    except _AccessChangeNeeded:
        pass  # the shared transaction rolled back and wrote nothing
    return await run_protected_write(engine, actor.user_id, {}, attempt(True), access_change=True)
