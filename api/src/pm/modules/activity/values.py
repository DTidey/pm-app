"""Packet 086 (spec 065 section d): the custom field value entries of the task activity.

- C (AC-25 rule 23, CF-17, CF-14, DEC-28.1): an entry of a project scope that differs from the
  current project of the task is not returned. This holds after a promotion of the field.
- New: an entry of the current project scope from before the latest project move of the task is
  not returned either. Every key of that scope was removed when the task left the project, so the
  rule covers "before the last removal of that key" (spec 065 section d) and also an entry whose
  value was cleared before the move, which wrote no removal.
- C (AC-25 rule 22, Decision 10 A, DEC-52.10): a retired field shows its label without values.
- New: select values show the current option label, or "(removed option)".
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import ColumnElement, and_, false, or_, select, true, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.models import activity
from pm.modules.fields.enums import FieldState, FieldType
from pm.modules.fields.models import field_definition

REMOVED_OPTION = "(removed option)"
CHANGED = ActivityAction.TASK_CUSTOM_VALUES_CHANGED.value


async def last_move(connection: AsyncConnection, task_id: uuid.UUID) -> Any:
    """The position of the latest `task.project_changed` entry of the task, or None."""
    statement = (
        select(activity.c.occurred_at, activity.c.id)
        .where(
            activity.c.task_id == task_id,
            activity.c.action == ActivityAction.TASK_PROJECT_CHANGED.value,
        )
        .order_by(activity.c.occurred_at.desc(), activity.c.id.desc())
        .limit(1)
    )
    return (await connection.execute(statement)).one_or_none()


def hidden_entries(project_id: uuid.UUID | None, moved: Any) -> ColumnElement[bool]:
    """The value entries that no reader gets: another project scope, or written before the
    latest move. Organisation scope entries (a null scope) always stay."""
    scope = activity.c.details["scope_project_id"].astext
    other = true() if project_id is None else scope != str(project_id)
    earlier: ColumnElement[bool] = false()
    if moved is not None:
        position = tuple_(activity.c.occurred_at, activity.c.id)
        earlier = position <= tuple_(moved.occurred_at, moved.id)
    return and_(activity.c.action == CHANGED, scope.is_not(None), or_(other, earlier))


async def definitions_of(connection: AsyncConnection, rows: list[Any]) -> dict[str, Any]:
    """The current definitions of the keys that the value entries of a page name."""
    keys = {
        change["key"]
        for row in rows
        if row.action == CHANGED
        for change in row.details.get("changes", [])
    }
    if not keys:
        return {}
    statement = select(field_definition).where(field_definition.c.key.in_(sorted(keys)))
    return {row.key: row for row in await connection.execute(statement)}


def _display(definition: Any, value: Any) -> Any:
    if value is None or definition.type not in (
        FieldType.SINGLE_SELECT.value,
        FieldType.MULTI_SELECT.value,
    ):
        return value
    labels = {option["id"]: option["label"] for option in definition.settings.get("options", [])}
    if isinstance(value, list):
        return [labels.get(item, REMOVED_OPTION) for item in value]
    return labels.get(value, REMOVED_OPTION)


def value_items(details: dict[str, Any], definitions: dict[str, Any]) -> list[dict[str, Any]]:
    """The items of one shown entry, with the current label of each field."""
    items = []
    for change in details.get("changes", []):
        definition = definitions.get(change["key"])
        if definition is None:
            continue  # CF-09: definitions are never deleted, so this does not happen
        shown = definition.state == FieldState.ACTIVE.value and not change.get("edited", False)
        items.append(
            {
                "key": definition.key,
                "label": definition.label,
                "values_shown": shown,
                "before": _display(definition, change.get("before")) if shown else None,
                "after": _display(definition, change.get("after")) if shown else None,
            }
        )
    return items
