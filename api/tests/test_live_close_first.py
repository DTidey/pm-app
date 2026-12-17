"""The socket closes first, the database cleanup follows -- packet 027 AC7 and AC8, round 4.

Finding 2: psycopg handles a cancel of a running query by sending a cancel request (up to 5
seconds) and by waiting for the query again (up to 5 seconds). The writer and the deadline timer
must not wait for that before the socket closes. A supervised cleanup ends the query and discards
the database connection after the close. The tests make the server cancel slow on purpose.

Finding 3: Uvicorn waits up to 10 seconds for the close acknowledgement of the client. The process
connection slot stays taken until the transport is really closed.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine
from websockets.exceptions import InvalidStatus

from access_support import World, value
from conftest import RUNTIME_ROLE
from live_support import (
    close_of,
    deadline_epoch,
    dial,
    live_client,
    only_connection,
    serve,
    set_absolute_deadline,
    set_idle_deadline,
    until,
)
from pm.auth.sessions import lock_session, session_time_left
from pm.live import connection as connection_module
from pm.live import handoff as handoff_module
from pm.live import registry as registry_module
from pm.live.protocol import frame
from test_live_backpressure import _stopped_reader

SLOW_CANCEL_SECONDS = 6.0
SLEEPING = (
    "SELECT count(*) FROM pg_stat_activity WHERE usename = :role"
    " AND datname = current_database() AND query LIKE 'SELECT pg_sleep%'"
)


def slow_server_cancel(monkeypatch: pytest.MonkeyPatch) -> None:
    """The server answers a query cancel only after SLOW_CANCEL_SECONDS."""
    real = psycopg.AsyncConnection._try_cancel

    async def slow(self: Any, *, timeout: float = 5.0) -> None:
        await asyncio.sleep(SLOW_CANCEL_SECONDS)
        await real(self, timeout=timeout)

    monkeypatch.setattr(psycopg.AsyncConnection, "_try_cancel", slow)


def sleep_in_hand_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """The hand-off runs a query that does not end by itself, before its session step."""

    async def sleepy(connection: AsyncConnection, *args: Any) -> float | None:
        await connection.execute(text("SELECT pg_sleep(30)"))
        return await lock_session(connection, *args)

    monkeypatch.setattr(handoff_module, "lock_session", sleepy)


async def _sleeping(world: World) -> int:
    return int(await value(world.engine, SLEEPING, role=RUNTIME_ROLE))


@pytest.fixture
async def small_pool(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1], pool_size=1, max_overflow=0)
    yield engine
    await engine.dispose()


async def _closes_first(
    app: FastAPI, world: World, url: str, expected: tuple[int, str], *, within: float
) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    # Packet 059: an idle deadline, because the absolute expiry closes without a timer read
    await set_idle_deadline(world.engine, token, app.state.session_limits.idle_seconds, 2.0)
    async with live_client(url, token) as client:
        connection = await only_connection(app)
        connection.enqueue(frame("test.frame"))
        async with asyncio.timeout(10):
            while await _sleeping(world) == 0:
                await asyncio.sleep(0.02)
        deadline = await deadline_epoch(world.engine, token, app.state.session_limits.idle_seconds)
        assert await close_of(client) == expected
        closed_at = time.time()
    assert closed_at < deadline + within, closed_at - deadline
    assert len(app.state.live_registry.cleanup) >= 1  # the database cleanup still runs
    async with asyncio.timeout(SLOW_CANCEL_SECONDS + 15):
        while len(app.state.live_registry.cleanup) or await _sleeping(world):
            await asyncio.sleep(0.1)


# Finding 2: the hand-off waits in a query that does not answer. At the deadline the socket closes
# with session_ended at once. The query cancel runs afterwards, in the supervised cleanup.
async def test_socket_closes_before_query_cancel(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    slow_server_cancel(monkeypatch)
    sleep_in_hand_off(monkeypatch)
    async with serve(app) as url:
        await _closes_first(app, world, url, (4001, "session_ended"), within=1.5)


# Finding 2, pool contention: the hand-off holds the only pool connection in that query. The timer
# read at the deadline waits for the pool, stops after 1 second and closes with unavailable. The
# socket does not wait for the query cancel of the hand-off.
async def test_socket_closes_under_pool_contention(
    app: FastAPI, world: World, small_pool: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    slow_server_cancel(monkeypatch)
    sleep_in_hand_off(monkeypatch)
    app.state.live_registry.connection_engine = small_pool  # packet 055: the live connection pool
    async with serve(app) as url:
        await _closes_first(app, world, url, (4002, "unavailable"), within=2.5)


# Finding 2: the timer read itself waits in a query that does not answer. Its 1-second bound does
# not wait for the query cancel.
async def test_timer_bound_does_not_wait_for_cancel(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    slow_server_cancel(monkeypatch)

    async def stuck(connection: AsyncConnection, *args: Any) -> float | None:
        # Packet 055: the timer reads nothing when the connection opens (the admission gives the
        # first deadline), so its first read is the read at the deadline
        await connection.execute(text("SELECT pg_sleep(30)"))
        return await session_time_left(connection, *args)

    monkeypatch.setattr(connection_module, "session_time_left", stuck)
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    await set_idle_deadline(world.engine, token, app.state.session_limits.idle_seconds, 1.5)
    async with serve(app) as url, live_client(url, token) as client:
        await only_connection(app)
        deadline = await deadline_epoch(world.engine, token, app.state.session_limits.idle_seconds)
        assert await close_of(client) == (4002, "unavailable")
        assert time.time() < deadline + 2.5
    async with asyncio.timeout(SLOW_CANCEL_SECONDS + 15):
        while len(app.state.live_registry.cleanup) or await _sleeping(world):
            await asyncio.sleep(0.1)


# Finding 3 (AC3): a client that does not acknowledge the close keeps its transport open. The
# process limit still counts it until the transport closes, then frees the place.
async def test_slot_held_until_transport_closes(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(registry_module, "MAX_CONNECTIONS", 1)
    first = (await world.browser(app, "contributor")).session_token
    second = (await world.browser(app, "owner")).session_token
    assert first is not None and second is not None
    await set_absolute_deadline(world.engine, first, 1.0)
    async with serve(app) as url:
        sock = await _stopped_reader(url, first)  # it never reads, so it never acknowledges
        try:
            protocol = (await only_connection(app))._websocket._receive.__self__  # type: ignore[attr-defined]
            await until(lambda: protocol.close_sent, timeout=5)
            await asyncio.sleep(0.5)
            assert not protocol.disconnected
            with pytest.raises(InvalidStatus) as refused:
                async with dial(url, second):
                    pass
            assert refused.value.response.status_code == 503
        finally:
            sock.close()  # the transport now closes, and the place is free
        await until(lambda: len(app.state.live_registry) == 0, timeout=5)
        async with live_client(url, second):
            await until(lambda: len(app.state.live_registry) == 1)
