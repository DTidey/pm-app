"""Task detail: assignees, notification records and the new activity actions (packet 019).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-07

"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12: assignees are added and removed. A removal deletes the row, and the activity keeps the
# history (ACT-01). Notification records are only written so far: no route reads or marks them.
RUNTIME_GRANTS = {
    "task_assignment": "SELECT, INSERT, DELETE",
    "notification": "SELECT, INSERT",
}

OLD_ACTIONS = ("task.created", "task.workflow_changed")
NEW_ACTIONS = (
    *OLD_ACTIONS,
    "task.edited",
    "task.team_changed",
    "task.assignee_added",
    "task.assignee_removed",
)


def _timestamp(name: str) -> sa.Column[datetime]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def _reference(name: str, target: str, *, primary_key: bool = False) -> sa.Column[object]:
    reference = sa.ForeignKey(f"{target}.id")
    return sa.Column(name, UUID(as_uuid=True), reference, primary_key=primary_key, nullable=False)


def _action_check(actions: tuple[str, ...]) -> str:
    return "action IN (" + ", ".join(f"'{action}'" for action in actions) + ")"


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.create_table(
        "task_assignment",
        _reference("task_id", "task", primary_key=True),
        _reference("user_id", "user", primary_key=True),
        _timestamp("created_at"),
        _reference("created_by", "user"),
    )
    op.create_index("ix_task_assignment_user", "task_assignment", ["user_id"])
    op.create_table(
        "notification",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _reference("recipient_id", "user"),
        _reference("task_id", "task"),
        _reference("activity_id", "activity"),
        _timestamp("created_at"),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("recipient_id", "activity_id", name="uq_notification_recipient_event"),
    )
    op.create_index(
        "ix_notification_recipient", "notification", ["recipient_id", "created_at", "id"]
    )
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _action_check(NEW_ACTIONS))
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    # The grants go with the tables.
    op.drop_index("ix_notification_recipient", table_name="notification")
    op.drop_table("notification")
    op.drop_index("ix_task_assignment_user", table_name="task_assignment")
    op.drop_table("task_assignment")
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    # NOT VALID: the rows of the new actions stay, so a downgrade deletes no history. The check
    # applies to new rows only.
    check = _action_check(OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
