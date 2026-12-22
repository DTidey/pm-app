"""The live hub core in the API process (DEC-45.3, spec 025 section c, packet 026).

One dedicated psycopg connection in autocommit mode, outside the SQLAlchemy pool, runs `LISTEN`
on the three channels. The hub reads the outbox through the runtime engine, in `pos` order, after
each `outbox` notification and at least once every second. The cursor lives in memory only: at
the first start it is the highest committed `pos` (no replay, RT-07).

DEC-37.10: a lower `pos` cannot commit after a higher `pos` is visible, so a missing `pos` is a
permanent gap and the read skips it. After a lost `LISTEN` connection the hub reconnects with
backoff and reads the range after its cursor before it waits again (ARCHITECTURE.md 6.5).

No client transport yet: receivers (the test interface) get each event and signal. `pos` never
leaves this module (AC-27 rule 14, R-001).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.live.enums import Channel
from pm.live.models import outbox
from pm.live.outbox import admissible

logger = logging.getLogger(__name__)

BATCH_SIZE = 500  # spec 025, section c
READ_INTERVAL_SECONDS = 1.0  # P (ARCHITECTURE.md 6.2): covers a lost notification
FIRST_RETRY_SECONDS = 1.0
MAX_RETRY_SECONDS = 30.0
# Codex round 3: a half-open socket raises no error. The hub runs `SELECT 1` on the LISTEN
# connection every 10 seconds and treats no answer within 5 seconds as a lost connection.
LIVENESS_INTERVAL_SECONDS = 10.0
LIVENESS_TIMEOUT_SECONDS = 5.0
# libpq TCP keepalives for the LISTEN connection only. The pooled engine does not change.
LISTEN_KEEPALIVES: dict[str, Any] = {
    "keepalives": 1,
    "keepalives_idle": 30,
    "keepalives_interval": 10,
    "keepalives_count": 3,
}


class ListenerStalledError(Exception):
    """The LISTEN connection did not answer the liveness query in time."""


# The failures of the database or the network. Any other error is a defect and ends the task.
CONNECTION_ERRORS = (psycopg.Error, SQLAlchemyError, OSError, ListenerStalledError)


@dataclass(frozen=True)
class HubEvent:
    """One committed outbox event, without its `pos`."""

    event_id: uuid.UUID
    event_type: str
    payload: Mapping[str, Any]


@dataclass(frozen=True)
class HubSignal:
    """One `disclosure_changed` or `session_ended` notification."""

    channel: Channel
    payload: str


HubMessage = HubEvent | HubSignal
Receiver = Callable[[HubMessage], None]
ListenHook = Callable[[], Awaitable[None]]
# Packet 081: called with the admissible events of one outbox read before the receivers get them
BatchHook = Callable[[Sequence[HubEvent]], Awaitable[None]]


class LiveHub:
    """Reads the outbox in `pos` order and gives each event to its receivers."""

    def __init__(self, engine: AsyncEngine, connect_args: Mapping[str, Any]) -> None:
        self._engine = engine
        self._connect_args = dict(connect_args)
        self._receivers: list[Receiver] = []
        self._listen_hooks: list[ListenHook] = []
        self._batch_hooks: list[BatchHook] = []
        self._cursor: int | None = None
        self._listening = False

    @property
    def cursor(self) -> int | None:
        """Packet 028 round 2: the `pos` of the event that the receivers get now, or of the last
        event read. None before the first start. Server-internal: never in a frame."""
        return self._cursor

    @property
    def listening(self) -> bool:
        """True while the `LISTEN` connection is open and the catch-up read is done."""
        return self._listening

    def add_receiver(self, receiver: Receiver) -> None:
        """Packet 026 test interface. A receiver must not block and must not raise."""
        self._receivers.append(receiver)

    def add_listen_hook(self, hook: ListenHook) -> None:
        """Packet 027: call `hook` after every `LISTEN` connect and reconnect, before the catch-up
        read (round 3). A notification can be lost while `LISTEN` was down (DEC-45.8).

        Packet 028 (spec 027, "Follow-ups"): the hook is async, and the hub awaits it before the
        catch-up read. A hook must bound its own wait and must not raise."""
        self._listen_hooks.append(hook)

    def add_batch_hook(self, hook: BatchHook) -> None:
        """Packet 081 (spec 065 section a): await `hook` with the admissible events of each outbox
        read, before the receivers get them. The team board screen runs here: one set query for
        each read. A database error of the hook takes the reconnect path, and the read after the
        reconnect gives the same events again, because the cursor did not move."""
        self._batch_hooks.append(hook)

    async def lag_seconds(self) -> float | None:
        """Packet 027, the summary line: the age in seconds of the oldest outbox row after the
        cursor, 0 when there is none, None before the first start. `pos` stays in the hub."""
        if self._cursor is None:
            return None
        oldest = select(func.min(outbox.c.created_at)).where(outbox.c.pos > self._cursor)
        age = func.coalesce(func.date_part("epoch", func.now() - oldest.scalar_subquery()), 0)
        async with self._engine.connect() as connection:
            return float(await connection.scalar(select(age)) or 0)

    async def run(self) -> None:
        """Listen and read until cancelled. Reconnect after a database or network failure.

        A stopped hub never reports that it listens (round 4, finding 3).
        """
        delay = FIRST_RETRY_SECONDS
        try:
            while True:
                try:
                    await self._session()
                except CONNECTION_ERRORS as error:
                    if self._listening:  # a working connection was lost: restart the backoff
                        delay = FIRST_RETRY_SECONDS
                    self._listening = False
                    logger.warning(
                        "Live hub lost the database (%s). Retry in %s s", _kind(error), delay
                    )
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, MAX_RETRY_SECONDS)
        finally:
            self._listening = False

    async def _session(self) -> None:
        """One `LISTEN` connection. `close()` only frees the socket, so a stalled peer cannot hold
        the reconnect (the context manager would first try a rollback over the network)."""
        conninfo_args = self._engine.dialect.create_connect_args(self._engine.url)[1]
        connection = await psycopg.AsyncConnection.connect(
            **conninfo_args, **self._connect_args, **LISTEN_KEEPALIVES, autocommit=True
        )
        try:
            await self._listen(connection)
        finally:
            await connection.close()

    async def _listen(self, connection: psycopg.AsyncConnection[Any]) -> None:
        """Listen first, then read, so no commit falls between. Then wait, read and check."""
        for channel in Channel:
            await connection.execute(sql.SQL("LISTEN {}").format(sql.Identifier(channel.value)))
        # Packet 027, round 3: the hooks run as soon as LISTEN succeeds, before the catch-up
        # read, so a large backlog does not delay the session re-examination. Packet 028: the
        # hub waits for them, so the close requests of ended sessions come before the backlog.
        for hook in self._listen_hooks:
            await hook()
        if self._cursor is None:
            self._cursor = await self._highest_pos()
        await self._read()  # the range after the cursor, after a reconnect
        self._listening = True
        logger.info("Live hub listening")
        loop = asyncio.get_running_loop()
        next_check = loop.time() + LIVENESS_INTERVAL_SECONDS
        while True:
            # Packet 059, round 3: the generator holds the connection lock. Close it in this task
            notifies = connection.notifies(timeout=READ_INTERVAL_SECONDS, stop_after=1)
            async with contextlib.aclosing(notifies) as received:
                async for notify in received:
                    self._signal(notify.channel, notify.payload)
            await self._read()
            if loop.time() >= next_check:
                await _check_alive(connection)
                next_check = loop.time() + LIVENESS_INTERVAL_SECONDS

    async def _highest_pos(self) -> int:
        async with self._engine.connect() as connection:
            highest = await connection.scalar(select(func.max(outbox.c.pos)))
        return int(highest or 0)

    async def _read(self) -> None:
        """Read `pos > cursor` in batches, in `pos` order, until a batch is not full."""
        while True:
            statement = (
                select(outbox.c.pos, outbox.c.id, outbox.c.event_type, outbox.c.payload)
                .where(outbox.c.pos > self._cursor)
                .order_by(outbox.c.pos)
                .limit(BATCH_SIZE)
            )
            async with self._engine.connect() as connection:
                rows = (await connection.execute(statement)).all()
            if self._batch_hooks:
                events = [
                    HubEvent(row.id, row.event_type, row.payload)
                    for row in rows
                    if admissible(row.event_type, row.payload)
                ]
                for hook in self._batch_hooks:
                    await hook(events)
            for row in rows:
                # Packet 028 round 2: the cursor names the event while the receivers run, so the
                # fan-out can skip a subscription whose cutoff is at or after it. `pos` stays in
                # the server.
                self._cursor = row.pos
                if admissible(row.event_type, row.payload):
                    self._give(HubEvent(row.id, row.event_type, row.payload))
                else:  # AC6: the ID and the type only, never a payload value
                    logger.error("Live hub dropped event %s of type %s", row.id, row.event_type)
            if len(rows) < BATCH_SIZE:
                return

    def _signal(self, channel: str, payload: str) -> None:
        if channel == Channel.OUTBOX.value:
            return
        if _signal_shape_ok(Channel(channel), payload):
            self._give(HubSignal(Channel(channel), payload))
        else:  # AC6: the channel only, never the payload text
            logger.error("Live hub dropped a %s signal with a malformed payload", channel)

    def _give(self, message: HubMessage) -> None:
        for receiver in self._receivers:
            receiver(message)


async def _ping(connection: psycopg.AsyncConnection[Any]) -> None:
    await connection.execute("SELECT 1")


async def _check_alive(connection: psycopg.AsyncConnection[Any]) -> None:
    """Raise ListenerStalledError when the liveness query gets no answer within the bound.

    The query runs as its own task. On a stall, and when the hub stops during the query, the hub
    closes the connection first, so the cancelled query ends at once instead of waiting on
    psycopg's own cancel request. No probe task outlives this call (round 4, finding 3).
    """
    ping = asyncio.ensure_future(_ping(connection))
    try:
        done, _pending = await asyncio.wait({ping}, timeout=LIVENESS_TIMEOUT_SECONDS)
        if ping in done:
            ping.result()  # a database error takes the reconnect path
            return
        raise ListenerStalledError()
    finally:
        if not ping.done():
            await connection.close()
            ping.cancel()
            await asyncio.gather(ping, return_exceptions=True)


def _signal_shape_ok(channel: Channel, payload: str) -> bool:
    """Spec 026, "Signals": `disclosure_changed` has an empty payload, `session_ended` a session
    row ID in the canonical UUID form."""
    if channel is Channel.DISCLOSURE_CHANGED:
        return payload == ""
    if channel is Channel.SESSION_ENDED:
        try:
            return str(uuid.UUID(payload)) == payload
        except ValueError:
            return False
    return False


def _kind(error: BaseException) -> str:
    """The error class only: a database error text can hold connection details."""
    return type(error).__name__
