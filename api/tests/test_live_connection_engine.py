"""The live connection pool -- packet 055 AC1 to AC6.

P (packet 055): the checks of each live connection read through their own engine of 15
connections, outside the request pool: the deadline timer at each deadline (AC-27 rule 21), the
subscribe check (AC-27 rules 2-4), the hand-off with the check before send and the closure
delivery (AC-27 rules 5 and 18), and the queue screen. A full request pool cannot close a
connection through them. Their fail-closed results and deadlines stay. Round 2: the first deadline
of the timer comes from the admission read (`test_live_timer_admission.py`).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import time
import uuid
from collections import Counter
from collections.abc import AsyncIterator, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine
from websockets.asyncio.client import ClientConnection

from access_support import World
from admin_support import PLATFORM
from live_pool_support import (
    pool_events,
    pool_pids,
    still_open,
    tagged,
    whole_pool,
)
from live_support import close_of, live_client, only_connection, until
from pm.db.engine import LIVE_CHECK_POOL_SIZE, LIVE_CONNECTION_POOL_SIZE
from pm.live import access, checks, handoff, registry, subscribe
from pm.live import connection as connection_module
from pm.live.checks import Check
from pm.live.connection import TIMER_READ_SECONDS, LiveConnection
from pm.live.outqueue import QUEUE_FRAMES
from pm.live.protocol import frame
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    closed,
    next_frame,
    running,
    subscribed,
    token_of,
)

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
HOLD_SECONDS = access.FAIL_CLOSED_SECONDS + 2.0
CALLERS = ("timer", "subscribe", "hand-off")
CONNECTIONS_AT_ONCE = 5  # with three callers each: 15 callers, one for each connection


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def send_subscribe(client: ClientConnection, sub: str, topic: str) -> Any:
    return client.send(json.dumps({"type": "subscribe", "sub": sub, "topic": topic}))


async def until_subscribed(client: ClientConnection, sub: str) -> None:
    """Skip the other frames (for example a test frame) until `subscribed` for `sub`."""
    while (found := await next_frame(client)) != {"type": "subscribed", "sub": sub}:
        assert found["type"] != "error", found


@contextlib.asynccontextmanager
async def extra_timer(connection: LiveConnection) -> AsyncIterator[None]:
    """A second deadline timer of `connection`: it reads the session once, then sleeps."""
    timer = asyncio.create_task(connection._watch_deadline())
    try:
        yield
    finally:
        timer.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await timer


def record_timer_reads(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The end time of each successful session read of a deadline timer."""
    reads: list[float] = []
    real = LiveConnection._time_left

    async def time_left(self: LiveConnection) -> tuple[float, float | None, float]:
        left = await real(self)
        reads.append(time.monotonic())
        return left

    monkeypatch.setattr(LiveConnection, "_time_left", time_left)
    return reads


