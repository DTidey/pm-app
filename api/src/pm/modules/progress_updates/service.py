"""Progress update writes (packet 155, spec 147 section c): publish, correct, withdraw, restore.

Every write runs in `run_protected_write()` (AC-28) in the DEC-29.4 lock order:
`disclosure_revision`, the fresh actor, the project row FOR SHARE, then the update row.

- Publish (AC-10, LIF-03): the shared mode. It appends a new record with the server time as
  `progress_published_at` (PUB-02) and touches no other table row, so the project status, priority
  and dates do not change (01 section 2.2). It does not bump the disclosure revision.
- Correct, withdraw and restore (PUB-01, AC-20): AC-25 rule 20 lists them as disclosure revision
  triggers. So they run in the access-change mode with the DEC-62.15 timeouts and call
  `bump_disclosure_revision()` with the project ID in the same transaction.

Each change appends one `progress_update_revision` row and writes `project.changed` with no text:
`updates` for a publication, a correction and a restoration, `withdrawn` for a withdrawal (AC-27
rules 6 and 11).
"""

from __future__ import annotations

import datetime
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import UPDATE_NOT_WITHDRAWN, UPDATE_WITHDRAWN, ConflictError
from pm.live.enums import Change
from pm.live.outbox import project_changed
from pm.modules.progress_updates.enums import AccessKind, RevisionKind
from pm.modules.progress_updates.models import progress_update, progress_update_revision
from pm.modules.progress_updates.reading import read_update
from pm.modules.progress_updates.schemas import UpdateView
from pm.modules.tasks.errors import RevisionConflictError
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.write import (
    LockMode,
    Timeouts,
    WriteAuthority,
    bump_disclosure_revision,
    lock_projects,
    run_protected_write,
)

# DEC-62.15 (C): every access-change write sets these. A holder statement past 10 seconds fails
# its write. A write behind a long shared holder gets 503 after 4 lock timeouts and fails safe.
ACCESS_TIMEOUTS = Timeouts(lock="2s", statement="10s")


async def _clock(connection: AsyncConnection) -> datetime.datetime:
    """One reading of the server clock for the whole change, after the locks. The row times and
    the revision time are then equal, and a lock wait never moves a time back."""
    at: datetime.datetime = await connection.scalar(select(func.clock_timestamp()))
    return at


@dataclass(frozen=True)
class Revision:
    """PUB-01: one append-only revision: the body after the event, the reason, actor and time."""

    kind: RevisionKind
    body: str
    actor_id: uuid.UUID
    reason: str | None = None


async def _revision(
    connection: AsyncConnection, update_id: uuid.UUID, revision: Revision, at: datetime.datetime
) -> None:
    await connection.execute(
        progress_update_revision.insert().values(
            id=uuid.uuid7(),
            progress_update_id=update_id,
            kind=revision.kind.value,
            body=revision.body,
            reason=revision.reason,
            actor_id=revision.actor_id,
            occurred_at=at,
        )
    )


