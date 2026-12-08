"""The live outbox: table `outbox` and sequence `outbox_pos` (packet 026).

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-08

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12, spec 025 build plan 026: the writes insert events, the hub reads them and the hourly
# purge deletes them (DEC-45.10). nextval() needs USAGE on the sequence. No SELECT on the
# sequence: the hub reads max(pos) from the table. LISTEN, NOTIFY and advisory locks need no grant.
RUNTIME_GRANTS = {
    "TABLE outbox": "SELECT, INSERT, DELETE",
    "SEQUENCE outbox_pos": "USAGE",
}

EVENT_TYPES = (
    "column.changed",
    "task.left_board",
    "task.changed",
    "notifications.changed",
    "access.changed",
)


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.execute("CREATE SEQUENCE outbox_pos AS bigint")
    event_types = ", ".join(f"'{name}'" for name in EVENT_TYPES)
    op.create_table(
        "outbox",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("pos", sa.BigInteger, nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("event_type", sa.Text, nullable=False),
        sa.Column("payload", JSONB, nullable=False),
        sa.UniqueConstraint("pos", name="uq_outbox_pos"),
        sa.CheckConstraint(f"event_type IN ({event_types})", name="ck_outbox_event_type"),
        sa.CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_outbox_payload"),
    )
    # The sequence belongs to the column, so DROP TABLE also drops it.
    op.execute("ALTER SEQUENCE outbox_pos OWNED BY outbox.pos")
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    # The grants go with the table and its sequence.
    op.drop_table("outbox")
