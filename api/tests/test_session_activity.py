"""What refreshes the idle clock (SES-01 items 3-6, AT-35, AT-134) -- packet 007.

AC9. Only a successful request to an interactive endpoint with `X-PM-Interaction: user`
refreshes `last_user_activity_at`, at most once every 30 seconds, and never backwards.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import Engine
from sqlalchemy.dialects import postgresql

from fake_issuer import FakeIssuer
from identity_support import USER_MARKER, Browser, execute, scalar, sign_in
from pm.auth.sessions import SessionLimits, refresh_activity
from session_routes import BACKGROUND_PATH, FAILING_PATH, add_test_routes

IDLE = 1800


@pytest.fixture
def routes_app(app: FastAPI) -> FastAPI:
    add_test_routes(app)
    return app


async def _signed_in(app: FastAPI, issuer: FakeIssuer) -> Browser:
    browser = Browser(app)
    assert (await sign_in(browser, issuer, "subject-1")).status == 303
    return browser


def _age_activity(engine: Engine, seconds: int) -> datetime:
    execute(
        engine,
        "UPDATE session SET last_user_activity_at = now() - make_interval(secs => :s)",
        s=seconds,
    )
    return _last(engine)


def _last(engine: Engine) -> datetime:
    value: datetime = scalar(engine, "SELECT last_user_activity_at FROM session")
    return value


def _absolute(engine: Engine) -> datetime:
    value: datetime = scalar(engine, "SELECT absolute_expires_at FROM session")
    return value


# AC9: a user action on an interactive endpoint refreshes the idle clock
async def test_user_action_refreshes(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = await _signed_in(routes_app, issuer)
    before = _age_activity(clean_identity, 120)
    absolute = _absolute(clean_identity)
    assert (await browser.me(user_action=True)).status == 200
    assert _last(clean_identity) > before
    # SES-01 item 5: no request changes the absolute deadline.
    assert _absolute(clean_identity) == absolute


# AC9: without the marker, or with another marker value, nothing changes
@pytest.mark.parametrize(
    "headers",
    [{}, {"x-pm-interaction": "User"}, {"x-pm-interaction": "true"}, {"x-pm-interaction": ""}],
    ids=["none", "upper-case", "true", "empty"],
)
async def test_no_refresh_without_marker(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine, headers: dict[str, str]
) -> None:
    browser = await _signed_in(routes_app, issuer)
    before = _age_activity(clean_identity, 120)
    assert (await browser.send("GET", "/api/v1/me", headers=headers)).status == 200
    assert _last(clean_identity) == before


# AC9 (AT-134): a background endpoint never refreshes, even with the marker
async def test_background_route_with_marker_does_not_refresh(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = await _signed_in(routes_app, issuer)
    before = _age_activity(clean_identity, 120)
    result = await browser.send("GET", BACKGROUND_PATH, headers=USER_MARKER)
    assert result.status == 200
    assert _last(clean_identity) == before


# AC9 adversarial: background requests with the marker do not keep an idle session alive
async def test_adversarial_background_traffic_does_not_extend(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = await _signed_in(routes_app, issuer)
    _age_activity(clean_identity, IDLE + 20)
    for _ in range(3):
        assert (await browser.send("GET", BACKGROUND_PATH, headers=USER_MARKER)).status == 200
    _age_activity(clean_identity, IDLE + 31)
    assert (await browser.send("GET", BACKGROUND_PATH)).status == 401


# AC9: a failed interactive request does not count
async def test_failed_request_does_not_refresh(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = await _signed_in(routes_app, issuer)
    before = _age_activity(clean_identity, 120)
    assert (await browser.send("GET", FAILING_PATH, headers=USER_MARKER)).status == 409
    assert _last(clean_identity) == before


# AC9 (SES-01 item 6): at most one write every 30 seconds
@pytest.mark.parametrize(("age", "written"), [(29, False), (31, True)])
async def test_write_rate(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine, age: int, written: bool
) -> None:
    browser = await _signed_in(routes_app, issuer)
    before = _age_activity(clean_identity, age)
    assert (await browser.me()).status == 200
    assert (_last(clean_identity) > before) is written


# AC9 (AT-134): a user action just before the idle deadline extends the session
async def test_action_just_before_deadline_extends(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = await _signed_in(routes_app, issuer)
    _age_activity(clean_identity, IDLE + 25)
    assert (await browser.me()).status == 200
    assert scalar(
        clean_identity, "SELECT now() - last_user_activity_at < interval '5 s' FROM session"
    )


# AC9 (AT-134): concurrent requests at the deadline do not extend an expired session
async def test_concurrent_requests_do_not_revive_expired_session(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = await _signed_in(routes_app, issuer)
    before = _age_activity(clean_identity, IDLE + 31)
    results = await asyncio.gather(*(browser.me() for _ in range(6)))
    assert [r.status for r in results] == [401] * 6
    assert _last(clean_identity) == before


# AC9 (AT-134): a refresh never extends a session that expired after the check
async def test_refresh_after_expiry_changes_nothing(
    app: FastAPI, browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    assert (await sign_in(browser, issuer, "subject-1")).status == 303
    session_id = scalar(clean_identity, "SELECT id FROM session")
    before = _age_activity(clean_identity, IDLE + 31)
    async with app.state.engine.begin() as connection:
        assert await refresh_activity(connection, session_id, SessionLimits(IDLE, 28800)) is False
    assert _last(clean_identity) == before


# AC9 (SES-01 item 5): the clock never moves backwards
async def test_no_backwards_movement(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    browser = await _signed_in(routes_app, issuer)
    execute(clean_identity, "UPDATE session SET last_user_activity_at = now() + interval '10 min'")
    before = _last(clean_identity)
    assert (await browser.me()).status == 200
    assert _last(clean_identity) == before


# AC9 (SES-01 item 5): the statement that refresh_activity sends uses greatest(...) and the
# 30-second write gate
async def test_refresh_statement_uses_greatest() -> None:
    sent: list[Any] = []

    class Recorder:
        async def execute(self, statement: Any) -> Any:
            sent.append(statement)
            return SimpleNamespace(rowcount=1)

    limits = SessionLimits(IDLE, 28800)
    await refresh_activity(Recorder(), uuid.uuid4(), limits)  # type: ignore[arg-type]
    (statement,) = sent
    compiled = str(statement.compile(dialect=postgresql.dialect()))  # type: ignore[no-untyped-call]
    assert "last_user_activity_at=greatest(session.last_user_activity_at, now())" in compiled
    assert "session.last_user_activity_at <= now() - " in compiled
    assert "absolute_expires_at=" not in compiled


# AC9 (AT-134): two tabs on one session. A user action in either tab extends the session for
# both. Background traffic in either tab does not. After expiry, both tabs need sign-in again.
async def test_two_tabs_share_the_clocks(
    routes_app: FastAPI, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    first = await _signed_in(routes_app, issuer)
    second = Browser(routes_app, dict(first.cookies))
    before = _age_activity(clean_identity, 120)
    assert (await second.send("GET", BACKGROUND_PATH)).status == 200
    assert _last(clean_identity) == before
    assert (await second.me()).status == 200
    assert _last(clean_identity) > before
    _age_activity(clean_identity, IDLE + 31)
    assert (await first.me()).status == 401
    assert (await second.me()).status == 401
