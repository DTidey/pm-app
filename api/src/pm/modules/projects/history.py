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
from pm.modules.fields.record_values import history_changes
from pm.modules.projects.models import project
from pm.modules.projects.schemas import ProjectHistoryPage
from pm.modules.teams.models import team
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot

# The project actions that this reader can show. A row of another action, for example one that a
# later revision adds and a downgrade keeps (NOT VALID), is left out of the page and the total.
# Packet 165: `project.owner_changed` has its writer and its entry schema, so every project action
# of the enum is readable.
READABLE_ACTIONS = tuple(
    sorted(action.value for action in ActivityAction if action.value.startswith("project."))
)
GRANT_ACTIONS = frozenset(
    {ActivityAction.PROJECT_GRANT_ADDED, ActivityAction.PROJECT_GRANT_REMOVED}
)
# Packet 166: the archive entries hold no detail.
ARCHIVE_ACTIONS = frozenset({ActivityAction.PROJECT_ARCHIVED, ActivityAction.PROJECT_RESTORED})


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


def _grantee(details: dict[str, Any]) -> tuple[str, uuid.UUID]:
    """Packet 158: the grantee kind and ID of a grant entry."""
    return details["grantee_type"], uuid.UUID(details["grantee_id"])


def _owners(details: dict[str, Any]) -> tuple[uuid.UUID, uuid.UUID]:
    """Packet 165: the former and the new owner of an owner entry."""
    return uuid.UUID(details["from_user_id"]), uuid.UUID(details["to_user_id"])


async def _names(connection: AsyncConnection, shown: list[Any]) -> dict[tuple[str, uuid.UUID], str]:
    """The current names of the actors and of the grantees of grant entries (packet 158)."""
    wanted: dict[str, set[uuid.UUID]] = {"user": {row.actor_id for row in shown}, "team": set()}
    for row in shown:
        if row.action in GRANT_ACTIONS:
            kind, grantee_id = _grantee(row.details)
            wanted[kind].add(grantee_id)
        elif row.action == ActivityAction.PROJECT_OWNER_CHANGED:  # packet 165
            wanted["user"] |= set(_owners(row.details))
    people = select(user.c.id, user.c.name).where(user.c.id.in_(wanted["user"]))
    found = {("user", r.id): r.name for r in (await connection.execute(people)).all()}
    if wanted["team"]:
        teams = select(team.c.id, team.c.name).where(team.c.id.in_(wanted["team"]))
        found |= {("team", r.id): r.name for r in (await connection.execute(teams)).all()}
    return found


async def _value_changes(connection: AsyncConnection, shown: list[Any]) -> dict[uuid.UUID, Any]:
    """Packet 168 (CF-12): the display data of each custom value entry of the page."""
    rows = [row for row in shown if row.action == ActivityAction.PROJECT_CUSTOM_VALUES_CHANGED]
    changes = await history_changes(connection, [row.details for row in rows])
    return {row.id: change for row, change in zip(rows, changes, strict=True)}


def _entry(
    row: Any, names: dict[tuple[str, uuid.UUID], str], values: dict[uuid.UUID, Any]
) -> dict[str, Any]:
    """One entry as the schema input. The details of each action are its own keys."""
    entry: dict[str, Any] = {
        "id": row.id,
        "occurred_at": row.occurred_at,
        "action": row.action,
        "actor": {"id": row.actor_id, "name": names.get(("user", row.actor_id), "")},
    }
    details = row.details
    if row.action in ARCHIVE_ACTIONS:
        return entry
    if row.id in values:  # packet 168
        entry.update(change=values[row.id])
        return entry
    if row.action == ActivityAction.PROJECT_RAG_CHANGED:
        entry.update(rating=details["rating"], reason=details["reason"])
        return entry
    if row.action in GRANT_ACTIONS:
        kind, grantee_id = _grantee(details)
        grantee = {"id": grantee_id, "name": names.get((kind, grantee_id), "")}
        entry.update(grantee_type=kind, grantee=grantee)
        return entry
    if row.action == ActivityAction.PROJECT_OWNER_CHANGED:
        old, new = _owners(details)
        entry.update(
            from_owner={"id": old, "name": names.get(("user", old), "")},
            to_owner={"id": new, "name": names.get(("user", new), "")},
        )
        return entry
    if row.action == ActivityAction.PROJECT_VISIBILITY_CHANGED:
        entry.update(
            from_visibility=details["from_visibility"], to_visibility=details["to_visibility"]
        )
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
        names = await _names(connection, shown)
        values = await _value_changes(connection, shown)
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    items = [_entry(row, names, values) for row in shown]
    return ProjectHistoryPage.model_validate(
        {"items": items, "total": int(total or 0), "next_cursor": next_cursor}
    )
