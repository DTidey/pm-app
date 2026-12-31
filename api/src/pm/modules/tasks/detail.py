"""Packet 019 (KX-07): the task detail through the policy selectors (POL-01).

A task that the actor cannot read, a missing task and every task for a Portfolio viewer give
the same 404 (AC-02). The detail revision is also the `ETag` of the record (CON-01).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.modules.fields.task_values import task_fields
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.tasks.enums import DISPLAY_PREFIX, archive_labels
from pm.modules.tasks.schemas import FieldValue, ProjectRef, TaskDetail, TeamRef, UserRef
from pm.modules.tasks.service import _read_row, assignees_of
from pm.policy.actor import Actor
from pm.policy.snapshot import actor_snapshot


def detail_from_row(
    row: Any, assignees: list[UserRef], updated_by: UserRef, fields: list[FieldValue]
) -> TaskDetail:
    """A `card_statement()` row, its assignees, its last actor and its fields as the task detail."""
    project_ref = None
    if row.project_id is not None:
        project_ref = ProjectRef(
            id=row.project_id,
            display_id=f"{PROJECT_PREFIX}{row.project_display_number}",
            name=row.project_name,
        )
    return TaskDetail(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        title=row.title,
        description=row.description,
        status=row.workflow_state,
        archived=row.archived,
        archive_labels=archive_labels(row.archived, row.project_archived),
        project=project_ref,
        team=TeamRef(id=row.team_id, name=row.team_name),
        assignees=assignees,
        detail_revision=row.detail_revision,
        workflow_revision=row.workflow_revision,
        scope_revision=row.scope_revision,
        change_revision=row.change_revision,
        updated_by=updated_by,
        custom_fields=fields,
    )


async def _last_actor(connection: AsyncConnection, row: Any) -> UserRef:
    """Packet 030 (RT-03): the actor of the latest committed change, for "Changed by <name>". The
    activity already names each actor to the readers of the task (ACT-01)."""
    statement = select(user.c.name).where(user.c.id == row.updated_by)
    name: str = (await connection.execute(statement)).scalar_one()  # a foreign key: one row
    return UserRef(id=row.updated_by, name=name)


async def read_detail(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> TaskDetail:
    """The detail of a task that the actor can read, in the caller transaction. 404 otherwise."""
    row = await _read_row(connection, actor, task_id)
    assignees = await assignees_of(connection, [row.id])
    fields = await task_fields(connection, row)  # packet 086 (CF-06, KX-07)
    return detail_from_row(row, assignees[row.id], await _last_actor(connection, row), fields)


async def task_detail(engine: AsyncEngine, actor: Actor, task_id: uuid.UUID) -> TaskDetail:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        return await read_detail(connection, actor, task_id)
