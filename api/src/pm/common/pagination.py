"""Opaque keyset cursors (ARCHITECTURE.md 10.2: cursor-based, default 50, at most 200).

A cursor holds a context name and the sort key of the last returned row. The actor already saw
that row, so the cursor needs no signature. A cursor from another context does not decode.

The typed key helpers refuse every value that PostgreSQL cannot compare with the column, so a
forged cursor gives the 400 `invalid_cursor` answer and never a database error (500).
"""

from __future__ import annotations

import base64
import binascii
import json
import uuid
from typing import Any

DEFAULT_LIMIT = 50
MAX_LIMIT = 200
# The largest valid cursor is a teams cursor with a 100-character name of control characters.
# JSON writes each as a 6-byte escape (\u001f), more than the 4 UTF-8 bytes of a non-BMP
# character: 661 JSON bytes, so 882 base64 characters. A test checks every list context.
MAX_CURSOR_LENGTH = 1024
BIGINT_MIN = -(2**63)
BIGINT_MAX = 2**63 - 1
# Bad base64, bad UTF-8 and bad JSON. UnicodeDecodeError and JSONDecodeError are ValueErrors.
DECODE_ERRORS = (binascii.Error, ValueError)


class InvalidCursorError(Exception):
    """The cursor does not decode, or it belongs to another list or archive scope (400)."""

    def __init__(self) -> None:
        super().__init__("invalid_cursor")


def encode_cursor(context: str, key: list[Any]) -> str:
    # Compact UTF-8 JSON: with ensure_ascii, a non-BMP character takes a 12-character escape.
    data = {"c": context, "k": key}
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(cursor: str, context: str) -> list[Any]:
    """Return the key of a cursor of this context. Raise InvalidCursorError otherwise."""
    if not cursor or len(cursor) > MAX_CURSOR_LENGTH:
        raise InvalidCursorError()
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        data = json.loads(raw)
    except DECODE_ERRORS:
        raise InvalidCursorError() from None
    if not isinstance(data, dict) or data.get("c") != context:
        raise InvalidCursorError()
    if not isinstance(data.get("k"), list):
        raise InvalidCursorError()
    key: list[Any] = data["k"]
    return key


def key_parts(key: list[Any], count: int) -> list[Any]:
    """The key with exactly `count` parts."""
    if len(key) != count:
        raise InvalidCursorError()
    return key


def bigint_key(value: Any, minimum: int = BIGINT_MIN) -> int:
    """An int in the signed BIGINT range, at least `minimum`. A bool or a float is refused."""
    if type(value) is not int or not minimum <= value <= BIGINT_MAX:
        raise InvalidCursorError()
    return value


def text_key(value: Any, max_length: int) -> str:
    """Text that a PostgreSQL text column can hold: no NUL, valid UTF-8, at most `max_length`."""
    if type(value) is not str or "\x00" in value or len(value) > max_length:
        raise InvalidCursorError()
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:  # an unpaired surrogate, for example "\ud800"
        raise InvalidCursorError() from None
    return value


def uuid_key(value: Any) -> uuid.UUID:
    if type(value) is not str:
        raise InvalidCursorError()
    try:
        return uuid.UUID(value)
    except ValueError:
        raise InvalidCursorError() from None