def record_read_results(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """The connection ID of each session read of a deadline timer that ended with a value."""
    ended: list[Any] = []
    real = LiveConnection._time_left

    async def time_left(self: LiveConnection) -> tuple[float, float | None, float]:
        found = await real(self)
        if found[1] is not None:
            ended.append(self.id)
        return found

    monkeypatch.setattr(LiveConnection, "_time_left", time_left)
    return ended


async def leave_platform(owner: AsyncEngine, world: World) -> None:
    """An access change on the owner role, outside the request pool: the contributor leaves
    Platform, so the Research board is no longer readable. The watcher sees the new revision."""
    async with owner.begin() as connection:
        await connection.execute(
            text("DELETE FROM team_membership WHERE team_id = :t AND user_id = :u"),
            {"t": PLATFORM, "u": world.users["contributor"]},
        )
        await connection.execute(text("UPDATE disclosure_revision SET value = value + 1"))


# AC1: the checks of each live connection use their own engine of 15 connections, apart from the
# request engine and the live check engine
async def test_connection_checks_have_their_own_pool(app: FastAPI, world: World, url: str) -> None:
    engine: AsyncEngine = app.state.live_connection_engine
    assert LIVE_CONNECTION_POOL_SIZE == 15
    assert engine is not app.state.engine
    assert engine is not app.state.live_check_engine
    assert app.state.live_registry.connection_engine is engine
    assert app.state.live_registry.engine is app.state.engine  # the handshake admission
    assert engine.pool.size() == 15
    assert engine.pool._max_overflow == 0
    assert engine.pool._pre_ping
    token = await token_of(world, app, "contributor")
    async with live_client(url, token):
        assert (await only_connection(app))._engine is engine


# AC2: with every request connection held, each moved check still runs. The access change comes
# through the owner role, and its closure frame leaves through a hand-off within its deadline.
# Packet 059 (Codex finding 3 of `dee3e4b`): the queue goes over its limit with frames of hidden
# tasks, so the writer runs the queue screen too. The screen drops them, and nothing closes
async def test_moved_checks_run_when_request_pool_is_exhausted(
    app: FastAPI,
    world: World,
    url: str,
    owner_async_engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reads = record_timer_reads(monkeypatch)
    screens = record_screens(monkeypatch)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        connection = await only_connection(app)
        async with whole_pool(app.state.engine):
            held = time.monotonic()
            async with extra_timer(connection):  # the deadline timer
                await until(lambda: any(at > held for at in reads), TIMER_READ_SECONDS * 2)
            assert not connection.closing
            await subscribed(client, "i", board(INTRANET))  # the subscribe check and a hand-off
            await screened_over_limit(app, connection)  # the queue screen
            assert screens == [app.state.live_connection_engine]
            assert not connection.closing
            await leave_platform(owner_async_engine, world)
            changed = time.monotonic()
            assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
            assert time.monotonic() - changed < CLOSURE_SECONDS
            await still_open(client, HOLD_SECONDS)


def record_screens(monkeypatch: pytest.MonkeyPatch) -> list[AsyncEngine]:
    """The engine of each queue screen that ended without an error."""
    screens: list[AsyncEngine] = []
    real = getattr(connection_module, "screen_queue")  # noqa: B009 - not re-exported

    async def screen(engine: AsyncEngine, *args: Any) -> Any:
        found = await real(engine, *args)
        screens.append(engine)
        return found

    monkeypatch.setattr(connection_module, "screen_queue", screen)
    return screens


async def screened_over_limit(app: FastAPI, connection: LiveConnection) -> None:
    """Queue one frame more than the limit for the open `r` subscription, each for a task that
    does not exist. No await comes between them, so the writer finds the queue over its limit and
    screens it. The screen drops every frame."""
    stats = app.state.live_registry.stats
    dropped = stats.frames_dropped
    subscription = connection.subscriptions["r"]
    for number in range(QUEUE_FRAMES + 1):
        text = frame("task.changed", sub="r", n=number)
        assert connection.enqueue(text, Check(task=uuid.uuid7()), subscription)
    await until(lambda: stats.frames_dropped - dropped == QUEUE_FRAMES + 1, CLOSURE_SECONDS)


def unreachable_engine() -> AsyncEngine:
    return create_async_engine(
        "postgresql+psycopg://nobody@127.0.0.1:9/none", connect_args={"connect_timeout": 1}
    )


async def start_check(name: str, client: ClientConnection, connection: LiveConnection) -> Any:
    """Start one moved check. Return the extra timer task, or None."""
    if name == "timer":
        return asyncio.create_task(connection._watch_deadline())
    if name == "subscribe":
        await send_subscribe(client, "r", board(RESEARCH))
    else:
        assert connection.enqueue(frame("test.fill", n=0))  # a control frame: one hand-off
    return None


# AC3: each moved check fails closed when its pool cannot reach the database. The new pool does
# not hide a database loss
@pytest.mark.parametrize("name", CALLERS)
async def test_moved_checks_fail_closed_when_database_unreachable(
    app: FastAPI, world: World, url: str, name: str
) -> None:
    unreachable = unreachable_engine()
    token = await token_of(world, app, "contributor")
    timer: asyncio.Task[None] | None = None
    try:
        async with live_client(url, token) as client:
            await subscribed(client, "i", board(INTRANET))
            connection = await only_connection(app)
            connection._engine = unreachable
            started = time.monotonic()
            timer = await start_check(name, client, connection)
            assert await close_of(client) == (4002, "unavailable")
            assert time.monotonic() - started < CLOSURE_SECONDS
    finally:
        if timer is not None:
            timer.cancel()
        await unreachable.dispose()


# AC4 (round 4 nit 1 of packet 053): after the database ends every connection of the live
# connection pool, each moved check runs a query that succeeds, on a new backend of that pool.
# Each checkout carries the name of the check that made it
async def test_moved_checks_reopen_after_loss(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: AsyncEngine = app.state.live_connection_engine
    reads = record_timer_reads(monkeypatch)
    monkeypatch.setattr(LiveConnection, "_time_left", tagged("timer", LiveConnection._time_left))
    monkeypatch.setattr(connection_module, "hand_off", tagged("hand-off", handoff.hand_off))
    monkeypatch.setattr(
        subscribe, "subscribe_allowed", tagged("subscribe", checks.subscribe_allowed)
    )
    token = await token_of(world, app, "contributor")
    with pool_events(engine) as events:
        async with live_client(url, token) as client:
            await subscribed(client, "i", board(INTRANET))
            connection = await only_connection(app)
            lost = await pool_pids(engine, LIVE_CONNECTION_POOL_SIZE)
            async with app.state.engine.connect() as runtime:  # the same role can end them
                for pid in lost:
                    assert await runtime.scalar(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
            ended = time.monotonic()
            async with extra_timer(connection):
                await until(lambda: any(at > ended for at in reads), TIMER_READ_SECONDS * 2)
            await subscribed(client, "r", board(RESEARCH))  # the subscribe check and a hand-off
            after = [(kind, pid, check) for kind, at, pid, check in events if at >= ended]
            for name in CALLERS:
                pids = {pid for kind, pid, check in after if kind == "checkout" and check == name}
                assert pids, f"{name} took no connection after the loss: {after}"
                assert not pids & lost, f"{name} used a lost backend"
            await still_open(client, HOLD_SECONDS)


# AC5: the timer, a subscribe check and a hand-off of five live connections run at the same time.
# Each extra timer has no admission value, so it reads at once, as a timer does at its deadline.
# Each of the 15 callers holds a connection of the live connection pool until all 15 hold one,
# with the request pool held. The barrier sits at the first query of each check. Packet 059 (Codex
# F2 of `e84d109`): the test waits until each timer read has ended with a value, before it cancels
# the timers, so a read that fails after the barrier cannot hide
async def test_all_callers_at_once_close_nothing(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: AsyncEngine = app.state.live_connection_engine
    gate = Gate(CONNECTIONS_AT_ONCE * len(CALLERS))
    gate.install(monkeypatch)
    timer_reads = record_read_results(monkeypatch)
    token = await token_of(world, app, "contributor")
    async with contextlib.AsyncExitStack() as stack:
        clients = [
            await stack.enter_async_context(live_client(url, token))
            for _ in range(CONNECTIONS_AT_ONCE)
        ]
        for client in clients:
            await subscribed(client, "i", board(INTRANET))
        live = app.state.live_registry
        connections: list[LiveConnection] = list(live.connections())
        before = live.stats.closures.copy()
        async with whole_pool(app.state.engine), contextlib.AsyncExitStack() as timers:
            gate.open = True
            for number, connection in enumerate(connections):
                assert connection.enqueue(frame("test.fill", n=number))  # the hand-off
            for client in clients:
                await send_subscribe(client, "r", board(RESEARCH))  # the subscribe check
            for connection in connections:  # last: the timer read has a 1-second bound
                await timers.enter_async_context(extra_timer(connection))
            await until(lambda: len(gate.met) == len(CALLERS) * CONNECTIONS_AT_ONCE, 5.0)
            # Packet 059: every extra timer ends its read with a value, with the request pool
            # still held. Only then does the stack cancel the timers
            await until(lambda: len(timer_reads) == CONNECTIONS_AT_ONCE, TIMER_READ_SECONDS * 2)
            for client in clients:
                await until_subscribed(client, "r")
        assert Counter(name for name, _ in gate.met) == dict.fromkeys(CALLERS, CONNECTIONS_AT_ONCE)
        assert all(used is engine for _, used in gate.met)
        assert sorted(timer_reads) == sorted(connection.id for connection in connections)
        assert live.stats.closures - before == Counter()
        assert not any(connection.closing for connection in connections)


class Gate:
    """A barrier at the first query of each moved check. Only the calls while `open` wait."""

    def __init__(self, parties: int) -> None:
        self.barrier = asyncio.Barrier(parties)
        self.open = False
        self.met: list[tuple[str, AsyncEngine]] = []

    async def meet(self, name: str, connection: AsyncConnection) -> None:
        if not self.open:
            return
        with contextlib.suppress(TimeoutError, asyncio.BrokenBarrierError):
            async with asyncio.timeout(3.0):
                await self.barrier.wait()
                self.open = False  # a later hand-off, for example of `subscribed`, passes
                self.met.append((name, connection.engine))

    def wrap(self, name: str, real: Callable[..., Any]) -> Callable[..., Any]:
        async def call(connection: AsyncConnection, *args: Any) -> Any:
            await self.meet(name, connection)
            return await real(connection, *args)

        return call

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        real_snapshot = getattr(checks, "actor_snapshot")  # noqa: B009 - not re-exported

        @contextlib.asynccontextmanager
        async def snapshot(engine: AsyncEngine, user_id: Any) -> AsyncIterator[Any]:
            async with real_snapshot(engine, user_id) as (connection, actor):
                await self.meet("subscribe", connection)
                yield connection, actor

        timer_read = getattr(connection_module, "session_time_left")  # noqa: B009
        lock = getattr(handoff, "lock_session")  # noqa: B009 - not re-exported
        monkeypatch.setattr(connection_module, "session_time_left", self.wrap("timer", timer_read))
        monkeypatch.setattr(handoff, "lock_session", self.wrap("hand-off", lock))
        monkeypatch.setattr(checks, "actor_snapshot", snapshot)


# AC6: the fail-closed rules and their deadlines do not change, and the live check pool keeps one
# connection for each of its three callers (packet 053)
def test_deadlines_do_not_change() -> None:
    assert access.FAIL_CLOSED_SECONDS == 4.0
    assert access.CLOSURE_DELIVERY_SECONDS == 2.0
    assert TIMER_READ_SECONDS == 1.0
    assert registry.RECONCILE_QUERY_SECONDS == 1.0
    assert handoff.SEND_DEADLINE_SECONDS == 1.0
    assert LIVE_CHECK_POOL_SIZE == 3
