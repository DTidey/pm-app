"""Sign-out and the signed-out page -- packet 007-identity-sessions.

AC12 (ARCHITECTURE.md 4.1, 04-non-functional-and-operations section 3.1, AT-30 P part).
"""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import Engine

from fake_issuer import FakeIssuer
from identity_support import Browser, scalar, sign_in
from pm.auth.cookies import SESSION_COOKIE


async def _csrf(browser: Browser) -> str:
    return str((await browser.me()).json()["csrf_token"])


# AC12: sign-out deletes the session row and clears the cookie. The old cookie gives 401.
async def test_logout_deletes_session_and_clears_cookie(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = Browser(app)
    await sign_in(browser, issuer, "subject-1")
    old_token = browser.session_token
    result = await browser.logout(await _csrf(browser))
    assert result.status == 204
    assert result.body == b""
    cleared = result.set_cookies()[SESSION_COOKIE].lower()
    for attribute in ("max-age=0", "path=/", "secure", "httponly", "samesite=lax"):
        assert attribute in cleared
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 0
    replay = Browser(app, {SESSION_COOKIE: old_token or ""})
    assert (await replay.me()).status == 401


# AC12: sign-out ends only this session. Another browser of the same user stays signed in.
async def test_logout_ends_only_this_session(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    laptop, phone = Browser(app), Browser(app)
    await sign_in(laptop, issuer, "subject-1")
    await sign_in(phone, issuer, "subject-1")
    assert (await laptop.logout(await _csrf(laptop))).status == 204
    assert (await laptop.me()).status == 401
    assert (await phone.me()).status == 200
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 1


# AC12: the signed-out page is fixed, needs no session and offers sign-in
async def test_signed_out_page(browser: Browser) -> None:
    result = await browser.send("GET", "/auth/signed-out")
    assert result.status == 200
    assert result.header("content-type") == "text/html; charset=utf-8"
    assert b"<h1>Signed out</h1>" in result.body
    assert b'href="/auth/login"' in result.body
    assert b"<script" not in result.body
