"""Tables of the projects module (ARCHITECTURE.md 5.1): the access columns of `project` and
`project_access_grant`. Protected: only `pm.policy` and `pm.modules.*.service` import this
module (import-linter, ARCHITECTURE.md 4.5).

Increment 2 adds the other project columns (description, dates, priority, RAG, custom values).
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Sequence,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID

from pm.auth.models import metadata
from pm.modules.projects.enums import LifecycleStatus, Visibility

PROJECT_NAME_MAX = 200  # 01-work-management, section 12.1


def _values(enum: type[Visibility] | type[LifecycleStatus]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


display_number_sequence = Sequence("project_display_number_seq", metadata=metadata)

project = Table(
    "project",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "display_number",
        BigInteger,
        nullable=False,
        unique=True,
        server_default=display_number_sequence.next_value(),
    ),
    Column("name", Text, nullable=False),
    Column("owner_id", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Column("visibility", Text, nullable=False, server_default=Visibility.ORGANISATION.value),
    Column("lifecycle_status", Text, nullable=False, server_default=LifecycleStatus.PLANNED.value),
    Column("archived", Boolean, nullable=False, server_default=text("false")),
    Column("revision", BigInteger, nullable=False, server_default=text("1")),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("created_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    CheckConstraint(
        f"btrim(name) <> '' AND char_length(name) <= {PROJECT_NAME_MAX}", name="ck_project_name"
    ),
    CheckConstraint(f"visibility IN ({_values(Visibility)})", name="ck_project_visibility"),
    CheckConstraint(
        f"lifecycle_status IN ({_values(LifecycleStatus)})", name="ck_project_lifecycle_status"
    ),
    Index("ix_project_owner_id", "owner_id"),
)

project_access_grant = Table(
    "project_access_grant",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("project_id", UUID(as_uuid=True), ForeignKey("project.id"), nullable=False),
    Column("user_id", UUID(as_uuid=True), ForeignKey("user.id"), nullable=True),
    Column("team_id", UUID(as_uuid=True), ForeignKey("team.id"), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("created_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=False),
    # Exactly one grantee: a user or a team (ARCHITECTURE.md 5.1).
    CheckConstraint("num_nonnulls(user_id, team_id) = 1", name="ck_grant_one_grantee"),
    Index(
        "uq_grant_project_user",
        "project_id",
        "user_id",
        unique=True,
        postgresql_where=text("user_id IS NOT NULL"),
    ),
    Index(
        "uq_grant_project_team",
        "project_id",
        "team_id",
        unique=True,
        postgresql_where=text("team_id IS NOT NULL"),
    ),
    Index("ix_grant_user_id", "user_id"),
    Index("ix_grant_team_id", "team_id"),
)
