"""Alembic revision 0021: the risk/issue tables -- packet 159 AC1.

The `0019` row of spec 147 section i (I4-07). Packets 157 and 158 hold `0019` and `0020`, so this
revision is `0021` on `0019`, the head of main after packet 157 merged. Tables `risk_issue` and
`risk_issue_revision`, the sequence `risk_issue_display_number_seq`, the checks of kind, status,
title and limits, the index `ix_risk_issue_project`, and `activity.risk_issue_id` with
`ck_activity_risk_issue` and `ix_activity_risk_issue`. `ck_activity_action` adds the five
`risk_issue.*` actions. The runtime role gets exactly SELECT, INSERT and UPDATE on `risk_issue`,
SELECT and INSERT on `risk_issue_revision` and USAGE on the sequence.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from pm.modules.activity.enums import ActivityAction
from test_access_migration import _granted
from test_project_edit_migration import CHECK, VALIDATED, _migration

INDEX = "SELECT indexdef FROM pg_indexes WHERE indexname = :name"
TABLE = "SELECT to_regclass(:name)::text"
SEQUENCE_PRIVILEGES = ("USAGE", "SELECT", "UPDATE")
NEW_ACTIONS = {
    "risk_issue.created",
    "risk_issue.edited",
    "risk_issue.corrected",
    "risk_issue.withdrawn",
    "risk_issue.restored",
}


def _sequence_granted(engine: Engine) -> set[str]:
    return {
        privilege
        for privilege in SEQUENCE_PRIVILEGES
        if scalar(
            engine,
            "SELECT has_sequence_privilege(:role, 'risk_issue_display_number_seq', :privilege)",
            role=RUNTIME_ROLE,
            privilege=privilege,
        )
    }


def _exact_grants(engine: Engine) -> None:
    assert _granted(engine, "risk_issue") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(engine, "risk_issue_revision") == {"SELECT", "INSERT"}
    assert _sequence_granted(engine) == {"USAGE"}


# AC1: the exact runtime privileges. A withdrawal keeps the row, so no DELETE. The revisions are
# append-only (PUB-01). nextval() needs USAGE only
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    _exact_grants(owner_engine)
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}


# AC1: one head, and 0021 is on 0019 (spec 147 section i row `0019`, renumbered by merge order).
# Packet 158: 0020 is on 0021. Packet 166: 0022 is on 0020, so 0022 is the head now
def test_revision_chain() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1  # packet 168: 0023 is the head now
    revision = script.get_revision("0021")
    assert revision is not None and revision.down_revision == "0019"


# AC1: the grant list and the action list of the migration are the spec row. The new check holds
# every action of revision 0019 plus the five risk/issue actions
def test_grants_and_lists() -> None:
    migration = _migration("0021_risk_issue")
    assert migration.RUNTIME_GRANTS == {
        "risk_issue": "SELECT, INSERT, UPDATE",
        "risk_issue_revision": "SELECT, INSERT",
        "risk_issue_display_number_seq": "USAGE",
    }
    assert (migration.TITLE_MAX, migration.DESCRIPTION_MAX, migration.ACTION_NOTES_MAX) == (
        250,
        20000,
        10000,
    )
    assert set(migration.NEW_ACTIONS) - set(migration.OLD_ACTIONS) == NEW_ACTIONS
    assert migration.OLD_ACTIONS == _migration("0019_task_archive").NEW_ACTIONS
    # Packet 158: revision 0020 adds four project actions on top of this list
    assert migration.NEW_ACTIONS == _migration("0020_project_grants").OLD_ACTIONS
    newer = {
        "project.grant_added",
        "project.grant_removed",
        "project.visibility_changed",
        "project.owner_changed",
        "project.archived",  # packet 166, revision 0022
        "project.restored",
        "project.custom_values_changed",  # packet 168, revision 0023
        "risk_issue.custom_values_changed",
    }
    assert sorted(migration.NEW_ACTIONS) == sorted({a.value for a in ActivityAction} - newer)
    assert not hasattr(migration, "NEW_EVENT_TYPES")


# AC1: the head database has the checks and the indexes of the spec row
def test_checks_and_indexes(owner_engine: Engine) -> None:
    assert "(project_id, withdrawn, status)" in scalar(
        owner_engine, INDEX, name="ix_risk_issue_project"
    )
    assert "(risk_issue_id, occurred_at, id)" in scalar(
        owner_engine, INDEX, name="ix_activity_risk_issue"
    )
    assert "'risk'" in scalar(owner_engine, CHECK, name="ck_risk_issue_kind")
    assert "'in_progress'" in scalar(owner_engine, CHECK, name="ck_risk_issue_status")
    title = scalar(owner_engine, CHECK, name="ck_risk_issue_title")
    assert "btrim" in title and "250" in title
    assert "20000" in scalar(owner_engine, CHECK, name="ck_risk_issue_description")
    assert "10000" in scalar(owner_engine, CHECK, name="ck_risk_issue_action_notes")
    assert "risk_issue_id IS NOT NULL" in scalar(owner_engine, CHECK, name="ck_activity_risk_issue")
    actions = scalar(owner_engine, CHECK, name="ck_activity_action")
    assert all(f"'{action}'" in actions for action in NEW_ACTIONS)
    # Packet 168: revision 0023 adds `custom_values`, so the column exists at the head
    assert "custom_values" in str(
        scalar(
            owner_engine,
            "SELECT string_agg(column_name, ',') FROM information_schema.columns"
            " WHERE table_name = 'risk_issue'",
        )
    )


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0019 (packet 157), migrated with the runtime role grants."""
    name = f"pm_risk_issue_{uuid.uuid4().hex[:12]}"
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql(f"CREATE DATABASE {name}")
    finally:
        admin.dispose()
    url = with_database(owner_url, name)
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "0019")
    engine = create_engine(url)
    yield config, engine
    engine.dispose()


