"""`fixture-scale` on PostgreSQL 17 in testcontainers -- packet 046 (AC1-AC9).

The tests run `python -m pm.operator fixture-scale` in-process at divisor 10, in the identity
database of the packet 007 tests (migration role, revision head). `clean_identity` empties the
tables first, and the fixture empties them again afterwards. The full-size run takes about
13 seconds, so it is part of the default run (the packet 046 limit is 60 seconds).
"""

from __future__ import annotations

import asyncio
import datetime
import threading
import time
import uuid
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

import fake_issuer
from access_support import value
from conftest import ALEMBIC_INI, with_database
from identity_support import execute, scalar
from pm.auth.models import user
from pm.modules.projects.models import project
from pm.operator.__main__ import main
from pm.operator.scale import command as command_module
from pm.operator.scale import load
from pm.operator.scale import profile as p
from pm.operator.scale.generate import digest, generate
from pm.operator.scale.load import code_head, prepare_load, write_scale_fixture
from pm.policy.actor import Actor, load_actor
from pm.policy.selectors import (
    eligible_assignees,
    eligible_project_people,
    visible_projects,
    visible_tasks,
)

ISSUER = fake_issuer.ISSUER
REFERENCE = datetime.datetime(2026, 12, 12, tzinfo=datetime.UTC)
REFERENCE_ARG = REFERENCE.isoformat()
DIVISOR = 10
TABLES = (
    "user", "team", "team_membership", "project", "project_access_grant", "field_definition",
    "task", "task_assignment", "activity",
)  # fmt: skip
TRUNCATE = 'TRUNCATE "user", session, login_request, admin_audit CASCADE'


