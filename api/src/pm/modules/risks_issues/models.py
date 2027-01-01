"""The risk/issue tables (packet 159, spec 147 section b, migration 0021). Protected: only
`pm.policy`, the module services and the reading modules import this module (import-linter,
ARCHITECTURE.md 4.5).

P (ARCHITECTURE.md 5.1): the project link never changes. A withdrawal sets a flag and keeps the
row, so the runtime role has no DELETE (PUB-01). The revision table is append-only: the runtime
role has SELECT and INSERT only.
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
    Sequence,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from pm.auth.models import metadata
from pm.modules.risks_issues.enums import (
    ACTION_NOTES_MAX,
    DESCRIPTION_MAX,
    TITLE_MAX,
    Kind,
    Status,
)

# The ASCII whitespace of a blank title, as for comments (migration 0011). \013 is the vertical tab.
BLANK = r"E' \t\n\r\f\013'"
# DEC-27(7), AT-98: the `RI-` numbers have their own sequence, so they leak no task volume.
display_number_sequence = Sequence("risk_issue_display_number_seq", metadata=metadata)


def _user(name: str, *, nullable: bool = False) -> Column[object]:
    return Column(name, UUID(as_uuid=True), ForeignKey("user.id"), nullable=nullable)


def _time(name: str, *, nullable: bool = False) -> Column[object]:
    default = None if nullable else func.now()
    return Column(name, DateTime(timezone=True), nullable=nullable, server_default=default)


def _values(enum: type[Kind] | type[Status]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


risk_issue = Table(
    "risk_issue",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("project_id", UUID(as_uuid=True), ForeignKey("project.id"), nullable=False),
    Column(
        "display_number",
        BigInteger,
        nullable=False,
        unique=True,
        server_default=display_number_sequence.next_value(),
    ),
    Column("kind", Text, nullable=False),
    Column("title", Text, nullable=False),
    Column("description", Text, nullable=True),
    _user("responsible_person_id", nullable=True),  # DEC-10: no access, no notification
    Column("status", Text, nullable=False, server_default=Status.OPEN.value),
    Column("action_notes", Text, nullable=True),
    Column("withdrawn", Boolean, nullable=False, server_default=text("false")),
    # A restoration keeps the fields of the last withdrawal, as for progress updates.
    _time("withdrawn_at", nullable=True),
    _user("withdrawn_by", nullable=True),
    _time("edited_at", nullable=True),  # PUB-01: the "Edited" marker of a correction
    # CON-01: the `If-Match` of every change. Every change raises it.
    Column("revision", Integer, nullable=False, server_default=text("1")),
    # Packet 168 (CF-02, migration 0023): custom field values, the encoding of `task.custom_values`.
    Column("custom_values", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    _time("created_at"),
    _user("created_by"),
    _time("updated_at"),
    _user("updated_by"),
    CheckConstraint(f"kind IN ({_values(Kind)})", name="ck_risk_issue_kind"),
    CheckConstraint(f"status IN ({_values(Status)})", name="ck_risk_issue_status"),
    CheckConstraint(
        f"btrim(title, {BLANK}) <> '' AND char_length(title) <= {TITLE_MAX}",
        name="ck_risk_issue_title",
    ),
    CheckConstraint(
        f"description IS NULL OR char_length(description) <= {DESCRIPTION_MAX}",
        name="ck_risk_issue_description",
    ),
    CheckConstraint(
        f"action_notes IS NULL OR char_length(action_notes) <= {ACTION_NOTES_MAX}",
        name="ck_risk_issue_action_notes",
    ),
    Index("ix_risk_issue_project", "project_id", "withdrawn", "status"),
    # Packet 168 (spec 147 section f, migration 0023): the custom values, as `task.custom_values`.
    Index(
        "ix_risk_issue_custom_values",
        "custom_values",
        postgresql_using="gin",
        postgresql_ops={"custom_values": "jsonb_path_ops"},
    ),
)

risk_issue_revision = Table(
    "risk_issue_revision",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("risk_issue_id", UUID(as_uuid=True), ForeignKey("risk_issue.id"), nullable=False),
    Column("kind", Text, nullable=False),  # RevisionKind
    # The text after the event
    Column("title", Text, nullable=False),
    Column("description", Text, nullable=True),
    Column("action_notes", Text, nullable=True),
    Column("reason", Text, nullable=True),  # none for a creation
    _user("actor_id"),
    _time("occurred_at"),
)
