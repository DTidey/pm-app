"""Validation 4: delay from commit to the hub through LISTEN/NOTIFY under a burst.

Path: writer COMMIT -> NOTIFY outbox -> relay live consumer reads -> NOTIFY live -> hub.
The delay starts just before COMMIT (conservative) and ends when the hub handles the event.
Target (ADR-0008): p95 under 100 ms.
"""

from __future__ import annotations

import asyncio
import time

from spike_support import (
    Processes,
    Written,
    env_int,
    percentiles,
    scalar,
    wait_until,
    write_result,
    write_task_events,
)

from spike0008.hub import Hub

TARGET_P95_MS = 100.0


def delays(hub: Hub, written: Written) -> list[float]:
    return [
        hub.deliveries[pos].received_at - written.commit_started[pos] for pos in written.committed
    ]


async def test_commit_to_hub_delay_under_burst(dsn: str, processes: Processes) -> None:
    burst = env_int("SPIKE_V4_BURST", 1000)
    writers = env_int("SPIKE_V4_WRITERS", 20)
    paced = env_int("SPIKE_V4_PACED", 200)
    hub = Hub(dsn)
    await hub.start()
    processes.relay()
    try:
        warm = Written()
        await write_task_events(dsn, warm, 10, writers=1)
        await wait_until(lambda: asyncio.sleep(0, set(warm.committed) <= set(hub.deliveries)), 20)

        steady = Written()
        await write_task_events(dsn, steady, paced, writers=2, pause=0.1, seed=1)
        await wait_until(lambda: asyncio.sleep(0, set(steady.committed) <= set(hub.deliveries)), 30)

        burst_written = Written()
        started = time.monotonic()
        await write_task_events(dsn, burst_written, burst, writers=writers, seed=2)
        write_seconds = time.monotonic() - started
        await wait_until(
            lambda: asyncio.sleep(0, set(burst_written.committed) <= set(hub.deliveries)), 60
        )
        drain_seconds = time.monotonic() - started
    finally:
        await hub.stop()

    burst_stats = percentiles(delays(hub, burst_written))
    result = "Pass" if burst_stats["p95_ms"] < TARGET_P95_MS else "Fail"
    write_result(
        "v04",
        {
            "result": result,
            "target_p95_ms": TARGET_P95_MS,
            "burst": {
                "events": len(burst_written.committed),
                "writers": writers,
                "write_seconds": round(write_seconds, 2),
                "events_per_second": round(len(burst_written.committed) / write_seconds, 1),
                "drain_seconds": round(drain_seconds, 2),
                "commit_to_hub": burst_stats,
                "outbox_lock_wait": percentiles(burst_written.lock_waits),
                "outbox_lock_hold": percentiles(burst_written.lock_holds),
            },
            "paced": {
                "events": len(steady.committed),
                "commit_to_hub": percentiles(delays(hub, steady)),
                "outbox_lock_wait": percentiles(steady.lock_waits),
                "outbox_lock_hold": percentiles(steady.lock_holds),
            },
            "hub_duplicates": hub.duplicates,
            "hub_gap_reads": hub.gap_reads,
            "jobs_created": await scalar(dsn, "SELECT count(*) FROM procrastinate_jobs"),
        },
    )
    assert burst_stats["p95_ms"] < TARGET_P95_MS, burst_stats
