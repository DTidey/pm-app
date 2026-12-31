"""The bulk preview and the bulk write (packet 087, BK-01, BK-02, AC-28, spec 065 section e).

The preview reads every selected task in one REPEATABLE READ, READ ONLY snapshot through the
POL-01 selectors, so the revisions, the assignees and the result describe one committed state.

The write is one `run_protected_write()` transaction, with the `timeouts` of spec 065 section g
before its first lock. Lock order (C, DEC-29.4, ARCHITECTURE.md 4.5):
1. `disclosure_revision`: FOR UPDATE for a team change and an archive (access changes, AC-25
   rule 20 and "a change made by a bulk action counts the same as a single change"), FOR SHARE
   for an assignee replacement
2. the projects of the selected tasks, FOR SHARE, in ID order
3. a team change: every column of the old and the new team boards, in key order, one list
4. the selected task rows, FOR NO KEY UPDATE, in ID order, before any UPDATE
5. a replacement: the actor and added `user` rows (FOR KEY SHARE), then the assignment rows.
Then the checks of `bulk_checks.py`, the revision check (C, DEC-52.7: `change_revision`, one
difference gives `409 bulk_stale`), and the changes. One failure changes nothing (BK-02).

Packet 161 (spec 147 section e): an archive takes no column lock, because an archive keeps the
ranks (packet 157). It uses the access-change timeouts of the single archive (DEC-62.15).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import BULK_STALE_TYPE, ConflictError, bulk_problem
from pm.live.enums import EventType
from pm.live.outbox import OutboxEvents
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import (
    assignee_details,
    record_task_activity,
    replaced_details,
    team_details,
)
from pm.modules.notifications.service import record_assignment_notification
from pm.modules.projects.models import project
from pm.modules.tasks.archive import ARCHIVE_TIMEOUTS
from pm.modules.tasks.archive import _live_events as _archive_events
from pm.modules.tasks.assignees import _assignee_events, _touch
from pm.modules.tasks.assignment import lock_users
from pm.modules.tasks.bulk_checks import Body, Plan, plan_batch, read_rows, result
from pm.modules.tasks.bulk_schemas import (
    Archive,
    ArchiveWrite,
    AssigneeReplacement,
    AssigneeReplacementWrite,
    BulkResult,
    TeamChange,
    TeamChangeWrite,
)
from pm.modules.tasks.edit import _live_events
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task, task_assignment
from pm.modules.tasks.ranks import Board, Column, bottom_rank, lock_columns
from pm.modules.tasks.schemas import TeamRef
from pm.modules.tasks.service import _reference_team
from pm.modules.teams.models import team
from pm.policy.actions import ProjectRecord
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot
from pm.policy.write import (
    LockMode,
    Timeouts,
    WriteAuthority,
    bump_disclosure_revision,
    lock_projects,
    run_protected_write,
)

# Spec 065 section g: lock_timeout 2 s and statement_timeout 30 s, before the first lock.
BULK_TIMEOUTS = Timeouts(lock="2s", statement="30s")
WriteBody = AssigneeReplacementWrite | TeamChangeWrite | ArchiveWrite


def _require_contributor(actor: Actor) -> None:
    """The role check comes first, so a Portfolio viewer learns nothing about the tasks."""
    if not actor.is_contributor:
        raise ForbiddenError()


async def _destination(connection: AsyncConnection, actor: Actor, body: Body) -> TeamRef | None:
    """A team change: a team that the actor can see and that is not retired (DEC-43). Every
    other case gives the one `422 invalid_reference`, as the single team write does."""
    if not isinstance(body, TeamChange):
        return None
    await _reference_team(connection, actor, body.team_id)
    name = await connection.scalar(select(team.c.name).where(team.c.id == body.team_id))
    return TeamRef(id=body.team_id, name=name)


async def _visible_projects(
    connection: AsyncConnection, actor: Actor, rows: Iterable[Any]
) -> dict[uuid.UUID, ProjectRecord]:
    ids = {row.project_id for row in rows if row.project_id is not None}
    if not ids:
        return {}
    statement = visible_projects(actor).where(project.c.id.in_(ids))
    found = (await connection.execute(statement)).all()
    return {row.id: ProjectRecord.from_row(row) for row in found}


def _revisions(rows: Mapping[uuid.UUID, Any]) -> dict[uuid.UUID, int]:
    return {task_id: int(row.change_revision) for task_id, row in rows.items()}


async def preview(engine: AsyncEngine, actor: Actor, body: Body) -> BulkResult:
    """`POST /api/v1/tasks/bulk/preview`: the result and the `change_revision` of each task, or
    the refusal that the write would give now. Nothing changes."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        _require_contributor(actor)
        destination = await _destination(connection, actor, body)
        rows = await read_rows(connection, actor, body.task_ids, lock=False)
        projects = await _visible_projects(connection, actor, rows.values())
        plans = await plan_batch(connection, actor, body, rows, projects, destination)
        return result(body, plans, _revisions(rows))


