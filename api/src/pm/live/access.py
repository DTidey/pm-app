"""The re-check of open subscriptions after an access change (AC-27 rules 17-20, packet 028).

Spec 025 section d, ARCHITECTURE.md 6.4. The watcher examines every open subscription:
- at once after `disclosure_changed`, after each `access.changed` and after each `LISTEN` connect
- when the 1-second read of `disclosure_revision` shows a new value. This is the independent
  signal: it needs neither the hub nor a `NOTIFY` (ARCHITECTURE.md 6.4, AT-102 point 3)
- after a subscribe whose snapshot revision differs from the last value read. Round 2, finding
  1: every registration is kept until an examination at or after its revision covers it, so a
  registration during a tick is never left out.

Packet 056: one examination re-checks the subscriptions of every user in one snapshot
(`actors_snapshot()`). The actors of all users are its first statement (packet 039 rule), and a
few set-based queries check every subscription. A subscription that the user can no longer read
closes with `subscription.closed {sub, reason: access}`. An inbox that the change
affected gets `view.refetch {sub}` (`pm.live.affected`). No other connection gets a frame
(AC-27 rule 14, AC-29 rule 2). The check before send stays the primary control (rule 18).

Round 2, finding 7: the closures of an examination wait until the hub has read the outbox up to
the position that the examination saw (at most 2 seconds, and never past the deadline). The
frames of the change then queue before `subscription.closed`, and each passes its own check.

Packet 077 (spec 065 section f): a role change that ends the administrator role ends the read
of hidden comment bodies. An open task subscription of that user that stays readable gets
`view.refetch {sub}` only when its task has a hidden comment (AC-29 rule 2). The client then
purges the discussion of the task.

Packet 081 (spec 065 section a): a team board subscription closes when the user no longer passes
`team.board.read`, for example after a membership removal or a team retirement. An administrator
keeps it (AC-27 rules 18 and 20). A team board that stays readable gets `view.refetch {sub}` only
when the change altered which of the team's tasks the user reads (AC-29 rule 2,
`pm.live.team_affected`). Packet 164: the places of a board also hold the projects of its
departures after its subscribe cutoff.

Packet 100 (spec 065 section f): a field retirement or restore sends `view.refetch {sub}` to an
open task page or board that stays readable only when that view showed the field (AC-29 rule 2,
`pm.live.field_affected`). The client then purges the field values of the view.

Packet 153 (spec 147 section h): a project page subscription closes when the user no longer
reads the project (`topic_check()`, AC-27 rules 17 and 18). Its queued `project.changed` frames
drain first, each with its own check. Packet 170: a project page shows project and risk/issue
fields, so it joins the field rule. A retirement or a restore of such a field refetches the pages
that showed it. A "Contributors only" mark change refetches only the pages of Portfolio viewers,
and a viewer gets no frame for a field that is already marked. Packet 165 (spec 147 section d):
a project page that stays readable gets `view.refetch {sub}` when a role change or an owner
transfer changed whether the user manages the project, so the client purges the RAG history and
the grant list (AC-29 rules 1 and 2, `pm.live.project_affected`).

Fail closed (AC-27 rule 18, P 5 seconds, round 2 finding 5): the deadline is absolute, 4 seconds
after the start of the last confirmed tick. Every read and examination is bounded by it. When it
passes unconfirmed, every connection closes with `unavailable`. With the 1-second close frame, a
connection closes within 5 seconds of the last confirmed state, so within 5 seconds of a commit
after it.
"""

from __future__ import annotations

