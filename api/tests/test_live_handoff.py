"""The bounded hand-off and the session row lock -- packet 027 AC4 and AC6.

C (DEC-45.8, DEC-37.14), spec 025 section d2: one READ COMMITTED transaction locks
`disclosure_revision` FOR SHARE, then the session row FOR SHARE OF session, sends at most 50 frames
or 256 KiB within the send deadline, and commits. A sign-out that commits first stops the frame.
One that comes later waits for the hand-off. AT-89 (C), the concurrent sign-out case.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import event
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection

from access_support import World, value
from conftest import RUNTIME_ROLE
from live_support import (
    HandOff,
    close_of,
    frames_until_close,
    keep_held_hand_off_open,
    live_client,
    only_connection,
    serve,
    session_id_of,
    set_absolute_deadline,
    until,
)
from lock_wait_support import backend_pid, wait_until_blocked_by
from pm.auth.sessions import delete_session, lock_session
from pm.auth.tokens import csrf_token, session_token_hash
from pm.live import connection as connection_module
from pm.live import handoff as handoff_module
from pm.live.handoff import Outcome, Result, hand_off
from pm.live.hub import LiveHub
from pm.live.protocol import frame

WAITING_ON_LOCK = (
    "SELECT count(*) FROM pg_stat_activity WHERE usename = :role"
    " AND datname = current_database() AND wait_event_type = 'Lock'"
)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with serve(app) as found:
        yield found


async def _token(app: FastAPI, world: World) -> str:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    return token


async def _waiting_on_lock(world: World, role: str = RUNTIME_ROLE) -> int:
    return int(await value(world.engine, WAITING_ON_LOCK, role=role))


def _gate_sends(
    monkeypatch: pytest.MonkeyPatch, before_send: Callable[[], Awaitable[None]]
) -> None:
    """Every frame of a hand-off first runs `before_send`, inside the transaction."""

    real: HandOff = hand_off

    async def gated(*args: Any, **kwargs: Any) -> Result:
        *head, send, stopping = args

        async def slow(text_frame: str) -> None:
            await before_send()
            await send(text_frame)

        return await real(*head, slow, stopping, **kwargs)

    monkeypatch.setattr(connection_module, "hand_off", gated)


# AC4: the statements of one hand-off, in order: the backstop, disclosure_revision FOR SHARE, the
# session row FOR SHARE OF session with the _valid() conditions
async def test_statement_order(app: FastAPI, world: World, url: str) -> None:
    # Packet 055: (connection, statement). The deadline timer reads through the same pool, so
    # its statements can come between the statements of the hand-off on another connection
    recorded: list[tuple[int, str]] = []
    statements: list[str] = []

    def record(conn: Any, _cursor: Any, statement: str, *_args: Any) -> None:
        recorded.append((id(conn), " ".join(statement.split())))

    sync_engine = app.state.live_connection_engine.sync_engine  # packet 055
    event.listen(sync_engine, "before_cursor_execute", record)
    try:
        token = await _token(app, world)
        async with live_client(url, token) as client:
            connection = await only_connection(app)
            recorded.clear()
            connection.enqueue(frame("test.frame"))
            assert json.loads(await client.recv()) == {"type": "test.frame"}
    finally:
        event.remove(sync_engine, "before_cursor_execute", record)
    backstop = "SET LOCAL idle_in_transaction_session_timeout = '2s'"
    handoff_conn = next(conn for conn, statement in recorded if statement == backstop)
    statements = [statement for conn, statement in recorded if conn == handoff_conn]
    start = statements.index(backstop)
    revision, session_step = statements[start + 1], statements[start + 2]
    assert "FROM disclosure_revision FOR SHARE" in revision
    assert "FROM session" in session_step and session_step.endswith("FOR SHARE OF session")
    assert "revoked_at IS NULL" in session_step and "clock_timestamp()" in session_step


# AC4: one transaction sends at most 50 frames or 256 KiB. The next takes the rest.
@pytest.mark.parametrize(("count", "size", "expected"), [(120, 10, 3), (5, 100 * 1024, 3)])
async def test_batch_budget(
    app: FastAPI, world: World, url: str, count: int, size: int, expected: int
) -> None:
    token = await _token(app, world)
    async with live_client(url, token) as client:
        connection = await only_connection(app)
        stats = app.state.live_registry.stats
        before = stats.handoffs
        for number in range(count):  # no await: the writer sees all of them at once
            assert connection.enqueue(frame("test.frame", n=number, pad="x" * size))
        numbers = [json.loads(await client.recv())["n"] for _ in range(count)]
        # The counter moves after the commit, which follows the sends.
        await until(lambda: stats.handoffs - before >= expected)
        await asyncio.sleep(0.2)
    assert numbers == list(range(count))
    assert stats.handoffs - before == expected


# AC6 (AT-89): the sign-out commits first. The waiting hand-off then finds no valid session,
# sends nothing and closes the connection with session_ended. The hub does not run here.
async def test_sign_out_commits_first(app: FastAPI, world: World, url: str) -> None:
    token = await _token(app, world)
    async with live_client(url, token) as client:
        connection = await only_connection(app)
        async with world.engine.begin() as sign_out:
            assert await delete_session(sign_out, session_token_hash(token)) is not None
            connection.enqueue(frame("test.frame"))
            async with asyncio.timeout(10):
                while await _waiting_on_lock(world) == 0:
                    await asyncio.sleep(0.02)
        assert await frames_until_close(client) == []
        assert await close_of(client) == (4001, "session_ended")


# AC6 (AT-89): the hand-off holds the session lock first. The sign-out waits until the hand-off
# commits, the frame arrives, and session_ended then closes the connection. Packet 052: the send
# deadline and the backstop do not end the hold, and the test waits for a backend that the
# hand-off blocks.
async def test_hand_off_holds_lock_first(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    keep_held_hand_off_open(monkeypatch)
    entered, release = asyncio.Event(), asyncio.Event()
    pids: list[int] = []

    async def recording(connection: AsyncConnection, *args: Any) -> float | None:
        pids.append(await backend_pid(connection))
        return await lock_session(connection, *args)

    monkeypatch.setattr(handoff_module, "lock_session", recording)

    async def hold() -> None:
        entered.set()
        await release.wait()

    _gate_sends(monkeypatch, hold)
    hub: LiveHub = app.state.live_hub
    browser = await world.browser(app, "contributor")
    token = browser.session_token
    assert token is not None
    async with app.router.lifespan_context(app), live_client(url, token) as client:
        await until(lambda: hub.listening)
        connection = await only_connection(app)
        connection.enqueue(frame("test.frame"))
        await asyncio.wait_for(entered.wait(), 10)
        held_pid = pids[-1]  # the connection runs one hand-off at a time: this one waits
        sign_out = asyncio.create_task(browser.logout(csrf_token(token)))
        await wait_until_blocked_by(world.engine, held_pid)
        assert not sign_out.done()  # the DELETE waits for the hand-off
        release.set()
        assert json.loads(await client.recv()) == {"type": "test.frame"}
        assert (await asyncio.wait_for(sign_out, 10)).status == 204
        assert await close_of(client) == (4001, "session_ended")


# AC4 adversarial: a database error in the session step closes the connection with unavailable
async def test_session_step_failure(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_args: Any) -> float | None:
        raise OperationalError("SELECT", {}, Exception("server closed the connection"))

    token = await _token(app, world)
    async with live_client(url, token) as client:
        connection = await only_connection(app)
        monkeypatch.setattr(handoff_module, "lock_session", broken)
        connection.enqueue(frame("test.frame"))
        assert await close_of(client) == (4002, "unavailable")


# AC4 adversarial (DEC-37.14): the backend dies after the frame was handed over. The commit
# fails, and the connection closes with unavailable. The frame is the accepted boundary.
async def test_failed_commit_closes(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = await _token(app, world)
    session_id = await session_id_of(world.engine, token)

    async def kill_own_backend() -> None:
        await value(
            world.engine,
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE usename = :role"
            " AND state = 'idle in transaction'",
            role=RUNTIME_ROLE,
        )

    _gate_sends(monkeypatch, kill_own_backend)
    async with live_client(url, token) as client:
        connection = await only_connection(app)
        assert connection.session_id == session_id
        connection.enqueue(frame("test.frame"))
        assert json.loads(await client.recv()) == {"type": "test.frame"}
        assert await close_of(client) == (4002, "unavailable")


# Round 4: far after the whole test, so no setup time can use it up. The test asserts no margin
SESSION_LEFT_SECONDS = 3600.0
# Round 3: the send deadline comes after the guard, so each wait for the socket must use the guard
TEST_SEND_DEADLINE_SECONDS = 7200.0
# Round 5: 0 turns the idle-in-transaction timeout off for the hand-off transaction of one test
BACKSTOP_OFF = "SET LOCAL idle_in_transaction_session_timeout = 0"


class RecordedTimeouts:
    """Round 3: the `asyncio` of the hand-off module. It records the deadline of each
    `timeout_at()`, the bound of each wait for the socket. Round 4: `open` holds the deadline of
    each `timeout_at()` context while the hand-off is inside it. Every other name is the real
    one."""

    def __init__(self, deadlines: list[float | None]) -> None:
        self._deadlines = deadlines
        self.open: list[float | None] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(asyncio, name)

    @contextlib.asynccontextmanager
    async def timeout_at(self, when: float | None) -> AsyncIterator[asyncio.Timeout]:
        self._deadlines.append(when)
        async with asyncio.timeout_at(when) as timeout:
            self.open.append(when)
            try:
                yield timeout
            finally:
                self.open.pop()


class MovableGuard:
    """Packet 062, round 2: the deadlines of one hand-off, with a guard that the test moves. The
    hand-off makes it from the database time left, as it makes `Deadlines`."""

    made: list[MovableGuard] = []
    passed = handoff_module.Deadlines.passed

    def __init__(self, send: float, guard: float) -> None:
        self.send = send
        self.guard = guard
        self.database_guard = guard
        MovableGuard.made.append(self)


# AC4 and AC7: the delivery guard stops the frames of one batch when the deadline passes between
# them. The rest stays unsent. A direct hand-off. Packet 062, round 2: no real time window. The
# second wait for the socket moves the guard to the loop clock and ends, so the check after the
# wait finds the guard passed. The transaction is idle for microseconds only. Round 4: no
# assertion compares a real clock with a margin. Each wait checks
# that it runs inside the timeout of the guard. `test_live_deadlines.py::test_absolute_deadline`
# covers the guard from the database time. Round 5: the idle backstop is off here, so a paused host
# cannot end the transaction. `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out`
# and `test_statement_order` cover the production backstop of 2 seconds.
async def test_guard_between_frames(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(handoff_module, "SEND_DEADLINE_SECONDS", TEST_SEND_DEADLINE_SECONDS)
    monkeypatch.setattr(handoff_module, "SET_BACKSTOP", BACKSTOP_OFF)
    monkeypatch.setattr(MovableGuard, "made", [])
    monkeypatch.setattr(handoff_module, "Deadlines", MovableGuard)
    bounds: list[float | None] = []
    timeouts = RecordedTimeouts(bounds)
    monkeypatch.setattr(handoff_module, "asyncio", timeouts)
    token = await _token(app, world)
    session_id: uuid.UUID = await session_id_of(world.engine, token)
    await set_absolute_deadline(world.engine, token, SESSION_LEFT_SECONDS)
    loop = asyncio.get_running_loop()
    sent: list[str] = []
    waits = [0]

    async def ready() -> None:
        waits[0] += 1
        # Round 4: this wait runs inside one open timeout, and its bound is the database guard
        assert timeouts.open == [MovableGuard.made[0].database_guard], timeouts.open
        if waits[0] == 2:
            MovableGuard.made[0].guard = loop.time()  # the guard passes as this wait begins

    async def send(text_frame: str) -> None:
        sent.append(text_frame)

    frames = [frame("test.frame", n=n) for n in range(10)]
    limits = app.state.session_limits
    result = await hand_off(
        app.state.engine, session_id, limits, frames, send, lambda: False, ready=ready
    )
    assert result == Result(Outcome.GUARD, 1)  # a backstop end gives FAILED, not GUARD
    assert sent == frames[:1]  # the guard stopped the batch between the first and second frame
    assert waits[0] == 2  # the second frame waited for the socket, and the guard ended it there
    (deadlines,) = MovableGuard.made
    # The database measured some time left in the session step, at most the time that the test
    # set. An order, not a margin: a slow setup only makes it smaller
    left = deadlines.database_guard - (deadlines.send - TEST_SEND_DEADLINE_SECONDS)
    assert 0 < left <= SESSION_LEFT_SECONDS, left
    # Round 3: the guard comes before the send deadline, so both waits for the socket end at the
    # guard of the database. No screen runs, so no other timeout_at() bound is set
    assert deadlines.database_guard < deadlines.send
    assert bounds == [deadlines.database_guard] * 2, (bounds, deadlines.database_guard)
    assert timeouts.open == []
    assert await _waiting_on_lock(world) == 0


# AC4: a hand-off for an ended session sends nothing and takes no frame
async def test_ended_session_sends_nothing(app: FastAPI, world: World) -> None:
    token = await _token(app, world)
    session_id = await session_id_of(world.engine, token)
    await set_absolute_deadline(world.engine, token, -1)
    sent: list[str] = []

    async def send(text_frame: str) -> None:
        sent.append(text_frame)

    limits = app.state.session_limits
    result = await hand_off(app.state.engine, session_id, limits, ["{}"], send, lambda: False)
    assert (result.outcome, result.sent, sent) == (Outcome.SESSION_ENDED, 0, [])
    rows = await value(world.engine, "SELECT count(*) FROM session WHERE id = :i", i=session_id)
    assert rows == 1
