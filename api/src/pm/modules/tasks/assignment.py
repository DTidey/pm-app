"""What one new assignment writes, shared by the assignee add (packet 019) and the task create
with assignees (packet 045, KX-06).

Packet 041 wrote the `user` row lock in `assignees.py`. Packet 045 moved it here unchanged, so
both writes take the DEC-29.4 step 5 `user` locks with one statement.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import user
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import assignee_details, record_task_activity
from pm.modules.notifications.service import record_assignment_notification
from pm.policy.actor import Actor


async def lock_users(connection: AsyncConnection, user_ids: set[uuid.UUID]) -> None:
    """DEC-29.4 step 5 (packet 041): the `task_assignment` insert checks two foreign keys to
    `user`, and each check takes FOR KEY SHARE in constraint order, not in ID order. Lock the
    rows first, in one statement in ID order, so the checks find them already held."""
    await connection.execute(
        select(user.c.id)
        .where(user.c.id.in_(user_ids))
        .order_by(user.c.id)
        .with_for_update(read=True, key_share=True)
    )


async def record_assignment(
    connection: AsyncConnection,
    actor: Actor,
    task_id: uuid.UUID,
    project_id: uuid.UUID | None,
    user_id: uuid.UUID,
) -> bool:
    """The `task.assignee_added` activity (ACT-01) and the notification of a person other than
    the actor (NT-01). True when it wrote a notification: the caller adds its live event."""
    event_id = await record_task_activity(
        connection,
        actor_id=actor.user_id,
        action=ActivityAction.TASK_ASSIGNEE_ADDED,
        task_id=task_id,
        project_id=project_id,
        details=assignee_details(user_id),
    )
    if user_id == actor.user_id:  # NT-01: omit the actor
        return False
    await record_assignment_notification(
        connection, recipient_id=user_id, task_id=task_id, activity_id=event_id
    )
    return True
