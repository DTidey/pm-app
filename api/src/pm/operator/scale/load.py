"""Load the scale profile: the refusals, then COPY in one transaction (packet 046).

The transaction follows `dev-seed` (DEC-29.4): `disclosure_revision` FOR UPDATE first, the
outbox lock last. The load writes memberships and grants, so it increments the revision once and
adds one `access.changed` event (AC-25 rule 20).

Every step that changes state is transactional, so a failure leaves the database as it was:
the sequences restart with ALTER SEQUENCE (setval() is not undone on rollback), and ANALYZE
runs before the commit. PostgreSQL 17 docs: "a RESTART operation on a sequence is
transactional".
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from alembic.script import ScriptDirectory
from psycopg import sql
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection

import pm.db
from pm.live.outbox import OutboxEvents, publish
from pm.operator.scale.rows import ScaleData
from pm.policy.write import bump_disclosure_revision, lock_disclosure_revision

DEV_DATABASE = "pm_app_dev"  # the shared development database (DEC-31.5): never a target
ACCESS_KIND = "fixture_scale"
# Tables that an empty database at head can hold rows in: the Alembic revision, the one
# revision row (migration 0003) and internal events.
INTERNAL_TABLES = frozenset({"alembic_version", "disclosure_revision", "outbox"})
SEQUENCES = {"project": "project_display_number_seq", "task": "task_display_number_seq"}
# Every relation that the load writes, in load order (round 3: a missing one is a refusal).
LOADED_TABLES = (
    "user", "team", "team_membership", "project", "project_access_grant", "task",
    "task_assignment", "activity",
)  # fmt: skip
# Round 4: every sequence the load uses. publish() takes nextval('outbox_pos') after COPY. The
# schema has no other sequence and no identity column, and COPY writes every ID itself.
_REQUIRED = (
    *LOADED_TABLES, *SEQUENCES.values(), "disclosure_revision", "outbox", "outbox_pos",
)  # fmt: skip
LOCK_NOT_AVAILABLE = "55P03"
_MIGRATIONS = Path(pm.db.__file__).parent / "migrations"


class Refused(Exception):
    """The command refuses the target. The message says why."""


def _is_dev_database(name: str | None) -> bool:
    return name is not None and name.strip().lower() == DEV_DATABASE


def refuse_dev_database(names: list[str]) -> None:
    """Refuse `pm_app_dev` before any connection. `names` come from the URL: the path and a
    `dbname` query parameter (`target_database_names()`)."""
    if any(_is_dev_database(name) for name in names):
        raise Refused(f"the database {DEV_DATABASE} is the shared development database")


def code_head() -> str:
    head = ScriptDirectory(str(_MIGRATIONS)).get_current_head()
    if head is None:
        raise Refused("the code has no Alembic head")
    return head


# Every ordinary and partitioned table in every schema that is not a system schema. A partition
# is part of its parent. The internal tables of the current schema are not checked.
_CHECKED_TABLES = text(
    "SELECT n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
    " WHERE c.relkind IN ('r', 'p') AND NOT c.relispartition"
    " AND n.nspname NOT IN ('pg_catalog', 'information_schema')"
    " AND n.nspname NOT LIKE 'pg\\_toast%' AND n.nspname NOT LIKE 'pg\\_temp\\_%'"
    " AND NOT (n.nspname = current_schema() AND c.relname = ANY(:internal))"
    " ORDER BY n.nspname, c.relname"
)


async def _non_empty_tables(connection: AsyncConnection) -> list[str]:
    """Lock every checked table IN EXCLUSIVE MODE, then return the ones with rows, as
    `schema.table`. The lock blocks every insert and row lock of another transaction until the
    commit, and still allows reads (PostgreSQL 17, "Table-Level Locks"). So no row can arrive
    between the check and the commit."""
    rows = await connection.execute(_CHECKED_TABLES, {"internal": sorted(INTERNAL_TABLES)})
    quote = connection.dialect.identifier_preparer.quote
    # The names come from the catalogue and are quoted, never from input.
    tables = [(f"{schema}.{name}", f"{quote(schema)}.{quote(name)}") for schema, name in rows]
    if not tables:
        return []
    names = ", ".join(quoted for _label, quoted in tables)
    try:
        # NOWAIT (round 3): a writer that already holds a lock on one of these tables, for
        # example a sign-in between its "user" and session inserts, makes the load refuse at
        # once. A wait here can deadlock with it, because the lock order is the name order.
        await connection.execute(text(f"LOCK TABLE {names} IN EXCLUSIVE MODE NOWAIT"))
    except DBAPIError as error:
        if getattr(error.orig, "sqlstate", None) != LOCK_NOT_AVAILABLE:
            raise
        raise Refused("the database is busy: another transaction writes to it") from error
    found = []
    for label, quoted in tables:
        exists = f"SELECT EXISTS (SELECT 1 FROM {quoted})"  # nosec B608
        if await connection.scalar(text(exists)):
            found.append(label)
    return found


async def _exists(connection: AsyncConnection, name: str) -> bool:
    """True when the name resolves to a relation in the search path. Reads the catalogue only."""
    found = await connection.scalar(text("SELECT to_regclass(:name)"), {"name": f'"{name}"'})
    return found is not None


async def _check_schema(connection: AsyncConnection) -> str:
    """Round 3: the name, the Alembic revision and every relation of the load, before any
    application lock. A missing table is a refusal, never a raw driver error. Round 4: every
    sequence of the load and the one `disclosure_revision` row too."""
    if _is_dev_database(await connection.scalar(text("SELECT current_database()"))):
        raise Refused(f"the database {DEV_DATABASE} is the shared development database")
    head = code_head()
    if not await _exists(connection, "alembic_version"):
        raise Refused(f"the database has no Alembic revision. Run migrate to {head} first")
    revision = await connection.scalar(text("SELECT version_num FROM alembic_version"))
    if revision != head:
        raise Refused(f"the schema revision is {revision}, and the generator needs {head}")
    missing = [name for name in _REQUIRED if not await _exists(connection, name)]
    if missing:
        raise Refused(f"the schema has no {', '.join(missing)} at revision {head}")
    # Round 4: without the row, FOR UPDATE locks nothing and the increment updates nothing, so
    # the load would succeed with no access change. The runtime role cannot delete it.
    rows = await connection.scalar(text("SELECT count(*) FROM disclosure_revision"))
    if rows != 1:
        raise Refused(
            f"the table disclosure_revision has {rows} rows, and the load needs its one row"
        )
    return head


async def prepare_load(connection: AsyncConnection) -> str:
    """Check the target, then take the first lock (DEC-29.4 step 1) and lock every checked
    table. Return the schema revision.

    The checks before the first lock read only the catalogue and `alembic_version`."""
    head = await _check_schema(connection)
    await lock_disclosure_revision(connection, exclusive=True)
    tables = await _non_empty_tables(connection)
    if tables:
        raise Refused(f"the database is not empty: {', '.join(tables)}")
    return head


async def _copy(driver: Any, data: ScaleData) -> None:
    async with driver.cursor() as cursor:
        for table in data.tables:
            columns = sql.SQL(", ").join(sql.Identifier(column) for column in table.columns)
            statement = sql.SQL("COPY {} ({}) FROM STDIN").format(
                sql.Identifier(table.name), columns
            )
            async with cursor.copy(statement) as copy:
                for row in table.rows:
                    await copy.write_row(row)


async def _restart_sequences(connection: AsyncConnection, data: ScaleData) -> None:
    """The next display numbers follow the loaded ones. RESTART is transactional."""
    quote = connection.dialect.identifier_preparer.quote
    for table, sequence in SEQUENCES.items():
        start = len(data.table(table).rows) + 1
        await connection.execute(text(f"ALTER SEQUENCE {quote(sequence)} RESTART WITH {start:d}"))


async def write_scale_fixture(connection: AsyncConnection, data: ScaleData) -> None:
    """COPY every table in foreign key order, restart the display number sequences and analyse
    the loaded tables. Then increment the disclosure revision and publish one `access.changed`
    event, the outbox lock last. After prepare_load(), in the same transaction."""
    raw = await connection.get_raw_connection()
    await _copy(raw.driver_connection, data)
    await _restart_sequences(connection, data)
    quote = connection.dialect.identifier_preparer.quote
    tables = ", ".join(quote(table.name) for table in data.tables)
    await connection.execute(text(f"ANALYZE {tables}"))  # planner statistics for packet 033
    events = OutboxEvents()
    await bump_disclosure_revision(connection, events, {"kind": ACCESS_KIND})
    await publish(connection, events)
