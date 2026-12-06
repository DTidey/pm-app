"""Board Sort by (KX-11, DEC-24, ARCHITECTURE.md 5.3), packet 017: the sort key of each standard
option, the column order and the keyset predicate.

Every order ends with `id` ascending, so ties have one stable order. Empty values come last in
both directions. The client never compares sort keys.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import ColumnElement, Table, func, select

from pm.modules.boards.schemas import BoardOrder, BoardSort, SortDirection
from pm.modules.tasks.models import task

# ARCHITECTURE.md 5.3 (P): text sorts use the ICU root collation, case-insensitive. Defined once.
SORT_COLLATION = "und-x-icu"


def sort_key(table: Table | Any, sort: BoardSort) -> ColumnElement[Any]:
    """The sort key of an option on `task` or on an alias of it."""
    columns = table.c
    if sort is BoardSort.MANUAL:
        key: ColumnElement[Any] = columns.project_board_rank  # COLLATE "C", byte order
    elif sort is BoardSort.TASK_ID:
        key = columns.display_number
    elif sort is BoardSort.TITLE:
        key = func.lower(columns.title).collate(SORT_COLLATION)
    elif sort is BoardSort.STATE_ENTERED_AT:
        key = columns.state_entered_at
    else:
        key = columns.updated_at
    return key


def column_order(order: BoardOrder) -> list[Any]:
    """ORDER BY of a column: the sort key in its direction, empty values last, then `id`."""
    key = sort_key(task, order.sort)
    directed = key.desc() if order.direction is SortDirection.DESC else key.asc()
    return [directed.nulls_last(), task.c.id.asc()]


def after_anchor(order: BoardOrder, anchor_id: uuid.UUID) -> ColumnElement[bool]:
    """The keyset predicate: the cards after the anchor card in the column order.

    The anchor's sort key is read in the same statement, so the cursor holds no rank and no sort
    value. None of the standard sort keys can be empty (they are NOT NULL), so the predicate needs
    no empty-value branch yet. Custom fields add one (Increment 3).
    """
    anchor = task.alias("anchor")
    anchor_key = (
        select(sort_key(anchor, order.sort)).where(anchor.c.id == anchor_id).scalar_subquery()
    )
    key = sort_key(task, order.sort)
    beyond = key < anchor_key if order.direction is SortDirection.DESC else key > anchor_key
    return beyond | ((key == anchor_key) & (task.c.id > anchor_id))
