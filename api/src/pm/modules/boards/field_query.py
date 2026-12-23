"""The request form of the board custom field filters and sort (packet 097, spec 065 section f).

- `cf.<key>`: option IDs, user IDs or `true`/`false`, repeated for several values (OR, KX-03).
- `cf.<key>.from` and `cf.<key>.to`: an inclusive date or number range, once each.
- `sort=cf.<key>`: a sort by the field (CF-15).

This module checks only the form. The board checks the field and the values against the
definition in the snapshot (`field_resolve.py`). Decision 13: at most 10 custom field filters for
each request. An 11th is refused, never dropped.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from starlette.datastructures import QueryParams

from pm.common.field_query import FIELD_PREFIX, field_names, invalid
from pm.modules.boards.schemas import FieldFilter, FieldSort
from pm.modules.fields.enums import KEY_PATTERN, OPTIONS_MAX

FIELD_FILTERS_MAX = 10  # Decision 13 (spec 065)
FIELD_VALUES_MAX = OPTIONS_MAX  # every option of one select field (CF-11)
RANGE_TEXT_MAX = 40  # a date or a number of CF-11 fits in far fewer characters
_KEY = KEY_PATTERN.removeprefix("^").removesuffix("$")
_NAME = re.compile(rf"cf\.({_KEY})(?:\.(from|to))?")
_SORT = re.compile(rf"cf\.({_KEY})")


def _one(params: QueryParams, name: str) -> str:
    found = params.getlist(name)
    if len(found) != 1 or not found[0] or len(found[0]) > RANGE_TEXT_MAX:
        raise invalid(name, "one range bound")
    return found[0]


def _values(params: QueryParams, name: str) -> tuple[str, ...]:
    found = params.getlist(name)
    if len(found) > FIELD_VALUES_MAX:
        raise invalid(name, f"at most {FIELD_VALUES_MAX} values")
    if any(not value or len(value) > RANGE_TEXT_MAX for value in found):
        raise invalid(name, "not a value of this field")
    return tuple(sorted(set(found)))


def _keys(names: Iterable[str]) -> list[str]:
    keys: list[str] = []
    for name in names:
        matched = _NAME.fullmatch(name)
        if matched is None:
            raise invalid(name, "not a custom field filter")
        if matched.group(1) not in keys:
            keys.append(matched.group(1))
    return keys


def field_filters(params: QueryParams) -> tuple[FieldFilter, ...]:
    """The custom field filters of the request, sorted by key. One filter for each key."""
    keys = _keys(field_names(params.keys()))
    if len(keys) > FIELD_FILTERS_MAX:
        raise invalid(FIELD_PREFIX, f"at most {FIELD_FILTERS_MAX} custom field filters")
    filters: list[FieldFilter] = []
    for key in sorted(keys):
        name = f"{FIELD_PREFIX}{key}"
        low = _one(params, f"{name}.from") if f"{name}.from" in params else None
        high = _one(params, f"{name}.to") if f"{name}.to" in params else None
        values = _values(params, name)
        if values and (low is not None or high is not None):
            raise invalid(name, "values or a range, not both")
        filters.append(FieldFilter(key, values, low, high))
    return tuple(filters)


def field_sort(sort: str) -> FieldSort | None:
    """`sort=cf.<key>`, or None for a standard sort."""
    if not sort.startswith(FIELD_PREFIX):
        return None
    matched = _SORT.fullmatch(sort)
    if matched is None:
        raise invalid("sort", "not a custom field sort")
    return FieldSort(matched.group(1))
