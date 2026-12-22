"""Alembic revision 0012: field definitions -- packet 084 AC1.

Spec 065 section i, the `0013` row (I3-11). The revision number follows the merge order (the
`0005` rule): main ends at 0011, so this migration is 0012. It adds the table `field_definition`
with its checks and the index on (`tier`, `record_type`, `project_id`, `state`, `display_order`),
`task.custom_values` with its GIN index, `project.card_field_keys` and the activity actions
`task.custom_values_changed` and `task.custom_values_removed`. The runtime role gets exactly
SELECT, INSERT and UPDATE on `field_definition`, and SELECT on `admin_audit`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_access_migration import _granted, _project, _user
from test_task_detail_migration import _event, _operational_task

INSERT = (
    "INSERT INTO field_definition (id, key, tier, record_type, project_id, label, help_text,"
    " type, settings, display_order, created_by, updated_by) VALUES (:id, :key, :tier, :rt,"
    " :project, :label, :help, :type, CAST(:settings AS jsonb), 0, :u, :u)"
)
COLUMN = (
    "SELECT data_type, is_nullable, column_default FROM information_schema.columns"
    " WHERE table_name = :t AND column_name = :c"
)


def _field(engine: Engine, user: uuid.UUID, **overrides: Any) -> uuid.UUID:
    field_id = uuid.uuid7()
    values: dict[str, Any] = {
        "id": field_id,
        "key": "f_7k2m9q",
        "tier": "organisation",
        "rt": "task",
        "project": None,
        "label": "Priority",
        "help": None,
        "type": "text",
        "settings": "{}",
        "u": user,
    }
    execute(engine, INSERT, **{**values, **overrides})
    return field_id


def _shape(engine: Engine, table: str, column: str) -> tuple[str, str, str] | None:
    with engine.connect() as connection:
        row = connection.exec_driver_sql(
            COLUMN.replace(":t", f"'{table}'").replace(":c", f"'{column}'")
        ).one_or_none()
    return None if row is None else (row[0], row[1], row[2])


# AC1: a valid organisation field and a valid project custom field on tasks are stored with the
# defaults: active, revision 1, every flag off
def test_defaults(clean_identity: Engine) -> None:
    user = _user(clean_identity)
    project = _project(clean_identity, user)
    _field(clean_identity, user)
    _field(clean_identity, user, key="f_x81bc4", tier="project", project=project)
    sql = (
        "SELECT json_agg(json_build_array(state, revision, required_on_create, show_on_cards,"
        " contributors_only, show_in_summary) ORDER BY key) FROM field_definition"
    )
    assert scalar(clean_identity, sql) == [["active", 1, False, False, False, False]] * 2


# AC1 (ARCHITECTURE.md 5.2, CF-02, CF-04, DEC-52.13): each check refuses its case
@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"tier": "project"}, "ck_field_definition_project"),
        ({"tier": "organisation", "project": "own"}, "ck_field_definition_project"),
        ({"tier": "project", "project": "own", "rt": "project"}, "ck_field_definition_project"),
        # An unknown tier fails the project check too. PostgreSQL names either one.
        ({"tier": "team"}, "ck_field_definition_(tier|project)"),
        ({"rt": "comment"}, "ck_field_definition_record_type"),
        ({"type": "formula"}, "ck_field_definition_type"),
        ({"key": "f_7K2M9Q"}, "ck_field_definition_key"),
        ({"key": "f_7k2m9"}, "ck_field_definition_key"),
        ({"key": "f_7k2m9i"}, "ck_field_definition_key"),
        ({"label": "  "}, "ck_field_definition_label"),
        ({"label": "x" * 101}, "ck_field_definition_label"),
        ({"help": "x" * 501}, "ck_field_definition_help_text"),
        ({"settings": "[]"}, "ck_field_definition_settings"),
    ],
    ids=[
        "project-tier-without-project",
        "organisation-with-project",
        "project-field-on-project-record",
        "tier",
        "record-type",
        "type",
        "key-upper-case",
        "key-short",
        "key-letter-i",
        "blank-label",
        "long-label",
        "long-help-text",
        "settings-array",
    ],
)
def test_checks(clean_identity: Engine, overrides: dict[str, Any], constraint: str) -> None:
    user = _user(clean_identity)
    if overrides.get("project") == "own":
        overrides = {**overrides, "project": _project(clean_identity, user)}
    with pytest.raises(IntegrityError, match=constraint):
        _field(clean_identity, user, **overrides)


# AC1 (CF-04, CF-14): the key is unique across both tiers
def test_key_unique_across_tiers(clean_identity: Engine) -> None:
    user = _user(clean_identity)
    project = _project(clean_identity, user)
    _field(clean_identity, user)
    with pytest.raises(IntegrityError, match="uq_field_definition_key"):
        _field(clean_identity, user, tier="project", project=project)


# AC1: the limits of the label and the help text are allowed exactly
def test_label_and_help_text_at_limit(clean_identity: Engine) -> None:
    user = _user(clean_identity)
    _field(clean_identity, user, label="x" * 100, help="y" * 500)
    assert scalar(clean_identity, "SELECT char_length(help_text) FROM field_definition") == 500


# AC1: the new columns, with their defaults. An existing task and project get the empty value
def test_new_columns(clean_identity: Engine) -> None:
    assert _shape(clean_identity, "task", "custom_values") == ("jsonb", "NO", "'{}'::jsonb")
    assert _shape(clean_identity, "project", "card_field_keys") == ("ARRAY", "NO", "'{}'::text[]")
    user, task = _operational_task(clean_identity)
    project = _project(clean_identity, user)
    sql = "SELECT custom_values FROM task WHERE id = :id"
    assert scalar(clean_identity, sql, id=task) == {}
    assert (
        scalar(clean_identity, "SELECT card_field_keys FROM project WHERE id = :id", id=project)
        == []
    )


# AC1 (spec 065 section i): the definition set index and the GIN index with jsonb_path_ops
def test_indexes(clean_identity: Engine) -> None:
    sql = "SELECT indexdef FROM pg_indexes WHERE indexname = :name"
    found = scalar(clean_identity, sql, name="ix_field_definition_set")
    assert found.endswith("(tier, record_type, project_id, state, display_order)")
    gin = scalar(clean_identity, sql, name="ix_task_custom_values")
    assert "USING gin (custom_values jsonb_path_ops)" in gin


# AC1: the activity check allows the two new actions and still refuses an unknown one
def test_activity_actions(clean_identity: Engine) -> None:
    creator, task = _operational_task(clean_identity)
    _event(clean_identity, creator, task, "task.custom_values_changed")
    _event(clean_identity, creator, task, "task.custom_values_removed")
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _event(clean_identity, creator, task, "task.custom_values_deleted")


# AC1 (spec 065 section i): the exact runtime privileges. SELECT, INSERT and UPDATE on
# `field_definition` (CF-09: no DELETE), SELECT and INSERT on `admin_audit`. The grants on `task`
# and `project` do not change
def test_runtime_role_privileges(clean_identity: Engine) -> None:
    assert _granted(clean_identity, "field_definition") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(clean_identity, "admin_audit") == {"SELECT", "INSERT"}
    assert _granted(clean_identity, "task") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(clean_identity, "project") == {"SELECT", "INSERT", "UPDATE"}


# AC1 adversarial: the runtime role reads the audit but cannot change or delete an audit row,
# cannot delete a definition and cannot change the table
def test_runtime_role_limits(clean_identity: Engine, identity_urls: tuple[str, str]) -> None:
    user = _user(clean_identity)
    field_id = _field(clean_identity, user)
    runtime = create_engine(identity_urls[1])
    try:
        assert scalar(runtime, "SELECT count(*) FROM admin_audit") == 0
        execute(runtime, "UPDATE field_definition SET label = 'X' WHERE id = :id", id=field_id)
        for statement, message in (
            ("DELETE FROM field_definition", "permission denied"),
            ("UPDATE admin_audit SET action = 'x'", "permission denied"),
            ("DELETE FROM admin_audit", "permission denied"),
            ("ALTER TABLE field_definition DROP COLUMN label", "must be owner"),
        ):
            with pytest.raises(DBAPIError, match=message):
                execute(runtime, statement)
    finally:
        runtime.dispose()
    assert scalar(clean_identity, "SELECT label FROM field_definition") == "X"


# AC1: 0012 is on 0011. Packet 087: the head is 0013 on 0012 (test_assignee_replaced_migration)
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0012")
    assert revision is not None
    assert revision.down_revision == "0011"


# AC1: a downgrade to 0011 drops the definitions and the columns, revokes the audit read, keeps
# the activity rows of the new actions (NOT VALID) and refuses new ones. An upgrade restores all
def test_upgrade_and_downgrade(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_field_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_field_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "0011")
    engine = create_engine(url)
    try:
        creator, task = _operational_task(engine)
        assert _granted(engine, "admin_audit") == {"INSERT"}
        command.upgrade(config, "head")
        _field(engine, creator)
        _event(engine, creator, task, "task.custom_values_changed")
        command.downgrade(config, "0011")
        assert scalar(engine, "SELECT to_regclass('field_definition') IS NULL") is True
        assert _shape(engine, "task", "custom_values") is None
        assert _shape(engine, "project", "card_field_keys") is None
        assert _granted(engine, "admin_audit") == {"INSERT"}
        assert scalar(engine, "SELECT count(*) FROM activity") == 1
        with pytest.raises(IntegrityError, match="ck_activity_action"):
            _event(engine, creator, task, "task.custom_values_changed")
        command.upgrade(config, "head")
        assert _granted(engine, "field_definition") == {"SELECT", "INSERT", "UPDATE"}
        assert _granted(engine, "admin_audit") == {"SELECT", "INSERT"}
        assert _shape(engine, "task", "custom_values") == ("jsonb", "NO", "'{}'::jsonb")
        _event(engine, creator, task, "task.custom_values_removed")
        assert scalar(engine, "SELECT count(*) FROM activity") == 2
    finally:
        engine.dispose()
