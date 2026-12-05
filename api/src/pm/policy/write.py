"""Authority inside the write transaction (AC-28 P, ARCHITECTURE.md 4.5) and the lock order
(DEC-29.4 C).

Every protected write uses this helper. In order, it:
1. takes the `disclosure_revision` row FOR SHARE, which an access change takes with UPDATE
2. re-reads the actor, so the check uses the committed state after that lock
3. locks the named project rows in ID order, each once, in the mode that the caller needs.
The caller then calls `authorize()` and writes in the same transaction.
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.modules.projects.models import project
from pm.policy.actions import ProjectRecord
from pm.policy.actor import Actor, load_actor
from pm.policy.errors import NotFoundError, WriteRetryExhaustedError
from pm.policy.models import disclosure_revision
from pm.policy.selectors import visible_projects

# ARCHITECTURE.md 4.5: retry a deadlock or a lock timeout up to 3 times, then a retryable 503.
MAX_RETRIES = 3
RETRYABLE_SQLSTATES = frozenset({"40P01", "55P03"})  # deadlock_detected, lock_not_available


class LockMode(StrEnum):
    SHARE = "share"  # FOR SHARE: the write depends on the row but does not change it
    UPDATE = "update"  # FOR NO KEY UPDATE: the write changes the row (no lock upgrade later)


@dataclass(frozen=True)
class WriteAuthority:
    """The fresh actor and the locked projects, read after the disclosure revision lock."""

    actor: Actor
    projects: dict[uuid.UUID, ProjectRecord]


async def protected_write(
    connection: AsyncConnection, user_id: uuid.UUID, projects: Mapping[uuid.UUID, LockMode]
) -> WriteAuthority:
    """Take the locks in the DEC-29.4 order inside the caller's transaction.

    Raise NotFoundError for a missing or disabled actor, or a project that the fresh actor
    cannot see. The error does not disclose which one.
    """
    await connection.execute(select(disclosure_revision.c.value).with_for_update(read=True))
    actor = await load_actor(connection, user_id)
    if actor is None or not actor.enabled:
        raise NotFoundError()
    return WriteAuthority(actor, await lock_projects(connection, actor, projects))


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


def _retryable(error: DBAPIError) -> bool:
    return getattr(error.orig, "sqlstate", None) in RETRYABLE_SQLSTATES


async def run_protected_write[T](
    engine: AsyncEngine,
    user_id: uuid.UUID,
    projects: Mapping[uuid.UUID, LockMode],
    work: Callable[[AsyncConnection, WriteAuthority], Awaitable[T]],
) -> T:
    """Run `work` in one transaction after protected_write(). Retry deadlocks and lock timeouts."""
    for _attempt in range(1 + MAX_RETRIES):
        try:
            async with engine.begin() as connection:
                authority = await protected_write(connection, user_id, projects)
                return await work(connection, authority)
        except DBAPIError as error:
            if not _retryable(error):
                raise
    raise WriteRetryExhaustedError()
