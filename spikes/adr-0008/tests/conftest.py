"""Fixtures for the ADR-0008 spike tests (packet 010). `make spike-0008` runs them.

One PostgreSQL 17 container (with TLS, as the central instance, DEC-31.5) serves the session.
Each test gets its own database with the spike schema and the Procrastinate schema.
"""

from __future__ import annotations

import sys
import uuid
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core.config import testcontainers_config

SPIKE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SPIKE_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from spike_support import Processes  # noqa: E402

from spike0008.db import apply_schema  # noqa: E402

# The same pins as api/tests/conftest.py (DEC-11): PostgreSQL 17.12 and Ryuk 0.8.1.
POSTGRES_IMAGE = (
    "postgres:17.12@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9"
)
testcontainers_config.ryuk_image = (
    "testcontainers/ryuk:0.8.1"
    "@sha256:bf3f74a47dee0acda89aba4b2fc9c7fdcf994a084db02a2d06566f07baae022e"
)
TLS_COMMAND = (
    "postgres -c ssl=on"
    " -c ssl_cert_file=/etc/ssl/certs/ssl-cert-snakeoil.pem"
    " -c ssl_key_file=/etc/ssl/private/ssl-cert-snakeoil.key"
    " -c max_connections=300"
)


@pytest.fixture(scope="session")
def postgres() -> Iterator[PostgresContainer]:
    container = PostgresContainer(POSTGRES_IMAGE, driver=None).with_command(TLS_COMMAND)
    container.with_name(f"spike0008-pg-{uuid.uuid4().hex[:8]}")
    with container:
        yield container


def _url(container: PostgresContainer, dbname: str) -> str:
    host = container.get_container_host_ip()
    port = container.get_exposed_port(5432)
    user, password = container.username, container.password
    return f"postgresql://{user}:{password}@{host}:{port}/{dbname}?sslmode=require"


@pytest.fixture
def dsn(postgres: PostgresContainer) -> str:
    """A new database for this test, with the spike schema."""
    name = f"spike_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(_url(postgres, postgres.dbname), autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')  # type: ignore[arg-type]
    url = _url(postgres, name)
    apply_schema(url)
    return url


@pytest.fixture
def processes(dsn: str, tmp_path: Path) -> Iterator[Processes]:
    procs = Processes(dsn, tmp_path, SPIKE_ROOT)
    try:
        yield procs
    finally:
        procs.kill_all()
