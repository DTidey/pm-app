"""Custom field values on tasks (packet 086, spec 065 sections d and f, ARCHITECTURE.md 5.2).

- Write: the named definitions FOR SHARE after the projects and before the board columns and the
  task row (spec 065 section f, lock order). A field edit holds its row FOR NO KEY UPDATE, so a
  value write never stores an option that a committed edit removed.
- C (AC-25 rules 16 and 17): an unknown key, a retired field and a key of another project get one
  `422 field_key_not_available` answer. It names the key that the request sent, nothing more.
- C (AC-25 rule 18): one invalid value rejects the whole update.
- P (ARCHITECTURE.md 5.2): the SQL changes only the named keys, `custom_values || :set - :cleared`.
- C (CF-12): one `task.custom_values_changed` entry for each key scope (spec 065 section d). Long
  text records an edit without the old or new text.
- C (CF-17, DEC-28.1): a project move removes the source project's values. The values go to the
  administrator audit only, and the log line of that audit row holds no value.
- Packet 094 (CF-08, AC-26 rule 6): a new selection in a person field names an enabled user. A
  stored person stays valid after a suspension. The check reads the `user` rows without a lock:
  a suspension is an access change (`disclosure_revision` FOR UPDATE), so it never overlaps a
  value write, which holds that row FOR SHARE.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import ColumnElement, Text, literal, select
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.auth.models import user
from pm.common.problems import ConflictError, field_key_not_available, field_value_not_valid
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_task_activity
from pm.modules.fields.enums import (
    ACTIVE_CHANGE_STATES,
    ChangeState,
    FieldState,
    FieldType,
    RecordType,
    Tier,
)
from pm.modules.fields.models import field_change, field_definition
from pm.modules.fields.values import ValueNotValid, normalise
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import FieldValue, PersonRef
from pm.policy.actor import Actor
from pm.policy.write import Timeouts

REMOVED_AUDIT_ACTION = "task.custom_values_removed"
# Packet 110 (spec 065 section j, "CF-10 job on a large field"): a write with custom values waits
# at most 2 seconds for each lock, for example the definition row that a CF-10 job holds FOR
# UPDATE. The lock timeout is retryable, so the last attempt answers 503.
VALUE_TIMEOUTS = Timeouts(lock="2s", statement="30s")


def value_timeouts(custom_values: dict[str, Any] | None) -> Timeouts | None:
    """The timeouts of a task write: the value bound when it names custom values, else none."""
    return VALUE_TIMEOUTS if custom_values else None


@dataclass(frozen=True)
class ValueChange:
    """One key whose stored value changes. None is empty (an absent key)."""

    definition: Any
    before: Any
    after: Any


@dataclass(frozen=True)
class ValuePlan:
    """The keys to set and to clear, and the changes for the activity."""

    set: dict[str, Any] = field(default_factory=dict)
    cleared: list[str] = field(default_factory=list)
    changes: list[ValueChange] = field(default_factory=list)


NO_CHANGE = ValuePlan()


async def lock_definitions(connection: AsyncConnection, keys: list[str]) -> dict[str, Any]:
    """The definitions of the named keys FOR SHARE, in ID order (DEC-29.4: no deadlock between two
    writes). A missing key is absent from the answer."""
    if not keys:
        return {}
    statement = (
        select(field_definition)
        .where(field_definition.c.key.in_(sorted(set(keys))))
        .order_by(field_definition.c.id)
        .with_for_update(read=True)
    )
    return {row.key: row for row in await connection.execute(statement)}


def _available(
    row: Any, project_id: uuid.UUID | None, record_type: RecordType = RecordType.TASK
) -> bool:
    """An active field of the record type: of the organisation, or of the record's own project
    (CF-07, CF-09). Packet 168: projects and risks/issues use the same rule."""
    if row is None or row.record_type != record_type.value:
        return False
    if row.state != FieldState.ACTIVE.value:
        return False
    return bool(row.tier == Tier.ORGANISATION.value or row.project_id == project_id)


def _normalised(row: Any, raw: Any) -> Any:
    try:
        return normalise(FieldType(row.type), row.settings, raw)
    except ValueNotValid:
        raise ConflictError(field_value_not_valid(row.key, row.label)) from None


def same_value(new: Any, old: Any) -> bool:
    """Packet 086 round 2: an equal value writes nothing. A boolean never equals a number, `1`
    equals a stored `1.0`, and a multi-select with the same options in another order is the same
    set of options."""
    if isinstance(new, bool) or isinstance(old, bool):
        return isinstance(new, bool) and isinstance(old, bool) and new == old
    if isinstance(new, list) and isinstance(old, list):
        return len(new) == len(old) and set(map(str, new)) == set(map(str, old))
    return bool(new == old)


def plan_values(
    definitions: dict[str, Any],
    project_id: uuid.UUID | None,
    requested: dict[str, Any],
    stored: dict[str, Any],
    record_type: RecordType = RecordType.TASK,
) -> ValuePlan:
    """Check every key first, then every value (AC-25 rules 17 and 18). Keys in sorted order, so
    the answer does not depend on the order of the body. Unchanged values change nothing. Packet
    168: `record_type` names the record of the values (CF-02)."""
    keys = sorted(requested)
    for key in keys:
        if not _available(definitions.get(key), project_id, record_type):
            raise ConflictError(field_key_not_available(key))
    plan = ValuePlan()
    for key in keys:
        row = definitions[key]
        after = None if requested[key] is None else _normalised(row, requested[key])
        before = stored.get(key)
        if same_value(after, before):
            continue
        if after is None:
            plan.cleared.append(key)
        else:
            plan.set[key] = after
        plan.changes.append(ValueChange(row, before, after))
    return plan


def _new_people(change: ValueChange) -> set[str]:
    """The people that a person value change selects anew: not in the stored value of the key."""
    if change.definition.type != FieldType.PERSON.value or change.after is None:
        return set()
    return set(change.after) - set(change.before or [])


async def check_people(connection: AsyncConnection, plan: ValuePlan) -> None:
    """CF-08 (C), AC-26 rule 6: every new selection names an existing enabled user. An unknown
    and a suspended user get the same answer, which names the field only. Keys in plan order."""
    wanted = {person for change in plan.changes for person in _new_people(change)}
    if not wanted:
        return
    statement = select(user.c.id).where(
        user.c.id.in_(sorted(uuid.UUID(person) for person in wanted)), user.c.suspended.is_(False)
    )
    enabled = {str(found) for found in (await connection.scalars(statement))}
    for change in plan.changes:
        if not _new_people(change) <= enabled:
            row = change.definition
            raise ConflictError(field_value_not_valid(row.key, row.label))


def values_expression(
    plan: ValuePlan, column: ColumnElement[Any] = task.c.custom_values
) -> ColumnElement[Any]:
    """P (ARCHITECTURE.md 5.2): only the named keys change. Code never writes the whole object.
    Packet 168: `column` is the `custom_values` column of the record."""
    expression: ColumnElement[Any] = column
    if plan.set:
        expression = expression.op("||")(literal(plan.set, JSONB))
    if plan.cleared:
        expression = expression.op("-")(literal(plan.cleared, ARRAY(Text)))
    return expression


def _item(change: ValueChange) -> dict[str, Any]:
    row = change.definition
    item: dict[str, Any] = {"key": row.key, "field_id": str(row.id)}
    if row.type == FieldType.LONG_TEXT.value:
        item["edited"] = True  # CF-12 (C): no old text, as for descriptions
    else:
        item.update(before=change.before, after=change.after)
    return item


def _scope(row: Any) -> str | None:
    """Spec 065 section d: the scope of a key at write time. The key alone is not enough,
    because a promotion makes a project key organisation-wide."""
    return None if row.tier == Tier.ORGANISATION.value else str(row.project_id)


async def record_value_activity(
    connection: AsyncConnection, actor: Actor, task_row: Any, plan: ValuePlan
) -> None:
    """One `task.custom_values_changed` entry for each key scope: the organisation fields, then
    the project custom fields. The reader hides an entry of another project scope (AC-25
    rule 23)."""
    scopes: dict[str | None, list[dict[str, Any]]] = {}
    for change in plan.changes:
        scopes.setdefault(_scope(change.definition), []).append(_item(change))
    for scope in sorted(scopes, key=lambda value: value is not None):
        await record_task_activity(
            connection,
            actor_id=actor.user_id,
            action=ActivityAction.TASK_CUSTOM_VALUES_CHANGED,
            task_id=task_row.id,
            project_id=task_row.project_id,
            details={"scope_project_id": scope, "changes": scopes[scope]},
        )


# ---- Read ----


def _readable(project_id: uuid.UUID | None) -> Any:
    organisation = field_definition.c.tier == Tier.ORGANISATION.value
    if project_id is None:
        return organisation
    return organisation | (field_definition.c.project_id == project_id)


async def task_fields(connection: AsyncConnection, task_row: Any) -> list[FieldValue]:
    """C (CF-06, KX-07): every active task field of the task, organisation fields first, then
    the project custom fields of the task's project, each in display order."""
    statement = (
        select(field_definition)
        .where(
            field_definition.c.record_type == RecordType.TASK.value,
            field_definition.c.state == FieldState.ACTIVE.value,
            _readable(task_row.project_id),
        )
        .order_by(
            field_definition.c.tier != Tier.ORGANISATION.value,
            field_definition.c.display_order,
            field_definition.c.id,
        )
    )
    rows = list(await connection.execute(statement))
    values = task_row.custom_values
    people = await _people(connection, rows, values)
    changes = await active_changes(connection, rows)
    return [
        FieldValue(
            field_id=row.id,
            key=row.key,
            tier=Tier(row.tier),
            label=row.label,
            help_text=row.help_text,
            type=FieldType(row.type),
            settings=row.settings,
            display_order=row.display_order,
            value=values.get(row.key),
            people=_shown_people(row, values.get(row.key), people),
            change_state=changes.get(row.id),
        )
        for row in rows
    ]


