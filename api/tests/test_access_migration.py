"""Alembic revision 0003: the access tables, the sequence and the runtime grants -- packet 008.

AC1 (ARCHITECTURE.md 5.1 and 5.4, DEC-26, OI-12).
"""

from __future__ import annotations

import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_identity_migration import PRIVILEGES

EXPECTED_GRANTS = {
    # Packet 018 (revision 0005) adds the team and membership writes. Still no DELETE on team.
    "team": {"SELECT", "INSERT", "UPDATE"},
    "team_membership": {"SELECT", "INSERT", "DELETE"},
    # Packet 012 (revision 0004) adds INSERT for POST /api/v1/projects. Still no DELETE.
    "project": {"SELECT", "INSERT", "UPDATE"},
    # Packet 158 (revision 0020) adds the grant writes of the grant routes. Still no UPDATE.
    "project_access_grant": {"SELECT", "INSERT", "DELETE"},
    "disclosure_revision": {"SELECT", "UPDATE"},
}
ACCESS_TABLES = tuple(EXPECTED_GRANTS)


def _granted(engine: Engine, table: str) -> set[str]:
    return {
        privilege
        for privilege in PRIVILEGES
        if scalar(
            engine,
            "SELECT has_table_privilege(:role, :table, :privilege)",
            role=RUNTIME_ROLE,
            table=table,
            privilege=privilege,
        )
    }


def _user(engine: Engine) -> uuid.UUID:
    user_id = uuid.uuid7()
    execute(
        engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject) VALUES (:id, :i, :s)',
        id=user_id,
        i="https://i",
        s=str(user_id),
    )
    return user_id


def _project(engine: Engine, owner: uuid.UUID, name: str = "P") -> uuid.UUID:
    project_id = uuid.uuid7()
    execute(
        engine,
        "INSERT INTO project (id, name, owner_id, created_by, updated_by)"
        " VALUES (:id, :name, :o, :o, :o)",
        id=project_id,
        name=name,
        o=owner,
    )
    return project_id


def _team(engine: Engine, creator: uuid.UUID, name: str = "T") -> uuid.UUID:
    team_id = uuid.uuid7()
    execute(
        engine,
        "INSERT INTO team (id, name, created_by, updated_by) VALUES (:id, :name, :c, :c)",
        id=team_id,
        name=name,
        c=creator,
    )
    return team_id


# AC1 (OI-12): with PM_RUNTIME_DATABASE_ROLE, the runtime role gets exactly these privileges
def test_runtime_role_access_privileges(owner_engine: Engine) -> None:
    assert {table: _granted(owner_engine, table) for table in ACCESS_TABLES} == EXPECTED_GRANTS


# AC1 adversarial: the runtime role cannot change grants, or delete a project or a team. Packet 018
# (revision 0005) allows membership writes, so a team delete replaces the membership insert.
# Packet 158 (revision 0020) allows grant inserts and deletes, so a grant update replaces the
# insert.
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE project_access_grant SET created_by = created_by",
        "DELETE FROM team",
        "DELETE FROM project",
        "DELETE FROM disclosure_revision",
    ],
    ids=["grant", "delete-team", "delete-project", "delete-revision"],
)
def test_adversarial_runtime_role_cannot_write_access(
    identity_urls: tuple[str, str], statement: str
) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


# AC1: project defaults (DEC-04: Planned, organisation-visible) and display numbers (DEC-26)
def test_project_defaults_and_display_numbers(clean_identity: Engine) -> None:
    owner = _user(clean_identity)
    first = _project(clean_identity, owner, "First")
    second = _project(clean_identity, owner, "Second")
    row = scalar(
        clean_identity,
        "SELECT json_build_object('v', visibility, 's', lifecycle_status, 'a', archived,"
        " 'r', revision) FROM project WHERE id = :id",
        id=first,
    )
    assert row == {"v": "organisation", "s": "planned", "a": False, "r": 1}
    numbers = [
        scalar(clean_identity, "SELECT display_number FROM project WHERE id = :id", id=project)
        for project in (first, second)
    ]
    assert numbers[1] > numbers[0]
    with pytest.raises(IntegrityError, match="project_display_number_key"):
        execute(
            clean_identity,
            "UPDATE project SET display_number = :n WHERE id = :id",
            n=numbers[0],
            id=second,
        )


