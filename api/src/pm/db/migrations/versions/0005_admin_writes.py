"""Administration writes: the unique team name and the runtime write privileges (packet 018).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-06

Packet 017 can also add a revision 0005. The pull request that merges second renumbers its
revision at rebase.
"""

from collections.abc import Sequence

from alembic import context, op

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12: the administration writes of packet 018. `team` keeps SELECT from revision 0003. UPDATE
# also serves SELECT ... FOR SHARE. Removing a membership deletes its row, and the audit row keeps
# the history. `admin_audit` stays append-only: INSERT only. `"user"` and `session` already have
# UPDATE from revision 0002.
RUNTIME_GRANTS = {
    "team": "INSERT, UPDATE",
    "team_membership": "INSERT, DELETE",
    "admin_audit": "INSERT",
}

# Team names are unique, ignoring letter case and leading or trailing spaces (packet 018).
TEAM_NAME_INDEX = "uq_team_name"


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.execute(f"CREATE UNIQUE INDEX {TEAM_NAME_INDEX} ON team (lower(btrim(name)))")
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")


def downgrade() -> None:
    role = _runtime_role()
    if role is not None:
        for name, privileges in RUNTIME_GRANTS.items():
            op.execute(f"REVOKE {privileges} ON {name} FROM {role}")
    op.execute(f"DROP INDEX {TEAM_NAME_INDEX}")
