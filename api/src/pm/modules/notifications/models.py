"""The notification table (ARCHITECTURE.md 5.1, NT-02). Protected: only `pm.policy` and the module
services import this module (import-linter, ARCHITECTURE.md 4.5).

NT-02: store the recipient, the task and event identifiers, the created time and the read time.
No label, title or text is copied. The event is the activity row of the business event, and the
(recipient, event) pair is unique.
"""

from __future__ import annotations

from sqlalchemy import Column, DateTime, ForeignKey, Index, Table, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from pm.auth.models import metadata

notification = Table(
    "notification",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("recipient_id", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Column("task_id", UUID(as_uuid=True), ForeignKey("task.id"), nullable=False),
    Column("activity_id", UUID(as_uuid=True), ForeignKey("activity.id"), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("read_at", DateTime(timezone=True), nullable=True),
    UniqueConstraint("recipient_id", "activity_id", name="uq_notification_recipient_event"),
    # The inbox of a later packet pages by newest first (NT-03).
    Index("ix_notification_recipient", "recipient_id", "created_at", "id"),
)
