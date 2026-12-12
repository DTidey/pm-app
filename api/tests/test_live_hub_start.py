"""Subscriptions before the hub has its first cursor -- packet 028 round 3 (finding 6).

AC4 and rule R1 of spec 028: the subscribe snapshot gives the cutoff of a subscription, and the
hub gives every event after its own cursor. A subscription whose snapshot comes before the first
cursor of the hub can miss the events between the two. So a subscribe waits until the hub has its
cursor. Its answer then comes after that cursor, and every later event reaches it.
"""

from __future__ import annotations

import asyncio
import json

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import PLATFORM
from live_support import live_client, serve
from pm.live.hub import LiveHub
from subscription_support import INTRANET, board, frames_for, next_frame, token_of
from task_support import create_task


# Finding 6 (AC4): the first cursor read of the hub is held. A subscribe gets no answer until the
# hub has its cursor. A change that commits in the wait is in the state that the client refetches
# after the answer, and a change after the answer reaches the subscription
async def test_subscribe_waits_for_first_cursor(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered = asyncio.Event()
    opened = asyncio.Event()
    real = LiveHub._highest_pos

    async def held(self: LiveHub) -> int:
        entered.set()
        await opened.wait()
        return await real(self)

    monkeypatch.setattr(LiveHub, "_highest_pos", held)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with app.router.lifespan_context(app), serve(app) as url:  # no wait for the hub
        await asyncio.wait_for(entered.wait(), 10)
        async with live_client(url, token) as client:
            message = {"type": "subscribe", "sub": "b", "topic": board(INTRANET)}
            await client.send(json.dumps(message))
            assert await frames_for(client, 1.0) == []  # no answer before the first cursor
            assert (await create_task(owner, PLATFORM, INTRANET, "In the wait")).status == 201
            opened.set()
            assert await next_frame(client) == {"type": "subscribed", "sub": "b"}
            assert await frames_for(client, 1.0) == []  # no replay of the change in the wait
            assert (await create_task(owner, PLATFORM, INTRANET, "After")).status == 201
            assert await next_frame(client) == {
                "type": "column.changed",
                "sub": "b",
                "column": "todo",
                "change": "created",
            }
