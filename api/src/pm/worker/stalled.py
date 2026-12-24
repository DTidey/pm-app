"""The stalled-job task with the attempt budget check (ARCHITECTURE.md 7.2 and 7.3, packet 104).

Procrastinate is the only retry owner, and its worker heartbeat is the lease. A job whose worker
stopped sending heartbeats stays `doing`. This periodic task retries it within its budget and
fails it at the budget. The check is here because Procrastinate's `retry_job()` does not apply
the retry strategy (ADR-0008 spike, observation 2): without it, a job that kills its worker on
every attempt is retried forever.
"""

from __future__ import annotations

import logging

from procrastinate import App, JobContext, RetryStrategy
from procrastinate.jobs import Job, Status

from pm.worker.app import DEFAULT_QUEUE, app

logger = logging.getLogger(__name__)

# P (ARCHITECTURE.md 7.3): a job is stalled when its worker sent no heartbeat for 60 seconds.
STALL_SECONDS = 60.0
# P (ARCHITECTURE.md 7.2): the stalled-job retry runs every minute (cron in UTC).
STALL_CRON = "* * * * *"


def attempt_budget(jobs_app: App, task_name: str) -> int:
    """The total number of runs of a task: its retry count plus the first run.

    JOB-02 asks for bounded retries. A task with no bounded `RetryStrategy`, or a task that this
    worker does not know, has a budget of one run: its stalled job fails at once.
    """
    task = jobs_app.tasks.get(task_name)
    strategy = task.retry_strategy if task is not None else None
    if isinstance(strategy, RetryStrategy) and strategy.max_attempts:
        return strategy.max_attempts + 1
    return 1


async def recover_stalled_jobs(jobs_app: App) -> tuple[int, int]:
    """Retry each stalled job of the `default` queue below its budget, fail it at the budget.

    `attempts` counts the ended runs, so the stalled run is run `attempts + 1`. Return the
    numbers of retried and failed jobs.
    """
    manager = jobs_app.job_manager
    stalled = await manager.get_stalled_jobs(
        queue=DEFAULT_QUEUE, seconds_since_heartbeat=STALL_SECONDS
    )
    retried = failed = 0
    for job in stalled:
        if _below_budget(jobs_app, job):
            await manager.retry_job(job)
            retried += 1
        else:
            await manager.finish_job(job, status=Status.FAILED, delete_job=False)
            failed += 1
    if retried or failed:
        logger.warning("Stalled jobs: %d retried, %d failed at the attempt budget", retried, failed)
    return retried, failed


def _below_budget(jobs_app: App, job: Job) -> bool:
    return job.attempts + 1 < attempt_budget(jobs_app, job.task_name)


@app.periodic(cron=STALL_CRON)
@app.task(
    name="retry_stalled_jobs",
    queue=DEFAULT_QUEUE,
    queueing_lock="retry_stalled_jobs",
    pass_context=True,
)
async def retry_stalled_jobs(context: JobContext, timestamp: int) -> None:
    await recover_stalled_jobs(context.app)
