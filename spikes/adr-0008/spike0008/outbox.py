"""Outbox writer: "Ordering without a global gate" (ARCHITECTURE.md 6.2, ADR-0008 item 2).

The unit of work collects its events and appends them as the last step before commit, under a
transaction-level advisory lock. A lower pos is therefore committed or rolled back before a
higher pos exists, so the relay can read `pos > cursor` in order and skip gaps.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from psycopg import AsyncConnection
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from spike0008.db import OUTBOX_LOCK_KEY

PREPARE = ("SET CONSTRAINTS ALL IMMEDIATE", "SET LOCAL lock_timeout = '2s'")
LOCK = "SELECT pg_advisory_xact_lock(%s)"
INSERT = (
    "INSERT INTO outbox (pos, id, event_type, payload)"
    " VALUES (nextval('outbox_pos'), %s, %s, %s) RETURNING pos"
)
WAKE = "SELECT pg_notify('outbox', '')"


@dataclass
class Event:
    event_type: str
    payload: dict[str, Any]
    id: uuid.UUID = field(default_factory=uuid.uuid7)


@dataclass
class Appended:
    positions: list[int]
    lock_wait: float  # seconds spent in pg_advisory_xact_lock, seen by the client
    commit_started: float  # time.time() just before COMMIT (the conservative start)
    committed: float  # time.time() after COMMIT returned
    lock_hold: float  # seconds from lock granted to COMMIT returned (the lock is held)


async def append_and_commit(
    conn: AsyncConnection[Any], events: list[Event], *, rollback: bool = False, hold: float = 0
) -> Appended:
    """Append the events as the last step of the open transaction, then commit (or roll back).

    `rollback=True` allocates the positions and then rolls back: a permanent gap in pos.
    `hold` waits that many seconds before COMMIT, as a slow commit flush does.
    """
    for statement in PREPARE:
        await conn.execute(statement)
    started = time.perf_counter()
    await conn.execute(LOCK, (OUTBOX_LOCK_KEY,))
    granted = time.perf_counter()
    lock_wait = granted - started
    positions = []
    for event in events:
        cur = await conn.execute(INSERT, (event.id, event.event_type, json.dumps(event.payload)))
        row = await cur.fetchone()
        assert row is not None
        positions.append(int(row[0]))
    await conn.execute(WAKE)
    if hold:
        await asyncio.sleep(hold)
    commit_started = time.time()
    if rollback:
        await conn.rollback()
    else:
        await conn.commit()
    return Appended(
        positions, lock_wait, commit_started, time.time(), time.perf_counter() - granted
    )


async def append_with_session(session: AsyncSession, events: list[Event]) -> list[int]:
    """The same last step for a SQLAlchemy unit of work. The caller commits."""
    for statement in PREPARE:
        await session.execute(text(statement))
    await session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": OUTBOX_LOCK_KEY})
    positions = []
    for event in events:
        result = await session.execute(
            text(
                "INSERT INTO outbox (pos, id, event_type, payload)"
                " VALUES (nextval('outbox_pos'), :id, :type, CAST(:payload AS jsonb))"
                " RETURNING pos"
            ),
            {"id": event.id, "type": event.event_type, "payload": json.dumps(event.payload)},
        )
        positions.append(int(result.scalar_one()))
    await session.execute(text(WAKE))
    return positions
