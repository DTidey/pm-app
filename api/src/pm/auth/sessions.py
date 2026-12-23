"""Server-side sessions with two clocks (SES-01 implementation, ARCHITECTURE.md 4.3).

Every time comparison uses database server time (`now()`), never the clock of the API process.
The functions take a connection, so the caller decides the transaction. A later live hub can call
`check_session()` without an HTTP request (SES-01 item 7).
"""

from __future__ import annotations

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Float,
    Interval,
    Select,
    and_,
    delete,
    exists,
    func,
    literal,
    not_,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role, login_request, session, user
from pm.auth.tokens import new_token, session_token_hash
from pm.live.channels import notify
from pm.live.enums import Channel

# SES-01 item 6: one activity write per 30 seconds at most, so the idle deadline adds 30 seconds.
# DEC-09 approves this tolerance.
WRITE_INTERVAL = timedelta(seconds=30)
IDLE_TOLERANCE = timedelta(seconds=30)


@dataclass(frozen=True)
class SessionLimits:
    idle_seconds: int
    absolute_seconds: int


@dataclass(frozen=True)
class ActiveSession:
    session_id: uuid.UUID
    user_id: uuid.UUID
    name: str
    email: str | None
    role: Role


def _interval(value: timedelta) -> ColumnElement[timedelta]:
    return literal(value, Interval())


def _valid(limits: SessionLimits) -> list[ColumnElement[bool]]:
    """SES-01 item 2: not revoked, user not suspended, and both deadlines in the future."""
    idle_deadline = session.c.last_user_activity_at + _interval(
        timedelta(seconds=limits.idle_seconds) + IDLE_TOLERANCE
    )
    return [
        session.c.revoked_at.is_(None),
        # correlate_except: the subquery keeps its own "user" when the outer query joins "user".
        exists()
        .where(user.c.id == session.c.user_id, user.c.suspended.is_(False))
        .correlate_except(user),
        func.now() < session.c.absolute_expires_at,
        func.now() < idle_deadline,
    ]


async def create_session(
    connection: AsyncConnection, user_id: uuid.UUID, limits: SessionLimits
) -> str:
    """Create the session row. Return the token for the cookie. The row holds only its hash."""
    token = new_token()
    await connection.execute(
        session.insert().values(
            id=uuid.uuid7(),
            token_hash=session_token_hash(token),
            user_id=user_id,
            authenticated_at=func.now(),
            last_user_activity_at=func.now(),
            absolute_expires_at=func.now() + _interval(timedelta(seconds=limits.absolute_seconds)),
        )
    )
    return token


async def check_session(
    connection: AsyncConnection, token_hash: bytes, limits: SessionLimits
) -> ActiveSession | None:
    """Return the session when it is valid now, else None."""
    row = (await connection.execute(_session_query(token_hash, limits))).one_or_none()
    if row is None:
        return None
    return ActiveSession(row.id, row.user_id, row.name, row.email, Role(row.role))


async def check_session_time_left(
    connection: AsyncConnection, token_hash: bytes, limits: SessionLimits
) -> tuple[ActiveSession, float, float] | None:
    """check_session() with the seconds left until the earlier deadline and until the absolute
    deadline, from the same read.

    Packet 055: the live handshake admission gives these values to the deadline timer, so the
    timer makes no read of its own when the connection opens. Packet 059: the absolute deadline
    never moves later, so the connection closes at it without a read. The conditions are the
    same."""
    query = _session_query(token_hash, limits).add_columns(
        _seconds_left(limits).label("left"), _absolute_left().label("absolute_left")
    )
    row = (await connection.execute(query)).one_or_none()
    if row is None:
        return None
    active = ActiveSession(row.id, row.user_id, row.name, row.email, Role(row.role))
    return active, float(row.left), float(row.absolute_left)


def _session_query(token_hash: bytes, limits: SessionLimits) -> Select[Any]:
    return (
        select(session.c.id, session.c.user_id, user.c.name, user.c.email, user.c.role)
        .join(user, user.c.id == session.c.user_id)
        .where(session.c.token_hash == token_hash, *_valid(limits))
    )


def _seconds_left(limits: SessionLimits) -> ColumnElement[float]:
    """Seconds until the earlier deadline, measured now with `clock_timestamp()` (packet 027).

    The idle deadline holds the 30-second tolerance. The absolute deadline has none (SES-01).
    """
    idle_deadline = session.c.last_user_activity_at + _interval(
        timedelta(seconds=limits.idle_seconds) + IDLE_TOLERANCE
    )
    earlier = func.least(idle_deadline, session.c.absolute_expires_at)
    return func.date_part("epoch", earlier - func.clock_timestamp(), type_=Float())


def _absolute_left() -> ColumnElement[float]:
    """Seconds until the absolute deadline, measured now with `clock_timestamp()` (packet 059)."""
    return func.date_part(
        "epoch", session.c.absolute_expires_at - func.clock_timestamp(), type_=Float()
    )


