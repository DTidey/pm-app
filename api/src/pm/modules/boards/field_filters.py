"""The SQL of the board custom field filters (packet 097, CF-13, KX-03, spec 065 section f).

The values are in `task.custom_values`, keyed by field key, in the encoding of ARCHITECTURE.md
5.2. An absent key is empty. The filter forms copy the report forms of RCF-01 and RCF-07:

- single-select: one of the selected options (OR)
- multi-select and person: any selected value (OR)
- checkbox: `true` or `false`, as stored
- date and number: an inclusive range. A range excludes the cards with no value (RCF-01).

The option, person and checkbox forms use `@>`, which the GIN index `ix_task_custom_values`
(`jsonb_path_ops`) serves. Every condition narrows a `visible_tasks()` statement (POL-01).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, Numeric, Table, and_, case, cast, func, or_

from pm.modules.boards.schemas import FieldFilter
from pm.modules.fields.enums import FieldType
from pm.modules.tasks.models import task

DATE_COLLATION = "C"  # ISO dates in byte order are in date order
# SQL forms of DATE_FORM and USER_ID_FORM in pm/modules/fields/values.py (test_board_field_forms)
DATE_FORM = "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"  # the stored form of ARCHITECTURE.md 5.2
USER_ID_FORM = "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"


def _typed(
    table: Table | Any, key: str, json_type: str, form: str | None = None
) -> ColumnElement[Any]:
    """The text of the value when its JSON type is `json_type` (and the text has `form`),
    otherwise NULL. A stored value of another JSON type or form is then empty. The CASE keeps
    every later cast on checked text only, so a stored value never raises a cast error."""
    value = table.c.custom_values[key]
    test = func.jsonb_typeof(value) == json_type
    if form is not None:
        test = test & value.astext.regexp_match(form)
    return case((test, value.astext))


def date_key(table: Table | Any, key: str) -> ColumnElement[Any]:
    return _typed(table, key, "string", DATE_FORM).collate(DATE_COLLATION)


def number_key(table: Table | Any, key: str) -> ColumnElement[Any]:
    return cast(_typed(table, key, "number"), Numeric)


def _range(key: ColumnElement[Any], low: Any, high: Any) -> ColumnElement[bool]:
    bounds = []
    if low is not None:
        bounds.append(key >= low)
    if high is not None:
        bounds.append(key <= high)
    return and_(*bounds)


def _contains(key: str, values: list[Any]) -> ColumnElement[bool]:
    custom = task.c.custom_values
    return or_(*(custom.contains({key: found}) for found in values))


def field_condition(field: FieldFilter) -> ColumnElement[bool]:
    """The WHERE condition of one checked filter (`field.type` is set)."""
    if field.type is FieldType.DATE:
        return _range(date_key(task, field.key), field.low, field.high)
    if field.type is FieldType.NUMBER:
        low = Decimal(field.low) if field.low is not None else None
        high = Decimal(field.high) if field.high is not None else None
        return _range(number_key(task, field.key), low, high)
    if field.type is FieldType.SINGLE_SELECT:
        return _contains(field.key, list(field.values))
    if field.type in (FieldType.MULTI_SELECT, FieldType.PERSON):
        return _contains(field.key, [[found] for found in field.values])
    if field.type is FieldType.CHECKBOX:
        return _contains(field.key, [found == "true" for found in field.values])
    raise ValueError(f"not a filterable field type: {field.type}")  # checked before the query
