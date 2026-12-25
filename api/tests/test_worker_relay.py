"""The outbox relay jobs consumer -- packet 104 AC4.

ADR-0008 item 3, ARCHITECTURE.md 6.2 and 7.1: the consumer creates the jobs of a batch and
advances its cursor in one transaction on its own connection, with `outbox_job_effect` as the
guard. A crash at any point commits all of the batch or none of it. A replayed event creates no
second job. The tests run as the runtime role, so they also check its grants.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from collections.abc import AsyncIterator, Mapping
from typing import Any

import pytest
from procrastinate import App
from procrastinate.exceptions import ConnectorException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from pm.db.engine import driver_connect_args
from pm.worker import relay
from pm.worker.app import conninfo
from pm.worker.relay import (
    BATCH,
    JOB_KINDS,
    RELAY_LOCK_KEY,
    JobKind,
    ensure_cursor,
    jobs_step,
    run_relay,
)
from worker_support import (
    PROBE_KINDS,
    PROBE_TASK,
    add_event,
    clean_worker_tables,
    cursor,
    open_jobs_app,
    probe_jobs,
    relay_locks,
    rows,
    runtime_settings,
    scalar,
    until,
)


class Crash(Exception):
    """A process death in the batch transaction. The connection rolls the transaction back."""


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


@pytest.fixture
async def jobs_app(identity_urls: tuple[str, str]) -> AsyncIterator[App]:
    async with open_jobs_app(identity_urls[1]) as opened:
        yield opened


async def _guards(engine: AsyncEngine) -> list[tuple[Any, ...]]:
    return await rows(engine, "SELECT event_id::text, job_kind FROM outbox_job_effect")


# AC4: one job for each event of a registered type, one guard row each, and the cursor at the
# last event. An event type with no job kind only moves the cursor.
async def test_relay_creates_one_job_per_event(
    owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    await ensure_cursor(runtime)
    first, _ = await add_event(owner)
    await add_event(owner, "column.changed")
    second, last = await add_event(owner)
    assert await jobs_step(runtime, jobs_app, PROBE_KINDS) == 3
    assert await probe_jobs(owner) == [str(first), str(second)]
    assert sorted(await _guards(owner)) == sorted(
        [(str(first), "test_probe_job"), (str(second), "test_probe_job")]
    )
    assert await cursor(owner) == last
    assert await jobs_step(runtime, jobs_app, PROBE_KINDS) == 0


# AC4 (spec 065 section i): I3-18 registered no job kind, so the relay passes over every event
# type, as the spike's `JOB_KINDS.get(event_type, ())`. Packet 110 registers only
# `field.change_requested`.
async def test_relay_passes_over_every_event_type(
    owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    assert set(JOB_KINDS) == {"field.change_requested"}
    await ensure_cursor(runtime)
    await add_event(owner)
    _, last = await add_event(owner, "access.changed")
    assert await jobs_step(runtime, jobs_app) == 2
    assert await scalar(owner, "SELECT count(*) FROM procrastinate_jobs") == 0
    assert await _guards(owner) == []
    assert await cursor(owner) == last


def _crash_before_insert(original: Any) -> Any:
    async def crashed(*args: Any) -> int:
        raise Crash

    return crashed


def _crash_after_insert(original: Any) -> Any:
    async def crashed(*args: Any) -> int:
        await original(*args)
        raise Crash

    return crashed


CRASH_POINTS = {
    "before-job-insert": ("_defer", _crash_before_insert),
    "after-job-insert": ("_defer", _crash_after_insert),
    "before-cursor-update": ("_advance_cursor", _crash_before_insert),
}


# AC4 (ADR-0008 validation 2 and 6): a crash before the job insert, after it, or before the
# cursor update leaves no job, no guard row and the old cursor. The next batch creates exactly one
# job for each event.
@pytest.mark.parametrize("point", sorted(CRASH_POINTS))
async def test_relay_crash_points(
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    monkeypatch: pytest.MonkeyPatch,
    point: str,
) -> None:
    await ensure_cursor(runtime)
    events = [(await add_event(owner))[0] for _ in range(3)]
    name, crash = CRASH_POINTS[point]
    original = getattr(relay, name)
    monkeypatch.setattr(relay, name, crash(original))
    with pytest.raises(Crash):
        await jobs_step(runtime, jobs_app, PROBE_KINDS)
    assert await scalar(owner, "SELECT count(*) FROM procrastinate_jobs") == 0
    assert await _guards(owner) == []
    assert await cursor(owner) == 0
    monkeypatch.setattr(relay, name, original)
    assert await jobs_step(runtime, jobs_app, PROBE_KINDS) == 3
    assert await probe_jobs(owner) == [str(event) for event in events]


# AC4 (ADR-0008 item 3): a replayed event creates no second job. The cursor goes back to 0, as
# after a restore, and the guard row stops the second job.
async def test_replayed_event_creates_no_second_job(
    owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    await ensure_cursor(runtime)
    event, last = await add_event(owner)
    assert await jobs_step(runtime, jobs_app, PROBE_KINDS) == 1
    async with owner.begin() as connection:
        await connection.execute(text("UPDATE outbox_relay_progress SET last_pos = 0"))
    assert await jobs_step(runtime, jobs_app, PROBE_KINDS) == 1
    assert await probe_jobs(owner) == [str(event)]
    assert len(await _guards(owner)) == 1
    assert await cursor(owner) == last


# AC4 adversarial: two relays that run at the same time create one job for each event. The
# cursor row lock makes the second batch wait and then read past the first.
async def test_adversarial_concurrent_relays(
    owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    await ensure_cursor(runtime)
    events = [(await add_event(owner))[0] for _ in range(5)]
    counts = await asyncio.gather(
        jobs_step(runtime, jobs_app, PROBE_KINDS), jobs_step(runtime, jobs_app, PROBE_KINDS)
    )
    assert sorted(counts) == [0, 5]
    assert await probe_jobs(owner) == [str(event) for event in events]


# AC4 adversarial (DEC-37.10): a permanent gap from a rolled-back `pos` is skipped, and a batch
# reads at most BATCH events
async def test_adversarial_gap_and_batch_limit(
    owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    await ensure_cursor(runtime)
    await add_event(owner)
    async with owner.connect() as connection:
        await connection.execute(text("SELECT nextval('outbox_pos')"))  # never committed
    for _ in range(BATCH + 4):
        _, last = await add_event(owner)
    assert await jobs_step(runtime, jobs_app, PROBE_KINDS) == BATCH
    assert await jobs_step(runtime, jobs_app, PROBE_KINDS) == 5
    assert len(await probe_jobs(owner)) == BATCH + 5
    assert await cursor(owner) == last


# AC4 adversarial: a job kind without a task fails the whole batch. No guard row stays, so a
# later fix still creates the job.
async def test_adversarial_unknown_task_commits_nothing(
    owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    await ensure_cursor(runtime)
    await add_event(owner)
    broken = {"task.changed": (JobKind(name="no_such_task", arguments=lambda e, p: {}),)}
    with pytest.raises(KeyError):
        await jobs_step(runtime, jobs_app, broken)
    assert await _guards(owner) == []
    assert await cursor(owner) == 0


# AC4: the cursor starts at 0 once. A second start keeps a cursor that moved.
async def test_ensure_cursor_keeps_progress(owner: AsyncEngine, runtime: AsyncEngine) -> None:
    await ensure_cursor(runtime)
    assert await cursor(owner) == 0
    async with owner.begin() as connection:
        await connection.execute(text("UPDATE outbox_relay_progress SET last_pos = 42"))
    await ensure_cursor(runtime)
    assert await cursor(owner) == 42


# ---- Round 2: the relay loop and the single active relay ----


@pytest.fixture
def relay_target(identity_urls: tuple[str, str]) -> tuple[str, dict[str, Any]]:
    """The libpq URL and the connect arguments of the runtime role, as `run()` passes them."""
    settings = runtime_settings(identity_urls[1])
    return conninfo(settings), driver_connect_args(tls_required=settings.tls_required)


def _missing_task(monkeypatch: pytest.MonkeyPatch) -> str:
    kind = JobKind(name="no_such_task", arguments=lambda e, p: {})
    monkeypatch.setattr(relay, "JOB_KINDS", {"task.changed": (kind,)})
    return "KeyError"


def _bad_arguments(monkeypatch: pytest.MonkeyPatch) -> str:
    def arguments(event_id: uuid.UUID, payload: Mapping[str, Any]) -> dict[str, Any]:
        raise ValueError(f"no field in {dict(payload)}")

    kind = JobKind(name=PROBE_TASK, arguments=arguments)
    monkeypatch.setattr(relay, "JOB_KINDS", {"task.changed": (kind,)})
    return "ValueError"


def _connector_error(monkeypatch: pytest.MonkeyPatch) -> str:
    # Procrastinate wraps a driver error of `defer_async` in ConnectorException, which is not a
    # psycopg.Error.
    async def defer(*args: Any) -> int:
        raise ConnectorException

    monkeypatch.setattr(relay, "JOB_KINDS", PROBE_KINDS)
    monkeypatch.setattr(relay, "_defer", defer)
    return "ConnectorException"


FAILURES = {
    "missing-task": _missing_task,
    "bad-arguments": _bad_arguments,
    "connector-error": _connector_error,
}


def _failures(caplog: pytest.LogCaptureFixture, name: str) -> int:
    line = f"Outbox relay failed ({name}). Restart in 1 second"
    return sum(record.getMessage() == line for record in caplog.records)


# Round 2 Fix 1, AC4 (spec edge case "A job kind whose task is missing"): any failure of a batch
# logs the error class only, leaves no job, no guard row and the old cursor, and the relay retries
# the same batch instead of ending. After the fault goes, the retry creates the job.
@pytest.mark.parametrize("failure", sorted(FAILURES))
async def test_relay_loop_retries_a_failing_batch(
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    relay_target: tuple[str, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    failure: str,
) -> None:
    monkeypatch.setattr(relay, "POLL_SECONDS", 0.05)
    original_defer = relay._defer
    caplog.set_level(logging.INFO, logger="pm.worker.relay")
    event, pos = await add_event(owner)
    name = FAILURES[failure](monkeypatch)
    task = asyncio.create_task(run_relay(runtime, jobs_app, *relay_target))
    try:

        async def retried() -> bool:
            return _failures(caplog, name) >= 3

        await until(retried, deadline=30)
        assert not task.done()
        assert await cursor(owner) == 0
        assert await scalar(owner, "SELECT count(*) FROM procrastinate_jobs") == 0
        assert await _guards(owner) == []
        assert not any(str(event) in record.getMessage() for record in caplog.records)
        monkeypatch.setattr(relay, "JOB_KINDS", PROBE_KINDS)
        monkeypatch.setattr(relay, "_defer", original_defer)

        async def relayed() -> bool:
            return await cursor(owner) == pos

        await until(relayed, deadline=30)
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
    assert await probe_jobs(owner) == [str(event)]


async def _start_relay(
    runtime: AsyncEngine, jobs_app: App, relay_target: tuple[str, dict[str, Any]]
) -> asyncio.Task[None]:
    return asyncio.create_task(run_relay(runtime, jobs_app, *relay_target))


async def _stop(task: asyncio.Task[None]) -> None:
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


# Round 2 Fix 2, AC4 (ADR-0008 item 3): one relay is active. A second relay waits on the advisory
# lock and creates no job while the first one holds it. It takes over when the first one stops.
async def test_single_active_relay(
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    relay_target: tuple[str, dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(relay, "POLL_SECONDS", 0.05)
    monkeypatch.setattr(relay, "JOB_KINDS", PROBE_KINDS)
    first = await _start_relay(runtime, jobs_app, relay_target)
    second: asyncio.Task[None] | None = None
    try:

        async def first_holds() -> bool:
            return await relay_locks(owner, RELAY_LOCK_KEY) == [True]

        await until(first_holds, deadline=30)
        second = await _start_relay(runtime, jobs_app, relay_target)

        async def second_waits() -> bool:
            return await relay_locks(owner, RELAY_LOCK_KEY) == [True, False]

        await until(second_waits, deadline=30)
        steps = _count_steps(monkeypatch)
        early, early_pos = await add_event(owner)

        async def relayed(pos: int) -> bool:
            return await cursor(owner) == pos

        await until(lambda: relayed(early_pos), deadline=30)
        assert await relay_locks(owner, RELAY_LOCK_KEY) == [True, False]
        assert steps["first"] > 0 and steps["second"] == 0
        await _stop(first)

        async def second_holds() -> bool:
            return await relay_locks(owner, RELAY_LOCK_KEY) == [True]

        await until(second_holds, deadline=30)
        late, late_pos = await add_event(owner)
        await until(lambda: relayed(late_pos), deadline=30)
        assert steps["second"] > 0
        assert await probe_jobs(owner) == [str(early), str(late)]
    finally:
        await _stop(first)
        if second is not None:
            await _stop(second)


def _count_steps(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    """Count the batches of each relay task. The first task to run a batch is "first"."""
    steps = {"first": 0, "second": 0}
    owners: list[asyncio.Task[Any]] = []
    original = relay.jobs_step

    async def counted(*args: Any, **kwargs: Any) -> int:
        current = asyncio.current_task()
        assert current is not None
        if current not in owners:
            owners.append(current)
        steps["first" if owners.index(current) == 0 else "second"] += 1
        return await original(*args, **kwargs)

    monkeypatch.setattr(relay, "jobs_step", counted)
    return steps
