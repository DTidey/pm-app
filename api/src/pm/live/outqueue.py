"""The outbound queue of one live connection (packet 027, packet 028 rounds 2 to 4).

P (ARCHITECTURE.md 6.8, DEC-45.12): 500 frames or 1 MiB. A frame with checks waits in the queue
before its check. Rule R2 of spec 028: an item whose check is not complete (a pending item) never
changes the order of the frames that leave, and never counts toward a slow-client closure. So:
- round 4 (finding 4): a new item merges into a queued identical item of the same subscription
  only when the queued item already holds every check of the new item. The queued item then
  leaves whenever the new one would, and earlier, so the merge changes nothing that the client
  sees. Any other identical item queues on its own. The hand-off sends one of them, the first
  that passes, and drops the later ones of the same batch (spec 025, section d: coalescing)
- the connection closes as a slow client as soon as the ready items (checked, or with no check)
  are over the limit. Pending items never count. Over the limit as a whole, the writer screens
  the pending items before the next hand-off and drops those that fail
- round 4 (finding 3): the pending items count with the checks that they retain. When they reach
  twice the limit, a further pending item of a subscription folds into one `view.refetch {sub}`
  of that subscription, with the checks of every folded item. A frame retains at most 64
  checks. At that bound, the refetch keeps only the check of its topic. The memory stays bounded
  and the refetch leaves only when its check passes.
- packet 081 (spec 065 section a, rounds 6 and 7, AC-27 rule 14): a team board frame queues
  already screened, with the `disclosure_revision` value of its screen. It is a fold candidate:
  it counts toward the pending weight, never toward a slow-client closure. At the ceiling, a
  further team board frame folds into a team fold: one `view.refetch {sub}` that keeps the
  folded changes (check and frame), at most 64. It never collapses to a topic check. The fold is
  not final: at hand-off, under the row lock, `BatchScreen` recomputes it from the changes that
  are still authorised. None: nothing leaves. One: its own `column.changed` leaves. Two or more:
  the `view.refetch` leaves.
- packet 116: a retained check counts CHECK_BYTES, and a CF-10 check also 16 bytes for each task
  ID that it holds (`TaskIds`). The ceiling and the fold then bound the memory of those checks.
- packet 164 (AC-29 rule 2): a denied team board frame supersedes its subscription. Every queued
  frame of that subscription goes, and one standalone `view.refetch {sub}` with the topic check
  queues at the end (`supersede()`). It never folds: it uses the refetch reserve. A later frame of
  that subscription at the fold ceiling goes into it, because the refetch reads the board again.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum

from pm.live.checks import Check, collapsed_check, topic_check
from pm.live.protocol import MAX_SUBSCRIPTIONS, frame
from pm.live.topics import Subscription

QUEUE_FRAMES = 500  # P (ARCHITECTURE.md 6.8)
QUEUE_BYTES = 1024 * 1024
HARD_FRAMES = 2 * QUEUE_FRAMES  # New (rounds 2-4): the ceiling of pending weight before a fold
HARD_BYTES = 2 * QUEUE_BYTES
MAX_CHECKS_PER_FRAME = 64  # New (round 4): the checks that one frame retains
CHECK_BYTES = 64  # round 4: the size that one retained check counts toward the byte ceiling.
# Packet 116: a CF-10 check counts its task IDs on top (`check_bytes()`)
# PM-88 C (finding 2): the ceiling keeps room for one topic-only `view.refetch` per subscription.
# A `sub` has at most 64 characters, so that frame has fewer than 128 bytes.
REFETCH_BYTES = 128
RESERVE_FRAMES = MAX_SUBSCRIPTIONS
RESERVE_BYTES = MAX_SUBSCRIPTIONS * (REFETCH_BYTES + CHECK_BYTES)


class Binding(StrEnum):
    """What ties a queued frame to an open, authorised view at send time."""

    ANSWER = "answer"  # heartbeat, `subscribed`, `error`: the session step only
    SUBSCRIPTION = "subscription"  # `view.refetch`: its topic check, and its subscription open
    CLOSURE = "closure"  # `subscription.closed`: only while no later subscription uses its `sub`
    EVENT = "event"  # an event frame: its checks, and its subscription open or draining


def check_bytes(check: Check) -> int:
    """Packet 116: what one retained check counts toward the byte ceiling. Packet 153: the
    changed keys of a project page check count too."""
    return CHECK_BYTES + check.changed.nbytes + sum(len(key) for key in check.keys)


@dataclass(eq=False, slots=True)
class Queued:
    """One frame in the queue. Identity, not value: the same text can be queued twice."""

    frame: str
    size: int
    binding: Binding = Binding.ANSWER
    subscription: Subscription | None = None
    checks: list[Check] = field(default_factory=list)
    screened: bool = False  # a check passed in a screen. The hand-off still checks it again
    deadline: float | None = None  # round 4: the delivery deadline of `subscription.closed`
    collapsed: bool = False  # round 4: the checks are the topic check only, after the bound
    # Packet 081: the disclosure revision of the screen of a team board frame. Server-internal
    revision: int | None = None
    # Packet 081: a team fold. The folded changes (check, frame), at most MAX_CHECKS_PER_FRAME
    entries: list[tuple[Check, str]] | None = None
    overflow: bool = False  # packet 081: the team fold took more changes than it keeps
    superseding: bool = False  # packet 164: the standalone refetch of a denied team board frame

    @property
    def pending(self) -> bool:
        """R2: the item has checks, and no screen has passed it yet."""
        return bool(self.checks) and not self.screened

    @property
    def foldable(self) -> bool:
        """Packet 081: a fold candidate. A pending item, or a screened team board frame."""
        return self.pending or self.revision is not None

    @property
    def key(self) -> tuple[int, str]:
        return id(self.subscription), self.frame

    @property
    def weight(self) -> int:
        """A team fold weighs one frame: its entries are bounded and count in `cost`."""
        return 1 if self.entries is not None else max(1, len(self.checks))

    @property
    def check_cost(self) -> int:
        """Packet 116: the bytes that the retained checks count."""
        return sum(check_bytes(check) for check in self.checks)

    @property
    def cost(self) -> int:
        return self.size + self.check_cost

    def fold_in(self, entries: list[tuple[Check, str]], revision: int) -> None:
        """Packet 081: add the changes of a team board frame to this team fold. Past the bound,
        the fold keeps the changes that it holds: each passed the screen."""
        if self.entries is None:
            raise TypeError("fold_in() needs a team fold")
        self.revision = min(self.revision, revision) if self.revision is not None else revision
        for entry in entries:
            if entry in self.entries:
                continue
            if len(self.entries) >= MAX_CHECKS_PER_FRAME:
                self.overflow = True
                continue
            self.entries.append(entry)
            if entry[0] not in self.checks:
                self.checks.append(entry[0])

    def merge(self, checks: list[Check]) -> None:
        """Add checks. At the bound, the frame keeps only the check of its topic (round 4), and
        later checks add nothing: the topic check already lets it leave. Packet 153: a project
        page frame keeps the union of its changed keys (`collapsed_check()`), and later checks
        still widen it."""
        if self.collapsed:
            if self.subscription is not None and self.checks and self.checks[0].keys:
                topic = self.subscription.topic
                self.checks = [collapsed_check(topic, [*self.checks, *checks])]
            return
        for check in checks:
            if check not in self.checks:
                self.checks.append(check)
        if len(self.checks) > MAX_CHECKS_PER_FRAME and self.subscription is not None:
            self.checks = [collapsed_check(self.subscription.topic, self.checks)]
            self.collapsed = True


class OutQueue:
    def __init__(self) -> None:
        self._items: deque[Queued] = deque()
        self._index: dict[tuple[int, str], Queued] = {}  # the latest checked item of each key
        self.bytes = 0
        self.pending_items = 0
        self.pending_count = 0  # the pending weight: the retained checks of pending items
        self.pending_bytes = 0  # the pending cost: sizes and retained checks
        self.pending_size = 0  # the pending sizes only
        self.in_flight = 0  # the leading items that the running hand-off took
        self.revisioned = 0  # packet 081: the queued items with a screen revision
        self.unscreened = 0  # packet 081: the pending items, which a writer screen can decide

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[Queued]:
        return iter(list(self._items))

    def __contains__(self, item: object) -> bool:
        return any(queued is item for queued in self._items)

    def push(self, item: Queued) -> bool:
        """Queue `item`. Return False when the connection must close as a slow client."""
        if item.checks and self._merge(item, subset=True):
            return True
        if item.foldable and self._pending_full(item):
            return self._fold(item)
        self._append(item)
        return not self.ready_over_limit()

    def _merge(self, item: Queued, *, subset: bool) -> bool:
        """Merge into the latest identical item that no hand-off took. With `subset`, only when
        that item already holds every check of `item`, so the order seen never changes."""
        queued = self._index.get(item.key)
        if queued is None or self._items.index(queued) < self.in_flight:
            return False
        if subset and not set(item.checks) <= set(queued.checks):
            return False
        self._uncount(queued)
        queued.merge(item.checks)
        self._count(queued)
        return True

    def _pending_full(self, item: Queued) -> bool:
        """An ordinary item stops at the ceiling less the refetch reserve (PM-88 C)."""
        return (
            self.pending_count + item.weight > HARD_FRAMES - RESERVE_FRAMES
            or self.pending_bytes + item.cost > HARD_BYTES - RESERVE_BYTES
        )

    def within_ceiling(self) -> bool:
        """The pending weight and cost are at or below the ceiling (AC5)."""
        return self.pending_count <= HARD_FRAMES and self.pending_bytes <= HARD_BYTES

    def _fold(self, item: Queued) -> bool:
        """Fold a pending item into the `view.refetch` of its subscription (R2, bounded memory).
        Packet 081: a team board frame folds into a team fold, never into a refetch of checks."""
        subscription = item.subscription
        if subscription is None:
            return False
        text = frame("view.refetch", sub=subscription.sub)
        team = item.revision is not None
        # PM-88 C (finding 2): the refetch keeps the checks of its events, so a burst of hidden
        # events gives no frame. When a fold takes the queue over the ceiling, the refetch keeps
        # the topic check only. The reserve holds one such refetch for each subscription.
        target = self._index.get((id(subscription), text))
        if (
            target is not None
            and target.superseding
            and self._items.index(target) >= self.in_flight
        ):
            return self.within_ceiling()  # packet 164: the pending refetch reads the board again
        if (
            target is not None
            and self._items.index(target) >= self.in_flight
            and (target.entries is not None) == team
        ):
            self._uncount(target)
            if team:
                target.fold_in(_entries(item), item.revision or 0)
            else:
                target.merge(item.checks)
            self._count(target)
        else:
            target = Queued(
                text, len(text.encode()), Binding.SUBSCRIPTION, subscription, list(item.checks)
            )
            if team:
                target.screened, target.entries, target.checks = True, [], []
                target.fold_in(_entries(item), item.revision or 0)
            else:
                target.merge([])  # applies the bound
            self._append(target)
        self._collapse_refetches()
        return self.within_ceiling()  # False: a slow client, the connection closes (fail closed)

    def _collapse_refetches(self) -> None:
        """Over the ceiling, the pending refetches keep only their topic check (packet 153: or the
        project page check with the union of keys, `collapsed_check()`), largest first,
        until the queue is at the ceiling again (PM-88 C). With the reserve, this always ends at
        or below the ceiling unless a hand-off holds a second refetch of a subscription."""
        if self.within_ceiling():
            return
        refetches = [
            queued
            for queued in list(self._items)[self.in_flight :]
            if queued.binding is Binding.SUBSCRIPTION
            and queued.pending
            and queued.entries is None  # packet 081: a team fold never collapses
            and not queued.collapsed
            and queued.subscription is not None
        ]
        for queued in sorted(refetches, key=lambda item: item.check_cost, reverse=True):
            subscription = queued.subscription
            if subscription is None:  # the filter above keeps none of these
                continue
            self._uncount(queued)
            queued.checks = [collapsed_check(subscription.topic, queued.checks)]
            queued.collapsed = True
            self._count(queued)
            if self.within_ceiling():
                return

    def _count(self, item: Queued) -> None:
        self.bytes += item.size
        if item.revision is not None:
            self.revisioned += 1
        if item.pending:
            self.unscreened += 1
        if item.foldable:
            self.pending_items += 1
            self.pending_count += item.weight
            self.pending_bytes += item.cost
            self.pending_size += item.size

    def _uncount(self, item: Queued) -> None:
        self.bytes -= item.size
        if item.revision is not None:
            self.revisioned -= 1
        if item.pending:
            self.unscreened -= 1
        if item.foldable:
            self.pending_items -= 1
            self.pending_count -= item.weight
            self.pending_bytes -= item.cost
            self.pending_size -= item.size

    def _append(self, item: Queued) -> None:
        self._items.append(item)
        self._count(item)
        if item.checks:
            self._index[item.key] = item

    def _ready_over(self, frames: int, size: int) -> bool:
        ready = len(self._items) - self.pending_items
        return ready > frames or self.bytes - self.pending_size > size

    def over_limit(self) -> bool:
        """The whole queue is over the P limit: the writer screens before the next hand-off.
        Packet 081: only when a screen can decide something, a pending item or a team board
        frame (stale screens run again under the row lock). Team board frames alone are bounded
        by the fold ceiling, so a screen that changes nothing does not run again and again."""
        over = len(self._items) > QUEUE_FRAMES or self.bytes > QUEUE_BYTES
        return over and self.unscreened > 0

    def ready_over_limit(self) -> bool:
        """The ready items alone are over the P limit: a real slow client (R2)."""
        return self._ready_over(QUEUE_FRAMES, QUEUE_BYTES)

    def mark_screened(self, item: Queued) -> None:
        """A screen passed the item. Only an item still in the queue changes the counts."""
        if item in self:
            self._uncount(item)
            item.screened = True
            self._count(item)
        else:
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

    def supersede(self, subscription: Subscription) -> int:
        """Packet 164: remove the queued frames of `subscription` after the in-flight ones, then
        queue one standalone `view.refetch {sub}` with its topic check. Return the frames that
        went. A refetch never folds, so the subscription has exactly one pending refetch."""
        dropped = self.drop(lambda item: item.subscription is subscription)
        text = frame("view.refetch", sub=subscription.sub)
        checks = [topic_check(subscription.topic)]
        item = Queued(text, len(text.encode()), Binding.SUBSCRIPTION, subscription, checks)
        item.superseding = True
        self._append(item)
        return dropped

    def clear(self) -> int:
        count = len(self._items)
        self._items.clear()
        self._index.clear()
        self.bytes = self.pending_items = self.pending_count = self.revisioned = 0
        self.unscreened = 0
        self.pending_bytes = self.pending_size = 0
        return count

    def _forget(self, item: Queued) -> None:
        self._uncount(item)
        if self._index.get(item.key) is item:
            del self._index[item.key]


def _entries(item: Queued) -> list[tuple[Check, str]]:
    """Packet 081: the changes of a team board frame, or of a team fold, for a team fold."""
    if item.entries is not None:
        return list(item.entries)
    return [(check, item.frame) for check in item.checks]