import asyncio
import bisect
import contextlib
import logging
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Mapping
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import Integer, Select, func, literal, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import Role
from pm.live.affected import inboxes_affected
from pm.live.checks import ID_BATCH, Check, batches, topic_check
from pm.live.connection import LiveConnection
from pm.live.enums import Channel, EventType
from pm.live.fanout import only_watched, safe_event_frames
from pm.live.field_affected import views_affected
from pm.live.hub import HubEvent, HubMessage, HubSignal
from pm.live.models import outbox
from pm.live.project_affected import project_pages_affected
from pm.live.protocol import CloseReason
from pm.live.registry import LiveRegistry
from pm.live.set_checks import Pacer, permitted_many, union_stream
from pm.live.team_affected import team_boards_affected
from pm.live.topics import Subscription, Topic, TopicKind
from pm.modules.comments.models import task_comment
from pm.policy.actor import Actor
from pm.policy.models import disclosure_revision
from pm.policy.snapshot import actors_snapshot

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
FRAME_EVENTS = (
    EventType.COLUMN_CHANGED,
    EventType.TASK_CHANGED,
    EventType.TASK_LEFT_BOARD,
    EventType.PROJECT_CHANGED,  # packet 153: the project page
)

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
    # Packet 100: each task page or board and the position up to which its fields were examined
    fields_seen: list[tuple[Subscription, int]] = field(default_factory=list)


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
        """Re-check every subscription in one snapshot (packet 056). The actors of all users are
        its first statement, so every actor and every access row come from one state."""
        by_user: dict[uuid.UUID, list[Entry]] = defaultdict(list)
        for entry in entries:
            by_user[entry[0].user_id].append(entry)
        result = Examination(revision)
        async with actors_snapshot(self.engine, list(by_user)) as (connection, actors):
            result.ended_users = set(by_user) - set(actors)  # missing or suspended in the snapshot
            if not actors:
                return result
            # One snapshot: every actor has the same revision
            result.revision = next(iter(actors.values())).disclosure_revision
            # Round 3 (finding 3, rule R1): the hub wait target from this snapshot. A change
            # commits its revision and its events together, so the target covers the events of
            # every change that this snapshot shows.
            result.target = int(await connection.scalar(HIGHEST_POS) or 0)
            cursor = self._registry.position()  # the hub gave every event up to it
            decision = _Decision(connection, actors, result.target, cursor)
            await decision.examine(by_user, result)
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
        for subscription, position in result.fields_seen:
            subscription.fields_seen = max(subscription.fields_examined_up_to, position)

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
            watched = only_watched(subscription.topic)  # packet 102: a card field change
            for item in safe_event_frames(pos, event_type, payload, watched):
                if item.topic == subscription.topic:
                    connection.enqueue(item.render(subscription.sub), item.check, subscription)

    def _fail_closed(self) -> None:
        logger.warning("Live access check failed closed: connections close")
        for connection in self._registry.connections():
            connection.request_close(CloseReason.UNAVAILABLE)
        self._registered.clear()
        self._examined = None
        self._confirmed_at = asyncio.get_running_loop().time()


def _demotion(payload: Mapping[str, Any]) -> bool:
    """Packet 077: a role change from the administrator role to another role or no profile."""
    administrator = Role.SERVICE_ADMINISTRATOR.value
    return (
        payload.get("user_id") is not None
        and payload.get("from_role") == administrator
        and payload.get("to_role") != administrator
        and "to_role" in payload
    )


