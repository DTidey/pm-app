"""Minimal FastAPI application (validation 1 and 7). It never creates jobs directly.

`POST /exports` writes the `export_job` row and its outbox event in one SQLAlchemy async
transaction (ADR-0008 item 1). The relay creates the job.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from spike0008.db import sqlalchemy_url
from spike0008.outbox import Event, append_with_session

QUEUE_LIMIT = 20  # JOB-02: 20 queued jobs overall
QUEUE_LIMIT_LOCK = 80080003


class ExportRequest(BaseModel):
    user_id: int
    render_mode: str = "ok"
    render_seconds: list[float] = [0.2]


def create_app(dsn: str) -> FastAPI:
    engine = create_async_engine(sqlalchemy_url(dsn), pool_size=5)
    app = FastAPI()

    @app.post("/exports", status_code=202)
    async def request_export(body: ExportRequest) -> dict[str, Any]:
        try:
            async with AsyncSession(engine) as session, session.begin():
                await session.execute(
                    text("SELECT pg_advisory_xact_lock(:k)"), {"k": QUEUE_LIMIT_LOCK}
                )
                queued = (
                    await session.execute(
                        text("SELECT count(*) FROM export_job WHERE state = 'queued'")
                    )
                ).scalar_one()
                if queued >= QUEUE_LIMIT:
                    raise HTTPException(429, "export queue full")
                export_id = (
                    await session.execute(
                        text(
                            "INSERT INTO export_job"
                            " (user_id, request_revision, render_mode, render_seconds)"
                            " SELECT :u, value, :m, :s FROM disclosure_revision RETURNING id"
                        ),
                        {"u": body.user_id, "m": body.render_mode, "s": body.render_seconds},
                    )
                ).scalar_one()
                payload = {"export_id": export_id, "topic": f"user:{body.user_id}"}
                await append_with_session(session, [Event("export.requested", payload)])
        except IntegrityError:
            raise HTTPException(409, "one export per user") from None
        return {"id": export_id}

    @app.get("/exports/{export_id}")
    async def export_status(export_id: int) -> dict[str, Any]:
        async with AsyncSession(engine) as session:
            row = (
                await session.execute(
                    text(
                        "SELECT j.state, j.attempt, j.error, f.attempt AS file_attempt"
                        " FROM export_job j LEFT JOIN export_file f ON f.export_id = j.id"
                        " WHERE j.id = :id"
                    ),
                    {"id": export_id},
                )
            ).first()
        if row is None:
            raise HTTPException(404)
        return dict(row._mapping)

    app.state.engine = engine  # the caller disposes it
    return app
