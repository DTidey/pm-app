"""Validation 3: two workers run the same periodic tasks. Each period gives one job and one run."""

from __future__ import annotations

import asyncio
import re
import time
from collections import Counter

from spike_support import Processes, env_int, rows, scalar, write_result

TICK_SECONDS = 2  # SPIKE_TICK_CRON default "* * * * * */2" (seconds field last)
DEFERRED = re.compile(r"Periodic job record_tick\[\d+\]\(.*\) deferred for timestamp (\d+)")


async def test_two_workers_one_job_per_period(dsn: str, processes: Processes) -> None:
    seconds = env_int("SPIKE_V3_SECONDS", 30)
    for name in ("worker-a", "worker-b"):  # started in the same second
        processes.worker(name, "default", SPIKE_LOG_LEVEL="INFO")
    started = time.time()
    await asyncio.sleep(seconds)
    processes.stop("worker-a")
    processes.stop("worker-b")
    window_end = time.time()

    jobs = await rows(
        dsn,
        "SELECT (args->>'timestamp')::bigint, status::text"
        " FROM procrastinate_jobs WHERE task_name = 'record_tick'",
    )
    runs = await rows(dsn, "SELECT period_ts, worker FROM periodic_run")
    defers = await scalar(
        dsn, "SELECT count(*) FROM procrastinate_periodic_defers WHERE task_name = 'record_tick'"
    )
    per_period_jobs = Counter(ts for ts, _ in jobs)
    per_period_runs = Counter(ts for ts, _ in runs)
    deferred_by = {
        name: len(DEFERRED.findall((processes.tmp / f"{name}.log").read_text()))
        for name in ("worker-a", "worker-b")
    }
    expected = int((window_end - started) // TICK_SECONDS)

    assert set(per_period_jobs.values()) == {1}, f"a period has two jobs: {per_period_jobs}"
    assert set(per_period_runs.values()) == {1}, f"a period ran twice: {per_period_runs}"
    finished = {ts for ts, status in jobs if status == "succeeded"}
    assert finished == set(per_period_runs), "a succeeded job without its run, or the reverse"
    assert len(per_period_jobs) >= expected - 2, (len(per_period_jobs), expected)
    assert sum(deferred_by.values()) == len(per_period_jobs)
    assert defers == 1, "Procrastinate keeps only the latest defer row of a periodic task"
    write_result(
        "v03",
        {
            "result": "Pass",
            "seconds": seconds,
            "cron": "* * * * * */2 (every 2 seconds)",
            "periods": len(per_period_jobs),
            "expected_periods_about": expected,
            "max_jobs_per_period": max(per_period_jobs.values()),
            "max_runs_per_period": max(per_period_runs.values()),
            "periods_deferred_by_worker": deferred_by,
            "runs_by_worker": dict(Counter(worker for _, worker in runs)),
            "periodic_defer_rows_kept": defers,
        },
    )
