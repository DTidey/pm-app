"""The activity action of a bulk assignee replacement (packet 087, the `0012` row of spec 065
section i).

Spec 065 proposes `0012` for I3-09. Revision numbers follow the merge order (the `0005` rule).
Main ends at `0012` (packet 084), so this migration is `0013`. It adds `task.assignee_replaced`
to `ck_activity_action` and nothing else. No grant: revision 0004 grants SELECT and INSERT on
`activity` to the runtime role.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-22

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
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
)
NEW_ACTIONS = (*OLD_ACTIONS, "task.assignee_replaced")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def upgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))


def downgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    # NOT VALID: the rows of the new action stay, so a downgrade deletes no history. The check
    # applies to new rows only (the pattern of revisions 0006, 0009, 0011 and 0012).
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
