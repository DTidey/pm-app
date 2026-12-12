"""The access watcher: registrations during a tick, the absolute deadline and the closure order --
packet 028 round 2 (findings 1, 5 and 7).

C (AC-27 rules 17 and 18): every open subscription is re-checked after an access change, and the
server closes it within the closure deadline (P: 5 seconds). When it cannot confirm access within
the deadline, it closes the connection. AC11 (AT-86, task-topic part): a former team member gets
the task frame of the team change before the closure.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import DATA, PLATFORM, send
from detail_support import patch_task
from inbox_support import add_notification
from live_support import close_of, live_client
from pm.live import access as access_module
from pm.live.access import AccessWatcher
from pm.live.hub import LiveHub
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    closed,
    frames_for,
    next_frame,
    running,
    subscribed,
    task_topic,
    token_of,
    user_topic,
)
from task_support import insert_task

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)


class Gate:
    def __init__(self) -> None:
        self.armed = False
        self.entered = asyncio.Event()
        self.opened = asyncio.Event()

    async def wait(self) -> None:
        if self.armed:
            self.entered.set()
            await self.opened.wait()

    def open(self) -> None:
        self.armed = False
        self.opened.set()


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _revoke_silently(world: World) -> None:
    """The contributor leaves Platform and the revision rises, with no NOTIFY and no outbox row:
    only the 1-second revision read can see it."""
    async with world.engine.begin() as connection:
        await connection.exec_driver_sql(
            "DELETE FROM team_membership WHERE team_id = %(t)s AND user_id = %(u)s",
            {"t": PLATFORM, "u": world.users["contributor"]},
        )
        await connection.exec_driver_sql("UPDATE disclosure_revision SET value = value + 1")


# Finding 1 (AC6, AC8): a subscription registers while a tick waits for its revision read, with a
# snapshot at the old revision. A silent revocation commits before the read answers. The
# subscription must still be examined and closed within the deadline
async def test_registration_during_tick(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = Gate()
    real = AccessWatcher._read_revision

    async def gated(self: AccessWatcher) -> int:
        await gate.wait()
        return await real(self)

    monkeypatch.setattr(AccessWatcher, "_read_revision", gated)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))  # the watcher now ticks with entries
        await asyncio.sleep(1.5)  # one confirmed tick at the current revision
        gate.armed = True
        await asyncio.wait_for(gate.entered.wait(), 5)
        await subscribed(client, "r", board(RESEARCH))
        await _revoke_silently(world)
        committed = time.monotonic()
        gate.open()
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS


# Finding 5 (AC8): the revision read stalls. Every connection closes with unavailable within
# 5 seconds of the last confirmed state, also while the read still runs
async def test_stalled_read_closes_within_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        await asyncio.sleep(1.5)  # confirmed at most this long ago

        async def stalled(self: AccessWatcher) -> int:
            await asyncio.Event().wait()
            return 0

        monkeypatch.setattr(AccessWatcher, "_read_revision", stalled)
        started = time.monotonic()
        assert await close_of(client) == (4002, "unavailable")
    assert time.monotonic() - started < CLOSURE_SECONDS


# Finding 5 (AC8): the examination after an access change stalls. The connections close with
# unavailable within 5 seconds of the commit, which is after the last confirmed state
async def test_stalled_examination_closes_within_deadline(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))

        async def stalled(*args: Any) -> None:
            await asyncio.Event().wait()

        monkeypatch.setattr(access_module._Decision, "examine", stalled)
        path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
        assert (await send(admin, "DELETE", path)).status == 204
        committed = time.monotonic()
        assert await close_of(client) == (4002, "unavailable")
    assert time.monotonic() - committed < CLOSURE_SECONDS


# Finding 7 (AC11, AT-86 task part): the examination runs before the hub reads the events of the
# team change. The former member still gets exactly one task.changed, then the closure
async def test_scope_frame_before_closure(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    delay = {"seconds": 0.0}
    real = LiveHub._read

    async def late(self: LiveHub) -> None:
        if delay["seconds"]:
            await asyncio.sleep(delay["seconds"])
        await real(self)

    monkeypatch.setattr(LiveHub, "_read", late)
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", task_topic(task_id))
        delay["seconds"] = 1.0  # the watcher examines first, on disclosure_changed
        assert (await patch_task(admin, task_id, {"team_id": str(DATA)})).status == 200
        first = await next_frame(client, CLOSURE_SECONDS)
        second = await next_frame(client, CLOSURE_SECONDS)
        rest = await frames_for(client, 1.0)
    assert first == {"type": "task.changed", "sub": "t", "task_id": str(task_id), "change": "scope"}
    assert second == closed("t")
    assert rest == []


# Round 3, finding 2 (AC7, AC12): a team move commits, then a fresh inbox subscribes, and only
# then does the hub give the access.changed of the move. Only the inbox that existed before the
# move gets view.refetch. The fresh inbox already reads the state after the move
async def test_refetch_only_for_inbox_before_change(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["owner"],
        project=None,
    )
    hub_gate = Gate()
    real_read = LiveHub._read

    async def held(self: LiveHub) -> None:
        await hub_gate.wait()
        await real_read(self)

    monkeypatch.setattr(LiveHub, "_read", held)
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "old", user_topic(world.users["contributor"]))
        hub_gate.armed = True
        await asyncio.wait_for(hub_gate.entered.wait(), 5)
        assert (await patch_task(admin, task_id, {"team_id": str(DATA)})).status == 200
        await subscribed(client, "fresh", user_topic(world.users["contributor"]))
        await asyncio.sleep(2.5)  # the watcher examines without the payload, and waits
        hub_gate.open()
        frames = await frames_for(client, CLOSURE_SECONDS)
    assert frames == [{"type": "view.refetch", "sub": "old"}]


# Round 3, finding 3 (AC6, AC11): a team move commits after the watcher read and before its
# examination. The examination sees the move, so the hub wait covers the move's events: one
# task.changed, then the closure
async def test_move_between_read_and_examination(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    admin = await world.browser(app, "admin")
    armed = {"move": False, "late_hub": False}
    real_read = AccessWatcher._read_revision
    real_hub = LiveHub._read

    async def read_then_move(self: AccessWatcher) -> Any:
        state = await real_read(self)
        if armed["move"]:
            armed["move"] = False
            result = await patch_task(admin, task_id, {"team_id": str(DATA)})
            assert result.status == 200
        return state

    async def late(self: LiveHub) -> None:
        if armed["late_hub"]:
            await asyncio.sleep(1.0)
        await real_hub(self)

    monkeypatch.setattr(AccessWatcher, "_read_revision", read_then_move)
    monkeypatch.setattr(LiveHub, "_read", late)
    token = await token_of(world, app, "contributor")
    watcher: AccessWatcher = app.state.live_access
    async with live_client(url, token) as client:
        await subscribed(client, "t", task_topic(task_id))
        armed["late_hub"] = True
        armed["move"] = True
        watcher._wake.set()  # the next tick examines
        first = await next_frame(client, CLOSURE_SECONDS)
        second = await next_frame(client, CLOSURE_SECONDS)
        rest = await frames_for(client, 1.0)
    assert first == {"type": "task.changed", "sub": "t", "task_id": str(task_id), "change": "scope"}
    assert second == closed("t")
    assert rest == []
