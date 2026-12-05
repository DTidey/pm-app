"""Validation 2: outbox -> relay -> jobs under real SIGKILLs of the relay and the workers.

Every committed event must give exactly one job and one effect for each job kind. A rolled-back
event gives none. The live consumer resumes from its persisted cursor (R-017, DEC-30.2).
Kills come from two sources: SIGKILL from the test at random times, and SIGKILL that a process
sends to itself at a named crash point (spike0008.crash).
"""

from __future__ import annotations

import asyncio
import random
import time
from collections import Counter

from spike_support import (
    Processes,
    Written,
    diagnostics,
    env_float,
    env_int,
    rows,
    scalar,
    wait_until,
    write_result,
    write_task_events,
)

from spike0008.hub import Hub

KINDS = 2  # task.changed starts the jobs "index" and "notify"
RELAY_CRASH = (
    "jobs_after_defer:0.01,jobs_before_commit:0.03,jobs_after_commit:0.03,live_after_notify:0.05"
)
WORKER_CRASH = "effect_before:0.01,effect_after_commit:0.02"


async def converged(dsn: str, written: Written) -> bool:
    top = max(written.committed)  # a rolled-back last pos is a gap: no cursor reaches it
    cursors = await rows(dsn, "SELECT last_pos FROM outbox_relay_progress")
    open_jobs = await scalar(
        dsn,
        "SELECT count(*) FROM procrastinate_jobs"
        " WHERE task_name = 'apply_effect'"
        " AND status IN ('todo', 'doing')",
    )
    effects = await scalar(dsn, "SELECT count(*) FROM event_effect")
    return (
        all(c >= top for (c,) in cursors)
        and open_jobs == 0
        and effects >= KINDS * len(written.committed)
    )


async def supervise(
    processes: Processes,
    names: list[str],
    stop: asyncio.Event,
    kill_until: asyncio.Event,
    rng: random.Random,
) -> int:
    """Restart dead processes (as Compose does). Until `kill_until`, kill one at random."""
    external = 0
    next_kill = time.monotonic() + rng.uniform(1, 3)
    while not stop.is_set():
        for name in names:
            if not processes.alive(name):
                processes.restart(name)
        if not kill_until.is_set() and time.monotonic() > next_kill:
            processes.kill(rng.choice(names), "random")
            external += 1
            next_kill = time.monotonic() + rng.uniform(1, 3)
        await asyncio.sleep(0.1)
    return external


async def test_random_kills_exactly_one_job_and_effect(dsn: str, processes: Processes) -> None:
    count = env_int("SPIKE_V2_EVENTS", 1000)
    timeout = env_float("SPIKE_V2_SECONDS", 180)
    seed = env_int("SPIKE_V2_SEED", int(time.time()))
    rng = random.Random(seed)
    hub = Hub(dsn)
    await hub.start()
    processes.relay(SPIKE_CRASH=RELAY_CRASH, SPIKE_RELAY_BATCH="10")
    for name in ("worker-1", "worker-2"):
        processes.worker(name, "default", SPIKE_CRASH=WORKER_CRASH, SPIKE_STALL_SECONDS="2")
    names = ["relay", "worker-1", "worker-2"]
    stop, kills_off = asyncio.Event(), asyncio.Event()
    supervisor = asyncio.create_task(supervise(processes, names, stop, kills_off, rng))
    written = Written()
    started = time.monotonic()
    try:
        await write_task_events(
            dsn, written, count, writers=4, rollback_share=0.1, pause=0.3, hold=0.003, seed=seed
        )
        kills_off.set()
        try:
            await wait_until(lambda: converged(dsn, written), timeout=timeout, interval=0.5)
        except AssertionError as exc:
            raise AssertionError(f"no convergence: {await diagnostics(dsn)}") from exc
        await asyncio.sleep(1.5)  # the hub receives the last NOTIFY
    finally:
        stop.set()
        external_kills = await supervisor
        await hub.stop()
    elapsed = time.monotonic() - started

    jobs = await rows(
        dsn,
        "SELECT args->>'event_id', args->>'job_kind', status::text"
        " FROM procrastinate_jobs WHERE task_name = 'apply_effect'",
    )
    per_event_kind = Counter((event_id, kind) for event_id, kind, _ in jobs)
    effects = await rows(dsn, "SELECT event_id::text, job_kind FROM event_effect")
    executions = await scalar(dsn, "SELECT count(*) FROM effect_attempt")
    committed_ids = set(written.committed.values())
    crashes = Counter(processes.crashes())
    live_restarts = (
        crashes["live_after_notify"]
        + crashes["jobs_after_defer"]
        + crashes["jobs_before_commit"]
        + crashes["jobs_after_commit"]
        + external_kills
    )

    assert {e for e, _ in per_event_kind} == committed_ids, "job set differs from committed"
    assert set(per_event_kind.values()) == {1}, "an event and kind has more than one job"
    assert len(jobs) == KINDS * len(committed_ids)
    assert Counter(status for _, _, status in jobs) == {"succeeded": len(jobs)}
    assert len(effects) == KINDS * len(committed_ids)
    assert {e for e, _ in effects} == committed_ids
    assert (
        await scalar(dsn, "SELECT count(*) FROM outbox WHERE pos = ANY(%s)", (written.rolled_back,))
        == 0
    )
    assert set(hub.deliveries) == set(written.committed), "the hub missed or invented an event"
    assert hub.duplicates <= live_restarts * 10, "the live consumer replayed past its cursor"
    assert crashes["jobs_after_defer"] + crashes["jobs_before_commit"] >= 1
    assert crashes["live_after_notify"] >= 1
    write_result(
        "v02",
        {
            "result": "Pass",
            "seed": seed,
            "events_requested": count,
            "events_committed": len(committed_ids),
            "events_rolled_back": len(written.rolled_back),
            "jobs": len(jobs),
            "effects": len(effects),
            "effect_executions": executions,
            "external_sigkills": external_kills,
            "crash_point_sigkills": dict(crashes),
            "process_starts": {n: processes.procs[n].starts for n in names},
            "hub_notifications": hub.notifications,
            "hub_duplicates_dropped": hub.duplicates,
            "hub_gap_reads": hub.gap_reads,
            "seconds": round(elapsed, 1),
        },
    )


