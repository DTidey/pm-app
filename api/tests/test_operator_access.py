"""Operator writes that change access are access changes -- packet 038.

AC-25 rule 20 (C), AC-28 (C), DEC-29.4 (C), JOB-04 (C), David's answer PM-15 A (2026-12-09).
`admin-bootstrap` and `dev-seed` take `disclosure_revision` FOR UPDATE first and increment it
once when they change a role, a membership or a grant. Each increment writes one `access.changed`
outbox row (packet 026). The tests run `python -m pm.operator` in-process with the migration
(owner) URL, like the packet 007 tests. AT-106 and AT-78 parts.

The outbox has no foreign key, so `clean_identity` does not empty it. Each test reads only the
rows after the highest `pos` that it saw first.
"""

from __future__ import annotations

import asyncio
import re
import threading
import uuid
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from sqlalchemy import Engine, event, text
from sqlalchemy.ext.asyncio import AsyncEngine

import fake_issuer
from identity_support import execute, scalar
from pm.auth.models import Role
from pm.live.outbox import OUTBOX_LOCK_KEY
from pm.modules.tasks.ranks import task_columns
from pm.operator.__main__ import main
from pm.operator.access_fixture import PROJECTS, TEAMS, project_id, team_id
from pm.operator.demo_fixture import DEMO_PROJECTS, DEMO_TASKS, WAREHOUSE, demo_project_id
from pm.operator.dev_seed import DEV_USERS, DEX_ISSUER, dex_subject
from pm.policy.write import bump_disclosure_revision, protected_write

ISSUER = fake_issuer.ISSUER
REVISION = "SELECT value FROM disclosure_revision"


class _Abort(Exception):
    """Raised inside a transaction to roll it back."""


@pytest.fixture
def operator_env(
    identity_urls: tuple[str, str], clean_identity: Engine, monkeypatch: pytest.MonkeyPatch
) -> Engine:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", identity_urls[0])
    monkeypatch.setenv("PM_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("PM_ENVIRONMENT", "test")
    monkeypatch.setenv("PM_OPERATOR_ACCOUNT", "ops-alice")
    return clean_identity


@pytest.fixture
def dev_env(operator_env: Engine, monkeypatch: pytest.MonkeyPatch) -> Engine:
    monkeypatch.setenv("PM_ENVIRONMENT", "development")
    monkeypatch.setenv("PM_OIDC_ISSUER", DEX_ISSUER)
    return operator_env


def _revision(engine: Engine) -> int:
    return int(scalar(engine, REVISION))


def _pos(engine: Engine) -> int:
    return int(scalar(engine, "SELECT coalesce(max(pos), 0) FROM outbox"))


def _access_events(engine: Engine, after: int) -> list[dict[str, Any]]:
    """The payloads of the `access.changed` rows after `after`, in `pos` order. Fails if any
    other event type was written, so a command writes no other outbox row."""
    rows = scalar(
        engine,
        "SELECT coalesce(json_agg(json_build_array(event_type, payload) ORDER BY pos), '[]')"
        " FROM outbox WHERE pos > :after",
        after=after,
    )
    assert {row[0] for row in rows} <= {"access.changed"}, rows
    return [row[1] for row in rows]


def _bootstrap_event(user_id: uuid.UUID, from_role: Role | None) -> dict[str, Any]:
    return {
        "kind": "admin_bootstrap",
        "user_id": str(user_id),
        "from_role": None if from_role is None else from_role.value,
        "to_role": "service_administrator",
    }


def _bootstrap(subject: str, issuer: str = ISSUER) -> list[str]:
    return ["admin-bootstrap", "--issuer", issuer, "--subject", subject]


def _make_user(engine: Engine, subject: str, role: Role, *, suspended: bool = False) -> uuid.UUID:
    user_id = uuid.uuid7()
    execute(
        engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject, role, suspended)'
        " VALUES (:id, :issuer, :subject, :role, :suspended)",
        id=user_id,
        issuer=ISSUER,
        subject=subject,
        role=role.value,
        suspended=suspended,
    )
    return user_id


