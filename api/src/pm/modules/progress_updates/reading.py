"""Read the progress updates of a project and the revisions of one update (packet 155, spec 147
section c).

The project must be readable now through `visible_projects()`, so a missing project and an
unreadable one get the same 404 (AC-02). Every reader of the project reads its published updates,
Portfolio viewers included. A withdrawn update is not in any ordinary read or count (PUB-01). For
a reader who is not an administrator it does not exist: each route answers 404 for it (AC-20).
Only administrators list withdrawn updates and read the revisions with the retained bodies.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, null, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.progress_updates.enums import RevisionKind
from pm.modules.progress_updates.models import progress_update, progress_update_revision
from pm.modules.progress_updates.schemas import (
    RevisionPage,
    RevisionView,
    UpdatePage,
    UpdateView,
    Withdrawal,
)
from pm.modules.projects.models import project
from pm.modules.tasks.schemas import UserRef
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot

NEWEST_FIRST = (progress_update.c.progress_published_at, progress_update.c.id)
OLDEST_FIRST = (progress_update_revision.c.occurred_at, progress_update_revision.c.id)


def _last_withdrawal_reason() -> Any:
    """The reason of the newest `withdrawn` revision of the update of the outer row."""
    revision = progress_update_revision
    return (
        select(revision.c.reason)
        .where(
            revision.c.progress_update_id == progress_update.c.id,
            revision.c.kind == RevisionKind.WITHDRAWN.value,
        )
        .order_by(revision.c.occurred_at.desc(), revision.c.id.desc())
        .limit(1)
        .scalar_subquery()
    )


def update_statement(*, with_reason: bool = False) -> Select[tuple[object, ...]]:
    """Every update column with the author and withdrawer names. The caller limits the project
    and the withdrawn state. `with_reason`: also the last withdrawal reason, a correlated read of
    `progress_update_revision`. Only the administrator list needs it. Every other read gets a
    null `withdrawal_reason`, so the row shape stays the same."""
    author = user.alias("author")
    withdrawer = user.alias("withdrawer")
    reason = _last_withdrawal_reason() if with_reason else null()
    return (
        select(
            progress_update,
            author.c.name.label("author_name"),
            withdrawer.c.name.label("withdrawer_name"),
            reason.label("withdrawal_reason"),
        )
        .join(author, author.c.id == progress_update.c.author_id)
        .outerjoin(withdrawer, withdrawer.c.id == progress_update.c.withdrawn_by)
    )


def view_from_row(row: Any) -> UpdateView:
    """The update as its reader sees it. The callers give a withdrawn row to administrators only,
    so `withdrawal` is set only for them (AC-20)."""
    withdrawal = None
    if row.withdrawn:
        withdrawal = Withdrawal(
            withdrawn_at=row.withdrawn_at,
            withdrawn_by=UserRef(id=row.withdrawn_by, name=row.withdrawer_name),
            reason=row.withdrawal_reason,
        )
    return UpdateView(
        id=row.id,
        project_id=row.project_id,
        author=UserRef(id=row.author_id, name=row.author_name),
        progress_published_at=row.progress_published_at,
        edited_at=row.edited_at,
        body=row.body,
        revision=row.revision,
        withdrawn=row.withdrawn,
        withdrawal=withdrawal,
    )


async def readable_project(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID
) -> ProjectRecord:
    """404 unless the actor can read the project now (AC-02)."""
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return ProjectRecord.from_row(row)


async def read_update(
    connection: AsyncConnection, actor: Actor, update_id: uuid.UUID
) -> UpdateView:
    """One update of a project that the actor can read now, as the actor sees it. 404 for a
    missing update and for a withdrawn one when the actor is not an administrator (AC-20)."""
    readable = visible_projects(actor).with_only_columns(project.c.id).scalar_subquery()
    statement = update_statement().where(
        progress_update.c.id == update_id, progress_update.c.project_id.in_(readable)
    )
    if not actor.is_administrator:
        statement = statement.where(progress_update.c.withdrawn.is_(False))
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return view_from_row(row)


def cursor_context(project_id: uuid.UUID, include_withdrawn: bool) -> str:
    """A cursor of the ordinary list does not open the administrator list, and the reverse."""
    scope = "all" if include_withdrawn else "published"
    return f"updates:{project_id}:{scope}"


async def _update_anchor(
    connection: AsyncConnection, project_id: uuid.UUID, context: str, cursor: str
) -> tuple[Any, Any]:
    """The position of the cursor row, an update of this project. 400 otherwise."""
    (key,) = key_parts(decode_cursor(cursor, context), 1)
    statement = select(*NEWEST_FIRST).where(
        progress_update.c.project_id == project_id, progress_update.c.id == uuid_key(key)
    )
    anchor = (await connection.execute(statement)).one_or_none()
    if anchor is None:
        raise InvalidCursorError()
    return anchor.progress_published_at, anchor.id


async def update_page(
    engine: AsyncEngine,
    actor: Actor,
    project_id: uuid.UUID,
    limit: int,
    cursor: str | None,
    include_withdrawn: bool,
) -> UpdatePage:
    """PUB-02: newest `progress_published_at` first, so the first item is the latest update. A
    withdrawn update is left out of the items and the total (PUB-01). `include_withdrawn`: the
    administrator list with the withdrawn updates and their reasons (AC-20). Other readers get
    403. One snapshot (packet 039)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        record = await readable_project(connection, actor, project_id)
        if include_withdrawn and not authorize(
            actor, Action.PROGRESS_UPDATE_REVISIONS_READ, record
        ):
            raise ForbiddenError()
        context = cursor_context(project_id, include_withdrawn)
        listed = progress_update.c.project_id == project_id
        if not include_withdrawn:
            listed = listed & progress_update.c.withdrawn.is_(False)
        page = update_statement(with_reason=include_withdrawn).where(listed)
        if cursor is not None:
            after = await _update_anchor(connection, project_id, context, cursor)
            page = page.where(tuple_(*NEWEST_FIRST) < tuple_(*after))
        ordered = page.order_by(*(column.desc() for column in NEWEST_FIRST)).limit(limit + 1)
        rows = list((await connection.execute(ordered)).all())
        total = int(await connection.scalar(select(func.count()).where(listed)) or 0)
    shown = rows[:limit]
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    return UpdatePage(
        items=[view_from_row(row) for row in shown], total=total, next_cursor=next_cursor
    )


