"""Identity and sessions: user, session, login_request and admin_audit (packet 007).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-04

"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# OI-12: the privileges of the runtime role. No DELETE on "user" (profiles are never deleted)
# and nothing on admin_audit (only the operator commands write it).
RUNTIME_GRANTS = {
    '"user"': "SELECT, INSERT, UPDATE",
    "session": "SELECT, INSERT, UPDATE, DELETE",
    "login_request": "SELECT, INSERT, DELETE",
}


def _timestamp(name: str, *, nullable: bool = False, default: bool = False) -> sa.Column[datetime]:
    server_default = sa.func.now() if default else None
    return sa.Column(
        name, sa.DateTime(timezone=True), nullable=nullable, server_default=server_default
    )


def upgrade() -> None:
    op.create_table(
        "user",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("okta_issuer", sa.Text, nullable=False),
        sa.Column("okta_subject", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False, server_default=""),
        sa.Column("email", sa.Text, nullable=True),
        sa.Column("role", sa.Text, nullable=False, server_default="portfolio_viewer"),
        sa.Column("suspended", sa.Boolean, nullable=False, server_default=sa.text("false")),
        _timestamp("created_at", default=True),
        _timestamp("updated_at", default=True),
        sa.UniqueConstraint("okta_issuer", "okta_subject", name="uq_user_okta_identity"),
        sa.CheckConstraint(
            "okta_issuer <> '' AND okta_subject <> ''", name="ck_user_identity_present"
        ),
        sa.CheckConstraint(
            "role IN ('portfolio_viewer', 'contributor', 'service_administrator')",
            name="ck_user_role",
        ),
    )
    op.create_table(
        "session",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("token_hash", sa.LargeBinary, nullable=False, unique=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=False),
        _timestamp("authenticated_at"),
        _timestamp("last_user_activity_at"),
        _timestamp("absolute_expires_at"),
        _timestamp("revoked_at", nullable=True),
        _timestamp("created_at", default=True),
    )
    op.create_index("ix_session_user_id", "session", ["user_id"])
    op.create_table(
        "login_request",
        sa.Column("handle_hash", sa.LargeBinary, primary_key=True),
        sa.Column("state", sa.Text, nullable=False),
        sa.Column("nonce", sa.Text, nullable=False),
        sa.Column("code_verifier", sa.Text, nullable=False),
        _timestamp("created_at", default=True),
    )
    op.create_table(
        "admin_audit",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        _timestamp("occurred_at", default=True),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("operator_account", sa.Text, nullable=False),
        sa.Column("target_user_id", UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=True),
        sa.Column("details", JSONB, nullable=False),
    )
    _grant_runtime_role()


def _grant_runtime_role() -> None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    if not role:  # None or an empty value: no GRANT
        return
    for table, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {table} TO {role}")


def downgrade() -> None:
    op.drop_table("admin_audit")
    op.drop_table("login_request")
    op.drop_index("ix_session_user_id", table_name="session")
    op.drop_table("session")
    op.drop_table("user")
