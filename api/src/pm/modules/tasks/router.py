"""`POST /api/v1/tasks`, `POST /api/v1/tasks/{task_id}/move` (interactive, packet 012) and
`POST /api/v1/tasks/{task_id}/reorder` (packet 017).

Thin routes: the service applies the policy (POL-01, POL-02). The CSRF middleware checks every
POST. No table import here (import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Request, status

from pm.common.problems import (
    INVALID_REFERENCE_RESPONSE,
    NOT_FOUND_RESPONSE,
    REORDER_CONFLICT_RESPONSE,
    REVISION_CONFLICT_RESPONSE,
    WRITE_RESPONSES,
)
from pm.modules.tasks import reorder, service
from pm.modules.tasks.schemas import TaskCard, TaskCreate, TaskMove, TaskReorder, TaskView
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["tasks"])


@router.post(
    "/tasks",
    status_code=status.HTTP_201_CREATED,
    responses={**WRITE_RESPONSES, **INVALID_REFERENCE_RESPONSE},
)
async def create_task(request: Request, actor: InteractiveActor, body: TaskCreate) -> TaskView:
    return await service.create_task(request.app.state.engine, actor, body)


@router.post(
    "/tasks/{task_id}/move",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **REVISION_CONFLICT_RESPONSE},
)
async def move_task(
    request: Request, actor: InteractiveActor, task_id: uuid.UUID, body: TaskMove
) -> TaskCard:
    return await service.move_task(request.app.state.engine, actor, task_id, body)


@router.post(
    "/tasks/{task_id}/reorder",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **REORDER_CONFLICT_RESPONSE,
        **INVALID_REFERENCE_RESPONSE,
    },
)
async def reorder_task(
    request: Request, actor: InteractiveActor, task_id: uuid.UUID, body: TaskReorder
) -> TaskCard:
    """Packet 017 (KX-10): the narrow manual reorder within the column that the user saw."""
    return await reorder.reorder_task(request.app.state.engine, actor, task_id, body)
