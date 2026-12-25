"""The bounded hand-off transaction of one live connection (spec 025 sections d2 and g, packet 027).

ARCHITECTURE.md 6.3 and DEC-37.14: one READ COMMITTED transaction locks `disclosure_revision`
FOR SHARE, then the session row FOR SHARE OF session, and hands the frames to the socket before it
commits. A sign-out or an access change that commits first stops the frames. One that comes later
waits until the commit (the accepted boundary, AC-27 rule 24).

The send phase has a deadline of 1 second and a batch budget of 50 frames or 256 KiB (DEC-45.12).
When the deadline passes, the transaction rolls back, which releases both locks, and the caller
aborts the connection. `idle_in_transaction_session_timeout` is the database backstop when the
event loop cannot run the cancellation. The delivery guard stops every frame at the session
deadline. The bound covers one stalled send only, not the total wait of a writer (DEC-37.15).
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

import psycopg
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine
from starlette.websockets import WebSocketDisconnect

from pm.auth.sessions import SessionLimits, lock_session
from pm.policy.write import lock_disclosure_revision

SEND_DEADLINE_SECONDS = 1.0  # New (spec 025 section d2), a P start value (DEC-45.12)
BATCH_FRAMES = 50
BATCH_BYTES = 256 * 1024
SET_BACKSTOP = "SET LOCAL idle_in_transaction_session_timeout = '2s'"
# Round 2, finding 6: the database bound of the access step, local to the hand-off transaction
SET_STATEMENT_TIMEOUT = text("SELECT set_config('statement_timeout', :value, true)")


class Outcome(StrEnum):
    SENT = "sent"  # every frame of the batch went to the socket, and the commit succeeded
    STOPPED = "stopped"  # the connection is closing: the rest of the batch stays unsent
    SESSION_ENDED = "session_ended"  # the session step found no valid session
    GUARD = "guard"  # the session deadline passed during the send phase
    STALLED = "stalled"  # the send deadline passed while a frame waited for the socket
    LATE = "late"  # the send deadline passed without a wait on the socket: retry in a new one
    DISCONNECTED = "disconnected"  # the socket closed during a send
    FAILED = "failed"  # PostgreSQL failed, also at the commit (DEC-37.14)


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    sent: int  # the number of frames handed to the socket


def batch(frames: Sequence[str], sizes: Sequence[int]) -> int:
    """The leading frames for one transaction: at most 50 frames or 256 KiB, at least one."""
    count, total = 0, 0
    for size in sizes[:BATCH_FRAMES]:
        if count and total + size > BATCH_BYTES:
            break
        count, total = count + 1, total + size
    return min(count, len(frames))


async def _no_wait() -> None:
    """The default `ready`: a socket that can always take bytes."""


class Screen(Protocol):
    """Packet 028: the check before send of one batch (AC-27 rule 5, DEC-29.3, DEC-37.14)."""

    def checks_needed(self, count: int) -> bool:
        """False when the batch holds control frames only: then no access query runs."""
        ...

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        """One result for each frame of the batch, read in the hand-off transaction after both
        locks. False drops the frame."""
        ...

    def wanted(self, index: int) -> bool:
        """False when the subscription of the frame is no longer open. Synchronous: it runs just
        before the send, with no yield between."""
        ...

    def dropped(self, index: int) -> None:
        """The frame was not sent and will not be sent."""
        ...

    def sent(self, index: int) -> None:
        """Round 4: the frame went to the socket."""
        ...

    def text(self, index: int, frame: str) -> str:
        """Packet 081: the text that leaves for the frame, after the access step."""
        ...


class _AllowAll:
    def checks_needed(self, count: int) -> bool:
        return False

    async def permitted(self, connection: AsyncConnection, count: int) -> Sequence[bool]:
        return [True] * count

    def wanted(self, index: int) -> bool:
        return True

    def dropped(self, index: int) -> None:
        return None

    def sent(self, index: int) -> None:
        return None

    def text(self, index: int, frame: str) -> str:
        return frame


async def hand_off(
    engine: AsyncEngine,
    session_id: uuid.UUID,
    limits: SessionLimits,
    frames: Sequence[str],
    send: Callable[[str], Awaitable[None]],
    stopping: Callable[[], bool],
    *,
    ready: Callable[[], Awaitable[None]] = _no_wait,
    screen: Screen | None = None,
) -> Result:
    """Run one hand-off transaction for `frames` (one batch). Never raise for a database error.

    `ready` waits until the socket can take bytes. `send` must then write without a yield, so no
    frame reaches the transport after the checks that follow `ready` (round 2, finding 1).
    `screen` is the access step of packet 028. Without it, every frame passes (control frames).
    """
    screen = screen if screen is not None else _AllowAll()
    loop = asyncio.get_running_loop()
    try:
        async with engine.connect() as connection:
            await connection.execution_options(isolation_level="READ COMMITTED")  # DEC-37.14
            transaction = await connection.begin()
            await connection.execute(text(SET_BACKSTOP))
            await lock_disclosure_revision(connection, exclusive=False)
            # The guard clock and the send deadline start before the session step. The guard
            # then ends no later than the real deadline that the database measured during the
            # step, and an event loop stall after the step uses up the send budget.
            started = loop.time()
            left = await lock_session(connection, session_id, limits)
            if left is None:
                await transaction.rollback()
                return Result(Outcome.SESSION_ENDED, 0)
            deadlines = Deadlines(started + SEND_DEADLINE_SECONDS, started + left)
            # Packet 028: the access step, after both locks and before any send (spec 025 d)
            allowed = await _access_step(loop, connection, screen, len(frames), deadlines)
            if allowed is None:  # the step did not finish within the budget: nothing leaves
                await transaction.rollback()
                # Packet 111 (AT-89): the step ends at the earlier deadline. When that is the
                # session deadline, the session ended, so the close is session_ended
                ended = deadlines.guard <= deadlines.send
                return Result(Outcome.GUARD if ended else Outcome.FAILED, 0)
            sender = _Sender(send, ready, stopping, screen, allowed)
            result = await sender.run(loop, frames, deadlines)
            if result.outcome in (Outcome.SENT, Outcome.STOPPED, Outcome.LATE):
                return await _commit(connection, result)
            await transaction.rollback()
            return result
    except SQLAlchemyError, OSError:
        return Result(Outcome.FAILED, 0)


async def _access_step(
    loop: asyncio.AbstractEventLoop,
    connection: AsyncConnection,
    screen: Screen,
    count: int,
    deadlines: Deadlines,
) -> Sequence[bool] | None:
    """Round 2, finding 6: the access step holds both locks, so it runs within the send budget.

    `idle_in_transaction_session_timeout` does not end an active query. The step therefore sets
    `statement_timeout` to the budget left (the database bound) and runs under the same deadline
    on the loop (the client bound). Return None when the budget ends first."""
    if not screen.checks_needed(count):
        return [True] * count
    end = min(deadlines.send, deadlines.guard)
    left_ms = int((end - loop.time()) * 1000)
    if left_ms <= 0:
        return None
    try:
        async with asyncio.timeout_at(end):
            await connection.execute(SET_STATEMENT_TIMEOUT, {"value": f"{left_ms}ms"})
            allowed = await screen.permitted(connection, count)
            await connection.execute(SET_STATEMENT_TIMEOUT, {"value": "0"})
    except TimeoutError:
        return None
    except OperationalError as error:
        # Packet 111: the database bound (statement_timeout) can end the step before the loop
        # bound does. It is the same budget, so it ends the step in the same way
        if isinstance(error.orig, psycopg.errors.QueryCanceled):
            return None
        raise
    return allowed


async def _commit(connection: AsyncConnection, result: Result) -> Result:
    """DEC-37.14: a failed commit after a hand-off closes the connection."""
    try:
        await connection.commit()
    except SQLAlchemyError, OSError:
        return Result(Outcome.FAILED, result.sent)
    return result


@dataclass(frozen=True)
class Deadlines:
    send: float  # the end of the send budget, on the loop clock
    guard: float  # the earlier session deadline, on the loop clock

    def passed(self, now: float) -> Outcome | None:
        """GUARD or LATE when a deadline has passed, else None. The session deadline first."""
        if now >= self.guard:
            return Outcome.GUARD
        if now >= self.send:
            return Outcome.LATE
        return None


@dataclass(frozen=True)
class _Sender:
    send: Callable[[str], Awaitable[None]]
    ready: Callable[[], Awaitable[None]]
    stopping: Callable[[], bool]
    screen: Screen
    allowed: Sequence[bool]

    def _drop(self, index: int) -> bool:
        """Drop the frame when its check failed or its subscription closed (packet 028)."""
        if self.allowed[index] and self.screen.wanted(index):
            return False
        self.screen.dropped(index)
        return True

    async def run(
        self, loop: asyncio.AbstractEventLoop, frames: Sequence[str], deadlines: Deadlines
    ) -> Result:
        """The send phase. Before each frame: wait until the socket can take bytes, bounded by
        both deadlines, then check both deadlines and the subscription again, then write without
        a yield."""
        sent = 0
        for index, frame in enumerate(frames):
            if self.stopping():
                return Result(Outcome.STOPPED, sent)
            if self._drop(index):
                continue
            if (passed := deadlines.passed(loop.time())) is not None:
                return Result(passed, sent)
            try:
                async with asyncio.timeout_at(min(deadlines.send, deadlines.guard)):
                    await self.ready()
                    # Round 3, finding 2: a close request during the wait stops the frame too.
                    # From here to the transport write, the code is synchronous, so no task can
                    # run between.
                    if self.stopping():
                        return Result(Outcome.STOPPED, sent)
                    if (passed := deadlines.passed(loop.time())) is not None:
                        return Result(passed, sent)
                    if self._drop(index):
                        continue
                    await self.send(self.screen.text(index, frame))
                    self.screen.sent(index)
            except TimeoutError:
                # The wait on the socket used up the budget: a slow client, unless the session
                # ended.
                stalled = deadlines.passed(loop.time()) is Outcome.LATE
                return Result(Outcome.STALLED if stalled else Outcome.GUARD, sent)
            except WebSocketDisconnect:
                return Result(Outcome.DISCONNECTED, sent)
            sent += 1
        return Result(Outcome.SENT, sent)
