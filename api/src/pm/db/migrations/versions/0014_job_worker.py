"""The job worker: the Procrastinate 3.12.0 schema and the relay tables (packet 104, the `0014`
row of spec 065 section i, I3-18).

The Procrastinate schema comes from `0014_procrastinate_3_12_0_schema.sql`, the `schema.sql` of
the pinned package, frozen next to this file. `op.execute()` runs it on the migration connection,
inside the migration transaction, so a failure leaves no `procrastinate_` object (the spike's
`apply_schema(dsn)` opened its own connection). A later Procrastinate upgrade needs its own
revision with the migration scripts of that release.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-24

"""

from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA_FILE = Path(__file__).with_name("0014_procrastinate_3_12_0_schema.sql")

PROCRASTINATE_TABLES = (
    "procrastinate_workers",
    "procrastinate_jobs",
    "procrastinate_periodic_defers",
    "procrastinate_events",
)
# The sequences of the identity and bigserial `id` columns of the four tables.
PROCRASTINATE_SEQUENCES = tuple(f"{table}_id_seq" for table in PROCRASTINATE_TABLES)
# Every function of the frozen schema. Each name is unique, so DROP FUNCTION needs no arguments.
PROCRASTINATE_FUNCTIONS = (
    "procrastinate_defer_jobs_v2",
    "procrastinate_defer_periodic_job_v3",
    "procrastinate_fetch_job_v2",
    "procrastinate_finish_job_v1",
    "procrastinate_cancel_job_v1",
    "procrastinate_retry_job_v1",
    "procrastinate_retry_job_v2",
    "procrastinate_notify_queue_job_inserted_v1",
    "procrastinate_notify_queue_abort_job_v1",
    "procrastinate_trigger_function_status_events_insert_v1",
    "procrastinate_trigger_function_status_events_update_v1",
    "procrastinate_trigger_function_scheduled_events_v1",
    "procrastinate_trigger_abort_requested_events_procedure_v1",
    "procrastinate_unlink_periodic_defers_v1",
    "procrastinate_register_worker_v1",
    "procrastinate_unregister_worker_v1",
    "procrastinate_update_heartbeat_v1",
    "procrastinate_prune_stalled_workers_v1",
)
# Every trigger of the frozen schema. All are on `procrastinate_jobs`.
PROCRASTINATE_TRIGGERS = (
    "procrastinate_jobs_notify_queue_job_inserted_v1",
    "procrastinate_jobs_notify_queue_job_aborted_v1",
    "procrastinate_trigger_status_events_update_v1",
    "procrastinate_trigger_status_events_insert_v1",
    "procrastinate_trigger_scheduled_events_v1",
    "procrastinate_trigger_abort_requested_events_v1",
    "procrastinate_trigger_delete_jobs_v1",
)
PROCRASTINATE_TYPES = (
    "procrastinate_job_to_defer_v2",
    "procrastinate_job_status",
    "procrastinate_job_event_type",
    "procrastinate_lock_mode",
)

# OI-12, spec 065 section i: the worker runs as the runtime role. No new role.
RUNTIME_GRANTS = {
    **dict.fromkeys(PROCRASTINATE_TABLES, "SELECT, INSERT, UPDATE, DELETE"),
    **dict.fromkeys(PROCRASTINATE_SEQUENCES, "USAGE"),
    "outbox_relay_progress": "SELECT, INSERT, UPDATE",
    "outbox_job_effect": "SELECT, INSERT",
}


def _runtime_role() -> str | None:
    # env.py validated the name against [a-z_][a-z0-9_]{0,62}, so it needs no quoting.
    role = context.config.attributes.get("pm_runtime_database_role")
    return role or None


def upgrade() -> None:
    op.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
    op.create_table(
        "outbox_relay_progress",
        sa.Column("consumer", sa.Text, primary_key=True),
        sa.Column("last_pos", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "outbox_job_effect",
        sa.Column("event_id", UUID(as_uuid=True), nullable=False),
        sa.Column("job_kind", sa.Text, nullable=False),
        sa.PrimaryKeyConstraint("event_id", "job_kind", name="pk_outbox_job_effect"),
    )
    role = _runtime_role()
    if role is None:
        return
    for name, privileges in RUNTIME_GRANTS.items():
        op.execute(f"GRANT {privileges} ON {name} TO {role}")
    op.execute(f"GRANT EXECUTE ON FUNCTION {', '.join(PROCRASTINATE_FUNCTIONS)} TO {role}")


def downgrade() -> None:
    # Deletes the queued jobs and the relay cursor (spec 065 section i, rollback limits). The
    # grants go with the objects, and the indexes and sequences with their tables. No CASCADE:
    # the triggers use the functions, and some functions use the table row types, so the order
    # is triggers, functions, tables, types.
    op.drop_table("outbox_job_effect")
    op.drop_table("outbox_relay_progress")
    for trigger in PROCRASTINATE_TRIGGERS:
        op.execute(f"DROP TRIGGER {trigger} ON procrastinate_jobs")
    op.execute(f"DROP FUNCTION {', '.join(PROCRASTINATE_FUNCTIONS)}")
    op.execute(f"DROP TABLE {', '.join(reversed(PROCRASTINATE_TABLES))}")
    op.execute(f"DROP TYPE {', '.join(PROCRASTINATE_TYPES)}")
