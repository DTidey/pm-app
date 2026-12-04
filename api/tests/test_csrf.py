"""CSRF token and `Origin` check on state-changing requests -- packet 007-identity-sessions.

AC11 (ARCHITECTURE.md 4.1 and 14).
"""

from __future__ import annotations

import base64

import pytest
from sqlalchemy import Engine

import fake_issuer
from fake_issuer import FakeIssuer
from identity_support import Browser, scalar, sign_in
from pm.auth.tokens import csrf_token, session_token_hash

REJECTED = {"type": "csrf_rejected", "title": "The request was refused.", "status": 403}


async def _signed_in(browser: Browser, issuer: FakeIssuer) -> str:
    await sign_in(browser, issuer, "subject-1")
    return str((await browser.me()).json()["csrf_token"])


# AC11: with the right Origin and token, the sign-out works
async def test_valid_request_passes(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    token = await _signed_in(browser, issuer)
    assert (await browser.logout(token)).status == 204
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 0


ORIGINS = [
    ("missing", None),
    ("null", "null"),
    ("other-host", "https://evil.example.invalid"),
    ("other-port", fake_issuer.ORIGIN + ":8443"),
    ("http", fake_issuer.ORIGIN.replace("https", "http")),
    ("trailing-slash", fake_issuer.ORIGIN + "/"),
]


# AC11: a missing or wrong Origin gives 403 with the fixed body. The session stays.
@pytest.mark.parametrize(("case", "origin"), ORIGINS, ids=[c for c, _ in ORIGINS])
async def test_origin_check(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine, case: str, origin: str | None
) -> None:
    token = await _signed_in(browser, issuer)
    headers = {"x-pm-csrf-token": token}
    if origin is not None:
        headers["origin"] = origin
    result = await browser.send("POST", "/auth/logout", headers=headers)
    assert result.status == 403
    assert result.json() == REJECTED
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 1


# AC11: a missing, wrong or foreign token gives 403
@pytest.mark.parametrize("case", ["missing", "wrong", "other-session", "session-token-itself"])
async def test_token_check(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine, case: str
) -> None:
    await _signed_in(browser, issuer)
    other = Browser(browser.app)
    other_token = await _signed_in(other, issuer)
    headers = {"origin": fake_issuer.ORIGIN}
    if case == "wrong":
        headers["x-pm-csrf-token"] = "x" * 44
    elif case == "other-session":
        headers["x-pm-csrf-token"] = other_token
    elif case == "session-token-itself":
        headers["x-pm-csrf-token"] = browser.session_token or ""
    result = await browser.send("POST", "/auth/logout", headers=headers)
    assert result.status == 403
    assert result.json() == REJECTED
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 2


# AC11 adversarial: a token without a session cookie is refused
async def test_token_without_cookie(browser: Browser, issuer: FakeIssuer) -> None:
    token = await _signed_in(browser, issuer)
    stranger = Browser(browser.app)
    assert (await stranger.logout(token)).status == 403


# AC11 adversarial: two Origin headers or two token headers are refused
async def test_repeated_headers_refused(browser: Browser, issuer: FakeIssuer) -> None:
    token = await _signed_in(browser, issuer)
    cookie = f"__Host-session={browser.session_token}"
    for extra in (b"origin", b"x-pm-csrf-token"):
        raw = [
            (b"origin", fake_issuer.ORIGIN.encode()),
            (b"x-pm-csrf-token", token.encode()),
            (extra, b"https://evil.example.invalid" if extra == b"origin" else token.encode()),
            (b"cookie", cookie.encode()),
        ]
        result = await _raw_post(browser, raw)
        assert result == 403, extra


async def _raw_post(browser: Browser, headers: list[tuple[bytes, bytes]]) -> int:
    statuses: list[int] = []
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/auth/logout",
        "raw_path": b"/auth/logout",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"testserver"), *headers],
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 443),
    }

    async def receive() -> dict[str, object]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, object]) -> None:
        if message["type"] == "http.response.start":
            statuses.append(int(str(message["status"])))

    await browser.app(scope, receive, send)  # type: ignore[arg-type]
    return statuses[0]


# AC11 adversarial: the middleware covers every state-changing method on every path, so a new
# route cannot forget the check
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", ["/api/v1/me", "/api/v1/not-yet-a-route", "/auth/login"])
async def test_every_unsafe_method_checked(browser: Browser, method: str, path: str) -> None:
    result = await browser.send(method, path, headers={"origin": fake_issuer.ORIGIN})
    assert result.status == 403
    assert result.json() == REJECTED


# AC11: safe methods do not need the token
async def test_safe_methods_not_checked(browser: Browser) -> None:
    assert (await browser.send("GET", "/healthz")).status == 200
    assert (await browser.send("GET", "/auth/signed-out")).status == 200


# AC11: the token is bound to the session and derived from it, not stored
def test_csrf_token_is_derived() -> None:
    assert csrf_token("a") == csrf_token("a")
    assert csrf_token("a") != csrf_token("b")
    assert len(csrf_token("a")) == 44
    # Another prefix than the session hash, so the CSRF token never equals a stored value.
    assert base64.urlsafe_b64decode(csrf_token("a")) != session_token_hash("a")
