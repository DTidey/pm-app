"""Settings from the environment -- packet 002-api-web-skeleton (AC1, AC2, AC6)."""

from __future__ import annotations

import ast
import configparser
from pathlib import Path

import pytest
from pydantic import ValidationError
from sqlalchemy.engine import make_url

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
        "comments_enabled",  # packet 077: the comments deploy step, not a database field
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


# AC2: only the Alembic environment uses the migration settings. Packet 007 adds the operator
# commands, which run as one-off steps like `migrate`, never in the API process.
def test_only_alembic_env_uses_migration_settings() -> None:
    users = _modules_using({"MigrationSettings", "migration_database_url"})
    assert users == {"config.py", "db/migrations/env.py", "operator/database.py"}


# AC2 adversarial: the scan finds a runtime module that reads the migration URL
def test_adversarial_scan_finds_new_reader(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "leak.py").write_text(
        "import os\nURL = os.environ['PM_MIGRATION_DATABASE_URL']\n", encoding="utf-8"
    )
    monkeypatch.setattr("test_settings.PM_SRC", tmp_path)
    assert _modules_using({"MIGRATION_DATABASE_URL"}) == {"leak.py"}


# Lowercase forms of the names. The search ignores case, because pydantic-settings matches
# environment names without case.
MIGRATION_NAMES = ("pm_migration_database_url", "migrationsettings")


def _text_hits(root: Path) -> set[str]:
    """Application modules whose plain text names the migration URL or MigrationSettings.

    A plain text search also finds names that the AST scan misses, for example in a comment or
    an f-string. The Alembic folder is out of scope: it is the reader.
    """
    hits = set()
    for path in root.rglob("*.py"):
        relative = path.relative_to(root).as_posix()
        if relative.startswith("db/migrations/"):
            continue
        text = path.read_text(encoding="utf-8").lower()
        if any(name in text for name in MIGRATION_NAMES):
            hits.add(relative)
    return hits


# AC2: outside the Alembic folder, only config.py (the definition) names the migration URL
# variable or MigrationSettings
def test_only_config_names_migration_url_in_app_source() -> None:
    assert _text_hits(PM_SRC) == {"config.py"}


# AC2 adversarial: mutation check. The text search finds direct reads of the variable, in any
# case and in any syntax, and skips only the Alembic folder
def test_adversarial_text_search_finds_direct_reader(tmp_path: Path) -> None:
    (tmp_path / "db" / "migrations").mkdir(parents=True)
    (tmp_path / "db" / "migrations" / "env.py").write_text(
        "from pm.config import MigrationSettings\n", encoding="utf-8"
    )
    (tmp_path / "config.py").write_text("class MigrationSettings: ...\n", encoding="utf-8")
    (tmp_path / "direct.py").write_text(
        "import os\nURL = os.environ['PM_MIGRATION_DATABASE_URL']\n", encoding="utf-8"
    )
    (tmp_path / "lower.py").write_text(
        "import os\nURL = os.getenv('pm_migration_database_url')\n", encoding="utf-8"
    )
    (tmp_path / "fstring.py").write_text(
        "name = 'URL'\nKEY = f'PM_MIGRATION_DATABASE_{name}'\n# MigrationSettings()\n",
        encoding="utf-8",
    )
    (tmp_path / "clean.py").write_text("URL = 'PM_DATABASE_URL'\n", encoding="utf-8")
    assert _text_hits(tmp_path) == {"config.py", "direct.py", "lower.py", "fstring.py"}


# AC6: alembic.ini holds no database URL. env.py reads PM_MIGRATION_DATABASE_URL instead
def test_alembic_ini_has_no_url() -> None:
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(ALEMBIC_INI, encoding="utf-8")
    assert "sqlalchemy.url" not in parser["alembic"]
    assert parser["alembic"]["script_location"] == "%(here)s/src/pm/db/migrations"


HOST = "db.example.internal"
# (case id, user info and host part, fragments that must never appear in an error)
MALFORMED_URLS = [
    ("password-at-colon", f"pm_app:abc@def:gh@{HOST}:5432", ["abc@def:gh", "def:gh", "gh@"]),
    ("password-at-bad-port", f"pm_app:pa@ss:wd@{HOST}:5432", ["pa@ss:wd", "ss:wd", "wd@"]),
    ("non-numeric-port", f"pm_app:s3cret-pass@{HOST}:5x32", ["s3cret-pass", "5x32"]),
    ("empty-port", f"pm_app:s3cret-pass@{HOST}:", ["s3cret-pass"]),
]
SETTINGS_CLASSES = [
    (RuntimeSettings, "PM_DATABASE_URL"),
    (MigrationSettings, "PM_MIGRATION_DATABASE_URL"),
]


