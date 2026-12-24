"""The tables of the outbox relay jobs consumer (ADR-0008 item 3, ARCHITECTURE.md 6.2, packet 104).

The Procrastinate tables are not here: the library owns them, and the migration environment
leaves every `procrastinate_` table out of autogenerate (`pm.db.tables.include_name`).
"""

from __future__ import annotations

from sqlalchemy import BigInteger, Column, PrimaryKeyConstraint, Table, Text
from sqlalchemy.dialects.postgresql import UUID

from pm.auth.models import metadata

# The one consumer of the relay (C, DEC-45.3). The live hub keeps its cursor in memory.
JOBS_CONSUMER = "jobs"

# The persisted cursor of each consumer: the highest outbox `pos` that it passed.
outbox_relay_progress = Table(
    "outbox_relay_progress",
    metadata,
    Column("consumer", Text, primary_key=True),
    Column("last_pos", BigInteger, nullable=False),
)

# The guard of job creation: one row for each event and job kind (ADR-0008 item 3).
outbox_job_effect = Table(
    "outbox_job_effect",
    metadata,
    Column("event_id", UUID(as_uuid=True), nullable=False),
    Column("job_kind", Text, nullable=False),
    PrimaryKeyConstraint("event_id", "job_kind", name="pk_outbox_job_effect"),
)
