"""CSRF protection for cookie requests (ARCHITECTURE.md 4.1 and 14).

Every request with a state-changing method, on every path, needs both:
- exactly one `Origin` header, equal to the one origin of the service in canonical form
- exactly one `X-PM-CSRF-Token` header, equal to the token of the session cookie.
A middleware, not a route dependency, so a new route cannot forget the check.
Packet 051 (DEC-48): the session dependency checks the token of a read (`dependencies.py`).
"""

from __future__ import annotations

from starlette.datastructures import Headers
from starlette.requests import cookie_parser
from starlette.types import ASGIApp, Receive, Scope, Send

from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token, same
from pm.common.problems import CSRF_REJECTED, problem
from pm.config import canonical_origin

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})
CSRF_HEADER = "x-pm-csrf-token"


def _single(headers: Headers, name: str) -> str | None:
    values = headers.getlist(name)
    return values[0] if len(values) == 1 else None


def _origin_matches(origin: str | None, allowed_origin: str) -> bool:
    """Compare canonical forms. Browsers send the canonical form. Other forms of the same
    origin pass too, and anything that is not an origin fails."""
    if origin is None:
        return False
    try:
        return canonical_origin(origin) == allowed_origin
    except ValueError:
        return False


def origin_allowed(headers: Headers, allowed_origin: str) -> bool:
    """Exactly one `Origin` header, equal to the service origin. The live handshake uses the same
    check (packet 027, DEC-45.5)."""
    return _origin_matches(_single(headers, "origin"), allowed_origin)


def token_matches(headers: Headers, session_token: str) -> bool:
    """Exactly one `X-PM-CSRF-Token` header, equal to the token of the session. The writes and,
    since packet 051 (DEC-48), the reads use the same check."""
    sent_token = _single(headers, CSRF_HEADER)
    return sent_token is not None and same(sent_token, csrf_token(session_token))


def request_allowed(headers: Headers, allowed_origin: str) -> bool:
    if not origin_allowed(headers, allowed_origin):
        return False
    session_token = cookie_parser(headers.get("cookie", "")).get(SESSION_COOKIE)
    if not session_token:
        return False
    return token_matches(headers, session_token)


class CsrfMiddleware:
    def __init__(self, app: ASGIApp, allowed_origin: str) -> None:
        self.app = app
        self.allowed_origin = allowed_origin

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in SAFE_METHODS:
            if not request_allowed(Headers(scope=scope), self.allowed_origin):
                await problem(CSRF_REJECTED)(scope, receive, send)
                return
        await self.app(scope, receive, send)
