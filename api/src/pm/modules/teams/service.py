"""Team reads through the policy selectors (POL-01, AC-16).

Portfolio viewers cannot list teams (`team.list`). The total comes from the same selector as
the page, before the cursor and the limit, in one snapshot (POL-03).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.common.pagination import InvalidCursorError, decode_cursor, encode_cursor
from pm.db.engine import read_snapshot
from pm.modules.teams.models import team
from pm.modules.teams.schemas import TeamPage, TeamView
from pm.policy.actions import Action, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_teams

CURSOR_CONTEXT = "teams"


def _view(row: Any) -> TeamView:
    return TeamView(id=row.id, name=row.name, description=row.description, retired=row.retired)


def _after(cursor: str) -> tuple[str, uuid.UUID]:
    """The (name, ID) key of a teams cursor."""
    key = decode_cursor(cursor, CURSOR_CONTEXT)
    if len(key) != 2 or type(key[0]) is not str or type(key[1]) is not str:
        raise InvalidCursorError()
    try:
        return key[0], uuid.UUID(key[1])
    except ValueError:
        raise InvalidCursorError() from None


async def list_teams(engine: AsyncEngine, actor: Actor, limit: int, cursor: str | None) -> TeamPage:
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
    return TeamPage(
        items=[_view(row) for row in rows[:limit]], total=int(total or 0), next_cursor=next_cursor
    )


async def get_team(engine: AsyncEngine, actor: Actor, team_id: uuid.UUID) -> TeamView:
    async with read_snapshot(engine) as connection:
        row = (
            await connection.execute(visible_teams(actor).where(team.c.id == team_id))
        ).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, Action.TEAM_READ, TeamRecord.from_row(row)):
        raise ForbiddenError()
    return _view(row)
