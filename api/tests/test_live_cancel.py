"""A close request ends every wait of the writer -- packet 027 AC4, AC7 and AC8, round 3.

Spec 025 section d2, "the cancellation": a close request (the deadline timer, `session_ended`, the
reconciliation) cancels a hand-off that waits for a pool connection or a row lock. The cancel
rolls back and frees the database connection. No frame leaves. Round 3 also covers the
`stopping()` check after the wait on the socket (finding 2), the reason of a close frame that
times out (finding 5) and the expected CSRF token after `hello` (finding 6).
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from access_support import LIMITS, World, value
from conftest import RUNTIME_ROLE
from live_support import (
    close_of,
    dial,
    frames_until_close,
    live_client,
    only_connection,
    serve,
    session_id_of,
    set_absolute_deadline,
    set_idle_deadline,
    until,
)
from lock_wait_support import backend_pid, wait_until_blocked_by
from pm.auth.sessions import check_session_time_left, session_time_left
from pm.auth.tokens import csrf_token
from pm.live import connection as connection_module
from pm.live import router as router_module
from pm.live.connection import LiveConnection
from pm.live.handoff import Outcome, hand_off
from pm.live.hub import LiveHub
from pm.live.protocol import CloseReason, MessageGate, frame
from pm.live.stats import LiveStats

# The writer's transactions and lock waits, on the runtime role
WRITER_ACTIVITY = (
    "SELECT count(*) FROM pg_stat_activity WHERE usename = :role"
    " AND datname = current_database() AND (xact_start IS NOT NULL OR wait_event_type = 'Lock')"
)
TIMER_REREAD_SECONDS = 0.1  # packet 052: the longest sleep of the deadline timer in one test


async def _token(app: FastAPI, world: World) -> str:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    return token


# Finding 1 (a): an access change holds disclosure_revision FOR UPDATE, so the hand-off waits on
# the row lock. The deadline passes. The socket closes with session_ended while the lock is still
# held, no frame leaves, and the writer keeps no transaction and no lock wait. Packet 052: the
# deadline is set only after the hand-off waits for the lock of the access change, so a slow setup
# cannot end the session first. The deadline timer re-reads the session every 0.1 seconds, so it
# sees the new deadline. Packet 055: the first deadline comes from the admission read, so the test
# caps that value too.
async def test_close_cancels_a_lock_wait(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = await _token(app, world)

    async def frequent_reads(connection: Any, *args: Any) -> float | None:
        left = await session_time_left(connection, *args)
        return None if left is None else min(left, TIMER_REREAD_SECONDS)

    async def admitted_soon(connection: Any, *args: Any) -> Any:
        found = await check_session_time_left(connection, *args)
        return None if found is None else (found[0], min(found[1], TIMER_REREAD_SECONDS), found[2])

    monkeypatch.setattr(connection_module, "session_time_left", frequent_reads)
    monkeypatch.setattr(router_module, "check_session_time_left", admitted_soon)
    async with serve(app) as url, live_client(url, token) as client:
        connection = await only_connection(app)
        async with world.engine.begin() as access_change:
            await access_change.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
            holder_pid = await backend_pid(access_change)
            connection.enqueue(frame("test.frame"))
            await wait_until_blocked_by(world.engine, holder_pid)
            await set_absolute_deadline(world.engine, token, 0.2)  # it passes during the wait
            assert await frames_until_close(client) == []
            assert await close_of(client) == (4001, "session_ended")
            await until(lambda: len(app.state.live_registry) == 0)
            async with asyncio.timeout(10):
                while await value(world.engine, WRITER_ACTIVITY, role=RUNTIME_ROLE):
                    await asyncio.sleep(0.05)


@pytest.fixture
async def small_pool(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """A runtime engine with one pooled connection, so a test can hold the whole pool."""
    engine = create_async_engine(identity_urls[1], pool_size=1, max_overflow=0)
    yield engine
    await engine.dispose()


# Finding 1 (b): the hand-off waits for a pool connection, because the test holds the only one.
# A sign-out sends session_ended through the hub, and the socket closes at once. No frame leaves.
async def test_close_cancels_a_pool_wait(
    app: FastAPI, world: World, small_pool: AsyncEngine
) -> None:
    browser = await world.browser(app, "contributor")
    token = browser.session_token
    assert token is not None
    app.state.live_registry.connection_engine = small_pool  # packet 055: the live connection pool
    hub: LiveHub = app.state.live_hub
    async with app.router.lifespan_context(app), serve(app) as url:
        await until(lambda: hub.listening)
        async with live_client(url, token) as client:
            connection = await only_connection(app)
            await asyncio.sleep(0.3)  # the deadline timer has read the session and sleeps
            async with small_pool.connect():  # the whole pool
                connection.enqueue(frame("test.frame"))
                await asyncio.sleep(0.3)
                started = time.monotonic()
                assert (await browser.logout(csrf_token(token))).status == 204
                assert await frames_until_close(client) == []
                assert await close_of(client) == (4001, "session_ended")
                assert time.monotonic() - started < 2.0
                await until(lambda: len(app.state.live_registry) == 0)


# Generalising check: the deadline timer cannot read the session because the pool is held. At the
# deadline it does not wait for the pool without a bound: the socket closes with unavailable.
# Packet 059: an idle deadline, because the absolute expiry closes without a timer read.
async def test_timer_read_is_bounded(app: FastAPI, world: World, small_pool: AsyncEngine) -> None:
    token = await _token(app, world)
    app.state.live_registry.connection_engine = small_pool  # packet 055: the live connection pool
    await set_idle_deadline(world.engine, token, app.state.session_limits.idle_seconds, 1.0)
    async with serve(app) as url, live_client(url, token) as client:
        await only_connection(app)
        await asyncio.sleep(0.3)
        async with small_pool.connect():
            started = time.monotonic()
            assert await frames_until_close(client) == []
            assert await close_of(client) == (4002, "unavailable")
            assert time.monotonic() - started < 3.5


# Finding 2: a close request that arrives while the writer waits on the socket stops the frame.
# Nothing reaches the transport.
async def test_close_during_socket_wait(app: FastAPI, world: World) -> None:
    token = await _token(app, world)
    session_id: uuid.UUID = await session_id_of(world.engine, token)
    closing = False
    written: list[str] = []

    async def ready() -> None:
        nonlocal closing
        await asyncio.sleep(0.1)
        closing = True  # the close request comes during the wait

    async def transport(text_frame: str) -> None:
        written.append(text_frame)

    result = await hand_off(
        app.state.engine, session_id, LIMITS, ["{}"], transport, lambda: closing, ready=ready
    )
    assert (result.outcome, result.sent, written) == (Outcome.STOPPED, 0, [])


class _HangingSocket:
    """A socket whose close frame never leaves, as with a full send buffer."""

    async def close(self, code: int, reason: str) -> None:
        await asyncio.sleep(60)


# Finding 5: when the close frame times out, the connection is aborted, and the log reason and the
# summary count are slow_client, not the reason of the close request
async def test_close_frame_timeout_is_slow_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(connection_module, "SEND_DEADLINE_SECONDS", 0.1)
    stats = LiveStats()
    connection = LiveConnection(
        cast(Any, _HangingSocket()),
        cast(Any, None),
        LIMITS,
        uuid.uuid7(),
        uuid.uuid7(),
        stats,
        MessageGate(),
    )
    connection.request_close(CloseReason.SESSION_ENDED)
    assert await connection._finish() is CloseReason.SLOW_CLIENT
    assert dict(stats.closures) == {"slow_client": 1}


# Finding 6: the expected CSRF token lives only for the hello exchange, after a valid hello and
# after a refused one. Only the connection held it, and it drops it.
@pytest.mark.parametrize("valid", [True, False])
async def test_token_dropped_after_hello(app: FastAPI, world: World, valid: bool) -> None:
    token = await _token(app, world)
    async with serve(app) as url, dial(url, token) as client:
        connection = await only_connection(app)
        await client.send(
            json.dumps({"type": "hello", "csrf_token": csrf_token(token) if valid else "wrong"})
        )
        if valid:
            connection.enqueue(frame("test.frame"))  # the writer runs only after a valid hello
            assert json.loads(await client.recv()) == {"type": "test.frame"}
        else:
            assert await close_of(client) == (1008, "protocol")
        assert getattr(connection, "_hello_token", "missing") is None
