"""Project reads through the policy selectors (POL-01, PR-01).

The list total comes from the same selector and archive scope as the page, before the cursor
and the limit, in one snapshot (POL-03, FL-01).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import bigint_key, decode_cursor, encode_cursor, key_parts
from pm.db.engine import read_snapshot
from pm.modules.projects.enums import DISPLAY_PREFIX, ArchiveScope
from pm.modules.projects.models import project, project_access_grant
from pm.modules.projects.schemas import (
    GrantView,
    NamedRef,
    ProjectManagerView,
    ProjectPage,
    ProjectView,
)
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import project_grants, visible_projects


def _scoped(actor: Actor, scope: ArchiveScope) -> Select[tuple[object, ...]]:
    """The selector with the D-06 archive scope."""
    statement = visible_projects(actor)
    if scope is ArchiveScope.UNARCHIVED_ONLY:
        return statement.where(project.c.archived.is_(False))
    if scope is ArchiveScope.ARCHIVED_ONLY:
        return statement.where(project.c.archived.is_(True))
    return statement


def _with_owner(statement: Select[tuple[object, ...]]) -> Select[tuple[object, ...]]:
    return statement.join(user, user.c.id == project.c.owner_id).add_columns(
        user.c.name.label("owner_name")
    )


def _view_fields(row: Any) -> dict[str, Any]:
    return {
        "id": row.id,
        "display_id": f"{DISPLAY_PREFIX}{row.display_number}",
        "name": row.name,
        "owner": NamedRef(id=row.owner_id, name=row.owner_name),
        "visibility": row.visibility,
        "lifecycle_status": row.lifecycle_status,
        "archived": row.archived,
    }


def cursor_context(scope: ArchiveScope) -> str:
    """The cursor context of the project list: a cursor is valid only in its archive scope."""
    return f"projects:{scope.value}"


def _after(cursor: str, scope: ArchiveScope) -> int:
    """The display number in a cursor of the same archive scope. Display numbers start at 1."""
    (after,) = key_parts(decode_cursor(cursor, cursor_context(scope)), 1)
    return bigint_key(after, minimum=1)


async def list_projects(
    engine: AsyncEngine, actor: Actor, scope: ArchiveScope, limit: int, cursor: str | None
) -> ProjectPage:
    """PR-01: the projects that the actor can see, in display-number order."""
    scoped = _scoped(actor, scope)
    page = _with_owner(scoped).order_by(project.c.display_number).limit(limit + 1)
    if cursor is not None:
        page = page.where(project.c.display_number > _after(cursor, scope))
    async with read_snapshot(engine) as connection:
        total = await connection.scalar(select(func.count()).select_from(scoped.subquery()))
        rows = (await connection.execute(page)).all()
    items = [ProjectView(**_view_fields(row)) for row in rows[:limit]]
    next_cursor = None
    if len(rows) > limit:
        next_cursor = encode_cursor(cursor_context(scope), [rows[limit - 1].display_number])
    return ProjectPage(items=items, total=int(total or 0), next_cursor=next_cursor)


async def _grants(connection: AsyncConnection, actor: Actor, project_id: uuid.UUID) -> list[Any]:
    # UUIDv7 IDs: creation order.
    statement = project_grants(actor, project_id).order_by(project_access_grant.c.id)
    return list((await connection.execute(statement)).all())


def _grant_view(row: Any) -> GrantView:
    if row.user_id is not None:
        return GrantView(
            id=row.id, grantee_type="user", grantee=NamedRef(id=row.user_id, name=row.user_name)
        )
    return GrantView(
        id=row.id, grantee_type="team", grantee=NamedRef(id=row.team_id, name=row.team_name)
    )


async def get_project(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID
) -> ProjectView | ProjectManagerView:
    """One visible project. The manager schema only for the owner and administrators (AC-12)."""
    async with read_snapshot(engine) as connection:
        statement = _with_owner(visible_projects(actor)).where(project.c.id == project_id)
        row = (await connection.execute(statement)).one_or_none()
        if row is None:
            raise NotFoundError()
        record = ProjectRecord.from_row(row)
        if not authorize(actor, Action.PROJECT_READ, record):
            raise ForbiddenError()
        if not authorize(actor, Action.PROJECT_MANAGE_ACCESS, record):
            return ProjectView(**_view_fields(row))
        grants = await _grants(connection, actor, project_id)
    return ProjectManagerView(
        **_view_fields(row), revision=row.revision, grants=[_grant_view(g) for g in grants]
    )