async def _time_left(
    connection: AsyncConnection, session_id: uuid.UUID, limits: SessionLimits, *, lock: bool
) -> float | None:
    left = _seconds_left(limits)
    statement = select(left).where(session.c.id == session_id, *_valid(limits), left > 0)
    if lock:
        statement = statement.with_for_update(read=True, of=session)
    value = await connection.scalar(statement)
    return None if value is None else float(value)


async def lock_session(
    connection: AsyncConnection, session_id: uuid.UUID, limits: SessionLimits
) -> float | None:
    """The locking form of check_session() for the live hand-off (spec 025 section d2).

    Read the session row with the `_valid()` conditions and lock it FOR SHARE OF session. A
    sign-out (DELETE) or a revocation (UPDATE) then waits until the caller commits. Return the
    seconds left until the earlier deadline (the delivery guard), or None for an ended session.
    """
    return await _time_left(connection, session_id, limits, lock=True)


async def session_time_left(
    connection: AsyncConnection, session_id: uuid.UUID, limits: SessionLimits
) -> float | None:
    """The seconds left until the earlier deadline, or None for an ended session. No lock: the
    live deadline timer re-reads the session with database time (SES-01 item 7)."""
    return await _time_left(connection, session_id, limits, lock=False)


async def valid_session_ids(
    connection: AsyncConnection, session_ids: Collection[uuid.UUID], limits: SessionLimits
) -> set[uuid.UUID]:
    """The IDs among `session_ids` of the sessions that are valid now (the live reconciliation,
    spec 025 section d2)."""
    if not session_ids:
        return set()
    rows = await connection.scalars(
        select(session.c.id).where(session.c.id.in_(list(session_ids)), *_valid(limits))
    )
    return set(rows)


async def refresh_activity(
    connection: AsyncConnection, session_id: uuid.UUID, limits: SessionLimits
) -> bool:
    """Record user activity (SES-01 items 4-6). Return True when the row changed.

    greatest(...) never moves the clock back. The write happens at most once every 30 seconds,
    and never for a session that is no longer valid, so a late request cannot revive it. The
    absolute deadline does not change.
    """
    result = await connection.execute(
        update(session)
        .where(
            session.c.id == session_id,
            session.c.last_user_activity_at <= func.now() - _interval(WRITE_INTERVAL),
            *_valid(limits),
        )
        .values(last_user_activity_at=func.greatest(session.c.last_user_activity_at, func.now()))
    )
    return result.rowcount == 1


async def delete_session(connection: AsyncConnection, token_hash: bytes) -> uuid.UUID | None:
    """Sign-out deletes the session row (ARCHITECTURE.md 4.1). Return its ID, or None.

    Packet 026 (DEC-45.8, spec 025 section d): a deleted row also sends `NOTIFY session_ended`
    with the session row ID, never the token or its hash. Sign-out and a sign-in that replaces
    an earlier session both call this function.
    """
    deleted: uuid.UUID | None = await connection.scalar(
        delete(session).where(session.c.token_hash == token_hash).returning(session.c.id)
    )
    if deleted is not None:
        await notify(connection, Channel.SESSION_ENDED, str(deleted))
    return deleted


async def suspend_user(connection: AsyncConnection, user_id: uuid.UUID) -> int:
    """Suspend the user and revoke all their sessions (SES-01 item 8, OPS-02).

    Call it inside one transaction, so the suspension and the revocation commit together. The
    access-change event of ARCHITECTURE.md 6.4 comes with the live hub (a later packet).
    Return the number of revoked sessions.
    """
    await connection.execute(
        update(user).where(user.c.id == user_id).values(suspended=True, updated_at=func.now())
    )
    result = await connection.execute(
        update(session)
        .where(session.c.user_id == user_id, session.c.revoked_at.is_(None))
        .values(revoked_at=func.now())
    )
    return result.rowcount


async def reactivate_user(connection: AsyncConnection, user_id: uuid.UUID) -> None:
    """Lift the suspension of the user (packet 018). Only the administrator action calls it.

    Sign-in never clears a suspension. The revoked sessions stay revoked, so the user signs in
    again.
    """
    await connection.execute(
        update(user).where(user.c.id == user_id).values(suspended=False, updated_at=func.now())
    )


async def purge_ended_sessions(connection: AsyncConnection, limits: SessionLimits) -> int:
    """Delete the sessions that are no longer valid and keep the valid ones (DEC-45.17, AT-133).

    These are revoked sessions, sessions of suspended users and sessions past either deadline.
    No live connection uses such a row: the hand-off and the reconciliation already end it.
    Return the number of deleted rows.
    """
    ended = await connection.execute(
        delete(session).where(not_(and_(*_valid(limits)))).returning(session.c.id)
    )
    return len(ended.all())


async def purge_sessions(connection: AsyncConnection) -> tuple[int, int]:
    """Delete every session and login request (SES-01 item 9, restore runbook step 2)."""
    sessions = (await connection.execute(delete(session))).rowcount
    requests = (await connection.execute(delete(login_request))).rowcount
    return sessions, requests