def _assert_error_hides(error: ValidationError, fragments: list[str]) -> None:
    # errors() returns the raw input unless include_input=False. hide_input_in_errors only
    # changes str() and repr(). The application never logs errors().
    for text in (str(error), repr(error), repr(error.errors(include_input=False))):
        for fragment in [*fragments, HOST, "invalid literal"]:
            assert fragment not in text, fragment
    assert error.__cause__ is None and error.__context__ is None
    # pydantic keeps the ValueError from the validator in the error details.
    for detail in error.errors(include_input=False):
        inner = detail.get("ctx", {}).get("error")
        if isinstance(inner, BaseException):
            assert inner.__cause__ is None and inner.__context__ is None


# AC1, AC2 adversarial: a URL that the parser rejects gives one fixed message, for both classes.
# Unencoded "@" and ":" in a password make SQLAlchemy raise ValueError with URL text in it.
@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
@pytest.mark.parametrize("case,userinfo,fragments", MALFORMED_URLS, ids=lambda v: str(v)[:20])
def test_adversarial_malformed_url_hides_credentials(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
    case: str,
    userinfo: str,
    fragments: list[str],
) -> None:
    _set(monkeypatch, **{env_name: f"postgresql+psycopg://{userinfo}/pm?sslmode=require"})
    with pytest.raises(ValidationError, match=f"{env_name} is not a valid database URL") as caught:
        settings_class()
    _assert_error_hides(caught.value, fragments)


# AC1, AC2 adversarial: mutation check. Any exception from the URL parser, not only
# ArgumentError, becomes the fixed message, so its text never reaches the error.
@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
@pytest.mark.parametrize("raised", [ValueError, TypeError, KeyError, IndexError])
def test_adversarial_any_parser_error_is_replaced(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
    raised: type[Exception],
) -> None:
    def leaky_make_url(_value: str) -> None:
        raise raised("secret-fragment")

    monkeypatch.setattr("pm.config.make_url", leaky_make_url)
    _set(monkeypatch, **{env_name: f"{URL}?sslmode=require"})
    with pytest.raises(ValidationError, match=f"{env_name} is not a valid database URL") as caught:
        settings_class()
    _assert_error_hides(caught.value, ["secret-fragment", "s3cret-pass"])


GOOD = f"postgresql+psycopg://pm_app:s3cret-pass@{HOST}:5432/pm"
# Query strings that keep a valid sslmode but can lower TLS in libpq (or cannot be checked).
TLS_LOWERING_QUERIES = [
    "sslmode=require&requiressl=0",
    "requiressl=0&sslmode=require",
    "sslmode=verify-full&requiressl=1",
    "requiressl=1",
    "sslmode=require&requiressl=0&requiressl=0",
    "sslmode=require&service=pm",
    "sslmode=require&host=/tmp",
    "sslmode=require&hostaddr=10.0.0.1",
    "sslmode=require&sslnegotiation=direct",
    "sslmode=require&gssencmode=require",
    "sslmode=require&options=-c%20x%3Dy",
]
# URLs with a valid sslmode whose host makes libpq use a Unix socket, which has no TLS.
SOCKET_HOST_URLS = [
    "postgresql+psycopg://pm_app:s3cret-pass@/pm?sslmode=require",
    "postgresql+psycopg://pm_app:s3cret-pass@%2Ftmp/pm?sslmode=require",
    "postgresql+psycopg://pm_app:s3cret-pass@%2fvar%2frun/pm?sslmode=require",
]


def _sslmode_only_check(value: str) -> bool:
    """The check before review round 3: it read only the sslmode key."""
    from sqlalchemy.engine import make_url

    sslmode = make_url(value).query.get("sslmode")
    return isinstance(sslmode, str) and sslmode in {"require", "verify-ca", "verify-full"}


# AC1, AC2 adversarial: query keys that can lower TLS are refused for both classes, and the
# error does not repeat the URL
@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
@pytest.mark.parametrize("query", TLS_LOWERING_QUERIES)
def test_adversarial_tls_lowering_query_keys_refused(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
    query: str,
) -> None:
    _set(monkeypatch, **{env_name: f"{GOOD}?{query}"})
    with pytest.raises(ValidationError, match=env_name) as caught:
        settings_class()
    _assert_error_hides(caught.value, ["s3cret-pass", query])


# AC1, AC2 adversarial: an empty host or a socket path as the host is refused
@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
@pytest.mark.parametrize("url", SOCKET_HOST_URLS)
def test_adversarial_socket_host_refused(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
    url: str,
) -> None:
    _set(monkeypatch, **{env_name: url})
    with pytest.raises(ValidationError, match=f"{env_name} must name a network host") as caught:
        settings_class()
    _assert_error_hides(caught.value, ["s3cret-pass"])


