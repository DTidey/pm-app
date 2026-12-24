"""The outbox relay with the jobs consumer only (ADR-0008 item 3, ARCHITECTURE.md 6.2, packet 104).

- One relay is active: it holds a session-level advisory lock on its own listener connection.
- `NOTIFY outbox` wakes it, and a 1-second poll covers a missed notification.
- Each batch is one transaction on its own connection. The transaction locks the cursor row,
  writes the `(event_id, job_kind)` guard row, creates the job on the same psycopg connection
  (`configure(connection=...)`) and advances the cursor. All of it commits, or none of it.

C (DEC-45.3): there is no live consumer. The hub in the API process reads the outbox itself.
I3-18 registers no job kind, so the relay passes over every event type (spec 065 section i).
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

import psycopg
from procrastinate import App
from psycopg import sql
from sqlalchemy import literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from pm.live.enums import Channel
from pm.live.models import outbox
from pm.worker.models import JOBS_CONSUMER, outbox_job_effect, outbox_relay_progress

logger = logging.getLogger(__name__)

BATCH = 100
POLL_SECONDS = 1.0  # covers a missed notification
# The session-level pg_advisory_lock key that keeps one relay active. The outbox order uses the
# transaction-level key 2602_0001 (pm.live.outbox).
RELAY_LOCK_KEY = 2602_0002


@dataclass(frozen=True)
class JobKind:
    """One job that an event type starts. `name` is the job kind in `outbox_job_effect` and the
    name of the Procrastinate task. `arguments` maps the event ID and payload to the task
    arguments."""

    name: str
    arguments: Callable[[uuid.UUID, Mapping[str, Any]], dict[str, Any]]


JobKinds = Mapping[str, tuple[JobKind, ...]]

# The jobs of each event type. Empty in I3-18. I3-19 adds `field.change_requested`.
JOB_KINDS: JobKinds = {}


async def ensure_cursor(engine: AsyncEngine) -> None:
    """Create the jobs consumer cursor at 0 on the first start. The relay then reads every event
    that the purge kept."""
    statement = insert(outbox_relay_progress).values(consumer=JOBS_CONSUMER, last_pos=0)
    async with engine.begin() as connection:
        await connection.execute(statement.on_conflict_do_nothing(index_elements=["consumer"]))


async def jobs_step(engine: AsyncEngine, jobs_app: App, job_kinds: JobKinds | None = None) -> int:
    """One batch of the jobs consumer in one transaction. Return the number of events read."""
    kinds = JOB_KINDS if job_kinds is None else job_kinds
    async with AsyncSession(engine) as session, session.begin():
        last = await _lock_cursor(session)
        rows = (await session.execute(_batch(last))).all()
        if not rows:
            return 0
        driver_connection = await _driver_connection(session)
        for row in rows:
            for kind in kinds.get(row.event_type, ()):
                await _create_once(session, jobs_app, kind, row, driver_connection)
        await _advance_cursor(session, rows[-1].pos)
    return len(rows)


async def _lock_cursor(session: AsyncSession) -> int:
    """The cursor row `FOR UPDATE`: a second relay waits here, so a batch is read once."""
    statement = (
        select(outbox_relay_progress.c.last_pos)
        .where(outbox_relay_progress.c.consumer == JOBS_CONSUMER)
        .with_for_update()
    )
    return int((await session.execute(statement)).scalar_one())


def _batch(last: int) -> Any:
    # C (DEC-37.10): `pos` follows the commit order, so no lower `pos` appears later. A missing
    # `pos` is a permanent gap.
    columns = (outbox.c.pos, outbox.c.id, outbox.c.event_type, outbox.c.payload)
    return select(*columns).where(outbox.c.pos > last).order_by(outbox.c.pos).limit(BATCH)


async def _driver_connection(session: AsyncSession) -> psycopg.AsyncConnection[Any]:
    """The psycopg connection of the open transaction, for `configure(connection=...)`."""
    raw = await (await session.connection()).get_raw_connection()
    driver = raw.driver_connection
    if not isinstance(driver, psycopg.AsyncConnection):  # the runtime URL names psycopg
        raise TypeError("the relay needs a psycopg connection")
    return driver


async def _create_once(
    session: AsyncSession,
    jobs_app: App,
    kind: JobKind,
    row: Row[Any],
    driver_connection: psycopg.AsyncConnection[Any],
) -> int | None:
    """The guard row first, then the job, in the batch transaction. Return the job ID, or None
    when the event already has this job."""
    guard = (
        insert(outbox_job_effect)
        .values(event_id=row.id, job_kind=kind.name)
        .on_conflict_do_nothing()
        .returning(literal(1))
    )
    if (await session.execute(guard)).first() is None:
        return None
    return await _defer(jobs_app, kind, row, driver_connection)


async def _defer(
    jobs_app: App, kind: JobKind, row: Row[Any], driver_connection: psycopg.AsyncConnection[Any]
) -> int:
    task = jobs_app.tasks[kind.name]
    deferrer = task.configure(connection=driver_connection)
    return await deferrer.defer_async(**kind.arguments(row.id, row.payload))


async def _advance_cursor(session: AsyncSession, pos: int) -> None:
    statement = (
        update(outbox_relay_progress)
        .where(outbox_relay_progress.c.consumer == JOBS_CONSUMER)
        .values(last_pos=pos)
    )
    await session.execute(statement)


async def run_relay(
    engine: AsyncEngine, jobs_app: App, conninfo: str, connect_args: Mapping[str, Any]
) -> None:
    """Run the relay until cancelled. Any failure restarts it after the poll interval.

    Every `Exception`, not only a driver error: Procrastinate wraps driver errors in its own
    `ConnectorException`, and a job kind with a missing task or bad arguments raises `KeyError`,
    `TypeError` or `ValueError`. The batch rolls back, so the cursor stays and the relay retries the
    same batch. `CancelledError` is a `BaseException` and still ends the relay.
    """
    while True:
        try:
            await _serve(engine, jobs_app, conninfo, connect_args)
        except Exception as error:
            # Class name only: driver messages can hold the host, the user or the database name,
            # and an argument error can repeat event payload values.
            logger.warning("Outbox relay failed (%s). Restart in 1 second", type(error).__name__)
            await asyncio.sleep(POLL_SECONDS)


async def _serve(
    engine: AsyncEngine, jobs_app: App, conninfo: str, connect_args: Mapping[str, Any]
) -> None:
    listener = await psycopg.AsyncConnection.connect(conninfo, autocommit=True, **connect_args)
    async with listener:
        await listener.execute("SELECT pg_advisory_lock(%s)", (RELAY_LOCK_KEY,))
        await listener.execute(sql.SQL("LISTEN {}").format(sql.Identifier(Channel.OUTBOX.value)))
        await ensure_cursor(engine)
        logger.info("Outbox relay started")
        while True:
            while await jobs_step(engine, jobs_app) >= BATCH:
                pass
            async for _ in listener.notifies(timeout=POLL_SECONDS, stop_after=1):
                pass
