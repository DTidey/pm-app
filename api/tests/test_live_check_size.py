"""The size, hash and equality of a CF-10 check in the live queue -- packet 116 AC1 and AC2.

A CF-10 check names up to 50,000 task IDs (spec 065 section g). Packet 112 measured 5.8 MB for
one retained check as a tuple of `uuid.UUID`, while the queue counted 64 bytes. The check now
holds the IDs as 16 bytes each (`TaskIds`) and the queue counts them. A digest stands for the IDs
in hash and equality. No database.
"""

from __future__ import annotations

import asyncio
import gc
import timeit
import tracemalloc
import uuid
from collections.abc import Callable

import pytest

from pm.live.checks import Check, Scope, TaskIds, topic_check, unpacked
from pm.live.outqueue import (
    CHECK_BYTES,
    HARD_BYTES,
    HARD_FRAMES,
    RESERVE_BYTES,
    RESERVE_FRAMES,
    Binding,
    OutQueue,
    Queued,
    check_bytes,
)
from pm.live.topics import Subscription, Topic, TopicKind

MAX_IDS = 50_000  # the largest group of one CF-10 frame (spec 065 section g)
SCOPE = Scope(uuid.uuid7(), uuid.uuid7())


def _ids(count: int) -> list[uuid.UUID]:
    return [uuid.uuid4() for _ in range(count)]


def _check(ids: list[uuid.UUID], board: uuid.UUID | None = None) -> Check:
    return Check(board=board or SCOPE.project_id, changed=TaskIds.of(ids), change_scope=SCOPE)


def _subscription(sub: str, kind: TopicKind = TopicKind.PROJECT_BOARD) -> Subscription:
    return Subscription(sub, Topic(kind, uuid.uuid7()), 1)


def _event(subscription: Subscription, text: str, check: Check) -> Queued:
    return Queued(text, len(text), Binding.EVENT, subscription, [check])


# AC2: two checks with the same IDs in the same order are equal and one dictionary key. Other IDs,
# another order or another scope give another check
def test_equal_ids_give_one_key() -> None:
    ids = _ids(1_000)
    first, second = _check(ids), _check([uuid.UUID(bytes=item.bytes) for item in ids])
    assert first is not second and first == second and hash(first) == hash(second)
    assert len({first: 1, second: 2}) == 1
    assert first != _check([*ids[:-1], uuid.uuid4()])
    assert first != _check(list(reversed(ids)))  # the order counts, as for the old tuple
    assert first != Check(board=SCOPE.project_id, changed=TaskIds.of(ids))
    assert list(first.changed) == ids and len(first.changed) == 1_000


# AC2 adversarial: no IDs is the default, and it equals an empty list of IDs. A check without
# CF-10 IDs keeps its old equality
def test_no_ids_is_the_default() -> None:
    assert TaskIds.of([]) == TaskIds() and not TaskIds()
    assert Check(task=SCOPE.team_id) == Check(task=SCOPE.team_id, changed=TaskIds.of([]))


# AC2 adversarial: bytes that are not whole IDs are refused
def test_partial_id_refused() -> None:
    with pytest.raises(ValueError, match="16 bytes"):
        TaskIds(b"\x00" * 17)


def _best_microseconds(statement: Callable[[], object]) -> float:
    """The best of 7 timings of 2,000 calls, in microseconds for each call."""
    runs = timeit.repeat(statement, number=2_000, repeat=7)
    return min(runs) / 2_000 * 1e6


# AC2: after creation, a hash or a comparison of a 50,000-ID check costs as much as one of a
# one-ID check. Before packet 116 a first hash took about 2.5 ms and each comparison of two equal
# checks about 2.8 ms. The best of seven runs keeps host load out of the result
def test_hash_and_equality_take_constant_time() -> None:
    ids = _ids(MAX_IDS)
    big, big_copy = _check(ids), _check(ids)
    small, small_copy = _check(ids[:1]), _check(ids[:1])
    big_cost = _best_microseconds(lambda: (hash(Check(changed=big.changed)), big == big_copy))
    small_cost = _best_microseconds(
        lambda: (hash(Check(changed=small.changed)), small == small_copy)
    )
    assert big_cost < 10 * small_cost + 5, (big_cost, small_cost)