def _dev_user(engine: Engine, name: str) -> uuid.UUID:
    subject = dex_subject(DEV_USERS[name][0])
    found = scalar(engine, 'SELECT id FROM "user" WHERE okta_subject = :s', s=subject)
    return uuid.UUID(str(found))


@pytest.fixture
def statements() -> Iterator[list[str]]:
    """Every SQL statement of every engine while the test runs, with whitespace collapsed."""
    seen: list[str] = []

    def record(_conn: Any, _cursor: Any, statement: str, *_args: Any) -> None:
        seen.append(" ".join(statement.split()))

    event.listen(Engine, "before_cursor_execute", record)
    yield seen
    event.remove(Engine, "before_cursor_execute", record)


def _revision_locks(seen: list[str]) -> list[str]:
    return [s for s in seen if "FROM disclosure_revision" in s and " FOR " in s]


# AC1: `created` and `promoted` give the administrator role, so each increments exactly once
@pytest.mark.parametrize("outcome", ["created", "promoted"])
def test_bootstrap_bumps_once(
    operator_env: Engine, capsys: pytest.CaptureFixture[str], outcome: str
) -> None:
    if outcome == "promoted":
        _make_user(operator_env, "person", Role.CONTRIBUTOR)
    before, pos = _revision(operator_env), _pos(operator_env)
    assert main(_bootstrap("person")) == 0
    assert capsys.readouterr().out == f"admin-bootstrap: {outcome}\n"
    assert _revision(operator_env) == before + 1
    person = uuid.UUID(str(scalar(operator_env, 'SELECT id FROM "user"')))
    from_role = Role.CONTRIBUTOR if outcome == "promoted" else None
    assert _access_events(operator_env, pos) == [_bootstrap_event(person, from_role)]


# AC1: an existing administrator, a suspended profile and another issuer change no access
@pytest.mark.parametrize(
    ("case", "status"), [("unchanged", 0), ("refused_suspended", 1), ("other_issuer", 2)]
)
def test_bootstrap_no_bump(operator_env: Engine, case: str, status: int) -> None:
    if case == "unchanged":
        _make_user(operator_env, "person", Role.SERVICE_ADMINISTRATOR)
    if case == "refused_suspended":
        _make_user(operator_env, "person", Role.CONTRIBUTOR, suspended=True)
    issuer = "https://other.test.invalid" if case == "other_issuer" else ISSUER
    before, pos = _revision(operator_env), _pos(operator_env)
    assert main(_bootstrap("person", issuer)) == status
    assert _revision(operator_env) == before
    assert _access_events(operator_env, pos) == []


# AC2: the first run creates roles, memberships and grants: one increment in total
def test_dev_seed_bumps_once(dev_env: Engine) -> None:
    before, pos = _revision(dev_env), _pos(dev_env)
    assert main(["dev-seed"]) == 0
    assert _revision(dev_env) == before + 1
    assert _access_events(dev_env, pos) == [{"kind": "dev_seed"}]


# AC2: a rerun changes nothing and does not increment
def test_dev_seed_rerun_no_bump(dev_env: Engine) -> None:
    assert main(["dev-seed"]) == 0
    before, pos = _revision(dev_env), _pos(dev_env)
    assert main(["dev-seed"]) == 0
    assert _revision(dev_env) == before
    assert _access_events(dev_env, pos) == []


_ACCESS_STATE = (
    "SELECT json_build_object("
    "'roles', (SELECT json_agg(role ORDER BY id) FROM \"user\"),"
    "'members', (SELECT json_agg(json_build_array(team_id, user_id) ORDER BY team_id, user_id)"
    " FROM team_membership),"
    "'grants', (SELECT json_agg(id ORDER BY id) FROM project_access_grant))"
)

