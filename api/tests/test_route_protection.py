"""Every API route has the session dependency and one activity class -- packet 007.

AC20 (SES-01 item 4, ARCHITECTURE.md 10.2 "Activity class"). No Docker.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, FastAPI, WebSocket
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, iter_route_contexts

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


def _classes(dependant: Dependant) -> set[Any]:
    found = {getattr(child.call, "pm_activity_class", None) for child in dependant.dependencies}
    for child in dependant.dependencies:
        found |= _classes(child)
    return found - {None}


def _method_classes(app: FastAPI, path: str) -> dict[str, set[Any]]:
    """Packet 012: the activity classes of each method on a path, for paths with two routes."""
    found: dict[str, set[Any]] = {}
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if isinstance(route, APIRoute) and (context.path or route.path) == path:
            dependant = getattr(context, "dependant", None) or route.dependant
            for method in route.methods or ():
                found[method] = _classes(dependant)
    return found


# AC20: every /api/v1 route is protected. /api/v1/me is interactive.
# Packet 008 AC14: the project and team routes are interactive through the actor dependency.
async def test_every_api_route_is_protected() -> None:
    app = _app()
    try:
        assert unprotected_api_routes(app) == []
        # Packet 012 AC14: GET (list) and POST (create) share the path.
        assert _method_classes(app, "/api/v1/projects") == {
            "GET": {ActivityClass.INTERACTIVE},
            "POST": {ActivityClass.INTERACTIVE},
        }
        # Packet 018 AC11: the team and membership writes share their paths with the reads.
        for path, methods in (
            ("/api/v1/teams", {"GET", "POST"}),
            ("/api/v1/teams/{team_id}", {"GET", "PATCH"}),
            ("/api/v1/teams/{team_id}/memberships", {"GET", "POST"}),
            # Packet 019 AC15: the task read and the general update share their path.
            ("/api/v1/tasks/{task_id}", {"GET", "PATCH"}),
            # Packet 150: the project read and the project edit share their path.
            ("/api/v1/projects/{project_id}", {"GET", "PATCH"}),
            # Packet 155: the update list and the publication share their path.
            ("/api/v1/projects/{project_id}/updates", {"GET", "POST"}),
            # Packet 159: the register and the create, the record read and the PATCH.
            ("/api/v1/projects/{project_id}/risks-issues", {"GET", "POST"}),
            ("/api/v1/risks-issues/{risk_issue_id}", {"GET", "PATCH"}),
        ):
            assert _method_classes(app, path) == dict.fromkeys(methods, {ActivityClass.INTERACTIVE})
        for path in (
            "/api/v1/me",
            # Packet 018 AC11: the administration routes.
            "/api/v1/users",
            "/api/v1/users/{user_id}",
            "/api/v1/users/{user_id}/suspend",
            "/api/v1/users/{user_id}/reactivate",
            "/api/v1/teams/{team_id}/retire",
            "/api/v1/teams/{team_id}/memberships/{user_id}",
            # Packet 012 AC14: the demo slice routes.
            "/api/v1/projects/{project_id}/board",
            "/api/v1/tasks",
            "/api/v1/tasks/{task_id}/move",
            # Packet 017 AC11: the reorder and the column page.
            "/api/v1/tasks/{task_id}/reorder",
            "/api/v1/projects/{project_id}/board/columns/{status}",
            # Packet 019 AC15: assignees, candidates and activity.
            "/api/v1/tasks/{task_id}/assignees",
            "/api/v1/tasks/{task_id}/assignees/{user_id}",
            "/api/v1/tasks/{task_id}/assignee-candidates",
            "/api/v1/tasks/{task_id}/activity",
            # Packet 043 AC16: the project-link change and its options.
            "/api/v1/tasks/{task_id}/project-link",
            "/api/v1/tasks/{task_id}/project-link-options",
            # Packet 024 AC10: the people of the board filter and My tasks.
            "/api/v1/projects/{project_id}/board/people",
            "/api/v1/my-tasks",
            "/api/v1/my-tasks/filter-options",
            # Packet 037 AC1: global search.
            "/api/v1/search",
            # Packet 031 AC10 (DEC-45.11): the inbox list, Mark read and Mark all read.
            "/api/v1/me/notifications",
            "/api/v1/me/notifications/{notification_id}/read",
            "/api/v1/me/notifications/read-all",
            # Packet 075: the team board reads.
            "/api/v1/teams/{team_id}/board",
            "/api/v1/teams/{team_id}/board/columns/{status}",
            "/api/v1/teams/{team_id}/board/people",
            "/api/v1/teams/{team_id}/board/projects",
            "/api/v1/team-boards",
            # Packet 155: the progress update writes and the revisions.
            "/api/v1/progress-updates/{update_id}/correct",
            "/api/v1/progress-updates/{update_id}/withdraw",
            "/api/v1/progress-updates/{update_id}/restore",
            "/api/v1/progress-updates/{update_id}/revisions",
            # Packet 159: the risk/issue writes, revisions, history and candidates.
            "/api/v1/risks-issues/{risk_issue_id}/withdraw",
            "/api/v1/risks-issues/{risk_issue_id}/restore",
            "/api/v1/risks-issues/{risk_issue_id}/revisions",
            "/api/v1/risks-issues/{risk_issue_id}/history",
            "/api/v1/projects/{project_id}/responsible-candidates",
        ):
            assert activity_class(app, path) is ActivityClass.INTERACTIVE
        # Packet 031 AC10 (SES-01 item 4, DEC-45.11): the unread count is the poll endpoint.
        path = "/api/v1/me/notifications/unread-count"
        assert activity_class(app, path) is ActivityClass.BACKGROUND
        # Packet 027 AC9: the live WebSocket endpoint is always background (SES-01 item 4).
        assert activity_class(app, "/api/v1/live") is ActivityClass.BACKGROUND
    finally:
        await app.state.engine.dispose()


# Packet 027 AC9 adversarial: a WebSocket route under /api/v1 without the background class is
# found, also one that declares the interactive class
async def test_adversarial_websocket_route_detected() -> None:
    app = _app()
    router = APIRouter(prefix="/api/v1")

    @router.websocket("/socket-without-class")
    async def plain(websocket: WebSocket) -> None:
        await websocket.close()

    @router.websocket("/socket-interactive")
    async def interactive(websocket: WebSocket) -> None:
        await websocket.close()

    interactive.pm_activity_class = ActivityClass.INTERACTIVE  # type: ignore[attr-defined]
    app.include_router(router)
    try:
        assert unprotected_api_routes(app) == [
            "['WEBSOCKET'] /api/v1/socket-without-class",
            "['WEBSOCKET'] /api/v1/socket-interactive",
        ]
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
