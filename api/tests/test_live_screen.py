"""The screen of an over-limit queue -- packet 028 round 3 (findings 4 and 8).

Rule R1 of spec 028: a decision uses inputs read in one step. The screen reads the checks of each
queued frame, waits for PostgreSQL, then applies the results. A frame whose checks grew during the
wait (coalescing) keeps no result: it stays unscreened. Every drop is counted when it happens.
No database: the check is replaced by a fake that knows the readable tasks.
"""

from __future__ import annotations

import asyncio
import contextlib
import uuid
from collections.abc import AsyncIterator, Sequence
from typing import Any, cast

import pytest

from pm.live import screen as screen_module
from pm.live.checks import Check
from pm.live.outqueue import Binding, OutQueue, Queued
from pm.live.screen import screen_queue
from pm.live.topics import Subscription, Topic, TopicKind

HIDDEN, READABLE, LATER = uuid.uuid7(), uuid.uuid7(), uuid.uuid7()
READABLE_TASKS = {READABLE, LATER}


class _FakeEngine:
    @contextlib.asynccontextmanager
    async def _connection(self) -> AsyncIterator[None]:
        yield None

    def connect(self) -> Any:
        return self._connection()


def _event(subscription: Subscription, text: str, task: uuid.UUID) -> Queued:
    return Queued(text, len(text), Binding.EVENT, subscription, [Check(task=task)])


def _subscription(sub: str) -> Subscription:
    return Subscription(sub, Topic(TopicKind.TASK, uuid.uuid7()), 1)


# Finding 4 (AC5): a frame gains a check while the screen waits for PostgreSQL. Round 4: only a
# fold grows the checks of a queued frame. The next frame keeps its own result: the readable
# frame is not dropped, and the grown frame stays pending
async def test_grown_checks_do_not_shift_results(monkeypatch: pytest.MonkeyPatch) -> None:
    held = asyncio.Event()
    entered = asyncio.Event()

    async def fake(connection: Any, user_id: Any, checks: Sequence[Check]) -> list[bool]:
        entered.set()
        await held.wait()
        return [check.task in READABLE_TASKS for check in checks]

    monkeypatch.setattr(screen_module, "permitted_for", fake)
    first, second = _subscription("a"), _subscription("b")
    queue = OutQueue()
    assert queue._fold(_event(first, "frame-a", HIDDEN))  # a refetch of `a`
    assert queue.push(_event(second, "frame-b", READABLE))
    dropped: list[int] = []
    screening = asyncio.create_task(
        screen_queue(cast(Any, _FakeEngine()), uuid.uuid7(), queue, lambda _: True, dropped.append)
    )
    await asyncio.wait_for(entered.wait(), 5)
    assert queue._fold(_event(first, "frame-a", LATER))  # the refetch of `a` gains a check
    held.set()
    await screening
    left = {item.subscription.sub: item for item in queue if item.subscription is not None}
    assert set(left) == {"a", "b"}
    assert left["b"].screened
    assert not left["a"].screened  # its checks changed: the next screen decides
    assert sum(dropped) == 0


# Finding 8 (AC5): frames removed for their binding are counted at once, also when the check
# query then fails
async def test_binding_drops_counted_before_query(monkeypatch: pytest.MonkeyPatch) -> None:
    async def failing(connection: Any, user_id: Any, checks: Sequence[Check]) -> list[bool]:
        raise OSError("down")

    monkeypatch.setattr(screen_module, "permitted_for", failing)
    gone, kept = _subscription("gone"), _subscription("kept")
    queue = OutQueue()
    queue.push(_event(gone, "frame-gone", READABLE))
    queue.push(_event(kept, "frame-kept", READABLE))
    dropped: list[int] = []
    with pytest.raises(OSError):
        await screen_queue(
            cast(Any, _FakeEngine()),
            uuid.uuid7(),
            queue,
            lambda item: item.subscription is not gone,
            dropped.append,
        )
    assert sum(dropped) == 1
    assert [item.frame for item in queue] == ["frame-kept"]
