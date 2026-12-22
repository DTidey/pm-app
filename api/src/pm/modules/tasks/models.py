"""The task table (ARCHITECTURE.md 5.1 and 5.3). Protected: only `pm.policy` and
`pm.modules.*.service` import this module (import-linter, ARCHITECTURE.md 4.5).

Packet 012 builds the columns of the demo slice. Custom values come with later packets.
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Sequence,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from pm.auth.models import metadata
from pm.modules.tasks.enums import DESCRIPTION_MAX, TASK_TITLE_MAX, WorkflowState

display_number_sequence = Sequence("task_display_number_seq", metadata=metadata)

_STATES = ", ".join(f"'{state.value}'" for state in WorkflowState)


def _revision(name: str) -> Column[int]:
    return Column(name, BigInteger, nullable=False, server_default=text("1"))


task = Table(
    "task",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "display_number",
        BigInteger,
        nullable=False,
        unique=True,
        server_default=display_number_sequence.next_value(),
    ),
    Column("title", Text, nullable=False),
    Column("description", Text, nullable=True),
    # TK-02: exactly one responsible team. Zero or one project (AC-15).
    Column("team_id", UUID(as_uuid=True), ForeignKey("team.id"), nullable=False),
    Column("project_id", UUID(as_uuid=True), ForeignKey("project.id"), nullable=True),
    Column("workflow_state", Text, nullable=False, server_default=WorkflowState.TODO.value),
    Column("archived", Boolean, nullable=False, server_default=text("false")),
    # CON-01: detail edits, narrow moves and project/team/archive changes have separate revisions.
    _revision("detail_revision"),
    _revision("workflow_revision"),
    _revision("scope_revision"),
    # DEC-45.9 (packet 030): every change of what the task page shows raises it under the task
    # row lock, so it rises in commit order. RT-03 compares it; `If-Match` stays on detail_revision.
    _revision("change_revision"),
    # Packet 077 (spec 065 section b): every comment add, edit, hide and unhide raises it under the
    # task row lock. The project-link preview token binds it (AT-105).
    _revision("discussion_revision"),
    Column("state_entered_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    # ARCHITECTURE.md 5.3: server-only fractional-index keys, compared byte by byte.
    Column("project_board_rank", Text(collation="C"), nullable=True),
    Column("team_board_rank", Text(collation="C"), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("created_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    # Packet 084 (spec 065 section f, ARCHITECTURE.md 5.2): the values keyed by field key. An
    # absent key means empty. I3-12 writes them.
    Column("custom_values", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    CheckConstraint(
        f"btrim(title) <> '' AND char_length(title) <= {TASK_TITLE_MAX}", name="ck_task_title"
    ),
    CheckConstraint(
        f"description IS NULL OR char_length(description) <= {DESCRIPTION_MAX}",
        name="ck_task_description",
    ),
    CheckConstraint(f"workflow_state IN ({_STATES})", name="ck_task_workflow_state"),
    # Only project tasks are on a project board.
    CheckConstraint(
        "(project_id IS NULL) = (project_board_rank IS NULL)", name="ck_task_project_rank"
    ),
    Index("ix_task_project_board", "project_id", "workflow_state", "project_board_rank", "id"),
    Index("ix_task_team_board", "team_id", "workflow_state", "team_board_rank", "id"),
    # Packet 084 (P, ARCHITECTURE.md 5.2): select, multi-select, person and checkbox filters.
    Index(
        "ix_task_custom_values",
        "custom_values",
        postgresql_using="gin",
        postgresql_ops={"custom_values": "jsonb_path_ops"},
    ),
)

# Packet 019 (TK-03, ARCHITECTURE.md 5.1): the unique (task, user) pair of equal assignees, with no
# lead flag. A removal deletes the row. The activity keeps the history (ACT-01).
task_assignment = Table(
    "task_assignment",
    metadata,
    Column("task_id", UUID(as_uuid=True), ForeignKey("task.id"), primary_key=True),
    Column("user_id", UUID(as_uuid=True), ForeignKey("user.id"), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("created_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Index("ix_task_assignment_user", "user_id"),
)
