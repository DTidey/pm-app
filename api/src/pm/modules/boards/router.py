"""`GET /api/v1/projects/{project_id}/board` (interactive, KB-01, packet 012).

Thin route: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import FORBIDDEN_RESPONSE, NOT_FOUND_RESPONSE, UNAUTHENTICATED_RESPONSE
from pm.modules.boards import service
from pm.modules.boards.schemas import DoneScope, ProjectBoard
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["boards"])


@router.get(
    "/projects/{project_id}/board",
    responses={**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **NOT_FOUND_RESPONSE},
)
async def get_project_board(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    done: DoneScope = DoneScope.RECENT,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> ProjectBoard:
    return await service.project_board(request.app.state.engine, actor, project_id, done, limit)
