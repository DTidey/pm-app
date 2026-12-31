"""The batches of the set-based examination -- packet 056 rounds 2 and 3 (Codex finding 1), AC10.

The examination builds each branch only when its part runs, and it yields to the event loop
before each part. So a large set never blocks the loop, and the fail-closed bound of AC-27 rule 18
still fires on time.
"""

from __future__ import annotations

import asyncio
import bisect
import time
import uuid
from collections import Counter
from collections.abc import AsyncIterator, Iterator
from types import SimpleNamespace
from typing import Any, cast

import pytest
from fastapi import FastAPI
from sqlalchemy import Select, literal, select, text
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
from pm.live.set_checks import (
    BRANCH_BATCH,
    PARAM_BATCH,
    YIELD_UNITS,
    Pacer,
    bind_count,
    union_rows,
)
from pm.live.topics import Subscription, Topic, TopicKind
from subscription_support import PRIVATE
from task_support import insert_task

CLOSURES = 20_000  # a large closure set: 80 parts of 250 drain branches
BUILD_SECONDS = 0.0005  # a slow statement build: 10 seconds for every branch at once
BOUND_SECONDS = 1.0
SPEC_YIELD_UNITS = 20_000  # spec 056 AC11: the paced work yields after 20,000 units
SPEC_BRANCH_BATCH = 250  # spec 056 round 2: a part closes at 250 branches (packet 111 pins it)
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
    hand_off_turns: list[int] = []  # packet 111: the ticker turns before the hand-off

    def adopt(task: asyncio.Task[Any]) -> None:
        handed.append(task)
        at_hand_off.append((not task.done(), len(built)))
        hand_off_turns.append(turns[0])
        Cleanup.adopt(cleanup, task)

    monkeypatch.setattr(cleanup, "adopt", adopt)
    timeouts: list[float | None] = []
    due: list[float] = []  # packet 111: the loop time at which the timer of the bound is due
    monkeypatch.setattr(access_module, "asyncio", DueWait(timeouts, due))
    registry = SimpleNamespace(
        topics=SimpleNamespace(on_subscribed=None),
        engine=app.state.live_check_engine,
        position=lambda: cutoff,
        cleanup=cleanup,
    )
    watcher = AccessWatcher(cast(LiveRegistry, registry), app.state.live_check_engine)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    turn_times: list[float] = []  # packet 111: the loop time of each ticker turn

    async def ticker() -> None:
        while not stop.is_set():
            turns[0] += 1
            turn_times.append(loop.time())
            await asyncio.sleep(0)

    sampler = asyncio.create_task(ticker())
    result = await watcher._bounded(
        watcher._examine(_closing_entries(world, cutoff), 0), BOUND_SECONDS
    )
    per_turn = Counter(built)
    stop.set()
    await sampler
    await cleanup.drain(10.0)
    assert result is None  # the bound ended it: the tick does not confirm and fails closed
    assert timeouts == [BOUND_SECONDS] and len(due) == 1, (timeouts, due)
    # Packet 111: the bound fires on time, counted in loop turns, not in wall-clock seconds. The
    # loop moves a due timer to the ready queue at the start of a turn and runs it after the
    # callbacks already queued, and the woken _bounded() runs one turn later. So the hand-off
    # comes at most two ticker turns after the first ticker turn at or after the due time. A
    # wall-clock limit failed in CI: one part of slow builds held the loop past 0.5 seconds.
    first_late = next(n for n, at in enumerate(turn_times, start=1) if at >= due[0])
    assert hand_off_turns[0] <= first_late + 2, (hand_off_turns, first_late, due, turn_times)
    assert len(built) < CLOSURES, len(built)  # the cancel stopped the build
    # Round 2 (Codex, AC10): the bound expired. _bounded() hands the examination to the cleanup
    # only while it is still pending. A failed query ends it first, so nothing is handed off.
    # No branch is built after the hand-off, and the cancel, not an error, ended the task.
    assert at_hand_off == [(True, len(built))], (at_hand_off, len(built))
    assert handed[0].cancelled()
    # The loop gets a turn between two parts. A count of turns, not a wall-clock gap, so a slow
    # runner cannot fail it. One turn builds at most one part and the branch that closes it
    # (batched() reads that branch before it yields).
    # Packet 111: the part size is pinned to the spec value, so a larger part in pm.live, which
    # holds the loop longer, fails here instead of raising this limit.
    assert BRANCH_BATCH == SPEC_BRANCH_BATCH
    assert max(per_turn.values()) <= SPEC_BRANCH_BATCH + 1, per_turn


