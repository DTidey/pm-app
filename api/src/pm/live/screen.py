"""The access checks of queued frames (AC-27 rule 5, packet 028).

`BatchScreen` is the check before send of one hand-off batch: it runs in the hand-off transaction,
after both locks (DEC-29.3, DEC-37.14). `screen_queue()` (round 2, finding 4) runs when the queue
is over its limit: it drops the queued event frames that fail their check, so frames that no check
has passed yet cannot close the connection as a slow client. Dropping is always safe, so this
screen needs no lock. Each event frame still gets the check before send of its hand-off.

A coalesced event frame holds several checks. It passes when one of them passes.

Packet 077 round 5: both screens report each frame that failed its check (`denied`). The
connection then closes the task subscription of that frame (`LiveConnection._denied`).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.checks import Check, permitted_for
from pm.live.outqueue import OutQueue, Queued

Snapshot = tuple[Check, ...]


async def _passes(
    connection: AsyncConnection, user_id: uuid.UUID, snapshots: Sequence[Snapshot]
) -> list[bool]:
    """One result for each snapshot of checks. Round 3 (finding 4, rule R1): the caller takes
    the snapshots before the query, so a frame that gains checks during the wait cannot shift
    the results. An empty snapshot (a control frame) passes here."""
    flat = [check for checks in snapshots for check in checks]
    results = await permitted_for(connection, user_id, flat) if flat else []
    passes: list[bool] = []
    start = 0
    for checks in snapshots:
        passes.append(not checks or any(results[start : start + len(checks)]))
        start += len(checks)
    return passes


class BatchScreen:
    """The check before send of one batch (the `Screen` of `hand_off()`). Its items are in
    flight, so no merge changes them during the hand-off."""

    def __init__(
        self, user_id: uuid.UUID, items: Sequence[Queued], wanted: Callable[[Queued], bool]
    ) -> None:
        self._user_id = user_id
        self._items = items
        self._wanted = wanted
        self._sent_keys: dict[tuple[int, str], int] = {}
        self._allowed: Sequence[bool] = ()
        self.dropped_count = 0
        # Packet 077 round 5: the frames dropped because their check failed, not their binding
        self.denied: list[Queued] = []

    def checks_needed(self, count: int) -> bool:
        return any(item.checks for item in self._items[:count])

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        snapshots = [tuple(item.checks) for item in self._items[:count]]
        self._allowed = await _passes(connection, self._user_id, snapshots)
        return self._allowed

    def wanted(self, index: int) -> bool:
        """The binding of the frame. Round 4 (finding 4): a frame identical to one that this
        batch already sent is a duplicate: it leaves once, at the first frame that passed."""
        item = self._items[index]
        if item.checks and self._sent_keys.get(item.key, index) != index:
            return False
        return self._wanted(item)

    def dropped(self, index: int) -> None:
        self.dropped_count += 1
        if index < len(self._allowed) and not self._allowed[index]:
            self.denied.append(self._items[index])

    def sent(self, index: int) -> None:
        item = self._items[index]
        if item.checks:
            self._sent_keys.setdefault(item.key, index)


async def screen_queue(
    engine: AsyncEngine,
    user_id: uuid.UUID,
    queue: OutQueue,
    wanted: Callable[[Queued], bool],
    count_dropped: Callable[[int], None],
    denied: Callable[[list[Queued]], None] = lambda _items: None,
) -> None:
    """Drop the unwanted frames and the pending items that fail their check. Mark the others as
    screened. Each drop is counted when it happens (round 3, finding 8). Runs while no hand-off
    runs. An item whose checks changed during the query keeps no result (rule R1)."""
    count_dropped(queue.drop(lambda item: not wanted(item)))
    pending = [item for item in queue if item.pending]
    if not pending:
        return
    snapshots = [tuple(item.checks) for item in pending]
    async with engine.connect() as connection:
        results = await _passes(connection, user_id, snapshots)
    failed: dict[int, Queued] = {}
    for item, checks, passed in zip(pending, snapshots, results, strict=True):
        if tuple(item.checks) != checks:
            continue  # it merged new checks during the query: the next screen decides
        if passed:
            queue.mark_screened(item)
        else:
            failed[id(item)] = item
    count_dropped(queue.drop(lambda item: id(item) in failed))
    denied(list(failed.values()))
