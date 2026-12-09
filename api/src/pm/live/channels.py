"""`NOTIFY` in the caller's transaction. PostgreSQL delivers it at commit only, so a rolled-back
write wakes nobody (spec 025, section c)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.enums import Channel


async def notify(connection: AsyncConnection, channel: Channel, payload: str = "") -> None:
    """Send `payload` on `channel`. The payload holds an internal ID at most, never a secret."""
    await connection.execute(select(func.pg_notify(channel.value, payload)))