async def active_changes(
    connection: AsyncConnection, rows: list[Any]
) -> dict[uuid.UUID, ChangeState]:
    """Packet 117: the state of the active CF-10 change of each field, in one query for all
    fields of the task. `uq_field_change_active` allows one active change for each field."""
    if not rows:
        return {}
    statement = select(field_change.c.field_id, field_change.c.state).where(
        field_change.c.field_id.in_([row.id for row in rows]),
        field_change.c.state.in_([state.value for state in ACTIVE_CHANGE_STATES]),
    )
    return {
        found.field_id: ChangeState(found.state) for found in await connection.execute(statement)
    }


async def _people(
    connection: AsyncConnection, rows: list[Any], values: dict[str, Any]
) -> dict[str, PersonRef]:
    """Packet 094 (CF-16, CF-08): the current name and state of each stored person."""
    ids = {
        person
        for row in rows
        if row.type == FieldType.PERSON.value
        for person in values.get(row.key) or []
    }
    return await people_refs(connection, ids)


async def people_refs(connection: AsyncConnection, ids: set[str]) -> dict[str, PersonRef]:
    """The current name and state of each person ID, in one query. Packet 102: the board cards
    use it for every card of one answer."""
    if not ids:
        return {}
    statement = select(user.c.id, user.c.name, user.c.suspended).where(
        user.c.id.in_(sorted(uuid.UUID(person) for person in ids))
    )
    return {
        str(found.id): PersonRef(id=found.id, name=found.name, active=not found.suspended)
        for found in await connection.execute(statement)
    }


