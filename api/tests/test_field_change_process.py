"""The CF-10 job with real worker processes -- packet 110 AC4 and AC5 (review round 2).

Spec 065 section g: an attempt stopped with `SIGSTOP` while a second attempt runs, then resumed,
and a worker killed on every claim. Each test starts its own `pm.worker` processes
(`field_change_worker.py`) against the testcontainers database and signals only those PIDs. The
real relay dispatches the request, the real Procrastinate worker runs the job, and the test runs
the real stalled-job task (`recover_stalled_jobs`) with a 3-second stall limit instead of 60.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import signal
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

import pm
from access_support import World
from detail_support import new_task
from field_change_support import change_row, convert, job_row, runtime_engine, set_value, values_of
from field_support import new_field
from outbox_support import highest_pos, types_after
from pm.worker import stalled
from pm.worker.field_change import reconcile
from worker_support import clean_worker_tables, open_jobs_app, until

LAUNCHER = Path(__file__).with_name("field_change_worker.py")
SOURCE = Path(pm.__file__).parent.parent
STALL_SECONDS = 3.0  # the test stall limit. The workers send a heartbeat every 0.5 seconds
WAIT = 60.0


class WorkerProcess:
    """One `pm.worker` process that this test started. Only its own PID gets a signal."""

    def __init__(self, runtime_url: str, log: Path, pause: float) -> None:
        self._url, self._log, self._pause = runtime_url, log, pause
        self.process: asyncio.subprocess.Process | None = None

    async def start(self) -> None:
        env = {key: value for key, value in os.environ.items() if not key.startswith("PM_")}
        tests = str(Path(__file__).parent)
        env |= {
            "PM_DATABASE_URL": self._url,
            "PYTHONPATH": os.pathsep.join([str(SOURCE), tests]),
            "P110_PAUSE_AFTER_CLAIM": str(self._pause),
        }
        with self._log.open("ab") as log:
            self.process = await asyncio.create_subprocess_exec(
                sys.executable, str(LAUNCHER), env=env, stdout=asyncio.subprocess.PIPE, stderr=log
            )

    async def claimed(self) -> tuple[int, int]:
        """The job ID and run of the next claim that this process prints."""
        assert self.process is not None and self.process.stdout is not None
        async with asyncio.timeout(WAIT):
            while True:
                line = (await self.process.stdout.readline()).decode()
                assert line, f"the worker ended: {self._log.read_text()[-2000:]}"
                if line.startswith("claimed "):
                    _word, job_id, run = line.split()
                    return int(job_id), int(run)

    def send(self, sig: signal.Signals) -> None:
        assert self.process is not None
        os.kill(self.process.pid, sig)

    async def stop(self) -> None:
        """SIGCONT, then SIGTERM, then SIGKILL after 20 seconds. Only this PID."""
        process = self.process
        if process is None or process.returncode is not None:
            return
        with contextlib.suppress(ProcessLookupError):
            os.kill(process.pid, signal.SIGCONT)
            os.kill(process.pid, signal.SIGTERM)
        try:
            async with asyncio.timeout(20):
                await process.wait()
        except TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                os.kill(process.pid, signal.SIGKILL)
            await process.wait()


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    async for engine in runtime_engine(identity_urls[1]):
        yield engine


@pytest.fixture
async def jobs_app(identity_urls: tuple[str, str]) -> AsyncIterator[App]:
    async with open_jobs_app(identity_urls[1]) as opened:
        yield opened


@pytest.fixture
async def workers(
    identity_urls: tuple[str, str], tmp_path: Path
) -> AsyncIterator[list[WorkerProcess]]:
    started: list[WorkerProcess] = []
    yield started
    for worker in started:
        await worker.stop()


async def _worker(
    workers: list[WorkerProcess], url: str, tmp_path: Path, pause: float
) -> WorkerProcess:
    worker = WorkerProcess(url, tmp_path / f"worker-{len(workers)}.log", pause)
    workers.append(worker)
    await worker.start()
    return worker


async def _recover_stalled(jobs_app: App, monkeypatch: pytest.MonkeyPatch) -> tuple[int, int]:
    """The real stalled-job task of packet 104, with the test stall limit. It waits until the
    stopped or killed worker has sent no heartbeat for that limit."""
    monkeypatch.setattr(stalled, "STALL_SECONDS", STALL_SECONDS)
    await asyncio.sleep(STALL_SECONDS + 1)
    return await stalled.recover_stalled_jobs(jobs_app)


async def _request(app: FastAPI, world: World, values: list[int]) -> tuple[Any, list[str], str]:
    admin = await world.browser(app, "admin")
    field = await new_field(admin, "Count", "number")
    tasks = []
    for value in values:
        task = await new_task(admin, title=f"Counted {value}")
        await set_value(admin, task["id"], field["key"], value)
        tasks.append(task["id"])
    result = await convert(admin, field["id"], "text")
    assert result.status == 202, result.body
    return field, tasks, result.json()["id"]


async def _count(engine: AsyncEngine, sql: str) -> int:
    async with engine.connect() as connection:
        return int(await connection.scalar(text(sql)) or 0)


# AC4 (spec 065 section g, SIGSTOP): worker A claims run 1 and gets SIGSTOP. The stalled-job task
# retries the job. Worker B claims run 2 and applies the change. A gets SIGCONT: its fencing check
# fails, so it changes no value and writes no outbox row. One `field.values_changed` exists
async def test_sigstop_attempt_then_resume(
    app: FastAPI,
    world: World,
    owner: AsyncEngine,
    jobs_app: App,
    identity_urls: tuple[str, str],
    workers: list[WorkerProcess],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field, tasks, change_id = await _request(app, world, [1, 2])
    before = await highest_pos(owner)
    first = await _worker(workers, identity_urls[1], tmp_path, pause=10)
    job_id, run = await first.claimed()
    assert run == 1
    first.send(signal.SIGSTOP)
    assert await _recover_stalled(jobs_app, monkeypatch) == (1, 0)
    second = await _worker(workers, identity_urls[1], tmp_path, pause=0)
    assert await second.claimed() == (job_id, 2)

    async def done() -> bool:
        return bool((await change_row(owner, change_id))["state"] == "done")

    await until(done, WAIT)
    after_second = await highest_pos(owner)
    first.send(signal.SIGCONT)
    await asyncio.sleep(3)  # the resumed execution reaches its fencing check
    assert first.process is not None and first.process.returncode is None
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"], row["job_attempt"]) == ("done", 2, 2)
    assert await highest_pos(owner) == after_second
    assert (await types_after(owner, before)).count("field.values_changed") == 1
    assert await values_of(owner, field["key"]) == {tasks[0]: "1", tasks[1]: "2"}
    assert (await job_row(owner, job_id) or ("missing", 0))[0] == "succeeded"
    changed = "SELECT count(*) FROM activity WHERE action = 'task.custom_values_changed'"
    assert await _count(owner, changed) == 2 + 2  # the two value edits and the two job entries


# AC5 (spec 065 section g, kill on every claim): each worker is killed right after its claim. The
# real stalled-job task retries the job twice and fails it at the Procrastinate budget of 3 runs
# (`attempts + 1 < 3`). One job ID holds all 3 claims. The reconciliation then ends the row
# `failed` at the `runs` budget. No value changes
async def test_sigkill_on_every_claim_ends_failed(
    app: FastAPI,
    world: World,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    identity_urls: tuple[str, str],
    workers: list[WorkerProcess],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field, tasks, change_id = await _request(app, world, [5])
    recovered = []
    job_ids = set()
    for expected_run in (1, 2, 3):
        worker = await _worker(workers, identity_urls[1], tmp_path, pause=3600)
        job_id, run = await worker.claimed()
        job_ids.add(job_id)
        assert run == expected_run
        worker.send(signal.SIGKILL)
        assert worker.process is not None
        assert await worker.process.wait() == -signal.SIGKILL
        row = await change_row(owner, change_id)
        assert (row["state"], row["runs"], row["job_attempt"]) == ("running", run, run)
        recovered.append(await _recover_stalled(jobs_app, monkeypatch))
    assert recovered == [(1, 0), (1, 0), (0, 1)]
    (job_id,) = job_ids
    assert await job_row(owner, job_id) == ("failed", 3)
    await reconcile(runtime, jobs_app)
    row = await change_row(owner, change_id)
    assert (row["state"], row["runs"], row["error"]) == ("failed", 3, "attempts_exhausted")
    assert await values_of(owner, field["key"]) == {tasks[0]: 5}
    assert await _count(owner, "SELECT count(*) FROM procrastinate_jobs WHERE status = 'todo'"
                        " AND task_name = 'apply_field_change'") == 0  # fmt: skip
