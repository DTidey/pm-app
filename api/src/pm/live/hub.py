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
import logging
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.live.enums import Channel
from pm.live.models import outbox

logger = logging.getLogger(__name__)

BATCH_SIZE = 500  # spec 025, section c
READ_INTERVAL_SECONDS = 1.0  # P (ARCHITECTURE.md 6.2): covers a lost notification
FIRST_RETRY_SECONDS = 1.0
MAX_RETRY_SECONDS = 30.0
# The failures of the database or the network. Any other error is a defect and ends the task.
CONNECTION_ERRORS = (psycopg.Error, SQLAlchemyError, OSError)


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


class LiveHub:
    """Reads the outbox in `pos` order and gives each event to its receivers."""

    def __init__(self, engine: AsyncEngine, connect_args: Mapping[str, Any]) -> None:
        self._engine = engine
        self._connect_args = dict(connect_args)
        self._receivers: list[Receiver] = []
        self._cursor: int | None = None
        self._listening = False

    @property
    def listening(self) -> bool:
        """True while the `LISTEN` connection is open and the catch-up read is done."""
        return self._listening

    def add_receiver(self, receiver: Receiver) -> None:
        """Packet 026 test interface. A receiver must not block and must not raise."""
        self._receivers.append(receiver)

    async def run(self) -> None:
        """Listen and read until cancelled. Reconnect after a database or network failure."""
        delay = FIRST_RETRY_SECONDS
        while True:
            try:
                await self._session()
            except CONNECTION_ERRORS as error:
                if self._listening:  # a working connection was lost: start the backoff again
                    delay = FIRST_RETRY_SECONDS
                self._listening = False
                logger.warning(
                    "Live hub lost the database (%s). Retry in %s s", _kind(error), delay
                )
                await asyncio.sleep(delay)
                delay = min(delay * 2, MAX_RETRY_SECONDS)

    async def _session(self) -> None:
        """One `LISTEN` connection: listen first, then read, so no commit falls between."""
        conninfo_args = self._engine.dialect.create_connect_args(self._engine.url)[1]
        async with await psycopg.AsyncConnection.connect(
            **conninfo_args, **self._connect_args, autocommit=True
        ) as connection:
            for channel in Channel:
                await connection.execute(sql.SQL("LISTEN {}").format(sql.Identifier(channel.value)))
            if self._cursor is None:
                self._cursor = await self._highest_pos()
            await self._read()  # the range after the cursor, after a reconnect
            self._listening = True
            logger.info("Live hub listening")
            while True:
                async for notify in connection.notifies(
                    timeout=READ_INTERVAL_SECONDS, stop_after=1
                ):
                    self._signal(notify.channel, notify.payload)
                await self._read()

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
            for row in rows:
                self._give(HubEvent(row.id, row.event_type, row.payload))
                self._cursor = row.pos
            if len(rows) < BATCH_SIZE:
                return

    def _signal(self, channel: str, payload: str) -> None:
        if channel != Channel.OUTBOX.value:
            self._give(HubSignal(Channel(channel), payload))

    def _give(self, message: HubMessage) -> None:
        for receiver in self._receivers:
            receiver(message)


def _kind(error: BaseException) -> str:
    """The error class only: a database error text can hold connection details."""
    return type(error).__name__
