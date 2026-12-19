"""Identity settings and the LOCAL-01 production start-up checks -- packet 007-identity-sessions.

AC2. These tests need no Docker.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

import fake_issuer
from identity_support import identity_settings
from pm.config import (
    DEVELOPMENT_CLIENT_SECRETS,
    DEVELOPMENT_ISSUERS,
    IdentitySettings,
    MigrationSettings,
    OperatorSettings,
)
from pm.main import create_app

DEX_CONFIG = Path(__file__).parents[2] / "deploy/dex/config.dev.yaml"
# Packet 015: the Dex image renders the file with gomplate. Without PM_DEV_HTTPS_PORT, the port
# expression gives its default 8443, the port of the known development issuer. Packet 066:
# without PM_DEV_PUBLIC_ORIGIN, the origin expression gives https://pm.localhost:<port>.
DEX_ORIGIN_TEMPLATE = (
    '{{ getenv "PM_DEV_PUBLIC_ORIGIN" (print "https://pm.localhost:" (getenv "PM_DEV_HTTPS_PORT"'
    ' "8443")) }}'
)
DEX_ISSUER = "https://pm.localhost:8443/dex"
DEX_SECRET = "dev-only-client-secret"
SECRET = "prod-secret-6b1e-do-not-print"
DATABASE_URL = "postgresql+psycopg://u:p@db.example.invalid:5432/pm?sslmode=require"
PRODUCTION: dict[str, Any] = {
    "environment": "production",
    "oidc_issuer": "https://example.okta.com",
    "oidc_client_id": "0oa-client",
    "oidc_client_secret": SECRET,
    "oidc_redirect_uri": "https://pm.example.org/auth/callback",
}
DEVELOPMENT: dict[str, Any] = {
    "environment": "development",
    "identity_mode": "development",
    "oidc_issuer": DEX_ISSUER,
    "oidc_client_id": "pm-app-dev",
    "oidc_client_secret": DEX_SECRET,
    "oidc_redirect_uri": "https://pm.localhost:8443/auth/callback",
}


# AC2: the variables come from the environment, with the DEC-09 limits as defaults
def test_reads_environment_with_dec09_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in PRODUCTION.items():
        monkeypatch.setenv(f"PM_{name.upper()}", value)
    settings = IdentitySettings()
    assert settings.oidc_issuer == "https://example.okta.com"
    assert settings.oidc_client_secret.get_secret_value() == SECRET
    assert (settings.session_idle_seconds, settings.session_absolute_seconds) == (1800, 28800)
    assert settings.identity_mode == "okta"
    assert settings.allowed_origin == "https://pm.example.org"


# AC2: the session limits are configuration
def test_session_limits_configurable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PM_SESSION_IDLE_SECONDS", "600")
    monkeypatch.setenv("PM_SESSION_ABSOLUTE_SECONDS", "3600")
    settings = IdentitySettings(**PRODUCTION)
    assert (settings.session_idle_seconds, settings.session_absolute_seconds) == (600, 3600)


# AC2: the development stack values pass in development identity mode, with the mkcert root
def test_development_values_accepted_in_development_mode() -> None:
    settings = IdentitySettings(**DEVELOPMENT, oidc_ca_file="/etc/pm-app/dev-ca.pem")
    assert settings.allowed_origin == "https://pm.localhost:8443"


REFUSED: list[tuple[str, dict[str, Any], str]] = [
    ("issuer-missing", {"oidc_issuer": None}, "oidc_issuer"),
    ("issuer-empty", {"oidc_issuer": ""}, "PM_OIDC_ISSUER is not configured"),
    ("client-id-empty", {"oidc_client_id": ""}, "PM_OIDC_CLIENT_ID is not configured"),
    ("secret-missing", {"oidc_client_secret": None}, "oidc_client_secret"),
    ("secret-empty", {"oidc_client_secret": ""}, "PM_OIDC_CLIENT_SECRET is not configured"),
    ("callback-missing", {"oidc_redirect_uri": None}, "oidc_redirect_uri"),
    ("callback-empty", {"oidc_redirect_uri": ""}, "PM_OIDC_REDIRECT_URI is not configured"),
    ("issuer-http", {"oidc_issuer": "http://example.okta.com"}, "https URL"),
    ("issuer-query", {"oidc_issuer": "https://example.okta.com?x=1"}, "query"),
    ("issuer-fragment", {"oidc_issuer": "https://example.okta.com#x"}, "fragment"),
    ("issuer-userinfo", {"oidc_issuer": "https://a:b@example.okta.com"}, "user information"),
    ("callback-path", {"oidc_redirect_uri": "https://pm.example.org/cb"}, "/auth/callback"),
    ("callback-http", {"oidc_redirect_uri": "http://pm.example.org/auth/callback"}, "https"),
    ("dev-mode", {"identity_mode": "development"}, "refused in production"),
    ("dev-issuer", {"oidc_issuer": DEX_ISSUER}, "development issuer"),
    ("dev-secret", {"oidc_client_secret": DEX_SECRET}, "development secret"),
    ("localhost-issuer", {"oidc_issuer": "https://idp.localhost/x"}, "development issuer"),
    ("localhost-callback", {"oidc_redirect_uri": "https://localhost/auth/callback"}, "host"),
    ("ca-file", {"oidc_ca_file": "/tmp/ca.pem"}, "PM_OIDC_CA_FILE"),
    ("idle-too-short", {"session_idle_seconds": 59}, "at least 60"),
    ("absolute-below-idle", {"session_absolute_seconds": 1799}, "at least the idle limit"),
]


# AC2: each refused production value stops the settings, and the message shows no secret
@pytest.mark.parametrize(("case", "change", "message"), REFUSED, ids=[c for c, _, _ in REFUSED])
def test_production_refuses(case: str, change: dict[str, Any], message: str) -> None:
    values = {**PRODUCTION, **change}
    values = {name: value for name, value in values.items() if value is not None}
    with pytest.raises(ValidationError, match=message) as error:
        IdentitySettings(**values)
    assert SECRET not in str(error.value)
    assert DEX_SECRET not in str(error.value)


# AC2: outside production, the Dex values still need the explicit development identity mode
@pytest.mark.parametrize("environment", ["development", "test"])
@pytest.mark.parametrize(
    "change",
    [{"oidc_issuer": DEX_ISSUER}, {"oidc_client_secret": DEX_SECRET}],
    ids=["dev-issuer", "dev-secret"],
)
def test_development_values_need_development_mode(environment: str, change: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="development"):
        IdentitySettings(**{**PRODUCTION, "environment": environment, **change})


# AC2: create_app() reads the identity settings, so a refused value stops the API at start-up
def test_create_app_refuses_development_mode_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PM_DATABASE_URL", DATABASE_URL)
    for name, value in {**DEVELOPMENT, "environment": "production"}.items():
        monkeypatch.setenv(f"PM_{name.upper()}", value)
    with pytest.raises(ValidationError, match="refused in production"):
        create_app()


# AC2: without identity settings, the API does not start
def test_create_app_refuses_missing_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PM_DATABASE_URL", DATABASE_URL)
    with pytest.raises(ValidationError, match="oidc_issuer"):
        create_app()


# AC2: the known development values are exactly the values in the Dex configuration, with the
# default port (packet 015)
def test_known_development_values_match_dex_config() -> None:
    text = DEX_CONFIG.read_text(encoding="utf-8")
    assert text.count("{{") == text.count(DEX_ORIGIN_TEMPLATE) == 2
    config = yaml.safe_load(text.replace(DEX_ORIGIN_TEMPLATE, "https://pm.localhost:8443"))
    assert DEVELOPMENT_ISSUERS == {config["issuer"]}
    assert DEVELOPMENT_CLIENT_SECRETS == {client["secret"] for client in config["staticClients"]}


# AC2: the operator settings refuse the development issuer in production
def test_operator_settings_refuse_dev_issuer_in_production() -> None:
    with pytest.raises(ValidationError, match="development issuer"):
        OperatorSettings(migration_database_url=DATABASE_URL, oidc_issuer=DEX_ISSUER)
    settings = OperatorSettings(
        migration_database_url=DATABASE_URL, oidc_issuer=DEX_ISSUER, environment="development"
    )
    assert settings.oidc_issuer == DEX_ISSUER


# AC1 (OI-12): the runtime role name goes into a GRANT, so only plain identifiers pass
@pytest.mark.parametrize("role", ["pm_runtime", "_x", "a" * 63])
def test_runtime_role_name_accepted(role: str) -> None:
    settings = MigrationSettings(migration_database_url=DATABASE_URL, runtime_database_role=role)
    assert settings.runtime_database_role == role


# Round 5 (David, PM-21 A): a GRANT to a reserved role name reaches other roles. PUBLIC reaches
# every role, so the reserved names and the reserved `pg_` prefix are refused too
@pytest.mark.parametrize(
    "role",
    [
        "PM",
        "pm runtime",
        "pm;drop",
        'pm"x',
        "1pm",
        "a" * 64,
        "pm-runtime",
        "public",
        "none",
        "current_role",
        "current_user",
        "session_user",
        "pg_monitor",
    ],
)
def test_adversarial_runtime_role_name_refused(role: str) -> None:
    with pytest.raises(ValidationError, match="PM_RUNTIME_DATABASE_ROLE"):
        MigrationSettings(migration_database_url=DATABASE_URL, runtime_database_role=role)


# AC2: the test helper uses the test environment and the fake issuer
def test_identity_settings_helper() -> None:
    settings = identity_settings()
    assert settings.environment == "test"
    assert settings.allowed_origin == fake_issuer.ORIGIN


# AC26 (finding 7): Compose forwards an unset variable as an empty value. Empty means "not set".
def test_empty_optional_values_mean_not_set() -> None:
    migration = MigrationSettings(migration_database_url=DATABASE_URL, runtime_database_role="")
    assert migration.runtime_database_role is None
    identity = IdentitySettings(**PRODUCTION, oidc_ca_file="")
    assert identity.oidc_ca_file is None
    operator = OperatorSettings(
        migration_database_url=DATABASE_URL,
        oidc_issuer="https://example.okta.com",
        operator_account="",
    )
    assert operator.operator_account is None


# AC26: the same empty values from the environment
def test_empty_optional_values_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", "")
    assert MigrationSettings().runtime_database_role is None
