"""The deadline timer and the delivery guard -- packet 027 AC7.

C (AC-27 rule 21, SES-01 item 7, DEC-45.8): the server closes the connection at the idle or
absolute deadline without waiting for the next event. No frame, also no heartbeat, leaves after
either deadline. The idle deadline holds the 30-second tolerance, the absolute deadline none.
AT-89 (C) and AT-134 (C), live traffic part. Heartbeats run every 0.1 seconds, so a frame is
always due near the deadline. The send times are recorded in the server, just before the socket.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection
from websockets.exceptions import ConnectionClosed

from access_support import World
from live_support import (
    close_of,
    deadline_epoch,
    dial,
    frames_until_close,
    hello,
    live_client,
    only_connection,
    serve,
    set_absolute_deadline,
    set_idle_deadline,
    spy_sends,
)
from pm.auth.sessions import ActiveSession, SessionLimits, check_session_time_left
from pm.live import connection as connection_module
from pm.live import router as router_module

DEADLINE_AFTER = 2.5  # seconds from the session update to the deadline


@pytest.fixture
async def url(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[str]:
    monkeypatch.setattr(connection_module, "HEARTBEAT_SECONDS", 0.1)
    async with serve(app) as found:
        yield found


async def _token(app: FastAPI, world: World) -> str:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    return token


def _idle(app: FastAPI) -> int:
    seconds: int = app.state.session_limits.idle_seconds
    return seconds


async def _run_to_deadline(app: FastAPI, world: World, url: str, token: str) -> tuple[float, ...]:
    """Connect, read until the close. Return the deadline, the close time and the frame count."""
    deadline = await deadline_epoch(world.engine, token, _idle(app))
    async with live_client(url, token) as client:
        frames = await frames_until_close(client)
        closed_at = time.time()
        code, reason = await close_of(client)
    assert (code, reason) == (4001, "session_ended")
    assert all(frame == {"type": "heartbeat"} for _at, frame in frames)
    return deadline, closed_at, float(len(frames))


# AC7 (AT-89): the idle deadline. Heartbeats flow until the deadline, none leaves after it, and the
# connection closes at the deadline.
async def test_idle_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    sends = spy_sends(monkeypatch)
    token = await _token(app, world)
    await set_idle_deadline(world.engine, token, _idle(app), DEADLINE_AFTER)
    deadline, closed_at, count = await _run_to_deadline(app, world, url, token)
    assert count >= 5
    assert sends and max(sends) < deadline  # no tolerance on the guard itself
    assert deadline <= closed_at < deadline + 1.0
    assert max(sends) > deadline - 0.5  # the heartbeats really ran up to the deadline


# AC7 (AT-89): the absolute deadline, with no tolerance
async def test_absolute_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    sends = spy_sends(monkeypatch)
    token = await _token(app, world)
    await set_absolute_deadline(world.engine, token, DEADLINE_AFTER)
    deadline, closed_at, count = await _run_to_deadline(app, world, url, token)
    assert count >= 5
    assert sends and max(sends) < deadline
    assert deadline <= closed_at < deadline + 1.0


# AC7 (AT-134, SES-01 item 7): a user action in another tab before the idle deadline extends the
# session. The timer re-reads the session at the old deadline and re-arms.
async def test_other_tab_extends(app: FastAPI, world: World, url: str) -> None:
    browser = await world.browser(app, "contributor")
    token = browser.session_token
    assert token is not None
    await set_idle_deadline(world.engine, token, _idle(app), DEADLINE_AFTER)
    old_deadline = await deadline_epoch(world.engine, token, _idle(app))
    async with live_client(url, token) as client:
        await only_connection(app)
        assert (await browser.me(user_action=True)).status == 200
        assert await deadline_epoch(world.engine, token, _idle(app)) > old_deadline + 60
        await asyncio.sleep(max(0.0, old_deadline - time.time()) + 1.0)
        await client.recv()  # still open: heartbeats go on after the old deadline
        assert len(app.state.live_registry) == 1


def _absolute_deadline_at_admission(monkeypatch: pytest.MonkeyPatch, after: float) -> None:
    """Packet 101: set the absolute deadline `after` seconds from the admission read, in its own
    transaction. A slow handshake under load then cannot use up the window before the admission."""

    async def setting(
        connection: AsyncConnection, token_hash: bytes, limits: SessionLimits
    ) -> tuple[ActiveSession, float, float] | None:
        await connection.execute(
            text(
                "UPDATE session SET absolute_expires_at = clock_timestamp()"
                " + make_interval(secs => :after) WHERE token_hash = :h"
            ),
            {"after": after, "h": token_hash},
        )
        return await check_session_time_left(connection, token_hash, limits)

    monkeypatch.setattr(router_module, "check_session_time_left", setting)


# AC7 adversarial: a deadline that has already passed when the connection starts closes it at
# once, and no heartbeat leaves. Packet 101: the 0.3 seconds count from the admission read.
async def test_deadline_passed_during_hello(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    sends = spy_sends(monkeypatch)
    token = await _token(app, world)
    _absolute_deadline_at_admission(monkeypatch, 0.3)
    async with dial(url, token) as client:
        # Packet 101: on a very slow client the deadline can pass before `hello` leaves. The send
        # then meets the close, and only the close code and reason below decide.
        with contextlib.suppress(ConnectionClosed):
            await hello(client, token)
        await asyncio.sleep(0.5)  # the handshake was valid, the deadline passes now
        code, reason = await close_of(client)
    assert (code, reason) == (4001, "session_ended")
    deadline = await deadline_epoch(world.engine, token, _idle(app))
    assert all(sent < deadline for sent in sends)


# Packet 101 (AC1 adversarial): a handshake 0.35 seconds late still gets the upgrade, because the
# 0.3-second deadline starts at the admission read. The deadline passes during the `hello` wait.
# A `hello` after the close meets it, and the close is `4001 session_ended`, with no frame.
async def test_late_handshake_and_late_hello(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    sends = spy_sends(monkeypatch)
    token = await _token(app, world)
    _absolute_deadline_at_admission(monkeypatch, 0.3)
    await asyncio.sleep(0.35)  # the handshake comes late, as under load
    async with dial(url, token) as client:
        assert await frames_until_close(client) == []
        with pytest.raises(ConnectionClosed):
            await hello(client, token)
        assert await close_of(client) == (4001, "session_ended")
    assert sends == []
