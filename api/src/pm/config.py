"""Settings from environment variables only (ARCHITECTURE.md section 12.3).

The runtime role and the migration (owner) role have separate settings classes (OI-12).
The API loads `RuntimeSettings` and `IdentitySettings`. Only the Alembic environment and the
operator commands (`pm.operator`) load `MigrationSettings` and `OperatorSettings`.
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Self
from urllib.parse import SplitResult, urlsplit

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url

DRIVER = "postgresql+psycopg"
TLS_SSLMODES = frozenset({"require", "verify-ca", "verify-full"})
# An allowlist, not a denylist: other libpq keys can lower TLS, for example requiressl (maps to
# sslmode, last key wins), service (loads pg_service.conf), host and hostaddr (Unix socket).
ALLOWED_QUERY_KEYS = frozenset({"sslmode", "sslrootcert", "sslcert", "sslkey", "application_name"})
# A host name, IPv4 or IPv6 address. Rejects an empty host and socket paths, because libpq uses
# no TLS on a Unix socket.
NETWORK_HOST = re.compile(r"[A-Za-z0-9.:-]+")


class Environment(StrEnum):
    PRODUCTION = "production"
    DEVELOPMENT = "development"
    TEST = "test"


def check_database_url(name: str, value: str, *, tls_required: bool) -> None:
    """Raise ValueError when the URL is not a psycopg URL with a TLS sslmode.

    The messages name the variable but never repeat the URL, because it holds a password.
    """
    url: URL | None
    try:
        url = make_url(value)
        raw_database = _raw_database(value)
    # Any parser error, not only ArgumentError: SQLAlchemy raises ValueError for a bad port, and
    # its text holds URL fragments (for example the end of a password with "@" and ":").
    except Exception:  # noqa: BLE001
        url = None
    # Raise outside the except block, so the new error has no __context__ with the URL text.
    if url is None:
        raise ValueError(f"{name} is not a valid database URL")
    if url.drivername != DRIVER:
        raise ValueError(f"{name} must use the {DRIVER} scheme")
    # SQLAlchemy 2.1 decodes % escapes in the database name and 2.0 did not, so the same URL
    # selects another database on each line. Refuse the escapes instead of guessing.
    if raw_database is not None and "%" in raw_database:
        raise ValueError(f"{name} must not contain % in the database name")
    if tls_required:
        _check_tls(name, url)


def _raw_database(value: str) -> str | None:
    """The database name as written in the URL, before SQLAlchemy decodes % escapes.

    Escaping every % as %25 first makes the decoding give back the written text. "%25" holds no
    URL delimiter, so SQLAlchemy splits the URL at the same places.
    """
    return make_url(value.replace("%", "%25")).database


def _check_tls(name: str, url: URL) -> None:
    if not url.host or not NETWORK_HOST.fullmatch(url.host):
        raise ValueError(f"{name} must name a network host, not a Unix socket")
    if not url.query.keys() <= ALLOWED_QUERY_KEYS:
        allowed = ", ".join(sorted(ALLOWED_QUERY_KEYS))
        raise ValueError(f"{name} accepts only these query keys: {allowed}")
    # A repeated query key gives a tuple. Reject it: libpq uses only one of the values.
    sslmode = url.query.get("sslmode")
    if not isinstance(sslmode, str) or sslmode not in TLS_SSLMODES:
        allowed = ", ".join(sorted(TLS_SSLMODES))
        raise ValueError(f"{name} must set exactly one sslmode: {allowed}")


class _DatabaseSettings(BaseSettings):
    # No env_file: values come from the process environment only. The URLs share the PM_
    # prefix, so other PM_ variables are ignored, not rejected.
    model_config = SettingsConfigDict(
        env_prefix="PM_", extra="ignore", frozen=True, hide_input_in_errors=True
    )

    environment: Environment = Environment.PRODUCTION
    database_tls_disabled_for_tests: bool = False

    @property
    def tls_required(self) -> bool:
        return not self.database_tls_disabled_for_tests

    def _check_url(self, name: str, url: SecretStr) -> None:
        if self.database_tls_disabled_for_tests and self.environment is not Environment.TEST:
            raise ValueError(
                "PM_DATABASE_TLS_DISABLED_FOR_TESTS is allowed only with PM_ENVIRONMENT=test"
            )
        check_database_url(
            name, url.get_secret_value(), tls_required=not self.database_tls_disabled_for_tests
        )


class RuntimeSettings(_DatabaseSettings):
    """Settings for the API process. Connects as the least-privilege runtime role."""

    database_url: SecretStr
    # Packet 077 (spec 065 section b, deploy order): false is deploy step 1. The comment routes
    # are off and the project-link preview token is checked only when sent. True is step 2: the
    # comment routes are on and every project-link save must send the token.
    comments_enabled: bool = False

    @model_validator(mode="after")
    def _validate(self) -> Self:
        self._check_url("PM_DATABASE_URL", self.database_url)
        return self


class MigrationSettings(_DatabaseSettings):
    """Settings for Alembic and the operator commands. Connects as the migration (owner) role."""

    migration_database_url: SecretStr
    # OI-12: the role that gets the table privileges of the API. None: grant by hand.
    runtime_database_role: str | None = None

    # Compose forwards an unset variable as an empty string. Empty means "not set".
    _role_empty_as_none = field_validator("runtime_database_role", mode="before")(
        lambda value: _empty_as_none(value)
    )

    @model_validator(mode="after")
    def _validate(self) -> Self:
        self._check_url("PM_MIGRATION_DATABASE_URL", self.migration_database_url)
        role = self.runtime_database_role
        if role is not None and not runtime_role_allowed(role):
            raise ValueError(
                "PM_RUNTIME_DATABASE_ROLE must match [a-z_][a-z0-9_]{0,62} and must not be"
                " a reserved role name"
            )
        return self


def _empty_as_none(value: object) -> object:
    return None if value == "" else value


# A plain PostgreSQL identifier that needs no quoting. It goes into a GRANT statement.
ROLE_NAME = re.compile(r"[a-z_][a-z0-9_]{0,62}")
# PostgreSQL reserves these role names and the `pg_` prefix. A GRANT to PUBLIC reaches every
# role (packet 026 round 5, David, PM-21 A).
RESERVED_ROLE_NAMES = frozenset({"public", "none", "current_role", "current_user", "session_user"})


def runtime_role_allowed(role: str) -> bool:
    """A plain identifier that is not a reserved role name and has no `pg_` prefix."""
    return (
        ROLE_NAME.fullmatch(role) is not None
        and role not in RESERVED_ROLE_NAMES
        and not role.startswith("pg_")
    )


# Known development values (LOCAL-01): the Dex values in deploy/dex/config.dev.yaml. A test keeps
# these lists equal to that file.
DEVELOPMENT_ISSUERS = frozenset({"https://pm.localhost:8443/dex"})
DEVELOPMENT_CLIENT_SECRETS = frozenset({"dev-only-client-secret"})
CALLBACK_PATH = "/auth/callback"
DEX_PATH = "/dex"
MIN_IDLE_SECONDS = 60
PUBLIC_ORIGIN_NAME = "PM_DEV_PUBLIC_ORIGIN"
# DEC-51 round 5: the DNS limit for a whole host name (RFC 1035, without the final dot).
MAX_HOST_LENGTH = 253
# DEC-51: a lower-case DNS name with at least two labels. The last label starts with a letter,
# so an IPv4 address does not match. The proxy start-up check uses the same label rules.
PUBLIC_HOST = re.compile(
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?"
)


class IdentityMode(StrEnum):
    OKTA = "okta"
    DEVELOPMENT = "development"


def _is_local_host(host: str) -> bool:
    host = host.lower().rstrip(".")
    return host == "localhost" or host.endswith(".localhost")


def check_https_url(name: str, value: str, *, allow_query: bool = False) -> SplitResult:
    """Raise ValueError unless the value is a plain https URL with a host.

    The issuer, the callback and the discovered provider endpoints use this one rule.
    """
    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError(f"{name} must be an https URL with a host")
    if parts.username is not None or parts.password is not None:
        raise ValueError(f"{name} must not hold user information")
    if parts.fragment or "#" in value:
        raise ValueError(f"{name} must not have a fragment")
    if not allow_query and (parts.query or "?" in value):
        raise ValueError(f"{name} must not have a query")
    try:
        port = parts.port  # raises ValueError for a port that is not a number or out of range
    except ValueError:
        raise ValueError(f"{name} must have a valid port") from None
    if port == 0:
        raise ValueError(f"{name} must have a valid port")
    return parts


DEFAULT_PORTS = {"https": 443, "http": 80}


def canonical_origin(value: str) -> str:
    """The browser form of an origin: lower-case scheme and host, no default port.

    Raise ValueError for anything that is not exactly scheme://host[:port], for example "null",
    a path, a query or user information. IPv6 hosts keep their brackets.
    """
    parts = urlsplit(value)
    scheme = parts.scheme.lower()
    host = parts.hostname
    if scheme not in DEFAULT_PORTS or not host:
        raise ValueError("not an origin")
    if parts.path or parts.query or parts.fragment or "@" in parts.netloc:
        raise ValueError("not an origin")
    port = parts.port  # raises ValueError for a port that is not a number
    if ":" in host:
        host = f"[{host}]"
    if port is None or port == DEFAULT_PORTS[scheme]:
        return f"{scheme}://{host}"
    return f"{scheme}://{host}:{port}"


def check_dev_public_origin(value: str) -> str:
    """DEC-51: exactly https://<public DNS name>, with no path, no query and no port.

    The messages never repeat the value. A parser error of urlsplit() can hold the authority with
    pasted credentials (for example the NFKC netloc check), so this check replaces it.
    """
    host: str | None
    try:
        host = check_https_url(PUBLIC_ORIGIN_NAME, value).hostname or ""
    except ValueError:
        host = None
    # Raise outside the except block, so the new error has no __context__ with the value.
    if host is None:
        raise ValueError(f"{PUBLIC_ORIGIN_NAME} is not a valid https origin")
    # Round 5: the DNS limit of 253 characters for the whole name, as well as 63 per label.
    too_long = len(host) > MAX_HOST_LENGTH
    if value != f"https://{host}" or too_long or not PUBLIC_HOST.fullmatch(host):
        raise ValueError(
            f"{PUBLIC_ORIGIN_NAME} must be https://<host name>, lower case, at most"
            f" {MAX_HOST_LENGTH} characters, with no path and no port"
        )
    if _is_local_host(host):
        raise ValueError(f"{PUBLIC_ORIGIN_NAME} must not be a localhost host")
    return value


def development_issuers(public_origin: str | None = None) -> frozenset[str]:
    """The known development issuers: Dex on pm.localhost, and Dex on the public origin."""
    if public_origin is None:
        return DEVELOPMENT_ISSUERS
    return DEVELOPMENT_ISSUERS | {f"{public_origin}{DEX_PATH}"}


def _check_public_origin_environment(public_origin: str | None, environment: Environment) -> None:
    if public_origin is not None and environment is not Environment.DEVELOPMENT:
        raise ValueError(f"{PUBLIC_ORIGIN_NAME} is allowed only with PM_ENVIRONMENT=development")


def check_issuer(
    issuer: str, environment: Environment, mode: IdentityMode, public_origin: str | None = None
) -> None:
    """LOCAL-01: the issuer rules that the API and the operator commands share."""
    if not issuer:
        raise ValueError("PM_OIDC_ISSUER is not configured")
    parts = check_https_url("PM_OIDC_ISSUER", issuer)
    development_value = issuer in development_issuers(public_origin)
    if environment is Environment.PRODUCTION:
        if development_value or _is_local_host(parts.hostname or ""):
            raise ValueError("PM_OIDC_ISSUER is a development issuer, refused in production")
    elif development_value and mode is not IdentityMode.DEVELOPMENT:
        raise ValueError("PM_OIDC_ISSUER is a development issuer. It needs development mode")


class IdentitySettings(BaseSettings):
    """OIDC client and session settings of the API (ARCHITECTURE.md 4.1, 4.3 and 12.3).

    The validator is the LOCAL-01 production start-up check: create_app() reads these settings,
    so the API does not start with a refused value.
    """

    model_config = SettingsConfigDict(
        env_prefix="PM_", extra="ignore", frozen=True, hide_input_in_errors=True
    )

    environment: Environment = Environment.PRODUCTION
    identity_mode: IdentityMode = IdentityMode.OKTA
    oidc_issuer: str
    oidc_client_id: str
    oidc_client_secret: SecretStr
    oidc_redirect_uri: str
    oidc_ca_file: str | None = None
    # DEC-51: the one public origin of the development stack. None: https://pm.localhost:<port>.
    dev_public_origin: str | None = None
    # DEC-09: 30 minutes idle and 8 hours absolute.
    session_idle_seconds: int = 1800
    session_absolute_seconds: int = 28800

    _optional_empty_as_none = field_validator("oidc_ca_file", "dev_public_origin", mode="before")(
        lambda value: _empty_as_none(value)
    )

    @property
    def allowed_origin(self) -> str:
        """The one browser origin of the service: the origin of the callback URL."""
        parts = urlsplit(self.oidc_redirect_uri)
        return canonical_origin(f"{parts.scheme}://{parts.netloc}")

    @model_validator(mode="after")
    def _validate(self) -> Self:
        self._check_mode()
        self._check_public_origin()
        check_issuer(self.oidc_issuer, self.environment, self.identity_mode, self.dev_public_origin)
        self._check_client()
        self._check_redirect_uri()
        self._check_session_limits()
        return self

    def _check_mode(self) -> None:
        development = self.identity_mode is IdentityMode.DEVELOPMENT
        if development and self.environment is Environment.PRODUCTION:
            raise ValueError("PM_IDENTITY_MODE=development is refused in production")
        if self.oidc_ca_file is not None and not development:
            raise ValueError("PM_OIDC_CA_FILE is allowed only with PM_IDENTITY_MODE=development")

    def _check_public_origin(self) -> None:
        """DEC-51: the issuer and the callback both use the public origin, in development only."""
        origin = self.dev_public_origin
        if origin is None:
            return
        _check_public_origin_environment(origin, self.environment)
        if self.identity_mode is not IdentityMode.DEVELOPMENT:
            raise ValueError(f"{PUBLIC_ORIGIN_NAME} needs PM_IDENTITY_MODE=development")
        check_dev_public_origin(origin)
        if self.oidc_issuer != f"{origin}{DEX_PATH}":
            raise ValueError(f"PM_OIDC_ISSUER must be {PUBLIC_ORIGIN_NAME} followed by {DEX_PATH}")
        if self.oidc_redirect_uri != f"{origin}{CALLBACK_PATH}":
            raise ValueError(
                f"PM_OIDC_REDIRECT_URI must be {PUBLIC_ORIGIN_NAME} followed by {CALLBACK_PATH}"
            )

    def _check_client(self) -> None:
        if not self.oidc_client_id:
            raise ValueError("PM_OIDC_CLIENT_ID is not configured")
        secret = self.oidc_client_secret.get_secret_value()
        if not secret:
            raise ValueError("PM_OIDC_CLIENT_SECRET is not configured")
        development = self.identity_mode is IdentityMode.DEVELOPMENT
        if secret in DEVELOPMENT_CLIENT_SECRETS and not development:
            raise ValueError("PM_OIDC_CLIENT_SECRET is a development secret, refused here")

    def _check_redirect_uri(self) -> None:
        if not self.oidc_redirect_uri:
            raise ValueError("PM_OIDC_REDIRECT_URI is not configured")
        parts = check_https_url("PM_OIDC_REDIRECT_URI", self.oidc_redirect_uri)
        if parts.path != CALLBACK_PATH:
            raise ValueError(f"PM_OIDC_REDIRECT_URI must use the path {CALLBACK_PATH}")
        if self.environment is Environment.PRODUCTION and _is_local_host(parts.hostname or ""):
            raise ValueError("PM_OIDC_REDIRECT_URI is a development host, refused in production")

    def _check_session_limits(self) -> None:
        if self.session_idle_seconds < MIN_IDLE_SECONDS:
            raise ValueError(f"PM_SESSION_IDLE_SECONDS must be at least {MIN_IDLE_SECONDS}")
        if self.session_absolute_seconds < self.session_idle_seconds:
            raise ValueError("PM_SESSION_ABSOLUTE_SECONDS must be at least the idle limit")


class OperatorSettings(MigrationSettings):
    """Settings for the operator commands: the migration role and the configured issuer."""

    oidc_issuer: str
    operator_account: str | None = None
    # DEC-51: `dev-seed` also accepts the Dex issuer of this origin.
    dev_public_origin: str | None = None

    _operator_empty_as_none = field_validator(
        "operator_account", "dev_public_origin", mode="before"
    )(lambda value: _empty_as_none(value))

    @model_validator(mode="after")
    def _validate_issuer(self) -> Self:
        if self.dev_public_origin is not None:
            _check_public_origin_environment(self.dev_public_origin, self.environment)
            check_dev_public_origin(self.dev_public_origin)
        # The operator has no identity mode. The development issuer is refused in production.
        check_issuer(
            self.oidc_issuer, self.environment, IdentityMode.DEVELOPMENT, self.dev_public_origin
        )
        return self
