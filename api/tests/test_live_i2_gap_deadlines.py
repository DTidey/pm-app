"""Increment 2 Gap cases of the live deadlines with event frames -- packet 080 (DEC-50.7).

C (AC-27 rule 21, SES-01, RT-05, OPS-02): the deadline and suspension tests of packet 027 send
heartbeat frames only. Here, a second user makes changes all the time, so event frames flow to the
connection until the deadline or the suspension. The received event frames do not move the idle
clock (AT-66.2), and the server still closes the connection at the deadline (AT-89.2, AT-89.6)
or at the suspension (AT-89.8). Run record, section 9.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from admin_support import PLATFORM, send
from identity_support import Browser
from live_support import (
    deadline_epoch,
    frames_until_close,
    live_client,
    set_absolute_deadline,
    set_idle_deadline,
    spy_sends,
)
from pm.auth.tokens import session_token_hash
from pm.live import handoff as handoff_module
from subscription_support import INTRANET, board, next_frame, running, subscribed, token_of
from task_support import create_task

DEADLINE_AFTER = 3.0  # seconds from the session update to the deadline
CHANGE_EVERY = 0.2  # seconds between two changes of the other user
CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
EVENT = {"type": "column.changed", "sub": "i", "column": "todo", "change": "created"}
ACTIVITY = "SELECT last_user_activity_at FROM session WHERE token_hash = :h"
BACKDATE = (
    "UPDATE session SET last_user_activity_at = now() - interval '10 minutes' WHERE token_hash = :h"
)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _idle(app: FastAPI) -> int:
    seconds: int = app.state.session_limits.idle_seconds
    return seconds


async def _changes(owner: Browser) -> None:
    """The owner creates an Intranet task every CHANGE_EVERY seconds until cancelled."""
    number = 0
    while True:
        assert (await create_task(owner, PLATFORM, INTRANET, f"Change {number}")).status == 201
        number += 1
        await asyncio.sleep(CHANGE_EVERY)


@contextlib.asynccontextmanager
async def _changing(owner: Browser) -> AsyncIterator[None]:
    task = asyncio.create_task(_changes(owner))
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


def _event_times(frames: list[tuple[float, Any]]) -> list[float]:
    return [at for at, frame in frames if frame == EVENT]


async def _run_to_close(
    app: FastAPI, world: World, url: str, token: str
) -> tuple[list[tuple[float, Any]], float]:
    """Subscribe to the Intranet board, let the owner change it, read until the close."""
    owner = await world.browser(app, "owner")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        async with _changing(owner):
            frames = await frames_until_close(client)
            closed_at = time.time()
        await asyncio.wait_for(client.wait_closed(), CLOSURE_SECONDS)
        assert (client.close_code, client.close_reason) == (4001, "session_ended")
    return frames, closed_at


async def test_at66_2_received_event_frames_do_not_change_the_idle_clock(
    app: FastAPI, world: World, url: str
) -> None:
    """AT-66.2: B has the board open with no user action. A makes changes, and B receives
    their event frames. The idle clock of B (`last_user_activity_at`) does not change.

    The clock is first set 10 minutes back, past the 30-second write interval, so a write would
    show. Positive control: a user action of B with the same session then moves the clock."""
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    token = contributor.session_token
    assert token is not None
    hashed = session_token_hash(token)
    await run(world.engine, BACKDATE, h=hashed)
    before = await value(world.engine, ACTIVITY, h=hashed)
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        for number in range(3):
            assert (await create_task(owner, PLATFORM, INTRANET, f"Seen {number}")).status == 201
            assert await next_frame(client) == EVENT
        await asyncio.sleep(0.5)
        assert await value(world.engine, ACTIVITY, h=hashed) == before
    assert await value(world.engine, ACTIVITY, h=hashed) == before
    assert (await contributor.me(user_action=True)).status == 200
    assert await value(world.engine, ACTIVITY, h=hashed) > before


async def test_at89_2_idle_deadline_closes_while_event_frames_flow(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AT-89.2 (and AT-66.2): event frames flow up to the idle deadline. They do not move the
    deadline. The server closes the connection at the deadline, and no frame leaves after it."""
    sends = spy_sends(monkeypatch)
    token = await token_of(world, app, "contributor")
    await set_idle_deadline(world.engine, token, _idle(app), DEADLINE_AFTER)
    deadline = await deadline_epoch(world.engine, token, _idle(app))
    frames, closed_at = await _run_to_close(app, world, url, token)
    events = _event_times(frames)
    assert len(events) >= 5
    assert max(events) > deadline - 1.0  # the event frames really ran up to the deadline
    assert sends and max(sends) < deadline
    assert deadline <= closed_at < deadline + 1.0


