"""Subscribe, unsubscribe, the non-disclosing denial and the limit -- packet 028 AC1-AC3, AC12.

C (AC-27 rules 2-4): a subscription is a protected read with the REST checks. A Portfolio viewer
cannot subscribe to a board or a task. A denial has the answer of a missing record. AT-83 (board
and task parts), AT-92 (viewer part) and AT-90 (server part).
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

from access_support import World, run
from admin_support import LEGACY, PLATFORM, send
from detail_support import new_task, patch_task
from live_support import close_of, live_client
from pm.live.protocol import MAX_SUBSCRIPTIONS
from subscription_support import (
    INTRANET,
    PRIVATE,
    RESEARCH,
    board,
    denied,
    frames_for,
    next_frame,
    running,
    subscribe,
    subscribed,
    task_topic,
    token_of,
    unsubscribe,
    user_topic,
)
from task_support import board as read_board
from task_support import create_task


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AC1: each Increment 2 topic subscribes with the REST check, and events follow `subscribed`
async def test_subscribe_each_topic(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, PLATFORM, INTRANET)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "t", task_topic(created["id"]))
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await patch_task(owner, created["id"], {"title": "Renamed"})).status == 200
        frames = [await next_frame(client), await next_frame(client)]
    assert {"type": "column.changed", "sub": "b", "column": "todo", "change": "detail"} in frames
    assert {
        "type": "task.changed",
        "sub": "t",
        "task_id": created["id"],
        "change": "detail",
    } in frames


# AC1: after an unsubscribe the subscription gets no frame, also a frame that is still queued
async def test_unsubscribe_stops_frames(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await unsubscribe(client, "b")
        await unsubscribe(client, "never-open")  # does nothing
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await create_task(owner, PLATFORM, INTRANET, "After")).status == 201
        assert await frames_for(client, 1.5) == []


# AC2 (AT-83, AT-92 viewer part, AC-27 rules 3 and 4): every denial is the missing-record answer
@pytest.mark.parametrize(
    ("user", "topic_of"),
    [
        ("viewer", lambda ids: board(INTRANET)),  # visible project, no board for a viewer
        ("viewer", lambda ids: task_topic(ids["intranet_task"])),
        ("viewer", lambda ids: user_topic(ids["viewer"])),  # AC-21: no inbox for a viewer
        ("contributor", lambda ids: board(PRIVATE)),  # hidden restricted project
        ("contributor", lambda ids: task_topic(ids["private_task"])),
        ("contributor", lambda ids: user_topic(ids["owner"])),  # another user's inbox
        ("contributor", lambda ids: board(uuid.uuid7())),  # missing
        ("contributor", lambda ids: task_topic(uuid.uuid7())),
        # Packet 081 (AT-41, AC-18): a viewer member, and a team that is not the user's own
        ("viewer", lambda ids: f"team-board:{PLATFORM}"),
        ("contributor", lambda ids: f"team-board:{LEGACY}"),
        ("contributor", lambda ids: f"team-board:{uuid.uuid7()}"),
        ("contributor", lambda ids: f"project:{PRIVATE}"),  # packet 153: hidden project page
        ("contributor", lambda ids: f"project-board:{str(INTRANET).upper()}"),
        ("contributor", lambda ids: "project-board:not-a-uuid"),
        ("contributor", lambda ids: "portfolio"),
    ],
)
async def test_denial_is_not_found(
    app: FastAPI, world: World, url: str, user: str, topic_of: object
) -> None:
    owner = await world.browser(app, "owner")
    ids = {
        **world.users,
        "intranet_task": (await new_task(owner, PLATFORM, INTRANET))["id"],
        "private_task": (await new_task(owner, PLATFORM, PRIVATE))["id"],
    }
    token = await token_of(world, app, user)
    async with live_client(url, token) as client:
        assert await subscribe(client, "s", topic_of(ids)) == denied("s")  # type: ignore[operator]
        # The connection stays open, and the same `sub` can be used again after a denial
        assert await subscribe(client, "s", topic_of(ids)) == denied("s")  # type: ignore[operator]
        assert client.close_code is None


# AC2: the same frame for a hidden and a missing record, byte for byte
async def test_hidden_equals_missing(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    hidden = (await new_task(owner, PLATFORM, PRIVATE))["id"]
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await client.send(
            json.dumps({"type": "subscribe", "sub": "a", "topic": task_topic(hidden)})
        )
        first = await client.recv()
        missing = task_topic(uuid.uuid7())
        await client.send(json.dumps({"type": "subscribe", "sub": "a", "topic": missing}))
        second = await client.recv()
    assert first == second == '{"type":"error","sub":"a","code":"not_found"}'


# AC3: the 51st open subscription gets `limit`. After an unsubscribe a new one succeeds
async def test_subscription_limit(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        for number in range(MAX_SUBSCRIPTIONS):
            await subscribed(client, f"s{number}", board(INTRANET))
            await asyncio.sleep(0.06)  # below the rate limit of 20 messages each second
        over = await subscribe(client, "over", board(INTRANET))
        assert over == {"type": "error", "sub": "over", "code": "limit"}
        await unsubscribe(client, "s0")
        await subscribed(client, "again", board(INTRANET))
        assert client.close_code is None


# AC1: malformed messages and a duplicate open `sub` close the connection with `protocol`
@pytest.mark.parametrize(
    "text",
    [
        '{"type": "subscribe", "sub": "a"}',
        '{"type": "subscribe", "sub": "a", "topic": "x", "extra": 1}',
        '{"type": "subscribe", "sub": "a b", "topic": "x"}',
        '{"type": "subscribe", "sub": "' + "a" * 65 + '", "topic": "x"}',
        '{"type": "subscribe", "sub": "", "topic": "x"}',
        '{"type": "subscribe", "sub": "a", "topic": 5}',
        '{"type": ["subscribe"], "sub": "a", "topic": "x"}',
        '{"type": "unsubscribe"}',
        '{"type": "hello", "csrf_token": "abc"}',
        "[]",
        "{}",
        "not json",
    ],
)
async def test_malformed_message_closes(app: FastAPI, world: World, url: str, text: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await client.send(text)
        assert await close_of(client) == (1008, "protocol")


# AC1: a `sub` that is open cannot subscribe again
async def test_duplicate_sub_closes(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "a", board(INTRANET))
        await client.send(json.dumps({"type": "subscribe", "sub": "a", "topic": board(INTRANET)}))
        assert await close_of(client) == (1008, "protocol")


# AC1: MessageGate applies to subscribe messages: more than 20 in one second closes
async def test_rate_limit_on_subscribe(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        for number in range(25):
            message = {"type": "unsubscribe", "sub": f"s{number}"}
            await client.send(json.dumps(message))
        assert await close_of(client) == (1008, "rate_limit")


# AC1 adversarial: a user suspended in the snapshot closes the connection, not a denial
async def test_suspended_in_snapshot_closes(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await run(
            world.engine,
            'UPDATE "user" SET suspended = true WHERE id = :u',
            u=world.users["contributor"],
        )
        await client.send(json.dumps({"type": "subscribe", "sub": "a", "topic": board(INTRANET)}))
        assert await close_of(client) == (4001, "session_ended")


# AC12 (AT-90, server part): no replay after a reconnect, and the lost view is not found
async def test_no_replay_after_access_loss(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    contributor = await world.browser(app, "contributor")
    token = contributor.session_token
    assert token is not None
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
    path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
    assert (await send(admin, "DELETE", path)).status == 204
    assert (await create_task(owner, PLATFORM, RESEARCH, "Gap")).status == 201
    async with live_client(url, token) as client:
        assert await subscribe(client, "r", board(RESEARCH)) == denied("r")
        await subscribed(client, "i", board(INTRANET))
        assert await frames_for(client, 1.5) == []  # nothing of the gap
    assert (await read_board(contributor, RESEARCH)).status == 404
