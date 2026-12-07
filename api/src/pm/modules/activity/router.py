"""`GET /api/v1/tasks/{task_id}/activity` (interactive, packet 019, ACT-01).

A thin route: the reading service applies the policy (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
)
from pm.modules.activity import reading
from pm.modules.activity.schemas import ActivityPage
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["activity"])


@router.get(
    "/tasks/{task_id}/activity",
    responses={**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE, **INVALID_CURSOR_RESPONSE},
)
async def task_activity(
    request: Request,
    actor: InteractiveActor,
    task_id: uuid.UUID,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> ActivityPage:
    """The authorised activity of a task that the reader can read now, newest first."""
    engine = request.app.state.engine
    return await reading.task_activity(engine, actor, task_id, limit, cursor)
