"""The Procrastinate application of the spike: tasks, periodic tasks and the start-up catch-up.

Intervals come from environment variables, so the tests can use seconds where production uses
minutes. A cron expression with six fields has the seconds field last (croniter, as used by
Procrastinate 3.12).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import psycopg
from procrastinate import App, JobContext, PsycopgConnector, RetryStrategy
from procrastinate.jobs import Job, Status

from spike0008 import crash
from spike0008.exports import RetryableExportError, run_attempt

EXPORT_BUDGET = int(os.environ.get("SPIKE_EXPORT_BUDGET", "3"))
EFFECT_BUDGET = int(os.environ.get("SPIKE_EFFECT_BUDGET", "20"))
STALL_SECONDS = float(os.environ.get("SPIKE_STALL_SECONDS", "3"))
EXPORT_RETENTION_MINUTES = 60  # JOB-03: files are kept 60 minutes from publication
OUTBOX_RETENTION = os.environ.get("SPIKE_OUTBOX_RETENTION", "24 hours")

TICK_CRON = os.environ.get("SPIKE_TICK_CRON", "* * * * * */2")
STALL_CRON = os.environ.get("SPIKE_STALL_CRON", "* * * * * *")
EXPIRE_CRON = os.environ.get("SPIKE_EXPIRE_CRON", "* * * * * */5")
PURGE_CRON = os.environ.get("SPIKE_PURGE_CRON", "* * * * * */5")
MAX_DELAY = float(os.environ.get("SPIKE_PERIODIC_MAX_DELAY", "600"))

app = App(
    connector=PsycopgConnector(conninfo=os.environ.get("SPIKE_DSN", "")),
    periodic_defaults={"max_delay": MAX_DELAY},
)


def use_dsn(dsn: str, max_size: int = 4) -> App:
    """Point the App (which owns the tasks) at a database. Then open it with open_async()."""
    connector = PsycopgConnector(conninfo=dsn, min_size=1, max_size=max_size)
    app.connector = connector
    app.job_manager.connector = connector
    return app


# The budget is the total number of attempts. Procrastinate's max_attempts counts retries.
BUDGETS = {"apply_effect": EFFECT_BUDGET, "export_report": EXPORT_BUDGET}


def worker_name() -> str:
    return os.environ.get("SPIKE_WORKER_NAME", "in-process")


def attempt_of(context: JobContext) -> int:
    """The Procrastinate attempt number: `attempts` counts the finished attempts."""
    return context.job.attempts + 1


@app.task(
    name="apply_effect",
    queue="default",
    pass_context=True,
    retry=RetryStrategy(max_attempts=EFFECT_BUDGET - 1),
)
async def apply_effect(context: JobContext, event_id: str, job_kind: str) -> None:
    """An idempotent event job: it examines the state before it acts."""
    crash.point("effect_before")
    async with context.app.connector.pool.connection() as conn:  # type: ignore[attr-defined]
        cur = await conn.execute(
            "INSERT INTO event_effect (event_id, job_kind) VALUES (%s, %s)"
            " ON CONFLICT DO NOTHING RETURNING 1",
            (event_id, job_kind),
        )
        applied = await cur.fetchone() is not None
        await conn.execute(
            "INSERT INTO effect_attempt (event_id, job_kind, attempt, applied)"
            " VALUES (%s, %s, %s, %s)",
            (event_id, job_kind, attempt_of(context), applied),
        )
    crash.point("effect_after_commit")


@app.task(
    name="export_report",
    queue="exports",
    pass_context=True,
    retry=RetryStrategy(max_attempts=EXPORT_BUDGET - 1, retry_exceptions=[RetryableExportError]),
)
async def export_report(context: JobContext, export_id: int) -> str:
    tmp = Path(os.environ.get("SPIKE_TMP") or tempfile.gettempdir()) / "export-attempt"
    async with context.app.connector.pool.connection() as conn:  # type: ignore[attr-defined]
        return await run_attempt(conn, export_id, attempt_of(context), tmp, EXPORT_BUDGET)


async def fail_exhausted(context: JobContext, job: Job) -> None:
    """At the budget a stalled job becomes a visible failed job (JOB-02)."""
    await context.app.job_manager.finish_job(job, status=Status.FAILED, delete_job=False)
    if job.task_name != "export_report":
        return
    async with context.app.connector.pool.connection() as conn:  # type: ignore[attr-defined]
        await conn.execute(
            "UPDATE export_job SET state = 'failed', error = 'attempt_budget'"
            " WHERE id = %s AND state IN ('queued', 'running')",
            (job.task_kwargs["export_id"],),
        )
        await conn.execute(
            "INSERT INTO attempt_log (export_id, attempt, worker, outcome)"
            " VALUES (%s, %s, %s, 'failed_budget_stalled')",
            (job.task_kwargs["export_id"], job.attempts + 1, worker_name()),
        )


@app.periodic(cron=STALL_CRON)
@app.task(
    name="retry_stalled_jobs",
    queue="default",
    queueing_lock="retry_stalled_jobs",
    pass_context=True,
)
async def retry_stalled_jobs(context: JobContext, timestamp: int) -> None:
    """Procrastinate is the only retry owner: its worker heartbeat is the lease (R-019)."""
    stalled = await context.app.job_manager.get_stalled_jobs(seconds_since_heartbeat=STALL_SECONDS)
    for job in stalled:
        if job.attempts + 1 < BUDGETS.get(job.task_name, 1):
            await context.app.job_manager.retry_job(job)
        else:
            await fail_exhausted(context, job)


@app.periodic(cron=TICK_CRON)
@app.task(name="record_tick", queue="default", queueing_lock="record_tick", pass_context=True)
async def record_tick(context: JobContext, timestamp: int) -> None:
    async with context.app.connector.pool.connection() as conn:  # type: ignore[attr-defined]
        await conn.execute(
            "INSERT INTO periodic_run (task, period_ts, worker) VALUES ('record_tick', %s, %s)",
            (timestamp, worker_name()),
        )


async def expire_files(conn: psycopg.AsyncConnection[Any]) -> int:
    cur = await conn.execute(
        "DELETE FROM export_file WHERE published_at < now() - make_interval(mins => %s)",
        (EXPORT_RETENTION_MINUTES,),
    )
    return cur.rowcount


async def purge_events(conn: psycopg.AsyncConnection[Any]) -> int:
    """Purge only the rows that both relay consumers passed (N-009)."""
    cur = await conn.execute(
        "DELETE FROM outbox WHERE pos <= (SELECT min(last_pos) FROM outbox_relay_progress)"
        " AND created_at < now() - CAST(%s AS interval)",
        (OUTBOX_RETENTION,),
    )
    return cur.rowcount


@app.periodic(cron=EXPIRE_CRON)
@app.task(
    name="expire_export_files",
    queue="default",
    queueing_lock="expire_export_files",
    pass_context=True,
)
async def expire_export_files(context: JobContext, timestamp: int) -> None:
    async with context.app.connector.pool.connection() as conn:  # type: ignore[attr-defined]
        await expire_files(conn)


@app.periodic(cron=PURGE_CRON)
@app.task(name="purge_outbox", queue="default", queueing_lock="purge_outbox", pass_context=True)
async def purge_outbox(context: JobContext, timestamp: int) -> None:
    async with context.app.connector.pool.connection() as conn:  # type: ignore[attr-defined]
        await purge_events(conn)


async def startup_catch_up(dsn: str) -> None:
    """Run overdue clean-up once at start-up: Procrastinate skips periods older than max_delay."""
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        expired = await expire_files(conn)
        purged = await purge_events(conn)
        await conn.execute(
            "INSERT INTO catchup_run (worker, expired_files, purged_events) VALUES (%s, %s, %s)",
            (worker_name(), expired, purged),
        )
        await conn.commit()
