"""The notification inbox: runtime grants for Mark read and the 90-day purge (packet 031).

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-10

"""

from collections.abc import Sequence

from alembic import context, op

# revision identifiers, used by Alembic.
revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12, spec 025 build plan 031: Mark read and Mark all read change `read_at` only, so the UPDATE
# grant names that one column. The 90-day purge (NT-03, DEC-45.17) deletes rows. Revision 0006
# granted SELECT and INSERT. No new table and no new index: `ix_notification_recipient`
# (recipient_id, created_at, id) already serves the newest-first page.
RUNTIME_GRANTS = {
    "notification": "UPDATE (read_at), DELETE",
}


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    role = _runtime_role()
    if role is None:
        return
    for table, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {table} TO {role}")


def downgrade() -> None:
    role = _runtime_role()
    if role is None:
        return
    for table, privileges in RUNTIME_GRANTS.items():
        op.execute(f"REVOKE {privileges} ON {table} FROM {role}")
