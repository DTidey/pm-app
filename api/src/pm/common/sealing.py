"""Sealed cursors: encrypted and authenticated, opaque to the client (ARCHITECTURE.md 5.3,
"Pagination"), packet 017.

Standard library primitives only (no new dependency, DEC-11). Encrypt-then-MAC:
- two sub-keys from the process key: HMAC-SHA256(key, "pm.cursor.enc") and (key, "pm.cursor.mac")
- encryption: HMAC-SHA256 as a pseudorandom function in counter mode over a 16-byte random nonce,
  XOR the JSON payload
- authentication: HMAC-SHA256 over the version byte, the nonce and the cipher text.

`open()` checks the tag with `hmac.compare_digest()` before it decrypts anything. The key is
random for each process (DEC-28.6: one API process), so a restart makes every cursor invalid and
the client reloads the column.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import secrets
from typing import Any

from pm.common.pagination import MAX_CURSOR_LENGTH, InvalidCursorError

VERSION = b"\x01"
KEY_BYTES = 32
NONCE_BYTES = 16
TAG_BYTES = 32
BLOCK_BYTES = hashlib.sha256().digest_size


def _sub_key(key: bytes, label: bytes) -> bytes:
    return hmac.digest(key, label, "sha256")


def _key_stream(key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = (length + BLOCK_BYTES - 1) // BLOCK_BYTES
    stream = b"".join(
        hmac.digest(key, nonce + counter.to_bytes(4, "big"), "sha256") for counter in range(blocks)
    )
    return stream[:length]


def _xor(data: bytes, stream: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data, stream, strict=True))


class CursorSealer:
    """Seals and opens cursor payloads (JSON objects) with one key."""

    def __init__(self, key: bytes) -> None:
        if len(key) != KEY_BYTES:
            raise ValueError("the cursor key must have 32 bytes")
        self._enc = _sub_key(key, b"pm.cursor.enc")
        self._mac = _sub_key(key, b"pm.cursor.mac")

    @classmethod
    def random(cls) -> CursorSealer:
        return cls(secrets.token_bytes(KEY_BYTES))

    def seal(self, payload: dict[str, Any]) -> str:
        plain = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        nonce = secrets.token_bytes(NONCE_BYTES)
        cipher = _xor(plain, _key_stream(self._enc, nonce, len(plain)))
        tag = hmac.digest(self._mac, VERSION + nonce + cipher, "sha256")
        token = base64.urlsafe_b64encode(VERSION + nonce + cipher + tag)
        return token.decode("ascii").rstrip("=")

    def open(self, token: str) -> dict[str, Any]:
        """The payload of a cursor that this key sealed. InvalidCursorError (400) otherwise."""
        if not token or len(token) > MAX_CURSOR_LENGTH or not token.isascii():
            raise InvalidCursorError()
        try:
            padded = token + "=" * (-len(token) % 4)
            raw = base64.b64decode(padded, altchars=b"-_", validate=True)
        except binascii.Error, ValueError:
            raise InvalidCursorError() from None
        if len(raw) < 1 + NONCE_BYTES + TAG_BYTES or raw[:1] != VERSION:
            raise InvalidCursorError()
        nonce, cipher, tag = (
            raw[1 : 1 + NONCE_BYTES],
            raw[1 + NONCE_BYTES : -TAG_BYTES],
            raw[-TAG_BYTES:],
        )
        expected = hmac.digest(self._mac, VERSION + nonce + cipher, "sha256")
        if not hmac.compare_digest(tag, expected):
            raise InvalidCursorError()
        payload = json.loads(_xor(cipher, _key_stream(self._enc, nonce, len(cipher))))
        if not isinstance(payload, dict):
            raise InvalidCursorError()
        return payload
