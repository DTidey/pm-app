"""`GET /api/v1/me`: who is signed in (interactive, SES-01 item 4)."""

from __future__ import annotations

from fastapi import APIRouter

from pm.auth.dependencies import InteractiveSession
from pm.common.problems import UNAUTHENTICATED_RESPONSE
from pm.modules.users.schemas import Me

router = APIRouter(prefix="/api/v1", tags=["users"])


@router.get("/me", responses=UNAUTHENTICATED_RESPONSE)
async def me(current: InteractiveSession) -> Me:
    session = current.session
    return Me(
        id=session.user_id,
        name=session.name,
        email=session.email,
        role=session.role,
        csrf_token=current.csrf_token,
    )
