"""Written progress updates and their revisions (packet 155, the `0018` row of spec 147 section i,
I4-05).

Revision numbers follow the merge order (the `0005` rule). Main ends at `0016`, so this revision
is `0017`. Packet 154 also adds a `0017` in parallel. The packet that merges second renumbers.

Tables `progress_update` and `progress_update_revision`, the check `ck_progress_update_body` and
the index `ix_progress_update_project` on (`project_id`, `progress_published_at`, `id`). Grants:
SELECT, INSERT and UPDATE on `progress_update` (a withdrawal keeps the row, so no DELETE), SELECT
and INSERT on `progress_update_revision` (append-only, PUB-01). `ck_activity_action` and
`ck_outbox_event_type` do not change: spec 147 adds no update action, and `project.changed`
exists since revision 0016.

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-30

"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0017"
down_revision: str | Sequence[str] | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RUNTIME_GRANTS = {
    "progress_update": "SELECT, INSERT, UPDATE",
    "progress_update_revision": "SELECT, INSERT",
}
BODY_MAX = 10000  # DEC-62.11 (C): the progress update limit of 01-work-management, section 12.1
# A body of only spaces, tabs, line breaks, form feeds or vertical tabs is blank, as for comments
# (revision 0011). PostgreSQL has no \v escape, so the vertical tab is the octal escape \013.
BLANK = r"E' \t\n\r\f\013'"


def _timestamp(name: str, *, nullable: bool = False) -> sa.Column[datetime]:
    default = None if nullable else sa.func.now()
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable, server_default=default)


def _reference(name: str, target: str, *, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(name, UUID(as_uuid=True), sa.ForeignKey(f"{target}.id"), nullable=nullable)


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.create_table(
        "progress_update",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _reference("project_id", "project"),
        _reference("author_id", "user"),
        _timestamp("progress_published_at"),
        sa.Column("body", sa.Text(), nullable=False),
        _timestamp("edited_at", nullable=True),
        sa.Column("withdrawn", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        _timestamp("withdrawn_at", nullable=True),
        _reference("withdrawn_by", "user", nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False, server_default=sa.text("1")),
        _timestamp("updated_at"),
        _reference("updated_by", "user"),
        sa.CheckConstraint(
            f"btrim(body, {BLANK}) <> '' AND char_length(body) <= {BODY_MAX}",
            name="ck_progress_update_body",
        ),
    )
    op.create_index(
        "ix_progress_update_project",
        "progress_update",
        ["project_id", "progress_published_at", "id"],
    )
    op.create_table(
        "progress_update_revision",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _reference("progress_update_id", "progress_update"),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        _reference("actor_id", "user"),
        _timestamp("occurred_at"),
    )
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    # Spec 147 section i: a downgrade drops the updates and their revisions. The runbook allows an
    # image rollback only, once an update exists. The grants go with the tables.
    op.drop_table("progress_update_revision")
    op.drop_index("ix_progress_update_project", table_name="progress_update")
    op.drop_table("progress_update")
