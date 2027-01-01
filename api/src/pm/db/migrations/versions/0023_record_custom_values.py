"""Custom values on projects and risks/issues (packet 168, the `0023` row of spec 147 section i,
I4-15b).

- `project.custom_values` and `risk_issue.custom_values`: `JSONB NOT NULL DEFAULT '{}'`, the
  encoding of `task.custom_values` (CF-02, P ARCHITECTURE.md 5.2). A constant default needs no
  table rewrite (the pattern of revisions 0010, 0011 and 0012).
- GIN indexes `ix_project_custom_values` and `ix_risk_issue_custom_values` with
  `jsonb_path_ops`, as `ix_task_custom_values` of revision 0012.
- `ck_activity_action` adds `project.custom_values_changed` and
  `risk_issue.custom_values_changed` (CF-12).

No grant: the runtime role already has SELECT, INSERT and UPDATE on `project` and `risk_issue`,
and SELECT and INSERT on `activity`. The old action list is the new list of revision 0022.

A downgrade drops both columns and so deletes the values (spec 147 section i: the runbook allows
image rollbacks only). It restores the older action check as NOT VALID, so it deletes no history.

Revision ID: 0023
Revises: 0022
Create Date: 2027-01-01

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "0023"
down_revision: str | Sequence[str] | None = "0022"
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
    "project.rag_changed",
    "task.archived",
    "task.restored",
    "risk_issue.created",
    "risk_issue.edited",
    "risk_issue.corrected",
    "risk_issue.withdrawn",
    "risk_issue.restored",
    "project.grant_added",
    "project.grant_removed",
    "project.visibility_changed",
    "project.owner_changed",
    "project.archived",
    "project.restored",
)
NEW_ACTIONS = (*OLD_ACTIONS, "project.custom_values_changed", "risk_issue.custom_values_changed")
TABLES = ("project", "risk_issue")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def upgrade() -> None:
    for table in TABLES:
        op.add_column(
            table,
            sa.Column(
                "custom_values", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")
            ),
        )
        op.create_index(
            f"ix_{table}_custom_values",
            table,
            ["custom_values"],
            postgresql_using="gin",
            postgresql_ops={"custom_values": "jsonb_path_ops"},
        )
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))


def downgrade() -> None:
    # NOT VALID: the rows of the new actions stay, so a downgrade deletes no history. The check
    # applies to new rows only (the pattern of revisions 0006, 0013, 0015 and 0016).
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
    for table in reversed(TABLES):
        op.drop_index(f"ix_{table}_custom_values", table_name=table)
        op.drop_column(table, "custom_values")
