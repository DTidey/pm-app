"""The in-memory rank plan of a placement -- packet 044 AC8, review round 2.

ARCHITECTURE.md 5.3 (P): the respace of equal keys and the rank repair. The plan lists each changed
row once, so the caller writes each row once (Codex round 1, finding 1). No database.
"""

from __future__ import annotations

import uuid

import pytest

from pm.modules.tasks.rank_plan import between_key, edge_key, finish, needs_repair, respaced
from pm.modules.tasks.ranks import RANK_REPAIR_LENGTH

LONG = "a1" + "V" * (RANK_REPAIR_LENGTH + 6)


def _ids(count: int) -> list[uuid.UUID]:
    return sorted(uuid.uuid7() for _ in range(count))


def _order(rows: list[tuple[str, uuid.UUID]]) -> list[uuid.UUID]:
    return [task_id for _key, task_id in sorted(rows)]


# A run of equal keys: the first ID keeps the key, the others get rising keys before the next one
def test_respace_keeps_order_and_first_key() -> None:
    a, b, c, d = _ids(4)
    rows = [("a1", a), ("a1", b), ("a1", c), ("a2", d)]
    spaced = respaced(rows, "a1")
    assert _order(spaced) == [a, b, c, d]
    assert dict((t, k) for k, t in spaced)[a] == "a1"
    assert len({key for key, _id in spaced}) == 4
    assert all(key < "a2" for key, task_id in spaced if task_id != d)


# Adversarial: a key with no run changes nothing, and an empty column has edge keys
def test_respace_without_run_and_empty_edges() -> None:
    (a,) = _ids(1)
    assert respaced([("a1", a)], "a1") == [("a1", a)]
    assert edge_key([], top=True) == edge_key([], top=False)


# A key between two neighbours, after `before` only, before `after` only, and out of order
def test_between_key_forms() -> None:
    a, b, c = _ids(3)
    rows = [("a1", a), ("a3", b), ("a5", c)]
    assert "a1" < between_key(rows, "a1", "a3") < "a3"
    assert "a1" < between_key(rows, "a1", None) < "a3"
    assert "a3" < between_key(rows, None, "a5") < "a5"
    assert "a3" < between_key(rows, "a3", "a1") < "a5"  # stale view: directly after before
    with pytest.raises(ValueError):
        between_key(rows, None, None)


# The plan lists only rows whose key changes. No repair: an untouched row is not written.
def test_finish_lists_changed_rows_only() -> None:
    a, b, moved = _ids(3)
    original = [("a1", a), ("a1", b)]
    planned = respaced(original, "a1")
    plan = finish(original, planned, moved, between_key(planned, "a1", None))
    assert [task_id for task_id, _key in plan.others] == [b]


# Two equal, overlong keys: the respace and the repair are one plan. Each row is listed once, the
# moved card is not in `others`, and every key fits the limit in the same order.
def test_respace_and_repair_list_each_row_once() -> None:
    neighbour, twin, moved = _ids(3)
    original = [(LONG, neighbour), (LONG, twin)]
    planned = respaced(original, LONG)
    plan = finish(original, planned, moved, between_key(planned, LONG, None))
    ids = [task_id for task_id, _key in plan.others]
    assert sorted(ids) == sorted([neighbour, twin])
    assert len(ids) == len(set(ids))
    assert moved not in ids
    keys = dict(plan.others)
    assert keys[neighbour] < plan.moved_key < keys[twin]
    assert all(len(key) <= RANK_REPAIR_LENGTH for key in [plan.moved_key, *keys.values()])


# Adversarial: only the new key is too long, or only one stored key is too long
def test_needs_repair_cases() -> None:
    (a,) = _ids(1)
    assert needs_repair([("a1", a)], LONG)
    assert needs_repair([(LONG, a)], "a1")
    assert not needs_repair([("a1", a)], "a2")


# Round 3 (Codex finding 4): the old key of a reordered card counts for the repair trigger
def test_old_key_starts_repair() -> None:
    a, moved = _ids(2)
    original = [("a5", a)]
    assert needs_repair(original, "a6", LONG)
    plan = finish(original, original, moved, "a6", LONG)
    assert [task_id for task_id, _key in plan.others] == [a]  # the other card is rekeyed
    assert finish(original, original, moved, "a6").others == []  # no old key: no repair
