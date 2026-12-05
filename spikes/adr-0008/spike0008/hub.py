"""Minimal live hub (ARCHITECTURE.md 6.2-6.5). It runs in the test process, as in the API.

It holds LISTEN on the `live` channel, drops a pos that it processed before, reads a gap from
the outbox and re-checks subscriptions on `access.changed`. There is no WebSocket: in-process
subscribers stand in for browsers.
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from typing import Any

import psycopg


@dataclass
class Subscription:
    user_id: int
    project_id: int
    received: list[tuple[int, float]] = field(default_factory=list)  # (pos, time.time())
    closed_at: float | None = None

    @property
    def topic(self) -> str:
        return f"project-board:{self.project_id}"


@dataclass
class Delivery:
    pos: int
    event_type: str
    event_id: str
    received_at: float
    via_gap_read: bool


class Hub:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self.last_pos: int | None = None
        self.deliveries: dict[int, Delivery] = {}
        self.notifications = 0  # every NOTIFY received, also duplicates
        self.duplicates = 0
        self.gap_reads = 0
        self.subscriptions: list[Subscription] = []
        self._task: asyncio.Task[None] | None = None
        self._ready = asyncio.Event()
        self._check: psycopg.AsyncConnection[Any] | None = None

    async def start(self) -> None:
        self._check = await psycopg.AsyncConnection.connect(self.dsn, autocommit=True)
        self._task = asyncio.create_task(self._run())
        await self._ready.wait()

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        if self._check:
            await self._check.close()

    def subscribe(self, user_id: int, project_id: int) -> Subscription:
        sub = Subscription(user_id, project_id)
        self.subscriptions.append(sub)
        return sub

    async def _run(self) -> None:
        async with await psycopg.AsyncConnection.connect(self.dsn, autocommit=True) as conn:
            await conn.execute("LISTEN live")
            self._ready.set()
            async for note in conn.notifies():
                self.notifications += 1
                await self.handle(json.loads(note.payload))

    async def handle(self, message: dict[str, Any]) -> None:
        pos = int(message["pos"])
        if self.last_pos is not None and pos <= self.last_pos:
            self.duplicates += 1  # sent again after a relay crash: drop it
            return
        if self.last_pos is not None and int(message["prev_pos"]) != self.last_pos:
            await self._read_gap(self.last_pos, pos)
        await self._deliver(message, via_gap_read=False)

    async def _read_gap(self, after: int, before: int) -> None:
        """Read the missing range from the outbox (a server-internal read, not a replay)."""
        assert self._check is not None
        self.gap_reads += 1
        cur = await self._check.execute(
            "SELECT pos, id, event_type, payload FROM outbox WHERE pos > %s AND pos < %s"
            " ORDER BY pos",
            (after, before),
        )
        for pos, event_id, event_type, payload in await cur.fetchall():
            await self._deliver(
                {"pos": pos, "type": event_type, "id": str(event_id), **payload}, via_gap_read=True
            )

    async def _deliver(self, message: dict[str, Any], *, via_gap_read: bool) -> None:
        now = time.time()
        pos = int(message["pos"])
        self.last_pos = pos
        self.deliveries[pos] = Delivery(pos, message["type"], message["id"], now, via_gap_read)
        topic = message.get("topic")
        for sub in self.subscriptions:
            if sub.closed_at is None and topic == sub.topic:
                sub.received.append((pos, now))
        if message["type"] == "access.changed":
            await self._recheck(set(message.get("users", [])))

    async def _recheck(self, users: set[int]) -> None:
        """Close each subscription that its user can no longer read (AC-27 rules 17-19)."""
        assert self._check is not None
        for sub in self.subscriptions:
            if sub.closed_at is not None or sub.user_id not in users:
                continue
            cur = await self._check.execute(
                "SELECT EXISTS (SELECT 1 FROM access_grant g JOIN spike_user u ON u.id = g.user_id"
                " WHERE g.user_id = %s AND g.project_id = %s AND u.enabled)",
                (sub.user_id, sub.project_id),
            )
            row = await cur.fetchone()
            if not (row and row[0]):
                sub.closed_at = time.time()
