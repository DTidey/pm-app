"""The send budget starts before the session step -- packet 027 AC4 and AC7, round 2 finding 1.

Spec 025 section d2: the whole send phase of a hand-off ends no later than 1 second after the
writer read its clock before the session step, and no frame leaves after the session deadline.
An event loop stall after the session step must not give the frames a fresh budget. The tests
stall the writer right after the session step and record every write to the server transport.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World, value
from live_support import (
    close_of,
    dial,
    hello,
    only_connection,
    serve,
    session_id_of,
    set_absolute_deadline,
)
from pm.auth.sessions import SessionLimits, lock_session
from pm.auth.tokens import csrf_token
from pm.live import handoff as handoff_module
from pm.live.connection import LiveConnection
from pm.live.handoff import Outcome, hand_off
from pm.live.protocol import frame

MARKER = b"test.marker"
SHOW_BACKSTOP = "SHOW idle_in_transaction_session_timeout"


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with serve(app) as found:
        yield found


def record_writes(connection: LiveConnection) -> list[tuple[float, bytes]]:
    """Record every write to the asyncio transport of the Uvicorn protocol, with its time."""
    transport = connection._websocket._receive.__self__.transport  # type: ignore[attr-defined]
    writes: list[tuple[float, bytes]] = []
    real = transport.write

    def write(data: bytes) -> None:
        writes.append((time.monotonic(), bytes(data)))
        real(data)

    transport.write = write
    return writes


def stall_after_session_step(
    monkeypatch: pytest.MonkeyPatch, seconds: float, during: Callable[[], Awaitable[None]] | None
) -> list[float]:
    """The first session step returns, then the writer stalls for `seconds`. Record when each
    session step returned."""
    real = lock_session
    returned: list[float] = []

    async def stalled(*args: Any) -> float | None:
        left = await real(*args)
        returned.append(time.monotonic())
        if len(returned) == 1:
            if during is None:
                await asyncio.sleep(seconds)
            else:
                await asyncio.gather(asyncio.sleep(seconds), during())
        return left

    monkeypatch.setattr(handoff_module, "lock_session", stalled)
    return returned


def _marked(writes: list[tuple[float, bytes]]) -> list[float]:
    return [at for at, data in writes if MARKER in data]


async def _open(app: FastAPI, world: World, url: str) -> tuple[Any, LiveConnection, str, Any]:
    browser = await world.browser(app, "contributor")
    token = browser.session_token
    assert token is not None
    context = dial(url, token, compression=None)  # the marker stays readable in the bytes
    client = await context.__aenter__()
    await hello(client, token)
    connection = await only_connection(app)
    await asyncio.sleep(0.2)  # the writer has started
    return context, connection, token, browser


# Finding 1: a stall of 1.3 seconds after the session step uses up the send budget. No frame goes
# out in that transaction. The next transaction, with a new session step, sends it.
async def test_stall_past_send_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    returned = stall_after_session_step(monkeypatch, 1.3, None)
    context, connection, _token, _browser = await _open(app, world, url)
    try:
        writes = record_writes(connection)
        connection.enqueue(frame("test.marker"))
        client = context.connection
        assert json.loads(await asyncio.wait_for(client.recv(), 10)) == {"type": "test.marker"}
        (written,) = _marked(writes)
        assert len(returned) >= 2 and written > returned[1]
        assert not connection.closing
    finally:
        await context.__aexit__(None, None, None)


# Finding 1: the session deadline passes during the stall. No frame reaches the transport, and the
# connection closes with session_ended.
async def test_stall_past_session_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(handoff_module, "SEND_DEADLINE_SECONDS", 10.0)
    stall_after_session_step(monkeypatch, 0.9, None)
    context, connection, token, _browser = await _open(app, world, url)
    try:
        writes = record_writes(connection)
        await set_absolute_deadline(world.engine, token, 0.5)
        connection.enqueue(frame("test.marker"))
        assert await close_of(context.connection) == (4001, "session_ended")
        assert _marked(writes) == []
    finally:
        await context.__aexit__(None, None, None)


BACKSTOP_LIMIT_SECONDS = 20.0  # far above the 2-second backstop: a missing backstop fails here
ALIVE = "SELECT count(*) FROM pg_stat_activity WHERE pid = :pid"


async def _backend_ended(engine: AsyncEngine, pids: list[int]) -> None:
    """Wait until the hand-off backend is gone, from a separate connection."""
    while not pids or await value(engine, ALIVE, pid=pids[0]):
        await asyncio.sleep(0.05)


# Finding 1, the case of the review: the stall outlasts the 2-second database backstop. PostgreSQL
# ends the transaction and frees the locks, so a sign-out commits during the stall. After the
# stall, no frame reaches the transport, and the failed commit closes the connection.
# Packet 058 round 6 (Codex finding 3): an event holds the writer, not a fixed sleep. While it is
# held, a separate connection sees PostgreSQL end the hand-off backend, then the sign-out
# commits, and only then the writer resumes. No wall-clock limit decides the order.
async def test_stall_past_backstop_then_sign_out(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    trace: list[str] = []
    pids: list[int] = []
    release = asyncio.Event()
    context, connection, token, browser = await _open(app, world, url)
    real = lock_session

    async def held(*args: Any) -> float | None:
        left = await real(*args)
        if not pids:  # the first session step: hold the writer inside its transaction
            pids.append(int(await args[0].scalar(text("SELECT pg_backend_pid()"))))
            trace.append(f"backstop {await args[0].scalar(text(SHOW_BACKSTOP))}")
            await release.wait()
            trace.append("resumed")
        return left

    monkeypatch.setattr(handoff_module, "lock_session", held)
    try:
        writes = record_writes(connection)
        connection.enqueue(frame("test.marker"))
        try:
            await asyncio.wait_for(_backend_ended(world.engine, pids), BACKSTOP_LIMIT_SECONDS)
            trace.append("backend ended")
            assert (await browser.logout(csrf_token(token))).status == 204
            trace.append("signed out")
        finally:
            release.set()
        code, reason = await close_of(context.connection)
        assert (code, reason) == (4002, "unavailable")
        assert trace == ["backstop 2s", "backend ended", "signed out", "resumed"], trace
        assert _marked(writes) == []
    finally:
        await context.__aexit__(None, None, None)


async def _direct(
    app: FastAPI, world: World, ready: Callable[[], Awaitable[None]], deadline: float | None
) -> tuple[Outcome, list[str]]:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    if deadline is not None:
        await set_absolute_deadline(world.engine, token, deadline)
    session_id: uuid.UUID = await session_id_of(world.engine, token)
    sent: list[str] = []

    async def send(text_frame: str) -> None:
        sent.append(text_frame)

    limits: SessionLimits = app.state.session_limits
    result = await hand_off(
        app.state.engine, session_id, limits, ["{}"], send, lambda: False, ready=ready
    )
    return result.outcome, sent


# Finding 1: a socket that does not become writable within the budget is a slow client. The
# frame is never sent.
async def test_unwritable_socket_is_stalled(app: FastAPI, world: World) -> None:
    async def never() -> None:
        await asyncio.sleep(5)

    assert await _direct(app, world, never, None) == (Outcome.STALLED, [])


# Finding 1: a socket that becomes writable only after the session deadline sends nothing
async def test_writable_after_guard(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(handoff_module, "SEND_DEADLINE_SECONDS", 10.0)

    async def late() -> None:
        await asyncio.sleep(0.8)

    assert await _direct(app, world, late, 0.4) == (Outcome.GUARD, [])