# Each damage changes one access row of the seeded state. SQL and its parameter.
DAMAGES: dict[str, tuple[str, Callable[[Engine], uuid.UUID]]] = {
    # Only the seeded administrator: dev-seed must count the bootstrap outcome `promoted`.
    "admin-role": (
        "UPDATE \"user\" SET role = 'contributor' WHERE id = :p",
        lambda e: _dev_user(e, "admin"),
    ),
    "role": (
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :p",
        lambda e: _dev_user(e, "owner"),
    ),
    "membership": ("DELETE FROM team_membership WHERE team_id = :p", lambda _: team_id("Data")),
    "user-grant": (
        "DELETE FROM project_access_grant WHERE user_id = :p",
        lambda e: _dev_user(e, "viewer"),
    ),
    "team-grant": (
        "DELETE FROM project_access_grant WHERE project_id = :p",
        lambda _: project_id("Research pipeline"),
    ),
    "demo-grant": (
        "DELETE FROM project_access_grant WHERE project_id = :p",
        lambda _: demo_project_id(WAREHOUSE),
    ),
}


# AC2: a run that restores one changed role, or one deleted membership or grant, increments
# once and restores the seeded state
@pytest.mark.parametrize("damage", list(DAMAGES))
def test_dev_seed_restore_bumps(dev_env: Engine, damage: str) -> None:
    assert main(["dev-seed"]) == 0
    seeded = scalar(dev_env, _ACCESS_STATE)
    sql, parameter = DAMAGES[damage]
    execute(dev_env, sql, p=parameter(dev_env))
    assert scalar(dev_env, _ACCESS_STATE) != seeded
    before, pos = _revision(dev_env), _pos(dev_env)
    assert main(["dev-seed"]) == 0
    assert scalar(dev_env, _ACCESS_STATE) == seeded
    assert _revision(dev_env) == before + 1
    assert _access_events(dev_env, pos) == [{"kind": "dev_seed"}]


# AC2: a restored demo task is not an access change (a new task, as in the API)
def test_dev_seed_task_restore_no_bump(dev_env: Engine) -> None:
    assert main(["dev-seed"]) == 0
    task = scalar(dev_env, "SELECT id FROM task WHERE title = 'Agree the page list'")
    execute(dev_env, "DELETE FROM activity WHERE task_id = :t", t=task)
    execute(dev_env, "DELETE FROM task WHERE id = :t", t=task)
    before, pos = _revision(dev_env), _pos(dev_env)
    assert main(["dev-seed"]) == 0
    assert scalar(dev_env, "SELECT count(*) FROM task WHERE id = :t", t=task) == 1
    assert _revision(dev_env) == before
    assert _access_events(dev_env, pos) == []


# AC3: the first statement of each operator transaction takes the revision row FOR UPDATE, and
# no statement takes it FOR SHARE
@pytest.mark.parametrize("command", ["admin-bootstrap", "dev-seed"])
def test_operator_lock_first(dev_env: Engine, statements: list[str], command: str) -> None:
    argv = _bootstrap("person", DEX_ISSUER) if command == "admin-bootstrap" else ["dev-seed"]
    statements.clear()
    assert main(argv) == 0
    assert statements[0].endswith("FROM disclosure_revision FOR UPDATE"), statements[0]
    assert _revision_locks(statements) == [statements[0]]


# One explicit lock statement: its DEC-29.4 step, its table (or "advisory"), its SQL and its
# bound parameters.
LockRecord = tuple[int, str, str, dict[str, Any]]
# One lock that a statement takes: its step, its table and its key (row ID or advisory key).
Lock = tuple[int, str, Any]
_FOR_CLAUSE = re.compile(r" FOR (?:NO KEY UPDATE|UPDATE|KEY SHARE|SHARE)(?: OF \S+)?$")
_TABLE = re.compile(r'(?:FROM|UPDATE) "?(\w+)"?')


