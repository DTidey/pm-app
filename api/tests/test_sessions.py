"""The session check on protected requests, revocation and suspension -- packet 007.

AC8, AC13 (SES-01 items 2, 6, 7 and 8, OPS-02, AT-24, AT-35). The tests move the stored times
relative to the database clock, because the check uses database time only.
"""

from __future__ import annotations

import time

import pytest
from fastapi import FastAPI
from sqlalchemy import Engine

from fake_issuer import FakeIssuer
from identity_support import Browser, execute, scalar, sign_in
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.sessions import SessionLimits, check_session, suspend_user
from pm.auth.tokens import session_token_hash

UNAUTHENTICATED = {"type": "unauthenticated", "title": "Sign-in required.", "status": 401}
LIMITS = SessionLimits(1800, 28800)


async def _signed_in(browser: Browser, issuer: FakeIssuer, subject: str = "subject-1") -> None:
    assert (await sign_in(browser, issuer, subject)).status == 303


def _set_idle_age(engine: Engine, seconds: int) -> None:
    execute(
        engine,
        "UPDATE session SET last_user_activity_at = now() - make_interval(secs => :s)",
        s=seconds,
    )


# AC8: no cookie gives 401 with the fixed body, as problem details
async def test_no_cookie_gives_401(browser: Browser) -> None:
    result = await browser.me()
    assert result.status == 401
    assert result.json() == UNAUTHENTICATED
    assert result.header("content-type") == "application/problem+json"
    assert SESSION_COOKIE not in result.set_cookies()


# AC8: an unknown cookie gives 401, and the cookie is cleared
async def test_unknown_cookie_gives_401_and_clears_cookie(browser: Browser) -> None:
    browser.cookies[SESSION_COOKIE] = "forged-token"
    result = await browser.me()
    assert result.status == 401
    assert result.json() == UNAUTHENTICATED
    assert "max-age=0" in result.set_cookies()[SESSION_COOKIE].lower()


# AC8 (SES-01 item 6, AT-134): within the idle limit plus the 30-second tolerance, the session
# is valid. After it, the request fails.
@pytest.mark.parametrize(("age", "status"), [(1800 + 25, 200), (1800 + 31, 401)])
async def test_idle_deadline_with_tolerance(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine, age: int, status: int
) -> None:
    await _signed_in(browser, issuer)
    _set_idle_age(clean_identity, age)
    result = await browser.me(user_action=False)
    assert result.status == status


# AC8 (AT-134): the session never ends before one full idle period
async def test_idle_session_valid_just_before_full_period(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await _signed_in(browser, issuer)
    _set_idle_age(clean_identity, 1799)
    assert (await browser.me(user_action=False)).status == 200


# AC8 (SES-01 item 2): the absolute deadline ends the session, also with recent activity
@pytest.mark.parametrize(("offset", "status"), [("5 seconds", 200), ("-1 seconds", 401)])
async def test_absolute_deadline(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine, offset: str, status: int
) -> None:
    await _signed_in(browser, issuer)
    execute(
        clean_identity,
        f"UPDATE session SET absolute_expires_at = now() + interval '{offset}',"
        " last_user_activity_at = now()",
    )
    assert (await browser.me()).status == status


# AC8: a revoked session gives 401
async def test_revoked_session_gives_401(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await _signed_in(browser, issuer)
    execute(clean_identity, "UPDATE session SET revoked_at = now()")
    assert (await browser.me()).status == 401


# AC8 (AC-04, OPS-02): a suspended user is refused even when the session row is still open
async def test_suspended_user_refused_on_open_session(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await _signed_in(browser, issuer)
    execute(clean_identity, 'UPDATE "user" SET suspended = true')
    assert scalar(clean_identity, "SELECT count(*) FROM session WHERE revoked_at IS NULL") == 1
    assert (await browser.me()).status == 401


# AC8 adversarial: the check uses database time, not the clock of the API process
async def test_adversarial_api_clock_is_not_used(
    browser: Browser, issuer: FakeIssuer, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _signed_in(browser, issuer)
    future = time.time() + 10 * 86400
    monkeypatch.setattr(time, "time", lambda: future)
    assert (await browser.me()).status == 200


# AC13 (SES-01 item 8, OPS-02): suspension revokes every session of the user in one
# transaction. The next request of each session fails. Other users keep their sessions.
async def test_suspension_revokes_all_sessions(
    app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    tabs = [Browser(app), Browser(app)]
    for tab in tabs:
        await _signed_in(tab, issuer, "leaver")
    other = Browser(app)
    await _signed_in(other, issuer, "colleague")
    user_id = scalar(clean_identity, "SELECT id FROM \"user\" WHERE okta_subject = 'leaver'")
    async with app.state.engine.begin() as connection:
        assert await suspend_user(connection, user_id) == 2
    for tab in tabs:
        assert (await tab.me()).status == 401
    assert (await other.me()).status == 200
    revoked = scalar(clean_identity, "SELECT count(*) FROM session WHERE revoked_at IS NOT NULL")
    assert revoked == 2


# AC13: the suspension and the revocation commit together, or not at all
async def test_suspension_is_atomic(
    app: FastAPI, browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await _signed_in(browser, issuer)
    user_id = scalar(clean_identity, 'SELECT id FROM "user"')
    with pytest.raises(RuntimeError, match="rollback"):
        async with app.state.engine.begin() as connection:
            await suspend_user(connection, user_id)
            raise RuntimeError("rollback")
    assert scalar(clean_identity, 'SELECT suspended FROM "user"') is False
    assert scalar(clean_identity, "SELECT count(*) FROM session WHERE revoked_at IS NULL") == 1
    assert (await browser.me()).status == 200


# AC13 (SES-01 item 7): a later live hub can check a session without an HTTP request
async def test_check_session_without_http(
    app: FastAPI, browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await _signed_in(browser, issuer)
    token = browser.session_token
    assert token is not None
    async with app.state.engine.connect() as connection:
        active = await check_session(connection, session_token_hash(token), LIMITS)
        assert active is not None
        assert active.user_id == scalar(clean_identity, 'SELECT id FROM "user"')
        assert await check_session(connection, session_token_hash("other"), LIMITS) is None
    _set_idle_age(clean_identity, 1800 + 31)
    async with app.state.engine.connect() as connection:
        assert await check_session(connection, session_token_hash(token), LIMITS) is None


# AC8 adversarial: the database holds the hash only. The cookie value does not find a row.
async def test_adversarial_token_is_not_stored(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await _signed_in(browser, issuer)
    token = browser.session_token
    assert token is not None
    stored = bytes(scalar(clean_identity, "SELECT token_hash FROM session"))
    assert token.encode() not in stored
    browser.cookies[SESSION_COOKIE] = stored.hex()
    assert (await browser.me()).status == 401
