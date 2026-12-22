"""Read the own inbox (NT-01-NT-03, AC-21), packet 031: one page newest first, and the unread
count.

Every row and the count join `visible_tasks()` of the actor (NT-02, AC-21). A row of a task that
the actor cannot read now shows nothing and counts nothing. The task and person labels come from
the current rows. No label is copied into a notification (NT-02). Only the actor's own rows are
read. Each read loads the actor inside its read snapshot (packet 039), so the access and the data
of one answer come from one state (POL-03).

Spec 025, section f, and DEC-45 build-plan condition 1: the order is `created_at` and `id`, newest
first. `created_at` is the start time of the writing transaction, so a late commit can sort below
rows that a client already loaded. The client refresh therefore reads the newest rows again from
the top, never "newer than" a loaded row (`web/src/useInbox.ts`).
"""

from __future__ import annotations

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
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.models import activity
from pm.modules.notifications.enums import InboxState, NotificationKind
from pm.modules.notifications.models import notification
from pm.modules.notifications.schemas import (
    NotificationItem,
    NotificationPage,
    NotificationTask,
    UnreadCount,
)
from pm.modules.tasks.enums import DISPLAY_PREFIX
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import UserRef
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.selectors import visible_tasks
from pm.policy.snapshot import actor_snapshot

# NT-01: the activity action of each notification kind. Packet 019 writes assignments.
# Packet 087 (spec 065 section c): a bulk replacement notifies the added person as an assignment.
# Packet 088 (DEC-42.3): a workflow-state change and a new comment.
KINDS = {
    ActivityAction.TASK_ASSIGNEE_ADDED.value: NotificationKind.ASSIGNMENT,
    ActivityAction.TASK_ASSIGNEE_REPLACED.value: NotificationKind.ASSIGNMENT,
    ActivityAction.TASK_WORKFLOW_CHANGED.value: NotificationKind.STATUS,
    ActivityAction.TASK_COMMENT_ADDED.value: NotificationKind.COMMENT,
}
# Packet 077 (spec 065 section c, tolerant reader): the actions that this image can show. A row of
# another action, for example a kind of a later image after a rollback, shows nothing, counts
# nothing and is never marked read, so it is still unread after the roll forward.
SUPPORTED_ACTIONS = sorted(KINDS)
# NT-03: newest first. `ix_notification_recipient` (recipient_id, created_at, id) serves it.
NEWEST_FIRST = (notification.c.created_at.desc(), notification.c.id.desc())


def authorize_inbox(actor: Actor) -> None:
    """AC-21: Contributors and administrators. A Portfolio viewer gets the normal 403."""
    if not authorize(actor, Action.INBOX_USE):
        raise ForbiddenError()


def own_visible(actor: Actor) -> Select[tuple[object, ...]]:
    """The IDs of the actor's own notifications whose task the actor can read now (NT-02)."""
    readable = visible_tasks(actor).with_only_columns(task.c.id)
    return select(notification.c.id).where(
        notification.c.recipient_id == actor.user_id,
        notification.c.task_id.in_(readable.scalar_subquery()),
    )


def own_supported(actor: Actor) -> Select[tuple[object, ...]]:
    """Packet 077: `own_visible()` limited to the rows whose activity action is in `KINDS`. The
    list, the unread count, the cursor anchors, Mark read and Mark all read all use this rule."""
    supported = select(activity.c.id).where(activity.c.action.in_(SUPPORTED_ACTIONS))
    return own_visible(actor).where(notification.c.activity_id.in_(supported.scalar_subquery()))


