"""Settings from environment variables only (ARCHITECTURE.md section 12.3).

The runtime role and the migration (owner) role have separate settings classes (OI-12).
The API loads `RuntimeSettings` only. Only the Alembic environment loads `MigrationSettings`.
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Self

from pydantic import SecretStr, model_validator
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

    @model_validator(mode="after")
    def _validate(self) -> Self:
        self._check_url("PM_DATABASE_URL", self.database_url)
        return self


class MigrationSettings(_DatabaseSettings):
    """Settings for Alembic only. Connects as the migration (owner) role."""

    migration_database_url: SecretStr

    @model_validator(mode="after")
    def _validate(self) -> Self:
        self._check_url("PM_MIGRATION_DATABASE_URL", self.migration_database_url)
        return self
