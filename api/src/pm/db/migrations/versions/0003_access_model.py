"""Access model: team, team_membership, project, project_access_grant, disclosure_revision
(packet 008).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-04

"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12: this packet has no write endpoint, so the runtime role only reads. SELECT ... FOR SHARE
# needs UPDATE in PostgreSQL, so the write-transaction helper needs UPDATE on project and
# disclosure_revision. Increment 2 adds the write privileges with the write endpoints.
RUNTIME_GRANTS = {
    "team": "SELECT",
    "team_membership": "SELECT",
    "project": "SELECT, UPDATE",
    "project_access_grant": "SELECT",
    "disclosure_revision": "SELECT, UPDATE",
}


def _timestamp(name: str) -> sa.Column[datetime]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def _user_ref(name: str, *, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(name, UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=nullable)


def _create_team_tables() -> None:
    op.create_table(
        "team",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("retired", sa.Boolean, nullable=False, server_default=sa.text("false")),
        _timestamp("created_at"),
        _user_ref("created_by"),
        _timestamp("updated_at"),
        _user_ref("updated_by"),
        sa.CheckConstraint("btrim(name) <> '' AND char_length(name) <= 100", name="ck_team_name"),
    )
    op.create_table(
        "team_membership",
        sa.Column("team_id", UUID(as_uuid=True), sa.ForeignKey("team.id"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("user.id"), primary_key=True),
        _timestamp("created_at"),
        _user_ref("created_by"),
    )
    op.create_index("ix_team_membership_user_id", "team_membership", ["user_id"])


def _create_project_tables() -> None:
    op.execute("CREATE SEQUENCE project_display_number_seq AS bigint")
    op.create_table(
        "project",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "display_number",
            sa.BigInteger,
            nullable=False,
            unique=True,
            server_default=sa.text("nextval('project_display_number_seq')"),
        ),
        sa.Column("name", sa.Text, nullable=False),
        _user_ref("owner_id"),
        sa.Column("visibility", sa.Text, nullable=False, server_default="organisation"),
        sa.Column("lifecycle_status", sa.Text, nullable=False, server_default="planned"),
        sa.Column("archived", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("revision", sa.BigInteger, nullable=False, server_default=sa.text("1")),
        _timestamp("created_at"),
        _user_ref("created_by"),
        _timestamp("updated_at"),
        _user_ref("updated_by"),
        sa.CheckConstraint(
            "btrim(name) <> '' AND char_length(name) <= 200", name="ck_project_name"
        ),
        sa.CheckConstraint(
            "visibility IN ('organisation', 'restricted')", name="ck_project_visibility"
        ),
        sa.CheckConstraint(
            "lifecycle_status IN ('planned', 'active', 'on_hold', 'completed', 'cancelled')",
            name="ck_project_lifecycle_status",
        ),
    )
    # The sequence belongs to the column, so DROP TABLE also drops it.
    op.execute("ALTER SEQUENCE project_display_number_seq OWNED BY project.display_number")
    op.create_index("ix_project_owner_id", "project", ["owner_id"])
    op.create_table(
        "project_access_grant",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("project.id"), nullable=False),
        _user_ref("user_id", nullable=True),
        sa.Column("team_id", UUID(as_uuid=True), sa.ForeignKey("team.id"), nullable=True),
        _timestamp("created_at"),
        _user_ref("created_by"),
        sa.CheckConstraint("num_nonnulls(user_id, team_id) = 1", name="ck_grant_one_grantee"),
    )
    op.create_index(
        "uq_grant_project_user",
        "project_access_grant",
        ["project_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )
    op.create_index(
        "uq_grant_project_team",
        "project_access_grant",
        ["project_id", "team_id"],
        unique=True,
        postgresql_where=sa.text("team_id IS NOT NULL"),
    )
    op.create_index("ix_grant_user_id", "project_access_grant", ["user_id"])
    op.create_index("ix_grant_team_id", "project_access_grant", ["team_id"])


def _create_disclosure_revision() -> None:
    op.create_table(
        "disclosure_revision",
        sa.Column("id", sa.SmallInteger, primary_key=True, server_default=sa.text("1")),
        sa.Column("value", sa.BigInteger, nullable=False, server_default=sa.text("0")),
        sa.CheckConstraint("id = 1", name="ck_disclosure_revision_single_row"),
    )
    op.execute("INSERT INTO disclosure_revision (id, value) VALUES (1, 0)")


def upgrade() -> None:
    _create_team_tables()
    _create_project_tables()
    _create_disclosure_revision()
    _grant_runtime_role()


def _grant_runtime_role() -> None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    if not role:  # None or an empty value: no GRANT
        return
    for table, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {table} TO {role}")


def downgrade() -> None:
    op.drop_table("disclosure_revision")
    op.drop_index("ix_grant_team_id", table_name="project_access_grant")
    op.drop_index("ix_grant_user_id", table_name="project_access_grant")
    op.drop_index("uq_grant_project_team", table_name="project_access_grant")
    op.drop_index("uq_grant_project_user", table_name="project_access_grant")
    op.drop_table("project_access_grant")
    op.drop_index("ix_project_owner_id", table_name="project")
    op.drop_table("project")  # also drops project_display_number_seq (OWNED BY)
    op.drop_index("ix_team_membership_user_id", table_name="team_membership")
    op.drop_table("team_membership")
    op.drop_table("team")
