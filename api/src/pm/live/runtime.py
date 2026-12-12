"""The live background tasks of the API process (DEC-45.3, DEC-45.13, DEC-45.17).

The API lifespan starts the hub, the hourly purges (packet 026), the session reconciliation and
the summary log line (packet 027) and the access watcher (packet 028), and cancels them at
shutdown. One API replica runs them (DEC-28.6).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator

from sqlalchemy.exc import SQLAlchemyError

from pm.live.access import AccessWatcher
from pm.live.hub import LiveHub
from pm.live.purge import run_purges
from pm.live.registry import LiveRegistry

logger = logging.getLogger(__name__)

SUMMARY_SECONDS = 60.0  # C (DEC-45.13): one summary line every 60 seconds
CLEANUP_DRAIN_SECONDS = 11.0  # psycopg needs up to 10 seconds to end a cancelled query


def _report_failure(task: asyncio.Task[None]) -> None:
    """A background task that ends with an error other than a cancel is a defect: log it."""
    if not task.cancelled() and task.exception() is not None:
        logger.error("Live task %s stopped", task.get_name(), exc_info=task.exception())


async def run_summary(registry: LiveRegistry, hub: LiveHub) -> None:
    """Log the summary line every 60 seconds (spec 025 section h). Counts and reasons only."""
    while True:
        await asyncio.sleep(SUMMARY_SECONDS)
        try:
            lag = await hub.lag_seconds()
        except SQLAlchemyError, OSError:
            lag = None
        logger.info(registry.stats.summary(len(registry), hub.listening, lag))


@contextlib.asynccontextmanager
async def live_tasks(
    registry: LiveRegistry, hub: LiveHub, watcher: AccessWatcher | None = None
) -> AsyncIterator[None]:
    """Run the hub, the purges, the reconciliation, the summary and the access watcher while the
    context is open."""
    tasks = [
        asyncio.create_task(hub.run(), name="live-hub"),
        asyncio.create_task(
            run_purges(registry.engine, registry.limits, registry.stats), name="purges"
        ),
        asyncio.create_task(registry.run_reconciliation(), name="live-reconciliation"),
        asyncio.create_task(run_summary(registry, hub), name="live-summary"),
    ]
    if watcher is not None:
        tasks.append(asyncio.create_task(watcher.run(), name="live-access"))
    for task in tasks:
        task.add_done_callback(_report_failure)
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await registry.cleanup.drain(CLEANUP_DRAIN_SECONDS)
