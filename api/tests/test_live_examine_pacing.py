"""The pacing of the examination loops -- packet 062, AC1 to AC4.

Packet 058 found a gap of 0.32 seconds in `_Decision.examine()` with 50,000 subscriptions: the
loops over every subscription in `examine()` and `permitted_many()` had no await. Each of them now
takes a step of one shared `Pacer`. The tests count the items that these loops take from counting
lists in each loop turn, not the `Pacer` steps, so a loop without a step fails them. No wall-clock
limit.
"""

from __future__ import annotations

import asyncio
import sys
import uuid
from collections import Counter
from collections.abc import AsyncIterator, Iterable, Iterator, Mapping
from types import SimpleNamespace
from typing import Any, cast

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import World, value
from pm.auth.models import Role
from pm.live import access as access_module
from pm.live import set_checks as set_checks_module
from pm.live.access import Entry, Examination, _Decision
from pm.live.checks import Check
from pm.live.models import outbox
from pm.live.set_checks import YIELD_UNITS, Pacer, permitted_many
from pm.live.topics import Subscription, Topic, TopicKind
from pm.policy.actor import Actor
from pm.policy.snapshot import actors_snapshot
from subscription_support import PRIVATE

SPEC_YIELD_UNITS = 20_000  # spec 056 AC11 and spec 062 AC1: the budget of one loop turn
INBOXES = 40_000  # readable inboxes of the contributor
CLOSINGS = 5_000  # Private budget boards of the contributor: each one closes
KEPT = 5_000  # Private budget boards of the owner: each one stays open
SUBSCRIPTIONS = INBOXES + CLOSINGS + KEPT  # 50,000, as in the measurement of packet 058
PACED_LOOPS = 5  # pairs, groups, old scopes, results and the sort into closures and inboxes


@pytest.fixture
async def one_connection(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """A runtime engine with one pooled connection: the next checkout reuses the examined one."""
    engine = create_async_engine(identity_urls[1], pool_size=1, max_overflow=0)
    yield engine
    await engine.dispose()


class Turns:
    """A ticker task numbers the loop turns. `counts` holds the items taken in each turn."""

    def __init__(self) -> None:
        self.turn = 0
        self.counts: Counter[int] = Counter()
        self._stop = asyncio.Event()
        self._task: asyncio.Task[None] | None = None

    async def _tick(self) -> None:
        while not self._stop.is_set():
            self.turn += 1
            await asyncio.sleep(0)

    def start(self) -> None:
        self._task = asyncio.create_task(self._tick())

    async def stop(self) -> None:
        self._stop.set()
        assert self._task is not None
        await self._task


class Counting[T](list[T]):
    """A list that counts each item that a loop takes from it, in the loop turn of the take."""

    def __init__(self, items: Iterable[T], turns: Turns) -> None:
        super().__init__(items)
        self._turns = turns

    def __iter__(self) -> Iterator[T]:
        for item in super().__iter__():
            self._turns.counts[self._turns.turn] += 1
            yield item


def count_permitted_many(monkeypatch: pytest.MonkeyPatch, turns: Turns) -> None:
    """The pairs that `examine()` passes and the results that it gets back count their items."""
    real = set_checks_module.permitted_many  # the function that access.py imports

    async def counted(connection: AsyncConnection, pairs: Any, *args: Any, **kwargs: Any) -> Any:
        allowed = await real(connection, Counting(pairs, turns), *args, **kwargs)
        return Counting(allowed, turns)

    monkeypatch.setattr(access_module, "permitted_many", counted)


def _entries(user_id: uuid.UUID, topic: Topic, count: int, prefix: str, cutoff: int) -> list[Entry]:
    connection = cast(Any, SimpleNamespace(user_id=user_id, closing=False))
    return [(connection, Subscription(f"{prefix}{n}", topic, 0, cutoff)) for n in range(count)]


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
    engine: AsyncEngine, by_user: Mapping[uuid.UUID, list[Entry]], cutoff: int
) -> Examination:
    """`AccessWatcher._examine()` with the given entry lists, and the hub at `cutoff`."""
    result = Examination(0)
    async with actors_snapshot(engine, list(by_user)) as (connection, actors):
        await _Decision(connection, actors, cutoff, cutoff).examine(by_user, result)
    return result


