"""Validation 8 (R-019, N-007, N-008, DEC-29.2): a slow attempt overlaps a retry.

The heartbeat stops because the test sends SIGSTOP to the export worker process. The render
subprocess keeps running, as it does when a worker's event loop stalls. SIGCONT resumes the
worker later. Two export worker processes run, so that the retried attempt overlaps the old one.
Expiry uses a controllable clock: the test sets `published_at` before now.
"""

from __future__ import annotations

import asyncio
import os
import signal
import time
import uuid
from collections.abc import Iterator

import psycopg
import pytest
from spike_support import (
    Processes,
    add_users,
    descendants,
    execute,
    export_state,
    request_export,
    rows,
    scalar,
    wait_until,
    write_module_result,
)
from testcontainers.community.postgres import PostgresContainer

RESULTS: dict[str, dict[str, object]] = {}
EXPECTED = ["overlap", "late_claim", "obsolete_completion_then_kill", "expiry", "backups"]
OBSERVE_SECONDS = 20  # after the kill: longer than the 3-second stall time and 15 stall checks


@pytest.fixture(scope="module", autouse=True)
def _write_module_result() -> Iterator[None]:
    yield
    write_module_result("v08", EXPECTED, RESULTS)


async def wait_state(dsn: str, export_id: int, state: str, attempt: int) -> None:
    async def reached() -> bool:
        current = await export_state(dsn, export_id)
        return current[0] == state and current[1] == attempt

    await wait_until(reached, timeout=40, interval=0.05)


async def attempt_log(dsn: str, export_id: int) -> list[tuple[int, str, str]]:
    return await rows(
        dsn,
        "SELECT attempt, worker, outcome FROM attempt_log WHERE export_id = %s ORDER BY id",
        (export_id,),
    )  # type: ignore


async def test_obsolete_attempt_never_publishes(dsn: str, processes: Processes) -> None:
    await add_users(dsn, 1)
    processes.relay()
    processes.worker("worker", "default")
    processes.worker("export-x", "exports", "--no-catch-up")
    export_id = await request_export(dsn, 1, seconds=[8, 12])
    await wait_state(dsn, export_id, "running", 1)
    await asyncio.sleep(2)
    processes.signal("export-x", signal.SIGSTOP)  # heartbeat stops, the render continues
    processes.worker("export-y", "exports", "--no-catch-up")
    await wait_state(dsn, export_id, "running", 2)
    processes.signal("export-x", signal.SIGCONT)
    await wait_state(dsn, export_id, "completed", 2)
    await asyncio.sleep(2)

    log = await attempt_log(dsn, export_id)
    files = await rows(
        dsn, "SELECT attempt, content FROM export_file WHERE export_id = %s", (export_id,)
    )
    job = await rows(
        dsn,
        "SELECT status::text, attempts FROM procrastinate_jobs WHERE task_name = 'export_report'",
    )
    history = await rows(
        dsn,
        "SELECT e.type::text FROM procrastinate_events e"
        " JOIN procrastinate_jobs j ON j.id = e.job_id"
        " WHERE j.task_name = 'export_report' ORDER BY e.id",
    )
    leftover = list((processes.tmp / "work-export-x" / "export-attempt").glob("*"))
    y_log = (processes.tmp / "export-y.log").read_text()
    ok = (
        log == [(1, "export-x", "obsolete_publish"), (2, "export-y", "published")]
        and [a for a, _ in files] == [2]
        and bytes(files[0][1]).startswith(b"%PDF-spike attempt=2")
        and leftover == []
    )
    RESULTS["overlap"] = {
        "verdict": "Pass" if ok else "Fail",
        "attempt_log": log,
        "files": [a for a, _ in files],
        "obsolete_attempt_files_left": [p.name for p in leftover],
        "procrastinate_job": job,
        "procrastinate_events": [t for (t,) in history],
        "newer_attempt_finish_error": 'not in "doing" or "todo" status' in y_log,
    }
    assert ok, RESULTS["overlap"]


