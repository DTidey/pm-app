"""Alembic revision 0023: custom values on projects and risks/issues -- packet 168 AC1.

Spec 147 section i, the `0023` row: `project.custom_values` and `risk_issue.custom_values` (JSONB,
not null, default `{}`) with the GIN indexes `ix_project_custom_values` and
`ix_risk_issue_custom_values`. `ck_activity_action` adds `project.custom_values_changed` and
`risk_issue.custom_values_changed`. The downgrade restores the older check as NOT VALID, so it
deletes no history (the pattern of revisions 0006, 0013, 0015 and 0016). No grant changes.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from pm.modules.activity.enums import ActivityAction
from test_access_migration import _granted
from test_project_archive_migration import _entry, _project
from test_project_edit_migration import CHECK, VALIDATED, _migration

NEW = {"project.custom_values_changed", "risk_issue.custom_values_changed"}
TABLES = ("project", "risk_issue")
COLUMN = (
    "SELECT data_type || ' ' || is_nullable || ' ' || coalesce(column_default, '')"
    " FROM information_schema.columns WHERE table_name = :table AND column_name = 'custom_values'"
)
INDEX = "SELECT indexdef FROM pg_indexes WHERE indexname = :name"


# AC1: one head, and 0023 is on 0022, the head of main before this packet
def test_down_revision() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    revision = script.get_revision("0023")
    assert revision is not None and revision.down_revision == "0022"
    assert script.get_heads() == ["0023"]


# AC1: the new list is exactly the enum, from which the model derives the check. The old list is
# the new list of 0022, so every action on main stays
def test_lists_match_the_enums() -> None:
    migration = _migration("0023_record_custom_values")
    assert sorted(migration.NEW_ACTIONS) == sorted(action.value for action in ActivityAction)
    assert migration.OLD_ACTIONS == _migration("0022_project_archive").NEW_ACTIONS
    assert set(migration.NEW_ACTIONS) - set(migration.OLD_ACTIONS) == NEW


# AC1: the head database has both columns and both GIN indexes, and allows the actions. The
# runtime privileges of the changed tables stay exact
def test_head_columns_indexes_and_privileges(owner_engine: Engine) -> None:
    for table in TABLES:
        assert scalar(owner_engine, COLUMN, table=table) == "jsonb NO '{}'::jsonb"
        index = scalar(owner_engine, INDEX, name=f"ix_{table}_custom_values")
        assert "USING gin (custom_values jsonb_path_ops)" in index
        assert _granted(owner_engine, table) == {"SELECT", "INSERT", "UPDATE"}
    actions = scalar(owner_engine, CHECK, name="ck_activity_action")
    assert all(f"'{action}'" in actions for action in NEW)
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0022, migrated with the runtime role grants."""
    name = f"pm_record_values_{uuid.uuid4().hex[:12]}"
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
    command.upgrade(config, "0022")
    engine = create_engine(url)
    yield config, engine
    engine.dispose()


# AC1: 0022 refuses the new action. The upgrade adds the columns with `{}` on the existing project,
# and accepts the actions. The downgrade keeps the history rows (NOT VALID) and refuses new ones.
# The upgrade runs again
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    user_id, project_id = _project(engine)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.custom_values_changed")
    command.upgrade(config, "0023")
    assert scalar(engine, "SELECT custom_values::text FROM project") == "{}"
    _entry(engine, user_id, project_id, "project.custom_values_changed")
    command.downgrade(config, "0022")
    assert scalar(engine, "SELECT count(*) FROM activity") == 1
    assert scalar(engine, VALIDATED, name="ck_activity_action") is False
    for table in TABLES:
        assert scalar(engine, COLUMN, table=table) is None
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.custom_values_changed")
    command.upgrade(config, "0023")
    for table in TABLES:
        assert _granted(engine, table) == {"SELECT", "INSERT", "UPDATE"}


# AC1 adversarial: the column refuses null, and the runtime role still cannot delete a project,
# a risk/issue or a history entry
@pytest.mark.parametrize(
    "statement",
    ["DELETE FROM project", "DELETE FROM risk_issue", "DELETE FROM activity"],
    ids=["delete-project", "delete-risk-issue", "delete-activity"],
)
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


def test_adversarial_null_values_refused(owner_engine: Engine) -> None:
    _user_id, project_id = _project(owner_engine)
    with pytest.raises(IntegrityError, match="custom_values"):
        execute(
            owner_engine, "UPDATE project SET custom_values = NULL WHERE id = :id", id=project_id
        )
