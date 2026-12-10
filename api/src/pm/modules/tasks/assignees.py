"""Packet 019: task assignees (TK-03, AC-08, AC-17) and the assignment notification (NT-01, NT-02).

Add and remove are idempotent. The task row lock (FOR NO KEY UPDATE) serialises every assignee
change of one task, so two concurrent adds of one person give one row, one event and one
notification. Assignee changes are not replacement detail edits (D-05): they take no `If-Match`
and keep `detail_revision`. They set `updated_at` and `updated_by`.

Packet 026: each real change adds `column.changed {detail}` and `task.changed {detail}`, and an
add with a notification adds `notifications.changed` for the recipient (spec 025, section c).

Lock order (DEC-29.4): `disclosure_revision`, the project row, the task row, then the
`task_assignment` row (step 5).

Packet 041: an add locks the actor and assignee `user` rows FOR KEY SHARE in ID order before
its insert (step 5).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, delete, func, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.live.enums import Change, EventType
from pm.live.outbox import OutboxEvents, column_changed, task_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import assignee_details, record_task_activity
from pm.modules.notifications.service import record_assignment_notification
from pm.modules.projects.models import project
from pm.modules.tasks.detail import read_detail
from pm.modules.tasks.errors import RevisionConflictError
from pm.modules.tasks.models import task, task_assignment
from pm.modules.tasks.schemas import CandidatePage, TaskDetail, UserRef
from pm.modules.tasks.service import _lock_task, _read_row
from pm.policy.actions import Action, ProjectRecord, TaskRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, InvalidReferenceError
from pm.policy.selectors import eligible_assignees, visible_projects
from pm.policy.snapshot import actor_snapshot
from pm.policy.write import LockMode, WriteAuthority, lock_projects, run_protected_write


async def _locked_record(
    connection: AsyncConnection, actor: Actor, task_id: uuid.UUID
) -> tuple[Any, TaskRecord]:
    """Read the task, lock its project FOR SHARE, then lock the task row. 404 when unreadable."""
    seen = await _read_row(connection, actor, task_id)
    projects: dict[uuid.UUID, ProjectRecord] = {}
    if seen.project_id is not None:
        projects = await lock_projects(connection, actor, {seen.project_id: LockMode.SHARE})
    locked = await _lock_task(connection, actor, task_id)
    if locked.project_id != seen.project_id:  # the locked project is not the task's project
        raise RevisionConflictError(await read_detail(connection, actor, task_id))
    record = TaskRecord(locked.id, locked.team_id, locked.archived, projects.get(seen.project_id))
    return locked, record


async def _is_assignee(connection: AsyncConnection, task_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    found = await connection.scalar(
        select(task_assignment.c.user_id).where(
            task_assignment.c.task_id == task_id, task_assignment.c.user_id == user_id
        )
    )
    return found is not None


async def _is_eligible(connection: AsyncConnection, locked: Any, user_id: uuid.UUID) -> bool:
    statement = eligible_assignees(locked.project_id, locked.team_id).where(user.c.id == user_id)
    return (await connection.execute(statement)).one_or_none() is not None


def _assignee_events(events: OutboxEvents, locked: Any) -> None:
    column_changed(events, locked, locked.workflow_state, Change.DETAIL)
    task_changed(events, locked, Change.DETAIL, ["assignees"])


async def _touch(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> None:
    """An assignee change updates "last updated" (KX-11), not the revisions (D-05, CON-01)."""
    await connection.execute(
        task.update()
        .where(task.c.id == task_id)
        .values(updated_at=func.now(), updated_by=actor.user_id)
    )


async def _lock_users(connection: AsyncConnection, user_ids: set[uuid.UUID]) -> None:
    """DEC-29.4 step 5 (packet 041): the `task_assignment` insert checks two foreign keys to
    `user`, and each check takes FOR KEY SHARE in constraint order, not in ID order. Lock the
    rows first, in one statement in ID order, so the checks find them already held."""
    await connection.execute(
        select(user.c.id)
        .where(user.c.id.in_(user_ids))
        .order_by(user.c.id)
        .with_for_update(read=True, key_share=True)
    )


async def _insert(
    connection: AsyncConnection,
    actor: Actor,
    locked: Any,
    user_id: uuid.UUID,
    events: OutboxEvents,
) -> bool:
    """The new row, the events and the notification. False when the row exists already."""
    await _lock_users(connection, {actor.user_id, user_id})
    statement = (
        insert(task_assignment)
        .values(task_id=locked.id, user_id=user_id, created_by=actor.user_id)
        .on_conflict_do_nothing()
        .returning(task_assignment.c.user_id)
    )
    if await connection.scalar(statement) is None:
        return False  # the task row lock makes this a second guard only
    await _touch(connection, actor, locked.id)
    event_id = await record_task_activity(
        connection,
        actor_id=actor.user_id,
        action=ActivityAction.TASK_ASSIGNEE_ADDED,
        task_id=locked.id,
        project_id=locked.project_id,
        details=assignee_details(user_id),
    )
    _assignee_events(events, locked)
    if user_id != actor.user_id:  # NT-01: omit the actor
        await record_assignment_notification(
            connection, recipient_id=user_id, task_id=locked.id, activity_id=event_id
        )
        events.add(EventType.NOTIFICATIONS_CHANGED, {"user_id": user_id, "task_id": locked.id})
    return True


async def add_assignee(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, user_id: uuid.UUID
) -> tuple[TaskDetail, bool]:
    """Add one person (TK-03.P). Returns the detail and True when the person is a new assignee.

    An existing assignee changes nothing. A missing or ineligible person gives 422.
    """

    async def work(
        connection: AsyncConnection, authority: WriteAuthority
    ) -> tuple[TaskDetail, bool]:
        fresh = authority.actor
        locked, record = await _locked_record(connection, fresh, task_id)
        if not authorize(fresh, Action.TASK_ASSIGN, record):
            raise ForbiddenError()
        added = False
        if not await _is_assignee(connection, task_id, user_id):
            if not await _is_eligible(connection, locked, user_id):
                raise InvalidReferenceError()
            added = await _insert(connection, fresh, locked, user_id, authority.events)
        return await read_detail(connection, fresh, task_id), added

    return await run_protected_write(engine, actor.user_id, {}, work)


async def remove_assignee(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, user_id: uuid.UUID
) -> TaskDetail:
    """Remove one person. No eligibility check: an ineligible stored assignee can be removed. A
    person who is not an assignee changes nothing. No notification (NT-01)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskDetail:
        fresh = authority.actor
        locked, record = await _locked_record(connection, fresh, task_id)
        if not authorize(fresh, Action.TASK_UNASSIGN, record):
            raise ForbiddenError()
        statement = (
            delete(task_assignment)
            .where(task_assignment.c.task_id == task_id, task_assignment.c.user_id == user_id)
            .returning(task_assignment.c.user_id)
        )
        if await connection.scalar(statement) is not None:
            await _touch(connection, fresh, task_id)
            await record_task_activity(
                connection,
                actor_id=fresh.user_id,
                action=ActivityAction.TASK_ASSIGNEE_REMOVED,
                task_id=task_id,
                project_id=locked.project_id,
                details=assignee_details(user_id),
            )
            _assignee_events(authority.events, locked)
        return await read_detail(connection, fresh, task_id)

    return await run_protected_write(engine, actor.user_id, {}, work)


