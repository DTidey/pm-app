"""The manual RAG rating of a project (packet 154, the `0017` row of spec 147 section i, I4-04).

The columns `project.rag`, `rag_reason`, `rag_set_at` and `rag_set_by` hold the current entry
(P, ARCHITECTURE.md 5.1). `rag` is null for Not rated (DEC-62.11). The checks:
- `ck_project_rag`: `red`, `amber`, `green` or null
- `ck_project_rag_reason`: a nonblank reason of at most 500 characters (PR-02, DEC-62.11)
- `ck_project_rag_entry`: the reason, the time and the actor are all null or all set. A project
  returned to Not rated keeps a null `rag` with the reason, the time and the actor.
`ck_activity_action` adds `project.rag_changed`.

No grant: the runtime role already has UPDATE on `project` (revision 0005) and SELECT and INSERT
on `activity` (revision 0004).

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0017"
down_revision: str | Sequence[str] | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_ACTIONS = (
    "task.created",
    "task.workflow_changed",
    "task.edited",
    "task.team_changed",
    "task.assignee_added",
    "task.assignee_removed",
    "task.project_changed",
    "task.comment_added",
    "task.custom_values_changed",
    "task.custom_values_removed",
    "task.assignee_replaced",
    "project.edited",
    "project.lifecycle_changed",
)
NEW_ACTIONS = (*OLD_ACTIONS, "project.rag_changed")
RAG_REASON_MAX = 500
RAG_CHECK = "rag IS NULL OR rag IN ('red', 'amber', 'green')"
REASON_CHECK = (
    "rag_reason IS NULL"
    f" OR (btrim(rag_reason) <> '' AND char_length(rag_reason) <= {RAG_REASON_MAX})"
)
ENTRY_CHECK = "num_nonnulls(rag_reason, rag_set_at, rag_set_by) IN (0, 3)"


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def upgrade() -> None:
    op.add_column("project", sa.Column("rag", sa.Text(), nullable=True))
    op.add_column("project", sa.Column("rag_reason", sa.Text(), nullable=True))
    op.add_column("project", sa.Column("rag_set_at", sa.DateTime(timezone=True), nullable=True))
    setter = sa.Column("rag_set_by", UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=True)
    op.add_column("project", setter)
    op.create_check_constraint("ck_project_rag", "project", RAG_CHECK)
    op.create_check_constraint("ck_project_rag_reason", "project", REASON_CHECK)
    op.create_check_constraint("ck_project_rag_entry", "project", ENTRY_CHECK)
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))


def downgrade() -> None:
    # The RAG columns go with their checks and the foreign key. They hold only the current entry.
    # Every entry stays in `activity`, and the newest one is the current rating (PR-05).
    # NOT VALID: the `project.rag_changed` rows stay, so a downgrade deletes no history. The check
    # applies to new rows only (the pattern of revisions 0006, 0013, 0015 and 0016).
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
    op.drop_constraint("ck_project_rag_entry", "project", type_="check")
    op.drop_constraint("ck_project_rag_reason", "project", type_="check")
    op.drop_constraint("ck_project_rag", "project", type_="check")
    op.drop_column("project", "rag_set_by")
    op.drop_column("project", "rag_set_at")
    op.drop_column("project", "rag_reason")
    op.drop_column("project", "rag")
