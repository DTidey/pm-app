"""One export attempt (ARCHITECTURE.md 7.3-7.6): claim, snapshot, render, publish.

Locks follow the single lock order (DEC-29.4): `disclosure_revision`, then `export_job`, then
the outbox lock as the last step. The render holds no transaction or lock.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import signal
import subprocess  # nosec B404: starts the fixed stand-in renderer
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from psycopg import AsyncConnection

from spike0008 import crash
from spike0008.outbox import Event, append_and_commit

RENDER_ENV_ALLOWLIST = ("LANG", "LC_ALL", "PATH")
RENDER_TIMEOUT = 120.0

CLAIM = (
    "UPDATE export_job SET state = 'running', attempt = %(attempt)s"
    " WHERE id = %(id)s AND state IN ('queued', 'running') AND attempt < %(attempt)s"
    " RETURNING user_id, request_revision, render_mode, render_seconds"
)
# The compare-and-set of the publication (ARCHITECTURE.md 7.3, DEC-29.2).
COMPLETE = (
    "UPDATE export_job SET state = 'completed', published_at = now()"
    " WHERE id = %(id)s AND attempt = %(attempt)s AND state = 'running'"
)
FAIL = (
    "UPDATE export_job SET state = 'failed', error = %(error)s"
    " WHERE id = %(id)s AND attempt = %(attempt)s AND state = 'running'"
)


class TerminalExportError(Exception):
    """Validation, permission or disclosure-revision failure: never retried (JOB-02)."""


class RetryableExportError(Exception):
    """Infrastructure failure, for example a render crash: retried within the budget."""


@dataclass
class Claimed:
    user_id: int
    request_revision: int
    render_mode: str
    render_seconds: list[float]


async def log_outcome(conn: AsyncConnection[Any], export_id: int, attempt: int, outcome: str):
    await conn.execute(
        "INSERT INTO attempt_log (export_id, attempt, worker, outcome) VALUES (%s, %s, %s, %s)",
        (export_id, attempt, os.environ.get("SPIKE_WORKER_NAME", "in-process"), outcome),
    )
    await conn.commit()


async def claim(conn: AsyncConnection[Any], export_id: int, attempt: int) -> Claimed | None:
    """The monotonic claim: a late claim by an older attempt changes nothing."""
    cur = await conn.execute(CLAIM, {"id": export_id, "attempt": attempt})
    row = await cur.fetchone()
    await conn.commit()
    return None if row is None else Claimed(row[0], row[1], row[2], list(row[3]))


async def fail(conn: AsyncConnection[Any], export_id: int, attempt: int, error: str) -> bool:
    cur = await conn.execute(FAIL, {"id": export_id, "attempt": attempt, "error": error})
    await conn.commit()
    return cur.rowcount == 1


async def snapshot(conn: AsyncConnection[Any], job: Claimed, staging: Path) -> int:
    """Read-only REPEATABLE READ snapshot: no transaction ID, so it delays no event."""
    await conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    cur = await conn.execute("SELECT value FROM disclosure_revision")
    row = await cur.fetchone()
    assert row is not None
    revision = int(row[0])
    if revision != job.request_revision:
        await conn.rollback()
        raise TerminalExportError("disclosure_revision")
    cur = await conn.execute(
        "SELECT project_id FROM access_grant WHERE user_id = %s ORDER BY project_id",
        (job.user_id,),
    )
    with staging.open("w", encoding="utf-8") as handle:
        async for (project_id,) in cur:
            handle.write(json.dumps({"project_id": project_id}) + "\n")
    await conn.rollback()  # read-only: nothing to commit
    return revision


async def render(job: Claimed, attempt: int, staging: Path, output: Path) -> None:
    """Run the renderer as a new process: no fork of the worker, no inherited descriptor.

    The worker awaits the process, so its event loop keeps sending Procrastinate heartbeats.
    """
    seconds = job.render_seconds[min(attempt, len(job.render_seconds)) - 1]
    env = {key: os.environ[key] for key in RENDER_ENV_ALLOWLIST if key in os.environ}
    renderer = Path(__file__).with_name("render.py")
    with staging.open("rb") as stdin, output.open("wb") as stdout:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            str(renderer),
            job.render_mode,
            str(seconds),
            str(attempt),
            stdin=stdin,
            stdout=stdout,
            stderr=subprocess.DEVNULL,
            env=env,
            close_fds=True,
            start_new_session=True,
        )
        try:
            returncode = await asyncio.wait_for(proc.wait(), RENDER_TIMEOUT)
        except TimeoutError:
            os.killpg(proc.pid, signal.SIGKILL)  # the renderer's whole process group
            await proc.wait()
            raise RetryableExportError("render timeout") from None
    if returncode != 0:
        raise RetryableExportError(f"render exit {returncode}")


async def publish(
    conn: AsyncConnection[Any],
    export_id: int,
    attempt: int,
    revision: int,
    user_id: int,
    content: bytes,
) -> bool:
    """One transaction: JOB-04 checks, compare-and-set, file insert, outbox event, commit."""
    cur = await conn.execute("SELECT value FROM disclosure_revision FOR SHARE")
    row = await cur.fetchone()
    assert row is not None
    if int(row[0]) != revision:
        await conn.rollback()
        raise TerminalExportError("disclosure_revision")
    cur = await conn.execute("SELECT enabled FROM spike_user WHERE id = %s", (user_id,))
    row = await cur.fetchone()
    if row is None or not row[0]:
        await conn.rollback()
        raise TerminalExportError("permission")
    cur = await conn.execute(COMPLETE, {"id": export_id, "attempt": attempt})
    if cur.rowcount != 1:
        await conn.rollback()  # an obsolete attempt: no file is stored
        return False
    await conn.execute(
        "INSERT INTO export_file (export_id, attempt, content) VALUES (%s, %s, %s)",
        (export_id, attempt, content),
    )
    event = Event("export.changed", {"export_id": export_id, "topic": f"user:{user_id}"})
    await append_and_commit(conn, [event])
    return True


def empty_dir(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)


async def run_attempt(
    conn: AsyncConnection[Any], export_id: int, attempt: int, tmp: Path, budget: int
) -> str:
    """Run one attempt. Return the outcome, or raise for Procrastinate's retry decision."""
    crash.point("export_before_claim")
    await crash.pause("export_before_claim")
    job = await claim(conn, export_id, attempt)
    if job is None:
        await log_outcome(conn, export_id, attempt, "obsolete_claim")
        return "obsolete_claim"
    empty_dir(tmp)  # the worker runs one attempt at a time: clear the last attempt's files
    try:
        revision = await snapshot(conn, job, tmp / "staging.jsonl")
        try:
            await render(job, attempt, tmp / "staging.jsonl", tmp / "output.pdf")
        except RetryableExportError:
            if attempt >= budget:
                await fail(conn, export_id, attempt, "render_failed")
                await log_outcome(conn, export_id, attempt, "failed_budget")
            else:
                await log_outcome(conn, export_id, attempt, "render_failed")
            raise
        crash.point("export_before_publish")
        content = (tmp / "output.pdf").read_bytes()
        published = await publish(conn, export_id, attempt, revision, job.user_id, content)
    except TerminalExportError as exc:
        await fail(conn, export_id, attempt, str(exc))
        await log_outcome(conn, export_id, attempt, f"terminal_{exc}")
        raise
    finally:
        empty_dir(tmp)
    outcome = "published" if published else "obsolete_publish"
    await log_outcome(conn, export_id, attempt, outcome)
    return outcome
