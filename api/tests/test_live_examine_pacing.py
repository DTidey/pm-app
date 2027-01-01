"""The pacing of the examination loops -- packet 062, AC1 to AC4, AC7 and AC8.

Packet 058 found a gap of 0.32 seconds in `_Decision.examine()` with 50,000 subscriptions: the
loops over every subscription in `examine()` and `permitted_many()` had no await. Each of them now
takes a step of one shared `Pacer`. The tests count the items that these loops take from counting
lists in each loop turn, not the `Pacer` steps, so a loop without a step fails them. No wall-clock
limit.
"""

from __future__ import annotations

import asyncio
import contextlib
import sys
import uuid
from collections import Counter
from collections.abc import AsyncIterator, Iterable, Iterator, Mapping
from types import SimpleNamespace
from typing import Any, cast

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import World, run, value
from admin_support import PLATFORM
from inbox_support import add_notification
from pm.auth.models import Role
from pm.db.engine import read_snapshot
from pm.live import access as access_module
from pm.live import affected as affected_module
from pm.live import set_checks as set_checks_module
from pm.live.access import Entry, Examination, _Decision
from pm.live.checks import SCOPE_BATCH, Check, Scope, permitted
from pm.live.models import outbox
from pm.live.set_checks import PARAM_BATCH, YIELD_UNITS, Pacer, bind_count, permitted_many
from pm.live.topics import Subscription, Topic, TopicKind
from pm.policy.actor import Actor
from pm.policy.snapshot import actors_snapshot
from subscription_support import INTRANET, PRIVATE
from task_support import insert_task

SPEC_YIELD_UNITS = 20_000  # spec 056 AC11 and spec 062 AC1: the budget of one loop turn
INBOXES = 40_000  # readable inboxes of the contributor
CLOSINGS = 5_000  # Private budget boards of the contributor: each one closes
KEPT = 5_000  # Private budget boards of the owner: each one stays open
SUBSCRIPTIONS = INBOXES + CLOSINGS + KEPT  # 50,000, as in the measurement of packet 058
# Pairs, groups, old scopes, results and the sort into closures and inboxes: one item for each
# subscription. Round 2: the drain input of each closure, and two loops over each inbox. Round 3:
# the access change affects every inbox, so the refetch loop reads one result for each inbox
PACED_ITEMS = 5 * SUBSCRIPTIONS + CLOSINGS + 3 * INBOXES
# Round 3: a role change of the contributor. Before it, the contributor had no profile, so the
# inbox read nothing. Now it reads its notification of an Intranet refresh task: every inbox changes
ROLE_CHANGE = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " VALUES (gen_random_uuid(), nextval('outbox_pos'), 'access.changed',"
    " jsonb_build_object('kind', 'user.role_changed', 'user_id', CAST(:user AS text),"
    " 'from_role', NULL, 'to_role', 'contributor')) RETURNING pos"
)
OLD_SCOPES = 25_000  # round 2: distinct old scopes of one actor, more than one budget


