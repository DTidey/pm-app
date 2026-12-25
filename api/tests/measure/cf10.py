"""The CF-10 part of `python -m measure fields` (packet 112, spec 065 section g and "Risks").

It converts the dense Priority field (a value on every task) from single-select to multi-select
through the production `run_execution()`, with edit probes on one affected task. A second
connection samples `pg_stat_activity` and `pg_blocking_pids()` every 20 ms. That is read-only
and changes no application code. It gives:

- the start time of each statement of the job transaction, on the database clock
- the wait of each probe, and which backend blocked it.

The job locks the affected rows with `SELECT ... ORDER BY id FOR NO KEY UPDATE` (spec 065
section g, step 7). `with_for_update(key_share=True)` without `read=True` compiles to that
clause in SQLAlchemy. PostgreSQL applies ORDER BY before the locking clause, so the lowest ID is
locked first. The probes edit that task, so each probe after the lock step waits for the commit.
"""

from __future__ import annotations

import asyncio
import datetime
import json
import time
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from measure.stats import Summary
from pm.modules.fields.apply import Execution, Outcome, run_execution

WRITE_TARGET_MS = 1000.0  # C (04 section 5): 95% of edits acknowledged within 1 second
PROBE_OFFSETS = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0)  # seconds after the job starts
SAMPLE_SECONDS = 0.02
JOB_ID = 112_001  # no foreign key: the job row of Procrastinate is not needed here
LOCK_STEP = "FOR NO KEY UPDATE"
PROBE_SQL = "UPDATE task SET title = title WHERE id = :id"
_ACTIVITY = text(
    "SELECT pid, state, xact_start, query_start, wait_event_type, left(query, 120) AS query,"
    " strpos(query, :lock_step) > 0 AS lock_step,"
    " pg_blocking_pids(pid) AS blockers, clock_timestamp() AS seen"
    " FROM pg_stat_activity WHERE datname = current_database() AND pid <> pg_backend_pid()"
    " AND backend_type = 'client backend' AND state <> 'idle'"
)


async def _prepare(engine: AsyncEngine, owner: uuid.UUID, field_id: uuid.UUID, key: str) -> Any:
    """The change row in `dispatched`, as the relay leaves it, and the probe target."""
    change_id = uuid.uuid7()
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO field_change (id, field_id, kind, request, state,"
                " procrastinate_job_id, actor_id) VALUES (:id, :f, 'convert', CAST(:r AS jsonb),"
                " 'dispatched', :j, :a)"
            ),
            {"id": change_id, "f": field_id, "j": JOB_ID, "a": owner,
             "r": json.dumps({"from_type": "single_select", "to_type": "multi_select"})},
        )  # fmt: skip
        target = await connection.scalar(
            text("SELECT id FROM task WHERE custom_values ? :k ORDER BY id LIMIT 1"), {"k": key}
        )
        count = await connection.scalar(
            text("SELECT count(*) FROM task WHERE custom_values ? :k"), {"k": key}
        )
    return change_id, target, count


async def _sample(engine: AsyncEngine, stop: asyncio.Event) -> list[Any]:
    rows: list[Any] = []
    async with engine.connect() as connection:
        await connection.execution_options(isolation_level="AUTOCOMMIT")
        while not stop.is_set():
            rows += list(await connection.execute(_ACTIVITY, {"lock_step": LOCK_STEP}))
            await asyncio.sleep(SAMPLE_SECONDS)
    return rows


async def _probe(
    engine: AsyncEngine, task_id: uuid.UUID, started: float, offset: float
) -> dict[str, Any]:
    """An edit of the probe target with no lock timeout, so it waits as long as the lock."""
    await asyncio.sleep(max(0.0, offset - (time.monotonic() - started)))
    sent = time.monotonic()
    async with engine.begin() as connection:
        await connection.execute(text("SET LOCAL lock_timeout = 0"))
        await connection.execute(text(PROBE_SQL), {"id": task_id})
    waited = (time.monotonic() - sent) * 1000
    return {"sent_at_s": round(sent - started, 3), "wait_ms": round(waited, 1)}


def _offset(moment: datetime.datetime, zero: datetime.datetime) -> float:
    return round((moment - zero).total_seconds(), 3)


def job_steps(rows: list[Any], zero: datetime.datetime) -> dict[str, Any]:
    """The statements of the job transaction (the one with the lock step), each with its start
    on the database clock, and the last sample that still saw the transaction."""
    # The whole query text: the select list of the lock step is longer than the sampled prefix.
    locking = [r for r in rows if r.lock_step]
    if not locking:
        return {"steps": [], "note": "no sample saw the lock step"}
    pid, xact = locking[0].pid, locking[0].xact_start
    mine = [r for r in rows if r.pid == pid and r.xact_start == xact]
    starts: dict[datetime.datetime, str] = {}
    for row in mine:
        label = " ".join((row.query or "").split())[:100]
        starts.setdefault(row.query_start, f"{label} [{LOCK_STEP}]" if row.lock_step else label)
    steps = [{"start_s": _offset(at, zero), "query": query} for at, query in sorted(starts.items())]
    return {
        "job_pid": pid,
        "transaction_start_s": _offset(xact, zero),
        "transaction_last_seen_s": _offset(max(r.seen for r in mine), zero),
        "steps": steps,
    }


def blocked_waits(rows: list[Any], job_pid: int | None) -> dict[str, Any]:
    """The probe backends that waited on a lock, whether the job backend blocked them, and the
    first and last time on the database clock that a sample saw a probe wait."""
    waits = [r for r in rows if (r.query or "").startswith("UPDATE task SET title")]
    waiting = [r for r in waits if r.wait_event_type == "Lock"]
    by_job = [r for r in waiting if job_pid is not None and job_pid in (r.blockers or [])]
    return {
        "probe_samples_waiting": len(waiting),
        "blocked_by_job": len(by_job),
        "blocked_by_other": len(waiting) - len(by_job),
    }


async def cf10_job(engine: AsyncEngine, owner: uuid.UUID, field_id: uuid.UUID, key: str) -> Any:
    change_id, target, count = await _prepare(engine, owner, field_id, key)
    stop = asyncio.Event()
    sampler = asyncio.create_task(_sample(engine, stop))
    async with engine.connect() as connection:
        zero = await connection.scalar(text("SELECT clock_timestamp()"))
    started = time.monotonic()
    job = asyncio.create_task(run_execution(engine, Execution(change_id, JOB_ID, 1)))
    probes = [asyncio.create_task(_probe(engine, target, started, at)) for at in PROBE_OFFSETS]
    outcome = await job
    job_ms = (time.monotonic() - started) * 1000
    waits = await asyncio.gather(*probes)
    stop.set()
    rows = await sampler
    steps = job_steps(rows, zero)
    summary = Summary.of([probe["wait_ms"] for probe in waits])
    return {
        "affected_tasks": count,
        "outcome": str(outcome),
        "done": outcome is Outcome.DONE,
        "job_ms": round(job_ms, 1),
        "edit_probes": waits,
        "edit_wait": summary.as_dict(),
        "write_target_ms": WRITE_TARGET_MS,
        "verdict": "pass" if summary.passes(WRITE_TARGET_MS) else "miss",
        "timing": steps,
        "locks": blocked_waits(rows, steps.get("job_pid")),
    }
