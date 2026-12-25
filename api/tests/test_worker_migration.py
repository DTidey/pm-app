"""Alembic revision 0014: the Procrastinate schema and the relay tables -- packet 104 AC2.

Spec 065 section i, the `0014` row: the frozen Procrastinate 3.12.0 `schema.sql`, run on the
migration connection in the migration transaction, the tables `outbox_relay_progress` and
`outbox_job_effect`, and the exact runtime grants. An injected failure after the schema
statements and before the revision update rolls the whole migration back.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import uuid
from collections.abc import Iterator
from importlib import resources
from types import ModuleType
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import HeadMaintainer
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_access_migration import _granted

VERSIONS = ALEMBIC_INI.parent / "src/pm/db/migrations/versions"
SCHEMA_FILE = VERSIONS / "0014_procrastinate_3_12_0_schema.sql"

EXPECTED_GRANTS = {
    "procrastinate_workers": {"SELECT", "INSERT", "UPDATE", "DELETE"},
    "procrastinate_jobs": {"SELECT", "INSERT", "UPDATE", "DELETE"},
    "procrastinate_periodic_defers": {"SELECT", "INSERT", "UPDATE", "DELETE"},
    "procrastinate_events": {"SELECT", "INSERT", "UPDATE", "DELETE"},
    "outbox_relay_progress": {"SELECT", "INSERT", "UPDATE"},
    "outbox_job_effect": {"SELECT", "INSERT"},
}
SEQUENCE_PRIVILEGES = ("USAGE", "SELECT", "UPDATE")

# Every object whose name holds "procrastinate": relations (tables, sequences, indexes),
# functions, types (also the array types) and triggers.
PROCRASTINATE_OBJECTS = """
SELECT count(*) FROM (
    SELECT relname AS name FROM pg_class WHERE relnamespace = 'public'::regnamespace
    UNION ALL SELECT proname FROM pg_proc WHERE pronamespace = 'public'::regnamespace
    UNION ALL SELECT typname FROM pg_type WHERE typnamespace = 'public'::regnamespace
    UNION ALL SELECT tgname FROM pg_trigger
) AS object WHERE strpos(name, 'procrastinate') > 0
"""
RELAY_TABLES = (
    "SELECT count(*) FROM pg_class WHERE relnamespace = 'public'::regnamespace"
    " AND relname IN ('outbox_relay_progress', 'outbox_job_effect')"
)


def _migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_0014", VERSIONS / "0014_job_worker.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sequence_privileges(engine: Engine, sequence: str) -> set[str]:
    return {
        privilege
        for privilege in SEQUENCE_PRIVILEGES
        if scalar(
            engine,
            "SELECT has_sequence_privilege(:role, :sequence, :privilege)",
            role=RUNTIME_ROLE,
            sequence=sequence,
            privilege=privilege,
        )
    }


# AC2 (spec 065 section i): the runtime role gets exactly these table privileges
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert {table: _granted(owner_engine, table) for table in EXPECTED_GRANTS} == EXPECTED_GRANTS


# AC2: USAGE, and nothing more, on the sequence of each Procrastinate table
def test_runtime_role_sequence_privileges(owner_engine: Engine) -> None:
    sequences = {
        scalar(owner_engine, "SELECT pg_get_serial_sequence(:t, 'id')", t=table)
        for table in _migration().PROCRASTINATE_TABLES
    }
    assert sequences == {f"public.{table}_id_seq" for table in _migration().PROCRASTINATE_TABLES}
    assert {name: _sequence_privileges(owner_engine, name) for name in sequences} == dict.fromkeys(
        sequences, {"USAGE"}
    )


# AC2: an explicit EXECUTE grant to the runtime role on every `procrastinate_` function, and the
# migration lists every function of the schema
def test_runtime_role_function_grants(owner_engine: Engine) -> None:
    with owner_engine.connect() as connection:
        found = connection.exec_driver_sql(
            "SELECT p.proname, bool_or(acl.grantee = %(role)s::regrole"
            " AND acl.privilege_type = 'EXECUTE')"
            " FROM pg_proc AS p LEFT JOIN LATERAL aclexplode(p.proacl) AS acl ON true"
            " WHERE p.pronamespace = 'public'::regnamespace AND starts_with(p.proname,"
            " 'procrastinate_') GROUP BY p.proname",
            {"role": RUNTIME_ROLE},
        ).all()
    granted = {name: explicit for name, explicit in found}
    assert set(granted) == set(_migration().PROCRASTINATE_FUNCTIONS)
    assert all(granted.values()), granted


# AC2: the frozen file is the `schema.sql` of the installed Procrastinate, which is 3.12.0
def test_frozen_schema_is_the_package_schema() -> None:
    assert importlib.metadata.version("procrastinate") == "3.12.0"
    package = (resources.files("procrastinate.sql") / "schema.sql").read_bytes()
    assert SCHEMA_FILE.read_bytes() == package


# AC2: one head, and 0014 is on 0013
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0014")
    assert revision is not None
    assert revision.down_revision == "0013"


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0013, migrated with the runtime role grants."""
    name = f"pm_worker_{uuid.uuid4().hex[:12]}"
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql(f"CREATE DATABASE {name}")
    finally:
        admin.dispose()
    url = with_database(owner_url, name)
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "0013")
    engine = create_engine(url)
    yield config, engine
    engine.dispose()


