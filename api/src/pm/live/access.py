"""The re-check of open subscriptions after an access change (AC-27 rules 17-20, packet 028).

Spec 025 section d, ARCHITECTURE.md 6.4. The watcher examines every open subscription:
- at once after `disclosure_changed`, after each `access.changed` and after each `LISTEN` connect
- when the 1-second read of `disclosure_revision` shows a new value. This is the independent
  signal: it needs neither the hub nor a `NOTIFY` (ARCHITECTURE.md 6.4, AT-102 point 3)
- after a subscribe whose snapshot revision differs from the last value read. Round 2, finding
  1: every registration is kept until an examination at or after its revision covers it, so a
  registration during a tick is never left out.

One examination re-checks the subscriptions of each user in `actor_snapshot()`: the actor is
the first statement of a REPEATABLE READ snapshot (packet 039). A subscription that the user can
no longer read closes with `subscription.closed {sub, reason: access}`. An inbox that the change
affected gets `view.refetch {sub}` (`pm.live.affected`). No other connection gets a frame
(AC-27 rule 14, AC-29 rule 2). The check before send stays the primary control (rule 18).

Round 2, finding 7: the closures of an examination wait until the hub has read the outbox up to
the position that the examination saw (at most 2 seconds, and never past the deadline). The
frames of the change then queue before `subscription.closed`, and each passes its own check.

Fail closed (AC-27 rule 18, P 5 seconds, round 2 finding 5): the deadline is absolute, 4 seconds
after the start of the last confirmed tick. Every read and examination is bounded by it. When it
passes unconfirmed, every connection closes with `unavailable`. With the 1-second close frame, a
connection closes within 5 seconds of the last confirmed state, so within 5 seconds of a commit
after it.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Mapping
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.dependencies import UnauthenticatedError
from pm.live.affected import inbox_affected
from pm.live.checks import permitted, topic_check
from pm.live.connection import LiveConnection
from pm.live.enums import Channel, EventType
from pm.live.fanout import safe_event_frames
from pm.live.hub import HubEvent, HubMessage, HubSignal
from pm.live.models import outbox
from pm.live.protocol import CloseReason
from pm.live.registry import LiveRegistry
from pm.live.topics import Subscription, TopicKind
from pm.policy.actor import Actor
from pm.policy.models import disclosure_revision
from pm.policy.snapshot import actor_snapshot

logger = logging.getLogger(__name__)

READ_INTERVAL_SECONDS = 1.0  # P (ARCHITECTURE.md 6.4): the disclosure_revision read
READ_BOUND_SECONDS = 1.0
EXAMINE_BOUND_SECONDS = 2.0
HUB_WAIT_SECONDS = 2.0  # round 2, finding 7: the closures wait this long for the hub at most
FAIL_CLOSED_SECONDS = 4.0  # from the last confirmed state, + the 1-second close frame = P 5 s
MIN_BOUND_SECONDS = 0.01
HIGHEST_POS = select(func.coalesce(func.max(outbox.c.pos), 0))
CLOSURE_DELIVERY_SECONDS = 2.0  # round 4 (finding 6): the delivery deadline of a closure
DRAIN_ROWS = 200  # round 4 (finding 5): the queued scope events of one closure, at most
FRAME_EVENTS = (EventType.COLUMN_CHANGED, EventType.TASK_CHANGED, EventType.TASK_LEFT_BOARD)

Entry = tuple[LiveConnection, Subscription]


@dataclass
class Examination:
    """The result of one examination. It applies only after the snapshot has ended."""

    revision: int
    closures: list[Entry] = field(default_factory=list)
    refetches: list[Entry] = field(default_factory=list)
    ended_users: set[uuid.UUID] = field(default_factory=set)
    # Round 3 (finding 3, rule R1): the highest outbox position that the decision snapshots saw
    target: int = 0
    # Round 4 (finding 1): each inbox subscription and the position up to which it was examined
    seen: list[tuple[Subscription, int]] = field(default_factory=list)
    # Round 4 (finding 5): the committed frame events of each closing subscription, from the
    # decision snapshot, after the hub cursor of that moment
    drains: dict[int, list[Row]] = field(default_factory=dict)


# An access.changed row of the outbox: its position and its payload (round 4, finding 1)
Change = tuple[int, Mapping[str, Any]]
Row = tuple[int, str, Mapping[str, Any]]


class AccessWatcher:
    def __init__(self, registry: LiveRegistry, engine: AsyncEngine | None = None) -> None:
        self._registry = registry
        # Packet 053: the engine of every read of the watcher. The application gives it the pool
        # of the live checks (`create_live_check_engine()`), so requests cannot take it.
        self.engine = engine if engine is not None else registry.engine
        self._wake = asyncio.Event()
        self._seen: int | None = None  # the last revision value read
        self._examined: int | None = None  # the revision of the last examination snapshot
        self._registered: list[Subscription] = []  # registrations not yet covered (round 2)
        self._confirmed_at: float | None = None  # the start of the last confirmed tick
        registry.topics.on_subscribed = self.subscribed

    def receive(self, message: HubMessage) -> None:
        """The hub receiver. It must not block and must not raise (packet 026)."""
        if isinstance(message, HubEvent):
            if message.event_type == EventType.ACCESS_CHANGED:
                # Round 4 (finding 1): only a wake. The examination reads the changes in its
                # decision snapshot, so no copy from before the snapshot is used.
                self._wake.set()
        elif isinstance(message, HubSignal) and message.channel is Channel.DISCLOSURE_CHANGED:
            self._wake.set()

    async def listening(self) -> None:
        """The hub listen hook: a `disclosure_changed` can be lost while `LISTEN` was down.
        It does not wait for the examination: the check before send stops every frame."""
        self._wake.set()

    def subscribed(self, subscription: Subscription) -> None:
        """An access change can commit between a subscribe snapshot and its registration. The
        registration stays pending until an examination covers it (round 2, finding 1)."""
        self._registered.append(subscription)
        if subscription.revision != self._seen:
            self._wake.set()

    def _deadline(self) -> float:
        confirmed = self._confirmed_at if self._confirmed_at is not None else 0.0
        return confirmed + FAIL_CLOSED_SECONDS

    def _bound(self, seconds: float) -> float:
        """A step bound that never passes the fail-closed deadline (round 2, finding 5)."""
        left = self._deadline() - asyncio.get_running_loop().time()
        return max(MIN_BOUND_SECONDS, min(seconds, left))

    async def run(self) -> None:
        """Read and examine until cancelled. An unconfirmed deadline closes every connection."""
        loop = asyncio.get_running_loop()
        self._confirmed_at = loop.time()
        while True:
            wait = max(0.0, min(READ_INTERVAL_SECONDS, self._deadline() - loop.time()))
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(wait):
                    await self._wake.wait()
            woke = self._wake.is_set()
            self._wake.clear()
            started = loop.time()
            if await self.tick(woke):
                self._confirmed_at = started
            elif loop.time() >= self._deadline():
                self._fail_closed()

    async def tick(self, woke: bool) -> bool:
        """One read, and an examination when needed. Return False when it could not confirm."""
        if not self._entries():
            self._registered.clear()
            self._examined = None
            return True
        revision = await self._bounded(self._read_revision(), self._bound(READ_BOUND_SECONDS))
        if revision is None:
            return False
        self._seen = revision
        # After the read: every registration before it is in `entries` (round 2, finding 1)
        entries = self._entries()
        registered = len(self._registered)
        stale = any(item.revision < revision for item in self._registered[:registered])
        if not (woke or stale or revision != self._examined):
            del self._registered[:registered]
            return True
        examining = self._examine(entries, revision)
        result = await self._bounded(examining, self._bound(EXAMINE_BOUND_SECONDS))
        if result is None:
            return False
        await self._await_hub(result.target)
        del self._registered[:registered]
        self._examined = result.revision
        self._apply(result)
        return True

    async def _await_hub(self, target: int) -> None:
        """Round 2, finding 7: wait until the hub has given the events up to `target`, so the
        frames of the change queue before the closures. Bounded by 2 seconds and the deadline.
        A hub that does not run (no cursor) is not waited for."""
        loop = asyncio.get_running_loop()
        end = loop.time() + self._bound(HUB_WAIT_SECONDS)
        while loop.time() < end:
            position = self._registry.position()
            if position is None or position >= target:
                return
            await asyncio.sleep(0.02)

    def _entries(self) -> list[Entry]:
        return [
            (connection, subscription)
            for connection in self._registry.connections()
            if not connection.closing
            for subscription in connection.subscriptions.values()
        ]

    async def _bounded[T](self, work: Awaitable[T], seconds: float) -> T | None:
        """The result of `work`, or None after a failure or the bound. A late query ends in the
        supervised cleanup, so the watcher never waits for a cancel (packet 027, round 4)."""
        running = asyncio.ensure_future(work)
        try:
            await asyncio.wait({running}, timeout=seconds)
        finally:
            if not running.done():
                self._registry.cleanup.adopt(running)
        if not running.done() or running.cancelled():
            return None
        error = running.exception()
        if error is None:
            return running.result()
        if not isinstance(error, SQLAlchemyError | OSError):  # a defect: log it, fail closed
            logger.error("Live access check stopped", exc_info=error)
        return None

    async def _read_revision(self) -> int:
        """The disclosure revision. It only decides whether an examination runs. Round 3: the
        hub wait target comes from the examination snapshots, not from here (rule R1)."""
        async with self.engine.connect() as connection:
            return int(await connection.scalar(select(disclosure_revision.c.value)) or 0)

    async def _examine(self, entries: list[Entry], revision: int) -> Examination:
        """Re-check every subscription, one snapshot for each user. The examined revision is the
        lowest one that a snapshot saw, so a change during the run starts another run."""
        by_user: dict[uuid.UUID, list[Entry]] = defaultdict(list)
        for entry in entries:
            by_user[entry[0].user_id].append(entry)
        result = Examination(revision)
        seen: list[int] = []
        for user_id, user_entries in by_user.items():
            try:
                async with actor_snapshot(self.engine, user_id) as (connection, actor):
                    seen.append(actor.disclosure_revision)
                    # Round 3 (finding 3, rule R1): the hub wait target from this snapshot. A
                    # change commits its revision and its events together, so the target covers
                    # the events of every change that this snapshot shows.
                    highest = int(await connection.scalar(HIGHEST_POS) or 0)
                    result.target = max(result.target, highest)
                    cursor = self._registry.position()  # the hub gave every event up to it
                    decision = _Decision(connection, actor, highest, cursor)
                    await decision.examine(user_entries, result)
            except UnauthenticatedError:  # missing or suspended in the snapshot
                result.ended_users.add(user_id)
        result.revision = min(seen, default=revision)
        return result

    def _apply(self, result: Examination) -> None:
        """Synchronous (rule R1): the hub cursor read here is the cursor of every step."""
        deadline = asyncio.get_running_loop().time() + CLOSURE_DELIVERY_SECONDS
        for connection in self._registry.connections():
            if connection.user_id in result.ended_users:
                connection.request_close(CloseReason.SESSION_ENDED)
        for connection, subscription in result.closures:
            self._drain(connection, subscription, result.drains.get(id(subscription), []))
            connection.close_subscription(subscription, deadline)
        for connection, subscription in result.refetches:
            connection.refetch(subscription)  # round 2, finding 3: bound to the subscription
        for subscription, position in result.seen:
            subscription.seen = max(subscription.examined_up_to, position)

    def _drain(
        self, connection: LiveConnection, subscription: Subscription, rows: list[Row]
    ) -> None:
        """Round 4 (finding 5): queue the committed frame events of a closing subscription that
        the hub has not given yet. The hub gives them later to no one, because the subscription
        leaves the index now, so each event reaches it once. Each frame keeps its check."""
        position = self._registry.position() or 0
        for pos, event_type, payload in rows:
            if pos <= position or pos <= subscription.cutoff:
                continue  # the hub gave it while the subscription was in the index
            # PM-88 C (finding 1): the validation and the safe parse of the hub fan-out
            for item in safe_event_frames(pos, event_type, payload):
                if item.topic == subscription.topic:
                    connection.enqueue(item.render(subscription.sub), item.check, subscription)

    def _fail_closed(self) -> None:
        logger.warning("Live access check failed closed: connections close")
        for connection in self._registry.connections():
            connection.request_close(CloseReason.UNAVAILABLE)
        self._registered.clear()
        self._examined = None
        self._confirmed_at = asyncio.get_running_loop().time()


@dataclass
class _Decision:
    """The decision for one user, in that user's snapshot (rule R1)."""

    connection: AsyncConnection
    actor: Actor
    highest: int  # the highest outbox position of the snapshot
    cursor: int | None  # the hub cursor when the snapshot opened

    async def examine(self, entries: list[Entry], result: Examination) -> None:
        """Close the unreadable subscriptions, and refetch the affected inboxes. Round 4
        (finding 1): the access changes come from this snapshot, after the position up to which
        each inbox was examined. A change at or before it was already decided."""
        subscriptions = [subscription for _c, subscription in entries]
        allowed = await permitted(
            self.connection, self.actor, [topic_check(s.topic) for s in subscriptions]
        )
        inboxes = [
            entry
            for entry, readable in zip(entries, allowed, strict=True)
            if readable and entry[1].topic.kind is TopicKind.USER
        ]
        for entry, readable in zip(entries, allowed, strict=True):
            if not readable:
                result.closures.append(entry)
                result.drains[id(entry[1])] = await self._frame_rows(entry[1])
        if inboxes:
            await self._refetches(inboxes, result)

    async def _refetches(self, inboxes: list[Entry], result: Examination) -> None:
        low = min(entry[1].examined_up_to for entry in inboxes)
        changes = await self._changes_after(low)
        decided: dict[tuple[int, ...], bool] = {}
        for entry in inboxes:
            result.seen.append((entry[1], self.highest))
            after = tuple(n for n, (pos, _p) in enumerate(changes) if pos > entry[1].examined_up_to)
            if not after:
                continue
            if after not in decided:
                payloads = [changes[n][1] for n in after]
                decided[after] = await inbox_affected(self.connection, self.actor, payloads)
            if decided[after]:
                result.refetches.append(entry)

    async def _changes_after(self, low: int) -> list[Change]:
        statement = (
            select(outbox.c.pos, outbox.c.payload)
            .where(outbox.c.event_type == EventType.ACCESS_CHANGED.value, outbox.c.pos > low)
            .order_by(outbox.c.pos)
        )
        rows = await self.connection.execute(statement)
        return [(int(row.pos), row.payload) for row in rows]

    async def _frame_rows(self, subscription: Subscription) -> list[Row]:
        """The frame events of the topic after the hub cursor and the cutoff, at most 200."""
        topic = subscription.topic
        if topic.kind is TopicKind.USER:
            return []
        field_name = "task_id" if topic.kind is TopicKind.TASK else "project_id"
        low = max(self.cursor or 0, subscription.cutoff)
        statement = (
            select(outbox.c.pos, outbox.c.event_type, outbox.c.payload)
            .where(
                outbox.c.pos > low,
                outbox.c.event_type.in_([event.value for event in FRAME_EVENTS]),
                outbox.c.payload[field_name].astext == str(topic.id),
            )
            .order_by(outbox.c.pos)
            .limit(DRAIN_ROWS)
        )
        rows = await self.connection.execute(statement)
        return [(int(row.pos), row.event_type, row.payload) for row in rows]
