"""Custom values on projects and risks/issues (packet 168, I4-15b of spec 147 section f).

One record adapter for each record type over the shared registry and value checks of
`task_values.py` (P, ARCHITECTURE.md 5.2): the same limits, the same refusal of a retired, unknown
or foreign key, and the atomic update (C, CF-11, AC-25 rules 16 to 18).

- Projects: organisation project fields only. CF-02 (C): no project custom field on the project
  record, so the project of the availability check is None.
- Risks/issues: organisation risk/issue fields and the project custom fields on risks/issues of
  the risk/issue's own project (C, AC-24, AC-25 rule 17).
- C (CF-05): a create and the next ordinary edit need a value for each active organisation field
  with "required when created". A missing value gets `422 field_value_not_valid` with the key.
  Archive, restore, access, ownership, PUB-01 and the RAG route never call this (Decision 14).
- C (CF-12): one history entry for each changed field, with the key, the before and after values,
  the actor and the time. Long text records an edit without the old or new text.
- Reads: `record_field_values()` builds the value response from `readable_fields()`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.common.problems import ConflictError, field_value_not_valid
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_owner_activities
from pm.modules.fields.enums import FieldState, FieldType, RecordType, Tier
from pm.modules.fields.models import field_definition
from pm.modules.fields.schemas import RecordFieldValue
from pm.modules.fields.task_values import (
    ValueChange,
    ValuePlan,
    active_changes,
    check_people,
    people_refs,
    plan_values,
)
from pm.modules.projects.models import project
from pm.modules.risks_issues.models import risk_issue
from pm.policy.actor import Actor


@dataclass(frozen=True)
class RecordAdapter:
    """What differs between the record types: the column and the history action."""

    record_type: RecordType
    column: ColumnElement[Any]
    action: ActivityAction


PROJECT_VALUES = RecordAdapter(
    RecordType.PROJECT, project.c.custom_values, ActivityAction.PROJECT_CUSTOM_VALUES_CHANGED
)
RISK_ISSUE_VALUES = RecordAdapter(
    RecordType.RISK_ISSUE,
    risk_issue.c.custom_values,
    ActivityAction.RISK_ISSUE_CUSTOM_VALUES_CHANGED,
)
ADAPTERS = {adapter.record_type: adapter for adapter in (PROJECT_VALUES, RISK_ISSUE_VALUES)}


# ---- Write ----


async def required_fields(connection: AsyncConnection, record_type: RecordType) -> list[Any]:
    """CF-05 (C): the active organisation fields of the record type with "required when created",
    in key order. No lock: the flag is a definition setting, not a value. A flag that commits
    during the write orders the write before the flag."""
    statement = (
        select(field_definition.c.key, field_definition.c.label)
        .where(
            field_definition.c.record_type == record_type.value,
            field_definition.c.tier == Tier.ORGANISATION.value,
            field_definition.c.state == FieldState.ACTIVE.value,
            field_definition.c.required_on_create.is_(True),
        )
        .order_by(field_definition.c.key)
    )
    return list(await connection.execute(statement))


def _after_keys(stored: dict[str, Any], plan: ValuePlan) -> set[str]:
    return (set(stored) | set(plan.set)) - set(plan.cleared)


async def check_required(
    connection: AsyncConnection, record_type: RecordType, stored: dict[str, Any], plan: ValuePlan
) -> None:
    """CF-05 (C): after the write, every required field holds a value. The first missing key in
    key order gets `422 field_value_not_valid` with its key and label."""
    present = _after_keys(stored, plan)
    for row in await required_fields(connection, record_type):
        if row.key not in present:
            raise ConflictError(field_value_not_valid(row.key, row.label))


async def plan_record_values(
    connection: AsyncConnection,
    adapter: RecordAdapter,
    project_id: uuid.UUID | None,
    definitions: dict[str, Any],
    requested: dict[str, Any],
    stored: dict[str, Any],
) -> ValuePlan:
    """The plan of a create or an ordinary edit, against the definitions that the caller locked
    FOR SHARE (`lock_definitions()`). `project_id` is the project of a risk/issue, or None for a
    project (CF-02). Key checks, value checks, the enabled-user check (CF-08), then CF-05."""
    plan = plan_values(definitions, project_id, requested, stored, adapter.record_type)
    await check_people(connection, plan)
    await check_required(connection, adapter.record_type, stored, plan)
    return plan


def history_item(change: ValueChange) -> dict[str, Any]:
    """CF-12 (C): the key, the field and the before and after values. Long text: an edit event
    without the old or new text."""
    row = change.definition
    item: dict[str, Any] = {"key": row.key, "field_id": str(row.id)}
    if row.type == FieldType.LONG_TEXT.value:
        item["edited"] = True
    else:
        item.update(before=change.before, after=change.after)
    return item


async def record_value_history(
    connection: AsyncConnection,
    actor_id: uuid.UUID,
    adapter: RecordAdapter,
    record: tuple[uuid.UUID, uuid.UUID | None],
    plan: ValuePlan,
) -> None:
    """One history entry for each changed field, in key order. `record` is the project ID and
    the risk/issue ID (None for a project)."""
    project_id, risk_issue_id = record
    entries = [(project_id, risk_issue_id, history_item(change)) for change in plan.changes]
    await record_owner_activities(connection, actor_id, adapter.action, entries)


def changed_keys(plan: ValuePlan) -> list[str]:
    """The changed field keys for `project.changed`. The hub keeps them in the check, so a
    Portfolio viewer skips a change of "Contributors only" fields alone (AC-27 rule 9)."""
    return [change.definition.key for change in plan.changes]


# ---- Read ----


async def record_field_values(
    connection: AsyncConnection,
    actor: Actor,
    rows: list[Any],
    records: list[dict[str, Any]],
) -> list[list[RecordFieldValue]]:
    """The value response of each record, from the `readable_fields()` rows. One people query
    and one change state query for all records of one answer."""
    ids = {
        person
        for values in records
        for row in rows
        if row.type == FieldType.PERSON.value
        for person in values.get(row.key) or []
    }
    people = await people_refs(connection, ids)
    changes = await active_changes(connection, rows) if actor.is_contributor else {}
    return [[_value(actor, row, values, people, changes) for row in rows] for values in records]


def _value(
    actor: Actor, row: Any, values: dict[str, Any], people: dict[str, Any], changes: dict[Any, Any]
) -> RecordFieldValue:
    stored = values.get(row.key)
    shown = None
    if row.type == FieldType.PERSON.value:
        shown = [people[person] for person in stored or [] if person in people]
    return RecordFieldValue(
        field_id=row.id,
        key=row.key,
        tier=Tier(row.tier),
        label=row.label,
        help_text=row.help_text if actor.is_contributor else None,
        type=FieldType(row.type),
        settings=row.settings,
        display_order=row.display_order,
        required_on_create=row.required_on_create,
        value=stored,
        people=shown,
        change_state=changes.get(row.id),
    )


# ---- History read ----


def _named_ids(item: dict[str, Any]) -> list[str]:
    """The option or person IDs in the before and after values of one item."""
    found: list[str] = []
    for value in (item.get("before"), item.get("after")):
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, list):
            found.extend(part for part in value if isinstance(part, str))
    return found


def _option_labels(row: Any) -> dict[str, str]:
    return {option["id"]: option["label"] for option in row.settings.get("options", [])}


async def history_changes(
    connection: AsyncConnection, items: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """CF-12: the stored history items as `CustomValueChange` inputs, with the current label and
    type of each field and the current labels of the options and people that the values name.
    The readers are the owner and administrators, who read every field of the record."""
    if not items:
        return []
    ids = sorted({uuid.UUID(item["field_id"]) for item in items})
    statement = select(field_definition).where(field_definition.c.id.in_(ids))
    rows = {str(row.id): row for row in await connection.execute(statement)}
    person_ids = {
        part
        for item in items
        if (row := rows.get(item["field_id"])) is not None and row.type == FieldType.PERSON.value
        for part in _named_ids(item)
    }
    people = await people_refs(connection, person_ids)
    return [_history_change(item, rows.get(item["field_id"]), people) for item in items]


def _history_change(item: dict[str, Any], row: Any, people: dict[str, Any]) -> dict[str, Any]:
    field_type = row.type if row is not None else FieldType.TEXT.value
    labels: dict[str, str] = {}
    if row is not None and row.type == FieldType.PERSON.value:
        labels = {part: people[part].name for part in _named_ids(item) if part in people}
    elif row is not None and "options" in row.settings:
        options = _option_labels(row)
        labels = {part: options[part] for part in _named_ids(item) if part in options}
    return {
        "field_id": item["field_id"],
        "key": item["key"],
        "label": row.label if row is not None else item["key"],
        "type": field_type,
        "edited": bool(item.get("edited")),
        "before": item.get("before"),
        "after": item.get("after"),
        "labels": labels,
    }
