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

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine
from starlette.websockets import WebSocketDisconnect

from pm.auth.sessions import SessionLimits, lock_session
from pm.policy.write import lock_disclosure_revision

SEND_DEADLINE_SECONDS = 1.0  # New (spec 025 section d2), a P start value (DEC-45.12)
BATCH_FRAMES = 50
BATCH_BYTES = 256 * 1024
SET_BACKSTOP = "SET LOCAL idle_in_transaction_session_timeout = '2s'"


class Outcome(StrEnum):
    SENT = "sent"  # every frame of the batch went to the socket, and the commit succeeded
    STOPPED = "stopped"  # the connection is closing: the rest of the batch stays unsent
    SESSION_ENDED = "session_ended"  # the session step found no valid session
    GUARD = "guard"  # the session deadline passed during the send phase
    STALLED = "stalled"  # the send deadline passed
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


async def hand_off(
    engine: AsyncEngine,
    session_id: uuid.UUID,
    limits: SessionLimits,
    frames: Sequence[str],
    send: Callable[[str], Awaitable[None]],
    stopping: Callable[[], bool],
) -> Result:
    """Run one hand-off transaction for `frames` (one batch). Never raise for a database error."""
    loop = asyncio.get_running_loop()
    try:
        async with engine.connect() as connection:
            await connection.execution_options(isolation_level="READ COMMITTED")  # DEC-37.14
            transaction = await connection.begin()
            await connection.execute(text(SET_BACKSTOP))
            await lock_disclosure_revision(connection, exclusive=False)
            # The guard clock starts before the session step, so it ends no later than the real
            # deadline that the database measured during the step.
            started = loop.time()
            left = await lock_session(connection, session_id, limits)
            if left is None:
                await transaction.rollback()
                return Result(Outcome.SESSION_ENDED, 0)
            result = await _send(loop, frames, send, stopping, guard=started + left)
            if result.outcome in (Outcome.SENT, Outcome.STOPPED):
                return await _commit(connection, result)
            await transaction.rollback()
            return result
    except SQLAlchemyError, OSError:
        return Result(Outcome.FAILED, 0)


async def _commit(connection: AsyncConnection, result: Result) -> Result:
    """DEC-37.14: a failed commit after a hand-off closes the connection."""
    try:
        await connection.commit()
    except SQLAlchemyError, OSError:
        return Result(Outcome.FAILED, result.sent)
    return result


async def _send(
    loop: asyncio.AbstractEventLoop,
    frames: Sequence[str],
    send: Callable[[str], Awaitable[None]],
    stopping: Callable[[], bool],
    *,
    guard: float,
) -> Result:
    """The send phase: each frame only before the guard, all of them within the send deadline."""
    sent = 0
    try:
        async with asyncio.timeout_at(min(loop.time() + SEND_DEADLINE_SECONDS, guard)):
            for frame in frames:
                if stopping():
                    return Result(Outcome.STOPPED, sent)
                if loop.time() >= guard:
                    return Result(Outcome.GUARD, sent)
                await send(frame)
                sent += 1
    except TimeoutError:
        return Result(Outcome.GUARD if loop.time() >= guard else Outcome.STALLED, sent)
    except WebSocketDisconnect:
        return Result(Outcome.DISCONNECTED, sent)
    return Result(Outcome.SENT, sent)
