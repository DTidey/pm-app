"""`NOTIFY session_ended` from sign-out and from a sign-in that replaces a session -- packet 026
AC5.

DEC-45.8 (C) and spec 025, section d: the deleting transaction sends the session row ID. It is
never the token or its hash. The closure of live connections is packet 027.
"""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import Engine
from sqlalchemy.ext.asyncio import create_async_engine

from fake_issuer import FakeIssuer
from identity_support import Browser, scalar, sign_in
from outbox_support import listener, received
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.sessions import delete_session
from pm.auth.tokens import csrf_token, session_token_hash

CHANNEL = "session_ended"


async def _csrf(browser: Browser) -> str:
    return str((await browser.me()).json()["csrf_token"])


def _session_id(engine: Engine, token: str) -> str:
    found = scalar(
        engine, "SELECT id FROM session WHERE token_hash = :h", h=session_token_hash(token)
    )
    return str(found)


# AC5: sign-out sends the session row ID, and nothing that identifies the token
async def test_logout_sends_session_id(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine, identity_urls: tuple[str, str]
) -> None:
    browser = Browser(app)
    await sign_in(browser, issuer, "subject-1")
    token = browser.session_token or ""
    session_id = _session_id(clean_identity, token)
    csrf = await _csrf(browser)
    async with listener(identity_urls[0], CHANNEL) as listening:
        assert (await browser.logout(csrf)).status == 204
        signals = await received(listening)
    assert signals == [(CHANNEL, session_id)]
    payload = signals[0][1]
    assert token not in payload and session_token_hash(token).hex() not in payload


# AC5: a sign-in that replaces an earlier session of the browser sends the earlier session ID.
# A first sign-in sends nothing.
async def test_sign_in_replacing_session(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine, identity_urls: tuple[str, str]
) -> None:
    browser = Browser(app)
    async with listener(identity_urls[0], CHANNEL) as listening:
        await sign_in(browser, issuer, "subject-1")
        assert await received(listening) == []
        first = _session_id(clean_identity, browser.session_token or "")
        await sign_in(browser, issuer, "subject-1")
        assert await received(listening) == [(CHANNEL, first)]


# AC5 adversarial: a sign-out with an unknown token, or without a cookie, sends nothing.
# Round 5 (PM-21 A): the unknown-token sign-out passes the CSRF check and reaches the route
async def test_logout_without_session_sends_nothing(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine, identity_urls: tuple[str, str]
) -> None:
    browser = Browser(app)
    await sign_in(browser, issuer, "subject-1")
    csrf = await _csrf(browser)
    async with listener(identity_urls[0], CHANNEL) as listening:
        browser.cookies[SESSION_COOKIE] = "not-a-session-token"
        assert (await browser.logout(csrf_token("not-a-session-token"))).status == 204
        browser.cookies.pop(SESSION_COOKIE, None)
        # Without a cookie the CSRF check refuses the request before the route runs
        assert (await browser.logout(csrf)).status == 403
        assert await received(listening) == []
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 1


# AC5 adversarial: a rolled-back deletion sends nothing (NOTIFY is delivered at commit only)
async def test_rolled_back_delete_sends_nothing(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine, identity_urls: tuple[str, str]
) -> None:
    browser = Browser(app)
    await sign_in(browser, issuer, "subject-1")
    engine = create_async_engine(identity_urls[1])
    try:
        async with listener(identity_urls[0], CHANNEL) as listening:
            async with engine.connect() as connection:
                transaction = await connection.begin()
                deleted = await delete_session(
                    connection, session_token_hash(browser.session_token or "")
                )
                assert deleted is not None
                await transaction.rollback()
            assert await received(listening) == []
    finally:
        await engine.dispose()
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 1