@pytest.fixture
def lock_steps() -> Iterator[list[LockRecord]]:
    """Every explicit lock statement while the test runs, in run order. The steps: 1
    `disclosure_revision`, 2 project rows, 3 board columns, 4 task rows, 5 `user` and other rows,
    6 the outbox. Row locks are FOR ... clauses and UPDATE of an existing row."""
    records: list[LockRecord] = []

    def record(_conn: Any, _cursor: Any, statement: str, parameters: Any, *_args: Any) -> None:
        sql = " ".join(statement.split())
        values = parameters if isinstance(parameters, dict) else {}
        step = _lock_step(sql, values)
        if step is not None:
            table = "advisory" if "pg_advisory_xact_lock" in sql else _TABLE.findall(sql)[0]
            records.append((step, table, sql, dict(values)))

    event.listen(Engine, "before_cursor_execute", record)
    yield records
    event.remove(Engine, "before_cursor_execute", record)


def _lock_step(sql: str, parameters: dict[str, Any]) -> int | None:
    if "pg_advisory_xact_lock" in sql:
        return 6 if OUTBOX_LOCK_KEY in parameters.values() else 3
    locks = " FOR " in sql or sql.startswith("UPDATE ")
    if not locks or sql.startswith("UPDATE disclosure_revision"):
        return None  # the increment holds no new lock: step 1 already has the row
    for table, step in (("disclosure_revision", 1), ("project", 2), ("task", 4)):
        if f"FROM {table} " in sql + " " or sql.startswith(f"UPDATE {table} "):
            return step
    return 5


def _lock_keys(engine: Engine, record: LockRecord) -> list[Any]:
    """The keys that one statement locks, in lock order. A SELECT ... FOR statement runs again
    without its FOR clause: PostgreSQL locks the rows in the order that it returns them, after
    ORDER BY. The first column is the row ID (or the revision value of the one row)."""
    step, table, sql, parameters = record
    if table == "advisory":
        return list(parameters.values())
    if sql.startswith("UPDATE "):
        return [value for value in parameters.values() if isinstance(value, uuid.UUID)]
    if step == 1:
        return ["row"]
    with engine.connect() as connection:
        rows = connection.exec_driver_sql(_FOR_CLAUSE.sub("", sql), parameters).all()
    return [row[0] for row in rows]


def _existing_rows(engine: Engine) -> dict[str, set[Any]]:
    """The project and team IDs before the command. The replay runs after the command, so it
    also sees rows that the command inserted later. Those rows did not exist at lock time."""
    return {
        table: set(scalar(engine, f"SELECT coalesce(json_agg(id), '[]') FROM {table}"))  # noqa: S608
        for table in ("project", "team")
    }


def _first_locks(
    engine: Engine, records: list[LockRecord], existing: dict[str, set[Any]]
) -> list[Lock]:
    """The first lock of each (table, key), in run order. A later statement on a held row or key
    takes no new lock. A project or team row counts only if it existed before the command."""
    locks: list[Lock] = []
    seen: set[tuple[str, Any]] = set()
    for record in records:
        step, table = record[0], record[1]
        for key in _lock_keys(engine, record):
            if table in existing and str(key) not in existing[table]:
                continue
            if (table, key) not in seen:
                seen.add((table, key))
                locks.append((step, table, key))
    return locks


def _assert_lock_order(locks: list[Lock]) -> None:
    """DEC-29.4: the steps only go forward. Inside one step and one table, the keys only go up
    (uuid.UUID orders like the PostgreSQL uuid type)."""
    steps = [step for step, _table, _key in locks]
    assert steps == sorted(steps), locks
    for step, table in {(step, table) for step, table, _key in locks}:
        keys = [key for s, t, key in locks if (s, t) == (step, table)]
        assert keys == sorted(keys), (step, table, keys)


