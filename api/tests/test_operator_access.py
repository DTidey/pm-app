"""Operator writes that change access are access changes -- packet 038.

AC-25 rule 20 (C), AC-28 (C), DEC-29.4 (C), JOB-04 (C), David's answer PM-15 A (2026-12-09).
`admin-bootstrap` and `dev-seed` take `disclosure_revision` FOR UPDATE first and increment it
once when they change a role, a membership or a grant. The tests run `python -m pm.operator`
in-process with the migration (owner) URL, like the packet 007 tests. AT-106 and AT-78 parts.
"""

from __future__ import annotations

import asyncio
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
from pm.operator.__main__ import main
from pm.operator.access_fixture import project_id, team_id
from pm.operator.demo_fixture import WAREHOUSE, demo_project_id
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
    before = _revision(operator_env)
    assert main(_bootstrap("person")) == 0
    assert capsys.readouterr().out == f"admin-bootstrap: {outcome}\n"
    assert _revision(operator_env) == before + 1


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
    before = _revision(operator_env)
    assert main(_bootstrap("person", issuer)) == status
    assert _revision(operator_env) == before


# AC2: the first run creates roles, memberships and grants: one increment in total
def test_dev_seed_bumps_once(dev_env: Engine) -> None:
    before = _revision(dev_env)
    assert main(["dev-seed"]) == 0
    assert _revision(dev_env) == before + 1


# AC2: a rerun changes nothing and does not increment
def test_dev_seed_rerun_no_bump(dev_env: Engine) -> None:
    assert main(["dev-seed"]) == 0
    before = _revision(dev_env)
    assert main(["dev-seed"]) == 0
    assert _revision(dev_env) == before


_ACCESS_STATE = (
    "SELECT json_build_object("
    "'roles', (SELECT json_agg(role ORDER BY id) FROM \"user\"),"
    "'members', (SELECT json_agg(json_build_array(team_id, user_id) ORDER BY team_id, user_id)"
    " FROM team_membership),"
    "'grants', (SELECT json_agg(id ORDER BY id) FROM project_access_grant))"
)

# Each damage changes one access row of the seeded state. SQL and its parameter.
DAMAGES: dict[str, tuple[str, Callable[[Engine], uuid.UUID]]] = {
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
    before = _revision(dev_env)
    assert main(["dev-seed"]) == 0
    assert scalar(dev_env, _ACCESS_STATE) == seeded
    assert _revision(dev_env) == before + 1


# AC2: a restored demo task is not an access change (a new task, as in the API)
def test_dev_seed_task_restore_no_bump(dev_env: Engine) -> None:
    assert main(["dev-seed"]) == 0
    task = scalar(dev_env, "SELECT id FROM task WHERE title = 'Agree the page list'")
    execute(dev_env, "DELETE FROM activity WHERE task_id = :t", t=task)
    execute(dev_env, "DELETE FROM task WHERE id = :t", t=task)
    before = _revision(dev_env)
    assert main(["dev-seed"]) == 0
    assert scalar(dev_env, "SELECT count(*) FROM task WHERE id = :t", t=task) == 1
    assert _revision(dev_env) == before


# AC3: the first statement of each operator transaction takes the revision row FOR UPDATE, and
# no statement takes it FOR SHARE
@pytest.mark.parametrize("command", ["admin-bootstrap", "dev-seed"])
def test_operator_lock_first(dev_env: Engine, statements: list[str], command: str) -> None:
    argv = _bootstrap("person", DEX_ISSUER) if command == "admin-bootstrap" else ["dev-seed"]
    statements.clear()
    assert main(argv) == 0
    assert statements[0].endswith("FROM disclosure_revision FOR UPDATE"), statements[0]
    assert _revision_locks(statements) == [statements[0]]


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

    before = _revision(operator_env)
    with pytest.raises(_Abort):
        async with owner_async_engine.begin() as connection:
            outcome = await admin_bootstrap(connection, ISSUER, "person", "ops-alice")
            assert outcome.value == "created"
            assert await connection.scalar(text(REVISION)) == before + 1
            raise _Abort
    assert _revision(operator_env) == before
    assert scalar(operator_env, 'SELECT count(*) FROM "user"') == 0


# AC4: the same for dev-seed: no profile, fixture row or increment stays
async def test_dev_seed_rollback_no_bump(dev_env: Engine, owner_async_engine: AsyncEngine) -> None:
    from pm.operator.access_change import dev_seed

    before = _revision(dev_env)
    with pytest.raises(_Abort):
        async with owner_async_engine.begin() as connection:
            await dev_seed(connection, DEX_ISSUER, "ops-alice")
            assert await connection.scalar(text(REVISION)) == before + 1
            raise _Abort
    assert _revision(dev_env) == before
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
    before = _revision(dev_env)
    async with owner_async_engine.connect() as holder:
        await holder.begin()
        await protected_write(holder, writer, {})
        operator = asyncio.ensure_future(asyncio.to_thread(main, argv))
        await _wait_for_lock_wait(owner_async_engine)
        assert not operator.done()
        await holder.commit()
    assert await asyncio.wait_for(operator, 30) == 0
    assert _revision(dev_env) == before + 1


def _hold_first_bump(monkeypatch: pytest.MonkeyPatch) -> tuple[threading.Event, threading.Event]:
    """The first operator increment sets `reached`, then waits for `release` with its
    transaction open, so it holds `disclosure_revision` FOR UPDATE. Later increments run on."""
    from pm.operator import access_change

    reached, release = threading.Event(), threading.Event()
    real_bump = bump_disclosure_revision

    async def held_bump(connection: Any) -> None:
        await real_bump(connection)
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
    before = _revision(dev_env)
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


# AC6: sessions-purge is not an access change: no revision lock and no increment
def test_sessions_purge_no_bump(operator_env: Engine, statements: list[str]) -> None:
    before = _revision(operator_env)
    statements.clear()
    assert main(["sessions-purge"]) == 0
    assert not [s for s in statements if "disclosure_revision" in s]
    assert _revision(operator_env) == before


# AC5 (adversarial): two operator commands never overlap. The second one waits for the commit of
# the first, then makes its own change with its own increment.
async def test_operators_never_overlap(
    operator_env: Engine, owner_async_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = _revision(operator_env)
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
