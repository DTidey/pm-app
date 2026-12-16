"""The first deadline of the timer comes from the handshake admission -- packet 055 AC14 to AC16.

Round 2 (David, option A): the admission already reads the session on the request pool. The same
read gives the seconds left until the earlier session deadline (AC-27 rule 21). The deadline timer
starts from that value, so it makes no read of its own when the connection opens. It reads the
session at each deadline, through the live connection pool, as before.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from live_pool_support import pool_events
from live_support import (
    close_of,
    deadline_epoch,
    live_client,
    only_connection,
    set_absolute_deadline,
    until,
)
from pm.auth.sessions import check_session_time_left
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

    async def time_left(self: LiveConnection) -> float | None:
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


# AC15: the timer closes the connection at the deadline that the admission gave. Its only read
# is the read at the deadline, and the close is not early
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
    assert len(reads) == 1 and reads[0] >= deadline - 0.1, (reads, deadline)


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
