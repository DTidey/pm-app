"""Validation 5: export recovery, terminal failures and the attempt budget (JOB-01, JOB-02).

Topology as in ARCHITECTURE.md 12.1: the relay, one `default` worker (it runs the stalled-job
retry every second) and one export worker with concurrency 1. A killed export worker restarts,
as Compose restarts it. Spike intervals: heartbeat 0.5 s, stalled after 3 s, budget 3 attempts.
"""

from __future__ import annotations

import asyncio
import os
import signal
import time
from collections.abc import Iterator

import pytest
from spike_support import (
    Processes,
    add_users,
    descendants,
    export_state,
    request_export,
    rows,
    scalar,
    wait_until,
    write_module_result,
)

RESULTS: dict[str, dict[str, object]] = {}
EXPECTED = [
    "killed_during_render",
    "terminal_failures",
    "render_crash_every_attempt",
    "worker_killed_every_attempt",
]


@pytest.fixture(scope="module", autouse=True)
def _write_module_result() -> Iterator[None]:
    yield
    cases = {
        name: {"verdict": "Pass" if case["ok"] else "Fail", **case}
        for name, case in RESULTS.items()
    }
    write_module_result("v05", EXPECTED, cases, budget=3)


def start_stack(processes: Processes) -> None:
    processes.relay()
    processes.worker("worker", "default")
    processes.worker("export-worker", "exports", "--no-catch-up")


async def wait_running(dsn: str, export_id: int, attempt: int) -> None:
    async def running() -> bool:
        state, current, _ = await export_state(dsn, export_id)
        return state == "running" and current == attempt

    await wait_until(running, timeout=30, interval=0.05)


async def wait_final(dsn: str, export_id: int, timeout: float = 40) -> tuple[str, int, str | None]:
    async def final() -> tuple[str, int, str | None] | None:
        state = await export_state(dsn, export_id)
        return state if state[0] in ("completed", "failed") else None

    return await wait_until(final, timeout=timeout, interval=0.1)


async def procrastinate_job(dsn: str, export_id: int) -> tuple[str, int]:
    found = await rows(
        dsn,
        "SELECT status::text, attempts FROM procrastinate_jobs"
        " WHERE task_name = 'export_report'"
        " AND (args->>'export_id')::bigint = %s",
        (export_id,),
    )
    assert len(found) == 1, found
    return found[0]  # type: ignore[return-value]


async def outcomes(dsn: str, export_id: int) -> list[tuple[int, str]]:
    return await rows(
        dsn,
        "SELECT attempt, outcome FROM attempt_log WHERE export_id = %s ORDER BY id",
        (export_id,),
    )  # type: ignore[return-value]


async def test_killed_during_render_is_recovered(dsn: str, processes: Processes) -> None:
    await add_users(dsn, 1)
    start_stack(processes)
    export_id = await request_export(dsn, 1, seconds=[4, 0.3])
    await wait_running(dsn, export_id, 1)
    await asyncio.sleep(1)
    worker_pid = processes.procs["export-worker"].popen.pid
    renderers = descendants(worker_pid)
    assert renderers, "no render subprocess during the render"
    os.kill(worker_pid, signal.SIGKILL)  # only the worker: the renderer dies by PDEATHSIG
    processes.procs["export-worker"].popen.wait(timeout=10)
    killed_at = time.monotonic()
    await asyncio.sleep(0.5)
    orphans = [pid for pid in renderers if os.path.exists(f"/proc/{pid}")]
    processes.restart("export-worker")
    final = await wait_final(dsn, export_id)
    recovered_seconds = time.monotonic() - killed_at

    files = await rows(dsn, "SELECT attempt FROM export_file WHERE export_id = %s", (export_id,))
    job = await procrastinate_job(dsn, export_id)
    log = await outcomes(dsn, export_id)
    ok = (
        final == ("completed", 2, None)
        and files == [(2,)]
        and job == ("succeeded", 2)
        and log == [(2, "published")]
        and orphans == []
    )
    RESULTS["killed_during_render"] = {
        "ok": ok,
        "final": final,
        "files": files,
        "procrastinate": job,
        "attempt_log": log,
        "orphan_renderers": orphans,
        "recovered_seconds": round(recovered_seconds, 2),
    }
    assert ok, RESULTS["killed_during_render"]


