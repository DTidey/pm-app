"""The queue keeps rule R2 of spec 028 -- packet 028 round 3 (findings 1, 5 and 7).

R2: no frame or control leaves, and no closure or slow-client abort happens, because of an item
whose check is not complete. Unchecked items never change the order of the frames that leave, or
the count that decides the slow-client closure. A `view.refetch` gets the check of its topic
before it leaves (AC-29 rule 2). A close request does not wait for a screen (R3).
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator, Sequence
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import PLATFORM, send
from live_support import close_of, live_client, only_connection, until
from pm.live import handoff as handoff_module
from pm.live import screen as screen_module
from pm.live.access import AccessWatcher
from pm.live.checks import Check
from pm.live.connection import LiveConnection
from pm.live.outqueue import HARD_FRAMES, QUEUE_FRAMES
from pm.live.protocol import CloseReason
from pm.policy.write import lock_disclosure_revision
from subscription_support import (
    INTRANET,
    PRIVATE,
    board,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
    user_topic,
)
from task_support import create_task


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


@pytest.fixture
def idle_watcher(monkeypatch: pytest.MonkeyPatch) -> None:
    """No examination runs: only the check before send can stop a frame."""

    async def idle(self: AccessWatcher, woke: bool) -> bool:
        return True

    monkeypatch.setattr(AccessWatcher, "tick", idle)


def _hold_writer(monkeypatch: pytest.MonkeyPatch) -> asyncio.Event:
    opened = asyncio.Event()

    async def held(connection: Any, *, exclusive: bool) -> None:
        await opened.wait()
        await lock_disclosure_revision(connection, exclusive=exclusive)

    monkeypatch.setattr(handoff_module, "lock_disclosure_revision", held)
    return opened


def _probe(sub: str, name: str) -> str:
    return json.dumps({"type": "probe", "sub": sub, "name": name}, separators=(",", ":"))


# Finding 1 (AC7, AC-29 rule 2): a view.refetch waits in the queue, then a downgrade removes the
# user's inbox. The refetch gets the check of the user topic, so it never leaves
async def test_refetch_has_topic_check(
    app: FastAPI, world: World, url: str, idle_watcher: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        connection = await only_connection(app)
        opened = _hold_writer(monkeypatch)
        before = stats.frames_dropped
        connection.refetch(connection.subscriptions["u"])
        path = f"/api/v1/users/{world.users['contributor']}"
        assert (await send(admin, "PATCH", path, {"role": "portfolio_viewer"})).status == 200
        opened.set()
        assert await frames_for(client, 1.5) == []
        await until(lambda: stats.frames_dropped - before == 1)


async def _order(client: Any, connection: LiveConnection, duplicate: bool) -> list[Any]:
    """Queue a readable frame, another frame and (or not) a denied duplicate of the first, with
    no yield between, so the writer sees all of them in one batch."""
    first, other = connection.subscriptions["b"], connection.subscriptions["c"]
    connection.enqueue(_probe("b", "x"), Check(board=INTRANET), first)
    connection.enqueue(_probe("c", "y"), Check(board=INTRANET), other)
    if duplicate:
        connection.enqueue(_probe("b", "x"), Check(board=PRIVATE), first)
    return await frames_for(client, 1.0)


# Finding 5a (AC5, R2): a denied duplicate of a queued frame does not change the order of the
# frames that leave
async def test_denied_duplicate_keeps_order(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "c", board(INTRANET))
        connection = await only_connection(app)
        plain = await _order(client, connection, duplicate=False)
        mixed = await _order(client, connection, duplicate=True)
    names = [item["name"] for item in plain]
    assert names == ["x", "y"]
    assert mixed == plain


# Finding 5b (AC5, AC-27 rule 14, R2): a burst of denied frames over the hard ceiling does not
# close the connection, and the other subscription still gets its frames
async def test_denied_burst_over_ceiling(
    app: FastAPI, world: World, url: str, idle_watcher: None
) -> None:
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        await subscribed(client, "p", board(INTRANET))
        connection = await only_connection(app)
        hidden = connection.subscriptions["p"]
        for number in range(HARD_FRAMES + 100):
            connection.enqueue(_probe("p", f"h{number}"), Check(board=PRIVATE), hidden)
        await asyncio.sleep(2.0)  # the writer screens the burst
        assert client.close_code is None
        assert await frames_for(client, 0.2) == []
        assert (await create_task(owner, PLATFORM, INTRANET, "After the burst")).status == 201
        assert await next_frame(client) == {
            "type": "column.changed",
            "sub": "i",
            "column": "todo",
            "change": "created",
        }
        assert await frames_for(client, 0.5) == [
            {"type": "column.changed", "sub": "p", "column": "todo", "change": "created"}
        ]


# Finding 7 (AC8, R3): the queue is over its limit and its screen query does not answer. A close
# request (the fail-closed rule) does not wait for the screen
async def test_close_does_not_wait_for_screen(
    app: FastAPI, world: World, url: str, idle_watcher: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered = asyncio.Event()

    async def stalled(connection: Any, user_id: Any, checks: Sequence[Check]) -> list[bool]:
        entered.set()
        await asyncio.Event().wait()
        return []

    monkeypatch.setattr(screen_module, "permitted_for", stalled)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "p", board(INTRANET))
        connection = await only_connection(app)
        hidden = connection.subscriptions["p"]
        for number in range(QUEUE_FRAMES + 1):
            connection.enqueue(_probe("p", f"h{number}"), Check(board=PRIVATE), hidden)
        await asyncio.wait_for(entered.wait(), 5)
        started = time.monotonic()
        connection.request_close(CloseReason.UNAVAILABLE)
        assert await close_of(client) == (4002, "unavailable")
    assert time.monotonic() - started < 0.5
