"""The outbox purge keeps the rows after the jobs consumer cursor -- packet 104 AC6.

P (spec 025 section c, ARCHITECTURE.md 5.5): when the ADR-0008 jobs consumer exists, the purge
also keeps the rows after its persisted cursor. C (DEC-45.10): rows newer than 24 hours stay in
every case. The purge stays in the API process (DEC-45.17) and runs as the runtime role.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from pm.live.purge import purge_outbox
from worker_support import clean_worker_tables, scalar

INSERT = (
    "INSERT INTO outbox (id, pos, created_at, event_type, payload) VALUES"
    " (:id, nextval('outbox_pos'), now() - CAST(:age AS interval), 'task.changed', '{}')"
    " RETURNING pos"
)


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


async def _row(owner: AsyncEngine, age: str) -> int:
    async with owner.begin() as connection:
        pos = await connection.scalar(text(INSERT), {"id": uuid.uuid7(), "age": age})
    assert isinstance(pos, int)
    return pos


async def _set_cursor(owner: AsyncEngine, pos: int, consumer: str = "jobs") -> None:
    async with owner.begin() as connection:
        await connection.execute(
            text("INSERT INTO outbox_relay_progress (consumer, last_pos) VALUES (:c, :p)"),
            {"c": consumer, "p": pos},
        )


async def _kept(owner: AsyncEngine) -> list[int]:
    async with owner.connect() as connection:
        found = await connection.scalars(text("SELECT pos FROM outbox ORDER BY pos"))
        return list(found)


async def _purge(runtime: AsyncEngine) -> int:
    async with runtime.begin() as connection:
        return await purge_outbox(connection)


# AC6: an old row at or below the cursor goes. An old row after the cursor stays until the jobs
# consumer passes it. A young row stays in every case.
async def test_purge_keeps_rows_after_the_cursor(owner: AsyncEngine, runtime: AsyncEngine) -> None:
    passed = await _row(owner, "30 hours")
    at_cursor = await _row(owner, "26 hours")
    after = await _row(owner, "25 hours")
    young = await _row(owner, "1 hour")
    await _set_cursor(owner, at_cursor)
    assert await _purge(runtime) == 2
    assert await _kept(owner) == [after, young]
    assert passed < at_cursor
    async with owner.begin() as connection:
        await connection.execute(
            text("UPDATE outbox_relay_progress SET last_pos = :p"), {"p": young}
        )
    assert await _purge(runtime) == 1
    assert await _kept(owner) == [young]


# AC6: before the worker created its cursor, the jobs consumer does not exist, and the 24-hour
# rule alone applies, as before packet 104
async def test_purge_without_cursor_uses_the_age_rule(
    owner: AsyncEngine, runtime: AsyncEngine
) -> None:
    await _row(owner, "25 hours")
    young = await _row(owner, "23 hours")
    assert await scalar(owner, "SELECT count(*) FROM outbox_relay_progress") == 0
    assert await _purge(runtime) == 1
    assert await _kept(owner) == [young]


# AC6 adversarial: a cursor of another consumer name does not count as the jobs consumer cursor
async def test_adversarial_other_consumer_ignored(owner: AsyncEngine, runtime: AsyncEngine) -> None:
    old = await _row(owner, "25 hours")
    await _set_cursor(owner, 0, consumer="live")
    await _set_cursor(owner, 0)
    assert await _purge(runtime) == 0
    assert await _kept(owner) == [old]