def _team_columns(new_team: uuid.UUID, rows: Iterable[Any]) -> list[Column]:
    """Step 3: every column of the new team board and of each old team board. One list, so the
    keys are taken in one sorted order and two bulk requests cannot deadlock."""
    teams = {new_team} | {row.team_id for row in rows}
    return [Column(Board.TEAM, team_id, state) for team_id in teams for state in WorkflowState]


def _check_revisions(body: WriteBody, seen: Mapping[uuid.UUID, Any], locked: Any) -> None:
    """C (DEC-52.7): the `change_revision` of each task equals the preview. A task whose scope
    changed between the first read and its row lock is stale too."""
    stale = []
    for position, (task_id, expected) in enumerate(
        zip(body.task_ids, body.change_revisions, strict=True)
    ):
        row, before = locked[task_id], seen.get(task_id)
        moved = before is None or (row.project_id, row.team_id) != (
            before.project_id,
            before.team_id,
        )
        if moved or row.change_revision != expected:
            stale.append({"position": position, "reason": "stale"})
    if stale:
        raise ConflictError(bulk_problem(BULK_STALE_TYPE, stale))


async def _apply_team(
    connection: AsyncConnection, actor: Actor, plans: list[Plan], team_id: uuid.UUID, events: Any
) -> None:
    """Step 6 and 7: the values of the single team write (`_apply()` in `edit.py`) for each
    changed task, in ID order. KX-04, DEC-42.4: the bottom of its column on the new board. One
    increment for the batch, with a scope record for each changed task (step 8)."""
    records: list[dict[str, Any]] = []
    for plan in sorted((plan for plan in plans if plan.changed), key=lambda plan: plan.row.id):
        row = plan.row
        column = Column(Board.TEAM, team_id, WorkflowState(row.workflow_state))
        await connection.execute(
            task.update()
            .where(task.c.id == row.id)
            .values(
                team_id=team_id,
                team_board_rank=await bottom_rank(connection, column),
                scope_revision=task.c.scope_revision + 1,  # CON-01
                detail_revision=task.c.detail_revision + 1,  # spec 065 round 6
                change_revision=task.c.change_revision + 1,  # DEC-45.9
                updated_at=func.now(),
                updated_by=actor.user_id,
            )
        )
        await record_task_activity(
            connection,
            actor_id=actor.user_id,
            action=ActivityAction.TASK_TEAM_CHANGED,
            task_id=row.id,
            project_id=row.project_id,
            details=team_details(row.team_id, team_id),
        )
        _live_events(events, row, [], team_id)  # step 9: task.left_board and column.changed
        records.append(
            {
                "task_id": row.id,
                "project_id": row.project_id,
                "from_team_id": row.team_id,
                "to_team_id": team_id,
            }
        )
    if records:  # AC-25 rule 20: one increment for the batch
        change = {"kind": ActivityAction.TASK_TEAM_CHANGED.value, "tasks": records}
        await bump_disclosure_revision(connection, events, change)


async def _apply_archive(
    connection: AsyncConnection, actor: Actor, plans: list[Plan], events: OutboxEvents
) -> None:
    """Packet 161: the values, the activity and the live events of the single archive (packet
    157) for each changed task, in ID order. DEC-58.3: a no-op item gets nothing. AC-25 rule 20:
    one increment for the batch, and none when no task changes. The scope records keep the scope
    of each task (`from_team_id` equals `to_team_id`): an archive changes no access route."""
    records: list[dict[str, Any]] = []
    for plan in sorted((plan for plan in plans if plan.changed), key=lambda plan: plan.row.id):
        row = plan.row
        await connection.execute(
            task.update()
            .where(task.c.id == row.id)
            .values(
                archived=True,
                scope_revision=task.c.scope_revision + 1,  # CON-01
                change_revision=task.c.change_revision + 1,  # DEC-45.9
                updated_at=func.now(),
                updated_by=actor.user_id,
            )
        )
        await record_task_activity(
            connection,
            actor_id=actor.user_id,
            action=ActivityAction.TASK_ARCHIVED,
            task_id=row.id,
            project_id=row.project_id,
            details={},
        )
        _archive_events(events, row, True, [])  # task.left_board and task.changed {archive}
        records.append(
            {
                "task_id": row.id,
                "project_id": row.project_id,
                "from_team_id": row.team_id,
                "to_team_id": row.team_id,
            }
        )
    if records:
        change = {"kind": ActivityAction.TASK_ARCHIVED.value, "tasks": records}
        await bump_disclosure_revision(connection, events, change)