@pytest.fixture
async def one_connection(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """A runtime engine with one pooled connection: the next checkout reuses the examined one."""
    engine = create_async_engine(identity_urls[1], pool_size=1, max_overflow=0)
    yield engine
    await engine.dispose()


class Turns:
    """A ticker task numbers the loop turns. `counts` holds the items taken in each turn, and
    `reads` the subscriptions read from counting entries (round 3). Both count only while the
    ticker runs, so the reads of the test after the examination do not count."""

    def __init__(self) -> None:
        self.turn = 0
        self.active = False
        self.counts: Counter[int] = Counter()
        self.reads: Counter[int] = Counter()
        self._stop = asyncio.Event()
        self._task: asyncio.Task[None] | None = None

    async def _tick(self) -> None:
        while not self._stop.is_set():
            self.turn += 1
            await asyncio.sleep(0)

    def start(self) -> None:
        self.active = True
        self._task = asyncio.create_task(self._tick())

    async def stop(self) -> None:
        self.active = False
        self._stop.set()
        assert self._task is not None
        await self._task

    def count(self) -> None:
        if self.active:
            self.counts[self.turn] += 1


class Counting[T](list[T]):
    """A list that counts each item that a loop takes from it, in the loop turn of the take."""

    def __init__(self, items: Iterable[T], turns: Turns) -> None:
        super().__init__(items)
        self._turns = turns

    def __iter__(self) -> Iterator[T]:
        for item in super().__iter__():
            self._turns.count()
            yield item


class Reads(list[bool]):
    """Round 3: the results of `inboxes_affected()`. Each index read counts: the refetch loop of
    `_refetches()` reads one result for each pending inbox."""

    def __init__(self, items: Iterable[bool], turns: Turns) -> None:
        super().__init__(items)
        self._turns = turns

    def __getitem__(self, index: Any) -> Any:
        self._turns.count()
        return super().__getitem__(index)


class CountingEntry(tuple[Any, ...]):
    """Round 3: an entry that counts each read of its subscription (`entry[1]`) in `reads`. A
    pass over the closing entries that builds the drain input then shows in the turn counts."""

    turns: Turns

    def __new__(cls, connection: Any, subscription: Subscription, turns: Turns) -> CountingEntry:
        entry = super().__new__(cls, (connection, subscription))
        entry.turns = turns
        return entry

    def __getitem__(self, index: Any) -> Any:
        if index == 1 and self.turns.active:
            self.turns.reads[self.turns.turn] += 1
        return super().__getitem__(index)


def count_decision_inputs(monkeypatch: pytest.MonkeyPatch, turns: Turns) -> None:
    """The pairs that `examine()` passes and the results that it gets back count their items.
    Round 2: so do the drain input of `_frame_rows()` and the inboxes of `_refetches()`."""
    real = set_checks_module.permitted_many  # the function that access.py imports
    real_frames = _Decision._frame_rows
    real_refetches = _Decision._refetches

    async def counted(connection: AsyncConnection, pairs: Any, *args: Any, **kwargs: Any) -> Any:
        allowed = await real(connection, Counting(pairs, turns), *args, **kwargs)
        return Counting(allowed, turns)

    async def frames(decision: _Decision, subscriptions: Any, *args: Any) -> Any:
        return await real_frames(decision, Counting(subscriptions, turns), *args)

    async def refetches(decision: _Decision, inboxes: Any, *args: Any) -> Any:
        return await real_refetches(decision, Counting(inboxes, turns), *args)

    real_affected = affected_module.inboxes_affected  # the function that access.py imports

    async def affected(connection: AsyncConnection, *args: Any) -> Any:
        return Reads(await real_affected(connection, *args), turns)

    monkeypatch.setattr(access_module, "inboxes_affected", affected)
    monkeypatch.setattr(access_module, "permitted_many", counted)
    monkeypatch.setattr(_Decision, "_frame_rows", frames)
    monkeypatch.setattr(_Decision, "_refetches", refetches)


def _entries(
    user_id: uuid.UUID,
    topic: Topic,
    count: int,
    prefix: str,
    cutoff: int,
    turns: Turns | None = None,
) -> list[Entry]:
    """The entries of one user. With `turns`, counting entries (round 3)."""
    connection = cast(Any, SimpleNamespace(user_id=user_id, closing=False))
    subscriptions = (Subscription(f"{prefix}{n}", topic, 0, cutoff) for n in range(count))
    if turns is None:
        return [(connection, subscription) for subscription in subscriptions]
    entries = [CountingEntry(connection, subscription, turns) for subscription in subscriptions]
    return cast(list[Entry], entries)


def subscriptions(world: World, cutoff: int) -> dict[uuid.UUID, list[Entry]]:
    """50,000 subscriptions of two users: 40,000 inboxes and 5,000 boards that close for the
    contributor, and 5,000 boards that stay open for the owner of Private budget."""
    contributor, owner = world.users["contributor"], world.users["owner"]
    board = Topic(TopicKind.PROJECT_BOARD, PRIVATE)
    inbox = _entries(contributor, Topic(TopicKind.USER, contributor), INBOXES, "u", cutoff)
    return {
        contributor: inbox + _entries(contributor, board, CLOSINGS, "c", cutoff),
        owner: _entries(owner, board, KEPT, "k", cutoff),
    }


async def examine(
    engine: AsyncEngine,
    by_user: Mapping[uuid.UUID, list[Entry]],
    cutoff: int,
    pids: list[int] | None = None,
) -> Examination:
    """`AccessWatcher._examine()` with the given entry lists, and the hub at `cutoff`. `pids`
    gets the backend PID of the snapshot connection."""
    result = Examination(0)
    async with actors_snapshot(engine, list(by_user)) as (connection, actors):
        if pids is not None:
            pids.append(int(await connection.scalar(text("SELECT pg_backend_pid()")) or 0))
        await _Decision(connection, actors, cutoff, cutoff).examine(by_user, result)
    return result


async def examine_counted(
    engine: AsyncEngine, plain: dict[uuid.UUID, list[Entry]], cutoff: int, turns: Turns
) -> Examination:
    """`examine()` with counting entry lists, while the ticker numbers the loop turns."""
    by_user = {user: Counting(entries, turns) for user, entries in plain.items()}
    turns.start()
    try:
        return await examine(engine, by_user, cutoff)
    finally:
        await turns.stop()


def assert_paced(turns: Turns, items: int) -> None:
    """At least `items` items, and at most one budget of them in each loop turn."""
    taken = sum(turns.counts.values())
    assert taken >= items, taken
    # The budget of spec 056 AC11 is pinned here, so a larger budget fails this test
    assert YIELD_UNITS == SPEC_YIELD_UNITS
    assert max(turns.counts.values()) <= SPEC_YIELD_UNITS, sorted(turns.counts.values())[-5:]
    assert len(turns.counts) >= taken // SPEC_YIELD_UNITS, len(turns.counts)


async def _cutoff(world: World) -> int:
    return int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))