def _shown_people(row: Any, stored: Any, people: dict[str, PersonRef]) -> list[PersonRef] | None:
    """The stored people of a person field in value order. None for the other types."""
    if row.type != FieldType.PERSON.value:
        return None
    return [people[person] for person in stored or [] if person in people]


# ---- CF-17: a project move ----


async def source_fields(connection: AsyncConnection, task_row: Any) -> list[Any]:
    """The source project's custom fields on tasks (any state) that hold a value on the task, in
    display order. Organisation fields, also promoted ones, stay (CF-17, DEC-28)."""
    if task_row.project_id is None or not task_row.custom_values:
        return []
    statement = (
        select(field_definition.c.id, field_definition.c.key, field_definition.c.label)
        .where(
            field_definition.c.tier == Tier.PROJECT.value,
            field_definition.c.project_id == task_row.project_id,
            field_definition.c.key.in_(sorted(task_row.custom_values)),
        )
        .order_by(field_definition.c.display_order, field_definition.c.id)
    )
    return list((await connection.execute(statement)).all())


def removal_expression(keys: list[str]) -> ColumnElement[Any]:
    """P (DEC-37.5): `custom_values - :keys`."""
    return task.c.custom_values.op("-")(literal(sorted(keys), ARRAY(Text)))


async def record_removal(
    connection: AsyncConnection,
    actor: Actor,
    locked: Any,
    to_project_id: uuid.UUID | None,
    removed: dict[str, Any],
) -> None:
    """C (CF-17, DEC-28.1): the removed values go to the administrator audit only. The audit log
    line holds the action and the IDs (`log_details=False`, OPS-04). The activity entry holds the
    source project and the keys, never a value (AC-25 rule 23)."""
    ids = {
        "task_id": str(locked.id),
        "from_project_id": str(locked.project_id),
        "to_project_id": None if to_project_id is None else str(to_project_id),
    }
    await write_audit(
        connection,
        REMOVED_AUDIT_ACTION,
        api_operator_account(actor.user_id),
        None,
        {**ids, "values": removed},
        log_details=False,
    )
    await record_task_activity(
        connection,
        actor_id=actor.user_id,
        action=ActivityAction.TASK_CUSTOM_VALUES_REMOVED,
        task_id=locked.id,
        project_id=to_project_id,
        details={"project_id": str(locked.project_id), "keys": sorted(removed)},
    )
