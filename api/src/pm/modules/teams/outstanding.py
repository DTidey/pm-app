"""`GET /api/v1/teams/{team_id}/outstanding-tasks` (packet 087, DEC-41.1, spec 065 section e).

The retirement checklist lists the outstanding tasks of a team: not Done and not archived
(00-overview, "Outstanding task"), the rule of `retire_team()`. Administrators only
(`team.manage`, AC-16). An administrator reads every task, so the list needs no visibility
filter beyond `visible_tasks()`. One snapshot gives the page and the total (POL-03). The order
is the task ID (UUIDv7, creation order). The cursor holds the ID of the last task.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.common.pagination import decode_cursor, encode_cursor, key_parts, uuid_key
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.enums import DISPLAY_PREFIX, WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import ProjectRef
from pm.modules.teams.schemas import OutstandingTask, OutstandingTaskPage
from pm.modules.teams.service import team_row
from pm.policy.actions import Action
from pm.policy.actor import Actor
from pm.policy.selectors import visible_tasks
from pm.policy.snapshot import actor_snapshot


def cursor_context(team_id: uuid.UUID) -> str:
    return f"outstanding:{team_id}"


def _item(row: Any) -> OutstandingTask:
    linked = None
    if row.project_id is not None:
        display_id = f"{PROJECT_PREFIX}{row.project_display_number}"
        linked = ProjectRef(id=row.project_id, display_id=display_id, name=row.project_name)
    return OutstandingTask(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        title=row.title,
        status=row.workflow_state,
        project=linked,
        change_revision=row.change_revision,
    )


async def outstanding_tasks(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, limit: int, cursor: str | None
) -> OutstandingTaskPage:
    context = cursor_context(team_id)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await team_row(connection, actor, team_id, Action.TEAM_MANAGE, lock=None)  # 404, 403
        outstanding = (
            visible_tasks(actor)
            .add_columns(
                project.c.display_number.label("project_display_number"),
                project.c.name.label("project_name"),
            )
            .where(
                task.c.team_id == team_id,
                task.c.archived.is_(False),
                task.c.workflow_state != WorkflowState.DONE.value,
            )
        )
        page = outstanding.order_by(task.c.id).limit(limit + 1)
        if cursor is not None:
            (after,) = key_parts(decode_cursor(cursor, context), 1)
            page = page.where(task.c.id > uuid_key(after))
        total = await connection.scalar(select(func.count()).select_from(outstanding.subquery()))
        rows = (await connection.execute(page)).all()
    shown = rows[:limit]
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    return OutstandingTaskPage(
        items=[_item(row) for row in shown], total=int(total or 0), next_cursor=next_cursor
    )