@pytest.fixture
def scale_env(
    identity_urls: tuple[str, str], clean_identity: Engine, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Engine]:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", identity_urls[0])
    monkeypatch.setenv("PM_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("PM_ENVIRONMENT", "test")
    yield clean_identity
    execute(clean_identity, TRUNCATE)  # no large leftover for the next test


def _run(*extra: str) -> int:
    args = ["fixture-scale", "--reference-time", REFERENCE_ARG, "--divisor", str(DIVISOR)]
    return main([*args, *extra])


async def _run_async(*extra: str) -> int:
    # main() runs its own event loop, so async tests call it in a thread.
    return await asyncio.to_thread(_run, *extra)


def _counts(engine: Engine) -> dict[str, int]:
    return {table: int(scalar(engine, f'SELECT count(*) FROM "{table}"')) for table in TABLES}


def _revision(engine: Engine) -> int:
    return int(scalar(engine, "SELECT value FROM disclosure_revision"))


def _table_digests(engine: Engine) -> dict[str, str]:
    return {
        table: str(scalar(engine, f"SELECT md5(coalesce(string_agg(t::text, E'\\n'"
                                  f" ORDER BY t::text), '')) FROM \"{table}\" t"))
        for table in TABLES
    }  # fmt: skip


# AC8: the command loads an empty database, prints its report and changes access state once.
def test_command_loads_and_prints(scale_env: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    revision, events = _revision(scale_env), int(scalar(scale_env, "SELECT count(*) FROM outbox"))
    assert _run() == 0
    lines = capsys.readouterr().out.splitlines()
    data = generate(p.DEFAULT_SEED, REFERENCE, ISSUER, p.ScaleProfile(DIVISOR))
    assert lines[0] == (
        f"fixture-scale: generator {p.GENERATOR_VERSION}, schema {code_head()}, seed 46,"
        f" divisor 10, reference time {REFERENCE_ARG}"
    )
    # Packet 112: 9 tables, with field_definition.
    assert lines[1:10] == [
        f"fixture-scale: {name} {count}" for name, count in data.counts().items()
    ]
    assert lines[10] == f"fixture-scale: largest board {data.largest_project} 500 tasks"
    assert lines[11] == f"fixture-scale: digest {digest(data)}"
    assert lines[12].startswith("fixture-scale: loaded in ")
    workload = [line for line in lines if line.startswith("fixture-scale: workload ")]
    # Round 5 (finding 3): all 30 lines, in the stable order, with the 20/10 split.
    numbers = (*range(6, 26), *range(56, 66))
    assert workload == [
        f"fixture-scale: workload fix02-user-{number:04d}"
        f" {'contributor' if number < 56 else 'portfolio_viewer'}"
        f" projects={account.visible_projects} tasks={account.readable_tasks}"
        for number, account in zip(numbers, data.workload, strict=True)
    ]
    roles = Counter(line.split()[3] for line in workload)
    assert roles == {"contributor": 20, "portfolio_viewer": 10}
    assert len(workload) == len(lines) - 13 == 30
    assert _counts(scale_env) == data.counts()
    assert _revision(scale_env) == revision + 1
    assert scalar(scale_env, "SELECT count(*) FROM outbox") == events + 1
    kind = "SELECT payload->>'kind' FROM outbox WHERE event_type = 'access.changed' ORDER BY pos"
    assert scalar(scale_env, kind + " DESC LIMIT 1") == "fixture_scale"
    # Round 2: ALTER SEQUENCE ... RESTART WITH n, so the next display numbers are 5001 and 501.
    assert _sequences(scale_env) == {"task": [5001, False], "project": [501, False]}


# Round 2 (finding 5): exactly one creation event for each task, with the creator and the safe
# identifiers of the task row. IS DISTINCT FROM also counts a missing event as a mismatch.
HISTORY_MISMATCHES = (
    "SELECT count(*) FROM task t CROSS JOIN LATERAL (SELECT"
    " count(*) FILTER (WHERE action = 'task.created') AS created,"
    " max(occurred_at) FILTER (WHERE action = 'task.created') AS created_at,"
    " max(actor_id::text) FILTER (WHERE action = 'task.created') AS creator,"
    " max(details::text) FILTER (WHERE action = 'task.created') AS details,"
    " max(occurred_at) AS last_at,"
    " count(*) FILTER (WHERE action = 'task.workflow_changed') AS moves,"
    " max(occurred_at) FILTER (WHERE action IN ('task.created', 'task.workflow_changed'))"
    "   AS entered,"
    " count(*) FILTER (WHERE action = 'task.assignee_added') AS added"
    " FROM activity a WHERE a.task_id = t.id) h"
    " WHERE h.created <> 1"
    " OR t.created_at IS DISTINCT FROM h.created_at"
    " OR t.created_by::text IS DISTINCT FROM h.creator"
    " OR h.details::jsonb IS DISTINCT FROM jsonb_build_object('team_id', t.team_id::text,"
    "   'project_id', t.project_id::text, 'state', 'todo')"
    " OR t.updated_at IS DISTINCT FROM h.last_at"
    " OR t.workflow_revision IS DISTINCT FROM 1 + h.moves"
    " OR t.state_entered_at IS DISTINCT FROM h.entered"
    " OR (SELECT count(*) FROM task_assignment WHERE task_id = t.id) <> h.added"
)


def _sequences(engine: Engine) -> dict[str, list[object]]:
    return {
        name: list(scalar(engine, f"SELECT json_build_array(last_value, is_called)"
                                  f" FROM {name}_display_number_seq"))
        for name in ("task", "project")
    }  # fmt: skip


# AC2, AC4: the loaded rows agree with their history (ACT-01) and lie before the reference.
def test_history_matches_rows(scale_env: Engine) -> None:
    assert _run() == 0
    assert scalar(scale_env, HISTORY_MISMATCHES) == 0
    # Round 2 (finding 5): the check sees a missing creation event.
    execute(
        scale_env,
        "DELETE FROM activity WHERE id = (SELECT min(id::text)::uuid FROM activity"
        " WHERE action = 'task.created')",
    )
    assert scalar(scale_env, HISTORY_MISMATCHES) == 1
    late = scalar(
        scale_env,
        "SELECT (SELECT count(*) FROM activity WHERE occurred_at >= :ref)"
        " + (SELECT count(*) FROM task t JOIN project p ON p.id = t.project_id"
        "    WHERE t.created_at <= p.created_at)",
        ref=REFERENCE,
    )
    assert late == 0


# AC5: the largest board in the database.
def test_largest_board(scale_env: Engine) -> None:
    assert _run() == 0
    boards = scalar(
        scale_env,
        "SELECT json_agg(n ORDER BY n DESC) FROM (SELECT count(*) AS n FROM task"
        " WHERE project_id IS NOT NULL AND NOT archived GROUP BY project_id) b",
    )
    assert boards[0] == 500 > boards[1]
    teams = scalar(scale_env, "SELECT max(n) FROM (SELECT count(*) AS n FROM task"
                              " WHERE NOT archived GROUP BY team_id) b")  # fmt: skip
    assert teams < 500
    largest = scalar(
        scale_env,
        "SELECT json_build_object('visibility', p.visibility, 'status', p.lifecycle_status,"
        " 'archived', p.archived, 'tasks', count(t.id), 'archived_tasks', count(*) FILTER"
        " (WHERE t.archived), 'teams', count(DISTINCT t.team_id), 'retired', bool_or(tm.retired),"
        " 'old_done', count(*) FILTER (WHERE t.workflow_state = 'done'"
        "   AND t.state_entered_at <= :ref - interval '30 days'))"
        " FROM project p JOIN task t ON t.project_id = p.id JOIN team tm ON tm.id = t.team_id"
        " GROUP BY p.id ORDER BY count(t.id) DESC LIMIT 1",
        ref=REFERENCE,
    )
    assert largest == {
        "visibility": "restricted", "status": "active", "archived": False, "tasks": 500,
        "archived_tasks": 0, "teams": 4, "retired": False, "old_done": 0,
    }  # fmt: skip


# AC6: project boards and team boards have different orders for the same tasks.
# Round 3 (finding 4): the board views. The default view hides archived tasks and Done tasks
# outside the KX-05 window (30 days before the read, here the reference time). The expanded Done
# view hides archived tasks only.
BOARD_VIEWS = {
    "all": "true",
    "expanded": "NOT archived",
    "default": "NOT archived AND (workflow_state <> 'done'"
    " OR state_entered_at > CAST(:ref AS timestamptz) - interval '30 days')",
}


def test_board_orders_differ(scale_env: Engine) -> None:
    assert _run() == 0
    for name, view in BOARD_VIEWS.items():
        groups = scalar(
            scale_env,
            "SELECT json_agg(json_build_object('largest', project_id = (SELECT project_id"
            "   FROM task WHERE project_id IS NOT NULL GROUP BY project_id"
            "   ORDER BY count(*) DESC LIMIT 1),"
            " 'differ', p_order <> t_order)) FROM (SELECT project_id,"
            " array_agg(id ORDER BY project_board_rank, id) AS p_order,"
            " array_agg(id ORDER BY team_board_rank, id) AS t_order FROM task"
            f" WHERE project_id IS NOT NULL AND {view}"
            " GROUP BY project_id, team_id, workflow_state HAVING count(*) > 1) g",
            ref=REFERENCE,
        )
        largest = [group["differ"] for group in groups if group["largest"]]
        others = [group["differ"] for group in groups if not group["largest"]]
        assert len(largest) == p.LARGEST_BOARD_TEAMS * 4, name
        assert all(largest) and all(others), name
    duplicates = scalar(
        scale_env,
        "SELECT (SELECT count(*) FROM (SELECT 1 FROM task WHERE project_id IS NOT NULL"
        "   GROUP BY project_id, workflow_state, project_board_rank HAVING count(*) > 1) a)"
        " + (SELECT count(*) FROM (SELECT 1 FROM task"
        "   GROUP BY team_id, workflow_state, team_board_rank HAVING count(*) > 1) b)",
    )
    assert duplicates == 0


async def _actor(connection: AsyncConnection, subject: str) -> Actor:
    user_id = await connection.scalar(select(user.c.id).where(user.c.okta_subject == subject))
    assert isinstance(user_id, uuid.UUID)
    actor = await load_actor(connection, user_id)
    assert actor is not None
    return actor


async def _selector_counts(engine: AsyncEngine, subject: str) -> tuple[int, int]:
    async with engine.connect() as connection:
        actor = await _actor(connection, subject)
        projects = select(func.count()).select_from(visible_projects(actor).subquery())
        tasks = select(func.count()).select_from(visible_tasks(actor).subquery())
        return (await connection.scalar(projects)) or 0, (await connection.scalar(tasks)) or 0


# AC7 (FIX-03): the expected counts of the generator equal the production selector counts for
# every workload account, and a retired-team member reads no retired-team-only project.
async def test_expected_counts_match_selectors(
    scale_env: Engine, owner_async_engine: AsyncEngine
) -> None:
    assert await _run_async() == 0
    data = generate(p.DEFAULT_SEED, REFERENCE, ISSUER, p.ScaleProfile(DIVISOR))
    for account in data.workload:
        counts = await _selector_counts(owner_async_engine, account.subject)
        assert counts == (account.visible_projects, account.readable_tasks), account.subject
    retired_only = await value(
        owner_async_engine,
        "SELECT array_agg(g.project_id) FROM project_access_grant g JOIN team t"
        " ON t.id = g.team_id AND t.retired GROUP BY t.id",
    )
    assert len(retired_only) == 10
    for subject in ("fix02-user-0014", "fix02-user-0061"):  # workload members of the team
        async with owner_async_engine.connect() as connection:
            actor = await _actor(connection, subject)
            visible = visible_projects(actor).with_only_columns(project.c.id)
            seen = (await connection.scalars(visible)).all()
        assert not set(seen) & set(retired_only)


# AC4: the creator and the assignees of every 10th task are eligible now (TK-03.P, AC-17).
async def test_assignees_are_eligible(scale_env: Engine, owner_async_engine: AsyncEngine) -> None:
    assert await _run_async() == 0
    async with owner_async_engine.connect() as connection:
        rows = (
            await connection.execute(
                text(
                    "SELECT t.project_id, t.team_id, t.created_by,"
                    " array_remove(array_agg(a.user_id), NULL) AS assignees FROM task t"
                    " LEFT JOIN task_assignment a ON a.task_id = t.id"
                    " WHERE t.display_number % 10 = 0 GROUP BY t.id"
                )
            )
        ).all()
        assert len(rows) == 500
        for row in rows:
            eligible = eligible_assignees(row.project_id, row.team_id)
            people = set((await connection.scalars(eligible.with_only_columns(user.c.id))).all())
            assert {row.created_by, *row.assignees} <= people


# AC3: the same seed loads the same rows a second time. Another seed loads other rows.
def test_database_digest_repeats(scale_env: Engine) -> None:
    assert _run() == 0
    first = _table_digests(scale_env)
    execute(scale_env, TRUNCATE)
    assert _run() == 0  # the old outbox rows and the revision row stay: still empty
    assert _table_digests(scale_env) == first
    subjects = "SELECT string_agg(okta_subject || role, ',' ORDER BY okta_subject) FROM \"user\""
    before = scalar(scale_env, subjects)
    execute(scale_env, TRUNCATE)
    assert _run("--seed", "47") == 0
    other = _table_digests(scale_env)
    assert all(other[table] != first[table] for table in TABLES)
    assert scalar(scale_env, subjects) == before  # subjects and roles do not depend on the seed


# AC9: a database with rows is refused, with the table names, and nothing changes.
def test_command_refuses_non_empty(scale_env: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run() == 0
    before, revision = _table_digests(scale_env), _revision(scale_env)
    capsys.readouterr()
    assert _run("--seed", "47") == 1
    error = capsys.readouterr().err
    assert error.startswith(
        "fixture-scale: refused: the database is not empty: public.activity,"
        " public.field_definition, public.project"
    )
    assert _table_digests(scale_env) == before
    assert _revision(scale_env) == revision


# AC9 (adversarial): one login request is enough to refuse.
def test_command_refuses_one_login_request(
    scale_env: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    execute(
        scale_env,
        "INSERT INTO login_request (handle_hash, state, nonce, code_verifier)"
        " VALUES ('\\x01', 's', 'n', 'v')",
    )
    assert _run() == 1
    assert capsys.readouterr().err == (
        "fixture-scale: refused: the database is not empty: public.login_request\n"
    )
    assert _counts(scale_env)["user"] == 0


# AC9: a schema revision that is not the code head is refused.
def test_command_refuses_old_schema(scale_env: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    head = code_head()
    execute(scale_env, "UPDATE alembic_version SET version_num = '0008'")
    try:
        assert _run() == 1
    finally:
        execute(scale_env, "UPDATE alembic_version SET version_num = :head", head=head)
    assert capsys.readouterr().err == (
        f"fixture-scale: refused: the schema revision is 0008, and the generator needs {head}\n"
    )
    assert _counts(scale_env)["user"] == 0


# AC9 (FIX-03): production is refused before any connection.
def test_command_refuses_production(
    scale_env: Engine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PM_ENVIRONMENT", "production")
    monkeypatch.setenv("PM_OIDC_ISSUER", "https://login.example.test/oauth2/default")
    assert _run() == 1
    assert capsys.readouterr().err == (
        "fixture-scale: refused: PM_ENVIRONMENT is production (FIX-03)\n"
    )
    assert _counts(scale_env)["user"] == 0


# AC9: the shared development database is refused before any connection. The host does not
# exist, so a connection attempt would fail with another message.
@pytest.mark.parametrize("database", ["pm_app_dev", "Pm_App_Dev"])
def test_command_refuses_dev_database(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], database: str
) -> None:
    url = f"postgresql+psycopg://u:p@db.invalid:5432/{database}?sslmode=require"
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("PM_ENVIRONMENT", "test")
    assert _run() == 1
    assert capsys.readouterr().err == (
        "fixture-scale: refused: the database pm_app_dev is the shared development database\n"
    )


# AC9: invalid input exits with status 2.
@pytest.mark.parametrize(
    "extra", [["--divisor", "7"], ["--seed", "-1"], ["--reference-time", "2026-12-12"]]
)
def test_command_rejects_invalid_input(scale_env: Engine, extra: list[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["fixture-scale", *extra])
    assert raised.value.code == 2
    assert _counts(scale_env)["user"] == 0


# AC4, AC9 (adversarial): a row that breaks a constraint rolls the whole load back.
async def test_failed_load_writes_nothing(
    scale_env: Engine, owner_async_engine: AsyncEngine
) -> None:
    data = generate(p.DEFAULT_SEED, REFERENCE, ISSUER, p.ScaleProfile(DIVISOR))
    tasks = data.table("task")
    title = tasks.columns.index("title")
    last: list[Any] = list(tasks.rows[-1])
    last[title] = "   "  # ck_task_title
    tasks.rows[-1] = tuple(last)
    revision = _revision(scale_env)
    with pytest.raises(Exception, match="ck_task_title"):
        async with owner_async_engine.begin() as connection:
            await prepare_load(connection)
            await write_scale_fixture(connection, data)
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)
    assert _revision(scale_env) == revision


# AC1: the full profile on PostgreSQL 17, with its run time.
def test_full_size_run(scale_env: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    started = time.monotonic()
    assert main(["fixture-scale", "--reference-time", REFERENCE_ARG]) == 0
    seconds = time.monotonic() - started
    output = capsys.readouterr().out
    counts = _counts(scale_env)
    assert (counts["user"], counts["team"], counts["project"], counts["task"]) == (
        350, 20, 500, 50_000,
    )  # fmt: skip
    projects = scalar(scale_env, "SELECT count(*) FROM task WHERE project_id IS NOT NULL")
    largest = scalar(scale_env, "SELECT max(n) FROM (SELECT count(*) AS n FROM task"
                                " WHERE project_id IS NOT NULL GROUP BY project_id) b")  # fmt: skip
    assert (projects, largest) == (40_000, 5_000)
    with capsys.disabled():
        print(f"\nFIX-02 full-size run: {seconds:.1f} s, {counts}\n{output}")


# ---- Round 2 ----


def _insert_with_timeout(engine: Engine, sql: str) -> None:
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL lock_timeout = '500ms'"))
        connection.execute(text(sql))


# AC9 (round 2, finding 1): while the load transaction is open, an insert into a checked table
# waits for its commit (here: a lock timeout), and a plain read does not wait.
async def test_load_blocks_concurrent_insert(
    scale_env: Engine, owner_async_engine: AsyncEngine
) -> None:
    async with owner_async_engine.connect() as holder:
        transaction = await holder.begin()
        try:
            await prepare_load(holder)
            for insert in (
                "INSERT INTO login_request (handle_hash, state, nonce, code_verifier)"
                " VALUES ('\\x02', 's', 'n', 'v')",
                'INSERT INTO "user" (id, okta_issuer, okta_subject)'
                " VALUES (gen_random_uuid(), 'https://issuer.example.test', 'late')",
            ):
                with pytest.raises(OperationalError, match="lock timeout"):
                    await asyncio.to_thread(_insert_with_timeout, scale_env, insert)
            assert scalar(scale_env, "SELECT count(*) FROM login_request") == 0
        finally:
            await transaction.rollback()
    _insert_with_timeout(
        scale_env,
        "INSERT INTO login_request (handle_hash, state, nonce, code_verifier)"
        " VALUES ('\\x03', 's', 'n', 'v')",
    )  # free again after the rollback


# AC9 (round 2, finding 1): a row in a table of another schema refuses the load.
def test_command_refuses_other_schema(
    scale_env: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    execute(scale_env, "CREATE SCHEMA p046_extra")
    try:
        execute(scale_env, "CREATE TABLE p046_extra.notes (x int)")
        execute(scale_env, "INSERT INTO p046_extra.notes VALUES (1)")
        assert _run() == 1
    finally:
        execute(scale_env, "DROP SCHEMA p046_extra CASCADE")
    assert capsys.readouterr().err == (
        "fixture-scale: refused: the database is not empty: p046_extra.notes\n"
    )
    assert _counts(scale_env)["user"] == 0


# AC9 (round 2, finding 2): a failure after COPY, the sequence restart and ANALYZE leaves every
# table empty and the sequences and the revision unchanged.
def test_failure_after_copy_rolls_back(
    scale_env: Engine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    async def failing_publish(*_args: object) -> None:
        raise OSError("injected after COPY")

    monkeypatch.setattr(load, "publish", failing_publish)
    sequences, revision = _sequences(scale_env), _revision(scale_env)
    assert _run() == 1
    assert capsys.readouterr().err == "fixture-scale: failed (OSError)\n"
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)
    assert _sequences(scale_env) == sequences
    assert _revision(scale_env) == revision


# AC5, AC7 (round 2, finding 4): with seed 48, two or more workload Contributors read the largest
# board and are eligible people of it (they can write), by the production selectors.
async def test_workload_writers_on_largest_board(
    scale_env: Engine, owner_async_engine: AsyncEngine
) -> None:
    assert await _run_async("--seed", "48") == 0
    largest = generate(48, REFERENCE, ISSUER, p.ScaleProfile(DIVISOR)).largest_project
    contributors = [n for n in p.WORKLOAD if n in p.CONTRIBUTORS]
    writers = 0
    async with owner_async_engine.connect() as connection:
        people = eligible_project_people(largest).with_only_columns(user.c.id)
        eligible = set((await connection.scalars(people)).all())
        for number in contributors:
            actor = await _actor(connection, f"fix02-user-{number:04d}")
            visible = visible_projects(actor).with_only_columns(project.c.id)
            reads = largest in set((await connection.scalars(visible)).all())
            assert reads == (actor.user_id in eligible)
            writers += reads
    assert writers >= p.LARGEST_BOARD_WORKLOAD_WRITERS


# ---- Round 3 ----


# AC9 (round 3, finding 1): a writer that holds a lock on "user" (an open sign-in) makes the
# command refuse at once as busy. A wait could deadlock, because the lock order is the name order.
def test_command_refuses_busy_database(
    scale_env: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    with scale_env.connect() as holder:
        transaction = holder.begin()
        holder.execute(
            text(
                'INSERT INTO "user" (id, okta_issuer, okta_subject)'
                " VALUES (gen_random_uuid(), 'https://issuer.example.test', 'signing-in')"
            )
        )
        started = time.monotonic()
        assert _run() == 1
        assert time.monotonic() - started < 30  # NOWAIT: no lock wait
        transaction.rollback()
    assert capsys.readouterr().err == (
        "fixture-scale: refused: the database is busy: another transaction writes to it\n"
    )
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)


@pytest.fixture
def fresh_database(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[str, Engine]]:
    """A new, empty database in the test container, with no Alembic tables. Dropped after."""
    name = f"p046_{uuid.uuid4().hex[:12]}"
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.exec_driver_sql(f"CREATE DATABASE {name}")
    url = with_database(owner_url, name)
    engine = create_engine(url)
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("PM_ENVIRONMENT", "test")
    try:
        yield name, engine
    finally:
        engine.dispose()
        with admin.connect() as connection:
            connection.exec_driver_sql(f"DROP DATABASE {name} WITH (FORCE)")
        admin.dispose()


def _upgrade(revision: str) -> None:
    # PM_MIGRATION_DATABASE_URL names the fresh database. No runtime role: no grants.
    command.upgrade(Config(str(ALEMBIC_INI)), revision)


# AC9 (round 3, finding 2 and the general check): a target that is not a database at the code
# head refuses with status 1 and a clear message, never a raw driver error. Nothing is written.
@pytest.mark.parametrize(
    ("revision", "damage", "message"),
    [
        (None, [], "the database has no Alembic revision. Run migrate to {head} first"),
        ("0002", [], "the schema revision is 0002, and the generator needs {head}"),
        (
            "head",
            ["DROP TABLE task_assignment"],
            "the schema has no task_assignment at revision {head}",
        ),
        (
            "head",
            ["ALTER TABLE task ALTER COLUMN display_number DROP DEFAULT",
             "DROP SEQUENCE task_display_number_seq"],
            "the schema has no task_display_number_seq at revision {head}",
        ),
        (
            "head",
            ["CREATE SCHEMA elsewhere", "ALTER DATABASE {name} SET search_path TO elsewhere"],
            "the database has no Alembic revision. Run migrate to {head} first",
        ),
        # Round 4 (finding 4): publish() takes nextval('outbox_pos') after COPY.
        ("head", ["DROP SEQUENCE outbox_pos"], "the schema has no outbox_pos at revision {head}"),
        # Round 4 (finding 3): without the one row, the lock and the increment change nothing.
        (
            "head",
            ["DELETE FROM disclosure_revision"],
            "the table disclosure_revision has 0 rows, and the load needs its one row",
        ),
    ],
    ids=[
        "no-alembic", "revision-0002", "missing-table", "missing-sequence", "other-schema",
        "missing-outbox-sequence", "no-revision-row",
    ],
)  # fmt: skip
def test_command_refuses_wrong_schema(
    fresh_database: tuple[str, Engine],
    capsys: pytest.CaptureFixture[str],
    revision: str | None,
    damage: list[str],
    message: str,
) -> None:
    name, engine = fresh_database
    if revision is not None:
        _upgrade(revision)
    for statement in damage:
        execute(engine, statement.format(name=name))
    engine.dispose()  # a new connection reads the new search path
    capsys.readouterr()  # the Alembic log of the setup
    assert _run() == 1
    head = code_head()
    assert capsys.readouterr().err == f"fixture-scale: refused: {message.format(head=head)}\n"
    if revision == "head" and not damage[0].startswith("CREATE SCHEMA"):
        assert scalar(engine, 'SELECT count(*) FROM "user"') == 0
        assert scalar(engine, "SELECT count(*) FROM outbox") == 0


# ---- Round 4 ----


# AC9 (round 4, finding 2): the load sets READ COMMITTED itself. The database default here is
# SERIALIZABLE, so the level inside the load comes from the command, not from the server.
def test_load_runs_at_read_committed(
    fresh_database: tuple[str, Engine], monkeypatch: pytest.MonkeyPatch
) -> None:
    name, engine = fresh_database
    _upgrade("head")
    execute(engine, f"ALTER DATABASE {name} SET default_transaction_isolation TO 'serializable'")
    engine.dispose()
    seen: dict[str, str] = {}
    original = load.prepare_load  # command.py imports it from load.py

    async def observed(connection: AsyncConnection) -> str:
        for setting in ("default_transaction_isolation", "transaction_isolation"):
            seen[setting] = str(await connection.scalar(text(f"SHOW {setting}")))
        return await original(connection)

    monkeypatch.setattr(command_module, "prepare_load", observed)
    assert _run() == 0
    assert seen == {
        "default_transaction_isolation": "serializable",
        "transaction_isolation": "read committed",
    }
    assert scalar(engine, "SELECT count(*) FROM task") == 5_000


# ---- Round 5 ----

# The load waits for the disclosure_revision row lock (the statement holds both names).
LOAD_WAITS = (
    "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
    " AND wait_event_type = 'Lock' AND query ILIKE '%disclosure_revision%FOR UPDATE%'"
)


def _wait_for(engine: Engine, query: str) -> None:
    deadline = time.monotonic() + 30
    while not scalar(engine, query):
        assert time.monotonic() < deadline, "the load never waited for the row lock"
        time.sleep(0.05)


# AC9 (round 5, finding 1): the row goes away while the load waits for its FOR UPDATE lock.
# Under READ COMMITTED the lock then returns no row. The load refuses and rolls back, so no
# load commits without a revision bump. Packet 052: the holder closes before the pool joins the
# load, so a failed wait rolls the lock back and the test fails instead of hanging.
def test_revision_row_deleted_while_load_waits(
    scale_env: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    revision = _revision(scale_env)
    events = scalar(scale_env, "SELECT count(*) FROM outbox")
    try:
        with ThreadPoolExecutor(1) as pool, scale_env.connect() as holder:
            transaction = holder.begin()
            holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
            loading = pool.submit(_run)
            _wait_for(scale_env, LOAD_WAITS)
            holder.execute(text("DELETE FROM disclosure_revision"))
            transaction.commit()
            assert loading.result(timeout=120) == 1
    finally:
        execute(
            scale_env,
            "INSERT INTO disclosure_revision (id, value) VALUES (1, :value) ON CONFLICT DO NOTHING",
            value=revision,
        )
    assert capsys.readouterr().err == (
        "fixture-scale: refused: the table disclosure_revision has 0 rows,"
        " and the load needs its one row\n"
    )
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)
    assert scalar(scale_env, "SELECT count(*) FROM outbox") == events


# AC9 (round 5, finding 2): text() reads "\:" as an escaped colon, so a quoted name with "\:"
# named another table. The table with the row is "p046\:odd", and "p046:odd" is empty.
ODD_TABLES = ('"p046\\:odd"', '"p046:odd"')


def test_command_checks_names_with_colons(
    scale_env: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    try:
        with scale_env.begin() as connection:  # driver SQL: no text() parsing in the setup
            for name in ODD_TABLES:
                connection.exec_driver_sql(f"CREATE TABLE {name} (x int)")
            connection.exec_driver_sql(f"INSERT INTO {ODD_TABLES[0]} VALUES (1)")
        assert _run() == 1
    finally:
        with scale_env.begin() as connection:
            for name in ODD_TABLES:
                connection.exec_driver_sql(f"DROP TABLE IF EXISTS {name}")
    assert capsys.readouterr().err == (
        "fixture-scale: refused: the database is not empty: public.p046\\:odd\n"
    )
    assert _counts(scale_env)["user"] == 0


# ---- Packet 058: the lock of autovacuum on freshly loaded tables ----

# Every autovacuum worker lock on a table of the current database, with its mode.
AUTOVACUUM_LOCKS = (
    "SELECT c.relname, l.mode FROM pg_locks l"
    " JOIN pg_stat_activity a ON a.pid = l.pid JOIN pg_class c ON c.oid = l.relation"
    " WHERE a.backend_type = 'autovacuum worker' AND l.granted AND c.relkind = 'r'"
    " AND l.database = (SELECT oid FROM pg_database WHERE datname = current_database())"
)
# A vacuum of activity that starts at once after a load and then holds its lock for seconds:
# the cost limit makes it sleep 100 ms after nearly every page.
SLOW_VACUUM = (
    "ALTER TABLE activity SET (autovacuum_vacuum_insert_threshold = 1,"
    " autovacuum_vacuum_insert_scale_factor = 0, autovacuum_vacuum_cost_delay = 100,"
    " autovacuum_vacuum_cost_limit = 1)"
)
# Round 3 (Codex finding 5): the whole message, every loaded table in name order.
NOT_EMPTY = (
    "fixture-scale: refused: the database is not empty: public.activity,"
    " public.field_definition, public.project, public.project_access_grant, public.task,"
    " public.task_assignment, public.team, public.team_membership, public.user\n"
)
BUSY = "fixture-scale: refused: the database is busy: another transaction writes to it\n"


@pytest.fixture
def fast_autovacuum(owner_url: str) -> Iterator[None]:
    """The autovacuum launcher of the test container visits each database every second, for
    this test only. The setting is reset after it."""
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("ALTER SYSTEM SET autovacuum_naptime = '1s'")
            connection.exec_driver_sql("SELECT pg_reload_conf()")
        yield
    finally:
        with admin.connect() as connection:
            connection.exec_driver_sql("ALTER SYSTEM RESET autovacuum_naptime")
            connection.exec_driver_sql("SELECT pg_reload_conf()")
        admin.dispose()


def _autovacuum_on(engine: Engine, table: str) -> set[str]:
    with engine.connect() as connection:
        rows = connection.execute(text(AUTOVACUUM_LOCKS)).all()
    return {mode for relname, mode in rows if relname == table}


def _wait_for_autovacuum(engine: Engine, table: str) -> set[str]:
    deadline = time.monotonic() + 60
    while not (modes := _autovacuum_on(engine, table)):
        assert time.monotonic() < deadline, f"no autovacuum worker locked {table}"
        time.sleep(0.05)
    return modes


@pytest.fixture
def tries(monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    """The result of each NOWAIT try of the table lock. Round 2: `load.py` of `main` has no
    _try_lock. Then nothing is recorded, so the AC1 test runs on it and fails at its message."""
    seen: list[bool] = []
    real = getattr(load, "_try_lock", None)
    if real is None:
        return seen

    async def recorded(connection: AsyncConnection, *args: Any) -> bool:
        seen.append(await real(connection, *args))
        return seen[-1]

    monkeypatch.setattr(load, "_try_lock", recorded)
    return seen


# AC1 (the cause of the CI failure on 8c734e0): an autovacuum worker on a freshly loaded table
# holds SHARE UPDATE EXCLUSIVE, so a single NOWAIT EXCLUSIVE lock fails, as in the old command.
# The command now refuses with the tables that have rows, not as busy.
def test_autovacuum_lock_refuses_as_not_empty(
    fresh_database: tuple[str, Engine],
    fast_autovacuum: None,
    tries: list[bool],
    capsys: pytest.CaptureFixture[str],
) -> None:
    _name, engine = fresh_database
    _upgrade("head")
    execute(engine, SLOW_VACUUM)
    assert _run() == 0
    assert "ShareUpdateExclusiveLock" in _wait_for_autovacuum(engine, "activity")
    with pytest.raises(OperationalError, match="could not obtain lock"):
        with engine.begin() as connection:
            connection.execute(text("LOCK TABLE activity IN EXCLUSIVE MODE NOWAIT"))
    before = _table_digests(engine)
    capsys.readouterr()
    tries.clear()  # only the tries of the second run
    assert _run("--seed", "47") == 1
    assert capsys.readouterr().err == NOT_EMPTY
    assert tries == [False] * 5  # the worker held its lock through every try
    assert _autovacuum_on(engine, "activity")  # and still holds it: the race was real
    assert _table_digests(engine) == before


def _hold(
    engine: Engine,
    statement: str | tuple[str, ...],
    held: threading.Event,
    until: Callable[[], bool],
) -> None:
    """Hold the locks of `statement` (one or more) until `until()` is true, at most 60 s."""
    deadline = time.monotonic() + 60
    with engine.connect() as holder:
        transaction = holder.begin()
        for one in (statement,) if isinstance(statement, str) else statement:
            holder.execute(text(one))
        held.set()
        while not until() and time.monotonic() < deadline:
            time.sleep(0.01)
        transaction.rollback()


# AC1 (adversarial): a lock that autovacuum would take, released within the retry window, delays
# the load and does not refuse it.
def test_lock_released_within_retries_loads(scale_env: Engine, tries: list[bool]) -> None:
    held = threading.Event()
    statement = "LOCK TABLE activity IN SHARE UPDATE EXCLUSIVE MODE"
    with ThreadPoolExecutor(1) as pool:
        holding = pool.submit(_hold, scale_env, statement, held, lambda: False in tries)
        assert held.wait(30)
        assert _run() == 0  # the holder ends its lock after the first refused try
        holding.result(timeout=90)
    assert tries[0] is False and tries[-1] is True and len(tries) <= 5, tries
    assert _counts(scale_env)["task"] == 5_000


# AC1 (adversarial): the same lock, held past the retry window on a database with rows. The rows
# decide the refusal. A real writer on an empty database is still busy
# (test_command_refuses_busy_database).
def test_lock_held_on_non_empty_refuses_as_not_empty(
    scale_env: Engine, tries: list[bool], capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run() == 0
    capsys.readouterr()
    tries.clear()  # only the tries of the second run
    held = threading.Event()
    statement = "LOCK TABLE activity IN SHARE UPDATE EXCLUSIVE MODE"
    with ThreadPoolExecutor(1) as pool:
        ended = threading.Event()
        holding = pool.submit(_hold, scale_env, statement, held, ended.is_set)
        assert held.wait(30)
        assert _run("--seed", "47") == 1
        ended.set()
        holding.result(timeout=90)
    assert capsys.readouterr().err == NOT_EMPTY
    assert tries == [False] * 5


# Every lock in this database that a backend waits for.
# Round 3: in each sample, the backends that wait for a lock, and the ones of them that also
# hold a lock on disclosure_revision (the FOR UPDATE of the load holds ROW SHARE on it). Round 4:
# client backends only. An autovacuum worker on activity waits for the index lock of the holder
# when the load holds no table lock (a pg_locks probe found it), and the load is not that worker.
UNGRANTED = (
    "SELECT count(*), count(*) FILTER (WHERE EXISTS (SELECT 1 FROM pg_locks h"
    " WHERE h.pid = w.pid AND h.granted AND h.relation = 'disclosure_revision'::regclass))"
    " FROM pg_locks w JOIN pg_stat_activity a ON a.pid = w.pid"
    " WHERE NOT w.granted AND a.backend_type = 'client backend'"
    " AND w.database = (SELECT oid FROM pg_database WHERE datname = current_database())"
)


def _busy_without_waiting(
    engine: Engine, statement: str | tuple[str, ...], revision_waits: list[int] | None = None
) -> tuple[float, int]:
    """Run the command while another session holds the locks of `statement`, until the command
    ends. Return the run time and the number of samples, every 10 ms, that found a backend
    waiting for a lock. The holder waits for nothing, so only the command can wait. Round 3:
    `revision_waits` gets the samples of a waiting backend that holds disclosure_revision."""
    held, ended = threading.Event(), threading.Event()
    waits = [0]
    revision = revision_waits if revision_waits is not None else []
    revision.append(0)

    def sample() -> None:
        with engine.connect() as connection:
            while not ended.is_set():
                waiting, holding = connection.execute(text(UNGRANTED)).one()
                waits[0] += int(waiting)
                revision[0] += int(holding)
                connection.rollback()
                time.sleep(0.01)

    with ThreadPoolExecutor(2) as pool:
        holding = pool.submit(_hold, engine, statement, held, ended.is_set)
        assert held.wait(30)
        sampling = pool.submit(sample)
        started = time.monotonic()
        try:
            assert _run() == 1
        finally:
            seconds = time.monotonic() - started
            ended.set()
        holding.result(timeout=90)
        sampling.result(timeout=90)
    return seconds, waits[0]


# AC3 (round 2, Codex finding 1): an ACCESS EXCLUSIVE holder blocks every read. The command
# refuses as busy and never waits for a lock: the reads take their own table lock NOWAIT. A
# waiting read can close a deadlock cycle with a holder that then waits for disclosure_revision.
def test_access_exclusive_holder_refuses_as_busy_without_waiting(
    scale_env: Engine, tries: list[bool], capsys: pytest.CaptureFixture[str]
) -> None:
    seconds, waits = _busy_without_waiting(scale_env, "LOCK TABLE team IN ACCESS EXCLUSIVE MODE")
    assert capsys.readouterr().err == BUSY
    assert tries == [False] * 5
    assert waits == 0  # no backend waited for a lock
    assert seconds < 30, seconds  # about 1.5 s of retries. A wait lasts the 60 s of the holder
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)


# AC3 (round 2, adversarial): a REINDEX in an open transaction holds SHARE on the table and
# ACCESS EXCLUSIVE on its indexes. The planner of a read locks the indexes, so the read lock of
# the command must conflict with SHARE too.
def test_reindex_holder_refuses_as_busy_without_waiting(
    scale_env: Engine, tries: list[bool], capsys: pytest.CaptureFixture[str]
) -> None:
    seconds, waits = _busy_without_waiting(scale_env, "REINDEX TABLE activity")
    assert capsys.readouterr().err == BUSY
    assert tries == [False] * 5
    assert waits == 0
    assert seconds < 30, seconds


@pytest.fixture
def no_autovacuum_on_activity(scale_env: Engine) -> Iterator[None]:
    """Round 6: an autovacuum worker on activity holds SHARE UPDATE EXCLUSIVE on it and waits for
    the index lock of the holder (a pg_locks probe showed both). Then every EXCLUSIVE try fails, and
    a test of the path with the table lock takes the other path. Off for one test, then reset."""
    execute(scale_env, "ALTER TABLE activity SET (autovacuum_enabled = false)")
    try:
        yield
    finally:
        execute(scale_env, "ALTER TABLE activity RESET (autovacuum_enabled)")


# Round 3 (Codex finding 1): ALTER INDEX ... SET TABLESPACE holds ACCESS EXCLUSIVE on the index
# only, so the EXCLUSIVE table lock succeeds. The planner of a read then locks that index. The
# check of pg_locks before the reads refuses as busy, and no backend waits.
INDEX_LOCK = "ALTER INDEX ix_activity_task SET TABLESPACE pg_default"


def test_index_holder_refuses_as_busy_without_waiting(
    scale_env: Engine,
    no_autovacuum_on_activity: None,
    tries: list[bool],
    capsys: pytest.CaptureFixture[str],
) -> None:
    seconds, waits = _busy_without_waiting(scale_env, INDEX_LOCK)
    assert capsys.readouterr().err == BUSY
    assert tries == [True]  # the table lock: the index lock does not conflict with it
    assert waits == 0
    assert seconds < 30, seconds


# Round 3: the same index lock, and a table lock that refuses EXCLUSIVE, so the path without the
# table lock checks the index too.
def test_fallback_index_holder_refuses_as_busy_without_waiting(
    scale_env: Engine, tries: list[bool], capsys: pytest.CaptureFixture[str]
) -> None:
    statements = ("LOCK TABLE team IN SHARE UPDATE EXCLUSIVE MODE", INDEX_LOCK)
    seconds, waits = _busy_without_waiting(scale_env, statements)
    assert capsys.readouterr().err == BUSY
    assert tries == [False] * 5
    assert waits == 0
    assert seconds < 30, seconds


# Round 5 (Codex finding 5): the facts of each emptiness read, taken inside the load session
# when the read starts: its lock_timeout and whether the session holds disclosure_revision. Then
# the SQLSTATE of the error that ended the read, if any. No sampler timing is involved.
READ_FACTS = text(
    "SELECT current_setting('lock_timeout'), EXISTS (SELECT 1 FROM pg_locks"
    " WHERE pid = pg_backend_pid() AND relation = 'disclosure_revision'::regclass)"
)


@pytest.fixture
def reads(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, bool, str | None]]:
    seen: list[tuple[str, bool, str | None]] = []
    real = load._tables_with_rows

    async def recorded(connection: AsyncConnection, tables: Any) -> list[str]:
        timeout, revision = (await connection.execute(READ_FACTS)).one()
        try:
            found = await real(connection, tables)
        except psycopg.errors.Error as error:
            seen.append((timeout, revision, error.sqlstate))
            raise
        seen.append((timeout, revision, None))
        return found

    monkeypatch.setattr(load, "_tables_with_rows", recorded)
    return seen


# Round 3: an index lock that another session takes after the check. Here the check sees
# nothing. The read reaches its 100 ms lock timeout, and the command refuses as busy. Without the
# table lock it released disclosure_revision before the read started.
def test_late_index_lock_waits_without_the_revision_lock(
    scale_env: Engine,
    tries: list[bool],
    reads: list[tuple[str, bool, str | None]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(load, "_HELD_BY_OTHERS", text("SELECT CAST(:tables AS oid[]) IS NULL"))
    statements = ("LOCK TABLE team IN SHARE UPDATE EXCLUSIVE MODE", INDEX_LOCK)
    revision_waits: list[int] = []
    seconds, _waits = _busy_without_waiting(scale_env, statements, revision_waits)
    assert capsys.readouterr().err == BUSY
    assert tries == [False] * 5
    # Round 5: the real lock timeout (55P03) of PostgreSQL ended the read, with the 100 ms of
    # _READ_WAIT, and the session held no revision row lock when the read started.
    assert reads == [("100ms", False, "55P03")], reads
    assert revision_waits == [0]
    assert seconds < 30, seconds


# Round 3: the same late index lock with the table lock held. The read waits at most the 100 ms
# of its lock timeout while the command holds disclosure_revision, then the command refuses as
# busy.
def test_late_index_lock_with_the_table_lock_waits_briefly(
    scale_env: Engine,
    no_autovacuum_on_activity: None,
    tries: list[bool],
    reads: list[tuple[str, bool, str | None]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(load, "_HELD_BY_OTHERS", text("SELECT CAST(:tables AS oid[]) IS NULL"))
    seconds, _waits = _busy_without_waiting(scale_env, INDEX_LOCK)
    assert capsys.readouterr().err == BUSY
    assert tries == [True]
    assert reads == [("100ms", True, "55P03")], reads  # round 5: no sampler timing
    assert seconds < 30, seconds


# Round 5 (Codex finding 1): after prepare_load() returns, at the boundary before COPY, the load
# session still holds the ACCESS SHARE locks that the reads took on the indexes, as in packet 046,
# and its lock_timeout is the value from before the check.
async def test_read_locks_stay_until_the_commit(
    scale_env: Engine, owner_async_engine: AsyncEngine
) -> None:
    async with owner_async_engine.connect() as connection:
        transaction = await connection.begin()
        try:
            await connection.execute(text("SET LOCAL lock_timeout = '7s'"))
            pid = await connection.scalar(text("SELECT pg_backend_pid()"))
            await prepare_load(connection)
            timeout = await connection.scalar(text("SHOW lock_timeout"))
            missing = await asyncio.to_thread(
                scalar, scale_env, MISSING_INDEX_LOCKS, pid=pid, tables=list(TABLES)
            )
        finally:
            await transaction.rollback()
    assert timeout == "7s"
    assert missing == 0  # every index of every loaded table, seen from another session


# The indexes of the loaded tables on which the load session holds no granted lock.
MISSING_INDEX_LOCKS = (
    "SELECT count(*) FROM pg_index i JOIN pg_class t ON t.oid = i.indrelid"
    " WHERE t.relnamespace = 'public'::regnamespace AND t.relname = ANY(CAST(:tables AS text[]))"
    " AND NOT EXISTS (SELECT 1 FROM pg_locks l WHERE l.pid = :pid AND l.granted"
    " AND l.relation = i.indexrelid)"
)


# Round 3: the planner of a read of a partitioned table also locks the indexes of each partition.
# The check walks pg_inherits, so an index lock on a partition is busy too, with no wait.
def test_partition_index_holder_refuses_as_busy_without_waiting(
    scale_env: Engine, tries: list[bool], capsys: pytest.CaptureFixture[str]
) -> None:
    execute(scale_env, "CREATE SCHEMA p058_extra")
    try:
        execute(scale_env, "CREATE TABLE p058_extra.parts (x int) PARTITION BY RANGE (x)")
        execute(
            scale_env,
            "CREATE TABLE p058_extra.part1 PARTITION OF p058_extra.parts"
            " FOR VALUES FROM (0) TO (10)",
        )
        execute(scale_env, "CREATE INDEX part1_x ON p058_extra.part1 (x)")
        statement = "ALTER INDEX p058_extra.part1_x SET TABLESPACE pg_default"
        seconds, waits = _busy_without_waiting(scale_env, statement)
    finally:
        execute(scale_env, "DROP SCHEMA p058_extra CASCADE")
    assert capsys.readouterr().err == BUSY
    assert tries == [True]
    assert waits == 0
    assert seconds < 30, seconds


# Round 4 (Codex finding 1, AC9 of packet 046): a holder of the revision row lock creates and
# fills a new table in public, then commits while the load waits for that row. The load reads
# its list of checked tables after the wait, so it checks the new table and refuses.
def test_table_created_while_load_waits_is_checked(
    scale_env: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    try:
        with ThreadPoolExecutor(1) as pool, scale_env.connect() as holder:
            transaction = holder.begin()
            holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
            holder.execute(text("CREATE TABLE public.p058_late (x int)"))
            holder.execute(text("INSERT INTO public.p058_late VALUES (1)"))
            loading = pool.submit(_run)
            _wait_for(scale_env, LOAD_WAITS)
            transaction.commit()
            assert loading.result(timeout=120) == 1
    finally:
        execute(scale_env, "DROP TABLE IF EXISTS public.p058_late")
    assert capsys.readouterr().err == (
        "fixture-scale: refused: the database is not empty: public.p058_late\n"
    )
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)


RENAME = "ALTER TABLE public.p058_swap RENAME TO p058_swap_old"
# The object that takes the old name of the renamed table, if any.
SWAPS = {
    "nothing": (RENAME,),  # LOCK TABLE and the reads raise UndefinedTable
    "empty table": (RENAME, "CREATE TABLE public.p058_swap (x int)"),  # another oid
    "sequence": (RENAME, "CREATE SEQUENCE public.p058_swap"),  # WrongObjectType in LOCK TABLE
}


def _swap(engine: Engine, kind: str) -> None:
    with engine.begin() as connection:
        for statement in SWAPS[kind]:
            connection.execute(text(statement))


def _run_with_swap_after_first_try(
    engine: Engine, tries: list[bool], monkeypatch: pytest.MonkeyPatch, kind: str
) -> int:
    """Hold team, so the first try fails. The holder then swaps public.p058_swap in its own
    session and ends its lock, and only then the load tries again. Round 7 (NB3): events order
    these steps, not the 100 ms wait between two tries."""
    swapped, released = threading.Event(), threading.Event()

    def until() -> bool:
        if False in tries and not swapped.is_set():
            _swap(engine, kind)
            swapped.set()
        return swapped.is_set()

    def hold() -> None:
        try:
            _hold(engine, "LOCK TABLE team IN SHARE UPDATE EXCLUSIVE MODE", held, until)
        finally:
            released.set()

    recorded = load._try_lock

    async def after_release(connection: AsyncConnection, *args: Any) -> bool:
        locked = await recorded(connection, *args)
        if not locked:
            await asyncio.to_thread(released.wait, 60)  # the swap and the end of the holder
        return locked

    monkeypatch.setattr(load, "_try_lock", after_release)
    held = threading.Event()
    with ThreadPoolExecutor(1) as pool:
        holding = pool.submit(hold)
        assert held.wait(30)
        status = _run()
        holding.result(timeout=90)
    assert swapped.is_set()
    return status


@pytest.fixture
def swap_table(scale_env: Engine) -> Iterator[None]:
    """public.p058_swap with one row. Dropped after the test, with what took its name."""
    execute(scale_env, "CREATE TABLE public.p058_swap (x int)")
    execute(scale_env, "INSERT INTO public.p058_swap VALUES (1)")
    try:
        yield
    finally:
        execute(scale_env, "DROP TABLE IF EXISTS public.p058_swap_old")
        kind = scalar(
            scale_env, "SELECT relkind FROM pg_class WHERE oid = to_regclass('p058_swap')"
        )
        if kind == "S":
            execute(scale_env, "DROP SEQUENCE public.p058_swap")
        elif kind is not None:
            execute(scale_env, "DROP TABLE public.p058_swap")


# Round 5 (Codex finding 2), round 6 and round 7 (F1): after the first refused try another session
# renames a listed table that has a row. Nothing, an empty table or a sequence takes its old name.
# The next LOCK TABLE raises UndefinedTable, locks another oid, or raises WrongObjectType. The
# identity check of the listed tables then gives the busy refusal, never "failed (...)".
@pytest.mark.parametrize(
    ("kind", "expected_tries"),
    [("nothing", [False]), ("empty table", [False, True]), ("sequence", [False])],
)
def test_swapped_table_after_a_try_refuses_as_busy(
    scale_env: Engine,
    swap_table: None,
    tries: list[bool],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    kind: str,
    expected_tries: list[bool],
) -> None:
    assert _run_with_swap_after_first_try(scale_env, tries, monkeypatch, kind) == 1
    assert capsys.readouterr().err == BUSY
    assert tries == expected_tries, tries
    assert scalar(scale_env, "SELECT count(*) FROM public.p058_swap_old") == 1
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)


# Round 6 and round 7 (F1): the holder keeps its lock, all 5 tries fail, and the swap comes just
# before the reads of the path without the table lock. With nothing under the old name a read
# raises UndefinedTable. A sequence under the old name can be read, and it has a row, so only the
# identity check keeps the command from "not empty: public.p058_swap". Both are busy.
@pytest.mark.parametrize("kind", ["nothing", "sequence"])
def test_swapped_table_before_the_reads_refuses_as_busy(
    scale_env: Engine,
    swap_table: None,
    tries: list[bool],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    kind: str,
) -> None:
    real = load._rows_or_busy

    async def swapped_first(connection: AsyncConnection, tables: Any) -> Any:
        await asyncio.to_thread(_swap, scale_env, kind)  # the revision row lock has ended
        return await real(connection, tables)

    monkeypatch.setattr(load, "_rows_or_busy", swapped_first)
    held, ended = threading.Event(), threading.Event()
    statement = "LOCK TABLE team IN SHARE UPDATE EXCLUSIVE MODE"
    with ThreadPoolExecutor(1) as pool:
        holding = pool.submit(_hold, scale_env, statement, held, ended.is_set)
        assert held.wait(30)
        try:
            assert _run() == 1
        finally:
            ended.set()
        holding.result(timeout=90)
    assert capsys.readouterr().err == BUSY
    assert tries == [False] * 5, tries
    assert scalar(scale_env, "SELECT count(*) FROM public.p058_swap_old") == 1
    assert _counts(scale_env) == dict.fromkeys(TABLES, 0)