# AC1, AC2: the allowed extra keys and normal host forms still pass
@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
@pytest.mark.parametrize(
    "url",
    [
        f"{GOOD}?sslmode=verify-full&sslrootcert=/etc/pm/ca.pem&application_name=pm-api",
        f"{GOOD}?sslmode=verify-ca&sslcert=/etc/pm/c.pem&sslkey=/etc/pm/c.key",
        "postgresql+psycopg://pm_app:s3cret-pass@10.0.0.5:5432/pm?sslmode=require",
        "postgresql+psycopg://pm_app:s3cret-pass@[::1]:5432/pm?sslmode=require",
    ],
)
def test_allowed_query_keys_and_hosts_pass(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
    url: str,
) -> None:
    _set(monkeypatch, **{env_name: url})
    settings_class()


# AC1 adversarial: mutation check. Every refused case passes a check that reads only sslmode,
# so these tests fail if the query-key or host rule is removed
@pytest.mark.parametrize(
    "url", [f"{GOOD}?{q}" for q in TLS_LOWERING_QUERIES if "sslmode=" in q] + SOCKET_HOST_URLS
)
def test_adversarial_sslmode_only_check_misses_case(url: str) -> None:
    assert _sslmode_only_check(url) is True


# AC1: the test-only TLS setting also lifts the query-key and host rules
def test_tls_disabled_setting_lifts_query_and_host_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    _set(
        monkeypatch,
        PM_DATABASE_URL="postgresql+psycopg://u:p@/pm?host=/tmp&sslmode=disable",
        PM_ENVIRONMENT="test",
        PM_DATABASE_TLS_DISABLED_FOR_TESTS="true",
    )
    assert RuntimeSettings().database_tls_disabled_for_tests is True


# Packet 004 AC9: SQLAlchemy 2.1 decodes % escapes in the database name, and 2.0 did not. The
# same URL then selects another database. Both settings refuse a % in the raw database name.
ESCAPED_DATABASES = ["pm%2Dapp", "pm%25app", "pm%", "%70m", "pm%2Fother"]


@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
@pytest.mark.parametrize("database", ESCAPED_DATABASES)
def test_escaped_database_name_rejected(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
    database: str,
) -> None:
    url = f"postgresql+psycopg://pm_app:s3cret-pass@{HOST}:5432/{database}?sslmode=require"
    _set(monkeypatch, **{env_name: url})
    match = f"{env_name} must not contain % in the database name"
    with pytest.raises(ValidationError, match=match) as caught:
        settings_class()
    _assert_error_hides(caught.value, ["s3cret-pass", database, url])


# Packet 004 AC9: the rule also applies with the test-only TLS setting
@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
def test_escaped_database_name_rejected_when_tls_disabled_for_tests(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
) -> None:
    _set(
        monkeypatch,
        PM_ENVIRONMENT="test",
        PM_DATABASE_TLS_DISABLED_FOR_TESTS="true",
        **{env_name: "postgresql+psycopg://u:p@localhost/pm%2Dapp"},
    )
    with pytest.raises(ValidationError, match="must not contain % in the database name"):
        settings_class()


# Packet 004 AC9: plain database names pass. A % escape in the password is still allowed,
# because the rule reads the database name only.
@pytest.mark.parametrize("settings_class,env_name", SETTINGS_CLASSES, ids=lambda v: str(v))
@pytest.mark.parametrize(
    "userinfo,database",
    [
        ("pm_app:s3cret-pass", "pm_app_dev"),
        ("pm_app:s3cret-pass", "pm-app"),
        ("pm_app:s3cret%40pass%25", "pm_app_dev"),
        ("pm_app:pass/with?marks", "pm_app_dev"),
    ],
)
def test_plain_database_name_passes(
    monkeypatch: pytest.MonkeyPatch,
    settings_class: type[RuntimeSettings] | type[MigrationSettings],
    env_name: str,
    userinfo: str,
    database: str,
) -> None:
    url = f"postgresql+psycopg://{userinfo}@{HOST}:5432/{database}?sslmode=require"
    _set(monkeypatch, **{env_name: url})
    assert settings_class()


# Packet 004 AC9 adversarial: mutation check. A check on the parsed name misses every escape,
# because SQLAlchemy 2.1 has already decoded it.
def test_adversarial_parsed_database_name_hides_escape() -> None:
    url = make_url(f"postgresql+psycopg://u:p@{HOST}/pm%2Dapp")
    assert url.database == "pm-app"
    assert "%" not in url.database
