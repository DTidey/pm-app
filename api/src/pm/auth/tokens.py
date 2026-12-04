"""Random tokens and their derived values (SES-01 items 1 and 10, ARCHITECTURE.md 4.1).

The browser holds only random tokens. The database holds only their hashes. Each derived value
has its own prefix, so the session hash, the login handle hash and the CSRF token never match.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

TOKEN_BYTES = 32  # 256 random bits


def new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def _digest(prefix: bytes, token: str) -> bytes:
    return hashlib.sha256(prefix + token.encode("utf-8")).digest()


def session_token_hash(token: str) -> bytes:
    return _digest(b"pm-session:", token)


def login_handle_hash(handle: str) -> bytes:
    return _digest(b"pm-login:", handle)


def csrf_token(session_token: str) -> str:
    """The CSRF token of a session. The SPA can read it. It does not reveal the session token."""
    return base64.urlsafe_b64encode(_digest(b"pm-csrf:", session_token)).decode("ascii")


def same(left: str, right: str) -> bool:
    """Constant-time comparison of two text values."""
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))
