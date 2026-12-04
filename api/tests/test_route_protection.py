"""Every API route has the session dependency and one activity class -- packet 007.

AC20 (SES-01 item 4, ARCHITECTURE.md 10.2 "Activity class"). No Docker.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, FastAPI

from identity_support import identity_settings
from pm.auth.dependencies import (
    ActivityClass,
    BackgroundSession,
    InteractiveSession,
    activity_class,
    background_session,
    unprotected_api_routes,
)
from pm.config import RuntimeSettings
from pm.main import create_app

URL = "postgresql+psycopg://u:p@127.0.0.1:1/pm?sslmode=require"


def _app() -> FastAPI:
    return create_app(RuntimeSettings(database_url=URL), identity_settings())


# AC20: every /api/v1 route is protected. /api/v1/me is interactive.
# Packet 008 AC14: the project and team routes are interactive through the actor dependency.
async def test_every_api_route_is_protected() -> None:
    app = _app()
    try:
        assert unprotected_api_routes(app) == []
        for path in (
            "/api/v1/me",
            "/api/v1/projects",
            "/api/v1/projects/{project_id}",
            "/api/v1/teams",
            "/api/v1/teams/{team_id}",
        ):
            assert activity_class(app, path) is ActivityClass.INTERACTIVE
    finally:
        await app.state.engine.dispose()


# AC20 adversarial: a new API route without the session dependency is found
async def test_adversarial_unprotected_route_detected() -> None:
    app = _app()
    router = APIRouter(prefix="/api/v1")

    @router.get("/forgot-the-session")
    async def forgot() -> dict[str, str]:
        return {"data": "leak"}

    @router.get("/background")
    async def background(current: BackgroundSession) -> dict[str, str]:
        return {}

    app.include_router(router)
    try:
        assert unprotected_api_routes(app) == ["['GET'] /api/v1/forgot-the-session"]
        assert activity_class(app, "/api/v1/background") is ActivityClass.BACKGROUND
    finally:
        await app.state.engine.dispose()


# AC20 adversarial: a route with both activity classes is not clear, so it is reported
async def test_adversarial_two_activity_classes_detected() -> None:
    app = _app()
    router = APIRouter(prefix="/api/v1")

    @router.get("/both", dependencies=[Depends(background_session)])
    async def both(current: InteractiveSession) -> dict[str, str]:
        return {}

    app.include_router(router)
    try:
        assert unprotected_api_routes(app) == ["['GET'] /api/v1/both"]
    finally:
        await app.state.engine.dispose()


# AC20: a session dependency on the including router also counts
async def test_router_level_dependency_counts() -> None:
    app = _app()
    router = APIRouter(prefix="/api/v1", dependencies=[Depends(background_session)])

    @router.get("/router-level")
    async def router_level() -> dict[str, str]:
        return {}

    app.include_router(router)
    try:
        assert unprotected_api_routes(app) == []
        assert activity_class(app, "/api/v1/router-level") is ActivityClass.BACKGROUND
    finally:
        await app.state.engine.dispose()
