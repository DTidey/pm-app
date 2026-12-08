"""Helpers for the outbox and live hub tests -- packet 026-outbox-hub.

The outbox has no foreign key, so `clean_identity` does not empty it. Each test reads only the
rows after the highest `pos` that it saw first. The checks read on the owner role.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator
from typing import Any

import psycopg
from psycopg import sql
from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import value
from pm.db.engine import driver_connect_args
from pm.live.hub import HubMessage, LiveHub

WAIT_SECONDS = 10.0


async def highest_pos(engine: AsyncEngine) -> int:
    return int(await value(engine, "SELECT coalesce(max(pos), 0) FROM outbox"))


async def outbox_after(engine: AsyncEngine, pos: int) -> list[dict[str, Any]]:
    """The rows after `pos`, in `pos` order: `pos`, `event_type` and `payload`."""
    rows = await value(
        engine,
        "SELECT coalesce(json_agg(json_build_object("
        "'pos', pos, 'event_type', event_type, 'payload', payload) ORDER BY pos), '[]')"
        " FROM outbox WHERE pos > :pos",
        pos=pos,
    )
    found: list[dict[str, Any]] = rows
    return found


async def types_after(engine: AsyncEngine, pos: int) -> list[str]:
    return [row["event_type"] for row in await outbox_after(engine, pos)]


def libpq_url(url: str) -> str:
    """A SQLAlchemy psycopg URL as a libpq URL."""
    return make_url(url).set(drivername="postgresql").render_as_string(hide_password=False)


@contextlib.asynccontextmanager
async def listener(url: str, *channels: str) -> AsyncIterator[psycopg.AsyncConnection[Any]]:
    """A test connection that listens on `channels`."""
    async with await psycopg.AsyncConnection.connect(libpq_url(url), autocommit=True) as conn:
        for channel in channels:
            await conn.execute(sql.SQL("LISTEN {}").format(sql.Identifier(channel)))
        yield conn


async def received(
    connection: psycopg.AsyncConnection[Any], timeout: float = 0.5
) -> list[tuple[str, str]]:
    """The notifications that arrive within `timeout`: (channel, payload) pairs."""
    return [(n.channel, n.payload) async for n in connection.notifies(timeout=timeout)]


class HubProbe:
    """A started hub with a receiver that records every message (the packet 026 test interface)."""

    def __init__(self, engine: AsyncEngine) -> None:
        self.hub = LiveHub(engine, driver_connect_args(tls_required=True))
        self.messages: list[HubMessage] = []
        self.hub.add_receiver(self.messages.append)
        self.task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        self.task = asyncio.create_task(self.hub.run())
        await self.until(lambda: self.hub.listening)

    async def stop(self) -> None:
        assert self.task is not None
        self.task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self.task

    async def until(self, condition: Any, timeout: float = WAIT_SECONDS) -> None:
        async with asyncio.timeout(timeout):
            while not condition():
                await asyncio.sleep(0.02)


@contextlib.asynccontextmanager
async def running_hub(engine: AsyncEngine) -> AsyncIterator[HubProbe]:
    probe = HubProbe(engine)
    await probe.start()
    try:
        yield probe
    finally:
        await probe.stop()
