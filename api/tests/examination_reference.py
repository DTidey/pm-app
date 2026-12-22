"""A frozen copy of the per-user access examination before packet 056 (test reference only).

The equivalence test runs this copy and `AccessWatcher._examine()` on the same data and compares
the results. The code is the code of `pm.live.access` and `pm.live.affected` at `8c734e0`:
one `actor_snapshot()` for each user, `permitted()` for one actor and `inbox_affected()`.

Packet 077 adds one rule to both: after a downgrade of an administrator, an open task page whose
task has a hidden comment gets `view.refetch`. The copy decides it per user, one task at a time.
The watcher records the task pages after every inbox, so the copy does the same.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.dependencies import UnauthenticatedError
from pm.auth.models import Role
from pm.live.access import (
    DRAIN_ROWS,
    FRAME_EVENTS,
    HIGHEST_POS,
    Change,
    Entry,
    Examination,
    Row,
)
from pm.live.affected import Change as Payload
from pm.live.affected import _Before
from pm.live.checks import Scope, permitted, topic_check
from pm.live.enums import EventType
from pm.live.models import outbox
from pm.live.topics import Subscription, TopicKind
from pm.modules.comments.models import task_comment
from pm.modules.notifications.models import notification
from pm.modules.tasks.models import task
from pm.modules.teams.models import team, team_membership
from pm.policy.actor import Actor
from pm.policy.selectors import scope_visible, visible_tasks
from pm.policy.snapshot import actor_snapshot


async def _start(connection: AsyncConnection, actor: Actor, changes: Sequence[Payload]) -> _Before:
    """The current state, with the retired teams among the memberships and the changes."""
    members = set(
        (
            await connection.execute(
                select(team_membership.c.team_id).where(team_membership.c.user_id == actor.user_id)
            )
        ).scalars()
    )
    named = {uuid.UUID(change["team_id"]) for change in changes if change.get("team_id")}
    candidates = sorted(members | named)
    retired = set(
        (
            await connection.execute(
                select(team.c.id).where(team.c.id.in_(candidates), team.c.retired.is_(True))
            )
        ).scalars()
    )
    return _Before(actor.role, members, retired)


async def _readable(
    connection: AsyncConnection, actor: Actor | None, task_ids: set[uuid.UUID]
) -> set[uuid.UUID]:
    if actor is None or not task_ids:
        return set()
    statement = (
        visible_tasks(actor).with_only_columns(task.c.id).where(task.c.id.in_(sorted(task_ids)))
    )
    return set((await connection.execute(statement)).scalars())


async def _readable_in_scopes(
    connection: AsyncConnection, actor: Actor | None, scopes: dict[uuid.UUID, Scope]
) -> set[uuid.UUID]:
    if actor is None or not scopes:
        return set()
    ordered = sorted(scopes)
    conditions = [
        scope_visible(actor, scopes[task_id].project_id, scopes[task_id].team_id).label(f"s{n}")
        for n, task_id in enumerate(ordered)
    ]
    row = (await connection.execute(select(*conditions))).one()
    return {task_id for task_id, readable in zip(ordered, row, strict=True) if readable}


async def inbox_affected(
    connection: AsyncConnection, actor: Actor, changes: Sequence[Payload]
) -> bool:
    """True when the changes, undone together, change the readability of a notification of the
    actor. One snapshot gives both states."""
    rows = set(
        (
            await connection.execute(
                select(notification.c.task_id)
                .where(notification.c.recipient_id == actor.user_id)
                .distinct()
            )
        ).scalars()
    )
    if not rows:
        return False
    before = await _start(connection, actor, changes)
    retired_now = set(before.retired)
    for change in reversed(changes):
        before.undo(actor, change)
    before_actor = before.actor(actor, retired_now)
    moved = {task_id: scope for task_id, scope in before.scopes.items() if task_id in rows}
    then = await _readable(connection, before_actor, rows - set(moved))
    then |= await _readable_in_scopes(connection, before_actor, moved)
    return then != await _readable(connection, actor, rows)


async def examine_per_user(
    engine: AsyncEngine, position: Callable[[], int | None], entries: list[Entry], revision: int
) -> Examination:
    """Re-check every subscription, one snapshot for each user. The examined revision is the
    lowest one that a snapshot saw, so a change during the run starts another run."""
    by_user: dict[uuid.UUID, list[Entry]] = defaultdict(list)
    for entry in entries:
        by_user[entry[0].user_id].append(entry)
    result = Examination(revision)
    pages = Examination(revision)  # packet 077: the task page decisions, added after the inboxes
    seen: list[int] = []
    for user_id, user_entries in by_user.items():
        try:
            async with actor_snapshot(engine, user_id) as (connection, actor):
                seen.append(actor.disclosure_revision)
                # Round 3 (finding 3, rule R1): the hub wait target from this snapshot. A
                # change commits its revision and its events together, so the target covers
                # the events of every change that this snapshot shows.
                highest = int(await connection.scalar(HIGHEST_POS) or 0)
                result.target = max(result.target, highest)
                cursor = position()  # the hub gave every event up to it
                decision = _UserDecision(connection, actor, highest, cursor)
                await decision.examine(user_entries, result)
                await decision.task_pages(user_entries, pages)
        except UnauthenticatedError:  # missing or suspended in the snapshot
            result.ended_users.add(user_id)
    result.revision = min(seen, default=revision)
    result.seen.extend(pages.seen)
    result.refetches.extend(pages.refetches)
    return result


@dataclass
class _UserDecision:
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

    async def task_pages(self, entries: list[Entry], result: Examination) -> None:
        """Packet 077: a readable task page of a user who is not an administrator now, after a
        change from the administrator role, gets `view.refetch` when its task has a hidden
        comment."""
        if self.actor.is_administrator:
            return
        topics = [entry[1].topic for entry in entries]
        allowed = await permitted(self.connection, self.actor, [topic_check(t) for t in topics])
        pages = [
            entry
            for entry, readable in zip(entries, allowed, strict=True)
            if readable and entry[1].topic.kind is TopicKind.TASK
        ]
        if not pages:
            return
        changes = await self._changes_after(min(entry[1].examined_up_to for entry in pages))
        administrator = Role.SERVICE_ADMINISTRATOR.value
        for entry in pages:
            result.seen.append((entry[1], self.highest))
            demoted = any(
                pos > entry[1].examined_up_to
                and payload.get("user_id") == str(self.actor.user_id)
                and payload.get("from_role") == administrator
                and "to_role" in payload
                and payload.get("to_role") != administrator
                for pos, payload in changes
            )
            hidden = select(task_comment.c.id).where(
                task_comment.c.task_id == entry[1].topic.id, task_comment.c.hidden.is_(True)
            )
            if demoted and await self.connection.scalar(hidden.limit(1)) is not None:
                result.refetches.append(entry)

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
