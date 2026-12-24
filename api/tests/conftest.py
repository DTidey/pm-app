"""Shared fixtures for the API tests -- packet 002-api-web-skeleton."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from urllib.parse import quote

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core.config import testcontainers_config

import fake_issuer
from access_support import World, build_world
from docker_gate import require_docker
from identity_support import Browser, identity_settings
from pm.auth.oidc import OidcClient
from pm.config import RuntimeSettings
from pm.main import create_app

# Pinned by tag and digest (DEC-11, packet 003 AC6). 17.12 is the release that postgres:17 named
# on 2026-12-03. The Ryuk image removes the test containers. testcontainers names 0.8.1.
POSTGRES_IMAGE = (
    "postgres:17.12@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9"
)
RYUK_IMAGE = (
    "testcontainers/ryuk:0.8.1"
    "@sha256:bf3f74a47dee0acda89aba4b2fc9c7fdcf994a084db02a2d06566f07baae022e"
)
testcontainers_config.ryuk_image = RYUK_IMAGE
# The Debian-based image has the snakeoil certificate, so the container can serve TLS and the
# tests use sslmode=require, the same path as production (DEC-31.5).
TLS_COMMAND = (
    "postgres -c ssl=on"
    " -c ssl_cert_file=/etc/ssl/certs/ssl-cert-snakeoil.pem"
    " -c ssl_key_file=/etc/ssl/private/ssl-cert-snakeoil.key"
)
# Packet 108: test-only, throwaway data, so no durability. The dev server wrote 713 GB in 22 h,
# much of it from test containers. One make test session wrote 2.27 GB here before (an earlier
# estimate said 3-4 GB) and 6.9 MB after: PGDATA (the image default) stays in memory, and these
# options cut the rest. No test uses replication or logical decoding, so wal_level=minimal.
NON_DURABLE_OPTIONS = (
    " -c fsync=off -c synchronous_commit=off -c full_page_writes=off"
    " -c wal_level=minimal -c max_wal_senders=0"
)
PGDATA = "/var/lib/postgresql/data"
# Docker mount options, not only a size: the testcontainers call passes them on unchanged.
PGDATA_TMPFS_OPTIONS = "size=2g"
RUNTIME_ROLE = "pm_runtime"
RUNTIME_PASSWORD = "runtime-test-only"  # throwaway test container only


@pytest.fixture(autouse=True)
def _clean_pm_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """A developer shell can export PM_ variables. The tests set their own."""
    for name in list(os.environ):
        if name.startswith("PM_"):
            monkeypatch.delenv(name)


@pytest.fixture(scope="session")
def postgres() -> Iterator[PostgresContainer]:
    require_docker(os.environ)
    container = (
        PostgresContainer(POSTGRES_IMAGE, driver="psycopg")
        .with_command(TLS_COMMAND + NON_DURABLE_OPTIONS)
        .with_tmpfs_mount(PGDATA, PGDATA_TMPFS_OPTIONS)
    )
    with container:
        yield container


@pytest.fixture(scope="session")
def owner_url(postgres: PostgresContainer) -> str:
    """The container superuser stands in for the migration (owner) role."""
    return f"{postgres.get_connection_url()}?sslmode=require"


@pytest.fixture(scope="session")
def runtime_url(postgres: PostgresContainer, owner_url: str) -> str:
    """A separate login role with no extra privileges stands in for the runtime role."""
    engine = create_engine(owner_url)
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                f"CREATE ROLE {RUNTIME_ROLE} LOGIN PASSWORD '{RUNTIME_PASSWORD}'"
            )
            grant = f"GRANT CONNECT ON DATABASE {postgres.dbname} TO {RUNTIME_ROLE}"
            connection.execute(text(grant))
    finally:
        engine.dispose()
    host = postgres.get_container_host_ip()
    port = postgres.get_exposed_port(postgres.port)
    return (
        f"postgresql+psycopg://{RUNTIME_ROLE}:{quote(RUNTIME_PASSWORD)}@{host}:{port}/"
        f"{postgres.dbname}?sslmode=require"
    )


# ---- Packet 007-identity-sessions: a migrated database and an application with a fake issuer ----

IDENTITY_DATABASE = "pm_identity"
ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"
IDENTITY_TABLES = '"user", session, login_request, admin_audit'


def with_database(url: str, database: str) -> str:
    return make_url(url).set(database=database).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def identity_urls(owner_url: str, runtime_url: str) -> tuple[str, str]:
    """A separate database at revision head. Alembic grants the runtime role its privileges.

    Returns the owner URL and the runtime URL of that database.
    """
    engine = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql(f"CREATE DATABASE {IDENTITY_DATABASE}")
            connection.exec_driver_sql(
                f"GRANT CONNECT ON DATABASE {IDENTITY_DATABASE} TO {RUNTIME_ROLE}"
            )
    finally:
        engine.dispose()
    owner = with_database(owner_url, IDENTITY_DATABASE)
    with pytest.MonkeyPatch.context() as patch:
        for name in list(os.environ):
            if name.startswith("PM_"):
                patch.delenv(name)
        patch.setenv("PM_MIGRATION_DATABASE_URL", owner)
        patch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
        command.upgrade(Config(str(ALEMBIC_INI)), "head")
    return owner, with_database(runtime_url, IDENTITY_DATABASE)


@pytest.fixture(scope="session")
def owner_engine(identity_urls: tuple[str, str]) -> Iterator[Engine]:
    engine = create_engine(identity_urls[0])
    yield engine
    engine.dispose()


@pytest.fixture
def clean_identity(owner_engine: Engine) -> Engine:
    """Empty identity tables for each test. Returns the owner engine for checks."""
    with owner_engine.begin() as connection:
        connection.exec_driver_sql(f"TRUNCATE {IDENTITY_TABLES} CASCADE")
    return owner_engine


@pytest.fixture
def issuer() -> fake_issuer.FakeIssuer:
    return fake_issuer.FakeIssuer()


@pytest.fixture
async def app(
    identity_urls: tuple[str, str], clean_identity: Engine, issuer: fake_issuer.FakeIssuer
) -> AsyncIterator[FastAPI]:
    identity = identity_settings()
    application = create_app(RuntimeSettings(database_url=identity_urls[1]), identity)
    application.state.oidc = OidcClient(identity, transport=issuer.transport())
    yield application
    await application.state.engine.dispose()
    await application.state.live_check_engine.dispose()  # packet 053: the live check pool
    await application.state.live_connection_engine.dispose()  # packet 055


@pytest.fixture
def browser(app: FastAPI) -> Browser:
    return Browser(app)


# ---- Packet 008-access-model: the access fixture on the owner (migration) role ----


@pytest.fixture
async def owner_async_engine(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[0])
    yield engine
    await engine.dispose()


@pytest.fixture
async def world(clean_identity: Engine, owner_async_engine: AsyncEngine) -> World:
    """Empty tables, then the access fixture and the test-only users."""
    return await build_world(owner_async_engine)
