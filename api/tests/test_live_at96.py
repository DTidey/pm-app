"""AT-96, the live reorder part -- packet 029 AC11 (spec 025, "Build plan", 029).

C (AT-96, RT-01): "Given another user viewing the same board, the new order must appear within
about 1 second without a manual refresh." The API part: a reorder sends `column.changed` with the
change `order` for its column to a second project-board subscriber, with identifiers only
(DEC-29.1, AC-27 rules 6 and 14). The column read then gives the new order. The web part is
`web/src/BoardLive.test.tsx`. Packet 033 measures the time (AT-130).
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import PLATFORM
from detail_support import new_task
from live_support import live_client
from subscription_support import (
    INTRANET,
    board,
    clean,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from task_support import column_page, reorder

ORDER_FRAME = {"type": "column.changed", "sub": "b", "column": "todo", "change": "order"}


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _titles(body: dict[str, object]) -> list[str]:
    items = body["items"]
    assert isinstance(items, list)
    return [str(item["title"]) for item in items]


# AC11: Move to top and Move down by the owner each reach the board of a second user as one
# order frame. The column read after each frame gives the new order
async def test_reorder_reaches_a_second_board_subscriber(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    viewer = await world.browser(app, "contributor")
    first = await new_task(owner, PLATFORM, INTRANET, "First")
    second = await new_task(owner, PLATFORM, INTRANET, "Second")
    third = await new_task(owner, PLATFORM, INTRANET, "Third")
    actor_token = await token_of(world, app, "owner")
    watcher_token = await token_of(world, app, "contributor")
    async with live_client(url, actor_token) as actor, live_client(url, watcher_token) as watcher:
        await subscribed(actor, "b", board(INTRANET))
        await subscribed(watcher, "b", board(INTRANET))
        assert (await reorder(owner, third["id"], to="top")).status == 200
        assert await next_frame(watcher) == ORDER_FRAME
        top = await column_page(viewer, INTRANET, "todo")
        assert _titles(top.json()) == ["Third", "First", "Second"]
        # Move down: First goes below Second
        assert (await reorder(owner, first["id"], before_id=second["id"])).status == 200
        assert await next_frame(watcher) == ORDER_FRAME
        down = await column_page(viewer, INTRANET, "todo")
        assert _titles(down.json()) == ["Third", "Second", "First"]
        rest = await frames_for(watcher, 1.0)
        actor_frames = [await next_frame(actor), await next_frame(actor)]
    assert rest == []
    # The actor's own board subscription gets the same frames (no special case for the actor)
    assert actor_frames == [ORDER_FRAME, ORDER_FRAME]
    assert clean([ORDER_FRAME, *actor_frames])


# AC11 (AT-96, R-021): a reorder that the server rejects sends no frame
async def test_rejected_reorder_sends_no_frame(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, PLATFORM, INTRANET, "Only")
    watcher_token = await token_of(world, app, "contributor")
    async with live_client(url, watcher_token) as watcher:
        await subscribed(watcher, "b", board(INTRANET))
        # The card is in To Do, so a reorder that names In Progress is rejected
        result = await reorder(owner, card["id"], column="in_progress", to="top")
        assert result.status == 409
        assert await frames_for(watcher, 1.5) == []
