"""Shared fixtures for the API tests -- packet 002-api-web-skeleton."""

from __future__ import annotations

import os
from collections.abc import Iterator
from urllib.parse import quote

import pytest
from sqlalchemy import create_engine, text
from testcontainers.community.postgres import PostgresContainer

from docker_gate import require_docker

POSTGRES_IMAGE = "postgres:17"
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
