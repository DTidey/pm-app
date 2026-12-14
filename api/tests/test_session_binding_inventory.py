"""The session binding of reads covers every safe API route (DEC-48) -- packet 051.

AC6 and AC8. A walk of `app.routes` fails when a safe route under /api/v1 neither has the
binding nor is on the named exempt list. OpenAPI documents the header and `session_changed` on
every checked route, and on no other route. No Docker.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute, iter_route_contexts

from identity_support import identity_settings
from pm.auth import dependencies
from pm.auth.dependencies import (
    SESSION_BINDING_EXEMPT,
    UnboundInteractiveSession,
    session_binding_problems,
)
from pm.config import RuntimeSettings
from pm.main import create_app

URL = "postgresql+psycopg://u:p@127.0.0.1:1/pm?sslmode=require"
HEADER = "X-PM-CSRF-Token"

# The reviewed inventory of the checked reads. A new GET route must be added here on purpose.
CHECKED_READS = {
    "/api/v1/projects",
    "/api/v1/projects/{project_id}",
    "/api/v1/projects/{project_id}/board",
    "/api/v1/projects/{project_id}/board/columns/{status}",
    "/api/v1/projects/{project_id}/board/people",
    "/api/v1/teams",
    "/api/v1/teams/{team_id}",
    "/api/v1/teams/{team_id}/memberships",
    "/api/v1/users",
    "/api/v1/tasks/{task_id}",
    "/api/v1/tasks/{task_id}/activity",
    "/api/v1/tasks/{task_id}/assignee-candidates",
    "/api/v1/tasks/{task_id}/project-link-options",
    "/api/v1/my-tasks",
    "/api/v1/my-tasks/filter-options",
    "/api/v1/search",
    "/api/v1/me/notifications",
    "/api/v1/me/notifications/unread-count",
}
# The GET routes outside /api/v1. They are not protected API routes (spec 051, "Route inventory").
OUTSIDE_API = {"/auth/login", "/auth/callback", "/auth/signed-out", "/healthz", "/readyz"}


@pytest.fixture
async def app() -> AsyncIterator[FastAPI]:
    application = create_app(RuntimeSettings(database_url=URL), identity_settings())
    yield application
    await application.state.engine.dispose()


def _get_paths(app: FastAPI) -> set[str]:
    found = set()
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if isinstance(route, APIRoute) and "GET" in (route.methods or ()):
            found.add(context.path or route.path)
    return found


# AC6: every safe route under /api/v1 has the binding or is exempt, and the exempt list holds
# exactly /api/v1/me
def test_every_safe_route_is_bound(app: FastAPI) -> None:
    assert session_binding_problems(app) == []
    assert frozenset({"/api/v1/me"}) == SESSION_BINDING_EXEMPT
    assert _get_paths(app) == CHECKED_READS | SESSION_BINDING_EXEMPT | OUTSIDE_API


# AC6 adversarial: a new GET route with the unbound dependency is found
def test_adversarial_unbound_route_found(app: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/sneaky")
    async def sneaky(current: UnboundInteractiveSession) -> dict[str, str]:
        return {"user": str(current.session.user_id)}

    app.include_router(router)
    assert session_binding_problems(app) == ["['GET'] /api/v1/sneaky"]


# AC6 adversarial: a GET route under /api/v1 with no session dependency at all is found too
def test_adversarial_unprotected_route_found(app: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/open")
    async def open_route() -> dict[str, str]:
        return {}

    app.include_router(router)
    assert session_binding_problems(app) == ["['GET'] /api/v1/open"]


# AC6 adversarial: an exempt entry that is no longer an unbound route is reported, so the exempt
# list cannot grow stale
def test_adversarial_stale_exempt_entry(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    stale = SESSION_BINDING_EXEMPT | {"/api/v1/projects"}
    monkeypatch.setattr(dependencies, "SESSION_BINDING_EXEMPT", stale)
    assert session_binding_problems(app) == [
        "exempt but not an unbound safe route: /api/v1/projects"
    ]


def _operations(app: FastAPI) -> list[tuple[str, str, dict[str, Any]]]:
    paths: dict[str, dict[str, Any]] = app.openapi()["paths"]
    return [(path, method, op) for path, ops in paths.items() for method, op in ops.items()]


def _has_header(operation: dict[str, Any]) -> bool:
    parameters = operation.get("parameters", [])
    return any(p["in"] == "header" and p["name"] == HEADER for p in parameters)


def _examples_401(operation: dict[str, Any]) -> set[str]:
    content = operation["responses"].get("401", {}).get("content", {})
    media = content.get("application/problem+json", {})
    if "examples" in media:
        return {example["value"]["type"] for example in media["examples"].values()}
    return {media["example"]["type"]} if "example" in media else set()


# AC8: OpenAPI documents the header and session_changed on every checked read. /api/v1/me has
# neither. No write documents session_changed.
def test_openapi_documents_binding(app: FastAPI) -> None:
    seen = set()
    for path, method, operation in _operations(app):
        if not path.startswith("/api/v1"):
            continue
        if method == "get" and path in CHECKED_READS:
            seen.add(path)
            assert _has_header(operation), path
            assert _examples_401(operation) == {"unauthenticated", "session_changed"}, path
        elif method == "get":
            assert path in SESSION_BINDING_EXEMPT, path
            assert not _has_header(operation), path
            assert _examples_401(operation) == {"unauthenticated"}, path
        else:
            assert "session_changed" not in _examples_401(operation), (method, path)
    assert seen == CHECKED_READS
