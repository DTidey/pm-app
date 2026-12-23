"""The custom field query parameters `cf.<key>`, `cf.<key>.from` and `cf.<key>.to` (packet 097,
spec 065 section f, CF-13, CF-15).

Only the boards accept them. My tasks and search offer no custom field filter or sort (AT-97,
DEC-24, CF-13), so `refuse_field_params()` gives them a 422 for any of them. The 422 has the
shape of every query parameter refusal: FastAPI's validation answer.
"""

from __future__ import annotations

from collections.abc import Iterable

from fastapi import Request
from fastapi.exceptions import RequestValidationError

FIELD_PREFIX = "cf."


def invalid(name: str, message: str) -> RequestValidationError:
    """The 422 of one query parameter, as `RequestValidationError` renders it."""
    return RequestValidationError([{"type": "value_error", "loc": ("query", name), "msg": message}])


def field_names(names: Iterable[str]) -> list[str]:
    return [name for name in names if name.startswith(FIELD_PREFIX)]


def refuse_field_params(request: Request) -> None:
    """AT-97: a `cf.` parameter or a `sort=cf.<key>` on a list without custom field filters and
    sorts gets 422. It is never ignored, so a client never believes that it filtered."""
    found = field_names(request.query_params.keys())
    if found:
        raise invalid(found[0], "custom field filters are not available here")
    if any(sort.startswith(FIELD_PREFIX) for sort in request.query_params.getlist("sort")):
        raise invalid("sort", "custom field sorts are not available here")
