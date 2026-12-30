"""The project history actions and the project change event (packet 150, the `0016` row of spec
147 section i, I4-01).

`ck_activity_action` adds `project.edited` and `project.lifecycle_changed`. The new check
`ck_activity_project`: a `project.*` action needs a `project_id`. The new index
`ix_activity_project` on (`project_id`, `audience`, `occurred_at`, `id`) serves the project
history read of I4-04. `ck_outbox_event_type` adds `project.changed`.

No grant: revision 0004 grants SELECT and INSERT on `activity`, and revision 0007 grants the
outbox rights.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-30

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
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
)
NEW_ACTIONS = (*OLD_ACTIONS, "project.edited", "project.lifecycle_changed")
OLD_EVENT_TYPES = (
    "column.changed",
    "task.left_board",
    "task.changed",
    "notifications.changed",
    "access.changed",
    "field.change_requested",
    "field.values_changed",
)
NEW_EVENT_TYPES = (*OLD_EVENT_TYPES, "project.changed")
PROJECT_CHECK = "action NOT LIKE 'project.%' OR project_id IS NOT NULL"


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def upgrade() -> None:
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))
    op.create_check_constraint("ck_activity_project", "activity", PROJECT_CHECK)
    op.create_index(
        "ix_activity_project", "activity", ["project_id", "audience", "occurred_at", "id"]
    )
    op.drop_constraint("ck_outbox_event_type", "outbox", type_="check")
    op.create_check_constraint("ck_outbox_event_type", "outbox", _in("event_type", NEW_EVENT_TYPES))


def downgrade() -> None:
    # NOT VALID: the rows of the new action and event type stay, so a downgrade deletes no
    # history. The checks apply to new rows only (the pattern of revisions 0006, 0013 and 0015).
    op.drop_index("ix_activity_project", table_name="activity")
    op.drop_constraint("ck_activity_project", "activity", type_="check")
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
    op.drop_constraint("ck_outbox_event_type", "outbox", type_="check")
    check = _in("event_type", OLD_EVENT_TYPES)
    op.execute(f"ALTER TABLE outbox ADD CONSTRAINT ck_outbox_event_type CHECK ({check}) NOT VALID")
