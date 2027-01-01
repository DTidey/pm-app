"""`GET /api/v1/risks-issues/{risk_issue_id}/history` (packet 159, spec 147 sections b and g):
the history of one risk/issue, newest first, in pages of 50 (DEC-62.11, DEC-62.12).

C (CF-12, AC-10 note 6): the server checks the audience against the current owner at each
request. A risk/issue that the reader cannot read gets 404, a withdrawn one too for a reader who
is not an administrator (AC-20). A reader who is not the current owner with the Contributor role
and not an administrator gets 403. The entries hold no text and no reason.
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
from pm.modules.risks_issues.reading import person, risk_issue_project
from pm.modules.risks_issues.schemas import HistoryPage
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.snapshot import actor_snapshot

# The risk/issue actions that this reader can show. A row of another action, for example one that
# a later revision adds and a downgrade keeps (NOT VALID), is left out of the page and the total.
READABLE_ACTIONS = tuple(
    sorted(action.value for action in ActivityAction if action.value.startswith("risk_issue."))
)
PEOPLE_KEYS = ("responsible_person_id", "from_responsible_person_id", "to_responsible_person_id")


def cursor_context(risk_issue_id: uuid.UUID) -> str:
    """The cursor context of the history of one risk/issue."""
    return f"risk-issue-history:{risk_issue_id}"


def _entries(risk_issue_id: uuid.UUID) -> Select[tuple[Any, ...]]:
    return select(activity).where(
        activity.c.risk_issue_id == risk_issue_id,
        activity.c.audience == Audience.PROJECT_OWNER_AND_ADMINISTRATORS.value,
        activity.c.action.in_(READABLE_ACTIONS),
    )


async def _after(
    connection: AsyncConnection, entries: Select[tuple[Any, ...]], context: str, cursor: str
) -> Any:
    """The anchor entry of a cursor. A cursor of another risk/issue or a missing entry: 400."""
    (after,) = key_parts(decode_cursor(cursor, context), 1)
    statement = entries.with_only_columns(activity.c.occurred_at, activity.c.id)
    anchor = (await connection.execute(statement.where(activity.c.id == uuid_key(after)))).first()
    if anchor is None:
        raise InvalidCursorError()
    return anchor


class _People:
    """The current names and states of the people that a page of entries names."""

    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows
        self.found: dict[uuid.UUID, Any] = {}

    async def load(self, connection: AsyncConnection) -> None:
        ids = {row.actor_id for row in self.rows} | {
            uuid.UUID(row.details[key])
            for row in self.rows
            for key in PEOPLE_KEYS
            if row.details.get(key)
        }
        statement = select(user.c.id, user.c.name, user.c.suspended).where(user.c.id.in_(ids))
        self.found = {found.id: found for found in (await connection.execute(statement)).all()}

    def actor(self, user_id: uuid.UUID) -> dict[str, Any]:
        found = self.found.get(user_id)
        return {"id": user_id, "name": found.name if found is not None else ""}

    def responsible(self, value: str | None) -> Any:
        if value is None:
            return None
        found = self.found.get(uuid.UUID(value))
        name, suspended = (found.name, found.suspended) if found is not None else ("", True)
        return person(uuid.UUID(value), name, suspended)


def _change(details: dict[str, Any], name: str) -> dict[str, Any] | None:
    if name not in details["fields"]:
        return None
    return {"from_value": details[f"from_{name}"], "to_value": details[f"to_{name}"]}


async def _value_changes(connection: AsyncConnection, shown: list[Any]) -> dict[uuid.UUID, Any]:
    """Packet 168 (CF-12): the display data of each custom value entry of the page."""
    rows = [row for row in shown if row.action == ActivityAction.RISK_ISSUE_CUSTOM_VALUES_CHANGED]
    changes = await history_changes(connection, [row.details for row in rows])
    return {row.id: change for row, change in zip(rows, changes, strict=True)}


def _entry(row: Any, people: _People, values: dict[uuid.UUID, Any]) -> dict[str, Any]:
    """One entry as the schema input. The details of each action are its own keys."""
    entry: dict[str, Any] = {
        "id": row.id,
        "occurred_at": row.occurred_at,
        "action": row.action,
        "actor": people.actor(row.actor_id),
    }
    details = row.details
    if row.id in values:  # packet 168
        entry.update(change=values[row.id])
    elif row.action == ActivityAction.RISK_ISSUE_CREATED:
        entry.update(
            kind=details["kind"],
            status=details["status"],
            responsible_person=people.responsible(details["responsible_person_id"]),
        )
    elif row.action == ActivityAction.RISK_ISSUE_CORRECTED:
        entry.update(fields=details["fields"])
    elif row.action == ActivityAction.RISK_ISSUE_EDITED:
        responsible = None
        if "responsible_person_id" in details["fields"]:
            responsible = {
                "from_person": people.responsible(details["from_responsible_person_id"]),
                "to_person": people.responsible(details["to_responsible_person_id"]),
            }
        entry.update(
            fields=details["fields"],
            kind=_change(details, "kind"),
            status=_change(details, "status"),
            responsible_person=responsible,
        )
    return entry


async def risk_issue_history(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID, limit: int, cursor: str | None
) -> HistoryPage:
    context = cursor_context(risk_issue_id)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        record = await risk_issue_project(connection, actor, risk_issue_id)
        if not authorize(actor, Action.RISK_ISSUE_HISTORY_READ, record):
            raise ForbiddenError()
        entries = _entries(risk_issue_id)
        page = entries.order_by(activity.c.occurred_at.desc(), activity.c.id.desc())
        page = page.limit(limit + 1)
        if cursor is not None:
            anchor = await _after(connection, entries, context, cursor)
            position = tuple_(activity.c.occurred_at, activity.c.id)
            page = page.where(position < tuple_(anchor.occurred_at, anchor.id))
        total = await connection.scalar(select(func.count()).select_from(entries.subquery()))
        rows = list((await connection.execute(page)).all())
        shown = rows[:limit]
        people = _People(shown)
        await people.load(connection)
        values = await _value_changes(connection, shown)
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    items = [_entry(row, people, values) for row in shown]
    return HistoryPage.model_validate(
        {"items": items, "total": int(total or 0), "next_cursor": next_cursor}
    )
