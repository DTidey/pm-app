"""The throwaway database of the API measurement (packet 033).

Either a PostgreSQL 17.12 test container with TLS, migrated and loaded with the FIX-02 profile
(the same image and TLS command as api/tests/conftest.py and the ADR-0008 spike), or the runtime
URL of a database that an operator prepared with `fixture-scale`. Never `pm_app_dev`.
"""

from __future__ import annotations

import asyncio
import contextlib
import datetime
import os
import re
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from urllib.parse import quote

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from testcontainers.community.postgres import PostgresContainer

from conftest import ALEMBIC_INI, POSTGRES_IMAGE, RUNTIME_ROLE, TLS_COMMAND
from pm.auth.sessions import SessionLimits, create_session
from pm.operator.database import url_database_names
from pm.operator.scale import profile as p
from pm.operator.scale.generate import generate
from pm.operator.scale.load import Refused, prepare_load, refuse_dev_database, write_scale_fixture
from pm.operator.scale.people import subject

FIX02_ACCOUNTS = 350
CONTAINER_DATABASE = "pm_measure"
# Round 3 (finding 8): the full FIX-02 size (06-delivery-and-acceptance, FIX-02, packet 046)
FIX02_SIZE = {
    "fix02 accounts": FIX02_ACCOUNTS,
    "teams": 20,
    "projects": 500,
    "tasks": p.FULL.project_tasks + p.FULL.operational_tasks,
    "largest board tasks": p.FULL.largest_board,
}
COUNTS = (
    ("teams", "SELECT count(*) FROM team"),
    ("projects", "SELECT count(*) FROM project"),
    ("tasks", "SELECT count(*) FROM task"),
)
MEASURE_PASSWORD = "measure-runtime-only"  # throwaway test container only
LIMITS = SessionLimits(3600, 28800)
ISSUER = "https://issuer.measure.invalid"
ADMINISTRATOR = 1  # fix02-user-0001, a service administrator of the profile
# Contributors outside the workload: the access changes move their memberships (accounts 0026 to
# 0050 are enabled Contributors, packet 046 "Generated data rules").
SPARE_CONTRIBUTORS = range(26, 51)


@dataclass(frozen=True)
class Target:
    runtime_url: str
    environment: str


# Round 3 (finding 8): the only database names that the tool accepts. A throwaway measurement
# database is `pm_measure` or `pm_measure_<suffix>`.
THROWAWAY_NAME = re.compile(r"pm_measure(_[a-z0-9]+)*")


def check_target(url: str) -> None:
    """Refuse a URL before any connection (AC14). It must name its database in the path, so
    `PGDATABASE` or the role name cannot choose one, and every name in the URL must be a
    throwaway measurement database. `pm_app_dev` is refused by name in any letter case."""
    names = url_database_names(url)
    refuse_dev_database(names)
    if not make_url(url).database:
        raise Refused("the URL names no database, so PGDATABASE or the role name would choose it")
    other = [name for name in names if not THROWAWAY_NAME.fullmatch(name)]
    if other:
        raise Refused(f"not a throwaway measurement database (pm_measure...): {other}")


@contextlib.contextmanager
def test_container(seed: int) -> Iterator[Target]:
    """A new PostgreSQL 17.12 container with TLS, at the Alembic head, with FIX-02 at full size."""
    container = PostgresContainer(POSTGRES_IMAGE, driver="psycopg", dbname=CONTAINER_DATABASE)
    container = container.with_command(TLS_COMMAND)
    with container:
        owner = f"{container.get_connection_url()}?sslmode=require"
        _create_runtime_role(owner, container.dbname)
        _migrate(owner)
        asyncio.run(_load_fix02(owner, seed))
        host = container.get_container_host_ip()
        port = container.get_exposed_port(container.port)
        runtime = (
            f"postgresql+psycopg://{RUNTIME_ROLE}:{quote(MEASURE_PASSWORD)}@{host}:{port}/"
            f"{container.dbname}?sslmode=require"
        )
        check_target(runtime)
        image = POSTGRES_IMAGE.split("@")[0]
        version = _version(owner)
        yield Target(runtime, f"PostgreSQL {version} test container ({image}), TLS, local Docker")


def _create_runtime_role(owner: str, database: str) -> None:
    engine = create_engine(owner)
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                f"CREATE ROLE {RUNTIME_ROLE} LOGIN PASSWORD '{MEASURE_PASSWORD}'"
            )
            connection.execute(text(f"GRANT CONNECT ON DATABASE {database} TO {RUNTIME_ROLE}"))
    finally:
        engine.dispose()


def _migrate(owner: str) -> None:
    saved = {
        name: os.environ.get(name)
        for name in ("PM_MIGRATION_DATABASE_URL", "PM_RUNTIME_DATABASE_ROLE")
    }
    os.environ["PM_MIGRATION_DATABASE_URL"] = owner
    os.environ["PM_RUNTIME_DATABASE_ROLE"] = RUNTIME_ROLE
    try:
        command.upgrade(Config(str(ALEMBIC_INI)), "head")
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def _version(owner: str) -> str:
    engine = create_engine(owner)
    try:
        with engine.connect() as connection:
            return str(connection.exec_driver_sql("SHOW server_version").scalar())
    finally:
        engine.dispose()


async def _load_fix02(owner: str, seed: int) -> None:
    engine = create_async_engine(owner)
    reference = datetime.datetime.now(datetime.UTC).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    try:
        async with engine.connect() as connection:
            await connection.execution_options(isolation_level="READ COMMITTED")
            async with connection.begin():
                await prepare_load(connection)
                await write_scale_fixture(connection, generate(seed, reference, ISSUER, p.FULL))
    finally:
        await engine.dispose()


@dataclass(frozen=True)
class Fixture:
    """The FIX-02 rows that the measurement uses, read from the database."""

    users: dict[str, uuid.UUID]
    largest_project: uuid.UUID


async def read_fixture(engine: AsyncEngine) -> Fixture:
    """The FIX-02 accounts by subject and the largest board. Refuse a database without them."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text('SELECT okta_subject, id FROM "user" WHERE okta_subject LIKE :pattern'),
            {"pattern": "fix02-user-%"},
        )
        users = {str(row.okta_subject): row.id for row in rows}
        largest = (
            await connection.execute(
                text(
                    "SELECT project_id FROM task WHERE project_id IS NOT NULL"
                    " GROUP BY project_id ORDER BY count(*) DESC LIMIT 1"
                )
            )
        ).scalar()
        counts = {name: (await connection.execute(text(sql))).scalar() for name, sql in COUNTS}
        largest_tasks = (
            await connection.execute(
                text("SELECT count(*) FROM task WHERE project_id = :p"), {"p": largest}
            )
        ).scalar()
    counts |= {"fix02 accounts": len(users), "largest board tasks": largest_tasks}
    wrong = {name: n for name, n in counts.items() if n != FIX02_SIZE[name]}
    if wrong or largest is None:
        raise Refused(f"the database does not hold FIX-02 at full size: {wrong}")
    return Fixture(users, largest)


async def new_sessions(engine: AsyncEngine, users: list[uuid.UUID]) -> list[str]:
    """One new session for each user, in one transaction. Return the tokens."""
    async with engine.begin() as connection:
        return [await create_session(connection, user, LIMITS) for user in users]


def workload_subjects() -> list[str]:
    return [subject(number) for number in p.WORKLOAD]


def spare_subjects() -> list[str]:
    return [subject(number) for number in SPARE_CONTRIBUTORS]


def administrator_subject() -> str:
    return subject(ADMINISTRATOR)
