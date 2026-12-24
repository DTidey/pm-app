"""Shared helpers of the job worker tests -- packet 104.

The test job `test_probe_job` registers on the worker app at import. It has a budget of 3 runs
(`max_attempts=2` retries), as the CF-10 job of I3-19 will have.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from typing import Any

from procrastinate import App, RetryStrategy
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.config import RuntimeSettings
from pm.worker.app import DEFAULT_QUEUE, app, connector
from pm.worker.relay import JobKind

PROBE_TASK = "test_probe_job"
PROBE_BUDGET = 3


@app.task(name=PROBE_TASK, queue=DEFAULT_QUEUE, retry=RetryStrategy(max_attempts=PROBE_BUDGET - 1))
async def probe_job(event_id: str) -> None:
    """The test job. The relay tests only create it, the stalled-job tests only recover it."""


def _probe_arguments(event_id: uuid.UUID, payload: Mapping[str, Any]) -> dict[str, Any]:
    return {"event_id": str(event_id)}


PROBE = JobKind(name=PROBE_TASK, arguments=_probe_arguments)
# The test job for `task.changed` only. Every other event type has no job.
PROBE_KINDS = {"task.changed": (PROBE,)}

CLEAN = (
    "DELETE FROM outbox",
    "DELETE FROM outbox_job_effect",
    "DELETE FROM outbox_relay_progress",
    "TRUNCATE procrastinate_jobs, procrastinate_workers, procrastinate_periodic_defers,"
    " procrastinate_events",
)


def runtime_settings(runtime_url: str) -> RuntimeSettings:
    return RuntimeSettings(database_url=SecretStr(runtime_url))


async def clean(owner: AsyncEngine) -> None:
    async with owner.begin() as connection:
        for statement in CLEAN:
            await connection.execute(text(statement))


@asynccontextmanager
async def clean_worker_tables(owner: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    """No outbox row, no job and no relay cursor, before and after the block. Other tests then
    purge the outbox under the 24-hour rule alone. Yields the owner engine."""
    await clean(owner)
    try:
        yield owner
    finally:
        await clean(owner)


@asynccontextmanager
async def open_jobs_app(runtime_url: str) -> AsyncIterator[App]:
    """The worker app, open on the runtime role of the test database."""
    with app.replace_connector(connector(runtime_settings(runtime_url))):
        async with app.open_async():
            yield app


async def add_event(owner: AsyncEngine, event_type: str = "task.changed") -> tuple[uuid.UUID, int]:
    """One committed outbox row. Return its ID and `pos`."""
    event_id = uuid.uuid7()
    async with owner.begin() as connection:
        pos = await connection.scalar(
            text(
                "INSERT INTO outbox (id, pos, event_type, payload)"
                " VALUES (:id, nextval('outbox_pos'), :type, '{}') RETURNING pos"
            ),
            {"id": event_id, "type": event_type},
        )
    assert isinstance(pos, int)
    return event_id, pos


async def scalar(engine: AsyncEngine, sql: str, **params: object) -> Any:
    async with engine.connect() as connection:
        return await connection.scalar(text(sql), params)


async def rows(engine: AsyncEngine, sql: str, **params: object) -> list[tuple[Any, ...]]:
    async with engine.connect() as connection:
        return [tuple(row) for row in (await connection.execute(text(sql), params)).all()]


async def cursor(engine: AsyncEngine) -> int | None:
    value = await scalar(
        engine, "SELECT last_pos FROM outbox_relay_progress WHERE consumer = 'jobs'"
    )
    return None if value is None else int(value)


async def probe_jobs(engine: AsyncEngine) -> list[str]:
    """The event IDs of the probe jobs, in job order."""
    found = await rows(
        engine,
        "SELECT args->>'event_id' FROM procrastinate_jobs WHERE task_name = :name ORDER BY id",
        name=PROBE_TASK,
    )
    return [row[0] for row in found]


async def until(check: Callable[[], Awaitable[bool]], deadline: float = 60.0) -> None:
    """Poll `check` every 50 ms until it holds. Fail after `deadline` seconds."""
    async with asyncio.timeout(deadline):
        while not await check():
            await asyncio.sleep(0.05)


# The session-level advisory lock of the relay in pg_locks: a bigint key below 2**32 has classid
# 0, the key in objid and objsubid 1. Each row is one holder (granted) or one waiter.
RELAY_LOCKS = (
    "SELECT granted FROM pg_locks WHERE locktype = 'advisory' AND classid = 0"
    " AND objid = :key AND objsubid = 1"
    " AND database = (SELECT oid FROM pg_database WHERE datname = current_database())"
    " ORDER BY granted DESC"
)


async def relay_locks(engine: AsyncEngine, key: int) -> list[bool]:
    """The relay lock rows: True for the holder, False for each waiter."""
    return [bool(row[0]) for row in await rows(engine, RELAY_LOCKS, key=key)]
