"""Mark read and Mark all read (NT-03, AC-21), packet 031.

Both run as protected writes (DEC-37.9): `run_protected_write()` takes `disclosure_revision` FOR
SHARE and reloads the actor, so the task access check is ordered against every access change
(AC-28). They lock no project and no task row: the access check reads `visible_tasks()` only. The
only row lock is the notification row of the UPDATE, so the DEC-29.4 order does not change.

The runtime role may change `read_at` only (migration 0008). A change that marks at least one row
adds `notifications.changed` for the actor through the event collector (spec 025, section f), so
other tabs of the same user can reload the count when packet 032 delivers it. A mark that changes
nothing publishes nothing.

Packet 077 (spec 065 section c): both marks use `own_supported()`, so a row of an action that this
image cannot show is never marked read.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Select, func, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.enums import EventType
from pm.modules.notifications.inbox import authorize_inbox, own_supported
from pm.modules.notifications.models import notification
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.write import WriteAuthority, run_protected_write


async def _mark(
    connection: AsyncConnection, authority: WriteAuthority, rows: Select[tuple[object, ...]]
) -> int:
    """Set `read_at` on the unread rows among `rows` (a select of notification IDs). Publish one
    event when any row changed."""
    marked = await connection.execute(
        update(notification)
        .where(notification.c.id.in_(rows.scalar_subquery()), notification.c.read_at.is_(None))
        .values(read_at=func.now())
        .returning(notification.c.id)
    )
    count = len(marked.all())
    if count:
        authority.events.add(EventType.NOTIFICATIONS_CHANGED, {"user_id": authority.actor.user_id})
    return count


async def mark_read(engine: AsyncEngine, actor: Actor, notification_id: uuid.UUID) -> None:
    """One row. A missing row, another person's row and a row of an unreadable task give the same
    404 (AC-21, NT-02). A row that is already read keeps its first `read_at`."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
        authorize_inbox(authority.actor)
        mine = own_supported(authority.actor).where(notification.c.id == notification_id)
        if await connection.scalar(mine) is None:
            raise NotFoundError()
        await _mark(connection, authority, mine)

    await run_protected_write(engine, actor.user_id, {}, work)


async def mark_all_read(engine: AsyncEngine, actor: Actor) -> None:
    """NT-03: every notification that the actor can read now, at the statement snapshot. A row
    that commits after the statement starts stays unread. A row of an unreadable task stays as
    it is: it shows nothing and counts nothing until the access returns (NT-02)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
        authorize_inbox(authority.actor)
        await _mark(connection, authority, own_supported(authority.actor))

    await run_protected_write(engine, actor.user_id, {}, work)
