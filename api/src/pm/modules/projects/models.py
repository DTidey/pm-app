"""Tables of the projects module (ARCHITECTURE.md 5.1): the access columns of `project` and
`project_access_grant`. Protected: only `pm.policy` and `pm.modules.*.service` import this
module (import-linter, ARCHITECTURE.md 4.5).

Packet 012 adds the PR-02 columns description, start and target dates and priority. Packet 154
adds the RAG columns (migration 0017). Custom values come with a later packet.
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Sequence,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

from pm.auth.models import metadata
from pm.modules.projects.enums import (
    PROJECT_NAME_MAX,
    RAG_COLOURS,
    RAG_REASON_MAX,
    LifecycleStatus,
    Priority,
    Visibility,
)
from pm.modules.tasks.enums import DESCRIPTION_MAX


def _values(enum: type[Visibility] | type[LifecycleStatus] | type[Priority]) -> str:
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
    # PR-02 (packet 012): optional description and date-only dates, priority Medium by default.
    Column("description", Text, nullable=True),
    Column("start_date", Date, nullable=True),
    Column("target_date", Date, nullable=True),
    Column("priority", Text, nullable=False, server_default=Priority.MEDIUM.value),
    # Packet 084 (CF-06, spec 065 section f): the project custom fields on the project board cards.
    Column("card_field_keys", ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")),
    # Packet 154 (PR-05, DEC-22, migration 0017): the current RAG entry. A null `rag` is Not rated.
    Column("rag", Text, nullable=True),
    Column("rag_reason", Text, nullable=True),
    Column("rag_set_at", DateTime(timezone=True), nullable=True),
    Column("rag_set_by", UUID(as_uuid=True), ForeignKey("user.id"), nullable=True),
    # Packet 168 (CF-02, migration 0023): custom field values, the encoding of `task.custom_values`.
    Column("custom_values", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    CheckConstraint(
        f"btrim(name) <> '' AND char_length(name) <= {PROJECT_NAME_MAX}", name="ck_project_name"
    ),
    CheckConstraint(
        f"description IS NULL OR char_length(description) <= {DESCRIPTION_MAX}",
        name="ck_project_description",
    ),
    # PR-02 (C, DEC-04): the target cannot precede the start when both are present.
    CheckConstraint(
        "start_date IS NULL OR target_date IS NULL OR target_date >= start_date",
        name="ck_project_dates",
    ),
    CheckConstraint(f"priority IN ({_values(Priority)})", name="ck_project_priority"),
    CheckConstraint(f"visibility IN ({_values(Visibility)})", name="ck_project_visibility"),
    CheckConstraint(
        f"lifecycle_status IN ({_values(LifecycleStatus)})", name="ck_project_lifecycle_status"
    ),
    CheckConstraint(
        "rag IS NULL OR rag IN (" + ", ".join(f"'{c.value}'" for c in RAG_COLOURS) + ")",
        name="ck_project_rag",
    ),
    CheckConstraint(
        "rag_reason IS NULL"
        f" OR (btrim(rag_reason) <> '' AND char_length(rag_reason) <= {RAG_REASON_MAX})",
        name="ck_project_rag_reason",
    ),
    # A project returned to Not rated keeps the reason, the time and the actor of that entry.
    CheckConstraint(
        "num_nonnulls(rag_reason, rag_set_at, rag_set_by) IN (0, 3)", name="ck_project_rag_entry"
    ),
    Index("ix_project_owner_id", "owner_id"),
    # Packet 168 (spec 147 section f, migration 0023): the custom values, as `task.custom_values`.
    Index(
        "ix_project_custom_values",
        "custom_values",
        postgresql_using="gin",
        postgresql_ops={"custom_values": "jsonb_path_ops"},
    ),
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
