"""`GET /api/v1/teams` and `GET /api/v1/teams/{team_id}` (interactive, AC-16, DEC-32 to record),
and the team writes of packet 018: create, update and retire (interactive, administrators only).

Thin routes: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request, Response, status

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    TEAM_HAS_OUTSTANDING_WORK,
    TEAM_NAME_TAKEN,
    TEAM_RETIRED,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
    conflict_response,
)
from pm.modules.teams import service
from pm.modules.teams.schemas import (
    TeamCreate,
    TeamPage,
    TeamUpdate,
    TeamView,
    TeamViewerPage,
    TeamViewerView,
)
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


@router.post(
    "/teams",
    status_code=status.HTTP_201_CREATED,
    responses={**WRITE_RESPONSES, **conflict_response(TEAM_NAME_TAKEN)},
)
async def create_team(
    request: Request, response: Response, actor: InteractiveActor, body: TeamCreate
) -> TeamView:
    """Create a team. Administrators only. Team names are unique, ignoring case and outer spaces."""
    created = await service.create_team(request.app.state.engine, actor, body)
    response.headers["Location"] = f"/api/v1/teams/{created.id}"
    return created


@router.patch(
    "/teams/{team_id}",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **conflict_response(TEAM_NAME_TAKEN),
    },
)
async def update_team(
    request: Request, actor: InteractiveActor, team_id: uuid.UUID, body: TeamUpdate
) -> TeamView:
    """Change the name, the description or both. Administrators only."""
    return await service.update_team(request.app.state.engine, actor, team_id, body)


@router.post(
    "/teams/{team_id}/retire",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **conflict_response(TEAM_RETIRED, TEAM_HAS_OUTSTANDING_WORK),
    },
)
async def retire_team(request: Request, actor: InteractiveActor, team_id: uuid.UUID) -> TeamView:
    """Retire the team. Access through it ends at the next request. Administrators only."""
    return await service.retire_team(request.app.state.engine, actor, team_id)
