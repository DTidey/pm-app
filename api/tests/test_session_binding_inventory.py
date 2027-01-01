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
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Host, Mount, Route, Router
from starlette.types import Receive, Scope, Send

from identity_support import identity_settings
from pm.auth import dependencies
from pm.auth.dependencies import (
    SESSION_BINDING_EXEMPT,
    BackgroundSession,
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
    "/api/v1/tasks/{task_id}/comments",  # packet 077
    "/api/v1/tasks/{task_id}/assignee-candidates",
    "/api/v1/tasks/{task_id}/project-link-options",
    "/api/v1/tasks/{task_id}/project-link-comments",  # packet 077 round 2
    "/api/v1/my-tasks",
    "/api/v1/my-tasks/filter-options",
    "/api/v1/search",
    "/api/v1/me/notifications",
    "/api/v1/me/notifications/unread-count",
    # Packet 075: the team board reads.
    "/api/v1/teams/{team_id}/board",
    "/api/v1/teams/{team_id}/board/columns/{status}",
    "/api/v1/teams/{team_id}/board/people",
    "/api/v1/teams/{team_id}/board/projects",
    "/api/v1/team-boards",
    # Packet 084: the field definitions and the administrator audit.
    "/api/v1/fields",
    "/api/v1/fields/{field_id}",
    "/api/v1/fields/{field_id}/promotion",
    "/api/v1/admin/audit",
    # Packet 087: the outstanding tasks of the retirement checklist.
    "/api/v1/teams/{team_id}/outstanding-tasks",
    # Packet 094: the people search of a person field.
    "/api/v1/people",
    # Packet 096: the inactive-owner list.
    "/api/v1/admin/inactive-owner-projects",
    # Packet 154: the project history.
    "/api/v1/projects/{project_id}/history",
    # Packet 155: the update list and the revisions of one update.
    "/api/v1/projects/{project_id}/updates",
    "/api/v1/progress-updates/{update_id}/revisions",
    # Packet 159: the risk/issue reads and the responsible person candidates.
    "/api/v1/projects/{project_id}/risks-issues",
    "/api/v1/risks-issues/{risk_issue_id}",
    "/api/v1/risks-issues/{risk_issue_id}/revisions",
    "/api/v1/risks-issues/{risk_issue_id}/history",
    "/api/v1/projects/{project_id}/responsible-candidates",
    # Packet 158: the grant list and the grant candidates.
    "/api/v1/projects/{project_id}/grants",
    "/api/v1/projects/{project_id}/grant-candidates",
    # Packet 165: the owner candidates.
    "/api/v1/projects/{project_id}/owner-candidates",
    # Packet 167 (DEC-62.6): the archived task lists.
    "/api/v1/projects/{project_id}/archived-tasks",
    "/api/v1/teams/{team_id}/archived-tasks",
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
# exactly GET /api/v1/me (round 2: method and path pairs)
def test_every_safe_route_is_bound(app: FastAPI) -> None:
    assert session_binding_problems(app) == []
    assert frozenset({("GET", "/api/v1/me")}) == SESSION_BINDING_EXEMPT
    exempt_paths = {path for _method, path in SESSION_BINDING_EXEMPT}
    assert _get_paths(app) == CHECKED_READS | exempt_paths | OUTSIDE_API


async def _plain(_request: Request) -> Response:
    return JSONResponse({})


async def _opaque(scope: Scope, receive: Receive, send: Send) -> None:
    await JSONResponse({})(scope, receive, send)


# AC6 adversarial (round 2): a plain Starlette route under /api/v1, added with add_route(), has no
# dependant, so the walk reports each of its safe methods. A route outside /api/v1 is ignored.
def test_adversarial_plain_route_found(app: FastAPI) -> None:
    app.add_route("/api/v1/plain", _plain, methods=["GET"])
    app.add_route("/outside", _plain, methods=["GET"])
    assert session_binding_problems(app) == ["GET /api/v1/plain", "HEAD /api/v1/plain"]


# AC6 adversarial (round 2): a mounted sub-application under /api/v1 is walked, and an opaque
# mount that covers /api/v1 is reported, because the walk cannot see its routes
def test_adversarial_mounts_found(app: FastAPI) -> None:
    app.router.routes.append(Mount("/api/v1/sub", routes=[Route("/x", _plain)]))
    app.router.routes.append(Mount("/api", app=_opaque))
    assert session_binding_problems(app) == [
        "GET /api/v1/sub/x",
        "HEAD /api/v1/sub/x",
        "mount without visible routes: /api",
    ]


# AC6 adversarial (round 2): DEC-48 exempts only GET /api/v1/me. An unbound HEAD on the same path
# is reported.
def test_adversarial_unbound_head_on_me(app: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.api_route("/me", methods=["HEAD"])
    async def me_head(current: UnboundInteractiveSession) -> None:
        return None

    app.include_router(router)
    assert session_binding_problems(app) == ["HEAD /api/v1/me"]


# AC6 adversarial: a new GET route with the unbound dependency is found
def test_adversarial_unbound_route_found(app: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/sneaky")
    async def sneaky(current: UnboundInteractiveSession) -> dict[str, str]:
        return {"user": str(current.session.user_id)}

    app.include_router(router)
    assert session_binding_problems(app) == ["GET /api/v1/sneaky"]


# AC6 adversarial: a GET route under /api/v1 with no session dependency at all is found too
def test_adversarial_unprotected_route_found(app: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/open")
    async def open_route() -> dict[str, str]:
        return {}

    app.include_router(router)
    assert session_binding_problems(app) == ["GET /api/v1/open"]


# AC6 adversarial: an exempt entry that is no longer an unbound route is reported, so the exempt
# list cannot grow stale
def test_adversarial_stale_exempt_entry(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    stale = SESSION_BINDING_EXEMPT | {("GET", "/api/v1/projects"), ("HEAD", "/api/v1/me")}
    monkeypatch.setattr(dependencies, "SESSION_BINDING_EXEMPT", stale)
    assert session_binding_problems(app) == [
        "exempt but not an unbound safe route: GET /api/v1/projects",
        "exempt but not an unbound safe route: HEAD /api/v1/me",
    ]


def _operations(app: FastAPI) -> list[tuple[str, str, dict[str, Any]]]:
    paths: dict[str, dict[str, Any]] = app.openapi()["paths"]
    return [(path, method, op) for path, ops in paths.items() for method, op in ops.items()]


def _header(operation: dict[str, Any]) -> dict[str, Any] | None:
    parameters = operation.get("parameters", [])
    found = [p for p in parameters if p["in"] == "header" and p["name"] == HEADER]
    assert len(found) <= 1
    return found[0] if found else None


def _has_header(operation: dict[str, Any]) -> bool:
    return _header(operation) is not None


def _examples_401(operation: dict[str, Any]) -> set[str]:
    content = operation["responses"].get("401", {}).get("content", {})
    media = content.get("application/problem+json", {})
    if "examples" in media:
        return {example["value"]["type"] for example in media["examples"].values()}
    return {media["example"]["type"]} if "example" in media else set()


# AC8: OpenAPI documents the header as required, a string, and session_changed on every checked
# read. /api/v1/me has neither. No write documents the header or session_changed (round 2).
def test_openapi_documents_binding(app: FastAPI) -> None:
    seen = set()
    for path, method, operation in _operations(app):
        if not path.startswith("/api/v1"):
            continue
        if method == "get" and path in CHECKED_READS:
            seen.add(path)
            header = _header(operation)
            assert header is not None, path
            assert header["required"] is True, path
            assert header["schema"] == {"type": "string"}, path
            assert "session_changed" in header["description"], path
            assert _examples_401(operation) == {"unauthenticated", "session_changed"}, path
        elif method == "get":
            assert (method.upper(), path) in SESSION_BINDING_EXEMPT, path
            assert not _has_header(operation), path
            assert _examples_401(operation) == {"unauthenticated"}, path
        else:
            assert not _has_header(operation), (method, path)
            assert "session_changed" not in _examples_401(operation), (method, path)
            assert "session_changed" not in str(operation), (method, path)
    assert seen == CHECKED_READS


# AC8 (round 2): a second call returns the same schema, with the header added once
def test_openapi_header_added_once(app: FastAPI) -> None:
    first = app.openapi()
    second = app.openapi()
    assert first is second
    operation = second["paths"]["/api/v1/projects"]["get"]
    names = [p["name"] for p in operation["parameters"] if p["in"] == "header"]
    assert names.count(HEADER) == 1


# AC6 adversarial (round 3): a mount with a path parameter can serve /api/v1. Its unbound child
# `/v1/status` serves `/api/v1/status`, so the walk reports it, and an opaque parameter mount too.
def test_adversarial_parameter_mount_found(app: FastAPI) -> None:
    app.router.routes.append(Mount("/{namespace}", routes=[Route("/v1/status", _plain)]))
    app.router.routes.append(Mount("/{other}", app=_opaque))
    assert session_binding_problems(app) == [
        "GET /{namespace}/v1/status",
        "HEAD /{namespace}/v1/status",
        "mount without visible routes: /{other}",
    ]


# AC6 adversarial (round 3): parameter routes and a path converter that can match a path under
# /api/v1 are reported. A parameter route that cannot match /api/v1/... is not.
def test_adversarial_parameter_routes(app: FastAPI) -> None:
    app.add_route("/{first}/{second}/status", _plain, methods=["GET"])
    app.add_route("/files/{rest:path}", _plain, methods=["GET"])
    app.add_route("/{anything:path}", _plain, methods=["GET"])
    app.add_route("/assets/{name}", _plain, methods=["GET"])
    app.add_route("/{page}", _plain, methods=["GET"])
    assert session_binding_problems(app) == [
        "GET /{first}/{second}/status",
        "HEAD /{first}/{second}/status",
        "GET /{anything:path}",
        "HEAD /{anything:path}",
    ]


# AC6 adversarial (round 4): a path converter with a literal suffix still matches slashes, so
# `/{rest:path}.json` can serve /api/v1/... A suffix route under another literal cannot.
def test_adversarial_path_converter_with_suffix(app: FastAPI) -> None:
    app.add_route("/{rest:path}.json", _plain, methods=["GET"])
    app.add_route("/files/{rest:path}.json", _plain, methods=["GET"])
    assert session_binding_problems(app) == ["GET /{rest:path}.json", "HEAD /{rest:path}.json"]


# AC6 adversarial (round 4): routes under a Starlette Host are walked, and an opaque Host app is
# reported, because a host route serves every path of that host
def test_adversarial_host_routes(app: FastAPI) -> None:
    hosted = Router(routes=[Route("/api/v1/hosted", _plain), Route("/outside", _plain)])
    app.router.routes.append(Host("api.example.test", app=hosted))
    app.router.routes.append(Host("other.example.test", app=_opaque))
    assert session_binding_problems(app) == [
        "GET /api/v1/hosted",
        "HEAD /api/v1/hosted",
        "mount without visible routes: /",
    ]


# AC8 (round 4): FastAPI keys OpenAPI paths by their normalised form, so `{item_id:int}` becomes
# `{item_id}`. A checked read with a converter still gets the required header.
def test_openapi_header_on_converter_path(app: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/typed/{item_id:int}")
    async def typed(item_id: int, current: BackgroundSession) -> dict[str, int]:
        return {"item": item_id}

    app.include_router(router)
    operation = app.openapi()["paths"]["/api/v1/typed/{item_id}"]["get"]
    header = _header(operation)
    assert header is not None
    assert header["required"] is True


async def _status(app: FastAPI, path: str, host: str) -> int:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "https",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", host.encode())],
        "client": ("127.0.0.1", 50000),
        "server": (host, 443),
    }
    statuses: list[int] = []

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        if message["type"] == "http.response.start":
            statuses.append(int(message["status"]))

    await app(scope, receive, send)  # type: ignore[arg-type]
    return statuses[0]


# AC6 adversarial (round 5): a Host inside an included /api/v1 router. The walk takes the path of
# the route context. FastAPI 0.165 gives the Host no router prefix, so the hosted `/status` serves
# `/status`, and the hosted `/api/v1/hosted` serves an API path and is reported. The routing check
# pins that behaviour: if FastAPI starts to apply the prefix, this test fails.
async def test_adversarial_host_in_included_router(app: FastAPI) -> None:
    router = APIRouter(prefix="/api/v1")
    hosted = Router(routes=[Route("/status", _plain), Route("/api/v1/hosted", _plain)])
    router.routes.append(Host("api.example.test", app=hosted))
    app.include_router(router)
    assert await _status(app, "/status", "api.example.test") == 200
    assert await _status(app, "/api/v1/status", "api.example.test") == 404
    assert session_binding_problems(app) == ["GET /api/v1/hosted", "HEAD /api/v1/hosted"]


# AC6 adversarial (round 5 hand fix): a Host inside a router included with
# `include_router(prefix="/api/v1")`. FastAPI applies that prefix to the hosted routes, so the
# hosted `/status` serves `/api/v1/status`. The walk must report it.
async def test_adversarial_host_under_include_prefix(app: FastAPI) -> None:
    router = APIRouter()
    hosted = Router(routes=[Route("/status", _plain)])
    router.routes.append(Host("api.example.test", app=hosted))
    app.include_router(router, prefix="/api/v1")
    assert await _status(app, "/api/v1/status", "api.example.test") == 200
    assert await _status(app, "/status", "api.example.test") == 404
    assert session_binding_problems(app) == ["GET /api/v1/status", "HEAD /api/v1/status"]


# AC8 (round 5): a mount and its child can use the same parameter name. The OpenAPI step uses the
# path format of FastAPI for the routes of the schema and never joins mount paths, so the schema
# builds, and the checked reads keep their header.
def test_openapi_with_repeated_parameter_in_mount(app: FastAPI) -> None:
    sub = APIRouter()

    @sub.get("/x/{item}")
    async def nested(item: str, current: BackgroundSession) -> dict[str, str]:
        return {"item": item}

    app.router.routes.append(Mount("/api/v1/m/{item}", routes=sub.routes))
    schema = app.openapi()
    operation = schema["paths"]["/api/v1/projects"]["get"]
    assert _header(operation) is not None
    assert app.openapi() is schema