# AC1: a retained 50,000-ID check holds less than 1 MB (5.8 MB before packet 116)
def test_check_memory() -> None:
    ids = _ids(MAX_IDS)
    gc.collect()
    tracemalloc.start()
    try:
        before = tracemalloc.take_snapshot()
        check = _check(ids)
        after = tracemalloc.take_snapshot()
    finally:
        tracemalloc.stop()
    held = sum(stat.size_diff for stat in after.compare_to(before, "filename"))
    assert check.changed.nbytes == 16 * MAX_IDS
    assert held < 900_000, held


# AC1: a check counts 64 bytes and 16 bytes for each CF-10 task ID. A check without IDs counts
# 64 bytes, as before
def test_check_counts_its_ids() -> None:
    subscription = _subscription("a")
    plain = _event(subscription, "x", Check(task=uuid.uuid7()))
    big = _event(subscription, "y", _check(_ids(MAX_IDS)))
    assert check_bytes(Check(task=uuid.uuid7())) == CHECK_BYTES
    assert plain.cost == 1 + CHECK_BYTES
    assert big.cost == 1 + CHECK_BYTES + 16 * MAX_IDS
    queue = OutQueue()
    assert queue.push(big)
    assert queue.pending_bytes == big.cost


# AC1: pending 50,000-ID frames reach the byte ceiling after two. The third folds into the
# `view.refetch` of its subscription, which keeps the topic check only. The queue stays within the
# ceiling and the connection stays open
def test_big_checks_fold_at_the_ceiling() -> None:
    queue = OutQueue()
    board = _subscription("b")
    for number in range(3):
        assert queue.push(_event(board, f"e{number}", _check(_ids(MAX_IDS), board.topic.id)))
    events = [item for item in queue if item.binding is Binding.EVENT]
    (refetch,) = [item for item in queue if item.binding is Binding.SUBSCRIPTION]
    assert len(events) == 2
    assert refetch.checks == [topic_check(board.topic)] and refetch.collapsed
    assert queue.within_ceiling() and queue.pending_bytes <= HARD_BYTES - RESERVE_BYTES


# AC1 adversarial: screened team board frames never collapse to a topic check (packet 081). A
# team fold that takes a third 50,000-ID frame goes over the ceiling, so the push fails closed and
# the connection closes as a slow client. The client reconnects and refetches
def test_big_team_fold_closes_as_slow_client() -> None:
    queue = OutQueue()
    team = _subscription("t", TopicKind.TEAM_BOARD)
    results = []
    for number in range(3):
        item = _event(team, f"t{number}", _check(_ids(MAX_IDS), team.topic.id))
        item.screened, item.revision = True, 1
        results.append(queue.push(item))
    assert results == [True, True, False]


# AC1 adversarial: over the ceiling, the refetch with the largest check cost collapses first. Here
# that is the refetch with three 50,000-ID checks, not the refetches with five small checks each.
# One collapse then frees the room, so the other refetches keep their checks
def test_largest_check_cost_collapses_first() -> None:
    queue = OutQueue()
    filler, big_sub = _subscription("filler"), _subscription("big")
    small_subs = [_subscription(f"s{index}") for index in range(3)]
    for number in range(HARD_FRAMES - RESERVE_FRAMES):
        assert queue.push(_event(filler, f"f{number}", Check(task=uuid.uuid7())))
    for subscription in small_subs:
        for number in range(5):
            assert queue.push(_event(subscription, f"m{number}", Check(task=uuid.uuid7())))
    for number in range(3):
        assert queue.push(_event(big_sub, f"b{number}", _check(_ids(MAX_IDS))))
    refetches = [item for item in queue if item.binding is Binding.SUBSCRIPTION]
    assert [len(item.checks) for item in refetches] == [5, 5, 5, 1]
    assert [item.subscription for item in refetches if item.collapsed] == [big_sub]
    assert queue.within_ceiling()


# AC1: the IDs come back in order for the query, and the event loop gets turns while they do
async def test_unpacked_gives_turns() -> None:
    ids = _ids(MAX_IDS)
    turns = 0

    async def count() -> None:
        nonlocal turns
        while True:
            turns += 1
            await asyncio.sleep(0)

    counter = asyncio.create_task(count())
    await asyncio.sleep(0)
    start = turns
    try:
        assert await unpacked(TaskIds.of(ids)) == ids
    finally:
        counter.cancel()
    assert turns - start >= 9  # 10 parts of 5,000 IDs
