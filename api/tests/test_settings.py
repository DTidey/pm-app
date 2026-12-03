"""Settings from the environment -- packet 002-api-web-skeleton (AC1, AC2, AC6)."""

from __future__ import annotations

import ast
import configparser
from pathlib import Path

import pytest
from pydantic import ValidationError

from pm.config import Environment, MigrationSettings, RuntimeSettings

PM_SRC = Path(__file__).parents[1] / "src" / "pm"
ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"
URL = "postgresql+psycopg://pm_app:s3cret-pass@db.example.internal:5432/pm"
MIGRATION_URL = "postgresql+psycopg://pm_owner:owner-pass@db.example.internal:5432/pm"


def _set(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for name, value in values.items():
        monkeypatch.setenv(name, value)


# AC1: the runtime URL comes from PM_DATABASE_URL and every TLS sslmode is accepted
@pytest.mark.parametrize("sslmode", ["require", "verify-ca", "verify-full"])
def test_runtime_settings_reads_environment(monkeypatch: pytest.MonkeyPatch, sslmode: str) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}?sslmode={sslmode}")
    settings = RuntimeSettings()
    assert settings.database_url.get_secret_value() == f"{URL}?sslmode={sslmode}"
    assert settings.database_tls_disabled_for_tests is False


# AC1: start-up fails without a runtime URL. There is no default
def test_runtime_settings_requires_url() -> None:
    with pytest.raises(ValidationError, match="database_url"):
        RuntimeSettings()


# AC1: an empty URL is not a URL
def test_runtime_settings_rejects_empty_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _set(monkeypatch, PM_DATABASE_URL="")
    with pytest.raises(ValidationError, match="PM_DATABASE_URL is not a valid database URL"):
        RuntimeSettings()


# AC1: only the psycopg 3 driver is accepted
@pytest.mark.parametrize(
    "scheme", ["postgresql", "postgresql+psycopg2", "postgresql+asyncpg", "sqlite", "mysql"]
)
def test_runtime_settings_rejects_other_schemes(
    monkeypatch: pytest.MonkeyPatch, scheme: str
) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{scheme}://u:p@h/db?sslmode=require")
    with pytest.raises(ValidationError, match="postgresql\\+psycopg scheme"):
        RuntimeSettings()


# AC1: TLS is on by default. A URL without a TLS sslmode fails
@pytest.mark.parametrize("query", ["", "?sslmode=disable", "?sslmode=allow", "?sslmode=prefer"])
def test_runtime_settings_requires_tls_by_default(
    monkeypatch: pytest.MonkeyPatch, query: str
) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}{query}")
    with pytest.raises(ValidationError, match="exactly one sslmode"):
        RuntimeSettings()


# AC1 adversarial: a repeated or differently cased sslmode does not pass as TLS
@pytest.mark.parametrize(
    "query",
    ["?sslmode=require&sslmode=disable", "?sslmode=disable&sslmode=require", "?sslmode=REQUIRE"],
)
def test_adversarial_ambiguous_sslmode_rejected(
    monkeypatch: pytest.MonkeyPatch, query: str
) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}{query}")
    with pytest.raises(ValidationError, match="exactly one sslmode"):
        RuntimeSettings()


# AC1: the default environment is production
def test_environment_defaults_to_production(monkeypatch: pytest.MonkeyPatch) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}?sslmode=require")
    assert RuntimeSettings().environment is Environment.PRODUCTION


# AC1: the test-only TLS setting allows a plain connection only in the test environment
@pytest.mark.parametrize("query", ["", "?sslmode=disable"])
def test_tls_disabled_setting_works_in_test_environment(
    monkeypatch: pytest.MonkeyPatch, query: str
) -> None:
    _set(
        monkeypatch,
        PM_DATABASE_URL=f"{URL}{query}",
        PM_ENVIRONMENT="test",
        PM_DATABASE_TLS_DISABLED_FOR_TESTS="true",
    )
    assert RuntimeSettings().database_tls_disabled_for_tests is True


# AC1: production and development refuse the test-only TLS setting
@pytest.mark.parametrize("environment", [None, "production", "development"])
def test_tls_disabled_setting_refused_outside_tests(
    monkeypatch: pytest.MonkeyPatch, environment: str | None
) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}?sslmode=require")
    _set(monkeypatch, PM_DATABASE_TLS_DISABLED_FOR_TESTS="true")
    if environment is not None:
        _set(monkeypatch, PM_ENVIRONMENT=environment)
    with pytest.raises(ValidationError, match="allowed only with PM_ENVIRONMENT=test"):
        RuntimeSettings()