INBOXES = 50_000  # inbox subscriptions of one user, with 4,000 different positions
CHANGES = 4_000  # access changes after the lowest position
ADD_CHANGES = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " SELECT gen_random_uuid(), nextval('outbox_pos'), 'access.changed',"
    " jsonb_build_object('kind', 'team.retired', 'team_id', CAST(:team AS text))"
    " FROM generate_series(1, :count)"
)


async def _many_inbox_entries(world: World) -> tuple[list[Entry], int, list[int]]:
    """50,000 inbox subscriptions at 4,000 positions and 4,000 changes. Return the entries, the
    hub cursor and the change positions, which the caller deletes."""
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
    positions = await _add_changes(world)
    # Round 3 (Codex finding 3): each inbox starts just before one of the positions that
    # PostgreSQL gave the changes, so a gap in the sequence cannot merge the change cases.
    examined = [positions[n % CHANGES] - 1 for n in range(INBOXES)]
    starts = {bisect.bisect_right(positions, up_to) for up_to in examined}
    assert len(starts) == CHANGES, len(starts)  # 4,000 distinct first changes
    connection = cast(Any, SimpleNamespace(user_id=contributor, closing=False))
    topic = Topic(TopicKind.USER, contributor)
    entries: list[Entry] = [
        (connection, Subscription(f"u{n}", topic, 0, examined[n])) for n in range(INBOXES)
    ]
    return entries, base, positions


