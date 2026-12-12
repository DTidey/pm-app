"""Packet 028 Hermes fix after review round 4 (PM-88 C, findings 1 and 2).

Finding 1 (AC4, AC8): the late-hub drain of a closing subscription uses the same payload
validation and safe parsing as the hub and the fan-out. A malformed row gives no frame and does
not stop the drain, so a valid event after it still queues before the closure.
Finding 2 (AC5): a fold into `view.refetch` never takes the pending weight or cost of the queue
over its ceiling. No database.
"""

from __future__ import annotations

import uuid
from typing import Any

from pm.live.access import AccessWatcher
from pm.live.checks import Check
from pm.live.outqueue import HARD_BYTES, HARD_FRAMES, Binding, OutQueue, Queued
from pm.live.protocol import MAX_SUBSCRIPTIONS
from pm.live.topics import Subscription, Topic, TopicKind


class _Registry:
    def position(self) -> int:
        return 0  # the hub is late: it has given no event yet


class _Connection:
    def __init__(self) -> None:
        self.sent: list[str] = []

    def enqueue(self, text: str, *_args: Any, **_kwargs: Any) -> None:
        self.sent.append(text)


def _watcher() -> AccessWatcher:
    watcher = AccessWatcher.__new__(AccessWatcher)  # the drain reads the hub cursor only
    watcher._registry = _Registry()  # type: ignore[assignment]
    return watcher


# Finding 1: a malformed row followed by a valid scope event, with the hub delayed
def test_drain_skips_malformed_rows() -> None:
    task_id = uuid.uuid7()
    subscription = Subscription("s1", Topic(TopicKind.TASK, task_id), 1)
    good = {"task_id": str(task_id), "change": "scope"}
    rows = [
        (1, "task.changed", {**good, "pos": 987654321}),  # forbidden `pos`
        (2, "task.changed", {**good, "secret": "x"}),  # a key outside the event type
        (3, "task.changed", {"task_id": "not-a-uuid", "change": "scope"}),  # a parse error
        (4, "task.changed", ["not", "an", "object"]),
        (5, "task.changed", good),
    ]
    connection = _Connection()
    _watcher()._drain(connection, subscription, rows)  # type: ignore[arg-type]
    assert len(connection.sent) == 1
    assert "987654321" not in connection.sent[0]
    assert "secret" not in connection.sent[0]
    assert str(task_id) in connection.sent[0]


def _within_ceiling(queue: OutQueue) -> None:
    assert queue.pending_count <= HARD_FRAMES
    assert queue.pending_bytes <= HARD_BYTES


# Finding 2: distinct task IDs on every subscription. The ceiling holds after each push
def test_fold_keeps_the_ceiling() -> None:
    queue = OutQueue()
    subscriptions = [
        Subscription(f"s{n}", Topic(TopicKind.PROJECT_BOARD, uuid.uuid7()), 1)
        for n in range(MAX_SUBSCRIPTIONS)
    ]
    for round_number in range(HARD_FRAMES // len(subscriptions) + 200):
        for subscription in subscriptions:
            text = f"{subscription.sub}-{round_number}"
            item = Queued(text, len(text), Binding.EVENT, subscription, [Check(task=uuid.uuid7())])
            queue.push(item)
            _within_ceiling(queue)


# Finding 2: the same check on large frames. The byte ceiling holds after each push
def test_fold_keeps_the_byte_ceiling() -> None:
    queue = OutQueue()
    subscriptions = [
        Subscription(f"s{n}", Topic(TopicKind.PROJECT_BOARD, uuid.uuid7()), 1)
        for n in range(MAX_SUBSCRIPTIONS)
    ]
    for round_number in range(200):
        for subscription in subscriptions:
            text = f"{subscription.sub}-{round_number}-" + "x" * 4000
            item = Queued(text, len(text), Binding.EVENT, subscription, [Check(task=uuid.uuid7())])
            queue.push(item)
            _within_ceiling(queue)
