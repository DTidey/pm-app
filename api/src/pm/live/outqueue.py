"""The outbound queue of one live connection (packet 027, packet 028 round 2).

P (ARCHITECTURE.md 6.8, DEC-45.12): 500 frames or 1 MiB. Packet 028 round 2 (finding 4): an event
frame waits in the queue before its check. Frames that no check has passed yet must not close the
connection as a slow client by themselves, because the closure would show hidden activity
(AC-27 rule 14). So:
- an event frame that is identical to a queued one of the same subscription merges into it
  (spec 025, section d, New: coalescing). The merged frame moves to the tail and keeps every
  check: it leaves when one of them passes
- over the limit, the writer first screens the unchecked event frames and drops those that fail.
  The connection closes as a slow client only when the frames that passed a check, and the
  control frames, are still over the limit
- a hard ceiling of twice the limit bounds the memory while the screen waits.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum

from pm.live.checks import Check
from pm.live.topics import Subscription

QUEUE_FRAMES = 500  # P (ARCHITECTURE.md 6.8)
QUEUE_BYTES = 1024 * 1024
HARD_FRAMES = 2 * QUEUE_FRAMES  # round 2: the ceiling while unchecked frames wait for a screen
HARD_BYTES = 2 * QUEUE_BYTES


class Binding(StrEnum):
    """What ties a queued frame to an open, authorised view at send time."""

    ANSWER = "answer"  # heartbeat, `subscribed`, `error`: the session step only
    SUBSCRIPTION = "subscription"  # `view.refetch`: only while its subscription is open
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

    def merge(self, checks: list[Check]) -> None:
        for check in checks:
            if check not in self.checks:
                self.checks.append(check)


class OutQueue:
    def __init__(self) -> None:
        self._items: deque[Queued] = deque()
        self._index: dict[tuple[int, str], Queued] = {}  # the coalescing key of event frames
        self.bytes = 0
        self.in_flight = 0  # the leading items that the running hand-off took

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[Queued]:
        return iter(list(self._items))

    def head(self, count: int) -> list[Queued]:
        return [self._items[index] for index in range(min(count, len(self._items)))]

    def push(self, item: Queued) -> bool:
        """Queue `item`. Return False when the connection must close as a slow client."""
        key = (id(item.subscription), item.frame)
        if item.binding is Binding.EVENT:
            queued = self._index.get(key)
            if queued is not None and self._items.index(queued) >= self.in_flight:
                self._items.remove(queued)  # the merged frame goes no earlier than the new one
                queued.merge(item.checks)
                self._items.append(queued)
                return True
            self._index[key] = item
        self._items.append(item)
        self.bytes += item.size
        if self.over_hard():
            return False
        return not self.over_limit() or self.unscreened() > 0

    def over_limit(self) -> bool:
        return len(self._items) > QUEUE_FRAMES or self.bytes > QUEUE_BYTES

    def over_hard(self) -> bool:
        return len(self._items) > HARD_FRAMES or self.bytes > HARD_BYTES

    def unscreened(self) -> int:
        return sum(1 for item in self._items if item.binding is Binding.EVENT and not item.screened)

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
        self.bytes = 0
        return count

    def _forget(self, item: Queued) -> None:
        self.bytes -= item.size
        key = (id(item.subscription), item.frame)
        if self._index.get(key) is item:
            del self._index[key]
