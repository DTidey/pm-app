"""The first deadline of the timer comes from the handshake admission -- packet 055 AC14 to AC16.

Round 2 (David, option A): the admission already reads the session on the request pool. The same
read gives the seconds left until the earlier session deadline (AC-27 rule 21). The deadline timer
starts from that value, so it makes no read of its own when the connection opens. It reads the
session at each deadline, through the live connection pool, as before.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World
from live_pool_support import REQUEST_POOL_CONNECTIONS, pool_events
from live_support import (
    close_of,
    deadline_epoch,
    live_client,
    only_connection,
    set_absolute_deadline,
    set_idle_deadline,
    until,
)
from pm.auth.sessions import check_session_time_left
from pm.db.engine import LIVE_CONNECTION_POOL_SIZE
from pm.live import router as router_module
from pm.live.connection import LiveConnection
from pm.live.registry import RECONCILE_QUERY_SECONDS, RECONCILE_SECONDS
from subscription_support import running, token_of

OPEN_WAIT_SECONDS = 0.5  # longer than a timer read on an idle pool
CLOSE_TOLERANCE_SECONDS = 1.0  # the read at the deadline and the close frame
# ADR-0009: a closure that the timer does not know comes from the reconciliation: one cadence,
# one query bound and one close frame
RECONCILE_LIMIT_SECONDS = RECONCILE_SECONDS + RECONCILE_QUERY_SECONDS + 1.0


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def record_timer_reads(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The wall-clock time of each session read of a deadline timer."""
    reads: list[float] = []
    real = LiveConnection._time_left

    async def time_left(self: LiveConnection) -> tuple[float, float | None, float]:
        reads.append(time.time())
        return await real(self)

    monkeypatch.setattr(LiveConnection, "_time_left", time_left)
    return reads


