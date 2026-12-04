"""Team reads through the policy selectors (POL-01, AC-16).

Every enabled role lists teams (`team.list`). Portfolio viewers get the name and status only
(David's decision 2026-12-04, to be recorded as DEC-32). The total comes from the same selector
as the page, before the cursor and the limit, in one snapshot (POL-03).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.common.pagination import decode_cursor, encode_cursor, key_parts, text_key, uuid_key
from pm.db.engine import read_snapshot
from pm.modules.teams.models import TEAM_NAME_MAX, team
from pm.modules.teams.schemas import TeamPage, TeamView, TeamViewerPage, TeamViewerView
from pm.policy.actions import Action, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_teams

CURSOR_CONTEXT = "teams"


def _full_view(row: Any) -> TeamView:
    return TeamView(id=row.id, name=row.name, description=row.description, retired=row.retired)


def _viewer_view(row: Any) -> TeamViewerView:
    return TeamViewerView(id=row.id, name=row.name, retired=row.retired)


def _view(actor: Actor, row: Any) -> TeamView | TeamViewerView:
    """Only an enabled Contributor or administrator gets the full schema. It fails closed."""
    return _full_view(row) if actor.is_contributor else _viewer_view(row)


def _after(cursor: str) -> tuple[str, uuid.UUID]:
    """The (name, ID) key of a teams cursor."""
    name, team_id = key_parts(decode_cursor(cursor, CURSOR_CONTEXT), 2)
    return text_key(name, TEAM_NAME_MAX), uuid_key(team_id)


async def list_teams(
    engine: AsyncEngine, actor: Actor, limit: int, cursor: str | None
) -> TeamPage | TeamViewerPage:
    if not authorize(actor, Action.TEAM_LIST):
        raise ForbiddenError()
    visible = visible_teams(actor)
    page = visible.order_by(team.c.name, team.c.id).limit(limit + 1)
    if cursor is not None:
        page = page.where(tuple_(team.c.name, team.c.id) > tuple_(*_after(cursor)))
    async with read_snapshot(engine) as connection:
        total = await connection.scalar(select(func.count()).select_from(visible.subquery()))
        rows = (await connection.execute(page)).all()
    next_cursor = None
    if len(rows) > limit:
        last = rows[limit - 1]
        next_cursor = encode_cursor(CURSOR_CONTEXT, [last.name, str(last.id)])
    page_rows, count = rows[:limit], int(total or 0)
    if actor.is_contributor:
        items = [_full_view(row) for row in page_rows]
        return TeamPage(items=items, total=count, next_cursor=next_cursor)
    viewer_items = [_viewer_view(row) for row in page_rows]
    return TeamViewerPage(items=viewer_items, total=count, next_cursor=next_cursor)


async def get_team(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID
) -> TeamView | TeamViewerView:
    async with read_snapshot(engine) as connection:
        row = (
            await connection.execute(visible_teams(actor).where(team.c.id == team_id))
        ).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, Action.TEAM_READ, TeamRecord.from_row(row)):
        raise ForbiddenError()
    return _view(actor, row)
