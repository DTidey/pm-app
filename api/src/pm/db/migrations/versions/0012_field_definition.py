"""Field definitions, task custom values, project card fields and the custom value activity actions
(packet 084, the `0013` row of spec 065 section i).

Spec 065 proposes `0013` for I3-11. Revision numbers follow the merge order (the `0005` rule).
Main ends at `0011`, so this migration is `0012`.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-22

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision: str = "0012"
down_revision: str | Sequence[str] | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# CF-09 (C): definitions are never hard-deleted, so the runtime role gets no DELETE on
# `field_definition`. Spec 065 section d: the administrator audit read route needs SELECT on
# `admin_audit` (INSERT only since 0005). The new `task` and `project` columns need no grant:
# revisions 0003 and 0004 grant SELECT, INSERT and UPDATE on both tables.
RUNTIME_GRANTS = {"field_definition": "SELECT, INSERT, UPDATE", "admin_audit": "SELECT"}

TIERS = ("organisation", "project")
RECORD_TYPES = ("project", "task", "risk_issue")
TYPES = (
    "text",
    "long_text",
    "number",
    "date",
    "single_select",
    "multi_select",
    "person",
    "checkbox",
    "url",
)
STATES = ("active", "retired")
KEY_PATTERN = "^f_[0-9a-hjkmnp-tv-z]{6}$"
LABEL_MAX = 100  # DEC-52.13 (C)
HELP_TEXT_MAX = 500  # DEC-52.13 (C)

OLD_ACTIONS = (
    "task.created",
    "task.workflow_changed",
    "task.edited",
    "task.team_changed",
    "task.assignee_added",
    "task.assignee_removed",
    "task.project_changed",
    "task.comment_added",
)
NEW_ACTIONS = (*OLD_ACTIONS, "task.custom_values_changed", "task.custom_values_removed")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def _flag(name: str) -> sa.Column[bool]:
    return sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.text("false"))


def _timestamp(name: str) -> sa.Column[object]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def _user(name: str) -> sa.Column[object]:
    return sa.Column(name, UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=False)


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def _create_field_definition() -> None:
    op.create_table(
        "field_definition",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("tier", sa.Text(), nullable=False),
        sa.Column("record_type", sa.Text(), nullable=False),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("project.id"), nullable=True),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("help_text", sa.Text(), nullable=True),
        sa.Column("type", sa.Text(), nullable=False),
        sa.Column("settings", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False, server_default="active"),
        sa.Column("revision", sa.BigInteger(), nullable=False, server_default=sa.text("1")),
        _flag("required_on_create"),
        _flag("show_on_cards"),
        _flag("contributors_only"),
        _flag("show_in_summary"),
        _timestamp("created_at"),
        _user("created_by"),
        _timestamp("updated_at"),
        _user("updated_by"),
        sa.CheckConstraint(_in("tier", TIERS), name="ck_field_definition_tier"),
        sa.CheckConstraint(
            _in("record_type", RECORD_TYPES), name="ck_field_definition_record_type"
        ),
        # ARCHITECTURE.md 5.2 (P), CF-02 (C)
        sa.CheckConstraint(
            "(tier = 'organisation' AND project_id IS NULL) OR (tier = 'project'"
            " AND project_id IS NOT NULL AND record_type IN ('task', 'risk_issue'))",
            name="ck_field_definition_project",
        ),
        sa.CheckConstraint(_in("type", TYPES), name="ck_field_definition_type"),
        sa.CheckConstraint(_in("state", STATES), name="ck_field_definition_state"),
        sa.CheckConstraint(f"key ~ '{KEY_PATTERN}'", name="ck_field_definition_key"),
        sa.CheckConstraint(
            f"btrim(label) <> '' AND char_length(label) <= {LABEL_MAX}",
            name="ck_field_definition_label",
        ),
        sa.CheckConstraint(
            f"help_text IS NULL OR char_length(help_text) <= {HELP_TEXT_MAX}",
            name="ck_field_definition_help_text",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(settings) = 'object'", name="ck_field_definition_settings"
        ),
        sa.UniqueConstraint("key", name="uq_field_definition_key"),
    )
    op.create_index(
        "ix_field_definition_set",
        "field_definition",
        ["tier", "record_type", "project_id", "state", "display_order"],
    )


def upgrade() -> None:
    _create_field_definition()
    # A constant default needs no table rewrite (the pattern of revisions 0010 and 0011).
    op.add_column(
        "task",
        sa.Column("custom_values", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
    )
    op.create_index(
        "ix_task_custom_values",
        "task",
        ["custom_values"],
        postgresql_using="gin",
        postgresql_ops={"custom_values": "jsonb_path_ops"},
    )
    op.add_column(
        "project",
        sa.Column(
            "card_field_keys",
            ARRAY(sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::text[]"),
        ),
    )
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    op.create_check_constraint("ck_activity_action", "activity", _in("action", NEW_ACTIONS))
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    # Spec 065 section i: a downgrade drops the definitions and the stored values. The runbook
    # allows an image rollback only, once definitions exist. The table grants go with the table.
    role = _runtime_role()
    if role is not None:
        # The grant on the existing table. The grants of the new table go with the table.
        privileges = RUNTIME_GRANTS["admin_audit"]
        op.execute(f"REVOKE {privileges} ON admin_audit FROM {role}")
    op.drop_index("ix_field_definition_set", table_name="field_definition")
    op.drop_table("field_definition")
    op.drop_index("ix_task_custom_values", table_name="task")
    op.drop_column("task", "custom_values")
    op.drop_column("project", "card_field_keys")
    op.drop_constraint("ck_activity_action", "activity", type_="check")
    # NOT VALID: the rows of the new actions stay, so a downgrade deletes no history. The check
    # applies to new rows only (the pattern of revisions 0006, 0009 and 0011).
    check = _in("action", OLD_ACTIONS)
    op.execute(f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({check}) NOT VALID")