def inbox_rows(actor: Actor, state: InboxState) -> Select[tuple[object, ...]]:
    """The inbox rows with their current labels, joined to `visible_tasks()` of the actor."""
    readable = visible_tasks(actor).subquery("readable")
    statement = (
        select(
            notification.c.id,
            notification.c.created_at,
            notification.c.read_at,
            activity.c.action,
            # Packet 088: the destination state of the event. A later move does not change it.
            activity.c.details["to_state"].astext.label("to_state"),
            activity.c.actor_id,
            user.c.name.label("actor_name"),
            readable.c.id.label("task_id"),
            readable.c.display_number,
            readable.c.title,
        )
        .select_from(notification)
        .join(readable, readable.c.id == notification.c.task_id)
        .join(activity, activity.c.id == notification.c.activity_id)
        .join(user, user.c.id == activity.c.actor_id)
        .where(
            notification.c.recipient_id == actor.user_id,
            # The rule of own_supported(), written on the joins of this page. An IN over
            # own_supported() changes the plan that test_page_uses_the_recipient_index checks.
            # test_inbox_rows_match_own_supported keeps the two rules equal.
            activity.c.action.in_(SUPPORTED_ACTIONS),
        )
    )
    if state is InboxState.UNREAD:
        statement = statement.where(notification.c.read_at.is_(None))
    return statement


def _item(row: Any) -> NotificationItem:
    kind = KINDS[row.action]
    return NotificationItem(
        id=row.id,
        kind=kind,
        to_state=row.to_state if kind is NotificationKind.STATUS else None,
        created_at=row.created_at,
        read=row.read_at is not None,
        actor=UserRef(id=row.actor_id, name=row.actor_name),
        task=NotificationTask(
            id=row.task_id, display_id=f"{DISPLAY_PREFIX}{row.display_number}", title=row.title
        ),
    )


def cursor_context(state: InboxState) -> str:
    """The cursor context of one filter, so a cursor of the other filter does not decode."""
    return f"notifications:{state.value}"


async def _after(
    connection: AsyncConnection, actor: Actor, cursor: str, context: str
) -> tuple[Any, Any]:
    """The position of the cursor row. The row is one of the actor's own rows in any read state,
    so a row that was marked read during paging of the unread filter still anchors the next page.

    Round 2 (NT-02, AC-21): the anchor must also belong to a task that the actor can read now. A
    revoked anchor then gives the same 400 as a missing one, so the cursor does not disclose that
    a hidden notification still exists."""
    (key,) = key_parts(decode_cursor(cursor, context), 1)
    readable = own_supported(actor).where(notification.c.id == uuid_key(key)).subquery()
    anchor = (
        await connection.execute(
            select(notification.c.created_at, notification.c.id).where(
                notification.c.id.in_(select(readable.c.id))
            )
        )
    ).one_or_none()
    if anchor is None:
        raise InvalidCursorError()
    return anchor.created_at, anchor.id


def page_statement(
    actor: Actor, state: InboxState, limit: int, after: tuple[Any, Any] | None
) -> Select[tuple[object, ...]]:
    """One page plus one row, newest first, after the anchor position (created_at, id)."""
    page = inbox_rows(actor, state).order_by(*NEWEST_FIRST).limit(limit + 1)
    if after is not None:
        position = tuple_(notification.c.created_at, notification.c.id)
        page = page.where(position < tuple_(*after))
    return page


async def inbox_page(
    engine: AsyncEngine, actor: Actor, state: InboxState, limit: int, cursor: str | None
) -> NotificationPage:
    context = cursor_context(state)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        authorize_inbox(actor)
        after = None if cursor is None else await _after(connection, actor, cursor, context)
        page = page_statement(actor, state, limit, after)
        counted = select(func.count()).select_from(inbox_rows(actor, state).subquery())
        total = int(await connection.scalar(counted) or 0)
        rows = (await connection.execute(page)).all()
    shown = rows[:limit]
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    return NotificationPage(
        items=[_item(row) for row in shown], total=total, next_cursor=next_cursor
    )


async def unread_count(engine: AsyncEngine, actor: Actor) -> UnreadCount:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        authorize_inbox(actor)
        unread = own_supported(actor).where(notification.c.read_at.is_(None))
        counted = select(func.count()).select_from(unread.subquery())
        return UnreadCount(unread=int(await connection.scalar(counted) or 0))
