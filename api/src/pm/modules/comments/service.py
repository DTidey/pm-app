"""Comment writes (packet 077, spec 065 section b): add, edit, hide and unhide.

Every write runs in `run_protected_write()` (AC-28) and takes its locks in the DEC-29.4 order:
`disclosure_revision` FOR SHARE, the project row FOR SHARE, the task row, then the comment row
(step 5). It changes no rank (KX-04, AT-95 bullet 5).

Every change raises `change_revision` (DEC-45.9) and `discussion_revision` (AT-105) under the task
row lock, and writes `task.changed {comments}` on the task topic and `column.changed {comments}`
on the boards of the task (spec 065 section b). The events name only the task (AC-27 rule 10).

Packet 088 (NT-01): an add notifies the current eligible assignees other than the author. An edit,
a hide and an unhide notify nobody. A notification holds no comment text (NT-02).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.common.problems import COMMENT_HIDDEN, ConflictError
from pm.live.enums import Change
from pm.live.outbox import OutboxEvents, column_changed, task_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_task_activity
from pm.modules.comments.enums import HIDDEN_ACTION, UNHIDDEN_ACTION
from pm.modules.comments.models import task_comment
from pm.modules.comments.reading import read_comment
from pm.modules.comments.schemas import CommentView
from pm.modules.notifications.service import notify_assignees
from pm.modules.tasks.errors import RevisionConflictError
from pm.modules.tasks.models import task
from pm.modules.tasks.service import _lock_task, _read_row
from pm.policy.actions import Action, CommentRecord, TaskRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.write import LockMode, WriteAuthority, lock_projects, run_protected_write


async def _locked_task(
    connection: AsyncConnection, actor: Actor, task_id: uuid.UUID
) -> tuple[Any, TaskRecord]:
    """Steps 2 and 4: the project FOR SHARE, then the task row. 404 for a task that the actor
    cannot read now, also for a Portfolio viewer (AC-02). Returns the task as a policy record."""
    seen = await _read_row(connection, actor, task_id)  # no lock yet: it names the project
    projects = {}
    if seen.project_id is not None:
        projects = await lock_projects(connection, actor, {seen.project_id: LockMode.SHARE})
    locked = await _lock_task(connection, actor, task_id)
    if locked.project_id != seen.project_id:
        raise NotFoundError()  # cannot happen: a link change holds the revision exclusively
    project = projects.get(locked.project_id) if locked.project_id is not None else None
    return locked, TaskRecord(locked.id, locked.team_id, locked.archived, project)


async def _lock_comment(connection: AsyncConnection, comment_id: uuid.UUID) -> Any:
    """Step 5: the comment row FOR UPDATE, after its task row."""
    statement = select(task_comment).where(task_comment.c.id == comment_id).with_for_update()
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return row


async def _task_of(connection: AsyncConnection, comment_id: uuid.UUID) -> uuid.UUID:
    """The task of a comment, unlocked: it names the task lock. 404 for a missing comment."""
    statement = select(task_comment.c.task_id).where(task_comment.c.id == comment_id)
    task_id = await connection.scalar(statement)
    if task_id is None:
        raise NotFoundError()
    return uuid.UUID(str(task_id))


async def _comment_task(
    connection: AsyncConnection, actor: Actor, comment_id: uuid.UUID
) -> tuple[Any, TaskRecord]:
    """`_locked_task()` for the task of a comment. A missing comment and a comment of a task that
    the actor cannot read get the same 404 (AC-02, AC-09)."""
    return await _locked_task(connection, actor, await _task_of(connection, comment_id))


async def _changed(
    connection: AsyncConnection, actor: Actor, locked: Any, events: OutboxEvents
) -> None:
    """The task revisions and the live events of one comment change (spec 065 section b)."""
    await connection.execute(
        task.update()
        .where(task.c.id == locked.id)
        .values(
            change_revision=task.c.change_revision + 1,  # DEC-45.9
            discussion_revision=task.c.discussion_revision + 1,  # AT-105
            updated_at=func.now(),
            updated_by=actor.user_id,
        )
    )
    column_changed(events, locked, locked.workflow_state, Change.COMMENTS)
    task_changed(events, locked, Change.COMMENTS)


async def add_comment(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, body: str
) -> CommentView:
    """AC-09, CO-01: a Contributor or administrator who reads the task now, in the Open state
    (LIF-03). ACT-01: `task.comment_added` with the comment ID only (NT-02)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> CommentView:
        fresh = authority.actor
        locked, record = await _locked_task(connection, fresh, task_id)
        if not authorize(fresh, Action.COMMENT_ADD, record):
            raise ForbiddenError()
        comment_id = uuid.uuid7()
        # clock_timestamp(), after the task row lock: two comments of one task get their times
        # in lock order, so a late commit never sorts above a comment that a reader already paged.
        await connection.execute(
            task_comment.insert().values(
                id=comment_id,
                task_id=task_id,
                body=body,
                created_at=func.clock_timestamp(),
                created_by=fresh.user_id,
                updated_at=func.clock_timestamp(),
                updated_by=fresh.user_id,
            )
        )
        event_id = await record_task_activity(
            connection,
            actor_id=fresh.user_id,
            action=ActivityAction.TASK_COMMENT_ADDED,
            task_id=task_id,
            project_id=locked.project_id,
            details={"comment_id": str(comment_id)},
        )
        await _changed(connection, fresh, locked, authority.events)
        # Packet 088 (NT-01, NT-02): the event is the activity row. No comment text is copied.
        await notify_assignees(
            connection, authority.events, actor_id=fresh.user_id, row=locked, activity_id=event_id
        )
        return await read_comment(connection, fresh, comment_id)

    return await run_protected_write(engine, actor.user_id, {}, work)


