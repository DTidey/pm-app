"""Demo slice: the PR-02 project columns, the task and activity tables and the write grants
(packet 012).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-05

"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12: the demo slice creates projects and tasks and moves tasks. No DELETE: business records
# are never deleted (ARCHITECTURE.md 5.4). nextval() in the column defaults needs USAGE.
# `project` keeps SELECT, UPDATE from revision 0003.
RUNTIME_GRANTS = {
    "project": "INSERT",
    "task": "SELECT, INSERT, UPDATE",
    "project_display_number_seq": "USAGE",
    "task_display_number_seq": "USAGE",
    # Append-only (ACT-01, ARCHITECTURE.md 5.1): no UPDATE and no DELETE.
    "activity": "SELECT, INSERT",
}


def _timestamp(name: str) -> sa.Column[datetime]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def _user_ref(name: str) -> sa.Column[object]:
    return sa.Column(name, UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=False)


def _revision(name: str) -> sa.Column[int]:
    return sa.Column(name, sa.BigInteger, nullable=False, server_default=sa.text("1"))


def _add_project_columns() -> None:
    op.add_column("project", sa.Column("description", sa.Text, nullable=True))
    op.add_column("project", sa.Column("start_date", sa.Date, nullable=True))
    op.add_column("project", sa.Column("target_date", sa.Date, nullable=True))
    op.add_column(
        "project", sa.Column("priority", sa.Text, nullable=False, server_default="medium")
    )
    op.create_check_constraint(
        "ck_project_description",
        "project",
        "description IS NULL OR char_length(description) <= 20000",
    )
    op.create_check_constraint(
        "ck_project_dates",
        "project",
        "start_date IS NULL OR target_date IS NULL OR target_date >= start_date",
    )
    op.create_check_constraint(
        "ck_project_priority", "project", "priority IN ('low', 'medium', 'high')"
    )


def _create_task_table() -> None:
    op.execute("CREATE SEQUENCE task_display_number_seq AS bigint")
    op.create_table(
        "task",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "display_number",
            sa.BigInteger,
            nullable=False,
            unique=True,
            server_default=sa.text("nextval('task_display_number_seq')"),
        ),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("team_id", UUID(as_uuid=True), sa.ForeignKey("team.id"), nullable=False),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("project.id"), nullable=True),
        sa.Column("workflow_state", sa.Text, nullable=False, server_default="todo"),
        sa.Column("archived", sa.Boolean, nullable=False, server_default=sa.text("false")),
        _revision("detail_revision"),
        _revision("workflow_revision"),
        _revision("scope_revision"),
        _timestamp("state_entered_at"),
        sa.Column("project_board_rank", sa.Text(collation="C"), nullable=True),
        sa.Column("team_board_rank", sa.Text(collation="C"), nullable=False),
        _timestamp("created_at"),
        _user_ref("created_by"),
        _timestamp("updated_at"),
        _user_ref("updated_by"),
        sa.CheckConstraint(
            "btrim(title) <> '' AND char_length(title) <= 250", name="ck_task_title"
        ),
        sa.CheckConstraint(
            "description IS NULL OR char_length(description) <= 20000",
            name="ck_task_description",
        ),
        sa.CheckConstraint(
            "workflow_state IN ('todo', 'in_progress', 'blocked', 'done')",
            name="ck_task_workflow_state",
        ),
        sa.CheckConstraint(
            "(project_id IS NULL) = (project_board_rank IS NULL)", name="ck_task_project_rank"
        ),
    )
    # The sequence belongs to the column, so DROP TABLE also drops it.
    op.execute("ALTER SEQUENCE task_display_number_seq OWNED BY task.display_number")
    op.create_index(
        "ix_task_project_board",
        "task",
        ["project_id", "workflow_state", "project_board_rank", "id"],
    )
    op.create_index(
        "ix_task_team_board", "task", ["team_id", "workflow_state", "team_board_rank", "id"]
    )


def _create_activity_table() -> None:
    op.create_table(
        "activity",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _timestamp("occurred_at"),
        _user_ref("actor_id"),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("audience", sa.Text, nullable=False),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("task.id"), nullable=True),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("project.id"), nullable=True),
        sa.Column(
            "details",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.CheckConstraint(
            "action IN ('task.created', 'task.workflow_changed')", name="ck_activity_action"
        ),
        sa.CheckConstraint(
            "audience IN ('task_readers', 'project_readers',"
            " 'project_owner_and_administrators', 'administrators_only')",
            name="ck_activity_audience",
        ),
        sa.CheckConstraint(
            "action NOT LIKE 'task.%' OR task_id IS NOT NULL", name="ck_activity_task"
        ),
    )
    op.create_index("ix_activity_task", "activity", ["task_id", "occurred_at", "id"])


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    _add_project_columns()
    _create_task_table()
    _create_activity_table()
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    role = _runtime_role()
    if role is not None:
        # The task and activity grants go with the tables. The other two objects stay.
        op.execute(f"REVOKE INSERT ON project FROM {role}")
        op.execute(f"REVOKE USAGE ON project_display_number_seq FROM {role}")
    op.drop_index("ix_activity_task", table_name="activity")
    op.drop_table("activity")
    op.drop_index("ix_task_team_board", table_name="task")
    op.drop_index("ix_task_project_board", table_name="task")
    op.drop_table("task")  # also drops task_display_number_seq (OWNED BY)
    op.drop_constraint("ck_project_priority", "project", type_="check")
    op.drop_constraint("ck_project_dates", "project", type_="check")
    op.drop_constraint("ck_project_description", "project", type_="check")
    op.drop_column("project", "priority")
    op.drop_column("project", "target_date")
    op.drop_column("project", "start_date")
    op.drop_column("project", "description")
