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

from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth.sessions import SessionLimits, valid_session_ids
from pm.live.cleanup import Cleanup
from pm.live.connection import LiveConnection
from pm.live.enums import Channel
from pm.live.hub import HubMessage, HubSignal
from pm.live.protocol import CloseReason
from pm.live.stats import LiveStats

logger = logging.getLogger(__name__)

MAX_CONNECTIONS = 1000  # P (ARCHITECTURE.md 6.8): connections per API process
MAX_SESSION_CONNECTIONS = 10  # P: connections per session. The oldest closes
# Round 4, finding 1 (David, PM-52 A): a lost `session_ended` closes within 5 seconds (ADR-0009).
# The worst case is one cadence, one query limit and one close frame (1 second): 3 + 1 + 1 = 5.
RECONCILE_SECONDS = 3.0
RECONCILE_QUERY_SECONDS = 1.0


class LiveRegistry:
    def __init__(self, engine: AsyncEngine, limits: SessionLimits, stats: LiveStats) -> None:
        self.engine = engine
        self.limits = limits
        self.stats = stats
        self._sessions: dict[uuid.UUID, list[LiveConnection]] = {}
        self._waiting = 0  # accepted connections that wait for `hello`
        self._reconcile_now = asyncio.Event()
        self.cleanup = Cleanup()  # cancelled database work of the connections and the check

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

    def _close_session(
        self, session_id: uuid.UUID, reason: CloseReason = CloseReason.SESSION_ENDED
    ) -> None:
        for connection in self._sessions.get(session_id, []):
            connection.request_close(reason)

    async def _valid(self, session_ids: set[uuid.UUID]) -> set[uuid.UUID]:
        async with self.engine.connect() as connection:
            return await valid_session_ids(connection, session_ids, self.limits)

    async def reconcile(self) -> bool:
        """Close the connections whose session is no longer valid. One SELECT, no lock.

        The query has RECONCILE_QUERY_SECONDS. When it does not answer in time, or fails, the
        check fails closed: every connection that it covers closes with `unavailable` (round 4,
        PM-52 A). The cancelled query ends in the supervised cleanup. Return False then."""
        session_ids = set(self._sessions)
        if not session_ids:
            return True
        query = asyncio.create_task(self._valid(session_ids))
        try:
            await asyncio.wait({query}, timeout=RECONCILE_QUERY_SECONDS)
        finally:
            if not query.done():
                self.cleanup.adopt(query)
        if query.done() and not query.cancelled() and query.exception() is None:
            for session_id in session_ids - query.result():
                self._close_session(session_id)
            return True
        for session_id in session_ids:
            self._close_session(session_id, CloseReason.UNAVAILABLE)
        return False

    async def run_reconciliation(self) -> None:
        """Reconcile at once, then every RECONCILE_SECONDS from the start of each run, and at once
        after a signal or a `LISTEN` connect. The cadence does not drift by the query time."""
        loop = asyncio.get_running_loop()
        next_run = loop.time()
        while True:
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout_at(next_run):
                    await self._reconcile_now.wait()
            self._reconcile_now.clear()
            next_run = loop.time() + RECONCILE_SECONDS
            if await self.reconcile():
                self.stats.record_run("reconciliation", len(self))
            else:
                self.stats.record_run("reconciliation", None)
                logger.warning("Live reconciliation failed closed: connections close")
