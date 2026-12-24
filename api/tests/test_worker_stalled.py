"""The stalled-job task with the attempt budget check -- packet 104 AC5.

ARCHITECTURE.md 7.3 (P): the stalled-job retry checks the JOB-02 budget itself, because
Procrastinate's `retry_job()` does not apply the retry strategy (ADR-0008 spike, observation 2).
The test job has a budget of 3 runs. A stalled job is a `doing` job whose worker sent no
heartbeat for 60 seconds.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.worker.app import app
from pm.worker.stalled import STALL_SECONDS, attempt_budget, recover_stalled_jobs
from worker_support import (
    PROBE_BUDGET,
    PROBE_TASK,
    clean_worker_tables,
    open_jobs_app,
    rows,
)


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def jobs_app(identity_urls: tuple[str, str]) -> AsyncIterator[App]:
    async with open_jobs_app(identity_urls[1]) as opened:
        yield opened


async def _worker(owner: AsyncEngine, heartbeat_age: float) -> int:
    async with owner.begin() as connection:
        worker = await connection.scalar(
            text(
                "INSERT INTO procrastinate_workers (last_heartbeat)"
                " VALUES (now() - make_interval(secs => :age)) RETURNING id"
            ),
            {"age": heartbeat_age},
        )
    assert isinstance(worker, int)
    return worker


async def _running_job(
    owner: AsyncEngine,
    attempts: int,
    *,
    task: str = PROBE_TASK,
    queue: str = "default",
    heartbeat_age: float = STALL_SECONDS + 30,
) -> int:
    """A `doing` job after `attempts` ended runs, on a worker whose heartbeat is that old."""
    worker = await _worker(owner, heartbeat_age)
    async with owner.begin() as connection:
        job = await connection.scalar(
            text(
                "INSERT INTO procrastinate_jobs (queue_name, task_name, args, status, attempts,"
                " worker_id) VALUES (:queue, :task, '{}', 'doing', :attempts, :worker)"
                " RETURNING id"
            ),
            {"queue": queue, "task": task, "attempts": attempts, "worker": worker},
        )
    assert isinstance(job, int)
    return job


async def _state(owner: AsyncEngine, job: int) -> tuple[str, int]:
    ((status, attempts),) = await rows(
        owner, "SELECT status::text, attempts FROM procrastinate_jobs WHERE id = :id", id=job
    )
    return status, attempts


# AC5: below the budget a stalled job is retried (run 1 and run 2 of 3). At the budget, run 3,
# it fails and stays visible.
@pytest.mark.parametrize(
    ("attempts", "expected", "counts"),
    [(0, ("todo", 1), (1, 0)), (1, ("todo", 2), (1, 0)), (2, ("failed", 3), (0, 1))],
    ids=["run-1", "run-2", "run-3-at-budget"],
)
async def test_stalled_job_budget(
    owner: AsyncEngine,
    jobs_app: App,
    attempts: int,
    expected: tuple[str, int],
    counts: tuple[int, int],
) -> None:
    job = await _running_job(owner, attempts)
    assert await recover_stalled_jobs(jobs_app) == counts
    assert await _state(owner, job) == expected


# AC5 (spike observation 2): a job that kills its worker on every run ends `failed` after
# exactly 3 runs, not in an endless retry
async def test_job_that_always_stalls_ends_failed(owner: AsyncEngine, jobs_app: App) -> None:
    job = await _running_job(owner, 0)
    runs = 1
    while True:
        await recover_stalled_jobs(jobs_app)
        if (await _state(owner, job))[0] != "todo":
            break
        worker = await _worker(owner, STALL_SECONDS + 30)
        async with owner.begin() as connection:  # the next run claims the job and dies too
            await connection.execute(
                text(
                    "UPDATE procrastinate_jobs SET status = 'doing', worker_id = :w WHERE id = :id"
                ),
                {"w": worker, "id": job},
            )
        runs += 1
    assert runs == PROBE_BUDGET
    assert await _state(owner, job) == ("failed", PROBE_BUDGET)


# AC5 adversarial: a job whose worker sends heartbeats is not stalled, however long it runs
async def test_adversarial_live_worker_not_stalled(owner: AsyncEngine, jobs_app: App) -> None:
    job = await _running_job(owner, 0, heartbeat_age=STALL_SECONDS - 30)
    assert await recover_stalled_jobs(jobs_app) == (0, 0)
    assert await _state(owner, job) == ("doing", 0)


# AC5 adversarial: a task with no bounded retry strategy, or one this worker does not know, has a
# budget of one run. Its stalled job fails at once.
@pytest.mark.parametrize("task", ["retry_stalled_jobs", "no_such_task"])
async def test_adversarial_unbounded_or_unknown_task_fails(
    owner: AsyncEngine, jobs_app: App, task: str
) -> None:
    job = await _running_job(owner, 0, task=task)
    assert await recover_stalled_jobs(jobs_app) == (0, 1)
    assert await _state(owner, job) == ("failed", 1)


# AC5 adversarial: the task recovers the `default` queue only. An `exports` job waits for the
# export worker of Increment 6.
async def test_adversarial_other_queue_untouched(owner: AsyncEngine, jobs_app: App) -> None:
    job = await _running_job(owner, 0, queue="exports")
    assert await recover_stalled_jobs(jobs_app) == (0, 0)
    assert await _state(owner, job) == ("doing", 0)


# AC5: the budget is the retry count of the task plus the first run
def test_attempt_budget() -> None:
    assert attempt_budget(app, PROBE_TASK) == PROBE_BUDGET
    assert attempt_budget(app, "retry_stalled_jobs") == 1
    assert attempt_budget(app, "no_such_task") == 1