async def _cutoff(world: World) -> int:
    return int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))


# AC1 and AC2: 50,000 subscriptions. Each loop turn holds at most 20,000 items of the five paced
# loops, and the results stay as before
async def test_examine_yields_every_budget(
    world: World, one_connection: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    cutoff = await _cutoff(world)
    turns = Turns()
    plain = subscriptions(world, cutoff)
    contributor = world.users["contributor"]
    closing = [entry for entry in plain[contributor] if entry[1].topic.kind is not TopicKind.USER]
    by_user = {user: Counting(entries, turns) for user, entries in plain.items()}
    count_permitted_many(monkeypatch, turns)
    turns.start()
    try:
        result = await examine(one_connection, by_user, cutoff)
    finally:
        await turns.stop()
    assert [id(entry[1]) for entry in result.closures] == [id(entry[1]) for entry in closing]
    assert result.refetches == []  # no access change after the cutoff
    assert len(result.seen) == INBOXES
    assert result.ended_users == set()
    taken = sum(turns.counts.values())
    assert taken >= PACED_LOOPS * SUBSCRIPTIONS, taken
    # The budget of spec 056 AC11 is pinned here, so a larger budget fails this test
    assert YIELD_UNITS == SPEC_YIELD_UNITS
    assert max(turns.counts.values()) <= SPEC_YIELD_UNITS, sorted(turns.counts.values())[-5:]
    assert len(turns.counts) >= taken // SPEC_YIELD_UNITS, len(turns.counts)


# Units at which the stalling pacer stops, and the function that runs that step. The five loops
# run 50,000 units each, in this order
STALLS = [
    (25_000, "examine"),  # the pairs of each subscription
    (75_000, "permitted_many"),  # the task and board IDs of each actor
    (125_000, "_readable_old_scopes"),  # the old scopes
    (175_000, "permitted_many"),  # the result of each pair
    (225_000, "examine"),  # the sort into closures and inboxes
]


def stall_in_the_pacer(monkeypatch: pytest.MonkeyPatch, at: int) -> tuple[asyncio.Event, list[str]]:
    """The pacer of `examine()` waits for ever at unit `at`. Return the event that tells the test
    that the examination is there, and the name of the function that took that step."""
    reached = asyncio.Event()
    where: list[str] = []

    class StallingPacer(Pacer):
        units = 0

        async def step(self, units: int = 1) -> None:
            StallingPacer.units += units
            if StallingPacer.units == at:
                where.append(sys._getframe(1).f_code.co_name)
                reached.set()
                await asyncio.Event().wait()
            await super().step(units)

    monkeypatch.setattr(access_module, "Pacer", StallingPacer)
    return reached, where


# AC3: a cancel in each new pacer step leaves nothing open. The snapshot ends, no transaction stays
# open, and the one pooled connection runs the next query
@pytest.mark.parametrize(("at", "function"), STALLS)
async def test_cancel_in_a_new_pacer_step_leaves_nothing_open(
    world: World,
    one_connection: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    at: int,
    function: str,
) -> None:
    cutoff = await _cutoff(world)
    reached, where = stall_in_the_pacer(monkeypatch, at)
    running = asyncio.create_task(examine(one_connection, subscriptions(world, cutoff), cutoff))
    await asyncio.wait_for(reached.wait(), 60)
    assert where == [function]
    running.cancel()
    with pytest.raises(asyncio.CancelledError):
        await running
    assert one_connection.pool.checkedout() == 0  # type: ignore[attr-defined]
    async with asyncio.timeout(10), one_connection.connect() as connection:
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
