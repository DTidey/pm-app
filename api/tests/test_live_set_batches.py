"""The batches of the set-based examination -- packet 056 round 2 (Codex finding 1), AC5 and AC9.

The examination builds each branch only when its part runs, and it yields to the event loop
before each part. So a large set never blocks the loop, and the fail-closed bound of AC-27 rule 18
still fires on time.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import Select, literal, select
from sqlalchemy.ext.asyncio import AsyncConnection

from access_support import World, value
from pm.live import access as access_module
from pm.live.access import AccessWatcher, Entry
from pm.live.cleanup import Cleanup
from pm.live.registry import LiveRegistry
from pm.live.set_checks import BRANCH_BATCH, union_rows
from pm.live.topics import Subscription, Topic, TopicKind
from subscription_support import PRIVATE

CLOSURES = 20_000  # a large closure set: 80 parts of 250 drain branches
BUILD_SECONDS = 0.0005  # a slow statement build: 10 seconds for every branch at once
BOUND_SECONDS = 1.0


class FakeConnection:
    """An `execute()` that never yields, so only the batching can give the loop a turn."""

    def __init__(self, ticks: list[int]) -> None:
        self.ticks = ticks
        self.seen: list[int] = []

    async def execute(self, statement: Any) -> list[Any]:
        self.seen.append(self.ticks[0])
        return []


# Round 2 (Codex finding 1): the loop runs another task between two parts, and no branch is
# built before its part runs
async def test_union_rows_yields_between_parts() -> None:
    ticks = [0]
    built: list[int] = []
    stop = asyncio.Event()

    async def ticker() -> None:
        while not stop.is_set():
            ticks[0] += 1
            await asyncio.sleep(0)

    def branches() -> Iterator[Select[Any]]:
        for n in range(3 * BRANCH_BATCH):
            built.append(n)
            yield select(literal(n).label("n"))

    connection = FakeConnection(ticks)
    running = asyncio.create_task(ticker())
    await union_rows(cast(AsyncConnection, connection), branches())
    stop.set()
    await running
    assert len(connection.seen) == 3
    assert connection.seen[0] < connection.seen[1] < connection.seen[2]
    assert len(built) == 3 * BRANCH_BATCH


def _closing_entries(world: World, cutoff: int) -> list[Entry]:
    """CLOSURES board subscriptions of the contributor on Private budget, which it cannot read."""
    connection = cast(Any, SimpleNamespace(user_id=world.users["contributor"], closing=False))
    topic = Topic(TopicKind.PROJECT_BOARD, PRIVATE)
    return [(connection, Subscription(f"s{n}", topic, 0, cutoff)) for n in range(CLOSURES)]


# Round 2 (Codex finding 1), AC5: with a slow statement build, the examination of 20,000
# closures needs more than 10 seconds. The bound of the watcher still ends it on time, and the
# event loop stays responsive while it runs
async def test_bound_fires_on_time_during_a_large_closure_set(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = access_module._Decision._frame_statement

    def slow(self: Any, n: int, subscription: Subscription) -> Any:
        time.sleep(BUILD_SECONDS)  # blocks the loop, as a large build does
        return real(self, n, subscription)

    monkeypatch.setattr(access_module._Decision, "_frame_statement", slow)
    cutoff = int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))
    cleanup = Cleanup()
    registry = SimpleNamespace(
        topics=SimpleNamespace(on_subscribed=None),
        engine=app.state.live_check_engine,
        position=lambda: cutoff,
        cleanup=cleanup,
    )
    watcher = AccessWatcher(cast(LiveRegistry, registry), app.state.live_check_engine)
    gaps: list[float] = []
    stop = asyncio.Event()

    async def lag() -> None:
        while not stop.is_set():
            started = time.monotonic()
            await asyncio.sleep(0.01)
            gaps.append(time.monotonic() - started)

    sampler = asyncio.create_task(lag())
    started = time.monotonic()
    result = await watcher._bounded(
        watcher._examine(_closing_entries(world, cutoff), 0), BOUND_SECONDS
    )
    elapsed = time.monotonic() - started
    stop.set()
    await sampler
    await cleanup.drain(10.0)
    assert result is None  # the bound ended it: the tick does not confirm and fails closed
    assert elapsed < BOUND_SECONDS + 0.5, elapsed
    assert max(gaps) < 0.5, max(gaps)  # one part blocks the loop for about 0.13 seconds
