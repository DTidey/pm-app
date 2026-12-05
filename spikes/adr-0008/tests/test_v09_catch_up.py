"""Validation 9 (R-040): all workers stop past a clean-up period. The start-up catch-up runs.

The clean-up tasks run every 15 seconds here (production: every 5 minutes and hourly), with a
Procrastinate max_delay of 3 seconds (production: 10 minutes). Procrastinate skips a period
that is older than max_delay when a worker starts, so the worker runs the overdue clean-up once
before it starts (spike0008.jobs.startup_catch_up). The outbox purge removes only the rows that
both relay consumers passed (N-009).
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Iterator

import pytest
from spike_support import (
    Processes,
    add_users,
    execute,
    rows,
    scalar,
    wait_until,
    write_module_result,
)

PERIOD = 15
CRONS = {
    "SPIKE_EXPIRE_CRON": "* * * * * */15",
    "SPIKE_PURGE_CRON": "* * * * * */15",
    "SPIKE_PERIODIC_MAX_DELAY": "3",
}
RESULTS: dict[str, dict[str, object]] = {}
EXPECTED = ["with_catch_up", "control_without_catch_up"]


@pytest.fixture(scope="module", autouse=True)
def _write_module_result() -> Iterator[None]:
    yield
    cases = {
        name: {"verdict": "Pass" if case["ok"] else "Fail", **case}
        for name, case in RESULTS.items()
    }
    write_module_result("v09", EXPECTED, cases, period_seconds=PERIOD, max_delay_seconds=3)


def next_tick(at: float) -> int:
    return (int(at) // PERIOD + 1) * PERIOD


async def overdue_work(dsn: str, user_id: int) -> None:
    """One file 61 minutes after publication, and old outbox rows around the live cursor."""
    await execute(
        dsn,
        "WITH j AS (INSERT INTO export_job (user_id, state, attempt, request_revision,"
        " published_at) VALUES (%s, 'completed', 1, 1, now() - interval '61 minutes')"
        " RETURNING id, published_at)"
        " INSERT INTO export_file (export_id, attempt, content, published_at)"
        " SELECT id, 1, 'old', published_at FROM j",
        (user_id,),
    )
    base = await scalar(dsn, "SELECT coalesce(max(pos), 0) FROM outbox")
    await execute(
        dsn,
        "INSERT INTO outbox (pos, id, event_type, payload, created_at)"
        " SELECT %s + n, gen_random_uuid(), 'task.changed', '{}', now() - interval '25 hours'"
        " FROM generate_series(1, 5) AS n",
        (base,),
    )
    # The jobs consumer passed all 5 rows. The live consumer passed only 3 (it is stopped).
    await execute(
        dsn, "UPDATE outbox_relay_progress SET last_pos = %s + 5 WHERE consumer = 'jobs'", (base,)
    )
    await execute(
        dsn, "UPDATE outbox_relay_progress SET last_pos = %s + 3 WHERE consumer = 'live'", (base,)
    )


async def stop_past_a_period(processes: Processes, name: str) -> int:
    """Stop the worker, then wait past the next tick plus max_delay. Return the missed tick."""
    processes.stop(name)
    missed = next_tick(time.time())
    await asyncio.sleep(max(0.0, missed + 4 - time.time()))
    return missed


async def test_start_up_catch_up_runs(dsn: str, processes: Processes) -> None:
    await add_users(dsn, 1)
    processes.worker("worker-1", "default", **CRONS)
    await asyncio.sleep(2)
    await overdue_work(dsn, 1)
    missed = await stop_past_a_period(processes, "worker-1")
    started = time.time()
    upcoming = next_tick(started)
    processes.worker("worker-2", "default", **CRONS)
    await wait_until(lambda: scalar(dsn, "SELECT count(*) = 0 FROM export_file"), 10, 0.05)
    cleaned = time.time()
    catch_ups = await rows(
        dsn, "SELECT worker, expired_files, purged_events FROM catchup_run ORDER BY id"
    )
    remaining_outbox = await scalar(dsn, "SELECT count(*) FROM outbox")
    missed_deferred = await scalar(
        dsn,
        "SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'expire_export_files'"
        " AND (args->>'timestamp')::bigint = %s",
        (missed,),
    )
    ok = (
        cleaned < upcoming
        and catch_ups[-1] == ("worker-2", 1, 3)
        and remaining_outbox == 2
        and missed_deferred == 0
    )
    RESULTS["with_catch_up"] = {
        "ok": ok,
        "stopped_past_tick": missed,
        "worker_started_seconds_after_missed_tick": round(started - missed, 1),
        "cleaned_seconds_after_start": round(cleaned - started, 2),
        "next_tick_seconds_after_start": round(upcoming - started, 1),
        "catch_up_runs": catch_ups,
        "outbox_rows_left_beyond_live_cursor": remaining_outbox,
        "missed_period_deferred_by_procrastinate": missed_deferred,
    }
    assert ok, RESULTS["with_catch_up"]


async def test_without_catch_up_overdue_work_waits(dsn: str, processes: Processes) -> None:
    """The control case: with no catch-up, the overdue file stays until the next period."""
    await add_users(dsn, 1)
    processes.worker("worker-1", "default", "--no-catch-up", **CRONS)
    await asyncio.sleep(2)
    await overdue_work(dsn, 1)
    missed = await stop_past_a_period(processes, "worker-1")
    started = time.time()
    upcoming = next_tick(started)
    processes.worker("worker-2", "default", "--no-catch-up", **CRONS)
    await asyncio.sleep(max(0.0, upcoming - time.time() - 1))
    before_tick = await scalar(dsn, "SELECT count(*) FROM export_file")
    await wait_until(lambda: scalar(dsn, "SELECT count(*) = 0 FROM export_file"), 15, 0.1)
    cleaned = time.time()
    missed_deferred = await scalar(
        dsn,
        "SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'expire_export_files'"
        " AND (args->>'timestamp')::bigint = %s",
        (missed,),
    )
    ok = before_tick == 1 and cleaned >= upcoming and missed_deferred == 0
    RESULTS["control_without_catch_up"] = {
        "ok": ok,
        "file_present_one_second_before_next_tick": before_tick == 1,
        "cleaned_seconds_after_start": round(cleaned - started, 2),
        "missed_period_deferred_by_procrastinate": missed_deferred,
    }
    assert ok, RESULTS["control_without_catch_up"]
