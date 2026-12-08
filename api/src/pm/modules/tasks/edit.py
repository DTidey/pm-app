"""Packet 019: the general task update (KX-07, D-05, CON-01): title, description and the
responsible team, with the expected detail revision from `If-Match`.

No project field: a project-link change needs its own authority (AC-15). The move endpoint does
not change. Lock order (DEC-29.4): `disclosure_revision`, the project row, the columns of the new
team board, then the task row.

Packet 036 (AC-25 rule 20, Decision 16 A): a team change is an access change. A body with
`team_id` takes `disclosure_revision` FOR UPDATE as its first lock, and a real change increments
it in the same transaction.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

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


async def update_task(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, expected: int, body: TaskUpdate
) -> TaskDetail:
    """AC-08 and AC-17: any Contributor or administrator who can view the task. LIF-03. A stale
    `If-Match` (`expected`) gives 409 with the current detail, and nothing changes."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskDetail:
        fresh = authority.actor
        seen = await _read_row(connection, fresh, task_id)  # no lock yet: it names the locks
        projects: dict[uuid.UUID, ProjectRecord] = {}
        if seen.project_id is not None:
            projects = await lock_projects(connection, fresh, {seen.project_id: LockMode.SHARE})
        new_team = _new_team(body, seen)
        if new_team is not None:
            await _new_team_columns(connection, fresh, new_team)
        locked = await _lock_task(connection, fresh, task_id)
        if (locked.project_id, locked.team_id) != (seen.project_id, seen.team_id):
            raise RevisionConflictError(await read_detail(connection, fresh, task_id))
        record = TaskRecord(
            locked.id, locked.team_id, locked.archived, projects.get(seen.project_id)
        )
        if not authorize(fresh, Action.TASK_UPDATE, TaskUpdateRecord(record, new_team)):
            raise ForbiddenError()
        if locked.detail_revision != expected:
            raise RevisionConflictError(await read_detail(connection, fresh, task_id))
        await _apply(connection, fresh, locked, body, new_team)
        if new_team is not None:
            await bump_disclosure_revision(connection)  # AC-25 rule 20: old-team access ends
        return await read_detail(connection, fresh, task_id)

    # The current team is known only after the first lock, and DEC-29.4 forbids a lock upgrade,
    # so the body alone selects the exclusive mode.
    access_change = "team_id" in body.model_fields_set
    return await run_protected_write(engine, actor.user_id, {}, work, access_change=access_change)
