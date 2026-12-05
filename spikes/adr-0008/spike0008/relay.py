"""Outbox relay (ARCHITECTURE.md 6.2, ADR-0008 item 3): one active relay, two consumers.

- Jobs consumer: in ONE transaction on its own connection (a SQLAlchemy AsyncSession), it writes
  the `(event_id, job_kind)` row, creates the jobs with `configure(connection=...)` on the
  session's psycopg connection, and advances its cursor.
- Live consumer: it sends each event with `NOTIFY live` (pos, prev_pos), then advances its
  cursor. A crash between the two sends the event again. The hub drops it.

SPIKE_RELAY_ATOMIC=0 selects the non-atomic fallback of ADR-0008 ("Why not create jobs in the
same transaction?"): jobs are created on the pool first, so creation is at least once.
Usage: python -m spike0008.relay  (SPIKE_DSN holds the database URL)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

import psycopg
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from spike0008 import crash, jobs
from spike0008.db import RELAY_LOCK_KEY, sqlalchemy_url

BATCH = int(os.environ.get("SPIKE_RELAY_BATCH", "100"))
POLL_SECONDS = 1.0  # covers a missed notification
ATOMIC = os.environ.get("SPIKE_RELAY_ATOMIC", "1") == "1"

# The jobs that each event type starts. access.changed and export.changed are live only.
JOB_KINDS: dict[str, tuple[str, ...]] = {
    "task.changed": ("index", "notify"),
    "export.requested": ("export",),
}
READ = "SELECT pos, id, event_type, payload FROM outbox WHERE pos > :last ORDER BY pos LIMIT :n"


async def defer(app: App, kind: str, event_id: str, payload: dict[str, Any], conn: Any) -> int:
    """Create one job. `conn` is the psycopg connection of the open transaction, or None."""
    options: dict[str, Any] = {} if conn is None else {"connection": conn}
    if kind == "export":
        deferrer = jobs.export_report.configure(**options)
        return await deferrer.defer_async(export_id=payload["export_id"])
    deferrer = jobs.apply_effect.configure(**options)
    return await deferrer.defer_async(event_id=event_id, job_kind=kind)


async def jobs_step(engine: AsyncEngine, app: App) -> int:
    """One batch of the jobs consumer. Return the number of events read."""
    async with AsyncSession(engine) as session, session.begin():
        last = (
            await session.execute(
                text(
                    "SELECT last_pos FROM outbox_relay_progress WHERE consumer = 'jobs' FOR UPDATE"
                )
            )
        ).scalar_one()
        rows = (await session.execute(text(READ), {"last": last, "n": BATCH})).all()
        if not rows:
            return 0
        raw = await (await session.connection()).get_raw_connection()
        pg_conn = raw.driver_connection if ATOMIC else None
        for _pos, event_id, event_type, payload in rows:
            for kind in JOB_KINDS.get(event_type, ()):
                job_id = await create_once(session, app, kind, str(event_id), payload, pg_conn)
                if ATOMIC and job_id is not None:
                    crash.point("jobs_after_defer")  # inside the job-creation transaction
        await session.execute(
            text("UPDATE outbox_relay_progress SET last_pos = :pos WHERE consumer = 'jobs'"),
            {"pos": rows[-1][0]},
        )
        crash.point("jobs_before_commit")
    crash.point("jobs_after_commit")
    return len(rows)


async def create_once(
    session: AsyncSession,
    app: App,
    kind: str,
    event_id: str,
    payload: dict[str, Any],
    pg_conn: Any,
) -> int | None:
    """The unique `(event_id, job_kind)` row first, then the job, in the same transaction."""
    if pg_conn is None:  # non-atomic fallback: the job commits before the relay transaction
        job_id = await defer(app, kind, event_id, payload, None)
        crash.point("jobs_after_defer")
    inserted = (
        await session.execute(
            text(
                "INSERT INTO outbox_job_effect (event_id, job_kind) VALUES (:e, :k)"
                " ON CONFLICT DO NOTHING RETURNING 1"
            ),
            {"e": event_id, "k": kind},
        )
    ).first()
    if inserted is None:
        return None
    if pg_conn is not None:
        job_id = await defer(app, kind, event_id, payload, pg_conn)
    await session.execute(
        text(
            "UPDATE outbox_job_effect SET procrastinate_job_id = :j"
            " WHERE event_id = :e AND job_kind = :k"
        ),
        {"j": job_id, "e": event_id, "k": kind},
    )
    return job_id


async def live_step(conn: psycopg.AsyncConnection[Any]) -> int:
    """One batch of the live consumer: NOTIFY the batch, then advance the cursor."""
    cur = await conn.execute("SELECT last_pos FROM outbox_relay_progress WHERE consumer = 'live'")
    row = await cur.fetchone()
    assert row is not None
    prev = int(row[0])
    cur = await conn.execute(READ.replace(":last", "%s").replace(":n", "%s"), (prev, BATCH))
    rows = await cur.fetchall()
    await conn.commit()
    if not rows:
        return 0
    for pos, event_id, event_type, payload in rows:
        message = {"pos": pos, "prev_pos": prev, "type": event_type, "id": str(event_id), **payload}
        await conn.execute("SELECT pg_notify('live', %s)", (json.dumps(message),))
        prev = pos
    await conn.commit()  # NOTIFY is delivered here
    crash.point("live_after_notify")
    await conn.execute(
        "UPDATE outbox_relay_progress SET last_pos = %s WHERE consumer = 'live'", (prev,)
    )
    await conn.commit()
    return len(rows)


async def consume(step: Any, wake: asyncio.Event) -> None:
    """Run one consumer. A failure stops only this consumer's progress, not the other's."""
    while True:
        try:
            while await step() >= BATCH:
                pass
        except Exception:  # retry after the poll interval, as a supervisor restart does
            logging.exception("relay consumer step failed")
            await asyncio.sleep(POLL_SECONDS)
            continue
        await wake.wait()
        wake.clear()


async def listen(conn: psycopg.AsyncConnection[Any], wakes: list[asyncio.Event]) -> None:
    await conn.execute("LISTEN outbox")
    while True:
        async for _ in conn.notifies(timeout=POLL_SECONDS):
            for wake in wakes:
                wake.set()
        for wake in wakes:  # the 1-second poll
            wake.set()


async def main() -> None:
    dsn = os.environ["SPIKE_DSN"]
    lock_conn = await psycopg.AsyncConnection.connect(dsn, autocommit=True)
    await lock_conn.execute("SELECT pg_advisory_lock(%s)", (RELAY_LOCK_KEY,))  # one relay
    live_conn = await psycopg.AsyncConnection.connect(dsn)
    engine = create_async_engine(sqlalchemy_url(dsn), pool_size=2)
    app = jobs.use_dsn(dsn, max_size=2)
    async with app.open_async():
        jobs_wake, live_wake = asyncio.Event(), asyncio.Event()
        await asyncio.gather(
            listen(lock_conn, [jobs_wake, live_wake]),
            consume(lambda: jobs_step(engine, app), jobs_wake),
            consume(lambda: live_step(live_conn), live_wake),
        )


if __name__ == "__main__":
    logging.basicConfig(level=os.environ.get("SPIKE_LOG_LEVEL", "WARNING"))
    asyncio.run(main())
