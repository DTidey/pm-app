"""The administrator audit read route (packet 084, spec 065 section d).

- `GET /api/v1/admin/audit?task_id=` or `?field_id=`: the matching audit rows, newest first.

Thin route: the reading module applies the policy (POL-01). No table import here (import-linter).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    AUDIT_FILTER_RESPONSE,
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
)
from pm.modules.audit import reading
from pm.modules.audit.schemas import AuditPage
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["audit"])

Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]


@router.get(
    "/admin/audit",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **FORBIDDEN_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
        **AUDIT_FILTER_RESPONSE,
    },
)
async def read_audit(
    request: Request,
    actor: InteractiveActor,
    task_id: uuid.UUID | None = None,
    field_id: uuid.UUID | None = None,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> AuditPage:
    """ACT-01 (C): administrators only."""
    engine = request.app.state.engine
    return await reading.audit_page(engine, actor, task_id, field_id, limit, cursor)
