"""A dropped frame closes its task subscription -- packet 077 round 5 (AC10, AC12).

AC-29, AT-87: the check before send drops a frame of a reader who cannot read the task at that
moment. The frame can carry a discussion change, for example a hide. A task subscription must not
stay open after such a drop, or the page keeps a stale body when the access comes back. The
connection closes the subscription with `subscription.closed {access}`. The round 4 client rule
then holds and purges the discussion. No database: the screens get fixed check results.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, cast

import pytest

import pm.live.screen as screen_module
from access_support import LIMITS
from pm.live.checks import Check
from pm.live.connection import LiveConnection
from pm.live.enums import Change, EventType
from pm.live.outqueue import Queued
from pm.live.protocol import MessageGate, frame
from pm.live.screen import BatchScreen, screen_queue
from pm.live.stats import LiveStats
from pm.live.topics import Subscription, Topic, TopicIndex, TopicKind

TASK_ID = uuid.uuid7()
PROJECT_ID = uuid.uuid7()


class _Socket:
    async def receive(self) -> dict[str, Any]:
        await asyncio.Event().wait()
        return {}


def _connection() -> LiveConnection:
    return LiveConnection(
        cast(Any, _Socket()),
        cast(Any, None),
        LIMITS,
        uuid.uuid7(),
        uuid.uuid7(),
        LiveStats(),
        MessageGate(),
        topics=TopicIndex(),
    )


def _open(connection: LiveConnection, kind: TopicKind, topic_id: uuid.UUID) -> Subscription:
    subscription = Subscription("s", Topic(kind, topic_id), revision=1)
    connection.open_subscription(subscription)
    return subscription


def _task_frame(change: Change) -> str:
    return frame(EventType.TASK_CHANGED, sub="s", task_id=str(TASK_ID), change=change.value)


def _types(connection: LiveConnection) -> list[str]:
    return [json.loads(item.frame)["type"] for item in connection._queue]


# Every frame that a task subscription can get and that has a check: `task.changed` of each
# change type, and `view.refetch` (the check of its topic)
TASK_FRAMES: dict[str, Any] = {
    **{
        f"task.changed {change.value}": lambda c, s, change=change: c.enqueue(
            _task_frame(change), Check(task=TASK_ID), subscription=s
        )
        for change in Change
    },
    "view.refetch": lambda c, s: c.refetch(s),
}


def _denied_by_batch(connection: LiveConnection) -> None:
    """The check before send of one hand-off batch: every check fails."""
    items = list(connection._queue)
    screen = BatchScreen(connection.user_id, items, connection.wanted)
    screen._allowed = [not item.checks for item in items]
    for index in range(len(items)):
        if items[index].checks:
            screen.dropped(index)
    connection._queue.pop_front(sum(1 for item in items if item.checks))
    connection._denied(screen.denied)


# Round 5 generalising check: for every frame kind of a task subscription that the check before
# send can drop, the drop closes the subscription with `subscription.closed {access}`
@pytest.mark.parametrize("kind", list(TASK_FRAMES))
async def test_dropped_task_frame_closes_the_subscription(kind: str) -> None:
    connection = _connection()
    subscription = _open(connection, TopicKind.TASK, TASK_ID)
    connection._queue.pop_front(1)  # `subscribed` left
    TASK_FRAMES[kind](connection, subscription)
    _denied_by_batch(connection)
    assert "s" not in connection.subscriptions
    assert subscription.closing is True
    assert [json.loads(item.frame) for item in connection._queue] == [
        {"type": "subscription.closed", "sub": "s", "reason": "access"}
    ]


# Round 5: the screen of an over-limit queue drops failing frames too. A task frame that it drops
# closes the subscription in the same way
async def test_queue_screen_drop_closes_the_subscription(monkeypatch: pytest.MonkeyPatch) -> None:
    connection = _connection()
    subscription = _open(connection, TopicKind.TASK, TASK_ID)
    connection._queue.pop_front(1)
    connection.enqueue(_task_frame(Change.COMMENTS), Check(task=TASK_ID), subscription=subscription)

    async def nobody(_connection: Any, _user: uuid.UUID, snapshots: Any) -> list[list[bool]]:
        return [[False for _ in checks] for checks in snapshots]  # packet 164: per check

    class _Engine:
        @asynccontextmanager
        async def connect(self) -> AsyncIterator[None]:
            yield None

    monkeypatch.setattr(screen_module, "_results", nobody)
    await screen_queue(
        cast(Any, _Engine()),
        connection.user_id,
        connection._queue,
        connection.wanted,
        lambda _count: None,
        connection._denied,
    )
    assert "s" not in connection.subscriptions
    assert _types(connection) == ["subscription.closed"]


# Round 5 adversarial: a dropped frame of a project board subscription does not close it. Board
# frames name only a column, and the board refetches its window on every frame
async def test_dropped_board_frame_keeps_the_subscription() -> None:
    connection = _connection()
    subscription = _open(connection, TopicKind.PROJECT_BOARD, PROJECT_ID)
    connection._queue.pop_front(1)
    text = frame(EventType.COLUMN_CHANGED, sub="s", column="todo", change="comments")
    connection.enqueue(text, Check(board=PROJECT_ID, task=TASK_ID), subscription=subscription)
    _denied_by_batch(connection)
    assert connection.subscriptions == {"s": subscription}
    assert _types(connection) == []


# Round 5 adversarial: a frame that passes its check but leaves for its binding (a duplicate or a
# reused `sub`) is not a denial, and the subscription stays open
async def test_binding_drop_is_not_a_denial() -> None:
    connection = _connection()
    subscription = _open(connection, TopicKind.TASK, TASK_ID)
    connection._queue.pop_front(1)
    connection.enqueue(_task_frame(Change.DETAIL), Check(task=TASK_ID), subscription=subscription)
    items: list[Queued] = list(connection._queue)
    screen = BatchScreen(connection.user_id, items, lambda _item: False)
    screen._allowed = [True]
    screen.dropped(0)
    connection._denied(screen.denied)
    assert screen.denied == []
    assert connection.subscriptions == {"s": subscription}
