"""Validation 3: two workers run the same periodic tasks. Each period gives one job and one run."""

from __future__ import annotations

import asyncio
import re
import time
from collections import Counter

from spike_support import Processes, env_int, rows, scalar, write_result

TICK_SECONDS = 2  # SPIKE_TICK_CRON default "* * * * * */2" (seconds field last)
# The fully observed periods: every tick T with start + STARTUP_GRACE < T < stop - DRAIN.
# STARTUP_GRACE covers the start of the worker processes. DRAIN leaves time for the last
# period to be deferred and to run before the stop request. Only these partial periods at the
# two ends are excluded.
STARTUP_GRACE = 5
DRAIN = 3
DEFERRED = re.compile(r"Periodic job record_tick\[\d+\]\(.*\) deferred for timestamp (\d+)")


def observed_periods(started: float, stopping: float) -> list[int]:
    first = int(started + STARTUP_GRACE) + 1
    return [
        t
        for t in range(first, int(stopping - DRAIN) + 1)
        if t % TICK_SECONDS == 0 and started + STARTUP_GRACE < t < stopping - DRAIN
    ]


async def test_two_workers_one_job_per_period(dsn: str, processes: Processes) -> None:
    seconds = env_int("SPIKE_V3_SECONDS", 30)
    started = time.time()
    for name in ("worker-a", "worker-b"):  # started in the same second
        processes.worker(name, "default", SPIKE_LOG_LEVEL="INFO")
    await asyncio.sleep(seconds)
    stopping = time.time()
    processes.stop("worker-a")
    processes.stop("worker-b")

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
    succeeded = Counter(ts for ts, status in jobs if status == "succeeded")
    deferred_by = {
        name: len(DEFERRED.findall((processes.tmp / f"{name}.log").read_text()))
        for name in ("worker-a", "worker-b")
    }
    expected = observed_periods(started, stopping)
    gaps = [
        t for t in expected if (per_period_jobs[t], succeeded[t], per_period_runs[t]) != (1, 1, 1)
    ]
    duplicates = sorted(
        t
        for t in set(per_period_jobs) | set(per_period_runs)
        if per_period_jobs[t] > 1 or per_period_runs[t] > 1
    )
    ok = (
        bool(expected)
        and not gaps
        and not duplicates
        and sum(deferred_by.values()) == len(per_period_jobs)
        and defers == 1
    )
    write_result(
        "v03",
        {
            "result": "Pass" if ok else "Fail",
            "seconds": seconds,
            "cron": "* * * * * */2 (every 2 seconds)",
            "rule": f"every tick T with start + {STARTUP_GRACE} s < T < stop - {DRAIN} s",
            "fully_observed_periods": len(expected),
            "periods_with_gap": gaps,
            "periods_with_duplicates": duplicates,
            "periods_seen_in_total": len(per_period_jobs),
            "periods_deferred_by_worker": deferred_by,
            "runs_by_worker": dict(Counter(worker for _, worker in runs)),
            "periodic_defer_rows_kept": defers,
        },
    )
    assert expected, "no fully observed period"
    assert not gaps, f"a fully observed period lacks one job, one success or one run: {gaps}"
    assert not duplicates, f"a period has two jobs or two runs: {duplicates}"
    assert sum(deferred_by.values()) == len(per_period_jobs)
    assert defers == 1, "Procrastinate keeps only the latest defer row of a periodic task"
