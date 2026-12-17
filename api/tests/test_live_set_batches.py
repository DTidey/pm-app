"""The batches of the set-based examination -- packet 056 rounds 2 and 3 (Codex finding 1), AC10.

The examination builds each branch only when its part runs, and it yields to the event loop
before each part. So a large set never blocks the loop, and the fail-closed bound of AC-27 rule 18
still fires on time.
"""

from __future__ import annotations

import asyncio
import time
from collections import Counter
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import Select, literal, select
from sqlalchemy.ext.asyncio import AsyncConnection

from access_support import World, run, value
from admin_support import DATA, PLATFORM
from inbox_support import add_notification
from pm.db.engine import read_snapshot
from pm.live import access as access_module
from pm.live import affected as affected_module
from pm.live.access import AccessWatcher, Entry
from pm.live.affected import inboxes_affected
from pm.live.cleanup import Cleanup
from pm.live.registry import LiveRegistry
from pm.live.set_checks import BRANCH_BATCH, PARAM_BATCH, bind_count, union_rows
from pm.live.topics import Subscription, Topic, TopicKind
from subscription_support import PRIVATE
from task_support import insert_task

CLOSURES = 20_000  # a large closure set: 80 parts of 250 drain branches
BUILD_SECONDS = 0.0005  # a slow statement build: 10 seconds for every branch at once
BOUND_SECONDS = 1.0
UNDO_CHANGES = 100_000  # the changes of one inbox case (round 4)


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
    turns = [0]  # the turns that the event loop gives the ticker
    built: list[int] = []  # for each branch: the ticker turns before its build

    def slow(self: Any, n: int, subscription: Subscription) -> Any:
        built.append(turns[0])
        time.sleep(BUILD_SECONDS)  # blocks the loop, as a large build does
        return real(self, n, subscription)

    monkeypatch.setattr(access_module._Decision, "_frame_statement", slow)
    cutoff = int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))
    cleanup = Cleanup()
    handed: list[asyncio.Task[Any]] = []  # the tasks that _bounded() gives the cleanup
    at_hand_off: list[tuple[bool, int]] = []  # then: was the task pending, and the branches built

    def adopt(task: asyncio.Task[Any]) -> None:
        handed.append(task)
        at_hand_off.append((not task.done(), len(built)))
        Cleanup.adopt(cleanup, task)

    monkeypatch.setattr(cleanup, "adopt", adopt)
    registry = SimpleNamespace(
        topics=SimpleNamespace(on_subscribed=None),
        engine=app.state.live_check_engine,
        position=lambda: cutoff,
        cleanup=cleanup,
    )
    watcher = AccessWatcher(cast(LiveRegistry, registry), app.state.live_check_engine)
    stop = asyncio.Event()

    async def ticker() -> None:
        while not stop.is_set():
            turns[0] += 1
            await asyncio.sleep(0)

    sampler = asyncio.create_task(ticker())
    started = time.monotonic()
    result = await watcher._bounded(
        watcher._examine(_closing_entries(world, cutoff), 0), BOUND_SECONDS
    )
    elapsed = time.monotonic() - started
    per_turn = Counter(built)
    stop.set()
    await sampler
    await cleanup.drain(10.0)
    assert result is None  # the bound ended it: the tick does not confirm and fails closed
    assert elapsed < BOUND_SECONDS + 0.5, elapsed
    assert len(built) < CLOSURES, len(built)  # the cancel stopped the build
    # Round 2 (Codex, AC10): the bound expired. _bounded() hands the examination to the cleanup
    # only while it is still pending. A failed query ends it first, so nothing is handed off.
    # No branch is built after the hand-off, and the cancel, not an error, ended the task.
    assert at_hand_off == [(True, len(built))], (at_hand_off, len(built))
    assert handed[0].cancelled()
    # The loop gets a turn between two parts. A count of turns, not a wall-clock gap, so a slow
    # runner cannot fail it. One turn builds at most one part and the branch that closes it
    # (batched() reads that branch before it yields).
    assert max(per_turn.values()) <= BRANCH_BATCH + 1, per_turn


INBOXES = 50_000  # inbox subscriptions of one user, with 4,000 different positions
CHANGES = 4_000  # access changes after the lowest position
ADD_CHANGES = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " SELECT gen_random_uuid(), nextval('outbox_pos'), 'access.changed',"
    " jsonb_build_object('kind', 'team.retired', 'team_id', CAST(:team AS text))"
    " FROM generate_series(1, :count)"
)


