"""Task comments, the discussion revision and the activity action `task.comment_added` (packet
077, spec 065 section i).

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-21

"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# ARCHITECTURE.md 5.4 (P): comments are hidden, not deleted, so the runtime role gets no DELETE.
# The new `task` column needs no grant: revision 0004 grants SELECT, INSERT and UPDATE on `task`.
RUNTIME_GRANTS = {"task_comment": "SELECT, INSERT, UPDATE"}
BODY_MAX = 10000  # DEC-52.13 (C): the comment body limit of 01-work-management, section 12.1
# Round 2: a body of only spaces, tabs, line breaks, form feeds or vertical tabs is blank, as for
# the API. One-argument btrim() removes spaces only.
# Round 3: PostgreSQL has no \v escape, so the vertical tab is the octal escape \013.
BLANK = r"E' \t\n\r\f\013'"

OLD_ACTIONS = (
    "task.created",
    "task.workflow_changed",
    "task.edited",
    "task.team_changed",
    "task.assignee_added",
    "task.assignee_removed",
    "task.project_changed",
)
NEW_ACTIONS = (*OLD_ACTIONS, "task.comment_added")


def _timestamp(name: str, *, nullable: bool = False) -> sa.Column[datetime]:
    default = None if nullable else sa.func.now()
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable, server_default=default)


def _reference(name: str, target: str, *, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(name, UUID(as_uuid=True), sa.ForeignKey(f"{target}.id"), nullable=nullable)


def _action_check(actions: tuple[str, ...]) -> str:
    return "action IN (" + ", ".join(f"'{action}'" for action in actions) + ")"


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.create_table(
        "task_comment",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _reference("task_id", "task"),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False, server_default=sa.text("1")),
        _timestamp("created_at"),
        _reference("created_by", "user"),
        _timestamp("edited_at", nullable=True),
        sa.Column("hidden", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        _timestamp("hidden_at", nullable=True),
        _reference("hidden_by", "user", nullable=True),
        _timestamp("updated_at"),
        _reference("updated_by", "user"),
        sa.CheckConstraint(
            f"btrim(body, {BLANK}) <> '' AND char_length(body) <= {BODY_MAX}",
            name="ck_task_comment_body",
        ),
    )
    op.create_index("ix_task_comment_task", "task_comment", ["task_id", "created_at", "id"])
    # The pattern of revision 0010: a constant default needs no table rewrite.
    op.add_column(
        "task",
        sa.Column(
            "discussion_revision", sa.BigInteger(), nullable=False, server_default=sa.text("1")
        ),
    )
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _action_check(NEW_ACTIONS))
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    # Spec 065 section i: a downgrade drops the comments. The runbook allows an image rollback
    # only, once comments exist. The grants go with the table.
    op.drop_index("ix_task_comment_task", table_name="task_comment")
    op.drop_table("task_comment")
    op.drop_column("task", "discussion_revision")
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    # NOT VALID: the rows of the new action stay, so a downgrade deletes no history. The check
    # applies to new rows only (the pattern of revisions 0006 and 0009).
    check = _action_check(OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
