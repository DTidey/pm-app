"""The progress update tables (packet 155, spec 147 section c, migration 0017). Protected: only
`pm.policy`, the module services and the reading modules import this module (import-linter,
ARCHITECTURE.md 4.5).

PUB-02 (C): `progress_published_at` is set by the server at publication and never changes. A
withdrawal sets a flag and keeps the row, so the runtime role has no DELETE (PUB-01). The revision
table is append-only: the runtime role has SELECT and INSERT only.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID

from pm.auth.models import metadata
from pm.modules.progress_updates.enums import UPDATE_BODY_MAX

# The ASCII whitespace of a blank body, as for comments (migration 0011). \013 is the vertical tab.
BLANK = r"E' \t\n\r\f\013'"


def _user(name: str, *, nullable: bool = False) -> Column[object]:
    return Column(name, UUID(as_uuid=True), ForeignKey("user.id"), nullable=nullable)


def _time(name: str, *, nullable: bool = False) -> Column[object]:
    default = None if nullable else func.now()
    return Column(name, DateTime(timezone=True), nullable=nullable, server_default=default)


progress_update = Table(
    "progress_update",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("project_id", UUID(as_uuid=True), ForeignKey("project.id"), nullable=False),
    _user("author_id"),
    _time("progress_published_at"),  # PUB-02: immutable, the progress age
    Column("body", Text, nullable=False),
    _time("edited_at", nullable=True),  # PUB-01: the "Edited" marker of a correction
    Column("withdrawn", Boolean, nullable=False, server_default=text("false")),
    # A restoration keeps the fields of the last withdrawal, as an unhide of a comment does.
    _time("withdrawn_at", nullable=True),
    _user("withdrawn_by", nullable=True),
    # CON-01: the `If-Match` of a correction and a withdrawal. Every change raises it.
    Column("revision", Integer, nullable=False, server_default=text("1")),
    _time("updated_at"),
    _user("updated_by"),
    CheckConstraint(
        f"btrim(body, {BLANK}) <> '' AND char_length(body) <= {UPDATE_BODY_MAX}",
        name="ck_progress_update_body",
    ),
    Index("ix_progress_update_project", "project_id", "progress_published_at", "id"),
)

progress_update_revision = Table(
    "progress_update_revision",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "progress_update_id",
        UUID(as_uuid=True),
        ForeignKey("progress_update.id"),
        nullable=False,
    ),
    Column("kind", Text, nullable=False),  # RevisionKind
    Column("body", Text, nullable=False),  # the body after the event
    Column("reason", Text, nullable=True),  # none for a publication
    _user("actor_id"),
    _time("occurred_at"),
)
