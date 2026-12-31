"""Packet 158 (I4-09b of spec 147, section d): the reads of the access section, for managers only
(AC-12, AC-29 rule 1).

- `GET /api/v1/projects/{project_id}/grants`: the grants of the project, oldest first. No limit
  (DEC-62.11).
- `GET /api/v1/projects/{project_id}/grant-candidates?kind=user|team&q=`: 20 enabled users or
  teams that are not retired for each page, by name. Each holds the ID and the name only. No
  total.

A project that the reader cannot read gets 404, another reader 403 (`project.manage_access`). A
read in `actor_snapshot()`: no lock. The cursor holds the ID of the last candidate. Its context
names the project and the kind, and the anchor must match the same query (packet 019 rule).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.projects.enums import GranteeKind
from pm.modules.projects.models import project
from pm.modules.projects.schemas import GrantCandidate, GrantCandidatePage, GrantList
from pm.modules.projects.service import grant_views
from pm.modules.teams.models import team
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot

PAGE_SIZE = 20  # spec 147 section j, as `PAGE_SIZE` of `pm.modules.fields.people`


def candidates_context(project_id: uuid.UUID, kind: GranteeKind) -> str:
    """A candidate cursor is valid only for its project and kind."""
    return f"grant-candidates:{project_id}:{kind.value}"


async def _managed(connection: AsyncConnection, actor: Actor, project_id: uuid.UUID) -> None:
    """404 for a project that the reader cannot read, 403 for a reader who is not a manager."""
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, Action.PROJECT_MANAGE_ACCESS, ProjectRecord.from_row(row)):
        raise ForbiddenError()


async def list_grants(engine: AsyncEngine, actor: Actor, project_id: uuid.UUID) -> GrantList:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _managed(connection, actor, project_id)
        return GrantList(items=await grant_views(connection, actor, project_id))


def _candidates(kind: GranteeKind, text: str | None) -> tuple[Select[tuple[Any, ...]], Any]:
    """Enabled users, or teams that are not retired, with the text anywhere in the name,
    case-insensitive. `%`, `_` and `/` are escaped (`autoescape`)."""
    table = user if kind is GranteeKind.USER else team
    usable = user.c.suspended.is_(False) if kind is GranteeKind.USER else team.c.retired.is_(False)
    statement = select(table.c.id, table.c.name).where(usable)
    if text is not None:
        statement = statement.where(table.c.name.icontains(text, autoescape=True))
    return statement, table


async def grant_candidates(
    engine: AsyncEngine,
    actor: Actor,
    project_id: uuid.UUID,
    kind: GranteeKind,
    text: str | None,
    cursor: str | None,
) -> GrantCandidatePage:
    context = candidates_context(project_id, kind)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _managed(connection, actor, project_id)
        statement, table = _candidates(kind, text)
        page = statement.order_by(table.c.name, table.c.id).limit(PAGE_SIZE + 1)
        if cursor is not None:
            (after,) = key_parts(decode_cursor(cursor, context), 1)
            anchor_statement = statement.where(table.c.id == uuid_key(after))
            anchor = (await connection.execute(anchor_statement)).one_or_none()
            if anchor is None:
                raise InvalidCursorError()
            page = page.where(tuple_(table.c.name, table.c.id) > tuple_(anchor.name, anchor.id))
        rows = (await connection.execute(page)).all()
    shown = rows[:PAGE_SIZE]
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > PAGE_SIZE else None
    items = [GrantCandidate(id=row.id, name=row.name) for row in shown]
    return GrantCandidatePage(kind=kind, items=items, next_cursor=next_cursor)
