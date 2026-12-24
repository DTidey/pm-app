"""The CF-10 change requests (packet 110, the `0015` row of spec 065 section i, I3-19).

Table `field_change` with the partial unique index `uq_field_change_active`: one change in
`pending_dispatch`, `dispatched` or `running` for each field (C, CF-10: a second request gets
409). `runs` and `job_attempt` are integers, default 0. `ck_outbox_event_type` adds
`field.change_requested` and `field.values_changed`. The runtime role gets `SELECT, INSERT,
UPDATE` on `field_change`: CF-09 keeps the rows, so no `DELETE`.

No data row: the relay of packet 104 creates the `jobs` cursor at its first start.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-24

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision: str = "0015"
down_revision: str | Sequence[str] | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_EVENT_TYPES = (
    "column.changed",
    "task.left_board",
    "task.changed",
    "notifications.changed",
    "access.changed",
)
NEW_EVENT_TYPES = (*OLD_EVENT_TYPES, "field.change_requested", "field.values_changed")
ACTIVE_STATES = ("pending_dispatch", "dispatched", "running")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN (" + ", ".join(f"'{value}'" for value in values) + ")"


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.create_table(
        "field_change",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "field_id", UUID(as_uuid=True), sa.ForeignKey("field_definition.id"), nullable=False
        ),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("request", JSONB, nullable=False),
        sa.Column("state", sa.Text, nullable=False, server_default="pending_dispatch"),
        sa.Column("runs", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("job_attempt", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("procrastinate_job_id", sa.BigInteger, nullable=True),
        sa.Column("actor_id", UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.Text, nullable=True),
    )
    op.create_index(
        "uq_field_change_active",
        "field_change",
        ["field_id"],
        unique=True,
        postgresql_where=sa.text(_in("state", ACTIVE_STATES)),
    )
    op.drop_constraint("ck_outbox_event_type", "outbox", type_="check")
    op.create_check_constraint("ck_outbox_event_type", "outbox", _in("event_type", NEW_EVENT_TYPES))
    role = _runtime_role()
    if role is not None:
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON field_change TO {role}")


def downgrade() -> None:
    # Deletes the change requests (spec 065 section i, rollback limits). The grant goes with the
    # table, and the index with it.
    op.drop_table("field_change")
    op.drop_constraint("ck_outbox_event_type", "outbox", type_="check")
    # NOT VALID: the outbox rows of the new types stay until the purge (the pattern of 0013).
    check = _in("event_type", OLD_EVENT_TYPES)
    op.execute(f"ALTER TABLE outbox ADD CONSTRAINT ck_outbox_event_type CHECK ({check}) NOT VALID")
