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
from pm.modules.activity.enums import ActivityAction, Audience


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
    # Packet 159 (migration 0021): the risk/issue of a `risk_issue.*` history entry.
    Column("risk_issue_id", UUID(as_uuid=True), ForeignKey("risk_issue.id"), nullable=True),
    # ACT-01: safe before/after identifiers only, never titles or text.
    Column("details", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    CheckConstraint(
        f"action IN ({_values(ActivityAction)})",
        name="ck_activity_action",
    ),
    CheckConstraint(f"audience IN ({_values(Audience)})", name="ck_activity_audience"),
    CheckConstraint("action NOT LIKE 'task.%' OR task_id IS NOT NULL", name="ck_activity_task"),
    # Packet 150 (migration 0016): a project history entry names its project.
    CheckConstraint(
        "action NOT LIKE 'project.%' OR project_id IS NOT NULL", name="ck_activity_project"
    ),
    # Packet 159 (migration 0021): a risk/issue history entry names its risk/issue.
    CheckConstraint(
        "action NOT LIKE 'risk_issue.%' OR risk_issue_id IS NOT NULL",
        name="ck_activity_risk_issue",
    ),
    Index("ix_activity_task", "task_id", "occurred_at", "id"),
    # Packet 150 (spec 147 section g): the project history read of I4-04.
    Index("ix_activity_project", "project_id", "audience", "occurred_at", "id"),
    # Packet 159 (spec 147 section b): the risk/issue history read.
    Index("ix_activity_risk_issue", "risk_issue_id", "occurred_at", "id"),
)
