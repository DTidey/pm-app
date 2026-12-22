"""Alembic revision 0002: the identity tables and the runtime grants -- packet 007.

AC1 (ARCHITECTURE.md 5.1, SES-01 item 1, OI-12).
"""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import scalar

PRIVILEGES = ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER")
EXPECTED_GRANTS = {
    '"user"': {"SELECT", "INSERT", "UPDATE"},
    "session": {"SELECT", "INSERT", "UPDATE", "DELETE"},
    "login_request": {"SELECT", "INSERT", "DELETE"},
    # Packet 018 (revision 0005): administration writes append audit rows. Still no SELECT.
    # Packet 084: revision 0012 adds SELECT for the administrator audit route.
    "admin_audit": {"INSERT", "SELECT"},
}
SESSION_COLUMNS = {
    "id",
    "token_hash",
    "user_id",
    "authenticated_at",
    "last_user_activity_at",
    "absolute_expires_at",
    "revoked_at",
    "created_at",
}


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


# AC1 (OI-12): with PM_RUNTIME_DATABASE_ROLE, the runtime role gets exactly these privileges
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert {table: _granted(owner_engine, table) for table in EXPECTED_GRANTS} == EXPECTED_GRANTS


# AC1 (SES-01 item 1): the session table has the SES-01 columns
def test_session_columns(owner_engine: Engine) -> None:
    columns = scalar(
        owner_engine,
        "SELECT array_agg(column_name::text) FROM information_schema.columns"
        " WHERE table_name = 'session'",
    )
    assert set(columns) == SESSION_COLUMNS


def _insert_user(engine: Engine, issuer: str, subject: str, role: str = "portfolio_viewer") -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                'INSERT INTO "user" (id, okta_issuer, okta_subject, role)'
                " VALUES (gen_random_uuid(), :issuer, :subject, :role)"
            ),
            {"issuer": issuer, "subject": subject, "role": role},
        )


# AC1 (ID-01): the database refuses a second profile for the same (issuer, subject)
def test_unique_issuer_subject(clean_identity: Engine) -> None:
    _insert_user(clean_identity, "https://i", "s")
    _insert_user(clean_identity, "https://other", "s")
    with pytest.raises(IntegrityError, match="uq_user_okta_identity"):
        _insert_user(clean_identity, "https://i", "s")


# AC1: an empty issuer or subject and an unknown role are refused
@pytest.mark.parametrize(
    ("issuer", "subject", "role", "constraint"),
    [
        ("", "s", "portfolio_viewer", "ck_user_identity_present"),
        ("https://i", "", "portfolio_viewer", "ck_user_identity_present"),
        ("https://i", "s", "project_owner", "ck_user_role"),
    ],
)
def test_profile_constraints(
    clean_identity: Engine, issuer: str, subject: str, role: str, constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _insert_user(clean_identity, issuer, subject, role)


# AC1 adversarial: the runtime role cannot delete a profile or change the audit. Packet 084: it
# reads the audit since revision 0012
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str]) -> None:
    engine = create_engine(identity_urls[1])
    try:
        for sql in ('DELETE FROM "user"', "UPDATE admin_audit SET action = 'x'"):
            with pytest.raises(Exception, match="permission denied"):
                with engine.begin() as connection:
                    connection.execute(text(sql))
    finally:
        engine.dispose()


# AC1: without PM_RUNTIME_DATABASE_ROLE the migration grants nothing. Downgrade removes all.
def test_upgrade_without_role_and_downgrade(
    owner_url: str, runtime_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_no_grants")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_no_grants")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    try:
        assert all(_granted(engine, table) == set() for table in EXPECTED_GRANTS)
        command.downgrade(config, "base")
        tables = scalar(
            engine,
            "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'"
            " AND table_name IN ('user', 'session', 'login_request', 'admin_audit')",
        )
        assert tables == 0
    finally:
        engine.dispose()