# The 14 distinct column keys of the 10 demo tasks: 6 team board and 8 project board columns.
DEMO_COLUMN_KEYS = {
    column.lock_key
    for fixture in DEMO_TASKS
    for column in task_columns(
        demo_project_id(fixture.project), team_id(fixture.team), {fixture.state}
    )
}
FIXTURE_PROJECT_IDS = sorted([p.id for p in PROJECTS] + [p.id for p in DEMO_PROJECTS])
FIXTURE_TEAM_IDS = sorted(t.id for t in TEAMS)
_USER_LOCK = re.compile(r'FROM "user" WHERE .* ORDER BY "user"\.id FOR UPDATE$')


def _keys(locks: list[Lock], step: int, table: str) -> list[Any]:
    return [key for s, t, key in locks if (s, t) == (step, table)]


def _assert_user_lock_statement(records: list[LockRecord]) -> None:
    """The `user` rows come from one statement that sorts by ID before FOR UPDATE, so the lock
    order does not depend on the replay alone."""
    user_selects = [r[2] for r in records if r[1] == "user" and r[2].startswith("SELECT ")]
    assert len(user_selects) == 1, user_selects
    assert _USER_LOCK.search(user_selects[0]), user_selects[0]


# AC3 (DEC-29.4): the explicit locks of each command only go forward through the steps, and
# inside each step they follow ID or key order. On an empty database, dev-seed takes all 14
# column locks (3) before the `user` row locks (5), and no project or team lock: no fixture row
# exists yet. The outbox (6) comes last.
@pytest.mark.parametrize(
    ("command", "expected"),
    [("admin-bootstrap", [1, 5, 6]), ("dev-seed", [1, 3, 5, 6])],
)
def test_operator_lock_order(
    dev_env: Engine, lock_steps: list[LockRecord], command: str, expected: list[int]
) -> None:
    argv = _bootstrap("person", DEX_ISSUER) if command == "admin-bootstrap" else ["dev-seed"]
    existing = _existing_rows(dev_env)
    lock_steps.clear()
    assert main(argv) == 0
    locks = _first_locks(dev_env, lock_steps, existing)
    _assert_lock_order(locks)
    assert sorted({step for step, _table, _key in locks}) == expected
    _assert_user_lock_statement(lock_steps)
    if command == "dev-seed":
        assert len(DEMO_COLUMN_KEYS) == 14
        assert _keys(locks, 3, "advisory") == sorted(DEMO_COLUMN_KEYS)
        assert _keys(locks, 2, "project") == _keys(locks, 5, "team") == []


def _damage_for_restore(engine: Engine) -> None:
    """Delete rows that the next dev-seed restores against existing projects and teams."""
    task = scalar(engine, "SELECT id FROM task WHERE title = 'Agree the page list'")
    for sql, params in (
        ("DELETE FROM team_membership WHERE team_id = :p", {"p": team_id("Data")}),
        ("DELETE FROM project_access_grant WHERE user_id IS NOT NULL", {}),
        (
            "DELETE FROM project_access_grant WHERE project_id = :p",
            {"p": demo_project_id(WAREHOUSE)},
        ),
        ("DELETE FROM activity WHERE task_id = :p", {"p": task}),
        ("DELETE FROM task WHERE id = :p", {"p": task}),
    ):
        execute(engine, sql, **params)