async def publish_update(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, body: str
) -> UpdateView:
    """AC-10: the owner with the Contributor role or an administrator. LIF-03: Open and Closed,
    not on an archived project (403). 404 for a project that the actor cannot read (AC-02)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> UpdateView:
        fresh = authority.actor
        if not authorize(fresh, Action.PROGRESS_UPDATE_PUBLISH, authority.projects[project_id]):
            raise ForbiddenError()
        update_id = uuid.uuid7()
        # PUB-02: the server sets the publication time. clock_timestamp() after the project lock,
        # as for comments, so the time is as close to the commit as the write allows.
        at = await _clock(connection)
        await connection.execute(
            progress_update.insert().values(
                id=update_id,
                project_id=project_id,
                author_id=fresh.user_id,
                progress_published_at=at,
                body=body,
                updated_at=at,
                updated_by=fresh.user_id,
            )
        )
        published = Revision(RevisionKind.PUBLISHED, body, fresh.user_id)
        await _revision(connection, update_id, published, at)
        project_changed(authority.events, project_id, Change.UPDATES, [])
        return await read_update(connection, fresh, update_id)

    return await run_protected_write(engine, actor.user_id, {project_id: LockMode.SHARE}, work)


async def _locked_update(
    connection: AsyncConnection, actor: Actor, update_id: uuid.UUID
) -> tuple[Any, ProjectRecord]:
    """The project FOR SHARE, then the update row FOR UPDATE (DEC-29.4). 404 for a missing
    update, an update of a project that the actor cannot read, and a withdrawn update when the
    actor is not an administrator (AC-20). The project link never changes, so the first unlocked
    read names the project lock."""
    named = select(progress_update.c.project_id).where(progress_update.c.id == update_id)
    project_id = await connection.scalar(named)
    if project_id is None:
        raise NotFoundError()
    locked = await lock_projects(connection, actor, {project_id: LockMode.SHARE})
    statement = select(progress_update).where(progress_update.c.id == update_id).with_for_update()
    row = (await connection.execute(statement)).one()
    if row.withdrawn and not actor.is_administrator:
        raise NotFoundError()
    return row, locked[project_id]


async def _change(
    connection: AsyncConnection,
    authority: WriteAuthority,
    row: Any,
    values: dict[str, Any],
    kind: AccessKind,
    revision: Revision,
    stamped: tuple[str, ...] = (),
) -> None:
    """Change the row and raise its revision, append the revision row, bump the disclosure
    revision with the project ID (AC-25 rule 20) and write `project.changed` without text (AC-27
    rule 11). `stamped`: the time columns of the change. They get the time of the revision row."""
    at = await _clock(connection)
    statement = progress_update.update().where(progress_update.c.id == row.id)
    await connection.execute(
        statement.values(
            **values,
            **dict.fromkeys(stamped, at),
            revision=progress_update.c.revision + 1,
            updated_at=at,
            updated_by=authority.actor.user_id,
        )
    )
    await _revision(connection, row.id, revision, at)
    await bump_disclosure_revision(
        connection, authority.events, {"kind": kind.value, "project_id": row.project_id}
    )
    change = Change.WITHDRAWN if kind is AccessKind.WITHDRAWN else Change.UPDATES
    project_changed(authority.events, row.project_id, change, [])


async def _access_write[T](
    engine: AsyncEngine,
    actor: Actor,
    work: Callable[[AsyncConnection, WriteAuthority], Awaitable[T]],
) -> T:
    """The access-change mode: `disclosure_revision` FOR UPDATE first (AC-25 rule 20)."""
    return await run_protected_write(
        engine, actor.user_id, {}, work, access_change=True, timeouts=ACCESS_TIMEOUTS
    )


async def correct_update(
    engine: AsyncEngine, actor: Actor, update_id: uuid.UUID, expected: int, body: str, reason: str
) -> UpdateView:
    """PUB-01: the owner or an administrator, in every project state, with a reason. PUB-02: the
    correction keeps `progress_published_at` and sets `edited_at`. An administrator gets 409
    `update_withdrawn` for a withdrawn update. A stale `If-Match`: 409 `revision_conflict` with
    the current update (CON-01). The same body: the current update, and nothing changes."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> UpdateView:
        fresh = authority.actor
        row, record = await _locked_update(connection, fresh, update_id)
        if not authorize(fresh, Action.PROGRESS_UPDATE_CORRECT, record):
            raise ForbiddenError()
        if row.withdrawn:
            raise ConflictError(UPDATE_WITHDRAWN)
        if row.revision != expected:
            raise RevisionConflictError(await read_update(connection, fresh, update_id))
        if row.body != body:
            revision = Revision(RevisionKind.CORRECTED, body, fresh.user_id, reason)
            values = {"body": body}
            kind = AccessKind.CORRECTED
            await _change(connection, authority, row, values, kind, revision, ("edited_at",))
        return await read_update(connection, fresh, update_id)

    return await _access_write(engine, actor, work)


async def withdraw_update(
    engine: AsyncEngine, actor: Actor, update_id: uuid.UUID, expected: int, reason: str
) -> None:
    """PUB-01: the owner or an administrator, in every project state, with a reason. The update
    leaves every ordinary read and count. Its body stays for administrators (AC-20). An
    administrator gets 409 `update_withdrawn` for a withdrawn update. A stale `If-Match`: 409
    `revision_conflict` with the current update (CON-01)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
        fresh = authority.actor
        row, record = await _locked_update(connection, fresh, update_id)
        if not authorize(fresh, Action.PROGRESS_UPDATE_CORRECT, record):
            raise ForbiddenError()
        if row.withdrawn:
            raise ConflictError(UPDATE_WITHDRAWN)
        if row.revision != expected:
            raise RevisionConflictError(await read_update(connection, fresh, update_id))
        revision = Revision(RevisionKind.WITHDRAWN, row.body, fresh.user_id, reason)
        values = {"withdrawn": True, "withdrawn_by": fresh.user_id}
        kind = AccessKind.WITHDRAWN
        await _change(connection, authority, row, values, kind, revision, ("withdrawn_at",))

    await _access_write(engine, actor, work)


async def restore_update(
    engine: AsyncEngine, actor: Actor, update_id: uuid.UUID, reason: str
) -> UpdateView:
    """AC-20: administrators only, in every project state, with a reason. PUB-01: the restoration
    keeps the original `progress_published_at`. An update that is not withdrawn: 409
    `update_not_withdrawn`."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> UpdateView:
        fresh = authority.actor
        row, record = await _locked_update(connection, fresh, update_id)
        if not authorize(fresh, Action.PROGRESS_UPDATE_RESTORE, record):
            raise ForbiddenError()
        if not row.withdrawn:
            raise ConflictError(UPDATE_NOT_WITHDRAWN)
        revision = Revision(RevisionKind.RESTORED, row.body, fresh.user_id, reason)
        values = {"withdrawn": False}
        await _change(connection, authority, row, values, AccessKind.RESTORED, revision)
        return await read_update(connection, fresh, update_id)

    return await _access_write(engine, actor, work)
