"""The access checks of queued frames (AC-27 rule 5, packet 028).

`BatchScreen` is the check before send of one hand-off batch: it runs in the hand-off transaction,
after both locks (DEC-29.3, DEC-37.14). `screen_queue()` (round 2, finding 4) runs when the queue
is over its limit: it drops the queued event frames that fail their check, so frames that no check
has passed yet cannot close the connection as a slow client. Dropping is always safe, so this
screen needs no lock. Each event frame still gets the check before send of its hand-off.

A coalesced event frame holds several checks. It passes when one of them passes.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.checks import permitted_for
from pm.live.outqueue import Binding, OutQueue, Queued


async def _passes(
    connection: AsyncConnection, user_id: uuid.UUID, items: Sequence[Queued]
) -> list[bool]:
    """One result for each item. An item without checks (a control frame) passes here."""
    flat = [check for item in items for check in item.checks]
    results = await permitted_for(connection, user_id, flat) if flat else []
    passes: list[bool] = []
    start = 0
    for item in items:
        count = len(item.checks)
        passes.append(not count or any(results[start : start + count]))
        start += count
    return passes


class BatchScreen:
    """The check before send of one batch (the `Screen` of `hand_off()`)."""

    def __init__(
        self, user_id: uuid.UUID, items: Sequence[Queued], wanted: Callable[[Queued], bool]
    ) -> None:
        self._user_id = user_id
        self._items = items
        self._wanted = wanted
        self.dropped_count = 0

    def checks_needed(self, count: int) -> bool:
        return any(item.checks for item in self._items[:count])

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        return await _passes(connection, self._user_id, self._items[:count])

    def wanted(self, index: int) -> bool:
        return self._wanted(self._items[index])

    def dropped(self, index: int) -> None:
        self.dropped_count += 1


async def screen_queue(
    engine: AsyncEngine, user_id: uuid.UUID, queue: OutQueue, wanted: Callable[[Queued], bool]
) -> int:
    """Drop the unwanted frames and the unchecked event frames that fail their check. Mark the
    others as screened. Return the number of dropped frames. Runs while no hand-off runs."""
    dropped = queue.drop(lambda item: not wanted(item))
    pending = [item for item in queue if item.binding is Binding.EVENT and not item.screened]
    if not pending:
        return dropped
    async with engine.connect() as connection:
        results = await _passes(connection, user_id, pending)
    failed = {id(item) for item, passed in zip(pending, results, strict=True) if not passed}
    for item, passed in zip(pending, results, strict=True):
        item.screened = passed
    return dropped + queue.drop(lambda item: id(item) in failed)
