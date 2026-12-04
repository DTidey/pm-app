"""Tables of the identity and session part (ARCHITECTURE.md 5.1, ID-01, SES-01).

SQLAlchemy Core tables. Alembic revision 0002 creates them. The column names of `session` are the
SES-01 item 1 names. The other names are P.
"""

from __future__ import annotations

from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    MetaData,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

metadata = MetaData()


class Role(StrEnum):
    """The three application roles (03-access-control). Viewer-first admission (AC-01)."""

    PORTFOLIO_VIEWER = "portfolio_viewer"
    CONTRIBUTOR = "contributor"
    SERVICE_ADMINISTRATOR = "service_administrator"


ROLE_VALUES = ", ".join(f"'{role.value}'" for role in Role)


user = Table(
    "user",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("okta_issuer", Text, nullable=False),
    Column("okta_subject", Text, nullable=False),
    Column("name", Text, nullable=False, server_default=""),
    Column("email", Text, nullable=True),
    Column("role", Text, nullable=False, server_default=Role.PORTFOLIO_VIEWER.value),
    Column("suspended", Boolean, nullable=False, server_default=text("false")),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    # ID-01: the exact (issuer, subject) pair is the only identity key.
    UniqueConstraint("okta_issuer", "okta_subject", name="uq_user_okta_identity"),
    CheckConstraint("okta_issuer <> '' AND okta_subject <> ''", name="ck_user_identity_present"),
    CheckConstraint(f"role IN ({ROLE_VALUES})", name="ck_user_role"),
)

session = Table(
    "session",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("token_hash", LargeBinary, nullable=False, unique=True),
    Column("user_id", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Column("authenticated_at", DateTime(timezone=True), nullable=False),
    Column("last_user_activity_at", DateTime(timezone=True), nullable=False),
    Column("absolute_expires_at", DateTime(timezone=True), nullable=False),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Index("ix_session_user_id", "user_id"),
)

login_request = Table(
    "login_request",
    metadata,
    Column("handle_hash", LargeBinary, primary_key=True),
    Column("state", Text, nullable=False),
    Column("nonce", Text, nullable=False),
    Column("code_verifier", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

admin_audit = Table(
    "admin_audit",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("occurred_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("action", Text, nullable=False),
    Column("operator_account", Text, nullable=False),
    Column("target_user_id", UUID(as_uuid=True), ForeignKey("user.id"), nullable=True),
    Column("details", JSONB, nullable=False),
)
