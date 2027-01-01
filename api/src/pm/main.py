"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response

from pm import health
from pm.auth import router as auth_router
from pm.auth.cookies import SESSION_COOKIE, clear_cookie
from pm.auth.csrf import CsrfMiddleware
from pm.auth.dependencies import (
    SessionChangedError,
    UnauthenticatedError,
    document_session_binding,
)
from pm.auth.oidc import OidcClient
from pm.auth.sessions import SessionLimits
from pm.common import app_logging
from pm.common.no_store import NoStoreMiddleware
from pm.common.pagination import InvalidCursorError
from pm.common.problems import (
    COLUMN_CHANGED,
    FORBIDDEN,
    IF_MATCH_REQUIRED,
    INVALID_CURSOR,
    INVALID_REFERENCE,
    NOT_FOUND,
    REORDER_CONFLICT,
    REVISION_CONFLICT,
    SESSION_CHANGED,
    UNAUTHENTICATED,
    WRITE_CONFLICT_RETRY,
    ConflictError,
    problem,
)
from pm.common.sealing import CursorSealer
from pm.config import IdentitySettings, RuntimeSettings
from pm.db import log_redaction
from pm.db.engine import (
    create_live_check_engine,
    create_live_connection_engine,
    create_runtime_engine,
    driver_connect_args,
)
from pm.live import handshake_log
from pm.live import router as live_router
from pm.live.access import AccessWatcher
from pm.live.hub import LiveHub
from pm.live.registry import LiveRegistry
from pm.live.runtime import live_tasks
from pm.live.stats import LiveStats
from pm.modules.activity import router as activity_router
from pm.modules.audit import router as audit_router
from pm.modules.boards import router as boards_router
from pm.modules.boards.errors import ColumnChangedError
from pm.modules.comments import router as comments_router
from pm.modules.fields import router as fields_router
from pm.modules.memberships import router as memberships_router
from pm.modules.my_tasks import router as my_tasks_router
from pm.modules.notifications import router as notifications_router
from pm.modules.progress_updates import router as progress_updates_router
from pm.modules.projects import router as projects_router
from pm.modules.risks_issues import router as risks_issues_router
from pm.modules.search import router as search_router
from pm.modules.tasks import archived_router as archived_tasks_router
from pm.modules.tasks import router as tasks_router
from pm.modules.tasks.errors import (
    PreconditionRequiredError,
    ReorderConflictError,
    RevisionConflictError,
)
from pm.modules.teams import router as teams_router
from pm.modules.users import router as users_router
from pm.policy.errors import (
    ForbiddenError,
    InvalidReferenceError,
    NotFoundError,
    WriteRetryExhaustedError,
)

# Fixed bodies for the policy outcomes (ARCHITECTURE.md 4.5 and 10.2).
_POLICY_PROBLEMS = {
    NotFoundError: NOT_FOUND,
    ForbiddenError: FORBIDDEN,
    InvalidCursorError: INVALID_CURSOR,
    InvalidReferenceError: INVALID_REFERENCE,
    ColumnChangedError: COLUMN_CHANGED,
    PreconditionRequiredError: IF_MATCH_REQUIRED,
}


async def _unauthenticated(_request: Request, exc: Exception) -> Response:
    response = problem(UNAUTHENTICATED)
    if isinstance(exc, UnauthenticatedError) and exc.clear_cookie:
        clear_cookie(response, SESSION_COOKIE)
    return response


async def _session_changed(_request: Request, _exc: Exception) -> Response:
    """Packet 051 (DEC-48): the cookie stays. It belongs to a valid session of another tab."""
    return problem(SESSION_CHANGED)


async def _policy_problem(_request: Request, exc: Exception) -> Response:
    return problem(_POLICY_PROBLEMS[type(exc)])


async def _revision_conflict(_request: Request, exc: Exception) -> Response:
    if not isinstance(exc, RevisionConflictError):  # registered for this type only
        raise exc
    return problem({**REVISION_CONFLICT, "current": exc.current.model_dump(mode="json")})


async def _conflict(_request: Request, exc: Exception) -> Response:
    if not isinstance(exc, ConflictError):  # registered for this type only
        raise exc
    return problem(exc.body)


async def _reorder_conflict(_request: Request, exc: Exception) -> Response:
    if not isinstance(exc, ReorderConflictError):  # registered for this type only
        raise exc
    return problem({**REORDER_CONFLICT, "current": exc.current.model_dump(mode="json")})


