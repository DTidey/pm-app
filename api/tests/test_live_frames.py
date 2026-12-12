"""The event frames and the check before send -- packet 028 AC4 and AC5.

DEC-45.6: board topics carry `column.changed` and `task.left_board`, only the task topic carries
`task.changed`. AC-27 rule 13: `notifications.changed` goes only to the recipient's own topic.
AC-27 rules 5, 6 and 14: every frame is checked before send and holds identifiers only. AT-92
(project-board part) and the rank part of AT-104 (DEC-45.15).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import PLATFORM
from detail_support import assign, new_task
from live_support import live_client, only_connection, until
from pm.live.checks import Check
from pm.live.topics import Subscription, Topic, TopicKind
from subscription_support import (
    INTRANET,
    PRIVATE,
    board,
    clean,
    frames_for,
    next_frame,
    running,
    subscribed,
    task_topic,
    token_of,
    user_topic,
)
from task_support import create_task, move, reorder


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AC4: a create, then a move to another column: two column frames and one task frame
async def test_create_and_move_frames(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        result = await create_task(owner, PLATFORM, INTRANET, "Live")
        assert result.status == 201
        card = result.json()
        created = await next_frame(client)
        await subscribed(client, "t", task_topic(card["id"]))
        assert (await move(owner, card, "in_progress")).status == 200
        moved = [await next_frame(client) for _ in range(3)]
    assert created == {"type": "column.changed", "sub": "b", "column": "todo", "change": "created"}
    assert moved == [
        {"type": "column.changed", "sub": "b", "column": "todo", "change": "workflow"},
        {"type": "column.changed", "sub": "b", "column": "in_progress", "change": "workflow"},
        {"type": "task.changed", "sub": "t", "task_id": card["id"], "change": "workflow"},
    ]


# AC4 (AT-104 rank part, AT-92): a reorder frame names only the column and `order`. A Contributor
# without access to the project receives no frame about it
async def test_reorder_frame_and_hidden_reorder(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    first = await new_task(owner, PLATFORM, INTRANET, "First")
    second = await new_task(owner, PLATFORM, INTRANET, "Second")
    hidden = [await new_task(owner, PLATFORM, PRIVATE, f"Hidden {n}") for n in range(2)]
    watcher = await token_of(world, app, "contributor")
    async with live_client(url, watcher) as client:
        await subscribed(client, "b", board(INTRANET))
        assert (await reorder(owner, hidden[1]["id"], to="top")).status == 200
        assert (await reorder(owner, second["id"], to="top")).status == 200
        frames = await frames_for(client, 1.5)
    assert frames == [{"type": "column.changed", "sub": "b", "column": "todo", "change": "order"}]
    assert first["id"] != second["id"]


# AC4: a reorder on the team board only gives no project-board frame
async def test_team_board_reorder_no_project_frame(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    await new_task(owner, PLATFORM, INTRANET, "First")
    second = await new_task(owner, PLATFORM, INTRANET, "Second")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        assert (await reorder(owner, second["id"], board="team", to="top")).status == 200
        assert await frames_for(client, 1.5) == []


# AC4 (AC-27 rule 13): an assignment reaches only the recipient's own inbox subscription
async def test_notification_only_to_recipient(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    card = await new_task(owner, PLATFORM, INTRANET, "Assigned")
    contributor = await token_of(world, app, "contributor")
    owner_token = await token_of(world, app, "owner")
    async with live_client(url, contributor) as client, live_client(url, owner_token) as other:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        await subscribed(other, "mine", user_topic(world.users["owner"]))
        assert (await assign(owner, card["id"], world.users["contributor"])).status == 201
        assert await next_frame(client) == {"type": "notifications.changed", "sub": "u"}
        assert await frames_for(other, 1.0) == []


# AC4: two subscriptions of one topic on one connection each get the frame, with their `sub`
async def test_two_subscriptions_one_topic(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "one", board(INTRANET))
        await subscribed(client, "two", board(INTRANET))
        assert (await create_task(owner, PLATFORM, INTRANET, "Twice")).status == 201
        frames = [await next_frame(client), await next_frame(client)]
    assert sorted(frame["sub"] for frame in frames) == ["one", "two"]
    assert clean(frames)


# AC5: the hand-off drops a frame that fails its check, and a frame of a subscription that is no
# longer open, also one with a reused `sub`. Each drop counts in `frames_dropped`
async def test_check_before_send_drops(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        connection = await only_connection(app)
        open_one = connection.subscriptions["b"]
        stale = Subscription("b", Topic(TopicKind.PROJECT_BOARD, INTRANET), 0)
        before = stats.frames_dropped
        assert connection.enqueue('{"type":"probe.hidden"}', Check(board=PRIVATE), open_one)
        assert connection.enqueue('{"type":"probe.stale"}', Check(board=INTRANET), stale)
        assert connection.enqueue('{"type":"probe.allowed"}', Check(board=INTRANET), open_one)
        assert json.loads(await client.recv()) == {"type": "probe.allowed"}
        await until(lambda: stats.frames_dropped - before == 2)  # counted after the commit
        assert await frames_for(client, 0.5) == []
