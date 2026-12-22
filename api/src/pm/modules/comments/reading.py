"""Read the discussion of a task (packet 077, spec 065 section b): oldest first (DEC-52.4), 50
for each page by default, at most 200 (01-work-management, section 12.1).

The task must be readable now through `visible_tasks()`, so a Portfolio viewer, a missing task
and an unreadable task get the same 404 (AC-02, AC-09). A hidden comment is a placeholder for an
ordinary reader, with no body (AC-27 rule 10, AT-29). An administrator gets the retained body and
the moderation actor and time (AC-09, CO-01). Search does not read comments (FND-01).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.comments.models import task_comment
from pm.modules.comments.schemas import CommentPage, CommentView, Moderation
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import UserRef
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.selectors import visible_tasks
from pm.policy.snapshot import actor_snapshot

OLDEST_FIRST = (task_comment.c.created_at, task_comment.c.id)


def comment_statement() -> Select[tuple[object, ...]]:
    """Every comment column with the author and moderator names. The caller limits the task."""
    author = user.alias("author")
    moderator = user.alias("moderator")
    return (
        select(
            task_comment,
            author.c.name.label("author_name"),
            moderator.c.name.label("moderator_name"),
        )
        .join(author, author.c.id == task_comment.c.created_by)
        .outerjoin(moderator, moderator.c.id == task_comment.c.hidden_by)
    )


def view_from_row(row: Any, *, retained: bool) -> CommentView:
    """`retained`: the reader may read the retained body and the moderation fields (an
    administrator, AC-09). Otherwise a hidden comment has no body (AC-27 rule 10)."""
    moderation = None
    if retained and row.hidden_at is not None:
        moderation = Moderation(
            hidden_at=row.hidden_at, hidden_by=UserRef(id=row.hidden_by, name=row.moderator_name)
        )
    return CommentView(
        id=row.id,
        task_id=row.task_id,
        author=UserRef(id=row.created_by, name=row.author_name),
        created_at=row.created_at,
        edited_at=row.edited_at,
        hidden=row.hidden,
        body=row.body if retained or not row.hidden else None,
        revision=row.revision,
        moderation=moderation,
    )


async def readable_task(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> None:
    """404 unless the actor can read the task now (AC-02, AC-09)."""
    readable = visible_tasks(actor).with_only_columns(task.c.id).where(task.c.id == task_id)
    if await connection.scalar(readable) is None:
        raise NotFoundError()


async def read_comment(
    connection: AsyncConnection, actor: Actor, comment_id: uuid.UUID
) -> CommentView:
    """One comment whose task the actor can read now, as the actor may see it. 404 otherwise."""
    readable = visible_tasks(actor).with_only_columns(task.c.id).scalar_subquery()
    statement = comment_statement().where(
        task_comment.c.id == comment_id, task_comment.c.task_id.in_(readable)
    )
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return view_from_row(row, retained=actor.is_administrator)


def cursor_context(task_id: uuid.UUID) -> str:
    """The cursor context of the discussion of one task."""
    return f"comments:{task_id}"


async def _anchor(connection: AsyncConnection, task_id: uuid.UUID, cursor: str) -> tuple[Any, Any]:
    """The position of the cursor row, a comment of this task. 400 otherwise."""
    (key,) = key_parts(decode_cursor(cursor, cursor_context(task_id)), 1)
    statement = select(task_comment.c.created_at, task_comment.c.id).where(
        task_comment.c.task_id == task_id, task_comment.c.id == uuid_key(key)
    )
    anchor = (await connection.execute(statement)).one_or_none()
    if anchor is None:
        raise InvalidCursorError()
    return anchor.created_at, anchor.id


async def comment_page(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, limit: int, cursor: str | None
) -> CommentPage:
    """DEC-52.4: oldest first, with Load more at the end. One snapshot (packet 039)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await readable_task(connection, actor, task_id)
        page = comment_statement().where(task_comment.c.task_id == task_id)
        if cursor is not None:
            after = await _anchor(connection, task_id, cursor)
            page = page.where(tuple_(*OLDEST_FIRST) > tuple_(*after))
        rows = list((await connection.execute(page.order_by(*OLDEST_FIRST).limit(limit + 1))).all())
        counted = select(func.count()).where(task_comment.c.task_id == task_id)
        total = int(await connection.scalar(counted) or 0)
    shown = rows[:limit]
    context = cursor_context(task_id)
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    items = [view_from_row(row, retained=actor.is_administrator) for row in shown]
    return CommentPage(items=items, total=total, next_cursor=next_cursor)


async def preview_comments(
    connection: AsyncConnection, task_id: uuid.UUID, limit: int, after: uuid.UUID | None = None
) -> tuple[list[CommentView], int, uuid.UUID | None]:
    """Spec 065 section b (AT-105): one page of the comments of a project-link preview, oldest
    first, at most `limit`, after the comment `after`. Also the count of all and the last comment
    of the page when more follow. The caller read the task with the actor in the same snapshot.
    No hidden body, also for an administrator: the destination readers never read it. A missing
    anchor raises InvalidCursorError."""
    statement = comment_statement().where(task_comment.c.task_id == task_id)
    if after is not None:
        anchor = select(task_comment.c.created_at, task_comment.c.id).where(
            task_comment.c.task_id == task_id, task_comment.c.id == after
        )
        found = (await connection.execute(anchor)).one_or_none()
        if found is None:
            raise InvalidCursorError()
        statement = statement.where(tuple_(*OLDEST_FIRST) > tuple_(found.created_at, found.id))
    page = statement.order_by(*OLDEST_FIRST).limit(limit + 1)
    rows = list((await connection.execute(page)).all())
    counted = select(func.count()).where(task_comment.c.task_id == task_id)
    total = int(await connection.scalar(counted) or 0)
    shown = rows[:limit]
    last = shown[-1].id if len(rows) > limit else None
    return [view_from_row(row, retained=False) for row in shown], total, last