async def _validation_failed(_request: Request, exc: Exception) -> Response:
    """The FastAPI 422 body without `input` and `ctx`. They echo client values, and a value that
    cannot be encoded (an unpaired surrogate) turned the answer into a 500 (packet 012)."""
    if not isinstance(exc, RequestValidationError):  # registered for this type only
        raise exc
    detail = [
        {"type": error["type"], "loc": list(error["loc"]), "msg": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse({"detail": detail}, status_code=422)


async def _write_retry_exhausted(_request: Request, _exc: Exception) -> Response:
    response = problem(WRITE_CONFLICT_RETRY)
    response.headers["Retry-After"] = "1"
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
    app_logging.install()  # packet 027, round 3: pm INFO records reach the deployed output
    log_redaction.install()
    handshake_log.install()  # packet 027, round 2: no query string in handshake records
    engine = create_runtime_engine(settings)
    # Packet 026 (DEC-45.3): the live hub, on its own LISTEN connection with the engine's TLS rules.
    hub = LiveHub(engine, driver_connect_args(tls_required=settings.tls_required))
    session_limits = SessionLimits(identity.session_idle_seconds, identity.session_absolute_seconds)
    # Packet 053: the fail-closed live checks read outside the request pool, so a full request pool
    # cannot make them close every connection (AC-27 rule 18, DEC-45.8).
    check_engine = create_live_check_engine(settings)
    # Packet 055: the checks of each live connection read outside the request pool too.
    connection_engine = create_live_connection_engine(settings)
    # Packet 027: the open live connections and their session rules.
    registry = LiveRegistry(
        engine,
        session_limits,
        LiveStats(),
        check_engine=check_engine,
        connection_engine=connection_engine,
    )
    registry.position = lambda: hub.cursor  # packet 028 round 2: the subscription cutoff
    registry.topics.ready = lambda: hub.cursor is not None  # round 3: no subscribe before it
    registry.topics.position = lambda: hub.cursor  # round 4: the subscribe recheck
    # Packet 081: the team screen before the receivers. Packet 166: the archive resolver first
    hub.add_batch_hook(registry.prepare)
    hub.add_receiver(registry.receive)
    hub.add_listen_hook(registry.listening)
    # Packet 028: the re-check of open subscriptions after an access change.
    watcher = AccessWatcher(registry, check_engine)
    hub.add_receiver(watcher.receive)
    hub.add_listen_hook(watcher.listening)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        async with live_tasks(registry, hub, watcher):
            yield
        await engine.dispose()
        await check_engine.dispose()
        await connection_engine.dispose()

    app = FastAPI(title="pm-app API", lifespan=lifespan)
    app.state.engine = engine
    app.state.live_check_engine = check_engine
    app.state.live_connection_engine = connection_engine
    app.state.live_hub = hub
    app.state.live_registry = registry
    app.state.live_access = watcher
    app.state.allowed_origin = identity.allowed_origin
    # Packet 017: the key of the sealed board cursors, random for each process (DEC-28.6).
    app.state.cursor_sealer = CursorSealer.random()
    app.state.oidc = OidcClient(identity)
    app.state.session_limits = session_limits
    # Packet 077: the deploy step of the comments (spec 065 section b, `PM_COMMENTS_ENABLED`).
    app.state.comments_enabled = settings.comments_enabled
    app.add_exception_handler(UnauthenticatedError, _unauthenticated)
    app.add_exception_handler(SessionChangedError, _session_changed)
    for error in _POLICY_PROBLEMS:
        app.add_exception_handler(error, _policy_problem)
    app.add_exception_handler(RequestValidationError, _validation_failed)
    app.add_exception_handler(RevisionConflictError, _revision_conflict)
    app.add_exception_handler(ConflictError, _conflict)
    app.add_exception_handler(ReorderConflictError, _reorder_conflict)
    app.add_exception_handler(WriteRetryExhaustedError, _write_retry_exhausted)
    app.add_middleware(CsrfMiddleware, allowed_origin=identity.allowed_origin)
    app.add_middleware(NoStoreMiddleware)
    app.include_router(health.router)
    app.include_router(auth_router.router)
    app.include_router(users_router.router)
    app.include_router(projects_router.router)
    app.include_router(teams_router.router)
    app.include_router(memberships_router.router)
    app.include_router(tasks_router.router)
    app.include_router(archived_tasks_router.router)  # packet 167
    app.include_router(boards_router.router)
    app.include_router(activity_router.router)
    app.include_router(comments_router.router)
    app.include_router(fields_router.router)
    app.include_router(audit_router.router)
    app.include_router(my_tasks_router.router)
    app.include_router(search_router.router)
    app.include_router(notifications_router.router)
    app.include_router(progress_updates_router.router)
    app.include_router(risks_issues_router.router)
    app.include_router(live_router.router)
    document_session_binding(app)  # packet 051 round 2 (DEC-19)
    return app
