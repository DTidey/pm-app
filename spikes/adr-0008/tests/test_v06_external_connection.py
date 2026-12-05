"""Validation 6: jobs created on the relay's own connection roll back with the transaction and
commit with the cursor update (ADR-0008 "Why not create jobs in the same transaction?", R-017).

The jobs consumer runs in this process: a SQLAlchemy AsyncSession, and Procrastinate's
`configure(connection=...)` on the session's psycopg connection.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import psycopg
import pytest
from spike_support import rows, scalar, write_result
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from spike0008 import jobs, relay
from spike0008.db import sqlalchemy_url
from spike0008.outbox import Event, append_and_commit


class Injected(Exception):
    pass


@pytest.fixture
async def opened(dsn: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(sqlalchemy_url(dsn))
    async with jobs.use_dsn(dsn).open_async():
        try:
            yield engine
        finally:
            await engine.dispose()


async def write_task_events(dsn: str, count: int) -> list[int]:
    async with await psycopg.AsyncConnection.connect(dsn) as conn:
        events = [
            Event("task.changed", {"task_id": n, "topic": "project-board:1"}) for n in range(count)
        ]
        return (await append_and_commit(conn, events)).positions


async def test_jobs_roll_back_and_commit_with_cursor(
    dsn: str, opened: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    positions = await write_task_events(dsn, 3)
    seen_outside: list[int] = []

    def fail_before_commit(name: str) -> None:
        if name == "jobs_before_commit":
            with psycopg.connect(dsn) as other:
                row = other.execute("SELECT count(*) FROM procrastinate_jobs").fetchone()
                seen_outside.append(row[0] if row else -1)
            raise Injected

    monkeypatch.setattr(relay.crash, "point", fail_before_commit)
    with pytest.raises(Injected):
        await relay.jobs_step(opened, jobs.app)
    after_rollback = {
        "jobs": await scalar(dsn, "SELECT count(*) FROM procrastinate_jobs"),
        "effect_rows": await scalar(dsn, "SELECT count(*) FROM outbox_job_effect"),
        "cursor": await scalar(
            dsn, "SELECT last_pos FROM outbox_relay_progress WHERE consumer = 'jobs'"
        ),
    }
    assert seen_outside == [0], "another connection saw an uncommitted job"
    assert after_rollback == {"jobs": 0, "effect_rows": 0, "cursor": 0}

    monkeypatch.setattr(relay.crash, "point", lambda name: None)
    assert await relay.jobs_step(opened, jobs.app) == 3
    xmins = await rows(
        dsn,
        "SELECT 'job', xmin::text FROM procrastinate_jobs"
        " UNION ALL SELECT 'effect', xmin::text FROM outbox_job_effect"
        " UNION ALL SELECT 'cursor', xmin::text FROM outbox_relay_progress"
        " WHERE consumer = 'jobs'",
    )
    cursor = await scalar(dsn, "SELECT last_pos FROM outbox_relay_progress WHERE consumer = 'jobs'")
    assert cursor == positions[-1]
    assert sum(1 for kind, _ in xmins if kind == "job") == 6
    assert len({xmin for _, xmin in xmins}) == 1, f"not one transaction: {xmins}"
    linked = await scalar(
        dsn,
        "SELECT count(*) FROM outbox_job_effect e JOIN procrastinate_jobs j"
        " ON j.id = e.procrastinate_job_id",
    )
    assert linked == 6
    write_result(
        "v06",
        {
            "result": "Pass",
            "events": 3,
            "jobs_seen_by_other_connection_before_commit": seen_outside[0],
            "after_rollback": after_rollback,
            "after_commit": {
                "jobs": 6,
                "cursor": cursor,
                "transaction_ids": sorted({xmin for _, xmin in xmins}),
            },
        },
    )


async def test_fallback_creates_at_least_once_effect_once(
    dsn: str, opened: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The non-atomic fallback of ADR-0008: a crash after a job committed creates a duplicate
    job. The idempotent job keeps the effect to one (R-017 "non-atomic fallback")."""
    await write_task_events(dsn, 3)
    monkeypatch.setattr(relay, "ATOMIC", False)
    crashed: list[str] = []

    def fail_once_after_defer(name: str) -> None:
        if name == "jobs_after_defer" and not crashed:
            crashed.append(name)
            raise Injected

    monkeypatch.setattr(relay.crash, "point", fail_once_after_defer)
    with pytest.raises(Injected):
        await relay.jobs_step(opened, jobs.app)
    assert await relay.jobs_step(opened, jobs.app) == 3
    await jobs.app.run_worker_async(queues=["default"], wait=False, install_signal_handlers=False)
    counts = {
        "jobs": await scalar(
            dsn, "SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'apply_effect'"
        ),
        "unique_rows": await scalar(dsn, "SELECT count(*) FROM outbox_job_effect"),
        "effects": await scalar(dsn, "SELECT count(*) FROM event_effect"),
        "executions": await scalar(dsn, "SELECT count(*) FROM effect_attempt"),
    }
    assert counts == {"jobs": 7, "unique_rows": 6, "effects": 6, "executions": 7}
    write_result("v06_fallback", {"result": "Pass", **counts})