async def test_late_claim_keeps_newer_attempt(dsn: str, processes: Processes) -> None:
    """Attempt 1 claims while attempt 2 still renders, so only the attempt predicate rejects it."""
    await add_users(dsn, 1)
    processes.relay()
    processes.worker("worker", "default")
    processes.worker("export-x", "exports", "--no-catch-up", SPIKE_PAUSE="export_before_claim:3")
    export_id = await request_export(dsn, 1, seconds=[0.5, 15])
    await wait_until(
        lambda: scalar(
            dsn, "SELECT status = 'doing' FROM procrastinate_jobs WHERE task_name = 'export_report'"
        ),
        20,
        0.05,
    )
    processes.signal("export-x", signal.SIGSTOP)  # stopped before its claim
    processes.worker("export-y", "exports", "--no-catch-up")
    await wait_state(dsn, export_id, "running", 2)  # attempt 2 claimed, renders for 15 seconds
    processes.signal("export-x", signal.SIGCONT)
    await wait_until(
        lambda: scalar(
            dsn,
            "SELECT count(*) = 1 FROM attempt_log WHERE attempt = 1 AND outcome = 'obsolete_claim'",
        ),
        15,
        0.05,
    )
    during = await export_state(dsn, export_id)
    files_during = await scalar(dsn, "SELECT count(*) FROM export_file")
    await wait_state(dsn, export_id, "completed", 2)

    log = await attempt_log(dsn, export_id)
    final = await export_state(dsn, export_id)
    ok = (
        during == ("running", 2, None)
        and files_during == 0
        and log == [(1, "export-x", "obsolete_claim"), (2, "export-y", "published")]
        and final == ("completed", 2, None)
    )
    RESULTS["late_claim"] = {
        "verdict": "Pass" if ok else "Fail",
        "state_after_late_claim": during,
        "files_after_late_claim": files_during,
        "attempt_log": log,
        "final": final,
    }
    assert ok, RESULTS["late_claim"]


@pytest.mark.xfail(
    strict=True,
    reason="recovery gap: the obsolete attempt completes the Procrastinate job (review round 2)",
)
async def test_obsolete_completion_then_newer_attempt_killed(
    dsn: str, processes: Processes
) -> None:
    """Attempt 1 returns after its failed compare-and-set, then the worker of attempt 2 dies.

    The test records what happens. It passes only if a retry or another job recovers the export.
    """
    await add_users(dsn, 1)
    processes.relay()
    processes.worker("worker", "default")
    processes.worker("export-x", "exports", "--no-catch-up")
    export_id = await request_export(dsn, 1, seconds=[6, 60])
    await wait_state(dsn, export_id, "running", 1)
    await asyncio.sleep(1.5)
    processes.signal("export-x", signal.SIGSTOP)
    processes.worker("export-y", "exports", "--no-catch-up")
    await wait_state(dsn, export_id, "running", 2)
    processes.signal("export-x", signal.SIGCONT)
    await wait_until(
        lambda: scalar(
            dsn,
            "SELECT count(*) = 1 FROM attempt_log"
            " WHERE attempt = 1 AND outcome = 'obsolete_publish'",
        ),
        30,
        0.05,
    )
    await wait_until(lambda: job_status_is(dsn, "succeeded"), 10, 0.05)
    status_before_kill = await procrastinate_job(dsn)
    y_pid = processes.procs["export-y"].popen.pid
    killed_tree = [y_pid, *descendants(y_pid)]
    processes.kill("export-y", "attempt 2")  # SIGKILL to the worker and its renderer
    survivors = [pid for pid in killed_tree if os.path.exists(f"/proc/{pid}")]
    killed_at = time.monotonic()
    final = await export_state(dsn, export_id)
    while time.monotonic() - killed_at < OBSERVE_SECONDS and final[0] == "running":
        await asyncio.sleep(0.5)
        final = await export_state(dsn, export_id)
    observed = round(time.monotonic() - killed_at, 1)
    job = await procrastinate_job(dsn)
    log = await attempt_log(dsn, export_id)
    stall_checks = await scalar(
        dsn,
        "SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'retry_stalled_jobs'"
        " AND status = 'succeeded'",
    )
    expiry_runs = await scalar(
        dsn,
        "SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'expire_export_files'"
        " AND status = 'succeeded'",
    )
    try:
        await request_export(dsn, 1)
        new_request = "admitted"
    except psycopg.errors.UniqueViolation:
        new_request = "refused: export_job_one_active_per_user"
    recovered = final[0] in ("completed", "failed")
    RESULTS["obsolete_completion_then_kill"] = {
        "verdict": "Pass" if recovered else "Fail",
        "procrastinate_job_before_kill": status_before_kill,
        "killed_pids": len(killed_tree),
        "surviving_pids": survivors,
        "observed_seconds_after_kill": observed,
        "export_job_final": final,
        "procrastinate_job_final": job,
        "attempt_log": log,
        "stall_checks_run": stall_checks,
        "expiry_runs": expiry_runs,
        "new_request_same_user": new_request,
    }
    assert recovered, RESULTS["obsolete_completion_then_kill"]


async def job_status_is(dsn: str, status: str) -> bool:
    return (await procrastinate_job(dsn))[0] == status


async def procrastinate_job(dsn: str) -> tuple[str, int]:
    found = await rows(
        dsn,
        "SELECT status::text, attempts FROM procrastinate_jobs WHERE task_name = 'export_report'"
        " ORDER BY id LIMIT 1",
    )
    return found[0]  # type: ignore[return-value]