# Round 3 (Codex finding 1): 50,000 inboxes with 4,000 different positions and 4,000 changes.
# One scan of the changes for each inbox took 6 seconds with no await. The bound must still end
# the examination on time, and the loop must stay responsive
async def test_bound_fires_on_time_with_many_inboxes_and_changes(
    app: FastAPI, world: World
) -> None:
    contributor = world.users["contributor"]
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=contributor,
        task_id=task_id,
        actor=world.users["owner"],
        project=None,
    )
    base = int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))
    await run(world.engine, ADD_CHANGES, team=str(DATA), count=CHANGES)
    try:
        connection = cast(Any, SimpleNamespace(user_id=contributor, closing=False))
        topic = Topic(TopicKind.USER, contributor)
        entries: list[Entry] = [
            (connection, Subscription(f"u{n}", topic, 0, base + n % CHANGES))
            for n in range(INBOXES)
        ]
        gaps, elapsed, result = await _bounded_run(app, entries, base)
    finally:
        await run(world.engine, "DELETE FROM outbox WHERE pos > :base", base=base)
    assert result is None  # the bound ended it: the tick does not confirm and fails closed
    assert elapsed < BOUND_SECONDS + 0.5, elapsed
    assert max(gaps) < 0.5, max(gaps)


async def _bounded_run(
    app: FastAPI, entries: list[Entry], cursor: int
) -> tuple[list[float], float, Any]:
    """Run one examination under the 1-second bound. Return the loop gaps, the time and the
    result."""
    cleanup = Cleanup()
    registry = SimpleNamespace(
        topics=SimpleNamespace(on_subscribed=None),
        engine=app.state.live_check_engine,
        position=lambda: cursor,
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
    result = await watcher._bounded(watcher._examine(entries, 0), BOUND_SECONDS)
    elapsed = time.monotonic() - started
    stop.set()
    await sampler
    await cleanup.drain(10.0)
    return gaps, elapsed, result


class RecordingConnection:
    """Records the branch count of each statement. It returns no row."""

    def __init__(self) -> None:
        self.parts: list[int] = []

    async def execute(self, statement: Any) -> list[Any]:
        self.parts.append(len(getattr(statement, "selects", [statement])))
        return []


# Round 4 (Codex R3 finding 4), AC9 exception: one branch over PARAM_BATCH runs alone, in its own
# statement. The branches before and after it go into their own statements
async def test_one_branch_over_the_limit_runs_alone() -> None:
    def small(n: int) -> Select[Any]:
        return select(literal(n).label("n"))

    huge = select(literal(1).label("n")).where(literal(0).in_(list(range(PARAM_BATCH + 1))))
    assert bind_count(huge) > PARAM_BATCH
    connection = RecordingConnection()
    await union_rows(cast(AsyncConnection, connection), iter([small(0), small(2), huge, small(3)]))
    assert connection.parts == [2, 1, 1]


# Round 4 (Codex R3 finding 2): one inbox case with 100,000 changes. The undo loop of that one
# case yields to the event loop inside the loop: another task runs while the undo is part done.
# Every case shares one change list
async def test_one_inbox_case_yields_inside_its_undo(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    contributor = world.users["contributor"]
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=contributor,
        task_id=task_id,
        actor=world.users["owner"],
        project=None,
    )
    real = affected_module._Before.undo
    undone = [0]

    def counted(self: Any, actor: Any, change: Any) -> None:
        undone[0] += 1
        real(self, actor, change)

    monkeypatch.setattr(affected_module._Before, "undo", counted)
    changes = [{"kind": "team.retired", "team_id": str(DATA)}] * UNDO_CHANGES
    actor = await world.actor("contributor")
    seen: list[int] = []
    stop = asyncio.Event()

    async def sampler() -> None:
        while not stop.is_set():
            seen.append(undone[0])
            await asyncio.sleep(0)

    running = asyncio.create_task(sampler())
    async with read_snapshot(app.state.engine) as connection:
        found = await inboxes_affected(connection, changes, [(actor, 0)])
    stop.set()
    await running
    assert found == [False]  # Data is not retired, so the undo changes nothing
    assert undone[0] == UNDO_CHANGES
    part_done = {count for count in seen if 0 < count < UNDO_CHANGES}
    assert len(part_done) >= 3, sorted(part_done)  # at least every 20,000 undos
