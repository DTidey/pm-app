"""The team membership routes of packet 018 (interactive, AC-16, administrators only):
`GET` and `POST /api/v1/teams/{team_id}/memberships` and
`DELETE /api/v1/teams/{team_id}/memberships/{user_id}`.

Thin routes: the service applies the policy (POL-01). No table import here (import-linter,
ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request, status

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    INVALID_REFERENCE_RESPONSE,
    MEMBERSHIP_EXISTS,
    NOT_FOUND_RESPONSE,
    TEAM_RETIRED,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
    conflict_response,
)
from pm.modules.memberships import service
from pm.modules.memberships.schemas import MembershipCreate
from pm.modules.users.schemas import UserPage, UserView
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["memberships"])


@router.get(
    "/teams/{team_id}/memberships",
    responses={
        **UNAUTHENTICATED_RESPONSE,
        **FORBIDDEN_RESPONSE,
        **NOT_FOUND_RESPONSE,
        **INVALID_CURSOR_RESPONSE,
    },
)
async def list_members(
    request: Request,
    actor: InteractiveActor,
    team_id: uuid.UUID,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> UserPage:
    """The members of the team, ordered by name and ID. Administrators only."""
    return await service.list_members(request.app.state.engine, actor, team_id, limit, cursor)


@router.post(
    "/teams/{team_id}/memberships",
    status_code=status.HTTP_201_CREATED,
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **INVALID_REFERENCE_RESPONSE,
        **conflict_response(TEAM_RETIRED, MEMBERSHIP_EXISTS),
    },
)
async def add_member(
    request: Request, actor: InteractiveActor, team_id: uuid.UUID, body: MembershipCreate
) -> UserView:
    """Add an enabled user to a team that is not retired. The role does not change."""
    return await service.add_member(request.app.state.engine, actor, team_id, body.user_id)


@router.delete(
    "/teams/{team_id}/memberships/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE},
)
async def remove_member(
    request: Request, actor: InteractiveActor, team_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    """Remove the user from the team. The role does not change."""
    await service.remove_member(request.app.state.engine, actor, team_id, user_id)
