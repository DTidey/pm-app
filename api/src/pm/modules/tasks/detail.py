"""Packet 019 (KX-07): the task detail through the policy selectors (POL-01).

A task that the actor cannot read, a missing task and every task for a Portfolio viewer give
the same 404 (AC-02). The detail revision is also the `ETag` of the record (CON-01).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.tasks.enums import DISPLAY_PREFIX
from pm.modules.tasks.schemas import ProjectRef, TaskDetail, TeamRef, UserRef
from pm.modules.tasks.service import _read_row, assignees_of
from pm.policy.actor import Actor
from pm.policy.snapshot import actor_snapshot


def detail_from_row(row: Any, assignees: list[UserRef]) -> TaskDetail:
    """A `card_statement()` row and its assignees as the task detail."""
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
        project=project_ref,
        team=TeamRef(id=row.team_id, name=row.team_name),
        assignees=assignees,
        detail_revision=row.detail_revision,
        workflow_revision=row.workflow_revision,
        scope_revision=row.scope_revision,
    )


async def read_detail(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> TaskDetail:
    """The detail of a task that the actor can read, in the caller transaction. 404 otherwise."""
    row = await _read_row(connection, actor, task_id)
    assignees = await assignees_of(connection, [row.id])
    return detail_from_row(row, assignees[row.id])


async def task_detail(engine: AsyncEngine, actor: Actor, task_id: uuid.UUID) -> TaskDetail:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        return await read_detail(connection, actor, task_id)
