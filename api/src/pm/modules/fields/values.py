"""The value part of the field type registry (packet 086, spec 065 section f, ARCHITECTURE.md 5.2).

One normaliser for each type. It returns the stored JSON value (the encoding of ARCHITECTURE.md
5.2) or raises `ValueNotValid`. CF-11 (C) gives the limits. Nothing is truncated or rounded: a
value over a limit is refused (01 section 12.1, AT-37).

- text 500, long text 10,000, URL 2,000 characters with `http` or `https` only
- number within +-10^15 with at most 6 decimal places, stored as a JSON number
- date `YYYY-MM-DD`
- single-select: one active option ID. Multi-select: distinct option IDs of the field
- checkbox: true or false
- person: I3-13. Until then every person value is refused (`PersonValuesNotAvailable`).

A JSON `null` is not a value: the caller treats it as "clear the key" (an absent key is empty).
"""

from __future__ import annotations

import datetime
import math
import re
import urllib.parse
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from typing import Any

from pm.common.text import storable_text
from pm.modules.fields.enums import FieldType

TEXT_MAX = 500
LONG_TEXT_MAX = 10_000
URL_MAX = 2_000
NUMBER_LIMIT = Decimal(10) ** 15
NUMBER_DECIMALS_MAX = 6
URL_SCHEMES = frozenset({"http", "https"})
DATE_FORM = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)  # round 2: only YYYY-MM-DD


class ValueNotValid(ValueError):
    """The value does not fit the type, the settings or a CF-11 limit."""


class PersonValuesNotAvailable(ValueError):
    """Person values come with I3-13 (picker, enabled users, CF-16)."""


def _text(raw: Any, limit: int) -> str:
    # An empty string is no value: the client sends null to clear the key.
    if not isinstance(raw, str) or not raw or len(raw) > limit:
        raise ValueNotValid()
    try:
        return storable_text(raw)  # JSONB text cannot hold NUL or an unpaired surrogate
    except ValueError:
        raise ValueNotValid() from None


def _plain(raw: Any) -> str:
    return _text(raw, TEXT_MAX)


def _long(raw: Any) -> str:
    return _text(raw, LONG_TEXT_MAX)


def _url(raw: Any) -> str:
    value = _text(raw, URL_MAX)
    try:
        parts = urllib.parse.urlsplit(value)
    except ValueError:
        raise ValueNotValid() from None
    if parts.scheme.lower() not in URL_SCHEMES or not parts.hostname:
        raise ValueNotValid()
    # Round 2: no whitespace and no control character anywhere (a URL has none of them).
    if any(char.isspace() or ord(char) < 0x20 or 0x7F <= ord(char) < 0xA0 for char in value):
        raise ValueNotValid()
    return value


def _number(raw: Any) -> int | float:
    # bool is an int in Python, but it is not a number value.
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        raise ValueNotValid()
    if isinstance(raw, float) and not math.isfinite(raw):
        raise ValueNotValid()
    try:
        exact = Decimal(str(raw))
    except InvalidOperation:
        raise ValueNotValid() from None
    exponent = exact.normalize().as_tuple().exponent
    decimals = -exponent if isinstance(exponent, int) and exponent < 0 else 0
    if abs(exact) > NUMBER_LIMIT or decimals > NUMBER_DECIMALS_MAX:
        raise ValueNotValid()
    return raw


def _date(raw: Any) -> str:
    if not isinstance(raw, str) or DATE_FORM.fullmatch(raw) is None:
        raise ValueNotValid()
    try:
        return datetime.date.fromisoformat(raw).isoformat()
    except ValueError:
        raise ValueNotValid() from None


def _checkbox(raw: Any) -> bool:
    if not isinstance(raw, bool):
        raise ValueNotValid()
    return raw


def option_ids(settings: dict[str, Any]) -> list[str]:
    """The option IDs of a select field, in option order. Packet 084 keeps no retired option."""
    return [option["id"] for option in settings.get("options", [])]


def _single(raw: Any, settings: dict[str, Any]) -> str:
    if not isinstance(raw, str) or raw not in option_ids(settings):
        raise ValueNotValid()
    return raw


def _multi(raw: Any, settings: dict[str, Any]) -> list[str]:
    if not isinstance(raw, list) or not raw:
        raise ValueNotValid()  # an empty list is no value: the client sends null to clear
    known = set(option_ids(settings))
    if any(not isinstance(item, str) or item not in known for item in raw):
        raise ValueNotValid()
    if len(set(raw)) != len(raw):
        raise ValueNotValid()  # spec 065 section f (New): no duplicates
    return list(raw)


def _person(_raw: Any) -> Any:
    raise PersonValuesNotAvailable()


SIMPLE: dict[FieldType, Callable[[Any], Any]] = {
    FieldType.TEXT: _plain,
    FieldType.LONG_TEXT: _long,
    FieldType.URL: _url,
    FieldType.NUMBER: _number,
    FieldType.DATE: _date,
    FieldType.CHECKBOX: _checkbox,
    FieldType.PERSON: _person,
}


def normalise(field_type: FieldType, settings: dict[str, Any], raw: Any) -> Any:
    """The stored value of `raw` for a field of this type and these settings."""
    if field_type is FieldType.SINGLE_SELECT:
        return _single(raw, settings)
    if field_type is FieldType.MULTI_SELECT:
        return _multi(raw, settings)
    return SIMPLE[field_type](raw)
