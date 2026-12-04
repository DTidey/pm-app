"""`GET /api/v1/teams` and `GET /api/v1/teams/{team_id}` (interactive, AC-16, DEC-32 to record).

Thin routes: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
)
from pm.modules.teams import service
from pm.modules.teams.schemas import TeamPage, TeamView, TeamViewerPage, TeamViewerView
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["teams"])


@router.get(
    "/teams",
    responses={**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **INVALID_CURSOR_RESPONSE},
)
async def list_teams(
    request: Request,
    actor: InteractiveActor,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> TeamPage | TeamViewerPage:
    """Contributors and administrators get `TeamView` items, Portfolio viewers `TeamViewerView`."""
    return await service.list_teams(request.app.state.engine, actor, limit, cursor)


@router.get("/teams/{team_id}", responses={**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE})
async def get_team(
    request: Request, actor: InteractiveActor, team_id: uuid.UUID
) -> TeamView | TeamViewerView:
    """Contributors and administrators get `TeamView`, Portfolio viewers `TeamViewerView`."""
    return await service.get_team(request.app.state.engine, actor, team_id)
