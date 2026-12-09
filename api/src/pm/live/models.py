"""The outbox table and its order sequence (ARCHITECTURE.md 6.2, spec 025 section c, packet 026).

Protected: only `pm.policy` and the live package import this module (import-linter). The payload
holds internal identifiers only (DEC-29.1). `pos` never leaves the server (AC-27 rule 14).
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    Sequence,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from pm.auth.models import metadata
from pm.live.enums import EventType

# nextval() runs under the outbox advisory lock only (DEC-37.10), so pos follows commit order.
outbox_pos = Sequence("outbox_pos", metadata=metadata)

_EVENT_TYPES = ", ".join(f"'{member.value}'" for member in EventType)

outbox = Table(
    "outbox",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("pos", BigInteger, nullable=False),
    # DEC-45.10: the purge deletes rows older than 24 hours by this time.
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("event_type", Text, nullable=False),
    Column("payload", JSONB, nullable=False),
    UniqueConstraint("pos", name="uq_outbox_pos"),
    CheckConstraint(f"event_type IN ({_EVENT_TYPES})", name="ck_outbox_event_type"),
    CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_outbox_payload"),
)