async def test_named_crash_points_resume_from_cursor(dsn: str, processes: Processes) -> None:
    """Deterministic crash points. Batch size 3, 10 events in each phase.

    Phase 1: the relay dies after the NOTIFY of its second live batch, before the cursor update.
    The next relay sends that batch again, and only that batch. Phase 2: the relay dies inside
    the job-creation transaction. No job of the batch survives, and the next relay creates each
    job once.
    """
    hub = Hub(dsn)
    await hub.start()
    first, second = Written(), Written()
    try:
        await write_task_events(dsn, first, 10, writers=1)
        relay_a = processes.relay(
            "relay-a", SPIKE_RELAY_BATCH="3", SPIKE_CRASH="live_after_notify@2"
        )
        await wait_until(lambda: asyncio.sleep(0, relay_a.popen.poll() is not None), 20)
        live_cursor_after_crash = await scalar(
            dsn, "SELECT last_pos FROM outbox_relay_progress WHERE consumer = 'live'"
        )
        await asyncio.sleep(0.5)
        delivered_before_restart = sorted(hub.deliveries)
        processes.relay("relay-b", SPIKE_RELAY_BATCH="3")
        await wait_until(
            lambda: scalar(dsn, "SELECT min(last_pos) = 10 FROM outbox_relay_progress"), 20
        )
        await asyncio.sleep(0.5)
        phase1 = {
            "live_cursor_after_crash": live_cursor_after_crash,
            "delivered_before_restart": delivered_before_restart,
            "duplicates_dropped": hub.duplicates,
            "gap_reads": hub.gap_reads,
        }
        processes.kill("relay-b")

        await write_task_events(dsn, second, 10, writers=1)
        relay_c = processes.relay(
            "relay-c", SPIKE_RELAY_BATCH="3", SPIKE_CRASH="jobs_after_defer@3"
        )
        await wait_until(lambda: asyncio.sleep(0, relay_c.popen.poll() is not None), 20)
        jobs_after_crash = await scalar(dsn, "SELECT count(*) FROM procrastinate_jobs")
        jobs_cursor_after_crash = await scalar(
            dsn, "SELECT last_pos FROM outbox_relay_progress WHERE consumer = 'jobs'"
        )
        processes.relay("relay-d", SPIKE_RELAY_BATCH="3")
        await wait_until(
            lambda: scalar(dsn, "SELECT min(last_pos) = 20 FROM outbox_relay_progress"), 20
        )
        await asyncio.sleep(0.5)
    finally:
        await hub.stop()

    assert live_cursor_after_crash == 3
    assert delivered_before_restart == [1, 2, 3, 4, 5, 6]
    assert phase1["duplicates_dropped"] == 3, "the resent batch must be exactly events 4-6"
    assert jobs_after_crash == 20 and jobs_cursor_after_crash == 10
    per_event_kind = await rows(
        dsn, "SELECT count(*) FROM procrastinate_jobs GROUP BY args->>'event_id', args->>'job_kind'"
    )
    assert len(per_event_kind) == 40 and {c for (c,) in per_event_kind} == {1}
    assert sorted(hub.deliveries) == list(range(1, 21))
    assert hub.gap_reads == 0
    assert Counter(processes.crashes()) == {"live_after_notify": 1, "jobs_after_defer": 1}
    write_result(
        "v02_named",
        {
            "result": "Pass",
            "phase1_live_crash": phase1,
            "phase2_jobs_crash": {
                "jobs_after_crash": jobs_after_crash,
                "jobs_cursor_after_crash": jobs_cursor_after_crash,
                "jobs_final": 40,
            },
            "hub_total_duplicates": hub.duplicates,
        },
    )
