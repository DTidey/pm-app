"""Application factory and probes without a database -- packet 002-api-web-skeleton.

AC3, AC4 and the failure side of AC5. These tests need no Docker.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import pytest
import uvicorn
from fastapi import FastAPI
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncEngine

import pm.__main__
from asgi_client import get
from identity_support import identity_settings
from pm import health
from pm.config import RuntimeSettings
from pm.main import create_app

LEAK_USER = "leakuser"
LEAK_PASSWORD = "leak-password-7f3a"
LEAK_DB = "leakdb"
UNAVAILABLE = b'{"status":"unavailable"}'
IDENTITY_ENVIRONMENT = {
    "PM_OIDC_ISSUER": "https://issuer.example.invalid",
    "PM_OIDC_CLIENT_ID": "pm-app",
    "PM_OIDC_CLIENT_SECRET": "placeholder-secret",
    "PM_OIDC_REDIRECT_URI": "https://pm.example.invalid/auth/callback",
}


def _url(host: str, port: int) -> str:
    return (
        f"postgresql+psycopg://{LEAK_USER}:{LEAK_PASSWORD}@{host}:{port}/{LEAK_DB}?sslmode=require"
    )


def _settings(url: str) -> RuntimeSettings:
    return RuntimeSettings(database_url=url)


@asynccontextmanager
async def _app(url: str) -> AsyncIterator[FastAPI]:
    app = create_app(_settings(url), identity_settings())
    try:
        yield app
    finally:
        await app.state.engine.dispose()


def _assert_no_leak(text: str, host: str) -> None:
    for secret in (LEAK_USER, LEAK_PASSWORD, LEAK_DB, host, "psycopg", "OperationalError"):
        assert secret not in text


# AC3: the factory builds an async SQLAlchemy engine on psycopg 3
async def test_create_app_uses_async_psycopg_engine() -> None:
    async with _app(_url("127.0.0.1", 1)) as app:
        engine = app.state.engine
        assert isinstance(engine, AsyncEngine)
        assert engine.url.drivername == "postgresql+psycopg"
        assert engine.dialect.driver == "psycopg"
        assert engine.dialect.is_async


# AC3: without arguments, the factory reads the settings from the environment
async def test_create_app_reads_settings_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PM_DATABASE_URL", _url("db.example.internal", 5432))
    for name, value in IDENTITY_ENVIRONMENT.items():
        monkeypatch.setenv(name, value)
    app = create_app()
    try:
        assert app.state.engine.url.host == "db.example.internal"
    finally:
        await app.state.engine.dispose()


# AC1, AC3: the factory refuses to start without a runtime URL
def test_create_app_without_url_fails() -> None:
    with pytest.raises(ValidationError):
        create_app()


# AC3: `python -m pm` runs Uvicorn with the factory
def test_main_module_runs_uvicorn_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: calls.append((a, k)))
    pm.__main__.main()
    # Packet 007: no access log, because /auth/callback carries the code and state in the URL.
    assert calls == [(("pm.main:create_app",), {"factory": True, "access_log": False})]


class _ExplodingEngine:
    """An engine stand-in that fails the test on any database call."""

    def connect(self) -> None:
        raise AssertionError("/healthz must not call the database")


# AC4: /healthz answers without a database call, also with an unreachable database
async def test_healthz_without_database() -> None:
    async with _app(_url("127.0.0.1", 1)) as app:
        real_engine = app.state.engine
        app.state.engine = _ExplodingEngine()
        try:
            status, body = await get(app, "/healthz")
        finally:
            app.state.engine = real_engine
    assert status == 200
    assert json.loads(body) == {"status": "ok"}


# AC5: a refused connection gives 503 with the fixed body and no connection details
async def test_readyz_unavailable_connection_refused() -> None:
    async with _app(_url("127.0.0.1", 1)) as app:
        status, body = await get(app, "/readyz")
    assert status == 503
    assert body == UNAVAILABLE
    _assert_no_leak(body.decode(), "127.0.0.1")


# AC5 adversarial: a host that does not resolve gives the same fixed body
async def test_readyz_unavailable_unknown_host() -> None:
    host = "pm-leak-host.invalid"
    async with _app(_url(host, 5432)) as app:
        status, body = await get(app, "/readyz")
    assert status == 503
    assert body == UNAVAILABLE
    _assert_no_leak(body.decode(), host)


class _HangingEngine:
    """An engine stand-in whose connection attempt never finishes."""

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[None]:
        await asyncio.sleep(60)
        yield


# AC5 adversarial: a database that does not answer in time gives 503, not a hung probe
async def test_readyz_unavailable_on_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health, "READY_TIMEOUT_SECONDS", 0.05)
    async with _app(_url("127.0.0.1", 1)) as app:
        real_engine = app.state.engine
        app.state.engine = _HangingEngine()
        try:
            status, body = await get(app, "/readyz")
        finally:
            app.state.engine = real_engine
    assert (status, body) == (503, UNAVAILABLE)


# AC5 adversarial: the log line names the exception class only, never connection details
async def test_readyz_log_has_no_connection_details(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger="pm.health")
    async with _app(_url("127.0.0.1", 1)) as app:
        await get(app, "/readyz")
    messages = [r.getMessage() for r in caplog.records if r.name == "pm.health"]
    assert messages == ["Database readiness check failed: OperationalError"]
    for record in caplog.records:
        assert LEAK_PASSWORD not in record.getMessage()
        assert record.exc_info is None


class _BrokenEngine:
    """An engine stand-in with a programming error, not a database failure."""

    def connect(self) -> None:
        raise RuntimeError("bug")


# AC5 adversarial: a programming error is not reported as "unavailable"
async def test_readyz_does_not_hide_programming_errors() -> None:
    async with _app(_url("127.0.0.1", 1)) as app:
        real_engine = app.state.engine
        app.state.engine = _BrokenEngine()
        try:
            with pytest.raises(RuntimeError, match="bug"):
                await get(app, "/readyz")
        finally:
            app.state.engine = real_engine
