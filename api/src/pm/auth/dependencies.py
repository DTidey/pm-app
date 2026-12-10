"""The session dependency of protected routes, with activity classes (SES-01 items 2-6).

Each protected route declares its activity class through the dependency that it uses:
- `BackgroundSession`: the default. The request never counts as user activity.
- `InteractiveSession`: a successful request with `X-PM-Interaction: user` counts.
"Successful" means that the route function returned without an exception. The dependency has
`scope="function"`, so the activity write finishes before the response is sent.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, APIWebSocketRoute, iter_route_contexts
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth.cookies import SESSION_COOKIE
from pm.auth.sessions import ActiveSession, SessionLimits, check_session, refresh_activity
from pm.auth.tokens import csrf_token, session_token_hash

API_PREFIX = "/api/v1"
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


@dataclass(frozen=True)
class CurrentSession:
    session: ActiveSession
    csrf_token: str = field(repr=False)


def _is_user_action(request: Request) -> bool:
    return request.headers.getlist(MARKER_HEADER) == [MARKER_VALUE]


def _session_dependency(
    activity: ActivityClass,
) -> Callable[[Request], AsyncIterator[CurrentSession]]:
    async def dependency(request: Request) -> AsyncIterator[CurrentSession]:
        token = request.cookies.get(SESSION_COOKIE)
        if not token:
            raise UnauthenticatedError(clear_cookie=False)
        engine: AsyncEngine = request.app.state.engine
        limits: SessionLimits = request.app.state.session_limits
        async with engine.begin() as connection:
            active = await check_session(connection, session_token_hash(token), limits)
        if active is None:
            raise UnauthenticatedError(clear_cookie=True)
        # An exception in the route goes up through this yield, so the write below is skipped.
        yield CurrentSession(active, csrf_token(token))
        if activity is ActivityClass.INTERACTIVE and _is_user_action(request):
            async with engine.begin() as connection:
                await refresh_activity(connection, active.session_id, limits)

    dependency.pm_activity_class = activity  # type: ignore[attr-defined]
    return dependency


background_session = _session_dependency(ActivityClass.BACKGROUND)
interactive_session = _session_dependency(ActivityClass.INTERACTIVE)

BackgroundSession = Annotated[CurrentSession, Depends(background_session, scope="function")]
InteractiveSession = Annotated[CurrentSession, Depends(interactive_session, scope="function")]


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
