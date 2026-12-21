"""The task comment table (spec 065 section b, migration 0011). Protected: only `pm.policy` and
`pm.modules.*.service` and the reading modules import this module (import-linter, ARCHITECTURE.md
4.5).

ARCHITECTURE.md 5.4 (P): comments are hidden, not deleted, so the runtime role has no DELETE.
DEC-52.3: an edit replaces the body, and the old body is not kept.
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
from pm.modules.comments.enums import COMMENT_BODY_MAX

# Round 2: the ASCII whitespace of a blank body, as the API refuses it (migration 0011).
# Round 3: \013 is the vertical tab. PostgreSQL has no \v escape.
BLANK = r"E' \t\n\r\f\013'"


def _user(name: str, *, nullable: bool = False) -> Column[object]:
    return Column(name, UUID(as_uuid=True), ForeignKey("user.id"), nullable=nullable)


task_comment = Table(
    "task_comment",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("task_id", UUID(as_uuid=True), ForeignKey("task.id"), nullable=False),
    Column("body", Text, nullable=False),
    # CON-01: the `If-Match` of an edit. Every edit, hide and unhide raises it.
    Column("revision", Integer, nullable=False, server_default=text("1")),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    _user("created_by"),  # the author (ARCHITECTURE.md 5.4 metadata names)
    Column("edited_at", DateTime(timezone=True), nullable=True),
    # AC-09, AT-29: the moderation actor and time. An unhide keeps the fields of the last hide.
    Column("hidden", Boolean, nullable=False, server_default=text("false")),
    Column("hidden_at", DateTime(timezone=True), nullable=True),
    _user("hidden_by", nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    _user("updated_by"),
    CheckConstraint(
        f"btrim(body, {BLANK}) <> '' AND char_length(body) <= {COMMENT_BODY_MAX}",
        name="ck_task_comment_body",
    ),
    Index("ix_task_comment_task", "task_id", "created_at", "id"),
)
