"""No replay into a new subscription -- packet 028 round 2 (finding 8).

C (RT-07, AT-90 server part, DEC-29.1): after a reconnect the client refetches its views. There is
no event replay. An event that committed before a subscribe check is part of the state that the
client refetches, so the new subscription gets no frame of it, also when the hub reads it late.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import PLATFORM
from live_support import live_client
from pm.live.hub import LiveHub
from subscription_support import (
    INTRANET,
    board,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from task_support import create_task


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# Finding 8 (AC12): an event of a retained view commits during the disconnect, and the hub reads
# it only after the resubscribe. The new subscription gets no frame of it, but later events
async def test_late_event_is_not_replayed(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered = asyncio.Event()
    opened = asyncio.Event()
    armed = {"on": False}
    real = LiveHub._read

    async def late(self: LiveHub) -> None:
        if armed["on"]:
            entered.set()
            await opened.wait()
        await real(self)

    monkeypatch.setattr(LiveHub, "_read", late)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
    armed["on"] = True
    await asyncio.wait_for(entered.wait(), 5)
    assert (await create_task(owner, PLATFORM, INTRANET, "During the gap")).status == 201
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        armed["on"] = False
        opened.set()
        assert await frames_for(client, 1.5) == []
        assert (await create_task(owner, PLATFORM, INTRANET, "After")).status == 201
        assert await next_frame(client) == {
            "type": "column.changed",
            "sub": "b",
            "column": "todo",
            "change": "created",
        }
