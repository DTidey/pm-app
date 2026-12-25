"""The field definition table (spec 065 sections f and i, ARCHITECTURE.md 5.2, migration 0012).
Protected: only `pm.policy` and `pm.modules.*.service` and the reading modules import this module
(import-linter, ARCHITECTURE.md 4.5).

CF-09 (C): definitions are never hard-deleted, so the runtime role has no DELETE.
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
    Integer,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from pm.auth.models import metadata
from pm.modules.fields.enums import (
    ACTIVE_CHANGE_STATES,
    HELP_TEXT_MAX,
    KEY_PATTERN,
    LABEL_MAX,
    ChangeState,
    FieldState,
    FieldType,
    RecordType,
    Tier,
)


def _values(enum: type[Tier] | type[RecordType] | type[FieldType] | type[FieldState]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


def _flag(name: str) -> Column[bool]:
    return Column(name, Boolean, nullable=False, server_default=text("false"))


def _user(name: str) -> Column[object]:
    return Column(name, UUID(as_uuid=True), ForeignKey("user.id"), nullable=False)


field_definition = Table(
    "field_definition",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    # CF-04, CF-14 (C): generated, immutable and unique across both tiers.
    Column("key", Text, nullable=False),
    Column("tier", Text, nullable=False),
    Column("record_type", Text, nullable=False),
    Column("project_id", UUID(as_uuid=True), ForeignKey("project.id"), nullable=True),
    Column("label", Text, nullable=False),
    Column("help_text", Text, nullable=True),
    Column("type", Text, nullable=False),
    Column("settings", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    Column("display_order", Integer, nullable=False),
    Column("state", Text, nullable=False, server_default=FieldState.ACTIVE.value),
    # CON-01: the `If-Match` of an edit and of a promotion. Every definition change raises it.
    Column("revision", BigInteger, nullable=False, server_default=text("1")),
    _flag("required_on_create"),
    _flag("show_on_cards"),
    _flag("contributors_only"),
    _flag("show_in_summary"),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    _user("created_by"),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    _user("updated_by"),
    CheckConstraint(f"tier IN ({_values(Tier)})", name="ck_field_definition_tier"),
    CheckConstraint(
        f"record_type IN ({_values(RecordType)})", name="ck_field_definition_record_type"
    ),
    # ARCHITECTURE.md 5.2 (P), CF-02 (C): a project custom field needs its project and targets
    # tasks or risks/issues only. An organisation field has no project.
    CheckConstraint(
        "(tier = 'organisation' AND project_id IS NULL) OR (tier = 'project'"
        " AND project_id IS NOT NULL AND record_type IN ('task', 'risk_issue'))",
        name="ck_field_definition_project",
    ),
    CheckConstraint(f"type IN ({_values(FieldType)})", name="ck_field_definition_type"),
    CheckConstraint(f"state IN ({_values(FieldState)})", name="ck_field_definition_state"),
    CheckConstraint(f"key ~ '{KEY_PATTERN}'", name="ck_field_definition_key"),
    CheckConstraint(
        f"btrim(label) <> '' AND char_length(label) <= {LABEL_MAX}",
        name="ck_field_definition_label",
    ),
    CheckConstraint(
        f"help_text IS NULL OR char_length(help_text) <= {HELP_TEXT_MAX}",
        name="ck_field_definition_help_text",
    ),
    CheckConstraint("jsonb_typeof(settings) = 'object'", name="ck_field_definition_settings"),
    UniqueConstraint("key", name="uq_field_definition_key"),
    Index("ix_field_definition_set", "tier", "record_type", "project_id", "state", "display_order"),
)


_ACTIVE = ", ".join(f"'{state.value}'" for state in ACTIVE_CHANGE_STATES)

# Packet 110 (spec 065 sections g and i, migration 0015): one CF-10 change request and its state.
# `runs` only rises (the budget across all job IDs). `job_attempt` fences the executions of one
# job. `procrastinate_job_id` has no foreign key: a missing job is a state that the
# reconciliation handles. `error` holds a safe reason code only (`ChangeError`).
field_change = Table(
    "field_change",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("field_id", UUID(as_uuid=True), ForeignKey("field_definition.id"), nullable=False),
    Column("kind", Text, nullable=False),
    Column("request", JSONB, nullable=False),
    Column("state", Text, nullable=False, server_default=ChangeState.PENDING_DISPATCH.value),
    Column("runs", Integer, nullable=False, server_default=text("0")),
    Column("job_attempt", Integer, nullable=False, server_default=text("0")),
    Column("procrastinate_job_id", BigInteger, nullable=True),
    _user("actor_id"),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("finished_at", DateTime(timezone=True), nullable=True),
    Column("error", Text, nullable=True),
    # C (CF-10): one active change for each field. A second request gets 409.
    Index(
        "uq_field_change_active",
        "field_id",
        unique=True,
        postgresql_where=text(f"state IN ({_ACTIVE})"),
    ),
)