async def test_terminal_failures_are_not_retried(dsn: str, processes: Processes) -> None:
    await add_users(dsn, 1, 2, 3)
    processes.relay()
    processes.worker("worker", "default")
    # Snapshot check: the revision changes before the export worker starts.
    at_snapshot = await request_export(dsn, 1)
    await wait_until(
        lambda: scalar(
            dsn, "SELECT count(*) = 1 FROM procrastinate_jobs WHERE task_name = 'export_report'"
        ),
        20,
    )
    await scalar(dsn, "UPDATE disclosure_revision SET value = value + 1 RETURNING value")
    processes.worker("export-worker", "exports", "--no-catch-up")
    snapshot_final = await wait_final(dsn, at_snapshot)
    # Publication check: the revision changes during the render.
    at_publication = await request_export(dsn, 2, seconds=[2])
    await wait_running(dsn, at_publication, 1)
    await scalar(dsn, "UPDATE disclosure_revision SET value = value + 1 RETURNING value")
    publication_final = await wait_final(dsn, at_publication)
    # Permission: the user is suspended during the render.
    permission = await request_export(dsn, 3, seconds=[2])
    await wait_running(dsn, permission, 1)
    await scalar(dsn, "UPDATE spike_user SET enabled = false WHERE id = 3 RETURNING id")
    permission_final = await wait_final(dsn, permission)
    await asyncio.sleep(4)  # longer than the stall time: a retry would show now

    cases = {
        "disclosure_at_snapshot": (at_snapshot, snapshot_final, "disclosure_revision"),
        "disclosure_at_publication": (at_publication, publication_final, "disclosure_revision"),
        "permission_at_publication": (permission, permission_final, "permission"),
    }
    report: dict[str, object] = {}
    ok = True
    for name, (export_id, final, error) in cases.items():
        job = await procrastinate_job(dsn, export_id)
        log = await outcomes(dsn, export_id)
        files = await scalar(
            dsn, "SELECT count(*) FROM export_file WHERE export_id = %s", (export_id,)
        )
        case_ok = (
            final == ("failed", 1, error)
            and job == ("failed", 1)
            and log == [(1, f"terminal_{error}")]
            and files == 0
        )
        ok = ok and case_ok
        report[name] = {"final": final, "procrastinate": job, "attempt_log": log, "files": files}
    RESULTS["terminal_failures"] = {"ok": ok, **report}
    assert ok, report


async def test_crashing_render_stops_at_budget(dsn: str, processes: Processes) -> None:
    await add_users(dsn, 1)
    start_stack(processes)
    export_id = await request_export(dsn, 1, mode="crash")
    final = await wait_final(dsn, export_id)
    await asyncio.sleep(2)
    job = await procrastinate_job(dsn, export_id)
    log = await outcomes(dsn, export_id)
    ok = (
        final == ("failed", 3, "render_failed")
        and job == ("failed", 3)
        and log == [(1, "render_failed"), (2, "render_failed"), (3, "failed_budget")]
    )
    RESULTS["render_crash_every_attempt"] = {
        "ok": ok,
        "final": final,
        "procrastinate": job,
        "attempt_log": log,
    }
    assert ok, RESULTS["render_crash_every_attempt"]


async def test_worker_killed_every_attempt_stops_at_budget(dsn: str, processes: Processes) -> None:
    await add_users(dsn, 1)
    start_stack(processes)
    export_id = await request_export(dsn, 1, seconds=[30])
    for attempt in (1, 2, 3):
        await wait_running(dsn, export_id, attempt)
        await asyncio.sleep(0.5)
        processes.kill("export-worker", f"attempt {attempt}")
        processes.restart("export-worker")
    final = await wait_final(dsn, export_id)
    await asyncio.sleep(4)
    job = await procrastinate_job(dsn, export_id)
    log = await outcomes(dsn, export_id)
    ok = (
        final == ("failed", 3, "attempt_budget")
        and job == ("failed", 3)
        and log == [(3, "failed_budget_stalled")]
    )
    RESULTS["worker_killed_every_attempt"] = {
        "ok": ok,
        "final": final,
        "procrastinate": job,
        "attempt_log": log,
    }
    assert ok, RESULTS["worker_killed_every_attempt"]
