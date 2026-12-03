"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from pm import health
from pm.config import RuntimeSettings
from pm.db import log_redaction
from pm.db.engine import create_runtime_engine


def create_app(settings: RuntimeSettings | None = None) -> FastAPI:
    """Build the application. Without settings, read them from the environment."""
    settings = settings if settings is not None else RuntimeSettings()
    log_redaction.install()
    engine = create_runtime_engine(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(title="pm-app API", lifespan=lifespan)
    app.state.engine = engine
    app.include_router(health.router)
    return app