async def edit_comment(
    engine: AsyncEngine, actor: Actor, comment_id: uuid.UUID, expected: int, body: str
) -> CommentView:
    """AC-09, CO-01: the author, with the current role and task access, in the Open state, with
    no time limit (DEC-52.3). A hidden comment: 409 `comment_hidden`. A stale `If-Match`: 409
    `revision_conflict` with the current comment (CON-01). The edit keeps no old body and writes
    no activity entry (ACT-01 lists no comment edit)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> CommentView:
        fresh = authority.actor
        locked, record = await _comment_task(connection, fresh, comment_id)
        comment = await _lock_comment(connection, comment_id)
        if not authorize(fresh, Action.COMMENT_EDIT, CommentRecord(record, comment.created_by)):
            raise ForbiddenError()
        if comment.hidden:
            raise ConflictError(COMMENT_HIDDEN)
        if comment.revision != expected:
            raise RevisionConflictError(await read_comment(connection, fresh, comment_id))
        if comment.body != body:
            await connection.execute(
                task_comment.update()
                .where(task_comment.c.id == comment_id)
                .values(
                    body=body,
                    revision=task_comment.c.revision + 1,
                    edited_at=func.now(),
                    updated_at=func.now(),
                    updated_by=fresh.user_id,
                )
            )
            await _changed(connection, fresh, locked, authority.events)
        return await read_comment(connection, fresh, comment_id)

    return await run_protected_write(engine, actor.user_id, {}, work)


async def set_hidden(
    engine: AsyncEngine, actor: Actor, comment_id: uuid.UUID, hidden: bool
) -> CommentView:
    """AC-09, LIF-03: administrators hide and unhide in every state. A hide records the actor and
    time (AT-29). An unhide clears the flag and keeps the fields of the last hide (DEC-52.3). Each
    change writes an administrator audit row with the comment and task IDs. A request that
    changes nothing writes nothing."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> CommentView:
        fresh = authority.actor
        locked, record = await _comment_task(connection, fresh, comment_id)
        if not authorize(fresh, Action.COMMENT_HIDE, record):
            raise ForbiddenError()
        comment = await _lock_comment(connection, comment_id)
        if comment.hidden != hidden:
            values: dict[str, Any] = {
                "hidden": hidden,
                "revision": task_comment.c.revision + 1,
                "updated_at": func.now(),
                "updated_by": fresh.user_id,
            }
            if hidden:
                values.update(hidden_at=func.now(), hidden_by=fresh.user_id)
            statement = task_comment.update().where(task_comment.c.id == comment_id)
            await connection.execute(statement.values(**values))
            action = HIDDEN_ACTION if hidden else UNHIDDEN_ACTION
            details = {"comment_id": str(comment_id), "task_id": str(locked.id)}
            operator = api_operator_account(fresh.user_id)
            await write_audit(connection, action, operator, None, details)
            await _changed(connection, fresh, locked, authority.events)
        return await read_comment(connection, fresh, comment_id)

    return await run_protected_write(engine, actor.user_id, {}, work)
