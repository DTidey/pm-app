"""The task archive and restore actions (packet 157, the `0021` row of spec 147 section i, I4-12a).

`ck_activity_action` adds `task.archived` and `task.restored` (ACT-01). Nothing else changes.

The revision number follows the merge order (the `0005` rule): spec 147 names the row `0021`, and
packet 155 merged first with `0018`. So this revision is `0019` on `0018`. Revision `0018` does
not change `ck_activity_action`, so the old action list is the list of revision `0017`.

No grant: the runtime role already has UPDATE on `task` (revision 0004) and SELECT and INSERT on
`activity` (revision 0004).

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-30

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0019"
down_revision: str | Sequence[str] | None = "0018"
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
)
NEW_ACTIONS = (*OLD_ACTIONS, "task.archived", "task.restored")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def upgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))


def downgrade() -> None:
    # NOT VALID: the `task.archived` and `task.restored` rows stay, so a downgrade deletes no
    # history. The check applies to new rows only (the pattern of revisions 0006, 0013 and 0015 to
    # 0017). The archive flags of the tasks stay: older images leave archived tasks out of every
    # read (spec 147 section i, rollback floors).
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
