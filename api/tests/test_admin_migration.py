"""Alembic revision 0005: the unique team name and the administration write grants -- packet 018
AC1.

OI-12: the runtime role gets exactly the privileges of `RUNTIME_GRANTS`. `admin_audit` stays
append-only. The downgrade revokes the privileges and drops the index.
"""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_access_migration import _granted, _team, _user

INDEX_COUNT = "SELECT count(*) FROM pg_indexes WHERE indexname = 'uq_team_name'"


# AC1: team names are unique, ignoring letter case and leading or trailing spaces
@pytest.mark.parametrize("other", ["Platform", "platform", "  PLATFORM ", "pLaTfOrM  "])
def test_unique_team_name(clean_identity: Engine, other: str) -> None:
    creator = _user(clean_identity)
    _team(clean_identity, creator, "Platform")
    with pytest.raises(IntegrityError, match="uq_team_name"):
        _team(clean_identity, creator, other)


# AC1: a different name, and a name that differs inside, are allowed. Only spaces are trimmed,
# as in `ck_team_name` (btrim), so a trailing tab makes another name.
def test_distinct_team_names(clean_identity: Engine) -> None:
    creator = _user(clean_identity)
    for name in ("Platform", "Platform 2", "Plat form", "Platform\t"):
        _team(clean_identity, creator, name)
    assert scalar(clean_identity, "SELECT count(*) FROM team") == 4


# AC1 adversarial: the runtime role can write teams, memberships and audit rows, but cannot
# delete a team or change an audit row. Packet 084 (spec 065 section d): revision 0012 grants
# SELECT on the audit for the administrator audit route, so the read case moved there.
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE admin_audit SET action = 'x'",
        "DELETE FROM admin_audit",
        "DELETE FROM team",
    ],
    ids=["update-audit", "delete-audit", "delete-team"],
)
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


# AC1: downgrade to 0004 drops the index and revokes the 0005 privileges. Upgrade restores them.
def test_downgrade_removes_admin_writes(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_admin_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_admin_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    try:
        assert scalar(engine, INDEX_COUNT) == 1
        assert _granted(engine, "admin_audit") == {"INSERT", "SELECT"}  # packet 084: 0012
        command.downgrade(config, "0004")
        assert scalar(engine, INDEX_COUNT) == 0
        assert _granted(engine, "team") == {"SELECT"}
        assert _granted(engine, "team_membership") == {"SELECT"}
        assert _granted(engine, "admin_audit") == set()
        assert scalar(engine, "SELECT version_num FROM alembic_version") == "0004"
        command.upgrade(config, "head")
        assert scalar(engine, INDEX_COUNT) == 1
        assert _granted(engine, "team") == {"SELECT", "INSERT", "UPDATE"}
        assert _granted(engine, "team_membership") == {"SELECT", "INSERT", "DELETE"}
    finally:
        engine.dispose()