class _SlowAccessQuery:
    """Packet 111: the real screen of a hand-off, whose access query lasts until 0.1 seconds
    after the session deadline, as a slow database does under load."""

    def __init__(self, screen: Any, until: float) -> None:
        self._screen, self._until = screen, until

    def __getattr__(self, name: str) -> Any:
        return getattr(self._screen, name)

    async def permitted(self, connection: Any, count: int) -> Any:
        await asyncio.sleep(max(0.0, self._until - asyncio.get_running_loop().time()))
        return await self._screen.permitted(connection, count)


def _slow_access_steps_at_the_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every access step that starts when the session deadline comes before the end of the send
    budget still runs when the deadline passes."""
    real_step = handoff_module._access_step

    async def step(loop: Any, connection: Any, screen: Any, count: int, deadlines: Any) -> Any:
        if deadlines.guard < deadlines.send:
            screen = _SlowAccessQuery(screen, deadlines.guard + 0.1)
        return await real_step(loop, connection, screen, count, deadlines)

    monkeypatch.setattr(handoff_module, "_access_step", step)


async def test_at89_2_access_step_across_the_idle_deadline_ends_the_session(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Packet 111 (AT-89.2): an event hand-off whose access check is still running at the idle
    deadline. The session deadline ends the check, so the close is session_ended, not
    unavailable, and no frame leaves after the deadline. Before packet 111 the hand-off closed
    the connection with unavailable."""
    sends = spy_sends(monkeypatch)
    _slow_access_steps_at_the_deadline(monkeypatch)
    token = await token_of(world, app, "contributor")
    await set_idle_deadline(world.engine, token, _idle(app), DEADLINE_AFTER)
    deadline = await deadline_epoch(world.engine, token, _idle(app))
    frames, closed_at = await _run_to_close(app, world, url, token)
    assert len(_event_times(frames)) >= 5
    assert sends and max(sends) < deadline
    assert deadline <= closed_at < deadline + 1.0


async def test_at89_6_absolute_deadline_closes_while_event_frames_flow(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AT-89.6: event frames flow up to the absolute deadline. The server closes the connection
    at the deadline, with no tolerance, and no frame leaves after it."""
    sends = spy_sends(monkeypatch)
    token = await token_of(world, app, "contributor")
    await set_absolute_deadline(world.engine, token, DEADLINE_AFTER)
    deadline = await deadline_epoch(world.engine, token, _idle(app))
    frames, closed_at = await _run_to_close(app, world, url, token)
    events = _event_times(frames)
    assert len(events) >= 5
    assert max(events) > deadline - 1.0
    assert sends and max(sends) < deadline
    assert deadline <= closed_at < deadline + 1.0


async def test_at89_8_suspension_closes_while_event_frames_flow(
    app: FastAPI, world: World, url: str
) -> None:
    """AT-89.8: event frames flow when an administrator suspends the user. The server closes
    the connection with session_ended, within 5 seconds of the suspension request."""
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    path = f"/api/v1/users/{world.users['contributor']}/suspend"
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        async with _changing(owner):
            for _ in range(3):
                assert await next_frame(client) == EVENT
            started = time.monotonic()
            assert (await send(admin, "POST", path)).status == 200
            await frames_until_close(client)
            elapsed = time.monotonic() - started
        await asyncio.wait_for(client.wait_closed(), CLOSURE_SECONDS)
        assert (client.close_code, client.close_reason) == (4001, "session_ended")
    assert elapsed < CLOSURE_SECONDS
