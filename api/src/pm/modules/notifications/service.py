"""Write notification records (NT-01, NT-02) inside the caller's transaction (packet 019).

The caller writes the business change, its activity event and the notification in one
transaction, so all commit or none does. Delivery (RT-04) and the inbox (NT-03) come later.
"""

from __future__ import annotations

import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.notifications.models import notification


async def record_assignment_notification(
    connection: AsyncConnection,
    *,
    recipient_id: uuid.UUID,
    task_id: uuid.UUID,
    activity_id: uuid.UUID,
) -> None:
    """NT-01: notify a newly added assignee. The unique (recipient, event) pair stops a copy."""
    statement = (
        insert(notification)
        .values(
            id=uuid.uuid7(),
            recipient_id=recipient_id,
            task_id=task_id,
            activity_id=activity_id,
        )
        .on_conflict_do_nothing(constraint="uq_notification_recipient_event")
    )
    await connection.execute(statement)
