"""AT-102 with a real WebSocket -- packet 028 AC5 and AC8.

C / P (AT-102, AC-27 rules 5, 18 and 24): the user's last route to a restricted project board goes
at three points: after an event's access check and before its hand-off, while events are queued,
and while the event fan-out is stopped. No event under the old authority is handed over after the
commit. The subscription closes within 5 seconds (P). Main has no grant route, so the removal of
the Platform membership, the user's last route to Research pipeline, takes the place of the grant
removal. Spec 025 adds a concurrent sign-out case.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import PLATFORM, send
from live_support import close_of, live_client, serve, until
from pm.auth.tokens import csrf_token
from pm.live import connection as connection_module
from pm.live import handoff as handoff_module
from pm.live.checks import permitted_for
from pm.live.hub import LiveHub
from pm.policy.write import lock_disclosure_revision
from subscription_support import (
    RESEARCH,
    board,
    closed,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from task_support import create_task

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
EVENT = {"type": "column.changed", "sub": "r", "column": "todo", "change": "created"}


class Gate:
    """Holds an armed step until it is opened. `entered` is set when a call waits."""

    def __init__(self) -> None:
        self.armed = False
        self.entered = asyncio.Event()
        self.opened = asyncio.Event()

    async def wait(self) -> None:
        if self.armed:
            self.entered.set()
            await self.opened.wait()


def gate_before_locks(monkeypatch: pytest.MonkeyPatch) -> Gate:
    """Hold each hand-off before its `disclosure_revision` lock: the writer waits, frames queue."""
    gate = Gate()
    real = lock_disclosure_revision

    async def gated(connection: Any, *, exclusive: bool) -> None:
        await gate.wait()
        await real(connection, exclusive=exclusive)

    monkeypatch.setattr(handoff_module, "lock_disclosure_revision", gated)
    return gate


def gate_after_check(monkeypatch: pytest.MonkeyPatch) -> Gate:
    """Hold an event hand-off after its access check, with both locks held."""
    gate = Gate()
    real: Callable[..., Awaitable[list[bool]]] = permitted_for

    async def gated(connection: Any, user_id: Any, checks: Any) -> list[bool]:
        result = await real(connection, user_id, checks)
        if any(check is not None for check in checks):
            await gate.wait()
        return result

    monkeypatch.setattr(connection_module, "permitted_for", gated)
    return gate


async def _remove(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
    assert (await send(admin, "DELETE", path)).status == 204


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AC5 (AT-102 point 1, hand-off first): the check passed and the hand-off holds its locks. The
# removal waits for the commit, so the frame left before the revocation committed (rule 24)
async def test_point1_hand_off_first(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = gate_after_check(monkeypatch)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        gate.armed = True
        assert (await create_task(owner, PLATFORM, RESEARCH, "Checked")).status == 201
        await asyncio.wait_for(gate.entered.wait(), 10)
        removal = asyncio.create_task(_remove(app, world))
        await asyncio.sleep(0.5)
        assert not removal.done()  # FOR UPDATE waits for the FOR SHARE of the hand-off
        gate.armed = False
        gate.opened.set()
        assert await next_frame(client) == EVENT
        await removal
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")


# AC5 (AT-102 point 1, revocation first): the revocation commits between the event and its
# check. The check sees it: the frame is dropped and counted
async def test_point1_revocation_first(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = gate_before_locks(monkeypatch)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        before = stats.frames_dropped
        gate.armed = True
        assert (await create_task(owner, PLATFORM, RESEARCH, "Revoked")).status == 201
        await asyncio.wait_for(gate.entered.wait(), 10)
        await _remove(app, world)
        gate.armed = False
        gate.opened.set()
        frames = await frames_for(client, CLOSURE_SECONDS)
    assert frames == [closed("r")]
    assert stats.frames_dropped - before >= 1


# AC5 (AT-102 point 2): events wait in the queue while the revocation commits. None leaves
async def test_point2_queued_events(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = gate_before_locks(monkeypatch)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        before = stats.frames_dropped
        gate.armed = True
        for number in range(3):
            assert (await create_task(owner, PLATFORM, RESEARCH, f"Queued {number}")).status == 201
        connection = next(iter(app.state.live_registry.connections()))
        await until(lambda: len(connection._queue) >= 3)
        await _remove(app, world)
        committed = time.monotonic()
        gate.armed = False
        gate.opened.set()
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS
        assert await frames_for(client, 1.0) == []
    assert stats.frames_dropped - before == 3


# AC8 (AT-102 point 3): the fan-out is stopped. The 1-second revision read alone closes the
# subscription within 5 seconds, with no NOTIFY and no outbox read
async def test_point3_fan_out_stopped(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def stopped(self: LiveHub) -> None:
        await asyncio.Event().wait()

    monkeypatch.setattr(LiveHub, "run", stopped)
    token = await token_of(world, app, "contributor")
    async with app.router.lifespan_context(app), serve(app) as url:
        async with live_client(url, token) as client:
            await subscribed(client, "r", board(RESEARCH))
            await _remove(app, world)
            committed = time.monotonic()
            assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
            assert time.monotonic() - committed < CLOSURE_SECONDS


# AC5 (AT-102, concurrent sign-out case): frames wait while the sign-out and the revocation
# commit together. No frame leaves, and the connection closes with session_ended
async def test_concurrent_sign_out(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = gate_before_locks(monkeypatch)
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    token = contributor.session_token
    assert token is not None
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        gate.armed = True
        assert (await create_task(owner, PLATFORM, RESEARCH, "Racing")).status == 201
        await asyncio.wait_for(gate.entered.wait(), 10)
        sign_out, _removed = await asyncio.gather(
            contributor.logout(csrf_token(token)), _remove(app, world)
        )
        assert sign_out.status == 204
        gate.armed = False
        gate.opened.set()
        frames = await frames_for(client, CLOSURE_SECONDS)
        assert EVENT not in frames
        assert await close_of(client) == (4001, "session_ended")
