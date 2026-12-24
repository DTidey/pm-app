"""The field check of the board custom field filters and sort (packet 097, spec 065 section f).

- C (KX-11, CF-13, CF-06): a team board offers the active organisation task fields only. A
  project board also offers that project's active custom fields, also when they are not on its
  cards (DEC-27).
- P (ARCHITECTURE.md 5.3): the board ignores a retired, unknown or unreadable field. A sort by it
  falls back to the manual order. The answer carries a notice. One answer for every cause, so a
  field of another project and an unknown key look the same (AC-25, AT-72, AT-77).
- C (CF-13, AT-61): text, long text and URL are not filterable. C (CF-15): long text and
  multi-select are not sortable. A filter or sort by an available field of such a type gets 422.
- A selected option that the field does not have gets 422 `invalid_reference`, as an unknown
  team does. A person filter accepts any user ID: a stored inactive person stays a valid value,
  and the board does not tell whether an ID names a user.

The definitions are read in the actor's snapshot, so the check and the cards agree (FL-01).
"""

from __future__ import annotations

import dataclasses
import datetime
import uuid
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.common.field_query import FIELD_PREFIX, invalid
from pm.modules.boards.schemas import BoardFilter, BoardOrder, FieldFilter, FieldNotice, FieldSort
from pm.modules.fields.enums import FieldState, FieldType, RecordType, Tier
from pm.modules.fields.models import field_definition
from pm.modules.fields.values import (
    DATE_FORM,
    NUMBER_DECIMALS_MAX,
    NUMBER_LIMIT,
    USER_ID_FORM,
    option_ids,
)
from pm.policy.actions import Action, FieldRecord, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import InvalidReferenceError

NOT_FILTERABLE = frozenset({FieldType.TEXT, FieldType.LONG_TEXT, FieldType.URL})
NOT_SORTABLE = frozenset({FieldType.LONG_TEXT, FieldType.MULTI_SELECT})
RANGE_TYPES = frozenset({FieldType.DATE, FieldType.NUMBER})
CHECKBOX_VALUES = frozenset({"true", "false"})


@dataclass(frozen=True)
class FieldResolution:
    """The filter and the order that the board applies, and the notice of ignored fields."""

    board_filter: BoardFilter
    order: BoardOrder
    notice: FieldNotice | None


async def _available(
    connection: AsyncConnection, actor: Actor, project: ProjectRecord | None, keys: set[str]
) -> dict[str, Any]:
    """The active task field definitions with these keys that the actor reads on this board."""
    tiers = field_definition.c.tier == Tier.ORGANISATION.value
    if project is not None:
        tiers = tiers | (field_definition.c.project_id == project.id)
    statement = select(field_definition).where(
        field_definition.c.key.in_(sorted(keys)),
        field_definition.c.record_type == RecordType.TASK.value,
        field_definition.c.state == FieldState.ACTIVE.value,
        tiers,
    )
    found: dict[str, Any] = {}
    for row in await connection.execute(statement):
        owner = project if row.project_id is not None else None
        if authorize(actor, Action.FIELD_READ, FieldRecord(owner)):
            found[row.key] = row
    return found


def _number(name: str, raw: str) -> str:
    """A number bound within the CF-11 limits, in one canonical form for the digest."""
    try:
        number = Decimal(raw)
    except InvalidOperation:
        raise invalid(name, "not a number") from None
    if not number.is_finite() or abs(number) > NUMBER_LIMIT:
        raise invalid(name, "not a number within the limits")
    exponent = number.normalize().as_tuple().exponent
    if isinstance(exponent, int) and -exponent > NUMBER_DECIMALS_MAX:
        raise invalid(name, "at most 6 decimal places")
    if number.is_zero():
        return "0"  # `-0`, `0` and `0.000` are one bound, so they share one digest
    return format(number.normalize(), "f")


def _date(name: str, raw: str) -> str:
    if DATE_FORM.fullmatch(raw) is None:
        raise invalid(name, "not a date")
    try:
        return datetime.date.fromisoformat(raw).isoformat()
    except ValueError:
        raise invalid(name, "not a date") from None


def _checked_range(field: FieldFilter, field_type: FieldType) -> FieldFilter:
    name = f"{FIELD_PREFIX}{field.key}"
    if field.values:
        raise invalid(name, "a range filter takes .from and .to only")
    bound = _date if field_type is FieldType.DATE else _number
    low = bound(f"{name}.from", field.low) if field.low is not None else None
    high = bound(f"{name}.to", field.high) if field.high is not None else None
    if low is not None and high is not None:
        reversed_range = (
            low > high if field_type is FieldType.DATE else Decimal(low) > Decimal(high)
        )
        if reversed_range:
            raise invalid(f"{name}.from", "the range starts after its end")
    return FieldFilter(field.key, (), low, high, field_type)


def _checked_values(field: FieldFilter, field_type: FieldType, settings: Any) -> tuple[str, ...]:
    name = f"{FIELD_PREFIX}{field.key}"
    if field.low is not None or field.high is not None:
        raise invalid(name, "a range filter is for date and number fields only")
    if field_type is FieldType.CHECKBOX:
        if not set(field.values) <= CHECKBOX_VALUES:
            raise invalid(name, "true or false")
        return field.values
    if field_type is FieldType.PERSON:
        if any(USER_ID_FORM.fullmatch(found) is None for found in field.values):
            raise invalid(name, "not a user ID")
        return tuple(sorted({str(uuid.UUID(found)) for found in field.values}))
    if not set(field.values) <= set(option_ids(settings)):
        raise InvalidReferenceError()
    return field.values


def _checked_filter(field: FieldFilter, row: Any) -> FieldFilter:
    field_type = FieldType(row.type)
    if field_type in NOT_FILTERABLE:
        raise invalid(f"{FIELD_PREFIX}{field.key}", "this field type is not filterable")
    if field_type in RANGE_TYPES:
        return _checked_range(field, field_type)
    values = _checked_values(field, field_type, row.settings)
    return FieldFilter(field.key, values, None, None, field_type)


def _checked_sort(sort: FieldSort, row: Any) -> FieldSort:
    field_type = FieldType(row.type)
    if field_type in NOT_SORTABLE:
        raise invalid("sort", "this field type is not sortable")
    options = tuple(option_ids(row.settings)) if field_type is FieldType.SINGLE_SELECT else ()
    return FieldSort(sort.key, field_type, options)


async def resolve_fields(
    connection: AsyncConnection,
    actor: Actor,
    project: ProjectRecord | None,
    board_filter: BoardFilter,
    order: BoardOrder,
) -> FieldResolution:
    """The checked custom field filters and sort of a board request. `project` is the project of
    a project board, None for a team board."""
    keys = {field.key for field in board_filter.fields}
    if order.field is not None:
        keys.add(order.field.key)
    if not keys:
        return FieldResolution(board_filter, order, None)
    rows = await _available(connection, actor, project, keys)
    checked = tuple(_checked_filter(f, rows[f.key]) for f in board_filter.fields if f.key in rows)
    sort = order.field
    sort_reset = sort is not None and sort.key not in rows
    if sort is not None:
        checked_sort = None if sort_reset else _checked_sort(sort, rows[sort.key])
        order = dataclasses.replace(order, field=checked_sort) if checked_sort else BoardOrder()
    ignored = sorted(keys - set(rows))
    notice = FieldNotice(keys=ignored, sort_reset=sort_reset) if ignored else None
    return FieldResolution(dataclasses.replace(board_filter, fields=checked), order, notice)
