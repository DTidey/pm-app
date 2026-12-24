"""Authority inside the write transaction (AC-28 P, ARCHITECTURE.md 4.5) and the lock order
(DEC-29.4 C).

Every protected write uses this helper. In order, it:
1. takes the `disclosure_revision` row FOR SHARE. An access change (packet 018) takes it FOR UPDATE
   instead, and calls `bump_disclosure_revision()` when it changes access state
2. re-reads the actor, so the check uses the committed state after that lock
3. locks the named project rows in ID order, each once, in the mode that the caller needs.
The caller then calls `authorize()` and writes in the same transaction. It adds its live events to
`WriteAuthority.events`. Packet 026: `run_protected_write()` writes them to the outbox just before
the commit (ARCHITECTURE.md 6.2, DEC-37.10).
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from sqlalchemy import select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.channels import notify
from pm.live.enums import Channel, EventType
from pm.live.outbox import OutboxEvents, publish
from pm.modules.projects.models import project
from pm.policy.actions import ProjectRecord
from pm.policy.actor import Actor, load_actor
from pm.policy.errors import NotFoundError, WriteRetryExhaustedError
from pm.policy.models import disclosure_revision
from pm.policy.selectors import visible_projects

# ARCHITECTURE.md 4.5: retry a deadlock or a lock timeout up to 3 times, then a retryable 503.
MAX_RETRIES = 3
RETRYABLE_SQLSTATES = frozenset({"40P01", "55P03"})  # deadlock_detected, lock_not_available


# A PostgreSQL duration literal of the settings below: digits and a unit, nothing else.
_DURATION = re.compile(r"[0-9]{1,6}(ms|s)")


@dataclass(frozen=True)
class Timeouts:
    """Spec 065 sections e and g (packet 087): `SET LOCAL` settings of a long protected write.
    `run_protected_write()` runs them before its first lock, so the `disclosure_revision` wait is
    bounded too. A lock timeout is retryable (55P03), so the last attempt answers 503."""

    lock: str
    statement: str
    # Packet 110 (spec 065 section g, step 4): the idle backstop of the CF-10 job. A stopped
    # worker loses its session and its locks after this time.
    idle: str | None = None

    def statements(self) -> list[str]:
        durations = [self.lock, self.statement] + ([self.idle] if self.idle else [])
        if not all(_DURATION.fullmatch(duration) for duration in durations):
            raise ValueError("a timeout is not a duration literal")
        settings = [
            f"SET LOCAL lock_timeout = '{self.lock}'",
            f"SET LOCAL statement_timeout = '{self.statement}'",
        ]
        if self.idle:
            settings.append(f"SET LOCAL idle_in_transaction_session_timeout = '{self.idle}'")
        return settings


class LockMode(StrEnum):
    SHARE = "share"  # FOR SHARE: the write depends on the row but does not change it
    UPDATE = "update"  # FOR NO KEY UPDATE: the write changes the row (no lock upgrade later)


@dataclass(frozen=True)
class WriteAuthority:
    """The fresh actor and the locked projects, read after the disclosure revision lock, and the
    live events of the transaction (packet 026)."""

    actor: Actor
    projects: dict[uuid.UUID, ProjectRecord]
    events: OutboxEvents = field(default_factory=OutboxEvents)


async def protected_write(
    connection: AsyncConnection,
    user_id: uuid.UUID,
    projects: Mapping[uuid.UUID, LockMode],
    *,
    access_change: bool = False,
) -> WriteAuthority:
    """Take the locks in the DEC-29.4 order inside the caller's transaction.

    An access change (AC-25 rule 20) takes the `disclosure_revision` row exclusively, so it is
    ordered with every other protected write and every other access change. It takes the row
    FOR UPDATE at once: FOR SHARE first and an UPDATE later is a lock upgrade (DEC-29.4).

    Raise NotFoundError for a missing or disabled actor, or a project that the fresh actor
    cannot see. The error does not disclose which one.
    """
    await lock_disclosure_revision(connection, exclusive=access_change)
    actor = await load_actor(connection, user_id)
    if actor is None or not actor.enabled:
        raise NotFoundError()
    return WriteAuthority(actor, await lock_projects(connection, actor, projects))


async def lock_disclosure_revision(connection: AsyncConnection, *, exclusive: bool) -> None:
    """Step 1 of the DEC-29.4 lock order: the `disclosure_revision` row, FOR SHARE, or FOR UPDATE
    for an access change. It must be the first lock of the transaction.

    protected_write() calls it. The operator commands, which have no actor, call it directly
    with `exclusive=True` (packet 038).
    """
    revision = select(disclosure_revision.c.value)
    await connection.execute(revision.with_for_update(read=not exclusive))


async def lock_projects(
    connection: AsyncConnection, actor: Actor, projects: Mapping[uuid.UUID, LockMode]
) -> dict[uuid.UUID, ProjectRecord]:
    """Step 3 of protected_write(): lock project rows in ID order, each once.

    A write that finds its project only after it reads a row with the fresh actor calls this
    directly, before it takes any later lock of the DEC-29.4 order (packet 012). Raise
    NotFoundError for a project that the actor cannot see.
    """
    locked: dict[uuid.UUID, ProjectRecord] = {}
    # uuid.UUID orders by its 128-bit value, the same order as PostgreSQL's uuid type.
    for project_id in sorted(projects):
        share = projects[project_id] is LockMode.SHARE
        statement = (
            visible_projects(actor)
            .where(project.c.id == project_id)
            .with_for_update(of=project, read=share, key_share=not share)
        )
        row = (await connection.execute(statement)).one_or_none()
        if row is None:
            raise NotFoundError()
        locked[project_id] = ProjectRecord.from_row(row)
    return locked


async def bump_disclosure_revision(
    connection: AsyncConnection, events: OutboxEvents, change: Mapping[str, Any]
) -> None:
    """Increment the disclosure revision (JOB-04, AC-25 rule 20) in the caller's transaction.

    Call it only in a transaction that already holds the row FOR UPDATE (a protected write with
    `access_change=True`, or an operator command), and only when the write changes access state.
    `change` names the change (`kind`) and the IDs and states before and after it. It becomes
    the internal `access.changed` event (ARCHITECTURE.md 6.4, AC-27 rule 14).
    `NOTIFY disclosure_changed` goes at commit (P, 6.4).
    """
    await connection.execute(
        update(disclosure_revision).values(value=disclosure_revision.c.value + 1)
    )
    events.add(EventType.ACCESS_CHANGED, change)
    await notify(connection, Channel.DISCLOSURE_CHANGED)


def _retryable(error: DBAPIError) -> bool:
    return getattr(error.orig, "sqlstate", None) in RETRYABLE_SQLSTATES


async def run_protected_write[T](
    engine: AsyncEngine,
    user_id: uuid.UUID,
    projects: Mapping[uuid.UUID, LockMode],
    work: Callable[[AsyncConnection, WriteAuthority], Awaitable[T]],
    *,
    access_change: bool = False,
    timeouts: Timeouts | None = None,
) -> T:
    """Run `work` in one transaction after protected_write(), then write its live events to the
    outbox just before the commit. Retry deadlocks and lock timeouts, also of the outbox lock.

    Each attempt has its own authority and so its own events. A rejected or rolled-back attempt
    writes no outbox row. Packet 087: `timeouts` run first in each attempt.
    """
    settings = timeouts.statements() if timeouts is not None else []
    for _attempt in range(1 + MAX_RETRIES):
        try:
            async with engine.begin() as connection:
                for setting in settings:
                    await connection.execute(text(setting))
                authority = await protected_write(
                    connection, user_id, projects, access_change=access_change
                )
                result = await work(connection, authority)
                await publish(connection, authority.events)
                return result
        except DBAPIError as error:
            if not _retryable(error):
                raise
    raise WriteRetryExhaustedError()
