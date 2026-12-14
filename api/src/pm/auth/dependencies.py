"""The session dependency of protected routes, with activity classes (SES-01 items 2-6).

Each protected route declares its activity class through the dependency that it uses:
- `BackgroundSession`: the default. The request never counts as user activity.
- `InteractiveSession`: a successful request with `X-PM-Interaction: user` counts.
"Successful" means that the route function returned without an exception. The dependency has
`scope="function"`, so the activity write finishes before the response is sent.

Packet 051 (DEC-48): the dependency also binds each read to the session. A safe-method request
needs exactly one `X-PM-CSRF-Token` equal to the token of the session cookie, or it gets
`401 session_changed`. Only the routes in `SESSION_BINDING_EXEMPT` use the unbound dependency.
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator, Callable, Iterator, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, APIWebSocketRoute, iter_route_contexts
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.routing import BaseRoute, Host, Mount, Route

from pm.auth.cookies import SESSION_COOKIE
from pm.auth.csrf import SAFE_METHODS, token_matches
from pm.auth.sessions import ActiveSession, SessionLimits, check_session, refresh_activity
from pm.auth.tokens import csrf_token, session_token_hash

API_PREFIX = "/api/v1"
# Packet 051 (DEC-48): the safe (method, path) pairs under the API prefix without the session
# binding. `GET /me` hands out the token, so it must answer without one.
SESSION_BINDING_EXEMPT = frozenset({("GET", "/api/v1/me")})
CSRF_HEADER_NAME = "X-PM-CSRF-Token"
MARKER_HEADER = "x-pm-interaction"
MARKER_VALUE = "user"


class ActivityClass(StrEnum):
    INTERACTIVE = "interactive"
    BACKGROUND = "background"


class UnauthenticatedError(Exception):
    """No valid session. The application answers 401 with the fixed body."""

    def __init__(self, *, clear_cookie: bool) -> None:
        super().__init__("unauthenticated")
        self.clear_cookie = clear_cookie


class SessionChangedError(Exception):
    """Packet 051: the token of a read is not the token of the session cookie. 401 with the
    fixed `session_changed` body. The cookie stays, because its session is valid."""

    def __init__(self) -> None:
        super().__init__("session_changed")


@dataclass(frozen=True)
class CurrentSession:
    session: ActiveSession
    csrf_token: str = field(repr=False)


def _is_user_action(request: Request) -> bool:
    return request.headers.getlist(MARKER_HEADER) == [MARKER_VALUE]


async def _checked_session(request: Request) -> tuple[str, ActiveSession]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise UnauthenticatedError(clear_cookie=False)
    engine: AsyncEngine = request.app.state.engine
    limits: SessionLimits = request.app.state.session_limits
    async with engine.begin() as connection:
        active = await check_session(connection, session_token_hash(token), limits)
    if active is None:
        raise UnauthenticatedError(clear_cookie=True)
    return token, active


async def _record_activity(
    request: Request, activity: ActivityClass, active: ActiveSession
) -> None:
    if activity is ActivityClass.INTERACTIVE and _is_user_action(request):
        engine: AsyncEngine = request.app.state.engine
        limits: SessionLimits = request.app.state.session_limits
        async with engine.begin() as connection:
            await refresh_activity(connection, active.session_id, limits)


def _session_dependency(
    activity: ActivityClass, *, bound: bool = True
) -> Callable[..., AsyncIterator[CurrentSession]]:
    async def bound_dependency(request: Request) -> AsyncIterator[CurrentSession]:
        token, active = await _checked_session(request)
        # After the session check, so no cookie and an expired session stay `unauthenticated`.
        if request.method in SAFE_METHODS and not token_matches(request.headers, token):
            raise SessionChangedError
        # An exception in the route goes up through this yield, so the write below is skipped.
        yield CurrentSession(active, csrf_token(token))
        await _record_activity(request, activity, active)

    async def unbound_dependency(request: Request) -> AsyncIterator[CurrentSession]:
        token, active = await _checked_session(request)
        yield CurrentSession(active, csrf_token(token))
        await _record_activity(request, activity, active)

    dependency = bound_dependency if bound else unbound_dependency
    dependency.pm_activity_class = activity  # type: ignore[attr-defined]
    dependency.pm_session_bound = bound  # type: ignore[attr-defined]
    return dependency


background_session = _session_dependency(ActivityClass.BACKGROUND)
interactive_session = _session_dependency(ActivityClass.INTERACTIVE)

# Packet 051: only for the routes in SESSION_BINDING_EXEMPT.
unbound_interactive_session = _session_dependency(ActivityClass.INTERACTIVE, bound=False)

BackgroundSession = Annotated[CurrentSession, Depends(background_session, scope="function")]
InteractiveSession = Annotated[CurrentSession, Depends(interactive_session, scope="function")]
UnboundInteractiveSession = Annotated[
    CurrentSession, Depends(unbound_interactive_session, scope="function")
]


def _activity_classes(dependant: Dependant) -> set[Any]:
    found = set()
    for child in dependant.dependencies:
        activity = getattr(child.call, "pm_activity_class", None)
        if activity is not None:
            found.add(activity)
        found |= _activity_classes(child)
    return found


def _api_routes(app: FastAPI) -> Iterator[tuple[str, APIRoute, Dependant]]:
    """Every API route with its full path. FastAPI 0.165 includes routers lazily, so
    `app.routes` holds included-router entries. iter_route_contexts() flattens them."""
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if isinstance(route, APIRoute):
            # The effective dependant also holds the dependencies of the including routers.
            dependant = getattr(context, "dependant", None) or route.dependant
            yield context.path or route.path, route, dependant


def _websocket_routes(app: FastAPI) -> Iterator[tuple[str, ActivityClass | None]]:
    """Packet 027: every WebSocket route with its full path and its declared activity class. A
    WebSocket route checks its session in the handshake, so it declares the class on its
    endpoint (`pm_activity_class`)."""
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if isinstance(route, APIWebSocketRoute):
            yield context.path or route.path, getattr(route.endpoint, "pm_activity_class", None)


def unprotected_api_routes(app: FastAPI) -> list[str]:
    """API routes without exactly one activity class, that is, without the session dependency.

    A WebSocket route under the API prefix must be `background` (SES-01 item 4)."""
    problems = []
    for path, route, dependant in _api_routes(app):
        if path.startswith(API_PREFIX) and len(_activity_classes(dependant)) != 1:
            problems.append(f"{sorted(route.methods or ())} {path}")
    for path, activity in _websocket_routes(app):
        if path.startswith(API_PREFIX) and activity is not ActivityClass.BACKGROUND:
            problems.append(f"['WEBSOCKET'] {path}")
    return problems


def _session_bound(dependant: Dependant) -> bool:
    return any(
        getattr(child.call, "pm_session_bound", False) or _session_bound(child)
        for child in dependant.dependencies
    )


PATH_CONVERTER = re.compile(r"\{[^}]*:path\}")


def _may_serve_api(path: str, *, mount: bool) -> bool:
    """Packet 051 round 3: True when the path pattern can match a path under the API prefix. A
    segment with a parameter matches any segment, and a `:path` parameter matches the rest. A
    mount shorter than the prefix covers it. A route shorter than the prefix does not."""
    pattern = [segment for segment in path.split("/") if segment]
    prefix = [segment for segment in API_PREFIX.split("/") if segment]
    for index, wanted in enumerate(prefix):
        if index >= len(pattern):
            return mount
        segment = pattern[index]
        # Round 4: a `:path` converter matches slashes, also with a literal prefix or suffix.
        if PATH_CONVERTER.search(segment):
            return True
        if "{" not in segment and segment != wanted:
            return False
    return True


def _http_routes(
    routes: Sequence[BaseRoute], prefix: str = ""
) -> Iterator[tuple[str, frozenset[str], Dependant | None]]:
    """Packet 051 round 2: every HTTP route with its full path, safe methods and dependant. A
    plain Starlette route has no dependant. A mount is walked through its routes. A mount without
    visible routes gives the method "*", so the caller reports it."""
    for context in iter_route_contexts(routes):
        route = context.original_route
        path = prefix + str(context.path or getattr(route, "path", None) or "")
        if isinstance(route, APIRoute):
            dependant = getattr(context, "dependant", None) or route.dependant
            yield path, frozenset(route.methods or ()) & SAFE_METHODS, dependant
        elif isinstance(route, Mount):
            if route.routes:
                yield from _http_routes(route.routes, path)
            else:
                yield path, frozenset({"*"}), None
        elif isinstance(route, Host):
            # Round 4: a host route serves every path of its host, with the paths of its routes.
            # Round 5: from the path of the route context, which holds any effective prefix.
            # Round 5 hand fix: the routes of the route context. With
            # `include_router(prefix=...)`, FastAPI wraps the hosted routes in a mount at that
            # prefix, and only the context holds that mount.
            hosted = getattr(context, "routes", None) or route.routes
            if hosted:
                yield from _http_routes(hosted, path)
            else:
                yield path or "/", frozenset({"*"}), None
        elif isinstance(route, Route):
            # A plain route without `methods` accepts every method.
            methods = SAFE_METHODS if route.methods is None else frozenset(route.methods)
            yield path, methods & SAFE_METHODS, None


def session_binding_problems(app: FastAPI) -> list[str]:
    """Packet 051 (DEC-48): each safe (method, path) under the API prefix without the session
    binding that is not in SESSION_BINDING_EXEMPT, each mount under it that the walk cannot see
    into, and each exempt entry that is not an unbound safe route."""
    problems = []
    unbound = set()
    for path, methods, dependant in _http_routes(app.routes):
        if "*" in methods:
            if _may_serve_api(path, mount=True):
                problems.append(f"mount without visible routes: {path}")
            continue
        if not _may_serve_api(path, mount=False) or (dependant and _session_bound(dependant)):
            continue
        for method in sorted(methods):
            unbound.add((method, path))
            if (method, path) not in SESSION_BINDING_EXEMPT:
                problems.append(f"{method} {path}")
    problems += [
        f"exempt but not an unbound safe route: {method} {path}"
        for method, path in sorted(SESSION_BINDING_EXEMPT - unbound)
    ]
    return problems


def session_bound_reads(app: FastAPI) -> set[tuple[str, str]]:
    """Packet 051 round 2: the safe (method, path) pairs of the OpenAPI schema that check the
    token. Round 5: only the routes of the top-level schema, keyed by the path format of FastAPI
    (for example `{id}` for `{id:int}`). Mount paths are never joined, so a mount and its child
    that share a parameter name cannot break the schema."""
    found = set()
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute):
            continue
        dependant = getattr(context, "dependant", None) or route.dependant
        path_format = context.path_format or route.path_format
        if path_format.startswith(API_PREFIX) and _session_bound(dependant):
            found |= {(method, path_format) for method in (route.methods or set()) & SAFE_METHODS}
    return found


CSRF_HEADER_DOC: dict[str, Any] = {
    "name": CSRF_HEADER_NAME,
    "in": "header",
    "required": True,
    "schema": {"type": "string"},
    "description": "The `csrf_token` of `GET /api/v1/me`. A read without it, or with the token of"
    " another session, gets `401 session_changed` (DEC-48).",
}


def document_session_binding(app: FastAPI) -> None:
    """Packet 051 round 2 (DEC-19): the OpenAPI schema lists the header as required on each
    checked read, and on no other operation. The raw-header check stays in the dependency,
    because two headers must fail. The schema is built once and changed once."""
    build = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            # Round 5: everything that can fail runs before the schema is built and cached.
            checked = sorted(session_bound_reads(app))
            schema = build()
            for method, path_format in checked:
                operation = schema["paths"].get(path_format, {}).get(method.lower())
                if operation is not None:
                    operation.setdefault("parameters", []).append(dict(CSRF_HEADER_DOC))
        return app.openapi_schema or build()

    app.openapi = openapi  # type: ignore[method-assign]


def activity_class(app: FastAPI, path: str) -> ActivityClass:
    found = [
        ActivityClass(next(iter(_activity_classes(dependant))))
        for route_path, _route, dependant in _api_routes(app)
        if route_path == path
    ]
    found += [
        activity
        for route_path, activity in _websocket_routes(app)
        if route_path == path and activity is not None
    ]
    (activity,) = found
    return activity
