"""The outbound queue and its subscriptions -- packet 028 round 2 (findings 3, 4 and 11).

C (AC-27 rule 14, AC-29 rule 2): a control frame of a subscription leaves only while that
subscription is open, not for a later subscription with the same `sub`. Frames that no check has
passed yet cannot close the connection as a slow client by themselves. A connection that ends in
any way leaves no subscription in the topic index (RT-07: no state for a closed connection).
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import LIMITS, World, run
from admin_support import DATA, PLATFORM, send
from inbox_support import add_notification
from live_support import live_client, only_connection, until
from pm.live import handoff as handoff_module
from pm.live.access import AccessWatcher
from pm.live.connection import LiveConnection
from pm.live.protocol import MessageGate
from pm.live.stats import LiveStats
from pm.live.topics import Subscription, Topic, TopicIndex, TopicKind
from pm.policy.write import lock_disclosure_revision
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
    user_topic,
)
from task_support import create_task, insert_task

COLUMNS = ("todo", "in_progress", "blocked", "done")
CHANGES = ("created", "detail", "workflow", "scope", "order")
BURST = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " VALUES (gen_random_uuid(), nextval('outbox_pos'), 'column.changed', jsonb_build_object("
    "'task_id', CAST(:task AS text), 'project_id', CAST(:project AS text),"
    " 'team_id', CAST(:team AS text), 'boards', jsonb_build_array('project'),"
    " 'column', CAST(:column AS text), 'change', CAST(:change AS text)))"
)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _hold_writer(monkeypatch: pytest.MonkeyPatch) -> asyncio.Event:
    """Each hand-off waits before its locks until the returned event is set."""
    opened = asyncio.Event()

    async def held(connection: Any, *, exclusive: bool) -> None:
        await opened.wait()
        await lock_disclosure_revision(connection, exclusive=exclusive)

    monkeypatch.setattr(handoff_module, "lock_disclosure_revision", held)
    return opened


# Finding 3 (AC7): a view.refetch waits in the queue. The client unsubscribes and uses the same
# `sub` for another topic. The refetch belongs to the old subscription, so it never leaves
async def test_refetch_bound_to_subscription(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await insert_task(world.engine, DATA, None, created_by=world.users["admin"])
    await add_notification(
        world.engine,
        recipient=world.users["stranger"],
        task_id=task_id,
        actor=world.users["admin"],
        project=None,
    )
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "stranger")
    async with live_client(url, token) as client:
        await subscribed(client, "u", user_topic(world.users["stranger"]))
        connection = await only_connection(app)
        opened = _hold_writer(monkeypatch)
        body = {"user_id": str(world.users["stranger"])}
        assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201
        await until(lambda: any("view.refetch" in item.frame for item in connection._queue))
        await client.send(json.dumps({"type": "unsubscribe", "sub": "u"}))
        message = {"type": "subscribe", "sub": "u", "topic": board(INTRANET)}
        await client.send(json.dumps(message))
        await until(
            lambda: (
                "u" in connection.subscriptions
                and connection.subscriptions["u"].topic.kind is TopicKind.PROJECT_BOARD
            )
        )
        opened.set()
        assert await frames_for(client, 1.5) == [{"type": "subscribed", "sub": "u"}]


# Finding 4 (AC5, AC6, AC-27 rule 14): a revoked subscription waits for its closure while a burst
# of its hidden events goes over the queue limit. The connection stays open, and its other
# subscription still gets its frames
async def test_hidden_burst_does_not_abort(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def idle(self: AccessWatcher, woke: bool) -> bool:
        return True  # no closure: the revoked subscriptions stay open during the burst

    monkeypatch.setattr(AccessWatcher, "tick", idle)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        for number in range(30):
            await subscribed(client, f"r{number}", board(RESEARCH))
            await asyncio.sleep(0.06)  # below the message rate limit
        await run(
            world.engine,
            "DELETE FROM team_membership WHERE team_id = :t AND user_id = :u",
            t=PLATFORM,
            u=world.users["contributor"],
        )
        hidden = uuid.uuid7()
        rows = [
            {"task": hidden, "project": RESEARCH, "team": PLATFORM, "column": c, "change": k}
            for _repeat in range(3)
            for c in COLUMNS
            for k in CHANGES
        ]
        async with world.engine.begin() as connection:  # one commit: one hub batch
            await connection.execute(text(BURST), rows)
        await asyncio.sleep(2.5)  # the hub reads the burst, the writer screens it
        assert client.close_code is None
        assert (await create_task(owner, PLATFORM, INTRANET, "Still live")).status == 201
        assert await next_frame(client) == {
            "type": "column.changed",
            "sub": "i",
            "column": "todo",
            "change": "created",
        }


class _QuietSocket:
    """A socket that never sends a message: the connection waits in its `hello` step."""

    async def receive(self) -> dict[str, Any]:
        await asyncio.Event().wait()
        return {}


# Finding 11 (RT-07): a connection task cancelled with an open subscription leaves nothing in the
# topic index
async def test_cancelled_connection_leaves_no_subscription(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def no_timer(self: LiveConnection) -> None:
        await asyncio.Event().wait()

    monkeypatch.setattr(LiveConnection, "_watch_deadline", no_timer)
    topics = TopicIndex()
    connection = LiveConnection(
        cast(Any, _QuietSocket()),
        cast(Any, None),
        LIMITS,
        uuid.uuid7(),
        uuid.uuid7(),
        LiveStats(),
        MessageGate(),
        topics=topics,
    )

    async def never(_token: str) -> None:
        await asyncio.Event().wait()

    running_task = asyncio.create_task(connection.run(never))
    await asyncio.sleep(0.05)
    topic = Topic(TopicKind.TASK, uuid.uuid7())
    connection.open_subscription(Subscription("t", topic, 1))
    assert len(list(topics.watchers(topic))) == 1
    running_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await running_task
    assert list(topics.watchers(topic)) == []
