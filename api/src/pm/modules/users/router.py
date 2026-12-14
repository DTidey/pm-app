"""`GET /api/v1/me` (interactive, SES-01 item 4) and the user administration routes of packet 018
(interactive, AC-16, administrators only).

Thin routes: the service applies the policy (POL-01). No table import here (import-linter,
ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request

from pm.auth.dependencies import UnboundInteractiveSession
from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    LAST_ADMINISTRATOR,
    NOT_FOUND_RESPONSE,
    SESSION_REQUIRED_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
    conflict_response,
)
from pm.modules.users import service
from pm.modules.users.schemas import Me, RoleChange, UserPage, UserView
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["users"])


# Packet 051 (DEC-48): exempt from the session binding of reads. It hands out the token.
@router.get("/me", responses=SESSION_REQUIRED_RESPONSE)
async def me(current: UnboundInteractiveSession) -> Me:
    session = current.session
    return Me(
        id=session.user_id,
        name=session.name,
        email=session.email,
        role=session.role,
        csrf_token=current.csrf_token,
    )


@router.get(
    "/users",
    responses={**UNAUTHENTICATED_RESPONSE, **FORBIDDEN_RESPONSE, **INVALID_CURSOR_RESPONSE},
)
async def list_users(
    request: Request,
    actor: InteractiveActor,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> UserPage:
    """Every user, ordered by name and ID. Administrators only."""
    return await service.list_users(request.app.state.engine, actor, limit, cursor)


@router.patch(
    "/users/{user_id}",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **conflict_response(LAST_ADMINISTRATOR),
    },
)
async def change_role(
    request: Request, actor: InteractiveActor, user_id: uuid.UUID, body: RoleChange
) -> UserView:
    """Change the application role. At least one enabled administrator must remain."""
    return await service.change_role(request.app.state.engine, actor, user_id, body.role)


@router.post("/users/{user_id}/suspend", responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE})
async def suspend_user(request: Request, actor: InteractiveActor, user_id: uuid.UUID) -> UserView:
    """Suspend the user and revoke every open session. Nothing blocks a suspension."""
    return await service.suspend(request.app.state.engine, actor, user_id)


@router.post("/users/{user_id}/reactivate", responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE})
async def reactivate_user(
    request: Request, actor: InteractiveActor, user_id: uuid.UUID
) -> UserView:
    """Lift the suspension. The user signs in again."""
    return await service.reactivate(request.app.state.engine, actor, user_id)
