"""Tables of the teams module (ARCHITECTURE.md 5.1). Protected: only `pm.policy` and
`pm.modules.*.service` import this module (import-linter, ARCHITECTURE.md 4.5)."""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID

from pm.auth.models import metadata
from pm.modules.teams.enums import TEAM_NAME_MAX as TEAM_NAME_MAX  # re-exported for the tests

team = Table(
    "team",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("name", Text, nullable=False),
    Column("description", Text, nullable=True),
    # Retired rather than deleted (01-work-management, section 5). A retired team gives no access.
    Column("retired", Boolean, nullable=False, server_default=text("false")),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("created_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    CheckConstraint(
        f"btrim(name) <> '' AND char_length(name) <= {TEAM_NAME_MAX}", name="ck_team_name"
    ),
)
# Packet 018 (revision 0005): team names are unique, ignoring case and outer spaces.
Index("uq_team_name", func.lower(func.btrim(team.c.name)), unique=True)

team_membership = Table(
    "team_membership",
    metadata,
    Column("team_id", UUID(as_uuid=True), ForeignKey("team.id"), primary_key=True),
    Column("user_id", UUID(as_uuid=True), ForeignKey("user.id"), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("created_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Index("ix_team_membership_user_id", "user_id"),
)
