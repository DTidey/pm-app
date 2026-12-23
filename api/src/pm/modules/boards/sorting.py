"""Board Sort by (KX-11, DEC-24, ARCHITECTURE.md 5.3), packet 017: the sort key of each standard
option, the column order and the keyset predicate.

Every order ends with `id` ascending, so ties have one stable order. Empty values come last in
both directions. The client never compares sort keys.

Packet 075: manual order is the rank of the board kind. The project board uses
`project_board_rank`, the team board `team_board_rank` (KX-04, DEC-23).

Packet 097 (CF-15, DEC-27): the custom field sort keys. A custom field value can be empty, so
the keyset predicate of a custom field sort handles the empty group explicitly.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Boolean, ColumnElement, Table, Text, case, cast, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

from pm.auth.models import user
from pm.modules.boards.field_filters import USER_ID_FORM, date_key, number_key
from pm.modules.boards.schemas import BoardOrder, BoardSort, FieldSort, SortDirection
from pm.modules.fields.enums import FieldType
from pm.modules.tasks.enums import Board
from pm.modules.tasks.models import task

# ARCHITECTURE.md 5.3 (P): text sorts use the ICU root collation, case-insensitive. Defined once.
SORT_COLLATION = "und-x-icu"


def sort_key(
    table: Table | Any, sort: BoardSort, board: Board = Board.PROJECT
) -> ColumnElement[Any]:
    """The sort key of an option on `task` or on an alias of it."""
    columns = table.c
    if sort is BoardSort.MANUAL:
        # COLLATE "C", byte order. Each board has its own order (DEC-23).
        rank = columns.team_board_rank if board is Board.TEAM else columns.project_board_rank
        key: ColumnElement[Any] = rank
    elif sort is BoardSort.TASK_ID:
        key = columns.display_number
    elif sort is BoardSort.TITLE:
        key = func.lower(columns.title).collate(SORT_COLLATION)
    elif sort is BoardSort.STATE_ENTERED_AT:
        key = columns.state_entered_at
    else:
        key = columns.updated_at
    return key


def _first_person(table: Table | Any, key: str) -> ColumnElement[Any]:
    """DEC-27 (C): the alphabetically first current display name among the stored people. An
    inactive person keeps a name. A blank name is no name (an account before its first sign-in).
    A value that is not an array is empty, never an error. Only an element that is a JSON string
    in the user-ID form is cast to `uuid`. Any other element names nobody, never an error."""
    value = table.c.custom_values[key]
    array = case((func.jsonb_typeof(value) == "array", value), else_=literal([], JSONB))
    stored = func.jsonb_array_elements(array).table_valued("value")
    element = stored.c.value.op("#>>")(literal([], ARRAY(Text)))
    is_id = (func.jsonb_typeof(stored.c.value) == "string") & element.regexp_match(USER_ID_FORM)
    person = case((is_id, cast(element, UUID(as_uuid=True))))
    name = func.lower(func.nullif(user.c.name, "")).collate(SORT_COLLATION)
    first = (
        select(func.min(name)).select_from(stored.join(user, user.c.id == person)).scalar_subquery()
    )
    return first.collate(SORT_COLLATION)


def field_key(table: Table | Any, field: FieldSort) -> ColumnElement[Any]:
    """CF-15 (C): the sort key of a checked custom field sort (`field.type` is set)."""
    value = table.c.custom_values[field.key]
    if field.type in (FieldType.TEXT, FieldType.URL):
        text = case((func.jsonb_typeof(value) == "string", value.astext))
        return func.lower(text).collate(SORT_COLLATION)
    if field.type is FieldType.NUMBER:
        return number_key(table, field.key)
    if field.type is FieldType.DATE:
        return date_key(table, field.key)
    if field.type is FieldType.CHECKBOX:
        flag = case((func.jsonb_typeof(value) == "boolean", value.astext))
        return cast(flag, Boolean)  # false before true: unchecked first in ascending order
    if field.type is FieldType.SINGLE_SELECT:
        return func.array_position(literal(list(field.options), ARRAY(Text)), value.astext)
    if field.type is FieldType.PERSON:
        return _first_person(table, field.key)
    raise ValueError(f"not a sortable field type: {field.type}")  # checked before the query


def order_key(table: Table | Any, order: BoardOrder, board: Board) -> ColumnElement[Any]:
    """The sort key of a standard sort or of a custom field sort."""
    if order.field is not None:
        return field_key(table, order.field)
    return sort_key(table, order.sort, board)


def column_order(order: BoardOrder, board: Board = Board.PROJECT) -> list[Any]:
    """ORDER BY of a column: the sort key in its direction, empty values last, then `id`."""
    key = order_key(task, order, board)
    directed = key.desc() if order.direction is SortDirection.DESC else key.asc()
    return [directed.nulls_last(), task.c.id.asc()]


def after_anchor(
    order: BoardOrder, anchor_id: uuid.UUID, board: Board = Board.PROJECT
) -> ColumnElement[bool]:
    """The keyset predicate: the cards after the anchor card in the column order.

    The anchor's sort key is read in the same statement, so the cursor holds no rank and no sort
    value. None of the standard sort keys can be empty (they are NOT NULL), so their predicate
    has no empty-value branch. Packet 097: a custom field key can be empty, and empty values come
    last in both directions (CF-15, ARCHITECTURE.md 5.3):

    - anchor with a value: a later value, the same value with a later `id`, or any empty value
    - anchor without a value: an empty value with a later `id`.
    """
    anchor = task.alias("anchor")
    anchor_key = (
        select(order_key(anchor, order, board)).where(anchor.c.id == anchor_id).scalar_subquery()
    )
    key = order_key(task, order, board)
    beyond = key < anchor_key if order.direction is SortDirection.DESC else key > anchor_key
    same = (key == anchor_key) & (task.c.id > anchor_id)
    if order.field is None:
        return beyond | same
    empty_after = key.is_(None) & (task.c.id > anchor_id)
    return (anchor_key.is_not(None) & (beyond | same | key.is_(None))) | (
        anchor_key.is_(None) & empty_after
    )