@pytest.fixture
async def inbox_change(world: World) -> AsyncIterator[int]:
    """Round 3: the cutoff of the inboxes, and one access change after it that affects the inbox
    of the contributor. The change is deleted after the test."""
    contributor, owner = world.users["contributor"], world.users["owner"]
    task_id = await insert_task(world.engine, PLATFORM, INTRANET, created_by=owner)
    await add_notification(
        world.engine, recipient=contributor, task_id=task_id, actor=owner, project=INTRANET
    )
    cutoff = await _cutoff(world)
    async with world.engine.begin() as connection:
        position = (await connection.execute(text(ROLE_CHANGE), {"user": str(contributor)})).one()
    try:
        yield cutoff
    finally:
        await run(world.engine, "DELETE FROM outbox WHERE pos = :p", p=position.pos)


# AC1 and AC2: 50,000 subscriptions. Each loop turn holds at most 20,000 items of the five paced
# loops, and the results stay as before
async def test_examine_yields_every_budget(
    world: World, one_connection: AsyncEngine, monkeypatch: pytest.MonkeyPatch, inbox_change: int
) -> None:
    cutoff = inbox_change
    turns = Turns()
    plain = subscriptions(world, cutoff)
    contributor = world.users["contributor"]
    closing = [entry for entry in plain[contributor] if entry[1].topic.kind is not TopicKind.USER]
    inboxes = [entry for entry in plain[contributor] if entry[1].topic.kind is TopicKind.USER]
    count_decision_inputs(monkeypatch, turns)
    result = await examine_counted(one_connection, plain, cutoff, turns)
    assert [id(entry[1]) for entry in result.closures] == [id(entry[1]) for entry in closing]
    assert set(result.drains) == {id(entry[1]) for entry in closing}
    # Round 3: the role change after the cutoff affects every inbox, in the order of the entries
    assert [id(entry[1]) for entry in result.refetches] == [id(entry[1]) for entry in inboxes]
    assert len(result.seen) == INBOXES
    assert result.ended_users == set()
    assert_paced(turns, PACED_ITEMS)