def _project(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    user_id, project_id = uuid.uuid4(), uuid.uuid4()
    execute(
        engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
        " VALUES (:id, 'i', :subject, 'N', 'service_administrator')",
        id=user_id,
        subject=f"s-{user_id}",
    )
    execute(
        engine,
        "INSERT INTO project (id, name, owner_id, created_by, updated_by)"
        " VALUES (:id, 'P', :user, :user, :user)",
        id=project_id,
        user=user_id,
    )
    return user_id, project_id


def _risk(
    engine: Engine, user_id: uuid.UUID, project_id: uuid.UUID, **columns: object
) -> uuid.UUID:
    values = {"kind": "risk", "title": "Title", **columns}
    risk_id = uuid.uuid4()
    names = ", ".join(values)
    marks = ", ".join(f":{name}" for name in values)
    execute(
        engine,
        f"INSERT INTO risk_issue (id, project_id, created_by, updated_by, {names})"
        f" VALUES (:id, :project, :user, :user, {marks})",
        id=risk_id,
        project=project_id,
        user=user_id,
        **values,
    )
    return risk_id


def _history(engine: Engine, user_id: uuid.UUID, risk_id: uuid.UUID | None) -> None:
    execute(
        engine,
        "INSERT INTO activity (id, actor_id, action, audience, risk_issue_id)"
        " VALUES (gen_random_uuid(), :a, 'risk_issue.created',"
        " 'project_owner_and_administrators', :r)",
        a=user_id,
        r=risk_id,
    )


# AC1: 0019 has no risk/issue table. The upgrade creates the tables, the sequence and the column
# with the exact grants. A new row is Open and gets the next `RI-` number. The downgrade drops them
# with their history entries (spec 147 section i: it deletes data) and restores the older action
# check as NOT VALID. The upgrade runs again
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    assert scalar(engine, TABLE, name="risk_issue") is None
    command.upgrade(config, "0021")
    user_id, project_id = _project(engine)
    first, second = _risk(engine, user_id, project_id), _risk(engine, user_id, project_id)
    numbers = "SELECT display_number FROM risk_issue WHERE id = :id"
    assert scalar(engine, numbers, id=second) == scalar(engine, numbers, id=first) + 1
    assert scalar(engine, "SELECT status FROM risk_issue WHERE id = :id", id=first) == "open"
    _history(engine, user_id, first)
    _exact_grants(engine)
    command.downgrade(config, "0019")
    for name in ("risk_issue", "risk_issue_revision", "risk_issue_display_number_seq"):
        assert scalar(engine, TABLE, name=name) is None
    assert scalar(engine, VALIDATED, name="ck_activity_action") is False
    assert scalar(engine, "SELECT count(*) FROM activity WHERE action LIKE 'risk_issue.%'") == 0
    command.upgrade(config, "0021")
    _exact_grants(engine)
    assert scalar(engine, VALIDATED, name="ck_activity_action") is True


@pytest.fixture
def made(owner_engine: Engine) -> Iterator[tuple[uuid.UUID, uuid.UUID]]:
    user_id, project_id = _project(owner_engine)
    yield user_id, project_id
    execute(owner_engine, "DELETE FROM activity WHERE actor_id = :u", u=user_id)
    execute(owner_engine, "DELETE FROM risk_issue WHERE project_id = :p", p=project_id)
    execute(owner_engine, "DELETE FROM project WHERE id = :p", p=project_id)
    execute(owner_engine, 'DELETE FROM "user" WHERE id = :id', id=user_id)


# AC1 adversarial: the checks refuse an unknown kind or status, a blank title (ASCII whitespace
# too) and each text one character over its limit. The limits themselves are accepted
@pytest.mark.parametrize(
    ("columns", "check"),
    [
        ({"kind": "opportunity"}, "ck_risk_issue_kind"),
        ({"status": "resolved"}, "ck_risk_issue_status"),
        ({"title": " \t\n\r\f\x0b"}, "ck_risk_issue_title"),
        ({"title": "x" * 251}, "ck_risk_issue_title"),
        ({"description": "x" * 20001}, "ck_risk_issue_description"),
        ({"action_notes": "x" * 10001}, "ck_risk_issue_action_notes"),
    ],
    ids=["kind", "status", "blank-title", "long-title", "description", "action-notes"],
)
def test_adversarial_checks(
    owner_engine: Engine,
    made: tuple[uuid.UUID, uuid.UUID],
    columns: dict[str, object],
    check: str,
) -> None:
    user_id, project_id = made
    with pytest.raises(IntegrityError, match=check):
        _risk(owner_engine, user_id, project_id, **columns)
    limits = {"title": "x" * 250, "description": "x" * 20000, "action_notes": "x" * 10000}
    _risk(owner_engine, user_id, project_id, **limits)


# AC1 adversarial: a `risk_issue.*` history entry without its risk/issue is refused
def test_adversarial_activity_needs_risk_issue(
    owner_engine: Engine, made: tuple[uuid.UUID, uuid.UUID]
) -> None:
    user_id, _ = made
    with pytest.raises(IntegrityError, match="ck_activity_risk_issue"):
        _history(owner_engine, user_id, None)
