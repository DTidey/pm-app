"""Alembic revision 0008: the runtime grants of the notification inbox -- packet 031 AC7.

OI-12, spec 025 build plan 031: the runtime role gets exactly SELECT, INSERT and DELETE on
`notification`, and UPDATE on the one column `read_at`. Mark read runs as the runtime role. An
update of any other column is refused. The index `ix_notification_recipient` serves the
newest-first page, so the revision adds no index.
"""

from __future__ import annotations

import os
import re
import uuid
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy import Engine, Select, create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World, run
from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from detail_support import DATA
from identity_support import execute, scalar
from inbox_support import mark_read, notify, read_at
from pm.modules.notifications.enums import InboxState
from pm.modules.notifications.inbox import page_statement
from test_access_migration import _granted

COLUMNS = ("id", "recipient_id", "task_id", "activity_id", "created_at", "read_at")


def _column_updates(engine: Engine) -> set[str]:
    return {
        column
        for column in COLUMNS
        if scalar(
            engine,
            "SELECT has_column_privilege(:role, 'notification', :column, 'UPDATE')",
            role=RUNTIME_ROLE,
            column=column,
        )
    }


def _maintain(engine: Engine) -> bool:
    return bool(
        scalar(
            engine,
            "SELECT has_table_privilege(:role, 'notification', 'MAINTAIN')",
            role=RUNTIME_ROLE,
        )
    )


# AC7 (OI-12): exactly SELECT, INSERT and DELETE on the table, UPDATE on `read_at` only, and no
# PostgreSQL 17 MAINTAIN
def test_runtime_role_notification_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "notification") == {"SELECT", "INSERT", "DELETE"}
    assert _column_updates(owner_engine) == {"read_at"}
    assert not _maintain(owner_engine)


# AC7: Mark read through the API runs as the runtime role (the app engine uses the runtime URL)
async def test_mark_read_as_runtime_role(app: FastAPI, world: World) -> None:
    notification_id, _ = await notify(world, "contributor", "Mine")
    current = await app.state.engine.connect()
    try:
        assert await current.scalar(text("SELECT current_user")) == RUNTIME_ROLE
    finally:
        await current.close()
    contributor = await world.browser(app, "contributor")
    assert (await mark_read(contributor, notification_id)).status == 204
    assert await read_at(world.engine, notification_id) is not None