@dataclass
class _Decision:
    """The decision for every user, in the one examination snapshot (rule R1, packet 056)."""

    connection: AsyncConnection
    actors: Mapping[uuid.UUID, Actor]  # the enabled users of the snapshot
    highest: int  # the highest outbox position of the snapshot
    cursor: int | None  # the hub cursor when the snapshot opened
    # Packet 100: the lowest examined position of every rule, and the one read of the changes
    lowest: int | None = None
    changes: tuple[int, list[Change]] | None = None

    async def examine(self, by_user: Mapping[uuid.UUID, list[Entry]], result: Examination) -> None:
        """Close the unreadable subscriptions, and refetch the affected inboxes. Round 4
        (finding 1): the access changes come from this snapshot, after the position up to which
        each inbox was examined. A change at or before it was already decided. Packet 062: each
        loop over the subscriptions, also in `permitted_many()`, takes a step of one Pacer."""
        pacer = Pacer()
        checked, pairs = await self._checks(by_user, pacer)
        allowed = await permitted_many(self.connection, pairs, pacer)
        closing: list[Entry] = []
        drained: list[Subscription] = []  # round 2: the drain input, built in this paced loop
        inboxes: list[tuple[Entry, Actor]] = []
        pages: list[tuple[Entry, Actor]] = []  # packet 077: task pages of users who are not admins
        teams: list[tuple[Entry, Actor]] = []  # packet 081: team boards that stay readable
        # Packet 100: task pages and boards that stay readable. Packet 170: project pages too
        views: list[tuple[Entry, Actor]] = []
        projects: list[tuple[Entry, Actor]] = []  # packet 165: project pages that stay readable
        for (entry, actor), readable in zip(checked, allowed, strict=True):
            await pacer.step()
            if not readable:
                closing.append(entry)
                drained.append(entry[1])
                continue
            subscription = entry[1]
            kind = subscription.topic.kind
            # Round 3: only the rules that use `seen` lower the start of the changes read. A
            # project board and an administrator's task page never advance `seen`.
            if kind is TopicKind.USER:
                self._lower(subscription.examined_up_to)
                inboxes.append((entry, actor))
                continue
            views.append((entry, actor))
            self._lower(subscription.fields_examined_up_to)
            if kind is TopicKind.PROJECT:  # packet 165: the manager values of the page
                self._lower(subscription.examined_up_to)
                projects.append((entry, actor))
                continue
            if kind is TopicKind.TASK and not actor.is_administrator:
                self._lower(subscription.examined_up_to)
                pages.append((entry, actor))
            elif kind is TopicKind.TEAM_BOARD:
                self._lower(subscription.examined_up_to)
                teams.append((entry, actor))
        result.closures.extend(closing)
        result.drains.update(await self._frame_rows(drained, pacer))
        await self._refetch_rules(inboxes, pages, teams, views, projects, result, pacer)

    async def _checks(
        self, by_user: Mapping[uuid.UUID, list[Entry]], pacer: Pacer
    ) -> tuple[list[tuple[Entry, Actor]], list[tuple[Actor | None, Check | None]]]:
        """Packet 165 (split from examine()): each subscription of an enabled user, with its
        actor and its topic check."""
        checked: list[tuple[Entry, Actor]] = []
        pairs: list[tuple[Actor | None, Check | None]] = []
        for user_id, entries in by_user.items():
            if (actor := self.actors.get(user_id)) is None:
                continue
            for entry in entries:
                await pacer.step()
                checked.append((entry, actor))
                pairs.append((actor, topic_check(entry[1].topic)))
        return checked, pairs

    async def _refetch_rules(
        self,
        inboxes: list[tuple[Entry, Actor]],
        pages: list[tuple[Entry, Actor]],
        teams: list[tuple[Entry, Actor]],
        views: list[tuple[Entry, Actor]],
        projects: list[tuple[Entry, Actor]],
        result: Examination,
        pacer: Pacer,
    ) -> None:
        """Packet 165 (split from examine()): the refetch rules, in this order, each for the
        subscriptions that stay readable. Packet 170: the field rule runs last, so a project page
        that the manager rule refetches gets no second frame."""
        if inboxes:
            await self._refetches(inboxes, result, pacer)
        if pages:
            await self._comment_refetches(pages, result, pacer)
        if teams:
            await self._team_refetches(teams, result, pacer)
        if projects:
            await self._project_refetches(projects, result, pacer)
        if views:
            await self._field_refetches(views, result, pacer)

    def _lower(self, position: int) -> None:
        """Packet 100: the first read of the changes starts at the lowest position of all rules."""
        self.lowest = position if self.lowest is None else min(self.lowest, position)

    async def _field_refetches(
        self, views: list[tuple[Entry, Actor]], result: Examination, pacer: Pacer
    ) -> None:
        """Packet 100 (AC-29 rule 2): the task pages and boards that showed a field that retired
        or returned after the position up to which the fields of each view were examined. A view
        that another rule refetches gets no second frame. The changes come from the one read of
        the examination (`_changes_after()`). Packet 170: also the project pages, and the
        "Contributors only" changes of project and risk/issue fields for a Portfolio viewer."""
        low = views[0][0][1].fields_examined_up_to
        for entry, _actor in views:
            await pacer.step()
            low = min(low, entry[1].fields_examined_up_to)
        changes = await self._changes_after(low)
        positions = [pos for pos, _payload in changes]
        cases: list[tuple[Topic, int, bool]] = []
        pending: list[Entry] = []
        for entry, actor in views:
            await pacer.step()
            result.fields_seen.append((entry[1], self.highest))
            start = bisect.bisect_right(positions, entry[1].fields_examined_up_to)
            if start < len(changes):
                pending.append(entry)
                cases.append((entry[1].topic, start, actor.is_contributor))
        if not cases:
            return
        payloads = [payload for _pos, payload in changes]
        affected = await views_affected(self.connection, payloads, cases)
        refetched = {id(subscription) for _connection, subscription in result.refetches}
        for entry, hit in zip(pending, affected, strict=True):
            await pacer.step()
            if hit and id(entry[1]) not in refetched:
                result.refetches.append(entry)

    async def _team_refetches(
        self, teams: list[tuple[Entry, Actor]], result: Examination, pacer: Pacer
    ) -> None:
        """Packet 081 (AC-29 rule 2): the team boards whose readable tasks changed with the
        access changes after the position up to which each board was examined. The changes come
        from this snapshot, as for the inboxes (round 4, finding 1)."""
        low = teams[0][0][1].examined_up_to
        for entry, _actor in teams:
            await pacer.step()
            low = min(low, entry[1].examined_up_to)
        changes = await self._changes_after(low)
        positions = [pos for pos, _payload in changes]
        cases: list[tuple[Actor, int, uuid.UUID, int]] = []
        pending: list[tuple[Entry, int]] = []
        for entry, actor in teams:
            await pacer.step()
            result.seen.append((entry[1], self.highest))
            start = bisect.bisect_right(positions, entry[1].examined_up_to)
            if start < len(changes):
                pending.append((entry, len(cases)))
                # Packet 164: the cutoff bounds the departed places of the board
                cases.append((actor, start, entry[1].topic.id, entry[1].cutoff))
        if not cases:
            return
        payloads = [payload for _pos, payload in changes]
        affected = await team_boards_affected(self.connection, payloads, cases)
        for entry, n in pending:
            await pacer.step()
            if affected[n]:
                result.refetches.append(entry)

    async def _project_refetches(
        self, projects: list[tuple[Entry, Actor]], result: Examination, pacer: Pacer
    ) -> None:
        """Packet 165 (AC-29 rules 1 and 2): the project pages whose user gained or lost the
        manager status of the project with the access changes after the position up to which
        each page was examined. The changes come from this snapshot, as for the team boards."""
        low = projects[0][0][1].examined_up_to
        for entry, _actor in projects:
            await pacer.step()
            low = min(low, entry[1].examined_up_to)
        changes = await self._changes_after(low)
        positions = [pos for pos, _payload in changes]
        cases: list[tuple[Actor, int, uuid.UUID]] = []
        pending: list[tuple[Entry, int]] = []
        for entry, actor in projects:
            await pacer.step()
            result.seen.append((entry[1], self.highest))
            start = bisect.bisect_right(positions, entry[1].examined_up_to)
            if start < len(changes):
                pending.append((entry, len(cases)))
                cases.append((actor, start, entry[1].topic.id))
        if not cases:
            return
        payloads = [payload for _pos, payload in changes]
        affected = await project_pages_affected(self.connection, payloads, cases)
        for entry, n in pending:
            await pacer.step()
            if affected[n]:
                result.refetches.append(entry)

    async def _comment_refetches(
        self, pages: list[tuple[Entry, Actor]], result: Examination, pacer: Pacer
    ) -> None:
        """Packet 077: the task pages whose user lost the administrator role after the position
        up to which the page was examined, and whose task has a hidden comment (AC-29 rule 2).
        The changes come from this snapshot, as for the inboxes (round 4, finding 1)."""
        low = pages[0][0][1].examined_up_to
        for entry, _actor in pages:
            await pacer.step()
            low = min(low, entry[1].examined_up_to)
        demoted: dict[uuid.UUID, int] = {}  # the user and the position of the latest demotion
        for pos, payload in await self._changes_after(low):
            await pacer.step()
            if _demotion(payload):
                demoted[uuid.UUID(str(payload["user_id"]))] = pos
        candidates: list[Entry] = []
        for entry, actor in pages:
            await pacer.step()
            result.seen.append((entry[1], self.highest))
            if demoted.get(actor.user_id, 0) > entry[1].examined_up_to:
                candidates.append(entry)
        if not candidates:
            return
        hidden = await self._hidden_comment_tasks(sorted({e[1].topic.id for e in candidates}))
        for entry in candidates:
            await pacer.step()
            if entry[1].topic.id in hidden:
                result.refetches.append(entry)

    async def _hidden_comment_tasks(self, task_ids: list[uuid.UUID]) -> set[uuid.UUID]:
        """Packet 077: the tasks among `task_ids` with at least one hidden comment."""
        found: set[uuid.UUID] = set()
        for part in batches(task_ids, ID_BATCH):
            statement = (
                select(task_comment.c.task_id)
                .where(task_comment.c.task_id.in_(part), task_comment.c.hidden.is_(True))
                .distinct()
            )
            found |= set((await self.connection.execute(statement)).scalars())
        return found

    async def _refetches(
        self, inboxes: list[tuple[Entry, Actor]], result: Examination, pacer: Pacer | None = None
    ) -> None:
        """One read of the changes for every inbox. Each inbox counts only the changes after its
        own position, and each pair of a user and a change list is decided once. Round 3 (Codex
        finding 1): `changes` is in position order, so a binary search finds the first change of
        each inbox, and the user and that index name the case. The loop yields as it goes.
        Packet 062: every loop over the inboxes takes a step of `pacer`, the Pacer of examine()."""
        pacer = pacer if pacer is not None else Pacer()
        low = inboxes[0][0][1].examined_up_to
        for entry, _actor in inboxes:
            await pacer.step()
            low = min(low, entry[1].examined_up_to)
        changes = await self._changes_after(low)
        positions = [pos for pos, _payload in changes]
        cases: dict[tuple[uuid.UUID, int], int] = {}
        listed: list[tuple[Actor, int]] = []
        pending: list[tuple[Entry, int]] = []
        for entry, actor in inboxes:
            await pacer.step()
            result.seen.append((entry[1], self.highest))
            start = bisect.bisect_right(positions, entry[1].examined_up_to)
            if start == len(changes):
                continue
            key = (actor.user_id, start)
            if key not in cases:
                cases[key] = len(listed)
                listed.append((actor, start))  # round 4: an index, no copy of the changes
            pending.append((entry, cases[key]))
        if not listed:
            return
        payloads = [payload for _pos, payload in changes]
        affected = await inboxes_affected(self.connection, payloads, listed)
        for entry, n in pending:
            await pacer.step()
            if affected[n]:
                result.refetches.append(entry)

    async def _changes_after(self, low: int) -> list[Change]:
        """The access changes after `low`. Packet 100: the first read starts at `lowest`, the
        lowest position of every rule of this examination, and later rules reuse it. So the
        examination keeps one read of the changes."""
        if self.changes is None or low < self.changes[0]:
            start = min(low, self.lowest) if self.lowest is not None else low
            statement = (
                select(outbox.c.pos, outbox.c.payload)
                .where(outbox.c.event_type == EventType.ACCESS_CHANGED.value, outbox.c.pos > start)
                .order_by(outbox.c.pos)
            )
            rows = await self.connection.execute(statement)
            self.changes = (start, [(int(row.pos), row.payload) for row in rows])
        return [change for change in self.changes[1] if change[0] > low]

    async def _frame_rows(
        self, subscriptions: list[Subscription], pacer: Pacer | None = None
    ) -> dict[int, list[Row]]:
        """For each closing subscription, the frame events of its topic after the hub cursor and
        its cutoff, at most 200. A UNION ALL reads them for up to 250 subscriptions at a time.
        Packet 059: the rows stream in parts. Packet 062: the loop over the subscriptions takes
        a step of `pacer`, the Pacer of examine(), for each one."""
        pacer = pacer if pacer is not None else Pacer()
        drains: dict[int, list[Row]] = {}
        framed: list[tuple[int, Subscription]] = []  # the subscriptions of a topic with frames
        for n, subscription in enumerate(subscriptions):
            await pacer.step()
            drains[id(subscription)] = []
            if subscription.topic.kind is not TopicKind.USER:
                framed.append((n, subscription))
        branches = (  # built one part at a time (round 2, Codex finding 1)
            self._frame_statement(n, subscription) for n, subscription in framed
        )
        # Round 3: the cursor closes in this task, also after a cancel in the pacer step
        async with contextlib.aclosing(union_stream(self.connection, branches)) as parts:
            async for part in parts:
                for row in part:
                    await pacer.step()
                    found = (int(row.pos), row.event_type, row.payload)
                    drains[id(subscriptions[row.n])].append(found)
        for rows in drains.values():
            await pacer.step(len(rows) + 1)
            rows.sort(key=lambda row: row[0])
        return drains

    def _frame_statement(self, n: int, subscription: Subscription) -> Select[*tuple[Any, ...]]:
        topic = subscription.topic
        field_name = {TopicKind.TASK: "task_id", TopicKind.TEAM_BOARD: "team_id"}.get(
            topic.kind, "project_id"
        )
        low = max(self.cursor or 0, subscription.cutoff)
        return (
            select(
                literal(n, Integer).label("n"),
                outbox.c.pos,
                outbox.c.event_type,
                outbox.c.payload,
            )
            .where(
                outbox.c.pos > low,
                outbox.c.event_type.in_([event.value for event in FRAME_EVENTS]),
                outbox.c.payload[field_name].astext == str(topic.id),
            )
            .order_by(outbox.c.pos)
            .limit(DRAIN_ROWS)
        )
