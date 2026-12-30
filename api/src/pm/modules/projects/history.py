"""Packet 154 (I4-04 of spec 147, section g): `GET /api/v1/projects/{project_id}/history`, the
project history, newest first, in pages of 50 (DEC-62.11, DEC-62.12).

C (AC-10 note 6, DEC-27(3)): the server checks the audience against the current owner at each
request. A project that the reader cannot read gets 404. A reader who is not the current owner
with the Contributor role and not an administrator gets 403. The read returns the `project.*`
entries with the audience `project_owner_and_administrators`, through `ix_activity_project`.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.activity.enums import ActivityAction, Audience
from pm.modules.activity.models import activity
from pm.modules.projects.models import project
from pm.modules.projects.schemas import ProjectHistoryPage
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot

# The project actions that this reader can show. A row of another action, for example one that a
# later revision adds and a downgrade keeps (NOT VALID), is left out of the page and the total.
READABLE_ACTIONS = tuple(
    sorted(action.value for action in ActivityAction if action.value.startswith("project."))
)


def cursor_context(project_id: uuid.UUID) -> str:
    """The cursor context of the history of one project."""
    return f"project-history:{project_id}"


def _entries(project_id: uuid.UUID) -> Select[tuple[Any, ...]]:
    return select(activity).where(
        activity.c.project_id == project_id,
        activity.c.audience == Audience.PROJECT_OWNER_AND_ADMINISTRATORS.value,
        activity.c.action.in_(READABLE_ACTIONS),
    )


async def _readable(connection: AsyncConnection, actor: Actor, project_id: uuid.UUID) -> None:
    """404 for a project that the reader cannot read, 403 for a reader who is not a manager."""
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, Action.PROJECT_HISTORY_READ, ProjectRecord.from_row(row)):
        raise ForbiddenError()


async def _after(
    connection: AsyncConnection, entries: Select[tuple[Any, ...]], context: str, cursor: str
) -> Any:
    """The anchor entry of a cursor. A cursor of another project or a missing entry: 400."""
    (after,) = key_parts(decode_cursor(cursor, context), 1)
    anchor = (
        await connection.execute(
            entries.with_only_columns(activity.c.occurred_at, activity.c.id).where(
                activity.c.id == uuid_key(after)
            )
        )
    ).one_or_none()
    if anchor is None:
        raise InvalidCursorError()
    return anchor


def _entry(row: Any, names: dict[uuid.UUID, str]) -> dict[str, Any]:
    """One entry as the schema input. The details of each action are its own keys."""
    entry: dict[str, Any] = {
        "id": row.id,
        "occurred_at": row.occurred_at,
        "action": row.action,
        "actor": {"id": row.actor_id, "name": names.get(row.actor_id, "")},
    }
    details = row.details
    if row.action == ActivityAction.PROJECT_RAG_CHANGED:
        entry.update(rating=details["rating"], reason=details["reason"])
        return entry
    entry.update(fields=details["fields"])
    if row.action == ActivityAction.PROJECT_LIFECYCLE_CHANGED:
        entry.update(from_status=details["from_status"], to_status=details["to_status"])
    return entry


async def project_history(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, limit: int, cursor: str | None
) -> ProjectHistoryPage:
    context = cursor_context(project_id)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _readable(connection, actor, project_id)
        entries = _entries(project_id)
        page = entries.order_by(activity.c.occurred_at.desc(), activity.c.id.desc())
        page = page.limit(limit + 1)
        if cursor is not None:
            anchor = await _after(connection, entries, context, cursor)
            position = tuple_(activity.c.occurred_at, activity.c.id)
            page = page.where(position < tuple_(anchor.occurred_at, anchor.id))
        total = await connection.scalar(select(func.count()).select_from(entries.subquery()))
        rows = list((await connection.execute(page)).all())
        shown = rows[:limit]
        people = select(user.c.id, user.c.name).where(user.c.id.in_({r.actor_id for r in shown}))
        names = {person.id: person.name for person in (await connection.execute(people)).all()}
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    items = [_entry(row, names) for row in shown]
    return ProjectHistoryPage.model_validate(
        {"items": items, "total": int(total or 0), "next_cursor": next_cursor}
    )
