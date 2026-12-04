"""Opaque keyset cursors (ARCHITECTURE.md 10.2: cursor-based, default 50, at most 200).

A cursor holds a context name and the sort key of the last returned row. The actor already saw
that row, so the cursor needs no signature. A cursor from another context does not decode.
"""

from __future__ import annotations

import base64
import binascii
import json
from typing import Any

DEFAULT_LIMIT = 50
MAX_LIMIT = 200
MAX_CURSOR_LENGTH = 1024
# Bad base64, bad UTF-8 and bad JSON. UnicodeDecodeError and JSONDecodeError are ValueErrors.
DECODE_ERRORS = (binascii.Error, ValueError)


class InvalidCursorError(Exception):
    """The cursor does not decode, or it belongs to another list or archive scope (400)."""

    def __init__(self) -> None:
        super().__init__("invalid_cursor")


def encode_cursor(context: str, key: list[Any]) -> str:
    raw = json.dumps({"c": context, "k": key}, separators=(",", ":")).encode()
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
