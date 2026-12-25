"""The job kind of an event type: the relay jobs consumer creates one job for each kind (ADR-0008
item 3, packets 104 and 110)."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

import psycopg
from sqlalchemy.ext.asyncio import AsyncSession

Payload = Mapping[str, Any]


@dataclass(frozen=True)
class JobKind:
    """One job that an event type starts. `name` is the job kind in `outbox_job_effect` and the
    name of the Procrastinate task. `arguments` maps the event ID and payload to the task
    arguments.

    Packet 110: `ready` runs in the batch transaction before the job is created. False: no job,
    and the event counts as handled. `created` runs after it, with the new job ID. Both default
    to nothing."""

    name: str
    arguments: Callable[[uuid.UUID, Payload], dict[str, Any]]
    ready: Callable[[AsyncSession, Payload], Awaitable[bool]] | None = None
    created: Callable[[AsyncSession, Payload, int], Awaitable[None]] | None = None


async def driver_connection(session: AsyncSession) -> psycopg.AsyncConnection[Any]:
    """The psycopg connection of the open transaction, for `configure(connection=...)`."""
    raw = await (await session.connection()).get_raw_connection()
    driver = raw.driver_connection
    if not isinstance(driver, psycopg.AsyncConnection):  # the runtime URL names psycopg
        raise TypeError("the relay needs a psycopg connection")
    return driver
