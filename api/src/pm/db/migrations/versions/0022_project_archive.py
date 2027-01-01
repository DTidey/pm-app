"""The project archive actions and the project archive event (packet 166, the `0022` row of spec
147 section i, I4-12b).

`ck_activity_action` adds `project.archived` and `project.restored` (DEC-62.12).
`ck_outbox_event_type` adds `project.archive_changed` (spec 147 section h, Decision 8).

No grant: revision 0004 grants SELECT and INSERT on `activity`, revision 0007 grants the outbox
rights, and the runtime role already updates `project` and `task`.

Revision 0022 is on 0020 of packet 158, the head of main (the chain is 0019, 0021, 0020). The old
action list is the new list of revision 0020. The old event type list is the new list of revision
0016: no later revision changed `ck_outbox_event_type`.

Revision ID: 0022
Revises: 0020
Create Date: 2026-12-31

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0022"
down_revision: str | Sequence[str] | None = "0020"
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
)
NEW_ACTIONS = (*OLD_ACTIONS, "project.archived", "project.restored")
OLD_EVENT_TYPES = (
    "column.changed",
    "task.left_board",
    "task.changed",
    "notifications.changed",
    "access.changed",
    "field.change_requested",
    "field.values_changed",
    "project.changed",
)
NEW_EVENT_TYPES = (*OLD_EVENT_TYPES, "project.archive_changed")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def upgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))
    op.drop_constraint("ck_outbox_event_type", "outbox", type_="check")
    op.create_check_constraint("ck_outbox_event_type", "outbox", _in("event_type", NEW_EVENT_TYPES))


def downgrade() -> None:
    # NOT VALID: the rows of the new actions and the new event type stay, so a downgrade deletes no
    # history. The checks apply to new rows only (the pattern of revisions 0006, 0013, 0015 and
    # 0016).
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
    op.drop_constraint("ck_outbox_event_type", "outbox", type_="check")
    check = _in("event_type", OLD_EVENT_TYPES)
    op.execute(f"ALTER TABLE outbox ADD CONSTRAINT ck_outbox_event_type CHECK ({check}) NOT VALID")