# AC7 adversarial: the runtime role cannot change any other column, or empty the table
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE notification SET recipient_id = recipient_id",
        "UPDATE notification SET task_id = task_id",
        "UPDATE notification SET created_at = now()",
        "UPDATE notification SET read_at = now(), created_at = now()",
        "TRUNCATE notification",
    ],
    ids=["recipient", "task", "created", "read-and-created", "truncate"],
)
def test_adversarial_other_columns_refused(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


# AC7: downgrade to 0007 revokes the two grants. Upgrade restores them.
def test_downgrade_revokes(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_inbox_downgrade")
            connection.exec_driver_sql(
                f"GRANT CONNECT ON DATABASE pm_inbox_downgrade TO {RUNTIME_ROLE}"
            )
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_inbox_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    try:
        command.downgrade(config, "0007")
        assert _granted(engine, "notification") == {"SELECT", "INSERT"}
        assert _column_updates(engine) == set()
        command.upgrade(config, "head")
        assert _granted(engine, "notification") == {"SELECT", "INSERT", "DELETE"}
        assert _column_updates(engine) == {"read_at"}
    finally:
        engine.dispose()


# ---- AC7: the query plan of the newest-first page (spec 031, "Index") ----

ROWS = 20_000
STALE_BASE = 2_000_000  # display numbers of the stale-statistics tasks, above every fixture task
PRINT = os.environ.get("INBOX_PRINT_PLANS")  # no PM_ prefix: an autouse fixture removes those
# Packet 144: every table that the page statement reads. The plan test checks the list.
PLANNED_TABLES = (
    "notification",
    "activity",
    "task",
    "project",
    "project_access_grant",
    "team",
    '"user"',
)


async def _seed(world: World, task_id: uuid.UUID) -> None:
    """Many notifications for the owner, a few for the Contributor, one activity row each."""
    await run(
        world.engine,
        "WITH a AS (INSERT INTO activity (id, actor_id, action, audience, task_id, details)"
        " SELECT gen_random_uuid(), :o, 'task.assignee_added', 'task_readers', :t, '{}'"
        " FROM generate_series(1, :n) RETURNING id)"
        " INSERT INTO notification (id, recipient_id, task_id, activity_id, created_at)"
        " SELECT gen_random_uuid(), CASE WHEN row_number() OVER () % 200 = 0 THEN :c ELSE :o END,"
        " :t, a.id, now() - row_number() OVER () * interval '5 minutes' FROM a",
        o=world.users["owner"],
        c=world.users["contributor"],
        t=task_id,
        n=ROWS,
    )
    # Packet 077: the page filters the activity action (`own_supported()`). Other task activity
    # outnumbers the notified rows, as in production, and both tables have statistics.
    await run(
        world.engine,
        "INSERT INTO activity (id, actor_id, action, audience, task_id, details)"
        " SELECT gen_random_uuid(), :o, 'task.workflow_changed', 'task_readers', :t, '{}'"
        " FROM generate_series(1, :n)",
        o=world.users["owner"],
        t=task_id,
        n=5 * ROWS,
    )
    # Packet 144: statistics for every table of the page, not only the two seeded ones. TRUNCATE
    # keeps the column statistics of earlier tests, and autovacuum analyzes at random times.
    await run(world.engine, f"ANALYZE {', '.join(PLANNED_TABLES)}")


async def _plan(engine: AsyncEngine, statement: Select[Any]) -> str:
    options = {"render_postcompile": True}
    compiled = statement.compile(dialect=engine.dialect, compile_kwargs=options)
    async with engine.connect() as connection:
        result = await connection.exec_driver_sql(f"EXPLAIN {compiled}", compiled.params)
        return "\n".join(row[0] for row in result.all())


async def _deep_anchor(world: World, user_id: uuid.UUID) -> tuple[Any, Any]:
    """The position of the 10,000th newest row of the recipient, as a cursor anchor."""
    async with world.engine.connect() as connection:
        row = (
            await connection.execute(
                text(
                    "SELECT created_at, id FROM notification WHERE recipient_id = :r"
                    " ORDER BY created_at DESC, id DESC OFFSET 10000 LIMIT 1"
                ),
                {"r": user_id},
            )
        ).one()
    return row.created_at, row.id


def _planned_tables(plan: str) -> set[str]:
    """The relations that the plan scans, with `"user"` quoted as in PLANNED_TABLES. A Bitmap
    Index Scan names an index, so the pattern skips it."""
    pattern = r"(?<!Bitmap Index )Scan (?:Backward )?(?:using \w+ )?on (\"?\w+\"?)"
    return set(re.findall(pattern, plan))


async def _stale_task_statistics(world: World) -> None:
    """Packet 144: the column statistics of the CI failure. Most tasks have no project and
    belong to another team, so the task part of the page filter looks like 1 row in 300."""
    await run(
        world.engine,
        "INSERT INTO task (id, display_number, title, team_id, project_id, project_board_rank,"
        " team_board_rank, created_by, updated_by)"
        " SELECT gen_random_uuid(), :base + g, 'Team task ' || g, :team, NULL, NULL, 'a0', :o, :o"
        " FROM generate_series(1, 500) AS g",
        base=STALE_BASE,
        team=DATA,
        o=world.users["owner"],
    )
    await run(world.engine, "ANALYZE task")
    await run(world.engine, "DELETE FROM task WHERE display_number > :base", base=STALE_BASE)


async def _check_page_plans(world: World, state: InboxState) -> None:
    _, task_id = await notify(world, "owner", "Seed")
    await _seed(world, task_id)
    actor = await world.actor("owner")
    anchor = await _deep_anchor(world, actor.user_id)
    first = page_statement(actor, state, 50, None)
    deep = page_statement(actor, state, 50, anchor)
    for name, statement in (("first page", first), ("cursor page", deep)):
        plan = await _plan(world.engine, statement)
        if PRINT:
            print(f"\n=== {state.value} {name} ===\n{plan}")
        assert _planned_tables(plan) <= set(PLANNED_TABLES), plan
        assert "Index Scan Backward using ix_notification_recipient" in plan, plan
        assert "Sort" not in plan, plan
        assert re.search(r"Seq Scan on notification(?!\w)", plan) is None, plan
    lines = (await _plan(world.engine, deep)).splitlines()
    scan = next(i for i, line in enumerate(lines) if "using ix_notification_recipient" in line)
    condition = lines[scan + 1]
    assert "Index Cond" in condition and "recipient_id =" in condition, lines
    assert "ROW(created_at, id) < ROW(" in condition, lines


# AC7 (round 2): for a recipient with about 19,900 rows, the production page statement of
# `inbox_page()` reads `ix_notification_recipient`. On a deep cursor page the index condition
# holds the whole cursor seek, `ROW(created_at, id) < ROW(<anchor>)`. No plan has a
# sort or a sequential scan of `notification`.
@pytest.mark.parametrize("state", list(InboxState))
async def test_page_uses_the_recipient_index(world: World, state: InboxState) -> None:
    await _check_page_plans(world, state)


# AC7 adversarial (packet 144): column statistics that an earlier test left on `task` do not
# change the plan. Without the ANALYZE of `task` in `_seed()`, this gives the plan of the CI
# failure: a hash join estimate of about 60 rows, a Sort and a Seq Scan on notification.
@pytest.mark.parametrize("state", list(InboxState))
async def test_page_plan_ignores_stale_task_statistics(world: World, state: InboxState) -> None:
    await _stale_task_statistics(world)
    await _check_page_plans(world, state)


# Packet 144: the relation names in a plan, for the PLANNED_TABLES check
def test_planned_tables_reads_every_scan_shape() -> None:
    plan = (
        "Index Scan Backward using ix_notification_recipient on notification\n"
        "Bitmap Heap Scan on task\n"
        "Seq Scan on project\n"
        'Index Scan using user_pkey on "user"\n'
        "Bitmap Index Scan on ix_task_team_board\n"
        "Hash Cond: (task.project_id = project.id)"
    )
    assert _planned_tables(plan) == {"notification", "task", "project", '"user"'}
