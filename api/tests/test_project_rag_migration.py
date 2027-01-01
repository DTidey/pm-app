"""Alembic revision 0017: the RAG columns and the RAG history action -- packet 154 AC1.

Spec 147 section i, the `0017` row: `project.rag`, `rag_reason`, `rag_set_at` and `rag_set_by`
with `ck_project_rag`, `ck_project_rag_reason` (nonblank, at most 500) and `ck_project_rag_entry`
(all or none). `ck_activity_action` adds `project.rag_changed`. No grant: the runtime privileges
on `project` and `activity` stay exact.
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

COLUMNS = (
    "SELECT string_agg(column_name || ':' || data_type, ',' ORDER BY column_name)"
    " FROM information_schema.columns WHERE table_name = 'project' AND column_name LIKE 'rag%'"
)
RAG_COLUMNS = "rag:text,rag_reason:text,rag_set_at:timestamp with time zone,rag_set_by:uuid"


# AC1: no grant. The runtime role keeps exactly its privileges on `project` and `activity`
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "project") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}


# AC1: one head, and 0017 is on 0016. Packet 155: 0018 is on 0017. Packet 157: 0019 is on
# 0018. Packet 159: 0021 is on 0019. Packet 158: 0020 is on 0021 and is the head
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0017")
    assert revision is not None and revision.down_revision == "0016"


# AC1: the action list is exactly the enum, from which the model derives the check. The old list
# is the list of revision 0016. Packets 157, 159 and 158: revisions 0019, 0021 and 0020 add the
# task archive, risk/issue and project actions, so the actions are those of 0019 before it
def test_lists_match_the_enum() -> None:
    migration = _migration("0017_project_rag")
    assert migration.NEW_ACTIONS == _migration("0019_task_archive").OLD_ACTIONS
    newer = {
        "task.archived",
        "task.restored",
        "project.grant_added",
        "project.grant_removed",
        "project.visibility_changed",
        "project.owner_changed",
        "project.archived",  # packet 166, revision 0022
        "project.restored",
        "project.custom_values_changed",  # packet 168, revision 0023
        "risk_issue.custom_values_changed",
    }
    # Packet 159: revision 0021 adds the `risk_issue.*` actions.
    newer |= {action.value for action in ActivityAction if action.value.startswith("risk_issue.")}
    assert sorted(migration.NEW_ACTIONS) == sorted(set(ActivityAction) - newer)
    assert migration.OLD_ACTIONS == _migration("0016_project_edit").NEW_ACTIONS
    assert set(migration.NEW_ACTIONS) - set(migration.OLD_ACTIONS) == {"project.rag_changed"}


# AC1: the head database has the four columns and the three checks
def test_columns_and_checks(owner_engine: Engine) -> None:
    assert scalar(owner_engine, COLUMNS) == RAG_COLUMNS
    assert "'amber'" in scalar(owner_engine, CHECK, name="ck_project_rag")
    assert "500" in scalar(owner_engine, CHECK, name="ck_project_rag_reason")
    assert "num_nonnulls" in scalar(owner_engine, CHECK, name="ck_project_rag_entry")
    assert "project.rag_changed" in scalar(owner_engine, CHECK, name="ck_activity_action")


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0016, migrated with the runtime role grants."""
    name = f"pm_project_rag_{uuid.uuid4().hex[:12]}"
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
    command.upgrade(config, "0016")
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


def _entry(engine: Engine, user_id: uuid.UUID, project_id: uuid.UUID) -> None:
    execute(
        engine,
        "INSERT INTO activity (id, actor_id, action, audience, project_id, details)"
        " VALUES (gen_random_uuid(), :user, 'project.rag_changed',"
        " 'project_owner_and_administrators', :project, '{\"rating\": \"red\"}')",
        user=user_id,
        project=project_id,
    )


def _rate(engine: Engine, project_id: uuid.UUID, user_id: uuid.UUID, rag: str | None) -> None:
    execute(
        engine,
        "UPDATE project SET rag = :rag, rag_reason = 'R', rag_set_at = now(), rag_set_by = :u"
        " WHERE id = :p",
        rag=rag,
        u=user_id,
        p=project_id,
    )


# AC1: 0016 refuses the new action. After the upgrade a project has no rating (Not rated, the
# default of DEC-62.11) and the action is accepted. The downgrade keeps the history rows (NOT VALID
# check), drops the columns and their checks, and the upgrade runs again with the same privileges
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    user_id, project_id = _project(engine)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id)
    command.upgrade(config, "0017")
    assert scalar(engine, "SELECT rag IS NULL AND rag_reason IS NULL FROM project") is True
    _entry(engine, user_id, project_id)
    _rate(engine, project_id, user_id, "amber")
    command.downgrade(config, "0016")
    assert scalar(engine, "SELECT count(*) FROM activity") == 1
    assert scalar(engine, VALIDATED, name="ck_activity_action") is False
    assert scalar(engine, COLUMNS) is None
    for name in ("ck_project_rag", "ck_project_rag_reason", "ck_project_rag_entry"):
        assert scalar(engine, CHECK, name=name) is None
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id)
    command.upgrade(config, "0017")
    assert _granted(engine, "project") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(engine, "activity") == {"SELECT", "INSERT"}


# AC1 adversarial: the checks refuse a colour that is not a RAG value, a blank reason, a reason of
# 501 characters and a partial entry. Not rated with a reason, a time and a person is accepted
@pytest.mark.parametrize(
    ("assignment", "constraint"),
    [
        ("rag = 'blue', rag_reason = 'R', rag_set_at = now(), rag_set_by = :u", "ck_project_rag"),
        ("rag = 'red', rag_reason = '  ', rag_set_at = now(), rag_set_by = :u", "reason"),
        (
            "rag = 'red', rag_reason = repeat('x', 501), rag_set_at = now(), rag_set_by = :u",
            "ck_project_rag_reason",
        ),
        ("rag = 'red', rag_reason = 'R'", "ck_project_rag_entry"),
        ("rag_set_by = :u", "ck_project_rag_entry"),
    ],
)
def test_adversarial_checks(owner_engine: Engine, assignment: str, constraint: str) -> None:
    user_id, project_id = _project(owner_engine)
    try:
        with pytest.raises(IntegrityError, match=constraint):
            execute(
                owner_engine,
                f"UPDATE project SET {assignment} WHERE id = :p",
                u=user_id,
                p=project_id,
            )
        _rate(owner_engine, project_id, user_id, None)
        assert scalar(owner_engine, "SELECT rag_reason FROM project WHERE id = :p", p=project_id)
    finally:
        execute(owner_engine, "DELETE FROM project WHERE id = :p", p=project_id)
        execute(owner_engine, 'DELETE FROM "user" WHERE id = :u', u=user_id)
