"""The absolute expiry without a database read -- packet 059 AC1 to AC3 (Codex F1 of `e84d109`).

AC-27 rule 21: the connection closes when the idle or absolute session deadline passes. The
absolute deadline never moves later, and the handshake admission already reads it. So the
connection closes at the absolute expiry from the admission value, with no read of the live
connection pool. The timer reads the session only for an earlier end, the idle deadline, which
another tab can extend (SES-01 item 7). That read keeps its 1-second bound and fails closed.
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
from pm.live.connection import TIMER_READ_SECONDS, LiveConnection
from subscription_support import running, token_of

ON_TIME_SECONDS = 0.5  # AC2: the close frame after the expiry, with no read
EARLY_MARGIN_SECONDS = 0.1  # the deadline is read from the database, the close on the host


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def record_timer_reads(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The wall-clock start time of each session read of a deadline timer."""
    reads: list[float] = []
    real = LiveConnection._time_left

    async def time_left(self: LiveConnection) -> tuple[float, float | None, float]:
        reads.append(time.time())
        return await real(self)

    monkeypatch.setattr(LiveConnection, "_time_left", time_left)
    return reads


@contextlib.asynccontextmanager
async def pool_taken(engine: AsyncEngine) -> AsyncIterator[None]:
    """Every connection of the live connection pool is held for the whole block."""
    async with contextlib.AsyncExitStack() as stack:
        for _ in range(LIVE_CONNECTION_POOL_SIZE):
            await stack.enter_async_context(engine.connect())
        yield


async def _idle(app: FastAPI) -> int:
    idle: int = app.state.session_limits.idle_seconds
    return idle


# AC1: the absolute expiry comes first. The connection closes with `session_ended` at the expiry
# that the admission gave, never late, and the timer makes no session read
async def test_absolute_expiry_closes_without_a_read(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)
    token = await token_of(world, app, "contributor")
    await set_absolute_deadline(world.engine, token, 1.5)
    deadline = await deadline_epoch(world.engine, token, await _idle(app))
    async with live_client(url, token) as client:
        assert await close_of(client) == (4001, "session_ended")
        closed_at = time.time()
    assert reads == []
    assert deadline - EARLY_MARGIN_SECONDS <= closed_at < deadline + ON_TIME_SECONDS


# AC2 (Codex F1): with all 15 connections of the live connection pool held, the connection still
# closes with `session_ended` at its absolute expiry. Before packet 059 the timer read waited 1
# second for the pool and closed the connection with `unavailable`
async def test_absolute_expiry_closes_with_the_pool_full(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)
    token = await token_of(world, app, "contributor")
    await set_absolute_deadline(world.engine, token, 2.0)
    deadline = await deadline_epoch(world.engine, token, await _idle(app))
    async with live_client(url, token) as client:
        await only_connection(app)
        async with pool_taken(app.state.live_connection_engine):
            assert await close_of(client) == (4001, "session_ended")
            closed_at = time.time()
    assert reads == []
    assert deadline - EARLY_MARGIN_SECONDS <= closed_at < deadline + ON_TIME_SECONDS


# AC3: the idle deadline comes first. The timer reads the session there. Another tab extended
# the idle clock, so the read re-arms the timer. The later absolute expiry closes the connection
# with no second read
async def test_idle_read_rearms_then_expiry_closes_without_a_read(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)
    token = await token_of(world, app, "contributor")
    idle = await _idle(app)
    await set_idle_deadline(world.engine, token, idle, 1.0)
    await set_absolute_deadline(world.engine, token, 2.5)
    async with live_client(url, token) as client:
        connection = await only_connection(app)
        await until(lambda: connection._admitted is None)  # the timer took the admission value
        await set_idle_deadline(world.engine, token, idle, 60.0)  # activity in another tab
        deadline = await deadline_epoch(world.engine, token, idle)  # now the absolute expiry
        assert await close_of(client) == (4001, "session_ended")
        closed_at = time.time()
    assert len(reads) == 1, reads  # the read at the idle deadline only
    assert reads[0] < deadline - 1.0
    assert deadline - EARLY_MARGIN_SECONDS <= closed_at < deadline + ON_TIME_SECONDS


# AC3: the read at an idle deadline keeps its 1-second bound and its fail-closed close. The live
# connection pool is full, the absolute expiry is far away
async def test_idle_read_still_fails_closed(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    await set_idle_deadline(world.engine, token, await _idle(app), 1.0)
    async with live_client(url, token) as client:
        await only_connection(app)
        async with pool_taken(app.state.live_connection_engine):
            started = time.monotonic()
            assert await close_of(client) == (4002, "unavailable")
            waited = time.monotonic() - started
    assert TIMER_READ_SECONDS <= waited < 1.0 + TIMER_READ_SECONDS + ON_TIME_SECONDS, waited


# AC3: the read at the idle deadline waits for the full pool. The absolute expiry comes 0.4
# seconds later, inside the 1-second bound of the read. The expiry closes the connection with
# `session_ended` at its time, not with `unavailable` at the end of the bound
async def test_expiry_wins_over_a_waiting_read(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = record_timer_reads(monkeypatch)
    token = await token_of(world, app, "contributor")
    idle = await _idle(app)
    await set_idle_deadline(world.engine, token, idle, 1.0)
    await set_absolute_deadline(world.engine, token, 1.4)
    async with live_client(url, token) as client:
        await only_connection(app)
        async with pool_taken(app.state.live_connection_engine):
            await set_idle_deadline(world.engine, token, idle, 60.0)  # the absolute comes next
            deadline = await deadline_epoch(world.engine, token, idle)
            assert await close_of(client) == (4001, "session_ended")
            closed_at = time.time()
    assert len(reads) == 1, reads  # the read waited in the pool checkout
    assert deadline - EARLY_MARGIN_SECONDS <= closed_at < deadline + ON_TIME_SECONDS


# AC1 (option b of the spec): the admission query takes 0.5 seconds. The expiry window then spans
# 0.5 seconds, and the connection closes at its end. So the close is never early. It is late by
# at most the admission query time
async def test_slow_admission_query_does_not_make_the_expiry_early(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    query_delay = 0.5
    reads = record_timer_reads(monkeypatch)

    async def slow_query(connection: Any, *args: Any) -> Any:
        await asyncio.sleep(query_delay)  # inside the query step: between the two router clocks
        return await check_session_time_left(connection, *args)

    monkeypatch.setattr(router_module, "check_session_time_left", slow_query)
    token = await token_of(world, app, "contributor")
    await set_absolute_deadline(world.engine, token, 2.0)
    deadline = await deadline_epoch(world.engine, token, await _idle(app))
    async with live_client(url, token) as client:
        assert await close_of(client) == (4001, "session_ended")
        closed_at = time.time()
    assert reads == []
    assert deadline <= closed_at < deadline + query_delay + ON_TIME_SECONDS, closed_at - deadline
