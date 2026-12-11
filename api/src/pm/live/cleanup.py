"""Supervised database cleanup after a close (packet 027, round 4, finding 2).

When a close request cancels a hand-off or a session read, psycopg cancels the running query: it
sends a cancel request (up to 5 seconds) and waits for the query again (up to 5 seconds). Then
SQLAlchemy discards the connection. The socket must not wait for that. So the cancelled task goes
here: the supervisor keeps a strong reference until the task ends, logs an unexpected error class,
and waits for the rest at shutdown.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)


class Cleanup:
    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[Any]] = set()

    def __len__(self) -> int:
        return len(self._tasks)

    def adopt(self, task: asyncio.Task[Any]) -> None:
        """Cancel `task` and keep it until it ends. The caller does not wait."""
        task.cancel()
        self._tasks.add(task)
        task.add_done_callback(self._ended)  # also runs for a task that is already done

    def _ended(self, task: asyncio.Task[Any]) -> None:
        self._tasks.discard(task)
        if task.cancelled():
            return
        error = task.exception()
        if error is not None:  # the error class only: a database error text can hold details
            logger.warning("Live cleanup ended with %s", type(error).__name__)

    async def drain(self, timeout: float) -> None:
        """At shutdown: wait for the running cleanup, at most `timeout` seconds."""
        if self._tasks:
            await asyncio.wait(set(self._tasks), timeout=timeout)
