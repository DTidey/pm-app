"""The re-examination after a `LISTEN` reconnect and the reconciliation cadence -- packet 027 AC8,
round 3 finding 4.

DEC-45.8: a re-examination after each `LISTEN` reconnect and a 5-second reconciliation cover a
lost `session_ended`. The listen hooks run once `LISTEN` succeeds, before the catch-up read of the
outbox. The reconciliation runs on a fixed cadence from the start of each run, so a session end
closes within the cadence plus one query.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import World, run
from conftest import RUNTIME_ROLE
from live_support import close_of, live_client, only_connection, serve
from outbox_support import running_hub
from pm.auth.sessions import valid_session_ids
from pm.auth.tokens import session_token_hash
from pm.live import registry as registry_module
from pm.live.hub import HubEvent

LISTEN_BACKEND = (
    "SELECT pid FROM pg_stat_activity"
    " WHERE usename = :role AND datname = current_database() AND query LIKE 'LISTEN %'"
)
# A valid task.changed payload for each row, without NOTIFY (spec 026, "Event types")
BACKLOG = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " SELECT gen_random_uuid(), nextval('outbox_pos'), 'task.changed', jsonb_build_object("
    "'task_id', gen_random_uuid()::text, 'project_id', null, 'team_id', gen_random_uuid()::text,"
    " 'change', 'detail', 'fields', jsonb_build_array('backlog'))"
    " FROM generate_series(1, :rows)"
)
ROWS = 3000


# Finding 4: after a LISTEN reconnect the hook runs before the catch-up read of the backlog
async def test_listen_hook_before_catch_up(world: World, identity_urls: tuple[str, str]) -> None:
    runtime: AsyncEngine = create_async_engine(identity_urls[1])
    order: list[str] = []
    try:
        async with running_hub(runtime) as probe:

            async def hook() -> None:  # packet 028: the listen hooks are async
                order.append("listen")

            probe.hub.add_listen_hook(hook)
            probe.hub.add_receiver(
                lambda message: order.append("event") if isinstance(message, HubEvent) else None
            )
            async with world.engine.begin() as connection:
                pid = (
                    await connection.execute(text(LISTEN_BACKEND), {"role": RUNTIME_ROLE})
                ).scalar_one()
                await connection.execute(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
            await run(world.engine, BACKLOG, rows=ROWS)  # committed while LISTEN is down
            await probe.until(lambda: order.count("event") >= ROWS, timeout=20)
    finally:
        await runtime.dispose()
    assert order.index("listen") < order.index("event")


class _RecordedClock:
    """Packet 058 round 4: the event loop of the reconciliation. It records each reading of the
    loop clock, and forwards every other name."""

    def __init__(self, loop: asyncio.AbstractEventLoop, readings: list[float]) -> None:
        self._loop = loop
        self._readings = readings

    def __getattr__(self, name: str) -> Any:
        return getattr(self._loop, name)

    def time(self) -> float:
        reading = self._loop.time()
        self._readings.append(reading)
        return reading


class _RecordedDeadlines:
    """Packet 058: the `asyncio` of the registry module. It records each deadline of
    `asyncio.timeout_at()`, on the loop clock, and forwards every other name. Round 4: it also
    records each loop clock reading of the registry (only run_reconciliation() reads it)."""

    def __init__(self) -> None:
        self.deadlines: list[float] = []
        self.readings: list[float] = []
        # Round 5: the ordered events of the registry, each with the ticker turn of that moment:
        # the end of each timeout_at() wait, each asyncio.sleep(), each dispatch of the query
        # task (create_task(), only reconcile() calls it) and each query start.
        self.events: list[tuple[str, int]] = []
        self.turns = [0]

    def __getattr__(self, name: str) -> Any:
        return getattr(asyncio, name)

    def get_running_loop(self) -> Any:
        return _RecordedClock(asyncio.get_running_loop(), self.readings)

    def timeout_at(self, when: float | None) -> Any:
        assert when is not None
        self.deadlines.append(when)
        return _RecordedTimeout(asyncio.timeout_at(when), lambda: self.event("wait ended"))

    def create_task(self, coro: Any, **kwargs: Any) -> Any:
        self.event("dispatch")
        return asyncio.create_task(coro, **kwargs)

    async def sleep(self, delay: float, result: Any = None) -> Any:
        self.event("sleep")
        return await asyncio.sleep(delay, result)

    def event(self, name: str) -> None:
        self.events.append((name, self.turns[0]))


class _RecordedTimeout:
    """Round 5: an asyncio.timeout_at() that records the end of its wait, also on expiry."""

    def __init__(self, inner: asyncio.Timeout, ended: Callable[[], None]) -> None:
        self._inner = inner
        self._ended = ended

    async def __aenter__(self) -> Any:
        return await self._inner.__aenter__()

    async def __aexit__(self, *exc: Any) -> Any:
        try:
            return await self._inner.__aexit__(*exc)
        finally:
            self._ended()


# Finding 4: the reconciliation starts every RECONCILE_SECONDS, measured from the start of each
# run, also when its query is slow. A session that ends just after a snapshot closes on the next
# run, within the cadence plus one query. Packet 058: the checks compare loop-clock order and run
# counts, not wall-clock gaps, so a slow runner cannot fail them.
async def test_fixed_cadence(app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry_module, "RECONCILE_SECONDS", 1.0)
    recorded = _RecordedDeadlines()
    monkeypatch.setattr(registry_module, "asyncio", recorded)
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    starts: list[float] = []  # the loop clock when each run's query starts

    async def slow(*args: Any) -> set[Any]:
        starts.append(asyncio.get_running_loop().time())
        recorded.event("query")
        found = await valid_session_ids(*args)
        if len(starts) == 2:  # the sign-out commits just after this snapshot
            await run(
                world.engine,
                "DELETE FROM session WHERE token_hash = :h",
                h=session_token_hash(token),
            )
        await asyncio.sleep(0.4)
        return found

    monkeypatch.setattr(registry_module, "valid_session_ids", slow)
    registry = app.state.live_registry
    closed_in_run: list[int] = []
    real_close = registry._close_session

    def close_session(*args: Any) -> None:
        closed_in_run.append(len(starts))
        real_close(*args)

    monkeypatch.setattr(registry, "_close_session", close_session)
    async with serve(app) as url, live_client(url, token) as client:
        await only_connection(app)
        stop = asyncio.Event()

        async def ticker() -> None:
            while not stop.is_set():
                recorded.turns[0] += 1
                await asyncio.sleep(0)

        ticking = asyncio.create_task(ticker())
        task = asyncio.create_task(registry.run_reconciliation())
        try:
            assert await close_of(client) == (4001, "session_ended")
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            stop.set()
            await ticking
    # Round 5 (Codex finding 4): the end of each wait dispatches the query with no extra wait.
    # Each dispatch comes right after the end of a wait, in the same loop turn: no await of the
    # registry between them. A count of turns, not time: any sleep after the wait fails here.
    dispatches = [n for n, (name, _turn) in enumerate(recorded.events) if name == "dispatch"]
    assert len(dispatches) >= 3, recorded.events
    for n in dispatches:
        (before, at_end), (_dispatch, at_dispatch) = recorded.events[n - 1], recorded.events[n]
        assert (before, at_dispatch) == ("wait ended", at_end), recorded.events[: n + 1]
        assert recorded.events[n + 1][0] == "query", recorded.events[: n + 2]
    # The deadline of run k + 1 is the start of run k plus the cadence. It is set before the
    # query of run k starts, so the 0.4-second query does not move it. A cadence measured from
    # the end of each run sets it at least 0.4 seconds after that query start.
    following = recorded.deadlines[1 : len(starts) + 1]
    assert len(starts) >= 3 and len(following) >= 2, (starts, recorded.deadlines)
    # Round 4 (Codex finding 4): reading k of the loop clock computes deadline k. The first
    # deadline is the first reading, and every later one is its reading plus exactly the 1-second
    # cadence. Float arithmetic, not a wall-clock margin: a 0.5-second cadence fails here.
    readings = recorded.readings[: len(recorded.deadlines)]
    assert len(readings) == len(recorded.deadlines), (recorded.readings, recorded.deadlines)
    assert recorded.deadlines[0] == readings[0]
    offsets = [
        deadline - read for deadline, read in zip(recorded.deadlines[1:], readings[1:], strict=True)
    ]
    assert offsets == pytest.approx([1.0] * len(offsets), abs=1e-6), offsets
    # The reading for run k + 1 comes before the query of run k starts, so the query time does
    # not move the cadence.
    assert all(read <= start for read, start in zip(readings[1:], starts, strict=False)), (
        readings,
        starts,
    )
    assert closed_in_run == [3]  # the next run after the snapshot that missed the sign-out


# Round 4, finding 1 (AC8, ADR-0009): with the real cadence and query limit, a sign-out that
# commits just after a snapshot, with a lost session_ended, closes the socket within 5 seconds.
# The snapshot query takes 0.5 seconds here.
async def test_lost_sign_out_closes_within_five_seconds(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    ended: list[float] = []

    async def snapshot(*args: Any) -> set[Any]:
        found = await valid_session_ids(*args)
        if not ended:
            await run(
                world.engine,
                "DELETE FROM session WHERE token_hash = :h",
                h=session_token_hash(token),
            )
            ended.append(time.monotonic())
        await asyncio.sleep(0.5)
        return found

    monkeypatch.setattr(registry_module, "valid_session_ids", snapshot)
    registry = app.state.live_registry
    async with serve(app) as url, live_client(url, token) as client:
        await only_connection(app)
        task = asyncio.create_task(registry.run_reconciliation())
        try:
            assert await close_of(client) == (4001, "session_ended")
            closed_at = time.monotonic()
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    assert closed_at - ended[0] < 5.0, closed_at - ended[0]


# Round 4, finding 1 (PM-52 A): a session query that does not answer within its limit closes every
# connection that the check covers with unavailable. It does not wait for the query cancel.
async def test_unanswered_session_query_fails_closed(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_cancel = psycopg.AsyncConnection._try_cancel

    async def slow_cancel(self: Any, *, timeout: float = 5.0) -> None:
        await asyncio.sleep(6.0)
        await real_cancel(self, timeout=timeout)

    monkeypatch.setattr(psycopg.AsyncConnection, "_try_cancel", slow_cancel)

    async def unanswered(connection: AsyncConnection, *args: Any) -> set[Any]:
        await connection.execute(text("SELECT pg_sleep(30)"))
        return await valid_session_ids(connection, *args)

    monkeypatch.setattr(registry_module, "valid_session_ids", unanswered)
    first = (await world.browser(app, "contributor")).session_token
    second = (await world.browser(app, "owner")).session_token
    assert first is not None and second is not None
    registry = app.state.live_registry
    async with serve(app) as url, live_client(url, first) as one, live_client(url, second) as two:
        await asyncio.sleep(0.3)
        started = time.monotonic()
        task = asyncio.create_task(registry.run_reconciliation())
        try:
            assert await close_of(one) == (4002, "unavailable")
            assert await close_of(two) == (4002, "unavailable")
            assert time.monotonic() - started < 2.5
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    async with asyncio.timeout(20):
        while len(registry.cleanup):
            await asyncio.sleep(0.1)
