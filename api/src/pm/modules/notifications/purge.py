"""The 90-day notification purge (NT-03, DEC-45.17), packet 031.

The API process runs it at start-up and every hour, with the outbox purge of packet 026
(`pm.live.purge.run_purges()`). The operator command `notifications-purge` runs the same
function. Task activity stays (NT-03).

DEC-45 build-plan condition 2: the purge publishes `notifications.changed` through the outbox in
its own transaction, one event for each recipient whose inbox showed at least one deleted row.
The event names only the recipient (AC-27 rule 13). A recipient whose deleted rows all belong to
tasks that the recipient cannot read now saw no change, so gets no event (access filter, NT-02).
A rolled-back purge publishes nothing.

Lock order (DEC-29.4): `disclosure_revision` FOR SHARE first, so the access filter is ordered
against every access change. Then the notification rows, then the outbox lock at the commit.
"""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict

from sqlalchemy import Interval, delete, exists, func, literal_column, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.enums import EventType
from pm.live.outbox import OutboxEvents, publish
from pm.modules.notifications.models import notification
from pm.modules.tasks.models import task
from pm.policy.actor import load_actor
from pm.policy.selectors import visible_tasks
from pm.policy.write import lock_disclosure_revision

logger = logging.getLogger(__name__)

# C (NT-03): 90 days, as an exact number of hours. A "90 days" interval follows the session time
# zone, so a daylight-saving change would move the cutoff by one hour (packet 026, round 4).
RETENTION = literal_column("interval '2160 hours'", Interval())


async def _deleted(connection: AsyncConnection) -> tuple[int, dict[uuid.UUID, set[uuid.UUID]]]:
    """Delete the rows older than the retention. Return the number of deleted rows and the tasks
    of the deleted rows of each recipient. The count comes from RETURNING, not the driver row
    count, which is -1 for some async statements."""
    gone = (
        delete(notification)
        .where(notification.c.created_at < func.now() - RETENTION)
        .returning(notification.c.recipient_id, notification.c.task_id)
        .cte("gone")
    )
    rows = (await connection.execute(select(gone.c.recipient_id, gone.c.task_id))).all()
    tasks: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
    for row in rows:
        tasks[row.recipient_id].add(row.task_id)
    return len(rows), tasks


async def _showed_any(
    connection: AsyncConnection, recipient_id: uuid.UUID, task_ids: set[uuid.UUID]
) -> bool:
    """True when the recipient can read at least one of the tasks now (NT-02, AC-21)."""
    actor = await load_actor(connection, recipient_id)
    if actor is None or not actor.enabled:
        return False
    readable = visible_tasks(actor).where(task.c.id.in_(sorted(task_ids)))
    return bool(await connection.scalar(select(exists(readable))))


async def purge_notifications(connection: AsyncConnection) -> tuple[int, int]:
    """Delete the notifications older than 90 days in the caller's transaction and publish the
    inbox events. Return the number of deleted rows and the number of events."""
    await lock_disclosure_revision(connection, exclusive=False)
    count, deleted = await _deleted(connection)
    events = OutboxEvents()
    for recipient_id in sorted(deleted):
        if await _showed_any(connection, recipient_id, deleted[recipient_id]):
            events.add(EventType.NOTIFICATIONS_CHANGED, {"user_id": recipient_id})
    await publish(connection, events)
    return count, len(events.items)


async def run_notification_purge(engine: AsyncEngine) -> None:
    """One run in its own transaction, for the hourly timer. A failed run logs the error class
    only (OPS-04) and waits for the next run."""
    try:
        async with engine.begin() as connection:
            count, events = await purge_notifications(connection)
        logger.info(
            "Notification purge deleted %d rows and published %d inbox events", count, events
        )
    except (SQLAlchemyError, OSError) as error:
        logger.warning("Notification purge failed (%s). Next run in 1 hour", type(error).__name__)