# AC3 (DEC-29.4, round 4): a restore run references existing projects and teams. It locks all 8
# fixture projects at step 2 before every column lock, and the 3 fixture teams at step 5 after
# the users and before the first restored row. Each set is in ID order.
def test_dev_seed_restore_lock_order(
    dev_env: Engine, lock_steps: list[LockRecord], statements: list[str]
) -> None:
    assert main(["dev-seed"]) == 0
    _damage_for_restore(dev_env)
    seeded_users = sorted(_dev_user(dev_env, name) for name in DEV_USERS)
    before, pos = _revision(dev_env), _pos(dev_env)
    existing = _existing_rows(dev_env)
    lock_steps.clear()
    statements.clear()
    assert main(["dev-seed"]) == 0
    locks = _first_locks(dev_env, lock_steps, existing)
    _assert_lock_order(locks)
    assert len(FIXTURE_PROJECT_IDS) == 8 and len(FIXTURE_TEAM_IDS) == 3
    assert _keys(locks, 2, "project") == FIXTURE_PROJECT_IDS
    assert _keys(locks, 3, "advisory") == sorted(DEMO_COLUMN_KEYS)
    assert _keys(locks, 5, "user") == seeded_users
    assert _keys(locks, 5, "team") == FIXTURE_TEAM_IDS
    user_lock = next(i for i, s in enumerate(statements) if _USER_LOCK.search(s))
    team_lock = next(i for i, s in enumerate(statements) if "FROM team " in s and " FOR " in s)
    restored = (
        "INSERT INTO team_membership",
        "INSERT INTO project_access_grant",
        "INSERT INTO task ",
    )
    first_restore = next(i for i, s in enumerate(statements) if s.startswith(restored))
    assert user_lock < team_lock < first_restore
    assert _revision(dev_env) == before + 1
    assert _access_events(dev_env, pos) == [{"kind": "dev_seed"}]


def _make_dev_profiles_reversed(engine: Engine) -> dict[str, uuid.UUID]:
    """The 4 synthetic profiles as earlier sign-ins with the default role. Their IDs go down in
    fixture order, so a lock in fixture order is not in ID order."""
    ids = sorted((uuid.uuid7() for _ in DEV_USERS), reverse=True)
    profiles = dict(zip(DEV_USERS, ids, strict=True))
    for name, user_id in profiles.items():
        execute(
            engine,
            'INSERT INTO "user" (id, okta_issuer, okta_subject) VALUES (:id, :issuer, :subject)',
            id=user_id,
            issuer=DEX_ISSUER,
            subject=dex_subject(DEV_USERS[name][0]),
        )
    return profiles


# AC3 (DEC-29.4, ARCHITECTURE.md 4.5 "in ID order within each table"): with profiles from
# earlier sign-ins, dev-seed still locks the synthetic `user` rows in ID order. The results and
# the single increment do not change.
def test_dev_seed_user_locks_in_id_order(
    dev_env: Engine, lock_steps: list[LockRecord], capsys: pytest.CaptureFixture[str]
) -> None:
    profiles = _make_dev_profiles_reversed(dev_env)
    before, pos = _revision(dev_env), _pos(dev_env)
    existing = _existing_rows(dev_env)
    lock_steps.clear()
    assert main(["dev-seed"]) == 0
    locks = _first_locks(dev_env, lock_steps, existing)
    user_locks = [key for _step, table, key in locks if table == "user"]
    assert user_locks == sorted(profiles.values())
    _assert_lock_order(locks)
    assert capsys.readouterr().out.splitlines()[:4] == [
        "dev-seed: admin: promoted",
        "dev-seed: owner: role contributor",
        "dev-seed: contributor: role contributor",
        "dev-seed: viewer: unchanged",
    ]
    assert _revision(dev_env) == before + 1
    assert _access_events(dev_env, pos) == [{"kind": "dev_seed"}]


# AC3: protected_write() keeps its step 1 statement in both modes
@pytest.mark.parametrize(("access_change", "mode"), [(False, "FOR SHARE"), (True, "FOR UPDATE")])
async def test_protected_write_lock_statements(
    operator_env: Engine,
    owner_async_engine: AsyncEngine,
    statements: list[str],
    access_change: bool,
    mode: str,
) -> None:
    user_id = _make_user(operator_env, "writer", Role.CONTRIBUTOR)
    statements.clear()
    async with owner_async_engine.begin() as connection:
        await protected_write(connection, user_id, {}, access_change=access_change)
    assert statements[0] == f"SELECT disclosure_revision.value FROM disclosure_revision {mode}"
    assert _revision_locks(statements) == [statements[0]]


