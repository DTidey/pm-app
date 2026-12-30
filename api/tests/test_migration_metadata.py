"""The migration environment sees every table -- packet 008 AC1 (review round 2).

A fresh Alembic process must hold the identity tables and the access tables in
`target_metadata`. Otherwise `alembic revision --autogenerate` proposes to drop tables.
"""

from __future__ import annotations

import importlib
import json
import os
import pkgutil
import subprocess  # nosec B404: runs this interpreter with a fixed script
import sys
import textwrap

from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine

import pm
from conftest import ALEMBIC_INI
from pm.db.tables import TABLE_MODULES, include_name, metadata

EXPECTED_TABLES = {
    # Packet 007: identity and sessions (revision 0002).
    "user",
    "session",
    "login_request",
    "admin_audit",
    # Packet 008: the access model (revision 0003).
    "team",
    "team_membership",
    "project",
    "project_access_grant",
    "disclosure_revision",
    # Packet 012: the demo slice (revision 0004).
    "task",
    "activity",
    # Packet 019: assignees and notification records (revision 0006).
    "task_assignment",
    "notification",
    # Packet 026: the live outbox (revision 0007).
    "outbox",
    # Packet 077: the task comments (revision 0011).
    "task_comment",
    # Packet 084: the field definitions (revision 0012).
    "field_definition",
    # Packet 104: the relay tables of the jobs consumer (revision 0014). The Procrastinate tables
    # are not in the metadata (`include_name`).
    "outbox_relay_progress",
    "outbox_job_effect",
    # Packet 110: the CF-10 change requests (revision 0015).
    "field_change",
    # Packet 155: the progress updates and their revisions (revision 0018).
    "progress_update",
    "progress_update_revision",
    # Packet 159: the risks/issues and their revisions (revision 0021).
    "risk_issue",
    "risk_issue_revision",
}

# Alembic runs env.py offline (`upgrade --sql`), so no database is needed. A spy records the
# target_metadata that env.py passes to context.configure().
_ENV_SCRIPT = textwrap.dedent(
    """
    import io, json, sys
    from alembic import command
    from alembic.config import Config
    from alembic.runtime.environment import EnvironmentContext

    seen = []
    original = EnvironmentContext.configure

    def spy(self, *args, **kwargs):
        seen.append(kwargs.get("target_metadata"))
        return original(self, *args, **kwargs)

    EnvironmentContext.configure = spy
    command.upgrade(Config(sys.argv[1], output_buffer=io.StringIO()), "head", sql=True)
    (metadata,) = seen
    print(json.dumps(sorted(metadata.tables)))
    """
)

# Import only the registry, then list every `pm.**.models` module that is not loaded.
_WALK_SCRIPT = textwrap.dedent(
    """
    import json, pkgutil, sys
    import pm, pm.db.tables
    names = [m.name for m in pkgutil.walk_packages(pm.__path__, "pm.")]
    models = [n for n in names if n.rsplit(".", 1)[-1] == "models"]
    print(json.dumps({"models": models, "missing": [n for n in models if n not in sys.modules]}))
    """
)


def _python(script: str, *args: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(  # nosec B603: this interpreter, fixed script, no shell
        [sys.executable, "-c", script, *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


def _model_modules() -> list[str]:
    names = [module.name for module in pkgutil.walk_packages(pm.__path__, "pm.")]
    return sorted(name for name in names if name.rsplit(".", 1)[-1] == "models")


# AC1 (review round 2): a fresh Alembic process loads env.py with the exact set of tables
def test_env_metadata_in_fresh_process() -> None:
    env = {key: value for key, value in os.environ.items() if not key.startswith("PM_")}
    env["PM_MIGRATION_DATABASE_URL"] = "postgresql+psycopg://u:p@127.0.0.1:1/pm?sslmode=require"
    tables = json.loads(_python(_ENV_SCRIPT, str(ALEMBIC_INI), env=env))
    assert set(tables) == EXPECTED_TABLES


# AC1 (review round 2): importing the registry loads every `pm.**.models` module, so a new table
# module that the registry misses fails here
def test_registry_imports_every_model_module() -> None:
    walk = json.loads(_python(_WALK_SCRIPT))
    assert walk["missing"] == []
    assert sorted(walk["models"]) == sorted(TABLE_MODULES) == _model_modules()


# AC1 (review round 2): every table on the shared metadata is in the exact set
def test_every_model_table_is_expected() -> None:
    for name in _model_modules():
        importlib.import_module(name)
    assert set(metadata.tables) == EXPECTED_TABLES


# AC1 (review round 2): after `upgrade head`, autogenerate finds no difference between the
# database and the metadata, so the next revision starts clean. Packet 104: with the `include_name`
# hook of env.py, which leaves out the Procrastinate tables.
def test_autogenerate_finds_no_difference(owner_engine: Engine) -> None:
    with owner_engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"include_name": include_name})
        assert compare_metadata(context, metadata) == []


# Packet 104 AC2 adversarial: without the hook, autogenerate proposes to drop exactly the four
# Procrastinate tables and their indexes, so the hook hides nothing else
def test_adversarial_hook_hides_only_procrastinate_tables(owner_engine: Engine) -> None:
    with owner_engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), metadata)
    dropped = sorted(diff[1].name for diff in differences if diff[0] == "remove_table")
    assert dropped == [
        "procrastinate_events",
        "procrastinate_jobs",
        "procrastinate_periodic_defers",
        "procrastinate_workers",
    ]
    indexes = {diff[1].table.name for diff in differences if diff[0] == "remove_index"}
    assert indexes <= set(dropped)
    assert {diff[0] for diff in differences} == {"remove_table", "remove_index"}
