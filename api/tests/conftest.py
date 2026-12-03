"""Shared fixtures for the API tests -- packet 002-api-web-skeleton."""

from __future__ import annotations

import os
from collections.abc import Iterator
from urllib.parse import quote

import pytest
from sqlalchemy import create_engine, text
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core.config import testcontainers_config

from docker_gate import require_docker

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
    container = PostgresContainer(POSTGRES_IMAGE, driver="psycopg").with_command(TLS_COMMAND)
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
