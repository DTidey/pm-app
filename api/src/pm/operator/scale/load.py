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

import asyncio
from pathlib import Path
from typing import Any, NamedTuple

import psycopg
from alembic.script import ScriptDirectory
from psycopg import sql
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

import pm.db
from pm.live.outbox import OutboxEvents, publish
from pm.operator.scale.rows import ScaleData
from pm.policy.write import bump_disclosure_revision

DEV_DATABASE = "pm_app_dev"  # the shared development database (DEC-31.5): never a target
ACCESS_KIND = "fixture_scale"
# Tables that an empty database at head can hold rows in: the Alembic revision, the one
# revision row (migration 0003) and internal events.
INTERNAL_TABLES = frozenset({"alembic_version", "disclosure_revision", "outbox"})
SEQUENCES = {"project": "project_display_number_seq", "task": "task_display_number_seq"}
# Every relation that the load writes, in load order (round 3: a missing one is a refusal).
LOADED_TABLES = (
    "user", "team", "team_membership", "project", "project_access_grant", "field_definition",
    "task", "task_assignment", "activity",
)  # fmt: skip
# Round 4: every sequence the load uses. publish() takes nextval('outbox_pos') after COPY. The
# schema has no other sequence and no identity column, and COPY writes every ID itself.
_REQUIRED = (
    *LOADED_TABLES, *SEQUENCES.values(), "disclosure_revision", "outbox", "outbox_pos",
)  # fmt: skip
# The same row lock as lock_disclosure_revision(exclusive=True). No identifier is interpolated.
_LOCK_REVISION = "SELECT value FROM disclosure_revision FOR UPDATE"
# Packet 058: the waits between the five NOWAIT tries of the table lock, 1.5 seconds in total.
LOCK_RETRY_DELAYS = (0.1, 0.2, 0.4, 0.8)
# Packet 058 round 3: the longest lock wait of a read of the emptiness check. A read waits only
# for a lock that another session takes after the check _HELD_BY_OTHERS, and the whole check ends
# far under the default deadlock_timeout of 1 second. A wait ends as the busy refusal.
_READ_WAIT = "SET LOCAL lock_timeout = '100ms'"
# Round 3: ACCESS EXCLUSIVE, the only mode that conflicts with the ACCESS SHARE lock of a read,
# held by another session on a checked table, a partition of it or an index of either. The
# planner of a read locks every index of the table, and LOCK TABLE cannot lock an index.
_HELD_BY_OTHERS = text(
    "WITH RECURSIVE tree(relid) AS (SELECT unnest(CAST(:tables AS oid[]))"
    " UNION ALL SELECT i.inhrelid FROM pg_inherits i JOIN tree ON i.inhparent = tree.relid),"
    " objects AS (SELECT relid FROM tree"
    " UNION ALL SELECT i.indexrelid FROM pg_index i JOIN tree ON i.indrelid = tree.relid)"
    " SELECT EXISTS (SELECT 1 FROM pg_locks l JOIN objects o ON o.relid = l.relation"
    " WHERE l.granted AND l.mode = 'AccessExclusiveLock'"
    " AND l.pid IS DISTINCT FROM pg_backend_pid()"
    " AND l.database = (SELECT oid FROM pg_database WHERE datname = current_database()))"
)
BUSY = "the database is busy: another transaction writes to it"
# Round 7: the name-resolution and wrong-object errors of a statement that names a listed table
# after another session renamed, dropped or replaced it: no table (42P01), no schema (3F000), no
# object (42704), or another kind of object under the name, for example a sequence (42809).
_NAME_ERRORS = (
    psycopg.errors.UndefinedTable,
    psycopg.errors.InvalidSchemaName,
    psycopg.errors.UndefinedObject,
    psycopg.errors.WrongObjectType,
)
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
    "SELECT n.nspname, c.relname, c.oid FROM pg_class c"
    " JOIN pg_namespace n ON n.oid = c.relnamespace"
    " WHERE c.relkind IN ('r', 'p') AND NOT c.relispartition"
    " AND n.nspname NOT IN ('pg_catalog', 'information_schema')"
    " AND n.nspname NOT LIKE 'pg\\_toast%' AND n.nspname NOT LIKE 'pg\\_temp\\_%'"
    " AND NOT (n.nspname = current_schema() AND c.relname = ANY(:internal))"
    " ORDER BY n.nspname, c.relname"
)


