"""Read the administrator audit (packet 084, spec 065 section d).

C (ACT-01): "Restrict full audit to administrators." `GET /api/v1/admin/audit` with `task_id` or
`field_id` returns the matching `admin_audit` rows, newest first. Only an administrator can call
it (403 otherwise). It serves AT-60 and AT-70 (definition audit) and AT-82 (I3-12). Migration
0012 grants SELECT on `admin_audit` to the runtime role for this route only.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import admin_audit
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.common.problems import AUDIT_FILTER_REQUIRED, ConflictError
from pm.modules.audit.schemas import AuditEntry, AuditPage
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.snapshot import actor_snapshot

NEWEST_FIRST = (admin_audit.c.occurred_at.desc(), admin_audit.c.id.desc())


def cursor_context(name: str, record_id: uuid.UUID) -> str:
    """The cursor context of the audit of one task or one field."""
    return f"audit:{name}:{record_id}"


def _filter(task_id: uuid.UUID | None, field_id: uuid.UUID | None) -> tuple[str, uuid.UUID]:
    if (task_id is None) == (field_id is None):
        raise ConflictError(AUDIT_FILTER_REQUIRED)
    if task_id is not None:
        return "task_id", task_id
    if field_id is not None:
        return "field_id", field_id
    raise ConflictError(AUDIT_FILTER_REQUIRED)  # not reached: the check above


async def _anchor(connection: AsyncConnection, where: Any, key: Any) -> tuple[Any, Any]:
    statement = select(admin_audit.c.occurred_at, admin_audit.c.id).where(
        where, admin_audit.c.id == uuid_key(key)
    )
    anchor = (await connection.execute(statement)).one_or_none()
    if anchor is None:
        raise InvalidCursorError()
    return anchor.occurred_at, anchor.id


def _entry(row: Any) -> AuditEntry:
    return AuditEntry(
        id=row.id,
        occurred_at=row.occurred_at,
        action=row.action,
        operator_account=row.operator_account,
        target_user_id=row.target_user_id,
        details=row.details,
    )


async def audit_page(
    engine: AsyncEngine,
    actor: Actor,
    task_id: uuid.UUID | None,
    field_id: uuid.UUID | None,
    limit: int,
    cursor: str | None,
) -> AuditPage:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        if not authorize(actor, Action.AUDIT_READ):
            raise ForbiddenError()
        name, record_id = _filter(task_id, field_id)
        context = cursor_context(name, record_id)
        where = admin_audit.c.details[name].astext == str(record_id)
        page = select(admin_audit).where(where)
        if cursor is not None:
            (key,) = key_parts(decode_cursor(cursor, context), 1)
            at, last = await _anchor(connection, where, key)
            page = page.where(tuple_(admin_audit.c.occurred_at, admin_audit.c.id) < (at, last))
        rows = list((await connection.execute(page.order_by(*NEWEST_FIRST).limit(limit + 1))).all())
    shown = rows[:limit]
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    return AuditPage(items=[_entry(row) for row in shown], next_cursor=next_cursor)