def candidates_context(task_id: uuid.UUID) -> str:
    """The cursor context of the candidate list of one task."""
    return f"candidates:{task_id}"


async def _candidate_record(connection: AsyncConnection, actor: Actor, row: Any) -> TaskRecord:
    project_record = None
    if row.project_id is not None:
        found = (
            await connection.execute(visible_projects(actor).where(project.c.id == row.project_id))
        ).one()
        project_record = ProjectRecord.from_row(found)
    return TaskRecord(row.id, row.team_id, row.archived, project_record)


async def _candidate_page(
    connection: AsyncConnection,
    statement: Select[tuple[object, ...]],
    context: str,
    limit: int,
    cursor: str | None,
) -> CandidatePage:
    """A page of people in name and ID order, with the total first. The cursor holds the ID of
    the last person only, and the name comes from the same snapshot (packet 018 rule).

    Review round 1: the anchor must be in the same eligible set as the page. A cursor that names
    any other user gives 400 `invalid_cursor`."""
    page = statement.order_by(user.c.name, user.c.id).limit(limit + 1)
    if cursor is not None:
        (after,) = key_parts(decode_cursor(cursor, context), 1)
        anchor = (
            await connection.execute(statement.where(user.c.id == uuid_key(after)))
        ).one_or_none()
        if anchor is None:
            raise InvalidCursorError()
        page = page.where(tuple_(user.c.name, user.c.id) > tuple_(anchor.name, anchor.id))
    total = await connection.scalar(select(func.count()).select_from(statement.subquery()))
    rows = (await connection.execute(page)).all()
    next_cursor = None
    if len(rows) > limit:
        next_cursor = encode_cursor(context, [str(rows[limit - 1].id)])
    items = [UserRef(id=row.id, name=row.name) for row in rows[:limit]]
    return CandidatePage(items=items, total=int(total or 0), next_cursor=next_cursor)


async def assignee_candidates(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, limit: int, cursor: str | None
) -> CandidatePage:
    """The people who can become a new assignee now (01-work-management, section 6.2), for an
    actor who can assign on the task. Names only, never email."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        row = await _read_row(connection, actor, task_id)
        if not authorize(
            actor, Action.TASK_ASSIGN, await _candidate_record(connection, actor, row)
        ):
            raise ForbiddenError()
        statement = eligible_assignees(row.project_id, row.team_id)
        return await _candidate_page(
            connection, statement, candidates_context(task_id), limit, cursor
        )
