"""The own pool of the fail-closed live checks -- packet 053 AC11 to AC14.

P (packet 053): the access watcher (AC-27 rule 18) and the session reconciliation (DEC-45.8) read
through their own engine of three connections, outside the request pool. A full request pool (for
example 100 board loads after a reconnect burst) cannot make them fail closed. Their fail-closed
rules and limits stay.
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import time
from collections import Counter
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import event, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from access_support import World
from live_support import close_of, live_client
from pm.db.engine import LIVE_CHECK_POOL_SIZE
from pm.live import registry as registry_module
from pm.live.access import FAIL_CLOSED_SECONDS, AccessWatcher
from pm.live.registry import LiveRegistry
from pm.policy.models import disclosure_revision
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
    """The backend PIDs of every connection of the live check pool, held together."""
    async with contextlib.AsyncExitStack() as stack:
        engine: AsyncEngine = app.state.live_check_engine
        held = [
            await stack.enter_async_context(engine.connect()) for _ in range(LIVE_CHECK_POOL_SIZE)
        ]
        return {int(await connection.scalar(PID)) for connection in held}


# AC11: both fail-closed checks use their own engine of three connections, apart from the request
# engine. The hand-off and the deadline timer keep the request engine
def test_checks_have_their_own_pool(app: FastAPI) -> None:
    check_engine: AsyncEngine = app.state.live_check_engine
    watcher: AccessWatcher = app.state.live_access
    registry = app.state.live_registry
    assert LIVE_CHECK_POOL_SIZE == 3
    assert check_engine is not app.state.engine
    assert watcher.engine is check_engine
    assert registry.check_engine is check_engine
    assert registry.engine is app.state.engine
    assert check_engine.pool.size() == 3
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


# AC14 (round 3, Codex finding 3): after the database ends every connection of the live check
# pool, the access check and the session reconciliation each run a query that succeeds, on a new
# backend, and give the connection back. The test opens no connection of its own after the loss,
# so it cannot replace a stale connection that the checks did not use
async def test_connections_reopen_after_loss(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    check_engine: AsyncEngine = app.state.live_check_engine
    pool_events: list[tuple[str, float, int]] = []  # (checkout or checkin, time, backend PID)

    def on_pool(kind: str) -> Any:
        def record(dbapi: Any, entry: Any, *args: Any) -> None:
            pid = entry.driver_connection.info.backend_pid if entry.driver_connection else -1
            pool_events.append((kind, time.monotonic(), pid))

        return record

    checkout, checkin = on_pool("checkout"), on_pool("checkin")
    event.listen(check_engine.sync_engine, "checkout", checkout)
    event.listen(check_engine.sync_engine, "checkin", checkin)
    successes = await record_check_successes(monkeypatch)
    token = await token_of(world, app, "contributor")
    try:
        async with live_client(url, token) as client:
            await subscribed(client, "i", board(INTRANET))
            lost = await check_pids(app)  # before the loss: the two backends of the pool
            async with app.state.engine.connect() as runtime:  # the same role can end them
                for pid in lost:
                    assert await runtime.scalar(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
            ended = time.monotonic()
            await both_checks_succeed_after(successes, ended)
            after = [(kind, pid) for kind, at, pid in pool_events if at >= ended]
            assert after, "no check took a connection after the loss"
            assert not {pid for _, pid in after} & lost, "a check used a lost backend"
            # A success is recorded after the check left its `async with`, so its connection went
            # back first: each check gave back at least one connection on a new backend
            assert sum(1 for kind, _ in after if kind == "checkin") >= 2
            await still_open(client, HOLD_SECONDS)
    finally:
        event.remove(check_engine.sync_engine, "checkout", checkout)
        event.remove(check_engine.sync_engine, "checkin", checkin)


async def record_check_successes(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[float]]:
    """The end times of each successful query of the access check and of the reconciliation."""
    successes: dict[str, list[float]] = {"access": [], "reconciliation": []}
    real_read, real_valid = AccessWatcher._read_revision, LiveRegistry._valid

    async def read(self: AccessWatcher) -> int:
        value = await real_read(self)
        successes["access"].append(time.monotonic())
        return value

    async def valid(self: LiveRegistry, session_ids: set[Any]) -> set[Any]:
        found = await real_valid(self, session_ids)
        successes["reconciliation"].append(time.monotonic())
        return found

    monkeypatch.setattr(AccessWatcher, "_read_revision", read)
    monkeypatch.setattr(LiveRegistry, "_valid", valid)
    return successes


async def both_checks_succeed_after(successes: dict[str, list[float]], ended: float) -> None:
    """Wait until each check has a successful query after `ended`. The reconciliation runs every
    3 seconds and the revision read every second, so 10 seconds is enough."""
    deadline = time.monotonic() + 10.0
    while not all(any(at > ended for at in times) for times in successes.values()):
        assert time.monotonic() < deadline, f"a check did not succeed after the loss: {successes}"
        await asyncio.sleep(0.05)


# Round 4 (Codex finding 1, AC18): three callers use the live check pool, and they can run at the
# same time: the reconciliation of the `LISTEN` reconnect hook, the periodic reconciliation and
# the access watcher. Each one holds its connection until all three hold one. With fewer
# connections than callers, a reconciliation waits past its 1-second bound and fails closed
GATED: contextvars.ContextVar[bool] = contextvars.ContextVar("gated", default=False)


async def test_three_callers_at_once_close_nothing(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    registry: LiveRegistry = app.state.live_registry
    watcher: AccessWatcher = app.state.live_access
    barrier = asyncio.Barrier(3)
    met: list[str] = []

    async def meet(name: str) -> None:
        """Only the three calls of this test wait. The background loops pass through."""
        if GATED.get():
            with contextlib.suppress(TimeoutError, asyncio.BrokenBarrierError):
                async with asyncio.timeout(3.0):
                    await barrier.wait()
                    met.append(name)

    real_valid = getattr(registry_module, "valid_session_ids")  # noqa: B009 - not re-exported

    async def valid(connection: Any, *args: Any) -> Any:
        await meet("reconciliation")  # the connection of the reconciliation is checked out here
        return await real_valid(connection, *args)

    async def read(self: AccessWatcher) -> int:
        async with self.engine.connect() as connection:  # the same read as `_read_revision()`
            await meet("access")
            return int(await connection.scalar(select(disclosure_revision.c.value)) or 0)

    monkeypatch.setattr(registry_module, "valid_session_ids", valid)
    monkeypatch.setattr(AccessWatcher, "_read_revision", read)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        before = registry.stats.closures.copy()

        async def gated(call: Any) -> Any:
            GATED.set(True)
            return await call

        hook, periodic, tick = await asyncio.gather(
            gated(registry.listening()), gated(registry.reconcile()), gated(watcher.tick(True))
        )
        assert sorted(met) == ["access", "reconciliation", "reconciliation"], met
        assert periodic is True and tick is True and hook is None
        assert registry.stats.closures - before == Counter()
        await still_open(client, HOLD_SECONDS)