# AC4: a failure after the increment rolls back the role and the increment together
async def test_bootstrap_rollback_no_bump(
    operator_env: Engine, owner_async_engine: AsyncEngine
) -> None:
    from pm.operator.access_change import admin_bootstrap

    before, pos = _revision(operator_env), _pos(operator_env)
    with pytest.raises(_Abort):
        async with owner_async_engine.begin() as connection:
            outcome = await admin_bootstrap(connection, ISSUER, "person", "ops-alice")
            assert outcome.value == "created"
            assert await connection.scalar(text(REVISION)) == before + 1
            assert await connection.scalar(text("SELECT max(pos) FROM outbox")) > pos
            raise _Abort
    assert _revision(operator_env) == before
    assert _access_events(operator_env, pos) == []
    assert scalar(operator_env, 'SELECT count(*) FROM "user"') == 0


# AC4: the same for dev-seed: no profile, fixture row or increment stays
async def test_dev_seed_rollback_no_bump(dev_env: Engine, owner_async_engine: AsyncEngine) -> None:
    from pm.operator.access_change import dev_seed

    before, pos = _revision(dev_env), _pos(dev_env)
    with pytest.raises(_Abort):
        async with owner_async_engine.begin() as connection:
            await dev_seed(connection, DEX_ISSUER, "ops-alice")
            assert await connection.scalar(text(REVISION)) == before + 1
            assert await connection.scalar(text("SELECT max(pos) FROM outbox")) > pos
            raise _Abort
    assert _revision(dev_env) == before
    assert _access_events(dev_env, pos) == []
    assert scalar(dev_env, 'SELECT count(*) FROM "user"') == 0
    assert scalar(dev_env, "SELECT count(*) FROM project_access_grant") == 0


async def _wait_for_lock_wait(engine: AsyncEngine) -> None:
    """Wait until some backend of this database waits for a lock, at most 10 seconds."""
    for _ in range(200):
        async with engine.connect() as connection:
            waiting = await connection.scalar(
                text(
                    "SELECT count(*) FROM pg_stat_activity"
                    " WHERE wait_event_type = 'Lock' AND datname = current_database()"
                )
            )
        if waiting:
            return
        await asyncio.sleep(0.05)
    raise AssertionError("nothing waited for a lock")


# AC5: a protected write holds the revision row FOR SHARE. Each command waits for its commit,
# then succeeds with one increment. No deadlock.
@pytest.mark.parametrize("command", ["admin-bootstrap", "dev-seed"])
async def test_operator_waits_for_write(
    dev_env: Engine, owner_async_engine: AsyncEngine, command: str
) -> None:
    writer = _make_user(dev_env, "writer", Role.CONTRIBUTOR)
    argv = _bootstrap("person", DEX_ISSUER) if command == "admin-bootstrap" else ["dev-seed"]
    before, pos = _revision(dev_env), _pos(dev_env)
    async with owner_async_engine.connect() as holder:
        await holder.begin()
        await protected_write(holder, writer, {})
        operator = asyncio.ensure_future(asyncio.to_thread(main, argv))
        await _wait_for_lock_wait(owner_async_engine)
        assert not operator.done()
        await holder.commit()
    assert await asyncio.wait_for(operator, 30) == 0
    assert _revision(dev_env) == before + 1
    assert len(_access_events(dev_env, pos)) == 1


def _hold_first_bump(monkeypatch: pytest.MonkeyPatch) -> tuple[threading.Event, threading.Event]:
    """The first operator increment sets `reached`, then waits for `release` with its
    transaction open, so it holds `disclosure_revision` FOR UPDATE. Later increments run on."""
    from pm.operator import access_change

    reached, release = threading.Event(), threading.Event()
    real_bump = bump_disclosure_revision

    async def held_bump(*args: Any) -> None:
        await real_bump(*args)
        if not reached.is_set():
            reached.set()
            await asyncio.to_thread(release.wait, 30)

    monkeypatch.setattr(access_change, "bump_disclosure_revision", held_bump)
    return reached, release


