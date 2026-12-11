"""The outbox purge (DEC-45.10, DEC-45.17, AT-133 outbox part, packet 026).

The API process deletes outbox rows older than 24 hours, at start-up and then every hour. The
hub cursor is in memory and far ahead of a 24-hour-old row, so the purge never removes an event
that the hub still has to read.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import Interval, delete, func, literal_column
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.models import outbox
from pm.modules.notifications.purge import run_notification_purge

logger = logging.getLogger(__name__)

# C (DEC-45.10). Exactly 24 hours: a timedelta reaches PostgreSQL as "1 day", which is 23 or 25
# hours across a daylight-saving change in the session time zone (round 4, finding 4).
RETENTION = literal_column("interval '24 hours'", Interval())
PURGE_INTERVAL_SECONDS = 3600.0  # C (DEC-45.17): every hour


async def purge_outbox(connection: AsyncConnection) -> int:
    """Delete the rows whose `created_at` is more than 24 hours before `now()`. Return the count."""
    cutoff = func.now() - RETENTION
    deleted = await connection.execute(delete(outbox).where(outbox.c.created_at < cutoff))
    return deleted.rowcount


async def run_purges(engine: AsyncEngine) -> None:
    """Purge at start-up, then every hour, until cancelled. A failed run waits for the next."""
    while True:
        try:
            async with engine.begin() as connection:
                count = await purge_outbox(connection)
            logger.info("Outbox purge deleted %d rows", count)
        except (SQLAlchemyError, OSError) as error:
            logger.warning("Outbox purge failed (%s). Next run in 1 hour", type(error).__name__)
        await run_notification_purge(engine)  # packet 031: NT-03, own transaction and log line
        await asyncio.sleep(PURGE_INTERVAL_SECONDS)
