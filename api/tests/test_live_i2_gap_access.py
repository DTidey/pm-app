"""Increment 2 Gap cases of the live access closure -- packet 080 (DEC-50.7, DEC-50.21 row 2).

C / P (AC-27 rules 5, 18, 20 and 24, AC-29, DEC-37.3): the cases of the catalogue run record,
section 9, that a test proved only in part. Each test closes the gap that its row names:
- a restricted board (Research pipeline, through the one team Platform), not an organisation one
- the 5-second clock (P) starts before the revocation request, so it starts before the commit. A
  slow HTTP answer cannot hide a late closure: the measured time is an upper bound of the time
  from the commit to the closure
- a frame that passed its access check under the old authority, and frames queued under the
  disclosure revision before the commit
- two connections (two tabs) of one user on the restricted board.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection
from websockets.asyncio.client import ClientConnection

from access_support import World, value
from admin_support import PLATFORM, send
from live_support import (
    frames_until_close,
    keep_held_hand_off_open,
    live_client,
    only_connection,
    until,
)
from lock_wait_support import backend_pid, wait_until_blocked_by
from pm.live import handoff as handoff_module
from pm.policy.write import lock_disclosure_revision
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    clean,
    closed,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from task_support import NOT_FOUND, create_task
from task_support import board as read_board
from test_live_at102 import Gate

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
SEND_SECONDS = 1.0  # the send deadline of the held hand-off in the AT-88.5 test
EVENT_R = {"type": "column.changed", "sub": "r", "column": "todo", "change": "created"}
EVENT_I = {**EVENT_R, "sub": "i"}
REVISION = "SELECT value FROM disclosure_revision"


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _membership_path(world: World) -> str:
    return f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"


async def _closure_after(client: ClientConnection, started: float) -> list[dict[str, Any]]:
    """Every frame up to and with `subscription.closed` of `r`. Assert the 5-second bound."""
    frames: list[dict[str, Any]] = []
    while closed("r") not in frames:
        frames.append(await next_frame(client, CLOSURE_SECONDS))
    assert time.monotonic() - started < CLOSURE_SECONDS
    return frames


async def _no_research_event(
    app: FastAPI, world: World, url: str, client: ClientConnection
) -> None:
    """A later Research event reaches the connection no more. Positive control: a connection of
    the owner on the same board receives that event in the same window."""
    owner = await world.browser(app, "owner")
    async with live_client(url, await token_of(world, app, "owner")) as witness:
        await subscribed(witness, "r", board(RESEARCH))
        assert (await create_task(owner, PLATFORM, RESEARCH, "Later")).status == 201
        assert await frames_for(witness, 1.5) == [EVENT_R]
    assert await frames_for(client, 0.5) == []


# AT-88.4: the case of AT-88.1, with the clock started before the removal request
async def test_at88_4_membership_removal_closes_within_5s_of_commit(
    app: FastAPI, world: World, url: str
) -> None:
    """AT-88.4: the last route to the restricted board goes. The subscription closes within 5
    seconds of the commit: the clock starts before the request, so before the commit."""
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        started = time.monotonic()
        assert (await send(admin, "DELETE", _membership_path(world))).status == 204
        assert await _closure_after(client, started) == [closed("r")]
        await _no_research_event(app, world, url, client)


async def test_at88_2_at88_8_downgrade_closes_restricted_board(
    app: FastAPI, world: World, url: str
) -> None:
    """AT-88.2 and AT-88.8: a downgrade to Portfolio viewer closes the subscription to the
    restricted board, within 5 seconds of the commit."""
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    path = f"/api/v1/users/{world.users['contributor']}"
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        started = time.monotonic()
        assert (await send(admin, "PATCH", path, {"role": "portfolio_viewer"})).status == 200
        assert await _closure_after(client, started) == [closed("r")]
        await _no_research_event(app, world, url, client)


async def test_at88_3_at88_9_suspension_closes_connection_on_restricted_board(
    app: FastAPI, world: World, url: str
) -> None:
    """AT-88.3 and AT-88.9: a suspension closes the connection of a user on the restricted
    board, within 5 seconds of the commit. A Research event that commits after the suspension
    does not arrive before the close. Positive control: a Research event before the suspension
    arrives."""
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    path = f"/api/v1/users/{world.users['contributor']}/suspend"
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        assert (await create_task(owner, PLATFORM, RESEARCH, "Before")).status == 201
        assert await next_frame(client) == EVENT_R
        started = time.monotonic()
        assert (await send(admin, "POST", path)).status == 200
        assert (await create_task(owner, PLATFORM, RESEARCH, "After")).status == 201
        frames = await frames_until_close(client)
        elapsed = time.monotonic() - started
        await asyncio.wait_for(client.wait_closed(), CLOSURE_SECONDS)
        assert (client.close_code, client.close_reason) == (4001, "session_ended")
    assert elapsed < CLOSURE_SECONDS
    assert all(frame == {"type": "heartbeat"} for _at, frame in frames)


class _Held:
    """Holds the first event hand-off after its access step, with both locks held. The send
    deadline passes during the hold, so the hand-off commits with nothing sent (Outcome.LATE)
    and its frames stay queued. Later hand-offs wait before their locks until `revoked`."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        keep_held_hand_off_open(monkeypatch)
        monkeypatch.setattr(handoff_module, "SEND_DEADLINE_SECONDS", SEND_SECONDS)
        self.gate = Gate()
        self.checked: list[tuple[list[bool], int]] = []  # (results, disclosure revision)
        self.hold_locks = False
        self.revoked = asyncio.Event()
        real_step = handoff_module._access_step
        real_lock = lock_disclosure_revision

        async def held_step(
            loop: Any, connection: AsyncConnection, screen: Any, count: int, deadlines: Any
        ) -> Any:
            allowed = await real_step(loop, connection, screen, count, deadlines)
            if self.gate.armed and screen.checks_needed(count):
                self.gate.armed = False
                revision = int(await connection.scalar(text(REVISION)))
                self.checked.append((list(allowed or []), revision))
                self.gate.pid = await backend_pid(connection)
                self.gate.entered.set()
                await self.gate.opened.wait()
            return allowed

        async def gated_lock(connection: AsyncConnection, *, exclusive: bool) -> None:
            if self.hold_locks:
                await self.revoked.wait()
            await real_lock(connection, exclusive=exclusive)

        monkeypatch.setattr(handoff_module, "_access_step", held_step)
        monkeypatch.setattr(handoff_module, "lock_disclosure_revision", gated_lock)


