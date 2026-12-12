"""The final keys of one column placement, computed in memory (ARCHITECTURE.md 5.3), packet 044.

Packet 017 wrote the respace of a run of equal keys, then possibly a rank repair, as two writes of
the same rows. Review round 2 of packet 044: the plan computes both in memory, so the caller
writes each row once. Pure functions: no database access.

`rows` is the whole column without the moved card, as (key, task ID) in (rank, id) order.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from fractional_indexing import generate_key_between, generate_n_keys_between

from pm.modules.tasks.ranks import RANK_REPAIR_LENGTH

Rows = list[tuple[str, uuid.UUID]]


@dataclass(frozen=True)
class RankPlan:
    """The new key of the moved card, and the new keys of the other cards that change."""

    moved_key: str
    others: list[tuple[uuid.UUID, str]]


def edge_key(rows: Rows, *, top: bool) -> str:
    """Move to top or bottom: before the first key or after the last key of the whole column."""
    if not rows:
        return str(generate_key_between(None, None))
    if top:
        return str(generate_key_between(None, rows[0][0]))
    return str(generate_key_between(rows[-1][0], None))


def respaced(rows: Rows, key: str) -> Rows:
    """Respace a run of equal keys before a card goes next to it. The first task of the run, in ID
    order, keeps the key. The others get keys between it and the next larger key, in ID order, so
    the (rank, id) order stays the same."""
    run = [task_id for each, task_id in rows if each == key]  # (rank, id) order: ID order here
    if len(run) < 2:
        return rows
    upper = next((each for each, _id in rows if each > key), None)
    fresh = dict(zip(run[1:], generate_n_keys_between(key, upper, len(run) - 1), strict=True))
    return sorted((fresh.get(task_id, each), task_id) for each, task_id in rows)


def between_key(rows: Rows, before: str | None, after: str | None) -> str:
    """The key after the `before` neighbour and before the `after` neighbour. With neighbours out
    of order (a stale view), or with `before` only, the key goes directly after `before`."""
    if before is not None and after is not None and before < after:
        return str(generate_key_between(before, after))
    if before is not None:
        upper = next((each for each, _id in rows if each > before), None)
        return str(generate_key_between(before, upper))
    if after is None:
        raise ValueError("name a neighbour")
    lower = next((each for each, _id in reversed(rows) if each < after), None)
    return str(generate_key_between(lower, after))


def needs_repair(rows: Rows, new_key: str, old_key: str | None = None) -> bool:
    """True when the new key or the longest key of the column is longer than the limit (P).
    Review round 3: `old_key` is the key of a reordered card before the move. It is a key of the
    column, so it counts too (packet 017 AC6)."""
    keys = [new_key, *(each for each, _id in rows), *([old_key] if old_key is not None else [])]
    return any(len(key) > RANK_REPAIR_LENGTH for key in keys)


def finish(
    original: Rows, planned: Rows, moved: uuid.UUID, new_key: str, old_key: str | None = None
) -> RankPlan:
    """The plan, with a rank repair when a key is too long: every key of the column is rewritten
    in the current (rank, id) order, with the moved card at its new key. Only changed rows are
    listed, so a row that keeps its key is not written."""
    if needs_repair(planned, new_key, old_key):
        # The new key lies strictly between its neighbours, so no other key equals it.
        order = sorted([*planned, (new_key, moved)])
        fresh = generate_n_keys_between(None, None, len(order))
        repaired = {task_id: str(key) for (_old, task_id), key in zip(order, fresh, strict=True)}
        new_key = repaired.pop(moved)
        planned = [(repaired[task_id], task_id) for _old, task_id in planned]
    before = {task_id: key for key, task_id in original}
    others = [(task_id, key) for key, task_id in planned if before[task_id] != key]
    return RankPlan(new_key, others)
