"""The live background tasks of the API process (DEC-45.3, DEC-45.17, packet 026).

The API lifespan starts the hub and the hourly purge timer, and cancels both at shutdown. One
API replica runs them (DEC-28.6).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine

from pm.live.hub import LiveHub
from pm.live.purge import run_purges

logger = logging.getLogger(__name__)


def _report_failure(task: asyncio.Task[None]) -> None:
    """A background task that ends with an error other than a cancel is a defect: log it."""
    if not task.cancelled() and task.exception() is not None:
        logger.error("Live task %s stopped", task.get_name(), exc_info=task.exception())


@contextlib.asynccontextmanager
async def live_tasks(engine: AsyncEngine, hub: LiveHub) -> AsyncIterator[None]:
    """Run the hub and the outbox purge while the context is open."""
    tasks = [
        asyncio.create_task(hub.run(), name="live-hub"),
        asyncio.create_task(run_purges(engine), name="outbox-purge"),
    ]
    for task in tasks:
        task.add_done_callback(_report_failure)
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
