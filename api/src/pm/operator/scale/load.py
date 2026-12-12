"""Load the scale profile: the refusals, then COPY in one transaction (packet 046).

The transaction follows `dev-seed` (DEC-29.4): `disclosure_revision` FOR UPDATE first, the
outbox lock last. The load writes memberships and grants, so it increments the revision once and
adds one `access.changed` event (AC-25 rule 20).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from alembic.script import ScriptDirectory
from psycopg import sql
from sqlalchemy import make_url, text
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
_MIGRATIONS = Path(pm.db.__file__).parent / "migrations"


class Refused(Exception):
    """The command refuses the target. The message says why."""


def _is_dev_database(name: str | None) -> bool:
    return name is not None and name.strip().lower() == DEV_DATABASE


def refuse_dev_url(url: str) -> None:
    """Refuse `pm_app_dev` before any connection: the path and a `dbname` query parameter."""
    parsed = make_url(url)
    query = parsed.query.get("dbname", ())
    names = [parsed.database, *([query] if isinstance(query, str) else query)]
    if any(_is_dev_database(name) for name in names):
        raise Refused(f"the database {DEV_DATABASE} is the shared development database")


def code_head() -> str:
    head = ScriptDirectory(str(_MIGRATIONS)).get_current_head()
    if head is None:
        raise Refused("the code has no Alembic head")
    return head


async def _non_empty_tables(connection: AsyncConnection) -> list[str]:
    names = await connection.scalars(
        text(
            "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
            " WHERE n.nspname = current_schema() AND c.relkind IN ('r', 'p')"
            " ORDER BY c.relname"
        )
    )
    quote = connection.dialect.identifier_preparer.quote
    found = []
    for name in names.all():
        if name in INTERNAL_TABLES:
            continue
        # The names come from the catalogue and are quoted, never from input.
        exists = f"SELECT EXISTS (SELECT 1 FROM {quote(name)})"  # nosec B608
        if await connection.scalar(text(exists)):
            found.append(name)
    return found


async def prepare_load(connection: AsyncConnection) -> str:
    """Take the first lock, then check the target. Return the schema revision."""
    await lock_disclosure_revision(connection, exclusive=True)
    if _is_dev_database(await connection.scalar(text("SELECT current_database()"))):
        raise Refused(f"the database {DEV_DATABASE} is the shared development database")
    revision = await connection.scalar(text("SELECT version_num FROM alembic_version"))
    head = code_head()
    if revision != head:
        raise Refused(f"the schema revision is {revision}, and the generator needs {head}")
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


async def write_scale_fixture(connection: AsyncConnection, data: ScaleData) -> None:
    """COPY every table in foreign key order, set the display number sequences, then increment
    the disclosure revision and publish one `access.changed` event. After prepare_load()."""
    raw = await connection.get_raw_connection()
    await _copy(raw.driver_connection, data)
    for table, sequence in SEQUENCES.items():
        last = len(data.table(table).rows)
        await connection.execute(
            text("SELECT setval(CAST(:sequence AS regclass), :last)"),
            {"sequence": sequence, "last": last},
        )
    events = OutboxEvents()
    await bump_disclosure_revision(connection, events, {"kind": ACCESS_KIND})
    await publish(connection, events)
