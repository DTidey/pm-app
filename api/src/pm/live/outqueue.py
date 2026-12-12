"""The outbound queue of one live connection (packet 027, packet 028 rounds 2 and 3).

P (ARCHITECTURE.md 6.8, DEC-45.12): 500 frames or 1 MiB. A frame with checks waits in the queue
before its check. Rule R2 of spec 028: an item whose check is not complete (a pending item) never
changes the order of the frames that leave, and never counts toward a slow-client closure. So:
- a pending item that is identical to a queued one of the same subscription merges its checks
  into it, in place (spec 025, section d, New: coalescing). The queued frame keeps its position,
  and it leaves when one of its checks passes. A frame that a running hand-off took never merges
- the connection closes as a slow client as soon as the ready items (checked, or with no check)
  are over the limit. Pending items never count. Over the limit as a whole, the writer screens
  the pending items before the next hand-off and drops those that fail
- when the pending items reach twice the limit, a further pending item of a subscription folds
  into one `view.refetch {sub}` of that subscription, with the checks of every folded item. The
  memory stays bounded, the order of the other frames does not change, and the refetch leaves
  only when one of its checks passes.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum

from pm.live.checks import Check
from pm.live.protocol import frame
from pm.live.topics import Subscription

QUEUE_FRAMES = 500  # P (ARCHITECTURE.md 6.8)
QUEUE_BYTES = 1024 * 1024
HARD_FRAMES = 2 * QUEUE_FRAMES  # New (rounds 2, 3): the ceiling of pending items before a fold
HARD_BYTES = 2 * QUEUE_BYTES


class Binding(StrEnum):
    """What ties a queued frame to an open, authorised view at send time."""

    ANSWER = "answer"  # heartbeat, `subscribed`, `error`: the session step only
    SUBSCRIPTION = "subscription"  # `view.refetch`: its topic check, and its subscription open
    CLOSURE = "closure"  # `subscription.closed`: only while no later subscription uses its `sub`
    EVENT = "event"  # an event frame: its checks, and its subscription open or draining


@dataclass(eq=False, slots=True)
class Queued:
    """One frame in the queue. Identity, not value: the same text can be queued twice."""

    frame: str
    size: int
    binding: Binding = Binding.ANSWER
    subscription: Subscription | None = None
    checks: list[Check] = field(default_factory=list)
    screened: bool = False  # a check passed in a screen. The hand-off still checks it again

    @property
    def pending(self) -> bool:
        """R2: the item has checks, and no screen has passed it yet."""
        return bool(self.checks) and not self.screened

    def merge(self, checks: list[Check]) -> None:
        for check in checks:
            if check not in self.checks:
                self.checks.append(check)


class OutQueue:
    def __init__(self) -> None:
        self._items: deque[Queued] = deque()
        self._index: dict[tuple[int, str], Queued] = {}  # the coalescing key of checked items
        self.bytes = 0
        self.pending_count = 0
        self.pending_bytes = 0
        self.in_flight = 0  # the leading items that the running hand-off took

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[Queued]:
        return iter(list(self._items))

    def push(self, item: Queued) -> bool:
        """Queue `item`. Return False when the connection must close as a slow client."""
        if item.checks and self._merge(item):
            return True
        if item.checks and self._pending_full(item.size):
            return self._fold(item)
        self._append(item)
        return not self.ready_over_limit()

    def _merge(self, item: Queued) -> bool:
        """Merge into an identical queued item that no hand-off took. Its position stays."""
        queued = self._index.get((id(item.subscription), item.frame))
        if queued is None or self._items.index(queued) < self.in_flight:
            return False
        queued.merge(item.checks)
        return True

    def _pending_full(self, size: int) -> bool:
        return self.pending_count >= HARD_FRAMES or self.pending_bytes + size > HARD_BYTES

    def _fold(self, item: Queued) -> bool:
        """Fold a pending item into the `view.refetch` of its subscription (R2, bounded memory)."""
        subscription = item.subscription
        if subscription is None:
            return False
        text = frame("view.refetch", sub=subscription.sub)
        refetch = Queued(text, len(text.encode()), Binding.SUBSCRIPTION, subscription, item.checks)
        if not self._merge(refetch):
            self._append(refetch)
        return True

    def _append(self, item: Queued) -> None:
        self._items.append(item)
        self.bytes += item.size
        if item.pending:
            self.pending_count += 1
            self.pending_bytes += item.size
        if item.checks:
            self._index[(id(item.subscription), item.frame)] = item

    def _ready_over(self, frames: int, size: int) -> bool:
        ready = len(self._items) - self.pending_count
        return ready > frames or self.bytes - self.pending_bytes > size

    def over_limit(self) -> bool:
        """The whole queue is over the P limit: the writer screens before the next hand-off."""
        return len(self._items) > QUEUE_FRAMES or self.bytes > QUEUE_BYTES

    def ready_over_limit(self) -> bool:
        """The ready items alone are over the P limit: a real slow client (R2)."""
        return self._ready_over(QUEUE_FRAMES, QUEUE_BYTES)

    def mark_screened(self, item: Queued) -> None:
        """A screen passed the item. Only an item still in the queue changes the counts."""
        if item.pending and item in self._items:
            self.pending_count -= 1
            self.pending_bytes -= item.size
        item.screened = True

    def pop_front(self, count: int) -> None:
        for _ in range(count):
            self._forget(self._items.popleft())

    def drop(self, unwanted: Callable[[Queued], bool]) -> int:
        """Remove the items after the in-flight ones for which `unwanted` is true. Count them."""
        kept: deque[Queued] = deque()
        dropped = 0
        for index, item in enumerate(self._items):
            if index >= self.in_flight and unwanted(item):
                self._forget(item)
                dropped += 1
            else:
                kept.append(item)
        self._items = kept
        return dropped

    def clear(self) -> int:
        count = len(self._items)
        self._items.clear()
        self._index.clear()
        self.bytes = self.pending_count = self.pending_bytes = 0
        return count

    def _forget(self, item: Queued) -> None:
        self.bytes -= item.size
        if item.pending:
            self.pending_count -= 1
            self.pending_bytes -= item.size
        key = (id(item.subscription), item.frame)
        if self._index.get(key) is item:
            del self._index[key]
