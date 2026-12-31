"""Risks and issues and their revisions (packet 159, the `0019` row of spec 147 section i, I4-07).

Spec 147 section i numbers this row `0019`. Revision numbers follow the merge order (the `0005`
rule), and packets 157 and 158 hold `0019` and `0020`. So this revision is `0021`. Packet 157
merged first, so it is on `0019`, the head of main at the merge. Revision `0019` adds
`task.archived` and `task.restored` to `ck_activity_action`, so the old action list is the list of
revision `0019`.

Tables `risk_issue` and `risk_issue_revision`, the sequence `risk_issue_display_number_seq` of the
`RI-` display IDs (DEC-27(7), AT-98), the checks of kind, status, title and the text limits
(DEC-10, DEC-62.11), and the index `ix_risk_issue_project` on (`project_id`, `withdrawn`,
`status`). The column `activity.risk_issue_id` with `ck_activity_risk_issue` and
`ix_activity_risk_issue`. `ck_activity_action` adds the `risk_issue.*` actions.

Grants: SELECT, INSERT and UPDATE on `risk_issue` (a withdrawal keeps the row, so no DELETE),
SELECT and INSERT on `risk_issue_revision` (append-only, PUB-01), USAGE on the sequence for
nextval() in the column default. No `custom_values` column: I4-15b adds it.

Revision ID: 0021
Revises: 0019
Create Date: 2026-12-30

"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0021"
down_revision: str | Sequence[str] | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RUNTIME_GRANTS = {
    "risk_issue": "SELECT, INSERT, UPDATE",
    "risk_issue_revision": "SELECT, INSERT",
    "risk_issue_display_number_seq": "USAGE",
}
TITLE_MAX = 250  # DEC-62.11 (C): 01-work-management, section 12.1
DESCRIPTION_MAX = 20000
ACTION_NOTES_MAX = 10000
# A title of only spaces, tabs, line breaks, form feeds or vertical tabs is blank, as for comments
# (revision 0011). PostgreSQL has no \v escape, so the vertical tab is the octal escape \013.
BLANK = r"E' \t\n\r\f\013'"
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
)
NEW_ACTIONS = (
    *OLD_ACTIONS,
    "risk_issue.created",
    "risk_issue.edited",
    "risk_issue.corrected",
    "risk_issue.withdrawn",
    "risk_issue.restored",
)
RISK_ISSUE_CHECK = "action NOT LIKE 'risk_issue.%' OR risk_issue_id IS NOT NULL"


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def _timestamp(name: str, *, nullable: bool = False) -> sa.Column[datetime]:
    default = None if nullable else sa.func.now()
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable, server_default=default)


def _reference(name: str, target: str, *, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(name, UUID(as_uuid=True), sa.ForeignKey(f"{target}.id"), nullable=nullable)


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def _risk_issue_checks() -> list[sa.CheckConstraint]:
    return [
        sa.CheckConstraint("kind IN ('risk', 'issue')", name="ck_risk_issue_kind"),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'closed')", name="ck_risk_issue_status"
        ),
        sa.CheckConstraint(
            f"btrim(title, {BLANK}) <> '' AND char_length(title) <= {TITLE_MAX}",
            name="ck_risk_issue_title",
        ),
        sa.CheckConstraint(
            f"description IS NULL OR char_length(description) <= {DESCRIPTION_MAX}",
            name="ck_risk_issue_description",
        ),
        sa.CheckConstraint(
            f"action_notes IS NULL OR char_length(action_notes) <= {ACTION_NOTES_MAX}",
            name="ck_risk_issue_action_notes",
        ),
    ]


def _create_risk_issue() -> None:
    op.execute("CREATE SEQUENCE risk_issue_display_number_seq AS bigint")
    op.create_table(
        "risk_issue",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _reference("project_id", "project"),
        sa.Column(
            "display_number",
            sa.BigInteger(),
            nullable=False,
            unique=True,
            server_default=sa.text("nextval('risk_issue_display_number_seq')"),
        ),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        _reference("responsible_person_id", "user", nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default="open"),
        sa.Column("action_notes", sa.Text(), nullable=True),
        sa.Column("withdrawn", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        _timestamp("withdrawn_at", nullable=True),
        _reference("withdrawn_by", "user", nullable=True),
        _timestamp("edited_at", nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False, server_default=sa.text("1")),
        _timestamp("created_at"),
        _reference("created_by", "user"),
        _timestamp("updated_at"),
        _reference("updated_by", "user"),
        *_risk_issue_checks(),
    )
    # The sequence belongs to the column, so DROP TABLE also drops it.
    op.execute("ALTER SEQUENCE risk_issue_display_number_seq OWNED BY risk_issue.display_number")
    op.create_index("ix_risk_issue_project", "risk_issue", ["project_id", "withdrawn", "status"])


def upgrade() -> None:
    _create_risk_issue()
    op.create_table(
        "risk_issue_revision",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _reference("risk_issue_id", "risk_issue"),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("action_notes", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        _reference("actor_id", "user"),
        _timestamp("occurred_at"),
    )
    op.add_column("activity", _reference("risk_issue_id", "risk_issue", nullable=True))
    op.create_check_constraint("ck_activity_risk_issue", "activity", RISK_ISSUE_CHECK)
    op.create_index("ix_activity_risk_issue", "activity", ["risk_issue_id", "occurred_at", "id"])
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    # Spec 147 section i: a downgrade of this row deletes data. It drops the risks/issues and
    # their revisions, so it also deletes their history entries: without `risk_issue_id` they name
    # no record, and they would fail `ck_activity_risk_issue` at the next upgrade. The runbook
    # allows an image rollback only, once a risk/issue exists. The grants go with the tables.
    op.execute("DELETE FROM activity WHERE risk_issue_id IS NOT NULL")
    # NOT VALID, as the pattern of revisions 0006, 0013, 0015, 0016, 0017 and 0019: the check
    # applies to new rows only.
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
    op.drop_index("ix_activity_risk_issue", table_name="activity")
    op.drop_constraint("ck_activity_risk_issue", "activity", type_="check")
    op.drop_column("activity", "risk_issue_id")
    op.drop_table("risk_issue_revision")
    op.drop_index("ix_risk_issue_project", table_name="risk_issue")
    op.drop_table("risk_issue")  # also drops risk_issue_display_number_seq (OWNED BY)