async def _driver(connection: AsyncConnection, statement: sql.Composable) -> Any:
    """Run a statement with identifiers in it on the driver, in the same transaction, and return
    the first value of its first row, if it has a result. Round 5: text() reads a colon in a name
    as a bind marker ("\\:" becomes ":"), so every statement that names a table or a sequence
    composes it with psycopg `sql.Identifier` and runs here instead."""
    raw = await connection.get_raw_connection()
    driver: Any = raw.driver_connection  # psycopg.AsyncConnection, as in _copy()
    async with driver.cursor() as cursor:
        await cursor.execute(statement)
        row = await cursor.fetchone() if cursor.description else None
    return None if row is None else row[0]


async def _try_lock(connection: AsyncConnection, lock: sql.Composable, tables: list[Table]) -> bool:
    """One NOWAIT try in a savepoint, so a refused lock leaves the transaction usable. Round 7:
    a name error after a change of a listed table (renamed, dropped or replaced) is a busy
    refusal. The identity check decides: the same tables re-raise the error."""
    try:
        async with connection.begin_nested():
            await _driver(connection, lock)
    except psycopg.errors.LockNotAvailable:
        return False
    except _NAME_ERRORS as error:
        if await _same_tables(connection, tables):
            raise
        raise Refused(BUSY) from error
    return True


async def _lock_with_retries(
    connection: AsyncConnection, lock: sql.Composable, tables: list[Table]
) -> bool:
    """Packet 058: try the NOWAIT lock again after each delay. Autovacuum and autoanalyze hold
    SHARE UPDATE EXCLUSIVE on freshly written tables for a moment, and NOWAIT tries do not
    interrupt them (test_scale_load.py). Each try is still NOWAIT: no plain wait in name order."""
    for delay in LOCK_RETRY_DELAYS:
        if await _try_lock(connection, lock, tables):
            return True
        await asyncio.sleep(delay)
    return await _try_lock(connection, lock, tables)


async def _tables_with_rows(connection: AsyncConnection, tables: list[Table]) -> list[str]:
    found = []
    for label, identifier, *_rest in tables:
        exists = sql.SQL("SELECT EXISTS (SELECT 1 FROM {})").format(identifier)
        if await _driver(connection, exists):
            found.append(label)
    return found


async def _exists(connection: AsyncConnection, name: str) -> bool:
    """True when the name resolves to a relation in the search path. Reads the catalogue only."""
    found = await connection.scalar(text("SELECT to_regclass(:name)"), {"name": f'"{name}"'})
    return found is not None


async def _check_schema(connection: AsyncConnection) -> str:
    """Round 3: the name, the Alembic revision and every relation of the load, before any
    application lock. A missing table is a refusal, never a raw driver error. Round 4: every
    sequence of the load too."""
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
    return head


async def _lock_revision_row(connection: AsyncConnection) -> None:
    """DEC-29.4 step 1, as lock_disclosure_revision(exclusive=True), and the check of the one
    row in the same statement (round 5). Without the row, the lock and the increment change
    nothing, so the load would commit with no access change. A row deleted while the load
    waits is not returned under READ COMMITTED, so it is a refusal too."""
    rows = (await connection.execute(text(_LOCK_REVISION))).all()
    if len(rows) != 1:
        raise Refused(
            f"the table disclosure_revision has {len(rows)} rows, and the load needs its one row"
        )


class Table(NamedTuple):
    label: str  # `schema.table`
    identifier: sql.Identifier
    oid: int
    schema: str
    name: str


# Round 5: every listed name still resolves to its listed oid. A table renamed between two tries,
# with a new table under its old name, gives false. The names come from the catalogue.
_SAME_TABLES = text(
    "SELECT count(*) = cardinality(CAST(:oids AS oid[])) FROM pg_class c"
    " JOIN pg_namespace n ON n.oid = c.relnamespace"
    " JOIN unnest(CAST(:schemas AS text[]), CAST(:names AS text[]), CAST(:oids AS oid[]))"
    " AS t(nspname, relname, oid) ON (t.nspname, t.relname, t.oid) = (n.nspname, c.relname, c.oid)"
)
# Round 5: the reads restore the lock_timeout that the transaction had before them.
_RESTORE_WAIT = text("SELECT set_config('lock_timeout', :previous, true)")


async def _checked_tables(connection: AsyncConnection) -> list[Table]:
    rows = await connection.execute(_CHECKED_TABLES, {"internal": sorted(INTERNAL_TABLES)})
    # The names come from the catalogue, never from input.
    return [
        Table(f"{schema}.{name}", sql.Identifier(schema, name), oid, schema, name)
        for schema, name, oid in rows
    ]


