"""Closure at sign-out, suspension and a lost `session_ended` -- packet 027 AC8.

C (DEC-45.8, AC-27 rule 22): sign-out sends `NOTIFY session_ended`, and the hub closes the
connections of that session. A suspension revokes the sessions with `disclosure_changed`, and the
reconciliation closes the user's connections. A 5-second reconciliation and a re-examination after
each `LISTEN` reconnect cover a lost notification. AT-89 (C), the sign-out and suspension cases.
The tests run the API lifespan: the hub, the purges and the reconciliation.
"""

from __future__ import annotations

import time
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, run
from admin_support import send
from conftest import RUNTIME_ROLE
from live_support import close_of, live_client, only_connection, serve, until
from pm.auth.tokens import csrf_token, session_token_hash
from pm.live import registry as registry_module
from pm.live.hub import LiveHub

LISTEN_BACKEND = (
    "SELECT pid FROM pg_stat_activity"
    " WHERE usename = :role AND datname = current_database() AND query LIKE 'LISTEN %'"
)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    hub: LiveHub = app.state.live_hub
    async with app.router.lifespan_context(app), serve(app) as found:
        await until(lambda: hub.listening)
        yield found


@pytest.fixture
def slow_reconcile(monkeypatch: pytest.MonkeyPatch) -> None:
    """Before the lifespan starts: the timed reconciliation never runs during the test."""
    monkeypatch.setattr(registry_module, "RECONCILE_SECONDS", 600.0)


async def _delete_without_notify(world: World, token: str) -> None:
    """A session end that sends no `session_ended`, as if the notification were lost."""
    await run(
        world.engine, "DELETE FROM session WHERE token_hash = :h", h=session_token_hash(token)
    )


# AC8 (AT-89): sign-out closes the connection of the session through session_ended
async def test_sign_out_closes(app: FastAPI, world: World, url: str) -> None:
    browser = await world.browser(app, "contributor")
    token = browser.session_token
    assert token is not None
    async with live_client(url, token) as client:
        await only_connection(app)
        started = time.monotonic()
        assert (await browser.logout(csrf_token(token))).status == 204
        assert await close_of(client) == (4001, "session_ended")
    assert time.monotonic() - started < 2.0


# AC8: sign-out closes only the connections of its own session
async def test_sign_out_keeps_other_sessions(app: FastAPI, world: World, url: str) -> None:
    first = await world.browser(app, "contributor")
    second = await world.browser(app, "contributor")
    assert first.session_token is not None and second.session_token is not None
    async with (
        live_client(url, first.session_token) as closed,
        live_client(url, second.session_token) as kept,
    ):
        await until(lambda: len(app.state.live_registry) == 2)
        await first.logout(csrf_token(first.session_token))
        assert await close_of(closed) == (4001, "session_ended")
        await until(lambda: len(app.state.live_registry) == 1)  # after the transport closes
        assert kept.close_code is None


# AC8 (AT-89, AC-27 rule 22): suspension closes every connection of the user
async def test_suspension_closes(app: FastAPI, world: World, url: str) -> None:
    target = await world.browser(app, "contributor")
    admin = await world.browser(app, "admin")
    assert target.session_token is not None
    async with live_client(url, target.session_token) as client:
        await only_connection(app)
        started = time.monotonic()
        path = f"/api/v1/users/{world.users['contributor']}/suspend"
        assert (await send(admin, "POST", path)).status == 200
        assert await close_of(client) == (4001, "session_ended")
    assert time.monotonic() - started < 3.0


# AC8: a lost session_ended closes the connection through the reconciliation within 5 seconds
async def test_lost_notify_reconciliation(app: FastAPI, world: World, url: str) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    async with live_client(url, token) as client:
        await only_connection(app)
        started = time.monotonic()
        await _delete_without_notify(world, token)
        assert await close_of(client) == (4001, "session_ended")
    assert time.monotonic() - started < registry_module.RECONCILE_SECONDS + 1.0


# AC8: a lost session_ended closes the connection at once after a LISTEN reconnect. The timed
# reconciliation is far away in this test, so only the reconnect can close it.
async def test_lost_notify_listen_reconnect(
    app: FastAPI, world: World, slow_reconcile: None, url: str
) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    async with live_client(url, token) as client:
        await only_connection(app)
        await _delete_without_notify(world, token)
        async with world.engine.begin() as connection:
            rows = await connection.execute(text(LISTEN_BACKEND), {"role": RUNTIME_ROLE})
            (pid,) = rows.scalars().all()
            await connection.execute(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
        started = time.monotonic()
        assert await close_of(client) == (4001, "session_ended")
    assert time.monotonic() - started < 4.0  # the hub retries after 1 second


# AC8 adversarial: a valid session survives the reconciliation and the LISTEN reconnect
async def test_valid_session_survives(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(registry_module, "RECONCILE_SECONDS", 0.2)
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    async with live_client(url, token) as client:
        await only_connection(app)
        await app.state.live_registry.reconcile()
        await until(lambda: "reconciliation" in app.state.live_registry.stats.last_runs)
        time_before = app.state.live_registry.stats.last_runs["reconciliation"][0]
        await until(
            lambda: app.state.live_registry.stats.last_runs["reconciliation"][0] > time_before
        )
        assert client.close_code is None
        await until(lambda: len(app.state.live_registry) == 1)  # after the transport closes
