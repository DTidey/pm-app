"""The CF-10 job and its recovery (packet 110, spec 065 section g, ARCHITECTURE.md 7.2).

- `apply_field_change`: the Procrastinate task on the `default` queue. Its execution number is
  `attempts + 1`. The claim and the fencing check decide which execution acts
  (`pm.modules.fields.apply`). Procrastinate retries a failed execution within the budget of 3
  runs, and the stalled-job task applies the same budget (`pm.worker.stalled`).
- The relay hooks (`FIELD_CHANGE_KINDS`): in the batch transaction, the relay locks the
  `field_change` row, checks that it is still `pending_dispatch`, creates the job, stores its ID
  and sets `dispatched`. The relay is the only writer of a first job ID.
- `reconcile_field_changes`: every minute, each `dispatched` or `running` row whose job ended or
  is missing. A job in `todo` or `doing` is left alone, because `todo` includes a scheduled retry.
  A `pending_dispatch` row is never replaced. One older than 10 minutes raises an operator alert.
- `clean_old_jobs`: the nightly Procrastinate clean-up (ARCHITECTURE.md 5.5). It keeps every job
  row that an active `field_change` names.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from procrastinate import App, JobContext, RetryStrategy
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from pm.live.enums import EventType
from pm.modules.fields.apply import Execution, run_execution
from pm.modules.fields.enums import (
    ACTIVE_CHANGE_STATES,
    CHANGE_RUNS_MAX,
    ChangeError,
    ChangeState,
)
from pm.modules.fields.models import field_change
from pm.worker.app import DEFAULT_QUEUE, app
from pm.worker.kinds import JobKind, driver_connection

logger = logging.getLogger(__name__)

TASK_NAME = "apply_field_change"
ENGINE = "engine"  # the key of the SQLAlchemy engine in the worker's additional context
RECONCILE_CRON = "* * * * *"  # every minute, as the stalled-job task
CLEAN_CRON = "15 3 * * *"  # nightly, 03:15 UTC
PENDING_ALERT_MINUTES = 10  # spec 065 section g: a `pending_dispatch` row older than this
FINISHED_DAYS = 14  # ARCHITECTURE.md 5.5: finished jobs
FAILED_DAYS = 30  # ARCHITECTURE.md 5.5: failed jobs
ENDED = ("succeeded", "failed", "cancelled", "aborted")
TERMINAL = ("cancelled", "aborted")
ACTIVE = [state.value for state in ACTIVE_CHANGE_STATES]


@app.task(
    name=TASK_NAME,
    queue=DEFAULT_QUEUE,
    retry=RetryStrategy(max_attempts=CHANGE_RUNS_MAX - 1),
    pass_context=True,
)
async def apply_field_change(context: JobContext, change_id: str) -> None:
    engine = context.additional_context[ENGINE]
    job = context.job
    if job.id is None:  # a fetched job always has its ID
        raise RuntimeError("the job has no ID")
    execution = Execution(uuid.UUID(change_id), job.id, job.attempts + 1)
    outcome = await run_execution(engine, execution)
    logger.info("Field change %s: %s (run %d)", change_id, outcome.value, execution.run)


# ---- The relay hooks ----


def _arguments(_event_id: uuid.UUID, payload: Mapping[str, Any]) -> dict[str, Any]:
    return {"change_id": str(uuid.UUID(payload["change_id"]))}


async def _ready(session: AsyncSession, payload: Mapping[str, Any]) -> bool:
    """The row FOR UPDATE, still `pending_dispatch` (spec 065 section g, step 2)."""
    statement = (
        select(field_change.c.state)
        .where(field_change.c.id == uuid.UUID(payload["change_id"]))
        .with_for_update()
    )
    state = (await session.execute(statement)).scalar_one_or_none()
    return state == ChangeState.PENDING_DISPATCH.value


async def _created(session: AsyncSession, payload: Mapping[str, Any], job_id: int) -> None:
    await session.execute(
        field_change.update()
        .where(field_change.c.id == uuid.UUID(payload["change_id"]))
        .values(procrastinate_job_id=job_id, state=ChangeState.DISPATCHED.value)
    )


FIELD_CHANGE_KIND = JobKind(name=TASK_NAME, arguments=_arguments, ready=_ready, created=_created)
FIELD_CHANGE_KINDS = {EventType.FIELD_CHANGE_REQUESTED.value: (FIELD_CHANGE_KIND,)}


# ---- Reconciliation ----


@dataclass(frozen=True)
class Seen:
    """A `dispatched` or `running` row and its job, as one read found them."""

    change_id: uuid.UUID
    state: str
    job_id: int | None
    job_attempt: int
    status: str | None  # None: the job is missing
    attempts: int | None


def _seen(row: Any) -> Seen:
    return Seen(
        row.id, row.state, row.procrastinate_job_id, row.job_attempt, row.status, row.attempts
    )


async def _unfinished(engine: AsyncEngine) -> list[Seen]:
    statement = text(
        "SELECT c.id, c.state, c.procrastinate_job_id, c.job_attempt, j.status::text AS status,"
        " j.attempts FROM field_change AS c LEFT JOIN procrastinate_jobs AS j"
        " ON j.id = c.procrastinate_job_id WHERE c.state IN ('dispatched', 'running')"
        " AND (j.id IS NULL OR j.status::text = ANY(:ended)) ORDER BY c.id"
    )
    async with engine.connect() as connection:
        rows = await connection.execute(statement, {"ended": list(ENDED)})
        return [_seen(row) for row in rows]


async def _again(session: AsyncSession, change_id: uuid.UUID) -> Seen | None:
    """The row FOR UPDATE, read again, with its job."""
    locked = (
        await session.execute(
            select(field_change).where(field_change.c.id == change_id).with_for_update()
        )
    ).one()
    job = (
        await session.execute(
            text("SELECT status::text AS status, attempts FROM procrastinate_jobs WHERE id = :id"),
            {"id": locked.procrastinate_job_id},
        )
    ).one_or_none()
    status = None if job is None else job.status
    attempts = None if job is None else job.attempts
    return Seen(
        locked.id, locked.state, locked.procrastinate_job_id, locked.job_attempt, status, attempts
    )


def _same(seen: Seen, again: Seen | None) -> bool:
    """Act only when the state, the job ID and `job_attempt` are still those of the read, and
    the job has still ended or is still missing."""
    return (
        again is not None
        and (again.state, again.job_id, again.job_attempt)
        == (seen.state, seen.job_id, seen.job_attempt)
        and (again.status is None or again.status in ENDED)
    )


async def _fail(session: AsyncSession, change_id: uuid.UUID, error: ChangeError) -> None:
    await session.execute(
        field_change.update()
        .where(field_change.c.id == change_id)
        .values(state=ChangeState.FAILED.value, error=error.value, finished_at=func.now())
    )


async def _replace(session: AsyncSession, jobs_app: App, seen: Seen) -> str:
    """One atomic replacement. Return what it did."""
    again = await _again(session, seen.change_id)
    if again is None or not _same(seen, again):
        return "skipped"
    if again.status is None:
        await _fail(session, seen.change_id, ChangeError.JOB_MISSING)
        return "missing"
    if again.status in TERMINAL:
        await _fail(session, seen.change_id, ChangeError.JOB_CANCELLED)
        return "cancelled"
    # A `succeeded` or `failed` job: its last execution counts one run when it ended without a
    # completed claim. A claimed execution counted its run at the claim.
    unclaimed = again.attempts is not None and again.job_attempt < again.attempts
    runs = await session.scalar(
        field_change.update()
        .where(field_change.c.id == seen.change_id)
        .values(runs=field_change.c.runs + (1 if unclaimed else 0))
        .returning(field_change.c.runs)
    )
    if int(runs or 0) >= CHANGE_RUNS_MAX:
        await _fail(session, seen.change_id, ChangeError.ATTEMPTS_EXHAUSTED)
        return "exhausted"
    task = jobs_app.tasks[TASK_NAME].configure(connection=await driver_connection(session))
    job_id = await task.defer_async(change_id=str(seen.change_id))
    await session.execute(
        field_change.update()
        .where(field_change.c.id == seen.change_id)
        .values(procrastinate_job_id=job_id, job_attempt=0, state=ChangeState.DISPATCHED.value)
    )
    return "replaced"


async def reconcile(engine: AsyncEngine, jobs_app: App) -> dict[str, int]:
    """The periodic check. Each row in its own transaction. Return the count of each action."""
    done: dict[str, int] = {}
    for seen in await _unfinished(engine):
        async with AsyncSession(engine) as session, session.begin():
            action = await _replace(session, jobs_app, seen)
        done[action] = done.get(action, 0) + 1
    await _alert_pending(engine)
    if done:
        logger.warning("Field change reconciliation: %s", sorted(done.items()))
    return done


async def _alert_pending(engine: AsyncEngine) -> int:
    """New (ARCHITECTURE.md 13 monitoring): a request that the relay has not dispatched for 10
    minutes. The relay is down or behind. The count only, no ID."""
    statement = select(func.count()).where(
        field_change.c.state == ChangeState.PENDING_DISPATCH.value,
        field_change.c.created_at
        < func.now() - text(f"interval '{PENDING_ALERT_MINUTES} minutes'"),
    )
    async with engine.connect() as connection:
        waiting = int(await connection.scalar(statement) or 0)
    if waiting:
        logger.error("Operator alert: %d field changes wait for dispatch for 10 minutes", waiting)
    return waiting


@app.periodic(cron=RECONCILE_CRON)
@app.task(
    name="reconcile_field_changes",
    queue=DEFAULT_QUEUE,
    queueing_lock="reconcile_field_changes",
    pass_context=True,
)
async def reconcile_field_changes(context: JobContext, timestamp: int) -> None:
    await reconcile(context.additional_context[ENGINE], context.app)


# ---- The nightly clean-up ----

CLEAN = text(
    "WITH deleted AS (DELETE FROM procrastinate_jobs AS job"
    " WHERE (job.status::text IN ('succeeded', 'cancelled', 'aborted') AND NOT EXISTS ("
    "   SELECT 1 FROM procrastinate_events AS event WHERE event.job_id = job.id"
    "   AND event.at >= now() - make_interval(days => :finished))"
    " OR job.status::text = 'failed' AND NOT EXISTS ("
    "   SELECT 1 FROM procrastinate_events AS event WHERE event.job_id = job.id"
    "   AND event.at >= now() - make_interval(days => :failed)))"
    " AND NOT EXISTS (SELECT 1 FROM field_change AS change"
    "   WHERE change.procrastinate_job_id = job.id AND change.state = ANY(:active))"
    " RETURNING 1) SELECT count(*) FROM deleted"
)


async def clean_jobs(engine: AsyncEngine) -> int:
    """ARCHITECTURE.md 5.5 (P): finished jobs after 14 days, failed jobs after 30 days. DEC-52.16
    (P): every job that an active `field_change` names stays. Return the deleted count."""
    params = {"finished": FINISHED_DAYS, "failed": FAILED_DAYS, "active": ACTIVE}
    async with engine.begin() as connection:
        return int(await connection.scalar(CLEAN, params) or 0)


@app.periodic(cron=CLEAN_CRON)
@app.task(
    name="clean_old_jobs", queue=DEFAULT_QUEUE, queueing_lock="clean_old_jobs", pass_context=True
)
async def clean_old_jobs(context: JobContext, timestamp: int) -> None:
    await clean_jobs(context.additional_context[ENGINE])