# Round 3 (Codex finding 1): 50,000 inboxes with 4,000 different positions and 4,000 changes.
# One scan of the changes for each inbox took 6 seconds with no await. The real 1-second bound
# must still end the examination on time and fail closed. Round 5 (Codex finding 3): this test
# makes no assertion on the phase in which the real timer expires.
async def test_bound_fires_on_time_with_many_inboxes_and_changes(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    entries, base, positions = await _many_inbox_entries(world)
    try:
        paced = PacedRun(app, base, monkeypatch)
        elapsed, result = await paced.run(entries)
    finally:
        await run(world.engine, "DELETE FROM outbox WHERE pos = ANY(:p)", p=positions)
    assert result is None  # the bound ended it: the tick does not confirm and fails closed
    # Round 6 (Codex finding 2): a database error ends the examination at once and also gives
    # None. So the cleanup must get exactly one pending examination from _bounded() and cancel it.
    # No check of the phase in which the timer expired.
    assert [pending for pending, _units, _in_step in paced.hand_offs] == [True], paced.hand_offs
    assert paced.handed_cancelled
    assert paced.timeouts == [BOUND_SECONDS]  # round 7 (F2): the wait gets exactly 1.0 seconds
    assert elapsed < BOUND_SECONDS + 0.5, elapsed


RELEASE_UNITS = 200_000  # paced units before the test ends the bound: deep in the change scan


# Round 5 (Codex finding 3), AC11: the hand-off with a deadline that the test controls. Real
# pacing runs first. After RELEASE_UNITS paced units, in more than 2 loop turns, the test ends
# the wait of _bounded(). The change scan runs about 8 million units, so the next yield of the
# examination is a Pacer step. No real timer decides the phase.
async def test_bound_hands_off_inside_a_pacer_step(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    entries, base, positions = await _many_inbox_entries(world)
    try:
        paced = PacedRun(app, base, monkeypatch, release_after=RELEASE_UNITS)
        _elapsed, result = await paced.run(entries)
    finally:
        await run(world.engine, "DELETE FROM outbox WHERE pos = ANY(:p)", p=positions)
    assert result is None  # the bound ended it: the tick does not confirm and fails closed
    # The bound ended the examination: _bounded() handed it to the cleanup once, while it was
    # pending and suspended in a Pacer step, and the cancel stopped it there. No unit ran after.
    done = sum(paced.per_turn.values())
    assert done >= RELEASE_UNITS and paced.hand_offs == [(True, done, True)], paced.hand_offs
    assert paced.handed_cancelled
    assert paced.timeouts == [BOUND_SECONDS]  # round 7 (F2): _bounded() passes exactly 1.0 seconds
    # Round 8 (B1): the release task finished and ended the one wait. The 30 s watchdog did not.
    assert paced.endings == ["released"], paced.endings
    assert paced.cancelled_in_step == 1, paced.cancelled_in_step
    # Paced units ran in at least 2 loop turns, so the per-turn bound checked more than one turn.
    assert sum(1 for units in paced.per_turn.values() if units) >= 2, paced.per_turn
    # Round 2 (Codex finding 3): the budget of spec 056 AC11 is pinned here, so a larger budget
    # in pm.live fails this test instead of raising its limit.
    assert YIELD_UNITS == SPEC_YIELD_UNITS
    # The loop gets a turn after at most one budget of each pacer. The decision runs two pacers
    # one after the other with no await between, so one turn holds at most two budgets.
    assert max(paced.per_turn.values()) <= 2 * SPEC_YIELD_UNITS + paced.largest_step, paced.per_turn


async def _add_changes(world: World) -> list[int]:
    """Insert the CHANGES access changes. Return their positions, from PostgreSQL."""
    async with world.engine.begin() as connection:
        statement = text(ADD_CHANGES + " RETURNING pos")
        rows = await connection.execute(statement, {"team": str(DATA), "count": CHANGES})
        return sorted(int(pos) for pos in rows.scalars())


class ChangesConnection:
    """Returns the access changes for _changes_after() and never yields."""

    def __init__(self, positions: list[int]) -> None:
        self.rows = [SimpleNamespace(pos=pos, payload={}) for pos in positions]

    async def execute(self, statement: Any) -> list[Any]:
        return self.rows


# Round 3 (Codex finding 2), AC11: the inbox scan of _refetches() yields after at most 20,000
# inboxes. The count does not come from Pacer.step: the scan calls bisect_right once for each
# inbox, and a ticker task numbers the loop turns. No database and no timer.
async def test_inbox_scan_yields_every_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    turns = [0]
    scanned: Counter[int] = Counter()  # the inboxes that each ticker turn scans

    class CountingBisect:
        def __getattr__(self, name: str) -> Any:
            return getattr(bisect, name)

        def bisect_right(self, positions: list[int], position: int) -> int:
            scanned[turns[0]] += 1
            return bisect.bisect_right(positions, position)

    async def decided(_connection: Any, _changes: Any, cases: list[Any]) -> list[bool]:
        return [False] * len(cases)

    monkeypatch.setattr(access_module, "bisect", CountingBisect())
    monkeypatch.setattr(access_module, "inboxes_affected", decided)
    positions = list(range(1, CHANGES + 1))
    connection = cast(AsyncConnection, ChangesConnection(positions))
    decision = access_module._Decision(connection, {}, positions[-1], 0)
    user = cast(Any, SimpleNamespace(user_id=uuid.uuid4(), closing=False))
    topic = Topic(TopicKind.USER, user.user_id)
    inboxes: list[tuple[Entry, Any]] = [
        ((user, Subscription(f"u{n}", topic, 0, n % CHANGES)), user) for n in range(INBOXES)
    ]
    stop = asyncio.Event()

    async def ticker() -> None:
        while not stop.is_set():
            turns[0] += 1
            await asyncio.sleep(0)

    running = asyncio.create_task(ticker())
    await decision._refetches(inboxes, access_module.Examination(0))
    stop.set()
    await running
    assert sum(scanned.values()) == INBOXES
    assert max(scanned.values()) <= SPEC_YIELD_UNITS, scanned
    assert len(scanned) >= INBOXES // SPEC_YIELD_UNITS, scanned  # the scan spans several turns


class EmptyResult(list[Any]):
    """No row, for both iteration and scalars()."""

    def scalars(self) -> list[Any]:
        return []


class EmptyStream:
    """The streamed result of EmptyConnection (packet 059): no part."""

    async def __aenter__(self) -> EmptyStream:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def partitions(self) -> AsyncIterator[list[Any]]:
        empty: list[list[Any]] = []
        for part in empty:
            yield part

    async def close(self) -> None:
        return None


class EmptyConnection:
    """Returns no row and never yields. Packet 059 streams the bulk reads, so stream() returns
    no part too."""

    async def execute(self, statement: Any) -> EmptyResult:
        return EmptyResult()

    def stream(self, statement: Any, execution_options: Any = None) -> EmptyStream:
        return EmptyStream()


SCAN_CASES = 5  # inbox cases of the change scan test
SCAN_CHANGES = 20_000  # changes after the first change of each case: 100,000 units in total


# Round 4 (Codex finding 2), AC11: the change scan of _starts() yields after at most 20,000
# changes. The count does not come from Pacer.step: the scan calls get() once on each change it
# reads, and a ticker task numbers the loop turns. No database and no timer. The 1.5-second
# integration test can end before the change scan on a slow runner, so this test covers it.
async def test_change_scan_yields_every_budget() -> None:
    turns = [0]
    read: Counter[int] = Counter()  # the changes that each ticker turn reads

    class CountedChange(dict[str, Any]):
        def get(self, key: str, default: Any = None) -> Any:
            read[turns[0]] += 1
            return super().get(key, default)

    changes = [CountedChange(kind="team.retired") for _ in range(SCAN_CHANGES)]
    cases = [
        (cast(Any, SimpleNamespace(user_id=uuid.uuid4(), role=None)), 0) for _ in range(SCAN_CASES)
    ]
    stop = asyncio.Event()

    async def ticker() -> None:
        while not stop.is_set():
            turns[0] += 1
            await asyncio.sleep(0)

    running = asyncio.create_task(ticker())
    connection = cast(AsyncConnection, EmptyConnection())
    await affected_module._starts(connection, cast(Any, changes), cases)
    stop.set()
    await running
    # Packet 158: one more paced pass over the changes finds the visibility changes
    assert sum(read.values()) == SCAN_CASES * SCAN_CHANGES + SCAN_CHANGES
    assert max(read.values()) <= SPEC_YIELD_UNITS, read
    assert len(read) >= SCAN_CASES * SCAN_CHANGES // SPEC_YIELD_UNITS, read


class RecordedWait:
    """Round 7 (F2): the `asyncio` of the access module. It records the timeout of each wait()
    (only _bounded() calls it there) and then waits as asyncio does. Every other name is the real
    one."""

    def __init__(self, timeouts: list[float | None]) -> None:
        self._timeouts = timeouts

    def __getattr__(self, name: str) -> Any:
        return getattr(asyncio, name)

    async def wait(self, tasks: set[Any], timeout: float | None = None) -> Any:
        self._timeouts.append(timeout)
        return await asyncio.wait(tasks, timeout=timeout)


class DueWait(RecordedWait):
    """Packet 111: a RecordedWait that also records the loop time at which the timer of each
    wait() is due, from the timer handle of asyncio itself."""

    def __init__(self, timeouts: list[float | None], due: list[float]) -> None:
        super().__init__(timeouts)
        self._due = due

    async def wait(self, tasks: set[Any], timeout: float | None = None) -> Any:
        self._timeouts.append(timeout)
        loop = asyncio.get_running_loop()
        real = loop.call_later

        def call_later(delay: float, callback: Any, *args: Any) -> asyncio.TimerHandle:
            vars(loop).pop("call_later")  # one call only: the timer of this wait()
            handle = real(delay, callback, *args)
            self._due.append(handle.when())
            return handle

        setattr(loop, "call_later", call_later)  # noqa: B010 (mypy refuses a method assignment)
        try:
            return await asyncio.wait(tasks, timeout=timeout)
        finally:
            vars(loop).pop("call_later", None)


class ReleasedWait(RecordedWait):
    """Round 5: its wait() ends when the test sets `release` or the awaited task ends, not at the
    timeout of _bounded(). After 30 seconds it ends anyway, so a broken run fails instead of
    hanging. Round 7: it records the timeout too. Round 8 (B1): it records what ended each wait:
    "released" (the release task finished), "task ended" or "watchdog" (the 30 seconds). Round 9:
    the watchdog is a separate task, and it wins when both end in the same loop turn."""

    def __init__(
        self, release: asyncio.Event, timeouts: list[float | None], endings: list[str]
    ) -> None:
        super().__init__(timeouts)
        self._release = release
        self._endings = endings

    async def wait(self, tasks: set[Any], timeout: float | None = None) -> Any:
        self._timeouts.append(timeout)
        released = asyncio.ensure_future(self._release.wait())
        # Round 9 (B1): the watchdog is its own task, so the test sees it fire even when the
        # release finishes in the same loop turn. A fired watchdog always counts as "watchdog".
        watchdog = asyncio.ensure_future(asyncio.sleep(30.0))
        try:
            done, pending = await asyncio.wait(
                {*tasks, released, watchdog}, return_when=asyncio.FIRST_COMPLETED
            )
        finally:
            released.cancel()
            watchdog.cancel()
        if watchdog in done:
            self._endings.append("watchdog")
        elif released in done:
            self._endings.append("released")
        else:
            self._endings.append("task ended")
        own = {released, watchdog}
        return done - own, pending - own


class PacedRun:
    """Packet 058: one examination under the 1-second bound. It counts the work units of every
    Pacer step in each turn that the event loop gives a ticker task, and each hand-off of
    _bounded() to the cleanup."""

    def __init__(
        self,
        app: FastAPI,
        cursor: int,
        monkeypatch: pytest.MonkeyPatch,
        release_after: int | None = None,
    ) -> None:
        self.turns = 0
        self.per_turn: Counter[int] = Counter()
        self.largest_step = 0
        # At each hand-off: was the task pending, the units done, and was it suspended in a step
        self.hand_offs: list[tuple[bool, int, bool]] = []
        self.in_step = False  # the examination is suspended inside the real Pacer.step
        self.cancelled_in_step = 0  # CancelledError raised inside the real Pacer.step
        self.handed_cancelled = False
        self._cleanup = Cleanup()
        registry = SimpleNamespace(
            topics=SimpleNamespace(on_subscribed=None),
            engine=app.state.live_check_engine,
            position=lambda: cursor,
            cleanup=self._cleanup,
        )
        self._watcher = AccessWatcher(cast(LiveRegistry, registry), app.state.live_check_engine)
        self._handed: list[asyncio.Task[Any]] = []
        real_step = Pacer.step

        async def step(pacer: Pacer, units: int = 1) -> None:
            self.per_turn[self.turns] += units
            self.largest_step = max(self.largest_step, units)
            if release_after is not None and sum(self.per_turn.values()) >= release_after:
                release.set()  # round 5: the test, not a timer, ends the bound
            self.in_step = True
            try:
                await real_step(pacer, units)
            except asyncio.CancelledError:
                self.cancelled_in_step += 1
                raise
            finally:
                self.in_step = False

        def adopt(task: asyncio.Task[Any]) -> None:
            self.hand_offs.append((not task.done(), sum(self.per_turn.values()), self.in_step))
            self._handed.append(task)
            Cleanup.adopt(self._cleanup, task)

        release = asyncio.Event()
        self.timeouts: list[float | None] = []  # round 7: the timeout of each wait of _bounded()
        if release_after is not None:
            self.endings: list[str] = []  # round 8: what ended each wait of _bounded()
            waits = ReleasedWait(release, self.timeouts, self.endings)
            monkeypatch.setattr(access_module, "asyncio", waits)
        else:
            monkeypatch.setattr(access_module, "asyncio", RecordedWait(self.timeouts))
        monkeypatch.setattr(Pacer, "step", step)
        monkeypatch.setattr(self._cleanup, "adopt", adopt)

    async def run(self, entries: list[Entry]) -> tuple[float, Any]:
        """Return the time to the end of _bounded() and its result."""
        stop = asyncio.Event()

        async def ticker() -> None:
            while not stop.is_set():
                self.turns += 1
                await asyncio.sleep(0)

        sampler = asyncio.create_task(ticker())
        started = time.monotonic()
        result = await self._watcher._bounded(self._watcher._examine(entries, 0), BOUND_SECONDS)
        elapsed = time.monotonic() - started
        stop.set()
        await sampler
        await self._cleanup.drain(10.0)
        self.handed_cancelled = len(self._handed) == 1 and self._handed[0].cancelled()
        return elapsed, result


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
