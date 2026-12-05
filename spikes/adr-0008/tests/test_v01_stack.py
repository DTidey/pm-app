"""Validation 1: FastAPI, SQLAlchemy async and Procrastinate with psycopg 3 on PostgreSQL 17."""

from __future__ import annotations

import importlib.metadata
import time

import psycopg
import sqlalchemy
from spike_support import Processes, asgi, scalar, wait_until, write_result

from spike0008.api import create_app


async def test_request_to_published_file(dsn: str, processes: Processes) -> None:
    server_version = await scalar(dsn, "SHOW server_version")
    ssl_in_use = await scalar(dsn, "SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()")
    assert server_version.startswith("17."), server_version
    assert ssl_in_use is True
    await scalar(dsn, "INSERT INTO spike_user (id) VALUES (1) RETURNING id")
    await scalar(dsn, "INSERT INTO access_grant VALUES (1, 10), (1, 11) RETURNING 1")

    processes.relay()
    processes.worker("worker", "default")
    processes.worker("export-worker", "exports", "--no-catch-up")
    app = create_app(dsn)
    started = time.monotonic()
    try:
        status, body = await asgi(app, "POST", "/exports", {"user_id": 1})
        assert status == 202, body
        export_id = body["id"]

        async def completed() -> object:
            _, state = await asgi(app, "GET", f"/exports/{export_id}")
            return state if state["state"] == "completed" else None

        state = await wait_until(completed, timeout=30)
        elapsed = time.monotonic() - started
        jobs_before_second = await scalar(
            dsn, "SELECT count(*) FROM procrastinate_jobs WHERE task_name = 'export_report'"
        )
        status, second = await asgi(app, "POST", "/exports", {"user_id": 1})
    finally:
        await app.state.engine.dispose()

    assert state == {"state": "completed", "attempt": 1, "error": None, "file_attempt": 1}
    content = await scalar(
        dsn, "SELECT content FROM export_file WHERE export_id = %s", (export_id,)
    )
    assert bytes(content).startswith(b"%PDF-spike attempt=1 rows=2")
    # The request created no job: only the relay did, once, from the outbox event.
    assert jobs_before_second == 1
    assert status == 202, "a completed export frees the one-export-per-user slot"
    write_result(
        "v01",
        {
            "result": "Pass",
            "postgresql": server_version,
            "tls": ssl_in_use,
            "python": ".".join(map(str, __import__("sys").version_info[:3])),
            "procrastinate": importlib.metadata.version("procrastinate"),
            "psycopg": psycopg.__version__,
            "sqlalchemy": sqlalchemy.__version__,
            "fastapi": importlib.metadata.version("fastapi"),
            "request_to_published_seconds": round(elapsed, 3),
            "second_request": second,
        },
    )
