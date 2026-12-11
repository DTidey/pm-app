"""The outbox purge -- packet 026 AC8.

C (DEC-45.10, DEC-45.17, AT-133 outbox part): the API process deletes outbox rows older than 24
hours, at start-up and every hour. The purge runs as the runtime role.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import LIMITS, World, value
from pm.live import purge as purge_module
from pm.live.purge import purge_outbox, run_purges
from pm.live.stats import LiveStats

INSERT = (
    "INSERT INTO outbox (id, pos, created_at, event_type, payload)"
    " VALUES (:id, nextval('outbox_pos'), now() - CAST(:age AS interval), 'task.changed', '{}')"
)


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


async def _row(world: World, age: str) -> uuid.UUID:
    row_id = uuid.uuid7()
    async with world.engine.begin() as connection:
        await connection.execute(text(INSERT), {"id": row_id, "age": age})
    return row_id


async def _exists(world: World, row_id: uuid.UUID) -> bool:
    return bool(await value(world.engine, "SELECT count(*) FROM outbox WHERE id = :id", id=row_id))


async def _empty(world: World) -> None:
    async with world.engine.begin() as connection:
        await connection.execute(text("DELETE FROM outbox"))


# AC8 (DEC-45.10): rows older than 24 hours go. Newer rows stay. The count is returned.
async def test_purge_boundary(world: World, runtime: AsyncEngine) -> None:
    await _empty(world)
    old = [await _row(world, "25 hours"), await _row(world, "24 hours 1 minute")]
    kept = [await _row(world, "23 hours 59 minutes"), await _row(world, "0 seconds")]
    async with runtime.begin() as connection:
        assert await purge_outbox(connection) == 2
    assert [await _exists(world, row) for row in old] == [False, False]
    assert [await _exists(world, row) for row in kept] == [True, True]


# AC8 (DEC-45.17): the timer runs at once, then every interval, and logs the count each time
async def test_timer_runs_at_start_and_repeats(
    world: World,
    runtime: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await _empty(world)
    old = await _row(world, "2 days")
    monkeypatch.setattr(purge_module, "PURGE_INTERVAL_SECONDS", 0.05)
    caplog.set_level(logging.INFO, logger="pm.live.purge")
    task = asyncio.create_task(run_purges(runtime, LIMITS, LiveStats()))
    try:
        async with asyncio.timeout(10):
            while sum("Outbox purge deleted" in r.message for r in caplog.records) < 2:
                await asyncio.sleep(0.02)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert not await _exists(world, old)
    lines = [r.message for r in caplog.records if "Outbox purge deleted" in r.message]
    assert lines[:2] == ["Outbox purge deleted 1 rows", "Outbox purge deleted 0 rows"]


# AC8 adversarial: a failed run logs the error class only and does not stop the timer
async def test_failed_run_keeps_timer(
    runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[int] = []

    async def flaky(_connection: AsyncConnection) -> int:
        calls.append(1)
        if len(calls) == 1:
            raise OperationalError("DELETE FROM outbox", {}, Exception("secret detail"))
        return 0

    monkeypatch.setattr(purge_module, "purge_outbox", flaky)
    monkeypatch.setattr(purge_module, "PURGE_INTERVAL_SECONDS", 0.05)
    caplog.set_level(logging.INFO, logger="pm.live.purge")
    task = asyncio.create_task(run_purges(runtime, LIMITS, LiveStats()))
    try:
        async with asyncio.timeout(10):
            while len(calls) < 2:
                await asyncio.sleep(0.02)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    failed = [r.message for r in caplog.records if "failed" in r.message]
    assert failed == ["Outbox purge failed (OperationalError). Next run in 1 hour"]
    assert not any("secret detail" in r.getMessage() for r in caplog.records)


# ---- Round 4, finding 4: an exact 24-hour cutoff across a daylight-saving change (AC8) ----


def _zone_with_dst_start(now_utc: datetime) -> str:
    """A POSIX time zone (PostgreSQL appendix B.5): standard time UTC+0, and summer time (one
    hour ahead) starting 12 to 13 hours before `now_utc`. `Jn` days never count 29 February."""
    start = (now_utc - timedelta(hours=12)).replace(minute=0, second=0, microsecond=0)
    day = start.timetuple().tm_yday
    leap = start.year % 4 == 0 and (start.year % 100 != 0 or start.year % 400 == 0)
    if leap and start.month > 2:
        day -= 1
    end = (day + 149) % 365 + 1
    return f"AAA0BBB,J{day}/{start.hour},J{end}/2"


# AC8 (DEC-45.10): "24 hours" is an exact interval. In a session time zone whose summer time
# began within the last day, "1 day" would be 23 hours. A row 23.5 hours old stays, and a row
# 24.5 hours old goes.
async def test_purge_exact_hours_across_dst(world: World, runtime: AsyncEngine) -> None:
    await _empty(world)
    young = await _row(world, "23 hours 30 minutes")
    old = await _row(world, "24 hours 30 minutes")
    async with runtime.begin() as connection:
        now_utc = await connection.scalar(text("SELECT now()"))
        assert isinstance(now_utc, datetime)
        zone = _zone_with_dst_start(now_utc.astimezone(UTC))
        await connection.execute(text(f"SET LOCAL TIME ZONE '{zone}'"))
        span = await connection.scalar(text("SELECT now() - (now() - interval '1 day')"))
        assert span == timedelta(hours=23)  # the zone really moves "1 day" to 23 hours
        assert await purge_outbox(connection) == 1
    assert await _exists(world, young)
    assert not await _exists(world, old)