async def _update_project(
    connection: AsyncConnection, actor: Actor, update_id: uuid.UUID
) -> ProjectRecord:
    """The readable project of an update that the actor can see. 404 otherwise (AC-20)."""
    statement = select(progress_update.c.project_id, progress_update.c.withdrawn).where(
        progress_update.c.id == update_id
    )
    found = (await connection.execute(statement)).one_or_none()
    if found is None or (found.withdrawn and not actor.is_administrator):
        raise NotFoundError()
    return await readable_project(connection, actor, found.project_id)


def revision_context(update_id: uuid.UUID) -> str:
    """The cursor context of the revisions of one update."""
    return f"revisions:{update_id}"


def _revision_view(row: Any) -> RevisionView:
    return RevisionView(
        id=row.id,
        kind=RevisionKind(row.kind),
        body=row.body,
        reason=row.reason,
        actor=UserRef(id=row.actor_id, name=row.actor_name),
        occurred_at=row.occurred_at,
    )


async def _revision_anchor(
    connection: AsyncConnection, update_id: uuid.UUID, cursor: str
) -> tuple[Any, Any]:
    (key,) = key_parts(decode_cursor(cursor, revision_context(update_id)), 1)
    statement = select(*OLDEST_FIRST).where(
        progress_update_revision.c.progress_update_id == update_id,
        progress_update_revision.c.id == uuid_key(key),
    )
    anchor = (await connection.execute(statement)).one_or_none()
    if anchor is None:
        raise InvalidCursorError()
    return anchor.occurred_at, anchor.id


async def revision_page(
    engine: AsyncEngine, actor: Actor, update_id: uuid.UUID, limit: int, cursor: str | None
) -> RevisionPage:
    """AC-20, PUB-01: administrators read every revision with its body, reason, actor and time,
    oldest first. Another reader of the project gets 403. One snapshot (packet 039)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        record = await _update_project(connection, actor, update_id)
        if not authorize(actor, Action.PROGRESS_UPDATE_REVISIONS_READ, record):
            raise ForbiddenError()
        revision = progress_update_revision
        mine = revision.c.progress_update_id == update_id
        page = (
            select(revision, user.c.name.label("actor_name"))
            .join(user, user.c.id == revision.c.actor_id)
            .where(mine)
        )
        if cursor is not None:
            after = await _revision_anchor(connection, update_id, cursor)
            page = page.where(tuple_(*OLDEST_FIRST) > tuple_(*after))
        rows = list((await connection.execute(page.order_by(*OLDEST_FIRST).limit(limit + 1))).all())
        total = int(await connection.scalar(select(func.count()).where(mine)) or 0)
    shown = rows[:limit]
    context = revision_context(update_id)
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    return RevisionPage(
        items=[_revision_view(row) for row in shown], total=total, next_cursor=next_cursor
    )
