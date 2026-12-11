"""Project-link change: the new activity action `task.project_changed` (packet 043).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-11

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# ACT-01: the runtime role already has INSERT on `activity` and UPDATE on `task` (revision 0004),
# so the revision grants nothing.
OLD_ACTIONS = (
    "task.created",
    "task.workflow_changed",
    "task.edited",
    "task.team_changed",
    "task.assignee_added",
    "task.assignee_removed",
)
NEW_ACTIONS = (*OLD_ACTIONS, "task.project_changed")


def _action_check(actions: tuple[str, ...]) -> str:
    return "action IN (" + ", ".join(f"'{action}'" for action in actions) + ")"


def upgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _action_check(NEW_ACTIONS))


def downgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    # NOT VALID: the rows of the new action stay, so a downgrade deletes no history. The check
    # applies to new rows only (the pattern of revision 0006).
    check = _action_check(OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