# AC1: an unknown environment name fails
def test_unknown_environment_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}?sslmode=require", PM_ENVIRONMENT="staging")
    with pytest.raises(ValidationError, match="environment"):
        RuntimeSettings()


# AC1 adversarial: the validation error and the settings repr never show the password
@pytest.mark.parametrize("query", ["", "?sslmode=disable"])
def test_adversarial_errors_hide_password(monkeypatch: pytest.MonkeyPatch, query: str) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}{query}")
    with pytest.raises(ValidationError) as caught:
        RuntimeSettings()
    assert "s3cret-pass" not in str(caught.value)
    assert "db.example.internal" not in str(caught.value)
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}?sslmode=require")
    assert "s3cret-pass" not in repr(RuntimeSettings())


# AC1 adversarial: the settings read no .env file, also when one is in the working directory
def test_adversarial_dotenv_file_ignored(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(f"PM_DATABASE_URL={URL}?sslmode=require\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValidationError, match="database_url"):
        RuntimeSettings()


# AC2: the runtime settings have no field for the migration URL
def test_runtime_settings_has_no_migration_field() -> None:
    assert set(RuntimeSettings.model_fields) == {
        "environment",
        "database_tls_disabled_for_tests",
        "database_url",
    }


# AC2: the runtime settings never fall back to, or carry, the migration URL
def test_runtime_ignores_migration_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _set(monkeypatch, PM_MIGRATION_DATABASE_URL=f"{MIGRATION_URL}?sslmode=require")
    with pytest.raises(ValidationError, match="database_url"):
        RuntimeSettings()
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}?sslmode=require")
    settings = RuntimeSettings()
    dumped = {key: str(value) for key, value in settings.model_dump().items()}
    assert "owner-pass" not in repr(dumped)
    assert settings.database_url.get_secret_value() == f"{URL}?sslmode=require"


# AC2: the migration settings read PM_MIGRATION_DATABASE_URL with the same TLS rule
def test_migration_settings_reads_migration_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _set(monkeypatch, PM_MIGRATION_DATABASE_URL=f"{MIGRATION_URL}?sslmode=verify-full")
    value = MigrationSettings().migration_database_url.get_secret_value()
    assert value == f"{MIGRATION_URL}?sslmode=verify-full"
    _set(monkeypatch, PM_MIGRATION_DATABASE_URL=MIGRATION_URL)
    with pytest.raises(ValidationError, match="PM_MIGRATION_DATABASE_URL must set exactly one"):
        MigrationSettings()


# AC2 adversarial: the migration settings never fall back to the runtime URL
def test_migration_settings_ignore_runtime_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _set(monkeypatch, PM_DATABASE_URL=f"{URL}?sslmode=require")
    with pytest.raises(ValidationError, match="migration_database_url"):
        MigrationSettings()


def _modules_using(names: set[str]) -> set[str]:
    found = set()
    for path in PM_SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            text = None
            if isinstance(node, ast.Name | ast.alias):
                text = node.id if isinstance(node, ast.Name) else node.name
            elif isinstance(node, ast.Attribute):
                text = node.attr
            elif isinstance(node, ast.ClassDef):
                text = node.name
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                text = node.value
            if text is not None and any(name in text for name in names):
                found.add(path.relative_to(PM_SRC).as_posix())
    return found


# AC2: only the Alembic environment uses the migration settings
def test_only_alembic_env_uses_migration_settings() -> None:
    users = _modules_using({"MigrationSettings", "migration_database_url"})
    assert users == {"config.py", "db/migrations/env.py"}


# AC2 adversarial: the scan finds a runtime module that reads the migration URL
def test_adversarial_scan_finds_new_reader(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "leak.py").write_text(
        "import os\nURL = os.environ['PM_MIGRATION_DATABASE_URL']\n", encoding="utf-8"
    )
    monkeypatch.setattr("test_settings.PM_SRC", tmp_path)
    assert _modules_using({"MIGRATION_DATABASE_URL"}) == {"leak.py"}


# AC6: alembic.ini holds no database URL. env.py reads PM_MIGRATION_DATABASE_URL instead
def test_alembic_ini_has_no_url() -> None:
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(ALEMBIC_INI, encoding="utf-8")
    assert "sqlalchemy.url" not in parser["alembic"]
    assert parser["alembic"]["script_location"] == "%(here)s/src/pm/db/migrations"