# Round 2 (Codex finding 1), AC1: all 50,000 subscriptions close. The drain input and the drain
# map of each closure come from paced loops, so each loop turn still holds at most one budget
async def test_examine_yields_every_budget_when_all_close(
    world: World, one_connection: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    cutoff = await _cutoff(world)
    turns = Turns()
    contributor = world.users["contributor"]
    board = Topic(TopicKind.PROJECT_BOARD, PRIVATE)
    plain = {contributor: _entries(contributor, board, SUBSCRIPTIONS, "c", cutoff, turns)}
    count_decision_inputs(monkeypatch, turns)
    result = await examine_counted(one_connection, plain, cutoff, turns)
    assert [id(entry[1]) for entry in result.closures] == [id(e[1]) for e in plain[contributor]]
    assert result.drains == {id(entry[1]): [] for entry in plain[contributor]}  # no frame event
    assert result.refetches == [] and result.seen == []
    assert_paced(turns, 6 * SUBSCRIPTIONS)  # the five loops and the drain map
    # Round 3: the pair loop and the sort loop each read the subscription of each entry once. The
    # sort loop gives it to the drain input. A separate pass for the drain input shows here
    assert sum(turns.reads.values()) == 2 * SUBSCRIPTIONS, sum(turns.reads.values())
    assert max(turns.reads.values()) <= SPEC_YIELD_UNITS, sorted(turns.reads.values())[-5:]


# Units at which the stalling pacer stops, and the function that runs that step. The five loops
# run 50,000 units each, in this order. Round 2: then 5,000 drain inputs, and two loops over the
# 40,000 inboxes
# Round 3: with the access change, the refetch loop of the 40,000 affected inboxes comes last. The
# second value says whether inboxes_affected() ran before the step
STALLS = [
    # Packet 165: the pairs moved from examine() into _checks(), with the same steps
    (25_000, ("_checks", False)),  # the pairs of each subscription
    (75_000, ("permitted_many", False)),  # the task and board IDs of each actor
    (125_000, ("_readable_old_scopes", False)),  # the old scopes
    # Packet 110: the CF-10 part of each pair. The later steps move by one pass over the pairs
    (175_000, ("_changes", False)),
    (225_000, ("permitted_many", False)),  # the result of each pair
    (275_000, ("examine", False)),  # the sort into closures and inboxes
    (302_500, ("_frame_rows", False)),  # the drain input of each closure
    (325_000, ("_refetches", False)),  # the lowest examined position of the inboxes
    (365_000, ("_refetches", False)),  # the first change of each inbox
    (405_000, ("_refetches", True)),  # round 3: the refetch list of the affected inboxes
]


def stall_in_the_pacer(
    monkeypatch: pytest.MonkeyPatch, at: int
) -> tuple[asyncio.Event, list[tuple[str, bool]]]:
    """The pacer of `examine()` waits for ever at unit `at`. Return the event that tells the test
    that the examination is there, the name of the function that took that step, and whether
    `inboxes_affected()` ran before it (round 3)."""
    reached = asyncio.Event()
    where: list[tuple[str, bool]] = []
    decided: list[bool] = []
    real_affected = affected_module.inboxes_affected  # the function that access.py imports

    async def affected(connection: AsyncConnection, *args: Any) -> Any:
        decided.append(True)
        return await real_affected(connection, *args)

    class StallingPacer(Pacer):
        units = 0

        async def step(self, units: int = 1) -> None:
            StallingPacer.units += units
            if StallingPacer.units == at:
                where.append((sys._getframe(1).f_code.co_name, bool(decided)))
                reached.set()
                await asyncio.Event().wait()
            await super().step(units)

    monkeypatch.setattr(access_module, "Pacer", StallingPacer)
    monkeypatch.setattr(access_module, "inboxes_affected", affected)
    return reached, where


# AC3: a cancel in each new pacer step leaves nothing open. The snapshot ends, no transaction stays
# open, and the one pooled connection runs the next query
@pytest.mark.parametrize(("at", "function"), STALLS)
async def test_cancel_in_a_new_pacer_step_leaves_nothing_open(
    world: World,
    one_connection: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    inbox_change: int,
    at: int,
    function: tuple[str, bool],
) -> None:
    cutoff = inbox_change
    reached, where = stall_in_the_pacer(monkeypatch, at)
    pids: list[int] = []
    running = asyncio.create_task(
        examine(one_connection, subscriptions(world, cutoff), cutoff, pids)
    )
    try:
        await asyncio.wait_for(reached.wait(), 60)
        assert where == [function]
    finally:
        # Round 3: a failed assertion cannot leave the snapshot open
        running.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await running
    assert running.cancelled()
    assert one_connection.pool.checkedout() == 0  # type: ignore[attr-defined]
    # Round 2: before the next checkout, another connection finds the examined backend out of
    # its transaction. The next checkout then runs on that same backend
    state = "SELECT state FROM pg_stat_activity WHERE pid = :pid"
    assert await value(world.engine, state, pid=pids[0]) == "idle"
    async with asyncio.timeout(10), one_connection.connect() as connection:
        assert await connection.scalar(text("SELECT pg_backend_pid()")) == pids[0]
        assert await connection.scalar(select(func.count()).select_from(outbox)) is not None
        idle = "SELECT count(*) FROM pg_stat_activity WHERE state LIKE 'idle in transaction%'"
        assert await connection.scalar(text(idle)) == 0


class NoRows:
    """A connection that returns no row and never yields. With no actor, no statement runs."""

    async def execute(self, statement: Any) -> list[Any]:
        raise AssertionError("no statement expected")


# AC4: permitted_many() paces with the Pacer of the caller. One unit short of its budget, the
# Pacer yields during the first pair. No statement runs, so only the Pacer can give the turn
async def test_permitted_many_uses_the_caller_pacer() -> None:
    turns = Turns()
    pacer = Pacer()
    await pacer.step(YIELD_UNITS - 1)
    turns.start()
    await asyncio.sleep(0)
    before = turns.turn
    found = await permitted_many(cast(AsyncConnection, NoRows()), [(None, None)], pacer)
    after = turns.turn
    await turns.stop()
    assert found == [True]
    assert after > before


# AC4 adversarial: pairs that the grouping loop skips (no actor, a disabled actor, no check) still
# take their steps. Without a Pacer of the caller, permitted_many() makes its own
async def test_skipped_pairs_are_paced() -> None:
    turns = Turns()
    disabled = Actor(uuid.uuid4(), Role.CONTRIBUTOR, False, frozenset(), 0)
    check = Check(board=uuid.uuid4())
    kinds: list[tuple[Actor | None, Check | None]] = [(None, check), (disabled, check)]
    pairs = Counting((kinds[n % 2] for n in range(3 * SPEC_YIELD_UNITS)), turns)
    turns.start()
    found = await permitted_many(cast(AsyncConnection, NoRows()), pairs)
    await turns.stop()
    assert found == [False] * len(pairs)
    assert max(turns.counts.values()) <= SPEC_YIELD_UNITS, sorted(turns.counts.values())[-5:]
    assert len(turns.counts) >= sum(turns.counts.values()) // SPEC_YIELD_UNITS


def record_scope_reads(
    monkeypatch: pytest.MonkeyPatch, turns: Turns
) -> tuple[list[tuple[Actor, Scope]], list[tuple[int, int]]]:
    """Round 2: record the arguments of `scopes_readable()` in their order, and the size and
    bind parameters of each of its parts. The sorted old scopes count their items."""
    arguments: list[tuple[Actor, Scope]] = []
    parts: list[tuple[int, int]] = []
    real_read = set_checks_module.scopes_readable
    real_batched = set_checks_module.batched

    async def read(connection: AsyncConnection, items: Any) -> Any:
        arguments.extend(items)
        return await real_read(connection, items)

    async def batched(items: Any, limit: int) -> AsyncIterator[Any]:
        async for part in real_batched(items, limit):
            if limit == SCOPE_BATCH:
                parts.append((len(part), sum(bind_count(item) for item in part)))
            yield part

    def counted_sort(items: Any, **kwargs: Any) -> list[Any]:
        return Counting(sorted(items, **kwargs), turns)

    monkeypatch.setattr(set_checks_module, "scopes_readable", read)
    monkeypatch.setattr(set_checks_module, "batched", batched)
    monkeypatch.setattr(set_checks_module, "sorted", counted_sort, raising=False)
    return arguments, parts


# Round 2 (Codex finding 2), AC2 and AC4: 25,000 distinct old scopes of tasks that the actor
# cannot read now. The old-scope loop, the argument build and the result loop run at scale. Each
# loop turn holds at most one budget. The results equal permitted() for the actor, and the scope
# reads keep their order, their parts of 100 and their bind limit
async def test_old_scopes_are_paced(
    world: World, one_connection: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    actor = await world.actor("contributor")
    projects = [INTRANET, PRIVATE, None]  # readable, not readable, no project and no member team
    checks = [
        Check(task=uuid.uuid4(), old_scope=Scope(projects[n % 3], uuid.uuid4()))
        for n in range(OLD_SCOPES)
    ]
    turns = Turns()
    arguments, parts = record_scope_reads(monkeypatch, turns)
    pairs = Counting([(actor, check) for check in checks], turns)
    async with read_snapshot(one_connection) as connection:
        turns.start()
        try:
            found = await permitted_many(connection, pairs)
        finally:
            await turns.stop()
        monkeypatch.undo()
        expected = await permitted(connection, actor, checks)
    assert found == expected
    assert found == [check.old_scope.project_id == INTRANET for check in checks if check.old_scope]
    scopes = sorted(
        (check.old_scope for check in checks if check.old_scope),
        key=lambda scope: (str(scope.project_id), str(scope.team_id)),
    )
    assert arguments == [(actor, scope) for scope in scopes]  # the order of the scope reads
    assert [size for size, _binds in parts] == [SCOPE_BATCH] * (OLD_SCOPES // SCOPE_BATCH)
    assert max(binds for _size, binds in parts) <= PARAM_BATCH
    # Three loops over the pairs and two over the sorted old scopes
    assert_paced(turns, 3 * OLD_SCOPES + 2 * OLD_SCOPES)


# Round 4, AC10: the step of the actor map in _readable_old_scopes(). The Pacer is two units short
# of its budget. The one pair has no old scope and takes one unit, so the actor map takes the last
# unit and must yield. No argument and no scope result follow, and no statement runs
async def test_actor_map_step_yields() -> None:
    actor = Actor(uuid.uuid4(), Role.CONTRIBUTOR, True, frozenset(), 0)
    pairs: list[tuple[Actor | None, Check | None]] = [(actor, Check(board=uuid.uuid4()))]
    turns = Turns()
    pacer = Pacer()
    await pacer.step(YIELD_UNITS - 2)
    turns.start()
    await asyncio.sleep(0)
    before = turns.turn
    found = await set_checks_module._readable_old_scopes(
        cast(AsyncConnection, NoRows()), pairs, {actor: 0}, {}, pacer
    )
    after = turns.turn
    await turns.stop()
    assert found == {}
    assert after > before