async def test_expiry_sixty_minutes_after_publication(dsn: str, processes: Processes) -> None:
    await add_users(dsn, 1, 2, 3)
    ages = {1: 59, 2: 61, 3: 0}  # minutes since publication, by user
    for user_id, minutes in ages.items():
        await scalar(
            dsn,
            "WITH j AS (INSERT INTO export_job (user_id, state, attempt, request_revision,"
            " published_at) VALUES (%s, 'completed', 1, 1, now() - make_interval(mins => %s))"
            " RETURNING id, published_at)"
            " INSERT INTO export_file (export_id, attempt, content, published_at)"
            " SELECT id, 1, 'x', published_at FROM j RETURNING export_id",
            (user_id, minutes),
        )
    processes.worker("worker", "default", "--no-catch-up", SPIKE_EXPIRE_CRON="* * * * * */2")
    await wait_until(
        lambda: scalar(
            dsn,
            "SELECT count(*) >= 1 FROM procrastinate_jobs"
            " WHERE task_name = 'expire_export_files'"
            " AND status = 'succeeded'",
        ),
        20,
    )
    kept = await rows(
        dsn,
        "SELECT j.user_id FROM export_file f JOIN export_job j ON j.id = f.export_id ORDER BY 1",
    )
    ok = kept == [(1,), (3,)]
    RESULTS["expiry"] = {
        "verdict": "Pass" if ok else "Fail",
        "clock": "controllable: published_at set to now() minus 59, 61 and 0 minutes",
        "rule": "DELETE FROM export_file WHERE published_at < now() - 60 minutes",
        "kept_ages_minutes": [ages[u] for (u,) in kept],
    }
    assert ok, RESULTS["expiry"]


def _exec(postgres: PostgresContainer, command: str) -> tuple[int, str]:
    code, output = postgres.exec(["bash", "-c", command])
    return code, output.decode(errors="replace")


async def test_backups_hold_no_export_file_data(dsn: str, postgres: PostgresContainer) -> None:
    await add_users(dsn, 1)
    unlogged = f"SPIKE-UNLOGGED-{uuid.uuid4().hex}"
    logged = f"SPIKE-LOGGED-{uuid.uuid4().hex}"
    await execute(dsn, "CREATE TABLE backup_control (content bytea)")
    await scalar(dsn, "INSERT INTO backup_control VALUES (%s) RETURNING 1", (logged.encode(),))
    await scalar(
        dsn,
        "WITH j AS (INSERT INTO export_job (user_id, state, attempt, request_revision)"
        " VALUES (1, 'completed', 1, 1) RETURNING id)"
        " INSERT INTO export_file (export_id, attempt, content) SELECT id, 1, %s FROM j"
        " RETURNING export_id",
        (unlogged.encode(),),
    )
    await execute(dsn, "CHECKPOINT")
    database = dsn.rsplit("/", 1)[1].split("?", 1)[0]
    path = await scalar(dsn, "SELECT pg_relation_filepath('export_file')")
    work = f"/tmp/backup-{uuid.uuid4().hex[:8]}"  # nosec B108: inside the test container

    def found(marker: str, file: str) -> bool:
        both = f"{marker}|{marker.encode().hex()}"
        code, out = _exec(postgres, f"grep -a -c -E '{both}' {file} || true")
        return int(out.strip() or "0") > 0

    code, out = _exec(
        postgres,
        f"mkdir -p {work} && pg_dump -U test -d {database}"
        f" -f {work}/default.sql && pg_dump -U test -d {database}"
        f" --no-unlogged-table-data -f {work}/flagged.sql",
    )
    assert code == 0, out
    code, out = _exec(postgres, f"pg_basebackup -U test -D {work}/base -Ft -X fetch -c fast")
    assert code == 0, out
    _, members = _exec(postgres, f"tar -tf {work}/base/base.tar | grep -E '^{path}(_|$)'")
    result = {
        "logical_default": {
            "export_file": found(unlogged, f"{work}/default.sql"),
            "control": found(logged, f"{work}/default.sql"),
        },
        "logical_no_unlogged_table_data": {
            "export_file": found(unlogged, f"{work}/flagged.sql"),
            "control": found(logged, f"{work}/flagged.sql"),
        },
        "physical": {
            "export_file": found(unlogged, f"{work}/base/base.tar"),
            "control": found(logged, f"{work}/base/base.tar"),
            "export_file_relation_files": members.split(),
        },
    }
    _exec(postgres, f"rm -r {work}")
    physical_ok = (
        not result["physical"]["export_file"]
        and result["physical"]["control"]
        and members.split() == [f"{path}_init"]
    )
    flagged_ok = (
        not result["logical_no_unlogged_table_data"]["export_file"]
        and result["logical_no_unlogged_table_data"]["control"]
    )
    default_ok = not result["logical_default"]["export_file"]
    verdict = (
        "Pass"
        if physical_ok and flagged_ok and default_ok
        else ("Partial" if physical_ok and flagged_ok else "Fail")
    )
    RESULTS["backups"] = {
        "verdict": verdict,
        **result,
        "pg_dump_option_needed": "--no-unlogged-table-data",
    }
    assert physical_ok and flagged_ok, result
    # A default pg_dump includes unlogged table data. The results record names the option.
    assert result["logical_default"]["export_file"] is True
