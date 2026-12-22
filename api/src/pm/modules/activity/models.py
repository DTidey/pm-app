"""The activity table (ARCHITECTURE.md 5.1). Append-only: the runtime role has INSERT and SELECT
only. Protected: only `pm.policy` and `pm.modules.*.service` import this module (import-linter,
ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from pm.auth.models import metadata
from pm.modules.activity.enums import RESERVED_ACTIONS, ActivityAction, Audience


def _values(enum: type[ActivityAction] | type[Audience]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


activity = Table(
    "activity",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    # ACT-01: server time. now() is the time of the transaction that makes the change.
    Column("occurred_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("actor_id", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Column("action", Text, nullable=False),
    Column("audience", Text, nullable=False),
    Column("task_id", UUID(as_uuid=True), ForeignKey("task.id"), nullable=True),
    Column("project_id", UUID(as_uuid=True), ForeignKey("project.id"), nullable=True),
    # ACT-01: safe before/after identifiers only, never titles or text.
    Column("details", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    CheckConstraint(
        f"action IN ({_values(ActivityAction)}, {', '.join(map(repr, RESERVED_ACTIONS))})",
        name="ck_activity_action",
    ),
    CheckConstraint(f"audience IN ({_values(Audience)})", name="ck_activity_audience"),
    CheckConstraint("action NOT LIKE 'task.%' OR task_id IS NOT NULL", name="ck_activity_task"),
    Index("ix_activity_task", "task_id", "occurred_at", "id"),
)
