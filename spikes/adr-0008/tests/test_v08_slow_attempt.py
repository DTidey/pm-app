"""Validation 8 (R-019, N-007, N-008, DEC-29.2): a slow attempt overlaps a retry.

The heartbeat stops because the test sends SIGSTOP to the export worker process. The render
subprocess keeps running, as it does when a worker's event loop stalls. SIGCONT resumes the
worker later. Two export worker processes run, so that the retried attempt overlaps the old one.
Expiry uses a controllable clock: the test sets `published_at` before now.
"""

from __future__ import annotations

import asyncio
import signal
import uuid
from collections.abc import Iterator

import pytest
from spike_support import (
    Processes,
    add_users,
    execute,
    export_state,
    request_export,
    rows,
    scalar,
    wait_until,
    write_result,
)
from testcontainers.community.postgres import PostgresContainer

RESULTS: dict[str, dict[str, object]] = {}


@pytest.fixture(scope="module", autouse=True)
def _write_module_result() -> Iterator[None]:
    yield
    if RESULTS:
        verdicts = {r["verdict"] for r in RESULTS.values()}
        verdict = "Pass" if verdicts == {"Pass"} else "Fail" if "Fail" in verdicts else "Partial"
        write_result("v08", {"result": verdict, **RESULTS})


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
    await add_users(dsn, 1)
    processes.relay()
    processes.worker("worker", "default")
    processes.worker("export-x", "exports", "--no-catch-up", SPIKE_PAUSE="export_before_claim:3")
    export_id = await request_export(dsn, 1, seconds=[0.5])
    await wait_until(
        lambda: scalar(
            dsn, "SELECT status = 'doing' FROM procrastinate_jobs WHERE task_name = 'export_report'"
        ),
        20,
        0.05,
    )
    processes.signal("export-x", signal.SIGSTOP)  # stopped before its claim
    processes.worker("export-y", "exports", "--no-catch-up")
    await wait_state(dsn, export_id, "completed", 2)
    processes.signal("export-x", signal.SIGCONT)
    await wait_until(lambda: scalar(dsn, "SELECT count(*) = 2 FROM attempt_log"), 20)

    log = await attempt_log(dsn, export_id)
    final = await export_state(dsn, export_id)
    ok = log == [(2, "export-y", "published"), (1, "export-x", "obsolete_claim")] and final == (
        "completed",
        2,
        None,
    )
    RESULTS["late_claim"] = {
        "verdict": "Pass" if ok else "Fail",
        "attempt_log": log,
        "final": final,
    }
    assert ok, RESULTS["late_claim"]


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