async def _replace_one(
    connection: AsyncConnection,
    actor: Actor,
    plan: Plan,
    removed: uuid.UUID,
    events: OutboxEvents,
) -> None:
    """One task: X leaves. Y joins when the plan adds Y. One activity entry (BK-02)."""
    row, added = plan.row, plan.added
    await connection.execute(
        delete(task_assignment).where(
            task_assignment.c.task_id == row.id, task_assignment.c.user_id == removed
        )
    )
    event = {"actor_id": actor.user_id, "task_id": row.id, "project_id": row.project_id}
    if added is None:
        details = assignee_details(removed)
        await record_task_activity(
            connection, action=ActivityAction.TASK_ASSIGNEE_REMOVED, details=details, **event
        )
    else:
        await connection.execute(
            task_assignment.insert().values(task_id=row.id, user_id=added, created_by=actor.user_id)
        )
        details = replaced_details(removed, added)
        activity_id = await record_task_activity(
            connection, action=ActivityAction.TASK_ASSIGNEE_REPLACED, details=details, **event
        )
    await _touch(connection, actor, row.id)
    _assignee_events(events, row)
    if added is not None and added != actor.user_id:  # NT-01: omit the actor
        await record_assignment_notification(
            connection, recipient_id=added, task_id=row.id, activity_id=activity_id
        )
        events.add(EventType.NOTIFICATIONS_CHANGED, {"user_id": added, "task_id": row.id})


async def _apply_replacement(
    connection: AsyncConnection,
    actor: Actor,
    plans: list[Plan],
    body: AssigneeReplacement,
    events: OutboxEvents,
) -> None:
    changed = sorted((plan for plan in plans if plan.changed), key=lambda plan: plan.row.id)
    if body.add_user_id is not None and any(plan.added is not None for plan in changed):
        # DEC-29.4 step 5 (packet 041): the `user` rows before the first insert, in ID order
        await lock_users(connection, {actor.user_id, body.add_user_id})
    for plan in changed:
        await _replace_one(connection, actor, plan, body.remove_user_id, events)


async def _write(
    connection: AsyncConnection, authority: WriteAuthority, body: WriteBody
) -> BulkResult:
    actor = authority.actor
    _require_contributor(actor)
    seen = await read_rows(connection, actor, body.task_ids, lock=False)  # it names the locks
    ids = {row.project_id for row in seen.values() if row.project_id is not None}
    projects = await lock_projects(connection, actor, dict.fromkeys(ids, LockMode.SHARE))
    destination = await _destination(connection, actor, body)
    if isinstance(body, TeamChange):
        await lock_columns(connection, _team_columns(body.team_id, seen.values()))
    locked = await read_rows(connection, actor, body.task_ids, lock=True)
    plans = await plan_batch(connection, actor, body, locked, projects, destination)
    _check_revisions(body, seen, locked)
    if isinstance(body, TeamChange):
        await _apply_team(connection, actor, plans, body.team_id, authority.events)
    elif isinstance(body, Archive):
        await _apply_archive(connection, actor, plans, authority.events)
    else:
        await _apply_replacement(connection, actor, plans, body, authority.events)
    # DEC-45.9: each changed task raised its `change_revision` by exactly 1 under its row lock
    revisions = {plan.row.id: int(plan.row.change_revision) + plan.changed for plan in plans}
    return result(body, plans, revisions)


async def run_bulk(engine: AsyncEngine, actor: Actor, body: WriteBody) -> BulkResult:
    """`POST /api/v1/tasks/bulk`: one transaction for the whole batch (BK-02, AC-28 rule 7)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> BulkResult:
        return await _write(connection, authority, body)

    access_change = isinstance(body, TeamChange | Archive)
    timeouts = ARCHIVE_TIMEOUTS if isinstance(body, Archive) else BULK_TIMEOUTS
    return await run_protected_write(
        engine, actor.user_id, {}, work, access_change=access_change, timeouts=timeouts
    )