def _setup_promotion(engine: Engine) -> tuple[list[str], uuid.UUID]:
    return _bootstrap("person"), _make_user(engine, "person", Role.CONTRIBUTOR)


def _setup_restore(engine: Engine) -> tuple[list[str], uuid.UUID]:
    assert main(["dev-seed"]) == 0
    owner = _dev_user(engine, "owner")
    execute(engine, "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id", id=owner)
    return ["dev-seed"], owner


# AC5 (AC-28 rules 3-5): a protected write that starts while the command holds the row waits
# for its commit, then reads the new role of its actor
@pytest.mark.parametrize(
    ("setup", "role"),
    [(_setup_promotion, Role.SERVICE_ADMINISTRATOR), (_setup_restore, Role.CONTRIBUTOR)],
    ids=["admin-bootstrap", "dev-seed"],
)
async def test_write_waits_for_operator(
    dev_env: Engine,
    owner_async_engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    setup: Callable[[Engine], tuple[list[str], uuid.UUID]],
    role: Role,
) -> None:
    if setup is _setup_promotion:
        monkeypatch.setenv("PM_OIDC_ISSUER", ISSUER)
    # main() runs its own event loop with asyncio.run(), so the setup runs in a thread.
    argv, actor = await asyncio.to_thread(setup, dev_env)
    before, pos = _revision(dev_env), _pos(dev_env)
    reached, release = _hold_first_bump(monkeypatch)

    async def write() -> Role:
        async with owner_async_engine.begin() as connection:
            return (await protected_write(connection, actor, {})).actor.role

    operator = asyncio.ensure_future(asyncio.to_thread(main, argv))
    try:
        assert await asyncio.to_thread(reached.wait, 30)
        writing = asyncio.ensure_future(write())
        await _wait_for_lock_wait(owner_async_engine)
        assert not writing.done()
    finally:
        release.set()
    assert await asyncio.wait_for(operator, 30) == 0
    assert await asyncio.wait_for(writing, 30) is role
    assert _revision(dev_env) == before + 1
    assert len(_access_events(dev_env, pos)) == 1


# AC6: sessions-purge is not an access change: no revision lock and no increment
def test_sessions_purge_no_bump(operator_env: Engine, statements: list[str]) -> None:
    before, pos = _revision(operator_env), _pos(operator_env)
    statements.clear()
    assert main(["sessions-purge"]) == 0
    assert not [s for s in statements if "disclosure_revision" in s]
    assert _revision(operator_env) == before
    assert _access_events(operator_env, pos) == []


# AC5 (adversarial): two operator commands never overlap. The second one waits for the commit of
# the first, then makes its own change with its own increment.
async def test_operators_never_overlap(
    operator_env: Engine, owner_async_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    before, pos = _revision(operator_env), _pos(operator_env)
    reached, release = _hold_first_bump(monkeypatch)
    first = asyncio.ensure_future(asyncio.to_thread(main, _bootstrap("first")))
    try:
        assert await asyncio.to_thread(reached.wait, 30)
        second = asyncio.ensure_future(asyncio.to_thread(main, _bootstrap("second")))
        await _wait_for_lock_wait(owner_async_engine)
        assert not second.done()
        assert scalar(operator_env, 'SELECT count(*) FROM "user"') == 0
    finally:
        release.set()
    assert await asyncio.wait_for(first, 30) == 0
    assert await asyncio.wait_for(second, 30) == 0
    assert _revision(operator_env) == before + 2
    assert [event["kind"] for event in _access_events(operator_env, pos)] == ["admin_bootstrap"] * 2