async def test_at88_5_frame_checked_under_old_authority_not_handed_over(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AT-88.5: an event frame passes its access check under the old authority, and two more
    frames queue under the same disclosure revision. The revocation commits after that check
    and before any hand-off of the frames. No frame checked under the old authority arrives,
    and the subscription closes within 5 seconds of the commit. The AT-102 cases are in
    test_live_i2_gap_handoff.py."""
    held = _Held(monkeypatch)
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        connection = await only_connection(app)
        before = stats.frames_dropped
        held.gate.armed = True
        assert (await create_task(owner, PLATFORM, RESEARCH, "Checked")).status == 201
        await asyncio.wait_for(held.gate.entered.wait(), 10)
        for number in range(2):
            assert (await create_task(owner, PLATFORM, RESEARCH, f"Queued {number}")).status == 201
        await until(lambda: sum(len(item.checks) for item in connection._queue) >= 3)
        (allowed, old_revision), *_rest = held.checked
        assert allowed and all(allowed)  # the check passed under the old authority
        assert held.gate.pid is not None
        removal = asyncio.create_task(send(admin, "DELETE", _membership_path(world)))
        removal.add_done_callback(lambda _done: held.revoked.set())
        await wait_until_blocked_by(world.engine, held.gate.pid)
        await asyncio.sleep(SEND_SECONDS + 0.3)  # the send deadline of the held hand-off passes
        held.hold_locks = True
        started = time.monotonic()  # before the hand-off commits, so before the revocation
        held.gate.opened.set()
        assert (await removal).status == 204
        frames = await _closure_after(client, started)
        frames += await frames_for(client, 1.0)
    assert frames == [closed("r")]
    assert len(held.checked) == 1
    assert int(await value(world.engine, REVISION)) > old_revision
    assert stats.frames_dropped - before >= 1


async def test_at90_5_lost_board_answer_is_the_not_found_answer(
    app: FastAPI, world: World, url: str
) -> None:
    """AT-90.5: after the access loss of AT-90.1, the lost board answers with the full 404
    not-found answer (03-access-control, section 5.2). Status, body and content type are the
    same as for a project that does not exist. Events of both boards commit during the
    disconnect, and the reconnect replays none of them (AT-90.1). Positive control: a new
    Intranet event after the reconnect arrives."""
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    token = contributor.session_token
    assert token is not None
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
    assert (await send(admin, "DELETE", _membership_path(world))).status == 204
    assert (await create_task(owner, PLATFORM, RESEARCH, "Missed R")).status == 201
    assert (await create_task(owner, PLATFORM, INTRANET, "Missed I")).status == 201
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        assert await frames_for(client, 1.0) == []
        assert (await create_task(owner, PLATFORM, INTRANET, "New I")).status == 201
        assert await next_frame(client) == EVENT_I
    lost = await read_board(contributor, RESEARCH)
    missing = await read_board(contributor, "00000000-0000-7000-8000-000000000000")
    assert (lost.status, lost.json()) == (404, NOT_FOUND)
    assert (missing.status, missing.json()) == (404, NOT_FOUND)
    assert lost.body == missing.body
    assert lost.header("content-type") == missing.header("content-type")


async def test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control(
    app: FastAPI, world: World, url: str
) -> None:
    """AT-107.1, AT-107.6 and AT-107.8: one Contributor has two tabs (two connections of one
    session) on the restricted board and the Intranet board. The membership removal sends each
    connection the purge control. The control names only the affected view, and carries no
    disclosure revision. The Intranet view of each tab stays open."""
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as first, live_client(url, token) as second:
        tabs = (first, second)
        for tab in tabs:
            await subscribed(tab, "r", board(RESEARCH))
            await subscribed(tab, "i", board(INTRANET))
        await until(lambda: len(app.state.live_registry) == 2)
        started = time.monotonic()
        assert (await send(admin, "DELETE", _membership_path(world))).status == 204
        controls = [await _closure_after(tab, started) for tab in tabs]
        quiet = [await frames_for(tab, 1.0) for tab in tabs]
        assert (await create_task(owner, PLATFORM, INTRANET, "Kept")).status == 201
        assert (await create_task(owner, PLATFORM, RESEARCH, "Gone")).status == 201
        later = [await frames_for(tab, 1.5) for tab in tabs]
    for frames in controls:
        assert frames == [{"type": "subscription.closed", "sub": "r", "reason": "access"}]
        assert not any("revision" in key for key in frames[0])
        assert clean(frames)
    assert quiet == [[], []]
    assert later == [[EVENT_I], [EVENT_I]]
