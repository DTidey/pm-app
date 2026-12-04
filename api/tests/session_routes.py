"""Test-only protected routes for the activity-class tests -- packet 007-identity-sessions.

The application has one protected business route, `/api/v1/me` (interactive). These routes
add a background route and an interactive route that fails, so the tests can cover both.
"""

from __future__ import annotations

from fastapi import APIRouter, FastAPI, HTTPException

from pm.auth.dependencies import BackgroundSession, InteractiveSession

BACKGROUND_PATH = "/api/v1/test-background"
FAILING_PATH = "/api/v1/test-failing"


def add_test_routes(app: FastAPI) -> None:
    router = APIRouter()

    @router.get(BACKGROUND_PATH)
    async def background(current: BackgroundSession) -> dict[str, str]:
        return {"user": str(current.session.user_id)}

    @router.get(FAILING_PATH)
    async def failing(current: InteractiveSession) -> dict[str, str]:
        raise HTTPException(status_code=409, detail="conflict")

    app.include_router(router)
