"""Helpers for the tests of the live pools -- packets 053 and 055."""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Coroutine
from typing import Any

import pytest
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine

from live_support import close_of

# The default QueuePool of the request engine: 5 connections and 10 overflow
REQUEST_POOL_CONNECTIONS = 15

# Packet 055 (round 4 nit 1 of packet 053): the check that runs in this task. A pool event reads
# it, because SQLAlchemy runs the checkout in a greenlet with the context of the caller
CHECK: contextvars.ContextVar[str] = contextvars.ContextVar("check", default="")


@contextlib.asynccontextmanager
async def whole_pool(engine: AsyncEngine) -> AsyncIterator[None]:
    """Hold every connection of the request pool, so no request and no read gets one."""
    async with contextlib.AsyncExitStack() as stack:
        for _ in range(REQUEST_POOL_CONNECTIONS):
            await stack.enter_async_context(engine.connect())
        yield


async def still_open(client: object, seconds: float) -> None:
    """The live connection stays open for `seconds`: no close of any kind."""
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(close_of(client), seconds)  # type: ignore[arg-type]


# (checkout or checkin, monotonic time, backend PID, the check of the task)
PoolEvent = tuple[str, float, int, str]


@contextlib.contextmanager
def pool_events(engine: AsyncEngine) -> Any:
    """Record each checkout and checkin of `engine`, with the check that made it."""
    events: list[PoolEvent] = []

    def on_pool(kind: str) -> Callable[..., None]:
        def record(dbapi: Any, entry: Any, *args: Any) -> None:
            pid = entry.driver_connection.info.backend_pid if entry.driver_connection else -1
            events.append((kind, time.monotonic(), pid, CHECK.get()))

        return record

    checkout, checkin = on_pool("checkout"), on_pool("checkin")
    event.listen(engine.sync_engine, "checkout", checkout)
    event.listen(engine.sync_engine, "checkin", checkin)
    try:
        yield events
    finally:
        event.remove(engine.sync_engine, "checkout", checkout)
        event.remove(engine.sync_engine, "checkin", checkin)


def tagged[**P, T](
    name: str, real: Callable[P, Awaitable[T]]
) -> Callable[P, Coroutine[Any, Any, T]]:
    """The coroutine function `real`, with CHECK set to `name` in the task that runs it. Each
    check runs in a task of its own: the timer, the reader, a hand-off, a reconciliation query."""

    async def call(*args: P.args, **kwargs: P.kwargs) -> T:
        CHECK.set(name)
        return await real(*args, **kwargs)

    return call


async def pool_pids(engine: AsyncEngine, size: int) -> set[int]:
    """The backend PIDs of every connection of a pool of `size`, held together."""
    async with contextlib.AsyncExitStack() as stack:
        held = [await stack.enter_async_context(engine.connect()) for _ in range(size)]
        pids = set()
        for connection in held:
            pids.add(int(await connection.scalar(text("SELECT pg_backend_pid()"))))
        return pids