def _version(engine: Engine) -> Any:
    return scalar(engine, "SELECT version_num FROM alembic_version")


# AC2: the downgrade removes every Procrastinate object and the relay tables. A second upgrade
# creates them again with the same grants.
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    assert scalar(engine, PROCRASTINATE_OBJECTS) == 0
    command.upgrade(config, "0014")  # packet 110: head is 0015
    assert scalar(engine, PROCRASTINATE_OBJECTS) > 0
    execute(engine, "INSERT INTO outbox_relay_progress (consumer, last_pos) VALUES ('jobs', 0)")
    execute(
        engine, "INSERT INTO procrastinate_jobs (queue_name, task_name) VALUES ('default', 't')"
    )
    command.downgrade(config, "0013")
    assert (scalar(engine, PROCRASTINATE_OBJECTS), scalar(engine, RELAY_TABLES)) == (0, 0)
    command.upgrade(config, "0014")
    assert _version(engine) == "0014"
    assert {table: _granted(engine, table) for table in EXPECTED_GRANTS} == EXPECTED_GRANTS


class InjectedFailure(Exception):
    pass


# AC2 (spec 065 section i, the I3-18 test): a failure after the schema statements and before the
# revision update rolls back the whole migration. No `procrastinate_` object and no relay table
# remains, the revision stays 0013, and a second run succeeds.
def test_injected_failure_rolls_back(
    fresh_database: tuple[Config, Engine], monkeypatch: pytest.MonkeyPatch
) -> None:
    config, engine = fresh_database
    reached: list[int] = []
    update_to_step = HeadMaintainer.update_to_step

    def failing_update(self: HeadMaintainer, step: Any) -> None:
        if "0014" in step.to_revisions:
            reached.append(scalar_in_transaction(self))
            raise InjectedFailure
        update_to_step(self, step)

    monkeypatch.setattr(HeadMaintainer, "update_to_step", failing_update)
    with pytest.raises(InjectedFailure):
        command.upgrade(config, "0014")
    assert reached and reached[0] > 0  # the schema statements had run
    assert (scalar(engine, PROCRASTINATE_OBJECTS), scalar(engine, RELAY_TABLES)) == (0, 0)
    assert _version(engine) == "0013"
    monkeypatch.setattr(HeadMaintainer, "update_to_step", update_to_step)
    command.upgrade(config, "0014")  # packet 110: head is 0015
    assert _version(engine) == "0014"
    assert scalar(engine, RELAY_TABLES) == 2


def scalar_in_transaction(maintainer: HeadMaintainer) -> int:
    """The Procrastinate objects that the open migration transaction sees."""
    bind = maintainer.context.connection
    assert bind is not None
    return int(bind.exec_driver_sql(PROCRASTINATE_OBJECTS).scalar_one())


# AC2 adversarial: the runtime role cannot drop or empty the job tables, change a guard row or
# delete the relay cursor
@pytest.mark.parametrize(
    "statement",
    [
        "DROP TABLE procrastinate_jobs",
        "TRUNCATE procrastinate_jobs",
        "UPDATE outbox_job_effect SET job_kind = 'x'",
        "DELETE FROM outbox_job_effect",
        "DELETE FROM outbox_relay_progress",
    ],
    ids=["drop-jobs", "truncate-jobs", "update-guard", "delete-guard", "delete-cursor"],
)
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="must be owner|permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()
