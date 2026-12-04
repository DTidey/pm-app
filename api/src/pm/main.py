"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import Response

from pm import health
from pm.auth import router as auth_router
from pm.auth.cookies import SESSION_COOKIE, clear_cookie
from pm.auth.csrf import CsrfMiddleware
from pm.auth.dependencies import UnauthenticatedError
from pm.auth.oidc import OidcClient
from pm.auth.sessions import SessionLimits
from pm.common.no_store import NoStoreMiddleware
from pm.common.problems import UNAUTHENTICATED, problem
from pm.config import IdentitySettings, RuntimeSettings
from pm.db import log_redaction
from pm.db.engine import create_runtime_engine
from pm.modules.users import router as users_router


async def _unauthenticated(_request: Request, exc: Exception) -> Response:
    response = problem(UNAUTHENTICATED)
    if isinstance(exc, UnauthenticatedError) and exc.clear_cookie:
        clear_cookie(response, SESSION_COOKIE)
    return response


def create_app(
    settings: RuntimeSettings | None = None, identity: IdentitySettings | None = None
) -> FastAPI:
    """Build the application. Without settings, read them from the environment.

    Reading IdentitySettings runs the LOCAL-01 start-up checks, so a refused identity
    configuration stops the API here.
    """
    settings = settings if settings is not None else RuntimeSettings()
    identity = identity if identity is not None else IdentitySettings()
    log_redaction.install()
    engine = create_runtime_engine(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(title="pm-app API", lifespan=lifespan)
    app.state.engine = engine
    app.state.oidc = OidcClient(identity)
    app.state.session_limits = SessionLimits(
        identity.session_idle_seconds, identity.session_absolute_seconds
    )
    app.add_exception_handler(UnauthenticatedError, _unauthenticated)
    app.add_middleware(CsrfMiddleware, allowed_origin=identity.allowed_origin)
    app.add_middleware(NoStoreMiddleware)
    app.include_router(health.router)
    app.include_router(auth_router.router)
    app.include_router(users_router.router)
    return app