# AC1: the checks on names, visibility and lifecycle status
@pytest.mark.parametrize(
    ("column", "bad_value", "constraint"),
    [
        ("name", "   ", "ck_project_name"),
        ("name", "x" * 201, "ck_project_name"),
        ("visibility", "public", "ck_project_visibility"),
        ("lifecycle_status", "done", "ck_project_lifecycle_status"),
    ],
)
def test_project_checks(
    clean_identity: Engine, column: str, bad_value: str, constraint: str
) -> None:
    project = _project(clean_identity, _user(clean_identity))
    with pytest.raises(IntegrityError, match=constraint):
        execute(
            clean_identity,
            f"UPDATE project SET {column} = :v WHERE id = :id",
            v=bad_value,
            id=project,
        )


# AC1: a grant has exactly one grantee, and the same grantee cannot be granted twice
def test_grant_constraints(clean_identity: Engine) -> None:
    user = _user(clean_identity)
    project = _project(clean_identity, user)
    team = _team(clean_identity, user)
    insert = (
        "INSERT INTO project_access_grant (id, project_id, user_id, team_id, created_by)"
        " VALUES (gen_random_uuid(), :p, :u, :t, :c)"
    )
    for user_id, team_id in ((None, None), (user, team)):
        with pytest.raises(IntegrityError, match="ck_grant_one_grantee"):
            execute(clean_identity, insert, p=project, u=user_id, t=team_id, c=user)
    execute(clean_identity, insert, p=project, u=user, t=None, c=user)
    execute(clean_identity, insert, p=project, u=None, t=team, c=user)
    with pytest.raises(IntegrityError, match="uq_grant_project_user"):
        execute(clean_identity, insert, p=project, u=user, t=None, c=user)
    with pytest.raises(IntegrityError, match="uq_grant_project_team"):
        execute(clean_identity, insert, p=project, u=None, t=team, c=user)


# AC1: one membership row for each (team, user) pair, and team names follow section 12.1
def test_team_constraints(clean_identity: Engine) -> None:
    user = _user(clean_identity)
    team = _team(clean_identity, user)
    insert = "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)"
    execute(clean_identity, insert, t=team, u=user)
    with pytest.raises(IntegrityError, match="team_membership_pkey"):
        execute(clean_identity, insert, t=team, u=user)
    with pytest.raises(IntegrityError, match="ck_team_name"):
        _team(clean_identity, user, "x" * 101)


# AC1: disclosure_revision has exactly one row, which starts at 0
def test_disclosure_revision_single_row(owner_engine: Engine) -> None:
    assert scalar(owner_engine, "SELECT count(*) FROM disclosure_revision WHERE id = 1") == 1
    with pytest.raises(IntegrityError, match="ck_disclosure_revision_single_row"):
        execute(owner_engine, "INSERT INTO disclosure_revision (id, value) VALUES (2, 0)")
    with pytest.raises(IntegrityError, match="disclosure_revision_pkey"):
        execute(owner_engine, "INSERT INTO disclosure_revision (id, value) VALUES (1, 0)")


# AC1: downgrade to 0002 removes the five tables and the sequence, upgrade restores them
def test_downgrade_removes_access_model(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_access_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_access_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    count_tables = (
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'"
        " AND table_name = ANY(:names)"
    )
    count_sequence = "SELECT count(*) FROM pg_class WHERE relname = 'project_display_number_seq'"
    try:
        assert scalar(engine, count_tables, names=list(ACCESS_TABLES)) == 5
        assert all(_granted(engine, table) == set() for table in ACCESS_TABLES)
        command.downgrade(config, "0002")
        assert scalar(engine, count_tables, names=list(ACCESS_TABLES)) == 0
        assert scalar(engine, count_sequence) == 0
        assert scalar(engine, "SELECT version_num FROM alembic_version") == "0002"
        command.upgrade(config, "head")
        assert scalar(engine, "SELECT count(*) FROM disclosure_revision") == 1
    finally:
        engine.dispose()
