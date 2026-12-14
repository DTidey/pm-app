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
from sqlalchemy import text

from access_support import World
from admin_support import PLATFORM, send
from live_support import (
    close_of,
    keep_held_hand_off_open,
    live_client,
    only_connection,
    until,
)
from pm.auth import sessions as sessions_module
from pm.auth.tokens import csrf_token
from pm.live import handoff as handoff_module
from pm.live import registry as registry_module
from pm.live import screen as screen_module
from pm.live.channels import notify
from pm.live.checks import permitted_for
from pm.live.enums import Channel
from pm.live.hub import LiveHub
from pm.policy.write import lock_disclosure_revision
from subscription_support import (
    INTRANET,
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
from test_live_send_deadline import record_writes
from test_lock_order_assignees import _wait_until_blocked_by

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
EVENT = {"type": "column.changed", "sub": "r", "column": "todo", "change": "created"}


class Gate:
    """Holds an armed step until it is opened. `entered` is set when a call waits."""

    def __init__(self) -> None:
        self.armed = False
        self.entered = asyncio.Event()
        self.opened = asyncio.Event()
        self.pid: int | None = None  # the backend of the held hand-off (gate_after_check)

    async def wait(self) -> None:
        if self.armed:
            self.entered.set()
            await self.opened.wait()


def gate_before_locks(monkeypatch: pytest.MonkeyPatch) -> Gate:
    """Hold each hand-off before its `disclosure_revision` lock: the writer waits, frames queue.
    Packet 052: the 2-second backstop does not end the held transaction."""
    keep_held_hand_off_open(monkeypatch)
    gate = Gate()
    real = lock_disclosure_revision

    async def gated(connection: Any, *, exclusive: bool) -> None:
        await gate.wait()
        await real(connection, exclusive=exclusive)

    monkeypatch.setattr(handoff_module, "lock_disclosure_revision", gated)
    return gate


def gate_after_check(monkeypatch: pytest.MonkeyPatch) -> Gate:
    """Hold an event hand-off after its access check, with both locks held. Packet 052: the send
    deadline and the backstop do not end the hold, and the gate records the backend PID."""
    keep_held_hand_off_open(monkeypatch)
    gate = Gate()
    real: Callable[..., Awaitable[list[bool]]] = permitted_for

    async def gated(connection: Any, user_id: Any, checks: Any) -> list[bool]:
        result = await real(connection, user_id, checks)
        if any(check is not None for check in checks):
            if gate.armed:
                gate.pid = await connection.scalar(text("SELECT pg_backend_pid()"))
            await gate.wait()
        return result

    monkeypatch.setattr(screen_module, "permitted_for", gated)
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
        assert gate.pid is not None
        removal = asyncio.create_task(_remove(app, world))
        await _wait_until_blocked_by(world.engine, gate.pid)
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
        # Round 2: the three identical frames coalesce into one queued frame with three checks
        await until(lambda: sum(len(item.checks) for item in connection._queue) >= 3)
        await _remove(app, world)
        committed = time.monotonic()
        gate.armed = False
        gate.opened.set()
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS
        assert await frames_for(client, 1.0) == []
    # Round 2: identical frames coalesce, except into the frame that the held hand-off took
    assert 1 <= stats.frames_dropped - before <= 3


# AC8 (AT-102 point 3): the fan-out stops after the subscribe: the hub reads no outbox row and
# gives no signal. The 1-second revision read alone closes the subscription within 5 seconds
async def test_point3_fan_out_stopped(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    stop = Gate()
    real = LiveHub._read

    async def stoppable(self: LiveHub) -> None:
        await stop.wait()
        await real(self)

    monkeypatch.setattr(LiveHub, "_read", stoppable)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        stop.armed = True  # round 3: a subscribe waits for the hub cursor, so stop it after
        await asyncio.wait_for(stop.entered.wait(), 5)
        await _remove(app, world)
        committed = time.monotonic()
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS
        stop.armed = False
        stop.opened.set()


@pytest.fixture
def slow_reconcile(monkeypatch: pytest.MonkeyPatch) -> None:
    """Before the lifespan starts: only the hand-off can stop the frame of an ended session."""
    monkeypatch.setattr(registry_module, "RECONCILE_SECONDS", 600.0)


def _no_session_ended(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sign-out commits without `NOTIFY session_ended`, as if the notification were lost."""
    real = notify

    async def quiet(connection: Any, channel: Channel, payload: str = "") -> None:
        if channel is not Channel.SESSION_ENDED:
            await real(connection, channel, payload)

    monkeypatch.setattr(sessions_module, "notify", quiet)


def _event_writes(writes: list[tuple[float, bytes]]) -> list[float]:
    return [at for at, data in writes if b"column.changed" in data]


# AC5 (AT-102, concurrent sign-out, sign-out first): read access stays. The sign-out commits
# while the frame waits, and its session_ended is lost. Only the session step of the hand-off can
# stop the frame: nothing reaches the transport, and the connection closes with session_ended
async def test_sign_out_first_stops_frame(
    app: FastAPI,
    world: World,
    slow_reconcile: None,
    url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _no_session_ended(monkeypatch)
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    token = contributor.session_token
    assert token is not None
    async with live_client(url, token, compression=None) as client:
        await subscribed(client, "b", board(INTRANET))
        writes = record_writes(await only_connection(app))
        gate = gate_before_locks(monkeypatch)
        gate.armed = True
        assert (await create_task(owner, PLATFORM, INTRANET, "Racing")).status == 201
        await asyncio.wait_for(gate.entered.wait(), 10)
        assert (await contributor.logout(csrf_token(token))).status == 204
        gate.armed = False
        gate.opened.set()
        assert await close_of(client) == (4001, "session_ended")
    assert _event_writes(writes) == []


# AC5 (AT-102, concurrent sign-out, hand-off first): the hand-off holds the session row. The
# sign-out waits on that lock, the frame reaches the transport first, then the sign-out commits
# and the connection closes (the accepted boundary, AC-27 rule 24)
async def test_hand_off_first_sign_out_waits(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    token = contributor.session_token
    assert token is not None
    async with live_client(url, token, compression=None) as client:
        await subscribed(client, "b", board(INTRANET))
        writes = record_writes(await only_connection(app))
        gate = gate_after_check(monkeypatch)
        gate.armed = True
        assert (await create_task(owner, PLATFORM, INTRANET, "Held")).status == 201
        await asyncio.wait_for(gate.entered.wait(), 10)
        assert gate.pid is not None
        sign_out = asyncio.create_task(contributor.logout(csrf_token(token)))
        await _wait_until_blocked_by(world.engine, gate.pid)
        assert not sign_out.done()
        gate.armed = False
        gate.opened.set()
        assert (await sign_out).status == 204
        signed_out = time.monotonic()
        assert await close_of(client) == (4001, "session_ended")
    sent = _event_writes(writes)
    assert len(sent) == 1 and sent[0] < signed_out
