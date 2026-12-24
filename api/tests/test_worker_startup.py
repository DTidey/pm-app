"""Worker start-up against a test container database -- packet 104 AC3 and AC7.

The worker runs as the runtime role with the settings of the API. It registers one Procrastinate
worker on the `default` queue, runs the periodic stalled-job task and starts the relay, which
creates its cursor and follows the outbox. The API does not depend on it.
"""

from __future__ import annotations

import ast
import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine

import pm
from pm.worker import __main__ as worker_main
from pm.worker import runner
from pm.worker.app import conninfo
from pm.worker.runner import RelayStopped, run
from worker_support import add_event, clean_worker_tables, cursor, rows, runtime_settings, scalar

DEADLINE_SECONDS = 60
# Round 2 Fix 3: the stalled-job task runs once a minute (cron `* * * * *`). Its first run can need
# a full period plus the defer and run time.
STALLED_TASK_DEADLINE_SECONDS = 150


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


async def _until(check: Callable[[], Awaitable[bool]], deadline: float = DEADLINE_SECONDS) -> None:
    async with asyncio.timeout(deadline):
        while not await check():
            await asyncio.sleep(0.1)


# AC3 and AC7: the worker starts against the database, registers itself, runs the periodic
# stalled-job task to `succeeded` and starts the relay, which follows a new outbox event. A stop
# unregisters the worker.
async def test_worker_starts_and_relays(owner: AsyncEngine, identity_urls: tuple[str, str]) -> None:
    task = asyncio.create_task(
        run(runtime_settings(identity_urls[1]), install_signal_handlers=False)
    )
    try:

        async def registered() -> bool:
            return bool(await scalar(owner, "SELECT count(*) FROM procrastinate_workers") == 1)

        async def stalled_task_done() -> bool:
            done = await rows(
                owner,
                "SELECT queue_name FROM procrastinate_jobs"
                " WHERE task_name = 'retry_stalled_jobs' AND status = 'succeeded'",
            )
            return done == [("default",)]

        await _until(registered)
        await _until(stalled_task_done, STALLED_TASK_DEADLINE_SECONDS)
        await _until(lambda: _has_cursor(owner))
        _, pos = await add_event(owner)

        async def relayed() -> bool:
            return await cursor(owner) == pos

        await _until(relayed)
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
    assert await scalar(owner, "SELECT count(*) FROM procrastinate_workers") == 0


async def _has_cursor(owner: AsyncEngine) -> bool:
    return await cursor(owner) is not None


# AC3: the libpq URL keeps the role, the password, the host and the TLS keys of the API URL, and
# drops only the SQLAlchemy driver name. No new secret.
def test_conninfo_from_runtime_url() -> None:
    url = "postgresql+psycopg://rt:p%40ss%3Aw%2Fd@db.example.org:5432/pm?sslmode=verify-full"
    value = conninfo(runtime_settings(url))
    parsed = make_url(value)
    assert value.startswith("postgresql://")
    assert (parsed.username, parsed.password, parsed.host) == ("rt", "p@ss:w/d", "db.example.org")
    assert (parsed.port, parsed.database, dict(parsed.query)) == (
        5432,
        "pm",
        {"sslmode": "verify-full"},
    )


# AC3 adversarial: the worker reads the API settings, so a URL without TLS is refused before any
# connection, as in the API
def test_adversarial_worker_refuses_url_without_tls() -> None:
    with pytest.raises(ValueError, match="sslmode"):
        runtime_settings("postgresql+psycopg://rt:pw@db.example.org:5432/pm")


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
        elif isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
    return names


# AC7: `/readyz` and the API process do not depend on the worker. No API module imports the
# worker package, and only the outbox purge reads the relay tables.
def test_api_does_not_depend_on_the_worker() -> None:
    root = Path(pm.__file__).parent
    importers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if "worker" not in path.relative_to(root).parts[:1]
        and any(name.startswith("pm.worker") for name in _imports(path))
    )
    assert importers == ["db/tables.py", "live/purge.py"]
    assert not any(name.startswith("pm.worker") for name in _imports(root / "health.py"))


async def _failing_relay(*args: object) -> None:
    await asyncio.sleep(0.2)
    raise RuntimeError("relay bug")


async def _ending_relay(*args: object) -> None:
    await asyncio.sleep(0.2)


# Round 2 Fix 1, AC3: when the relay task ends, with an error or without one, `run()` stops the
# Procrastinate worker and raises `RelayStopped`. `python -m pm.worker` then exits non-zero, and
# Compose (`restart: unless-stopped`) starts the process again. The worker unregisters.
@pytest.mark.parametrize("relay", [_failing_relay, _ending_relay], ids=["error", "return"])
async def test_relay_end_stops_the_worker(
    owner: AsyncEngine,
    identity_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    relay: Callable[..., Awaitable[None]],
) -> None:
    monkeypatch.setattr(runner, "run_relay", relay)
    caplog.set_level(logging.ERROR, logger="pm.worker.runner")
    settings = runtime_settings(identity_urls[1])
    async with asyncio.timeout(DEADLINE_SECONDS):
        with pytest.raises(RelayStopped):
            await run(settings, install_signal_handlers=False)
    assert await scalar(owner, "SELECT count(*) FROM procrastinate_workers") == 0
    expected = "RuntimeError" if relay is _failing_relay else "no error"
    messages = [record.getMessage() for record in caplog.records]
    assert f"Outbox relay stopped ({expected}). The worker stops" in messages


# Round 2 Fix 1, AC3: the process entry point exits non-zero when `run()` raises
def test_entry_point_exits_non_zero(
    monkeypatch: pytest.MonkeyPatch, identity_urls: tuple[str, str]
) -> None:
    async def stopped(*args: object, **kwargs: object) -> None:
        raise RelayStopped("the outbox relay stopped")

    monkeypatch.setenv("PM_DATABASE_URL", identity_urls[1])
    monkeypatch.setattr(worker_main, "run", stopped)
    with pytest.raises(RelayStopped):
        worker_main.main()