async def _same_tables(connection: AsyncConnection, tables: list[Table]) -> bool:
    values = {
        "schemas": [table.schema for table in tables],
        "names": [table.name for table in tables],
        "oids": [table.oid for table in tables],
    }
    return bool(await connection.scalar(_SAME_TABLES, values))


async def _rows_or_busy(connection: AsyncConnection, tables: list[Table]) -> list[str] | None:
    """The tables with rows, or None (busy) when another session holds ACCESS EXCLUSIVE on one
    of them or on an index, or takes it during the reads. The reads run in a savepoint with
    _READ_WAIT. Round 5: on success the savepoint is released, so the ACCESS SHARE locks of the
    reads on the indexes stay until the commit, as in packet 046, and the earlier lock_timeout
    comes back. Only the busy path rolls the savepoint back."""
    if await connection.scalar(_HELD_BY_OTHERS, {"tables": [table.oid for table in tables]}):
        return None
    previous = await connection.scalar(text("SELECT current_setting('lock_timeout')"))
    savepoint = await connection.begin_nested()
    try:
        await connection.execute(text(_READ_WAIT))
        found = await _tables_with_rows(connection, tables)
    except psycopg.errors.LockNotAvailable:
        await savepoint.rollback()
        return None
    except _NAME_ERRORS:  # round 7: after a change of a listed table, busy as well
        await savepoint.rollback()
        if await _same_tables(connection, tables):
            raise
        return None
    await connection.execute(_RESTORE_WAIT, {"previous": previous})
    await savepoint.commit()
    return found


async def prepare_load(connection: AsyncConnection) -> str:
    """Check the target, then take the first lock (DEC-29.4 step 1) and lock every checked
    table IN EXCLUSIVE MODE. Return the schema revision. The table lock blocks every insert and
    row lock of another transaction until the commit, and still allows reads (PostgreSQL 17,
    "Table-Level Locks"). So no row can arrive between the check and the commit.

    The checks before the first lock read only the catalogue and `alembic_version`. Packet 058:
    without the table lock, the command releases the revision row lock and then refuses, as
    "not empty" or as busy. It loads only with both locks."""
    head = await _check_schema(connection)
    held = await connection.begin_nested()  # the revision row lock and the table lock
    await _lock_revision_row(connection)
    # Round 4: the list comes after the revision row lock, as in packet 046. A table that a
    # holder of that lock creates and fills before its commit is in the list, so it is checked.
    tables = await _checked_tables(connection)
    if not tables:
        await held.commit()
        return head
    names = sql.SQL(", ").join(table.identifier for table in tables)
    # NOWAIT (round 3): a writer that already holds a lock on one of these tables, for example a
    # sign-in between its "user" and session inserts, makes the load refuse. A wait here can
    # deadlock with it, because the lock order is the name order.
    lock = sql.SQL("LOCK TABLE {} IN EXCLUSIVE MODE NOWAIT").format(names)
    locked = await _lock_with_retries(connection, lock, tables)
    if not locked:
        await held.rollback()  # round 3: the refusal reads hold no revision row lock
    elif not await _same_tables(connection, tables):
        raise Refused(BUSY)  # round 5: a listed name now names another table
    found = await _rows_or_busy(connection, tables)
    if found and not locked and not await _same_tables(connection, tables):
        found = None  # round 7: a listed name now names another object, for example a sequence
    if found:
        raise Refused(f"the database is not empty: {', '.join(found)}")
    if found is None or not locked:
        raise Refused(BUSY)
    await held.commit()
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
    for table, sequence in SEQUENCES.items():
        start = sql.Literal(len(data.table(table).rows) + 1)
        restart = sql.SQL("ALTER SEQUENCE {} RESTART WITH {}").format(
            sql.Identifier(sequence), start
        )
        await _driver(connection, restart)


async def write_scale_fixture(connection: AsyncConnection, data: ScaleData) -> None:
    """COPY every table in foreign key order, restart the display number sequences and analyse
    the loaded tables. Then increment the disclosure revision and publish one `access.changed`
    event, the outbox lock last. After prepare_load(), in the same transaction."""
    raw = await connection.get_raw_connection()
    await _copy(raw.driver_connection, data)
    await _restart_sequences(connection, data)
    tables = sql.SQL(", ").join(sql.Identifier(table.name) for table in data.tables)
    await _driver(connection, sql.SQL("ANALYZE {}").format(tables))  # statistics for packet 033
    events = OutboxEvents()
    await bump_disclosure_revision(connection, events, {"kind": ACCESS_KIND})
    await publish(connection, events)
