"""The CF-10 job on project and risk/issue fields (packet 168, spec 147 section f).

C (CF-10, LIF-03 note): one transaction maps every stored value of the field, on every project
or risk/issue that holds it. The job has checked the actor's authority and, for a project custom
field, the project state (`field.manage`) before this runs. Each changed record gets one revision
step and one history entry (CF-12). Mapping a required field to empty does not make the record
invalid: CF-05 applies at the next edit.

Lock order (DEC-29.4): the job holds the definition FOR UPDATE, then it locks the affected rows
in ID order here. A value write locks the definitions FOR SHARE before the risk/issue row. A
project edit holds its project row before the definitions, so a project edit and a job on an
organisation project field can deadlock. PostgreSQL then aborts one, and `run_protected_write()`
retries it.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import Text, bindparam, case, cast, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.enums import Change
from pm.live.outbox import OutboxEvents, project_changed
from pm.modules.fields.enums import RecordType
from pm.modules.fields.record_values import ADAPTERS, RecordAdapter


def adapter_of(definition: Any) -> RecordAdapter | None:
    """The record adapter of a project or risk/issue field. None for a task field."""
    return ADAPTERS.get(RecordType(definition.record_type))


async def lock_records(
    connection: AsyncConnection, adapter: RecordAdapter, key: str, holds: Any
) -> list[Any]:
    """The records that hold the key (and `holds`), FOR NO KEY UPDATE in ID order, with the
    stored value, its text and the project of each record."""
    table, column = adapter.column.table, adapter.column
    owner = table.c.id if adapter.record_type is RecordType.PROJECT else table.c.project_id
    condition = column.has_key(key)
    if holds is not None:
        condition = condition & holds
    statement = (
        select(
            table.c.id,
            owner.label("project_id"),
            column[key].label("value"),
            column[key].astext.label("value_text"),
        )
        .where(condition)
        .order_by(table.c.id)
        .with_for_update(key_share=True)
    )
    return list(await connection.execute(statement))


async def update_records(
    connection: AsyncConnection,
    adapter: RecordAdapter,
    key: str,
    ids: list[uuid.UUID],
    after: list[Any],
) -> None:
    """One UPDATE over `unnest()` of the IDs and the new values, as the task job. A null value
    removes the key. Each record gets one revision step (CON-01)."""
    table, column = adapter.column.table, adapter.column
    encoded = [None if value is None else json.dumps(value) for value in after]
    values = select(
        func.unnest(bindparam("ids", ids, type_=ARRAY(UUID(as_uuid=True)))).label("id"),
        func.unnest(bindparam("values", encoded, type_=ARRAY(Text))).label("value"),
    ).subquery("mapped")
    path = literal([key], ARRAY(Text))
    new_values = case(
        (values.c.value.is_(None), column.op("-")(literal(key, Text))),
        else_=func.jsonb_set(column, path, cast(values.c.value, JSONB)),
    )
    statement = (
        table.update()
        .where(table.c.id == values.c.id)
        .values(custom_values=new_values, revision=table.c.revision + 1)
    )
    await connection.execute(statement)


def record_events(events: OutboxEvents, adapter: RecordAdapter, key: str, rows: list[Any]) -> None:
    """One `project.changed` for each affected project, with the field key only. The hub skips a
    Portfolio viewer when the field is "Contributors only" (AC-27 rule 9)."""
    change = Change.DETAIL if adapter.record_type is RecordType.PROJECT else Change.RISKS_ISSUES
    for project_id in sorted({row.project_id for row in rows}):
        project_changed(events, project_id, change, [key])
