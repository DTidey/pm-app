"""The access checks of queued frames (AC-27 rule 5, packet 028).

`BatchScreen` is the check before send of one hand-off batch: it runs in the hand-off transaction,
after both locks (DEC-29.3, DEC-37.14). `screen_queue()` (round 2, finding 4) runs when the queue
is over its limit: it drops the queued event frames that fail their check, so frames that no check
has passed yet cannot close the connection as a slow client. Dropping is always safe, so this
screen needs no lock. Each event frame still gets the check before send of its hand-off.

A coalesced event frame holds several checks. It passes when one of them passes.

Packet 081 (spec 065 section a, "committed state"): while the queue holds a screened team board
frame, `screen_queue()` runs in a short READ COMMITTED transaction that locks the
`disclosure_revision` row FOR SHARE, as the hand-off does (DEC-29.3). It reads the committed
revision and screens again every queued frame whose screen is older. Only then does it decide the
slow-client closure (`decide`), before it releases the lock. A revocation that commits first is
therefore seen. A revocation that commits later waits for the decision.

Packet 081 (spec 065 section a, round 7): a team fold is not final when it is queued. The check
before send recomputes it from its changes that are still authorised, under the row lock. None:
the frame drops. One: that change leaves as its own `column.changed` (`text()`). Two or more:
the `view.refetch` leaves. A team fold that took more changes than it keeps leaves as the
`view.refetch` when one of its kept changes is still authorised.

Packet 077 round 5: both screens report each frame that failed its check (`denied`). The
connection then closes the task subscription of that frame (`LiveConnection._denied`).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.checks import Check, permitted_for
from pm.live.outqueue import OutQueue, Queued
from pm.policy.models import disclosure_revision
from pm.policy.write import lock_disclosure_revision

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
        self._texts: dict[int, str] = {}  # packet 081: a team fold that leaves as one change
        self.dropped_count = 0
        # Packet 077 round 5: the frames dropped because their check failed, not their binding
        self.denied: list[Queued] = []

    def checks_needed(self, count: int) -> bool:
        return any(item.checks for item in self._items[:count])

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        items = self._items[:count]
        snapshots = [tuple(item.checks) for item in items]
        flat = [check for checks in snapshots for check in checks]
        results = await permitted_for(connection, self._user_id, flat) if flat else []
        allowed: list[bool] = []
        start = 0
        for index, (item, checks) in enumerate(zip(items, snapshots, strict=True)):
            part = results[start : start + len(checks)]
            start += len(checks)
            if item.entries is None:
                allowed.append(not checks or any(part))
            else:
                allowed.append(self._refold(index, item, checks, part))
        self._allowed = allowed
        return self._allowed

    def _refold(self, index: int, item: Queued, checks: Snapshot, results: Sequence[bool]) -> bool:
        """Packet 081 (round 7): the team fold from its changes that are still authorised."""
        passed = {check for check, ok in zip(checks, results, strict=True) if ok}
        survivors = [text for check, text in item.entries or [] if check in passed]
        if len(survivors) == 1 and not item.overflow:
            self._texts[index] = survivors[0]
        return bool(survivors)

    def text(self, index: int, frame: str) -> str:
        """The text that leaves for the frame: a team fold with one survivor sends that change."""
        return self._texts.get(index, frame)

    def wanted(self, index: int) -> bool:
        """The binding of the frame. Round 4 (finding 4): a frame identical to one that this
        batch already sent is a duplicate: it leaves once, at the first frame that passed."""
        item = self._items[index]
        if item.checks and self._sent_keys.get(self._key(index), index) != index:
            return False
        return self._wanted(item)

    def _key(self, index: int) -> tuple[int, str]:
        """Packet 081: the key of the text that leaves, so a team fold that leaves as one change
        never hides a later `view.refetch` of its subscription."""
        item = self._items[index]
        return id(item.subscription), self.text(index, item.frame)

    def dropped(self, index: int) -> None:
        self.dropped_count += 1
        if index < len(self._allowed) and not self._allowed[index]:
            self.denied.append(self._items[index])

    def sent(self, index: int) -> None:
        item = self._items[index]
        if item.checks:
            self._sent_keys.setdefault(self._key(index), index)


async def screen_queue(
    engine: AsyncEngine,
    user_id: uuid.UUID,
    queue: OutQueue,
    wanted: Callable[[Queued], bool],
    count_dropped: Callable[[int], None],
    denied: Callable[[list[Queued]], None] = lambda _items: None,
    decide: Callable[[], None] = lambda: None,
) -> None:
    """Drop the unwanted frames and the pending items that fail their check. Mark the others as
    screened. Each drop is counted when it happens (round 3, finding 8). Runs while no hand-off
    runs. An item whose checks changed during the query keeps no result (rule R1). Then call
    `decide`. Packet 081: with a screened team board frame in the queue, all of this runs under
    the `disclosure_revision` row lock, and the stale screens run again first."""
    count_dropped(queue.drop(lambda item: not wanted(item)))
    if not queue.revisioned:
        pending = [item for item in queue if item.pending]
        if pending:
            async with engine.connect() as connection:
                failed = await _screen_items(connection, user_id, queue, pending, None)
            _drop_failed(queue, failed, count_dropped, denied)
        decide()
        return
    async with engine.connect() as connection:
        await connection.execution_options(isolation_level="READ COMMITTED")  # DEC-37.14
        async with connection.begin():
            await lock_disclosure_revision(connection, exclusive=False)
            committed = int(await connection.scalar(select(disclosure_revision.c.value)) or 0)
            stale = [
                item
                for item in queue
                if item.pending or (item.revision is not None and item.revision < committed)
            ]
            failed = await _screen_items(connection, user_id, queue, stale, committed)
            _drop_failed(queue, failed, count_dropped, denied)
            decide()


async def _screen_items(
    connection: AsyncConnection,
    user_id: uuid.UUID,
    queue: OutQueue,
    items: list[Queued],
    committed: int | None,
) -> dict[int, Queued]:
    """Check `items`. Mark the items that pass, with the committed revision. Return the others."""
    if not items:
        return {}
    snapshots = [tuple(item.checks) for item in items]
    results = await _passes(connection, user_id, snapshots)
    failed: dict[int, Queued] = {}
    for item, checks, passed in zip(items, snapshots, results, strict=True):
        if tuple(item.checks) != checks:
            continue  # it merged new checks during the query: the next screen decides
        if passed:
            queue.mark_screened(item)
            if item.revision is not None and committed is not None:
                item.revision = committed
        else:
            failed[id(item)] = item
    return failed


def _drop_failed(
    queue: OutQueue,
    failed: dict[int, Queued],
    count_dropped: Callable[[int], None],
    denied: Callable[[list[Queued]], None],
) -> None:
    count_dropped(queue.drop(lambda item: id(item) in failed))
    denied(list(failed.values()))
