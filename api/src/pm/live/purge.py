"""The hourly purges of the API process (DEC-45.10, DEC-45.17, AT-133, packets 026, 027, 031).

The API process deletes outbox rows older than 24 hours, the notifications older than 90 days
(packet 031, NT-03) and the ended sessions (packet 027), at start-up and then every hour. The hub
cursor is in memory and far ahead of a 24-hour-old row, so the purge never removes an event that
the hub still has to read. Packet 104 (spec 025 section c, ARCHITECTURE.md 5.5): the purge also
keeps every row after the cursor of the worker's jobs consumer. Packet 113: it keeps the
`field.change_requested` row of every `field_change` that is still `pending_dispatch`.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy import (
    ColumnElement,
    Interval,
    Text,
    cast,
    delete,
    exists,
    func,
    literal_column,
    or_,
    select,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.sessions import SessionLimits, purge_ended_sessions
from pm.live.enums import EventType
from pm.live.models import outbox
from pm.live.stats import LiveStats
from pm.modules.fields.enums import ChangeState
from pm.modules.fields.models import field_change
from pm.modules.notifications.purge import purge_notifications
from pm.worker.models import JOBS_CONSUMER, outbox_relay_progress

logger = logging.getLogger(__name__)

# C (DEC-45.10). Exactly 24 hours: a timedelta reaches PostgreSQL as "1 day", which is 23 or 25
# hours across a daylight-saving change in the session time zone (round 4, finding 4).
RETENTION = literal_column("interval '24 hours'", Interval())
PURGE_INTERVAL_SECONDS = 3600.0  # C (DEC-45.17): every hour


async def purge_outbox(connection: AsyncConnection) -> int:
    """Delete the rows whose `created_at` is more than 24 hours before `now()` and that the jobs
    consumer passed. Return the count.

    The jobs consumer exists once the worker created its cursor row. Until then, the 24-hour rule
    alone applies, as before the worker (P, spec 025 section c).

    Packet 113: a `field.change_requested` row stays while its change is `pending_dispatch`. Only
    the relay dispatches that change, from this row (spec 065 section g, step 2).
    """
    cutoff = func.now() - RETENTION
    jobs = outbox_relay_progress.c.consumer == JOBS_CONSUMER
    cursor = select(outbox_relay_progress.c.last_pos).where(jobs).scalar_subquery()
    passed = or_(~exists().where(jobs), outbox.c.pos <= cursor)
    statement = delete(outbox).where(outbox.c.created_at < cutoff, passed, ~_pending_request())
    deleted = await connection.execute(statement)
    return deleted.rowcount


def _pending_request() -> ColumnElement[bool]:
    """The row is the request event of a `pending_dispatch` change. The IDs compare as text, so a
    malformed `change_id` matches nothing and raises no cast error."""
    return exists().where(
        outbox.c.event_type == EventType.FIELD_CHANGE_REQUESTED.value,
        field_change.c.state == ChangeState.PENDING_DISPATCH.value,
        cast(field_change.c.id, Text) == outbox.c.payload["change_id"].astext,
    )


async def _run_purge(
    engine: AsyncEngine,
    stats: LiveStats,
    name: str,
    purge: Callable[[AsyncConnection], Awaitable[int | tuple[int, int]]],
) -> None:
    """One purge in its own transaction. A failure is logged and does not stop the other purges.
    A purge that also publishes inbox events (packet 031) returns the rows and the events."""
    key = name.lower().replace(" ", "_").replace("-", "_")  # the summary line key
    try:
        async with engine.begin() as connection:
            result = await purge(connection)
    except (SQLAlchemyError, OSError) as error:
        stats.record_run(key, None)
        logger.warning("%s failed (%s). Next run in 1 hour", name, type(error).__name__)
        return
    if isinstance(result, tuple):
        count, events = result
        logger.info("%s deleted %d rows and published %d inbox events", name, count, events)
    else:
        count = result
        logger.info("%s deleted %d rows", name, count)
    stats.record_run(key, count)


async def run_purges(engine: AsyncEngine, limits: SessionLimits, stats: LiveStats) -> None:
    """Purge at start-up, then every hour, until cancelled. A failed run waits for the next."""

    async def ended_sessions(connection: AsyncConnection) -> int:
        return await purge_ended_sessions(connection, limits)

    while True:
        await _run_purge(engine, stats, "Outbox purge", purge_outbox)
        await _run_purge(engine, stats, "Notification purge", purge_notifications)  # packet 031
        await _run_purge(engine, stats, "Ended-session purge", ended_sessions)  # packet 027
        await asyncio.sleep(PURGE_INTERVAL_SECONDS)
