"""Wait for a lock wait of a known holder -- packet 052.

The holder is the backend that the test paused or that the test drives itself. The wait checks
`pg_blocking_pids()`, so a lock wait of another backend does not satisfy it. The bound is a total
time, database calls included, so a slow runner cannot stretch the poll past a hold.
"""

from __future__ import annotations

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

BLOCKED_BY = "SELECT count(*) FROM pg_stat_activity WHERE :pid = ANY(pg_blocking_pids(pid))"
WAIT_SECONDS = 10.0


async def backend_pid(connection: AsyncConnection) -> int:
    """The backend PID of the transaction on `connection`."""
    return int(await connection.scalar(text("SELECT pg_backend_pid()")))


async def wait_until_blocked_by(engine: AsyncEngine, pid: int) -> None:
    """Wait until some backend waits for a lock that the backend `pid` holds, at most
    WAIT_SECONDS in total."""
    try:
        async with asyncio.timeout(WAIT_SECONDS):
            while True:
                async with engine.connect() as connection:
                    if await connection.scalar(text(BLOCKED_BY), {"pid": pid}):
                        return
                await asyncio.sleep(0.05)  # a poll interval, not an ordering sleep
    except TimeoutError:
        raise AssertionError(f"no backend waited for a lock of backend {pid}") from None
