"""The own pool of the fail-closed live checks -- packet 053 AC11 to AC14.

P (packet 053): the access watcher (AC-27 rule 18) and the session reconciliation (DEC-45.8) read
through their own engine of two connections, outside the request pool. A full request pool (for
example 100 board loads after a reconnect burst) cannot make them fail closed. Their fail-closed
rules and limits stay.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from access_support import World
from live_support import close_of, live_client
from pm.db.engine import LIVE_CHECK_POOL_SIZE
from pm.live.access import FAIL_CLOSED_SECONDS, AccessWatcher
from subscription_support import INTRANET, RESEARCH, board, running, subscribed, token_of

CLOSURE_SECONDS = 5.0
# Longer than the fail-closed limit plus the close frame: a check that waits for the request
# pool would close the connection within this time
HOLD_SECONDS = FAIL_CLOSED_SECONDS + 2.0
# The default QueuePool of the request engine: 5 connections and 10 overflow
REQUEST_POOL_CONNECTIONS = 15
PID = text("SELECT pg_backend_pid()")


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


@contextlib.asynccontextmanager
async def whole_pool(engine: AsyncEngine) -> AsyncIterator[None]:
    """Hold every connection of the request pool, so no request and no read gets one."""
    async with contextlib.AsyncExitStack() as stack:
        for _ in range(REQUEST_POOL_CONNECTIONS):
            await stack.enter_async_context(engine.connect())
        yield


async def still_open(client: object, seconds: float) -> None:
    """The live connection stays open for `seconds`: no close of any kind."""
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(close_of(client), seconds)  # type: ignore[arg-type]


async def check_pids(app: FastAPI) -> set[int]:
    """The backend PIDs of both connections of the live check pool, held together."""
    async with contextlib.AsyncExitStack() as stack:
        engine: AsyncEngine = app.state.live_check_engine
        held = [await stack.enter_async_context(engine.connect()) for _ in range(2)]
        return {int(await connection.scalar(PID)) for connection in held}


# AC11: both fail-closed checks use their own engine of two connections, apart from the request
# engine. The hand-off and the deadline timer keep the request engine
def test_checks_have_their_own_pool(app: FastAPI) -> None:
    check_engine: AsyncEngine = app.state.live_check_engine
    watcher: AccessWatcher = app.state.live_access
    registry = app.state.live_registry
    assert LIVE_CHECK_POOL_SIZE == 2
    assert check_engine is not app.state.engine
    assert watcher.engine is check_engine
    assert registry.check_engine is check_engine
    assert registry.engine is app.state.engine
    assert check_engine.pool.size() == 2
    assert check_engine.pool._max_overflow == 0


# AC12: with every request connection held, the access check still reads the new revision and
# examines every subscription, and the reconciliation (every 3 seconds) closes nothing. The
# revision comes through the owner role, as the independent 1-second signal (AT-102 point 3).
# It closes no subscription, because a closure frame leaves through a hand-off on the request
# pool (an open risk of spec 053)
async def test_check_runs_when_request_pool_is_exhausted(
    app: FastAPI, world: World, url: str, owner_async_engine: AsyncEngine
) -> None:
    watcher: AccessWatcher = app.state.live_access
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        await subscribed(client, "r", board(RESEARCH))
        async with whole_pool(app.state.engine):
            async with owner_async_engine.begin() as owner:
                revision = int(
                    await owner.scalar(
                        text("UPDATE disclosure_revision SET value = value + 1 RETURNING value")
                    )
                    or 0
                )
            started = time.monotonic()
            while watcher._examined != revision:
                assert time.monotonic() - started < CLOSURE_SECONDS, "the check did not run"
                await asyncio.sleep(0.05)
            await still_open(client, HOLD_SECONDS)


# AC13: the access check still fails closed when its own connection cannot reach the database
async def test_fails_closed_when_database_unreachable(app: FastAPI, world: World, url: str) -> None:
    watcher: AccessWatcher = app.state.live_access
    unreachable = create_async_engine(
        "postgresql+psycopg://nobody@127.0.0.1:9/none", connect_args={"connect_timeout": 1}
    )
    token = await token_of(world, app, "contributor")
    try:
        async with live_client(url, token) as client:
            await subscribed(client, "i", board(INTRANET))
            watcher.engine = unreachable
            started = time.monotonic()
            assert await close_of(client) == (4002, "unavailable")
            assert time.monotonic() - started < CLOSURE_SECONDS
    finally:
        await unreachable.dispose()


# AC14: lost connections (a database restart or failover) are replaced at the next check, and
# each connection goes back to the pool after each check
async def test_connections_reopen_after_loss(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        lost = await check_pids(app)
        async with app.state.engine.connect() as runtime:  # the same role can end its backends
            for pid in lost:
                assert await runtime.scalar(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
        await still_open(client, HOLD_SECONDS)
        assert not (await check_pids(app)) & lost
        assert app.state.live_check_engine.pool.checkedout() == 0
