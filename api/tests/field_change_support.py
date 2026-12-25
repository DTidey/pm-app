"""Shared helpers of the CF-10 job tests -- packet 110.

The requests go through the API. The relay step and a Procrastinate worker with `wait=False` run
the job, on the runtime role of the test database, in the test process. Nothing here touches a
database outside testcontainers.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from asgi_client import Result
from detail_support import patch_task
from identity_support import Browser
from pm.worker.field_change import ENGINE
from pm.worker.relay import ensure_cursor, jobs_step
from task_support import write_headers


async def convert(
    browser: Browser, field_id: uuid.UUID | str, type_: str, cardinality: str | None = None
) -> Result:
    body: dict[str, Any] = {"type": type_}
    if cardinality is not None:
        body["cardinality"] = cardinality
    path = f"/api/v1/fields/{field_id}/convert"
    encoded = json.dumps(body).encode()
    return await browser.send("POST", path, headers=write_headers(browser), body=encoded)


async def remove_option(
    browser: Browser, field_id: uuid.UUID | str, option_id: str, target: str | None
) -> Result:
    path = f"/api/v1/fields/{field_id}/options/{option_id}/remove"
    encoded = json.dumps({"target_option_id": target}).encode()
    return await browser.send("POST", path, headers=write_headers(browser), body=encoded)


async def set_value(browser: Browser, task_id: str, key: str, value: Any) -> None:
    """Set one custom value on a task with its current detail revision."""
    revision = (await browser.send("GET", f"/api/v1/tasks/{task_id}")).json()["detail_revision"]
    result = await patch_task(browser, task_id, {"custom_values": {key: value}}, revision)
    assert result.status == 200, result.body


async def dispatch(runtime: AsyncEngine, jobs_app: App) -> int:
    """One relay step: the jobs consumer creates the jobs of the new events."""
    await ensure_cursor(runtime)
    return await jobs_step(runtime, jobs_app)


async def work(runtime: AsyncEngine, jobs_app: App) -> None:
    """A Procrastinate worker that runs every due job of the `default` queue, then stops."""
    await jobs_app.run_worker_async(
        queues=["default"],
        wait=False,
        concurrency=1,
        install_signal_handlers=False,
        listen_notify=False,
        additional_context={ENGINE: runtime},
    )


async def dispatch_and_work(runtime: AsyncEngine, jobs_app: App) -> None:
    await dispatch(runtime, jobs_app)
    await work(runtime, jobs_app)


async def change_row(engine: AsyncEngine, change_id: uuid.UUID | str) -> dict[str, Any]:
    async with engine.connect() as connection:
        row = (
            await connection.execute(
                text(
                    "SELECT state, runs, job_attempt, procrastinate_job_id, error"
                    " FROM field_change WHERE id = :id"
                ),
                {"id": str(change_id)},
            )
        ).one()
    return dict(row._mapping)


async def job_row(engine: AsyncEngine, job_id: int) -> tuple[str, int] | None:
    async with engine.connect() as connection:
        row = (
            await connection.execute(
                text("SELECT status::text, attempts FROM procrastinate_jobs WHERE id = :id"),
                {"id": job_id},
            )
        ).one_or_none()
    return None if row is None else (row[0], row[1])


async def values_of(engine: AsyncEngine, key: str) -> dict[str, Any]:
    """Each task ID with its stored value of `key`."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text("SELECT id, custom_values -> :key FROM task WHERE custom_values ? :key"),
            {"key": key},
        )
        return {str(row[0]): row[1] for row in rows}


async def activity_count(engine: AsyncEngine, task_id: str, key: str) -> int:
    async with engine.connect() as connection:
        found = await connection.scalar(
            text(
                "SELECT count(*) FROM activity WHERE task_id = :task"
                " AND action = 'task.custom_values_changed'"
                " AND details -> 'changes' -> 0 ->> 'key' = :key"
            ),
            {"task": task_id, "key": key},
        )
    return int(found or 0)


async def runtime_engine(runtime_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(runtime_url)
    try:
        yield engine
    finally:
        await engine.dispose()