def record_admissions(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The seconds left that each handshake admission read gave."""
    given: list[float] = []

    async def admitted(connection: Any, *args: Any) -> Any:
        found = await check_session_time_left(connection, *args)
        if found is not None:
            given.append(found[1])
        return found

    monkeypatch.setattr(router_module, "check_session_time_left", admitted)
    return given


# AC14: the timer starts from the admission value. While the connection opens and waits, nothing
# checks out a connection of the live connection pool, and the timer makes no read
async def test_timer_starts_from_admission_without_pool_checkout(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)
    given = record_admissions(monkeypatch)
    token = await token_of(world, app, "contributor")
    idle = app.state.session_limits.idle_seconds
    with pool_events(app.state.live_connection_engine) as events:
        async with live_client(url, token):
            connection = await only_connection(app)
            await until(lambda: connection._admitted is None)  # the timer took the value
            await asyncio.sleep(OPEN_WAIT_SECONDS)
            assert not connection.closing
            assert reads == [] and events == []
    (left,) = given
    expected = await deadline_epoch(world.engine, token, idle) - time.time()
    assert abs(left - expected) < 5.0  # the same deadline, measured a few seconds apart


# AC15: the timer closes the connection at the deadline that the admission gave, and the close
# is not early. Packet 059 (AC1): this deadline is the absolute expiry, so no read takes place
async def test_timer_closes_at_the_admission_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)
    token = await token_of(world, app, "contributor")
    await set_absolute_deadline(world.engine, token, 2.0)
    deadline = await deadline_epoch(world.engine, token, app.state.session_limits.idle_seconds)
    async with live_client(url, token) as client:
        assert await close_of(client) == (4001, "session_ended")
        closed_at = time.time()
    assert deadline - 0.1 <= closed_at < deadline + CLOSE_TOLERANCE_SECONDS
    assert reads == []  # packet 059: the absolute expiry closes without a read


# AC16: a session that ends earlier than the admission value said still closes on time. The
# absolute deadline moves forward after the handshake. The reconciliation closes the connection
# within its limit, as before this packet, when the timer read at connect time was stale too
async def test_early_expiry_still_closes_on_time(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await only_connection(app)
        await set_absolute_deadline(world.engine, token, 0.5)
        deadline = await deadline_epoch(world.engine, token, app.state.session_limits.idle_seconds)
        assert await close_of(client) == (4001, "session_ended")
        closed_at = time.time()
    assert closed_at < deadline + RECONCILE_LIMIT_SECONDS, closed_at - deadline


# ---- round 3 (Codex finding 1): the loop clock is taken after the pool checkout ----

EARLY_MARGIN_SECONDS = 0.1  # the deadline is read from the database, the reads from the host


async def hold_connections(
    engine: AsyncEngine, count: int, seconds: float, held: asyncio.Event
) -> None:
    """Hold `count` connections of `engine` for `seconds` after the last one, so a checkout waits
    that long. `held` is set when the holder has all of them."""
    async with contextlib.AsyncExitStack() as stack:
        for _ in range(count):
            await stack.enter_async_context(engine.connect())
        held.set()
        await asyncio.sleep(seconds)


@contextlib.asynccontextmanager
async def checkout_delayed(engine: AsyncEngine, count: int, seconds: float) -> AsyncIterator[None]:
    """Every connection of a pool is held for `seconds` from the start of the block. The block
    starts only when the holder has every connection, so no checkout of the block gets one."""
    held = asyncio.Event()
    holder = asyncio.create_task(hold_connections(engine, count, seconds, held))
    await asyncio.wait_for(held.wait(), 30.0)
    try:
        yield
    finally:
        await holder


# Round 3 (Codex finding 1): the admission waits 1.5 seconds for a request pool connection. The
# timer still starts from the time of the query, so it neither reads nor closes before the real
# deadline. With the clock taken before the checkout, it read 1.5 seconds early
async def test_admission_checkout_wait_does_not_make_the_timer_early(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)
    token = await token_of(world, app, "contributor")
    await set_absolute_deadline(world.engine, token, 3.5)
    deadline = await deadline_epoch(world.engine, token, app.state.session_limits.idle_seconds)
    async with checkout_delayed(app.state.engine, REQUEST_POOL_CONNECTIONS, 1.5):
        async with live_client(url, token) as client:
            assert await close_of(client) == (4001, "session_ended")
            closed_at = time.time()
    # Packet 059: no read at all. The absolute expiry closes at the end of the admission query
    # window, so the checkout wait does not make the close early
    assert reads == [], (reads, deadline)
    assert deadline - EARLY_MARGIN_SECONDS <= closed_at < deadline + CLOSE_TOLERANCE_SECONDS


# Round 3, generalising check: the timer read at a deadline waits about 0.7 seconds for a live
# connection pool connection. The next deadline still comes from the time of the query, so the
# timer makes no early read before the real deadline. Packet 059: the deadline is an idle
# deadline, because the absolute expiry closes without a read
async def test_timer_checkout_wait_does_not_make_the_next_read_early(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)

    async def admitted_soon(connection: Any, *args: Any) -> Any:  # the first deadline at once
        found = await check_session_time_left(connection, *args)
        return None if found is None else (found[0], min(found[1], 0.1), found[2])

    monkeypatch.setattr(router_module, "check_session_time_left", admitted_soon)
    token = await token_of(world, app, "contributor")
    await set_idle_deadline(world.engine, token, app.state.session_limits.idle_seconds, 3.0)
    deadline = await deadline_epoch(world.engine, token, app.state.session_limits.idle_seconds)
    engine: AsyncEngine = app.state.live_connection_engine
    async with checkout_delayed(engine, LIVE_CONNECTION_POOL_SIZE, 0.7):
        async with live_client(url, token) as client:
            assert await close_of(client) == (4001, "session_ended")
            closed_at = time.time()
    # The first read waits in the checkout. Every later read comes at the real deadline
    assert len(reads) >= 2, (reads, deadline)
    assert all(at >= deadline - EARLY_MARGIN_SECONDS for at in reads[1:]), (reads, deadline)
    assert deadline - EARLY_MARGIN_SECONDS <= closed_at < deadline + CLOSE_TOLERANCE_SECONDS


# Round 4 (Codex F1, AC15): the admission query takes 0.5 seconds. The router takes its clock
# before the query, so the timer reads about 0.5 seconds early. That read finds the session still
# valid and re-arms the timer. The connection still closes with `session_ended` at the deadline.
# Packet 059: the deadline is an idle deadline, because the absolute expiry closes without a read
async def test_slow_admission_query_rearms_and_closes_at_the_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    query_delay = 0.5
    reads = record_timer_reads(monkeypatch)

    async def slow_query(connection: Any, *args: Any) -> Any:
        await asyncio.sleep(query_delay)  # inside the query step: after the router clock
        return await check_session_time_left(connection, *args)

    monkeypatch.setattr(router_module, "check_session_time_left", slow_query)
    token = await token_of(world, app, "contributor")
    await set_idle_deadline(world.engine, token, app.state.session_limits.idle_seconds, 2.5)
    deadline = await deadline_epoch(world.engine, token, app.state.session_limits.idle_seconds)
    async with live_client(url, token) as client:
        assert await close_of(client) == (4001, "session_ended")
        closed_at = time.time()
    assert len(reads) >= 2, (reads, deadline)
    earliest = deadline - query_delay - EARLY_MARGIN_SECONDS
    assert earliest <= reads[0] < deadline - 0.2, (reads, deadline)  # the early read
    assert all(at >= deadline - EARLY_MARGIN_SECONDS for at in reads[1:]), (reads, deadline)
    assert deadline - EARLY_MARGIN_SECONDS <= closed_at < deadline + CLOSE_TOLERANCE_SECONDS
