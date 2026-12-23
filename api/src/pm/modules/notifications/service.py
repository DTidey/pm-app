"""Write notification records (NT-01, NT-02) inside the caller's transaction (packet 019).

The caller writes the business change, its activity event and the notification in one
transaction, so all commit or none does.

Packet 088 (spec 065 section c): `record_task_notifications()` is the one writer. It serves the
assignment (packet 019, through `record_assignment_notification()`), the workflow-state change and
the new comment. `assignee_recipients()` gives the recipients of a state change and a comment: the
current eligible assignees, minus the actor (NT-01).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import user
from pm.live.enums import EventType
from pm.live.outbox import OutboxEvents
from pm.modules.notifications.models import notification
from pm.modules.tasks.models import task_assignment
from pm.policy.selectors import eligible_assignees


async def record_task_notifications(
    connection: AsyncConnection,
    *,
    recipients: Iterable[uuid.UUID],
    task_id: uuid.UUID,
    activity_id: uuid.UUID,
    events: OutboxEvents | None = None,
) -> list[uuid.UUID]:
    """One row for each recipient, in ID order. The unique (recipient, event) pair stops a copy
    (NT-02). Returns the recipients of the new rows. With `events`, each new row also writes
    `notifications.changed` on the recipient's `user` topic (RT-04)."""
    people = sorted(set(recipients))
    if not people:
        return []
    statement = (
        insert(notification)
        .values(
            [
                {
                    "id": uuid.uuid7(),
                    "recipient_id": person,
                    "task_id": task_id,
                    "activity_id": activity_id,
                }
                for person in people
            ]
        )
        .on_conflict_do_nothing(constraint="uq_notification_recipient_event")
        .returning(notification.c.recipient_id)
    )
    added = sorted((await connection.execute(statement)).scalars())
    if events is not None:
        for person in added:
            events.add(EventType.NOTIFICATIONS_CHANGED, {"user_id": person, "task_id": task_id})
    return added


async def record_assignment_notification(
    connection: AsyncConnection,
    *,
    recipient_id: uuid.UUID,
    task_id: uuid.UUID,
    activity_id: uuid.UUID,
) -> None:
    """NT-01: notify a newly added assignee. The caller adds the live event."""
    await record_task_notifications(
        connection, recipients=[recipient_id], task_id=task_id, activity_id=activity_id
    )


async def assignee_recipients(
    connection: AsyncConnection, actor_id: uuid.UUID, row: Any
) -> list[uuid.UUID]:
    """NT-01: the current eligible assignees of the task, minus the actor. C (TK-03.P, ON-02,
    AC-17): the stored assignees who are eligible in the task's scope now, through
    `eligible_assignees()`. A stored assignee who lost access, a suspended user, a Portfolio
    viewer and a member who left the team of an operational task get nothing."""
    eligible = eligible_assignees(row.project_id, row.team_id).with_only_columns(user.c.id)
    statement = (
        select(task_assignment.c.user_id)
        .where(
            task_assignment.c.task_id == row.id,
            task_assignment.c.user_id != actor_id,
            task_assignment.c.user_id.in_(eligible.order_by(None).scalar_subquery()),
        )
        .order_by(task_assignment.c.user_id)
    )
    return list((await connection.execute(statement)).scalars())


async def notify_assignees(
    connection: AsyncConnection,
    events: OutboxEvents,
    *,
    actor_id: uuid.UUID,
    row: Any,
    activity_id: uuid.UUID,
) -> list[uuid.UUID]:
    """NT-01, DEC-42.3: a workflow-state change or a new comment notifies the current eligible
    assignees other than the actor, in the transaction of the event. `row` is the locked task
    with its scope after the change. Returns the recipients of the new rows."""
    recipients = await assignee_recipients(connection, actor_id, row)
    return await record_task_notifications(
        connection, recipients=recipients, task_id=row.id, activity_id=activity_id, events=events
    )
