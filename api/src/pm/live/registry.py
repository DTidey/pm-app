"""The open live connections of the API process and their session rules (packet 027).

One API process serves every connection (DEC-28.6), so the registry is in memory. It enforces the
connection limits of ARCHITECTURE.md 6.8 and closes connections at session end (DEC-45.8):
- `session_ended` from the hub closes the connections of that session
- `disclosure_changed` and every `LISTEN` connect start the reconciliation at once
- the reconciliation also runs every 5 seconds: one SELECT of the valid sessions among the
  sessions of the open connections. It covers a lost `NOTIFY` and a suspension.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from collections.abc import Iterator

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth.sessions import SessionLimits, valid_session_ids
from pm.live.connection import LiveConnection
from pm.live.enums import Channel
from pm.live.hub import HubMessage, HubSignal
from pm.live.protocol import CloseReason
from pm.live.stats import LiveStats

logger = logging.getLogger(__name__)

MAX_CONNECTIONS = 1000  # P (ARCHITECTURE.md 6.8): connections per API process
MAX_SESSION_CONNECTIONS = 10  # P: connections per session. The oldest closes
RECONCILE_SECONDS = 5.0  # New (spec 025 section d2): matches the P closure deadline


class LiveRegistry:
    def __init__(self, engine: AsyncEngine, limits: SessionLimits, stats: LiveStats) -> None:
        self.engine = engine
        self.limits = limits
        self.stats = stats
        self._sessions: dict[uuid.UUID, list[LiveConnection]] = {}
        self._waiting = 0  # accepted connections that wait for `hello`
        self._reconcile_now = asyncio.Event()

    def __len__(self) -> int:
        return sum(len(connections) for connections in self._sessions.values())

    def connections(self) -> Iterator[LiveConnection]:
        for connections in self._sessions.values():
            yield from connections

    @contextlib.contextmanager
    def waiting(self) -> Iterator[bool]:
        """Hold one place of the process limit while the connection waits for `hello`.

        Yield False when the process is full: the caller refuses the handshake."""
        if len(self) + self._waiting >= MAX_CONNECTIONS:
            yield False
            return
        self._waiting += 1
        try:
            yield True
        finally:
            self._waiting -= 1

    def add(self, connection: LiveConnection) -> None:
        """Register a connection. With 10 open connections of its session, the oldest closes."""
        connections = self._sessions.setdefault(connection.session_id, [])
        connections.append(connection)
        open_ones = [other for other in connections if not other.closing]
        if len(open_ones) > MAX_SESSION_CONNECTIONS:
            open_ones[0].request_close(CloseReason.CONNECTION_LIMIT)

    def remove(self, connection: LiveConnection) -> None:
        connections = self._sessions.get(connection.session_id, [])
        if connection in connections:
            connections.remove(connection)
        if not connections:
            self._sessions.pop(connection.session_id, None)

    def receive(self, message: HubMessage) -> None:
        """The hub receiver. It must not block and must not raise (packet 026)."""
        if not isinstance(message, HubSignal):
            return
        if message.channel is Channel.SESSION_ENDED:
            self._close_session(uuid.UUID(message.payload))
        elif message.channel is Channel.DISCLOSURE_CHANGED:
            self._reconcile_now.set()

    def listening(self) -> None:
        """The hub listen hook: a `NOTIFY` can be lost while `LISTEN` was down (DEC-45.8)."""
        self._reconcile_now.set()

    def _close_session(self, session_id: uuid.UUID) -> None:
        for connection in self._sessions.get(session_id, []):
            connection.request_close(CloseReason.SESSION_ENDED)

    async def reconcile(self) -> None:
        """Close the connections whose session is no longer valid. One SELECT, no lock."""
        session_ids = set(self._sessions)
        if not session_ids:
            return
        async with self.engine.connect() as connection:
            valid = await valid_session_ids(connection, session_ids, self.limits)
        for session_id in session_ids - valid:
            self._close_session(session_id)

    async def run_reconciliation(self) -> None:
        """Reconcile at once, then every 5 seconds from the start of each run, and at once after a
        signal or a `LISTEN` connect. The cadence does not drift by the query time (round 3), so a
        lost `session_ended` closes within 5 seconds plus one query."""
        loop = asyncio.get_running_loop()
        next_run = loop.time()
        while True:
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout_at(next_run):
                    await self._reconcile_now.wait()
            self._reconcile_now.clear()
            next_run = loop.time() + RECONCILE_SECONDS
            try:
                await self.reconcile()
                self.stats.record_run("reconciliation", len(self))
            except (SQLAlchemyError, OSError) as error:
                self.stats.record_run("reconciliation", None)
                logger.warning("Live reconciliation failed (%s)", type(error).__name__)
