"""The re-check of open subscriptions after an access change (AC-27 rules 17-20, packet 028).

Spec 025 section d, ARCHITECTURE.md 6.4. The watcher examines every open subscription:
- at once after `disclosure_changed`, after each `access.changed` and after each `LISTEN` connect
- when the 1-second read of `disclosure_revision` shows a new value. This is the independent
  signal: it needs neither the hub nor a `NOTIFY` (ARCHITECTURE.md 6.4, AT-102 point 3)
- after a subscribe whose snapshot revision differs from the last value read.

One examination re-checks the subscriptions of each user in `actor_snapshot()`: the actor is
the first statement of a REPEATABLE READ snapshot (packet 039). A subscription that the user can
no longer read closes with `subscription.closed {sub, reason: access}`. An inbox that the change
affected gets `view.refetch {sub}` (`pm.live.affected`). No other connection gets a frame
(AC-27 rule 14, AC-29 rule 2). The check before send stays the primary control (rule 18).

Fail closed (AC-27 rule 18, P 5 seconds): when no read or examination succeeds for 3 seconds,
every connection closes with `unavailable`. With the 1-second read and the 1-second close frame,
the worst case is 5 seconds.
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

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.dependencies import UnauthenticatedError
from pm.live.affected import inbox_affected
from pm.live.checks import permitted, topic_check
from pm.live.connection import LiveConnection
from pm.live.enums import Channel, EventType
from pm.live.hub import HubEvent, HubMessage, HubSignal
from pm.live.protocol import CloseReason, frame
from pm.live.registry import LiveRegistry
from pm.live.topics import Subscription, TopicKind
from pm.policy.actor import Actor
from pm.policy.models import disclosure_revision
from pm.policy.snapshot import actor_snapshot

logger = logging.getLogger(__name__)

READ_INTERVAL_SECONDS = 1.0  # P (ARCHITECTURE.md 6.4): the disclosure_revision read
READ_BOUND_SECONDS = 1.0
EXAMINE_BOUND_SECONDS = 2.0
FAIL_CLOSED_SECONDS = 3.0  # 1 s to the read + 3 s + 1 s close frame = the P 5 seconds

Entry = tuple[LiveConnection, Subscription]


@dataclass
class Examination:
    """The result of one examination. It applies only after the snapshot has ended."""

    revision: int
    closures: list[Entry] = field(default_factory=list)
    refetches: list[Entry] = field(default_factory=list)
    ended_users: set[uuid.UUID] = field(default_factory=set)


class AccessWatcher:
    def __init__(self, registry: LiveRegistry) -> None:
        self._registry = registry
        self._wake = asyncio.Event()
        self._changes: list[Mapping[str, Any]] = []  # access.changed payloads not yet examined
        self._seen: int | None = None  # the last revision value read
        self._examined: int | None = None  # the revision of the last examination snapshot
        self._failing_since: float | None = None
        registry.topics.on_subscribed = self.subscribed

    def receive(self, message: HubMessage) -> None:
        """The hub receiver. It must not block and must not raise (packet 026)."""
        if isinstance(message, HubEvent):
            if message.event_type == EventType.ACCESS_CHANGED:
                self._changes.append(message.payload)
                self._wake.set()
        elif isinstance(message, HubSignal) and message.channel is Channel.DISCLOSURE_CHANGED:
            self._wake.set()

    async def listening(self) -> None:
        """The hub listen hook: a `disclosure_changed` can be lost while `LISTEN` was down.
        It does not wait for the examination: the check before send stops every frame."""
        self._wake.set()

    def subscribed(self, revision: int) -> None:
        """An access change can commit between a subscribe snapshot and its registration."""
        if revision != self._seen:
            self._wake.set()

    async def run(self) -> None:
        """Read and examine until cancelled. A failure for 3 seconds closes every connection."""
        loop = asyncio.get_running_loop()
        while True:
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(READ_INTERVAL_SECONDS):
                    await self._wake.wait()
            woke = self._wake.is_set()
            self._wake.clear()
            if await self.tick(woke):
                self._failing_since = None
                continue
            now = loop.time()
            self._failing_since = self._failing_since or now
            if now - self._failing_since >= FAIL_CLOSED_SECONDS:
                self._fail_closed()

    async def tick(self, woke: bool) -> bool:
        """One read, and an examination when needed. Return False when it could not confirm."""
        entries = self._entries()
        if not entries:
            self._changes.clear()
            self._examined = None
            return True
        revision = await self._bounded(self._read_revision(), READ_BOUND_SECONDS)
        if revision is None:
            return False
        self._seen = revision
        if not woke and not self._changes and revision == self._examined:
            return True
        changes = list(self._changes)
        examining = self._examine(entries, changes, revision)
        result = await self._bounded(examining, EXAMINE_BOUND_SECONDS)
        if result is None:
            return False
        del self._changes[: len(changes)]
        self._examined = result.revision
        self._apply(result)
        return True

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
        async with self._registry.engine.connect() as connection:
            return int(await connection.scalar(select(disclosure_revision.c.value)) or 0)

    async def _examine(
        self, entries: list[Entry], changes: list[Mapping[str, Any]], revision: int
    ) -> Examination:
        """Re-check every subscription, one snapshot for each user. The examined revision is the
        lowest one that a snapshot saw, so a change during the run starts another run."""
        by_user: dict[uuid.UUID, list[Entry]] = defaultdict(list)
        for entry in entries:
            by_user[entry[0].user_id].append(entry)
        result = Examination(revision)
        seen: list[int] = []
        for user_id, user_entries in by_user.items():
            try:
                async with actor_snapshot(self._registry.engine, user_id) as (connection, actor):
                    seen.append(actor.disclosure_revision)
                    await _examine_user(connection, actor, user_entries, changes, result)
            except UnauthenticatedError:  # missing or suspended in the snapshot
                result.ended_users.add(user_id)
        result.revision = min(seen, default=revision)
        return result

    def _apply(self, result: Examination) -> None:
        for connection in self._registry.connections():
            if connection.user_id in result.ended_users:
                connection.request_close(CloseReason.SESSION_ENDED)
        for connection, subscription in result.closures:
            connection.close_subscription(subscription)
        for connection, subscription in result.refetches:
            if connection.subscribed(subscription):
                connection.enqueue(frame("view.refetch", sub=subscription.sub))

    def _fail_closed(self) -> None:
        logger.warning("Live access check failed closed: connections close")
        for connection in self._registry.connections():
            connection.request_close(CloseReason.UNAVAILABLE)
        self._changes.clear()
        self._examined = None
        self._failing_since = None


async def _examine_user(
    connection: AsyncConnection,
    actor: Actor,
    entries: list[Entry],
    changes: list[Mapping[str, Any]],
    result: Examination,
) -> None:
    """The re-check of one user's subscriptions, and the inbox refetch decision."""
    allowed = await permitted(connection, actor, [topic_check(s.topic) for _c, s in entries])
    inboxes: list[Entry] = []
    for entry, readable in zip(entries, allowed, strict=True):
        if not readable:
            result.closures.append(entry)
        elif entry[1].topic.kind is TopicKind.USER:
            inboxes.append(entry)
    if inboxes and changes and await inbox_affected(connection, actor, changes):
        result.refetches.extend(inboxes)
