"""Settings from environment variables only (ARCHITECTURE.md section 12.3).

The runtime role and the migration (owner) role have separate settings classes (OI-12).
The API loads `RuntimeSettings` only. Only the Alembic environment loads `MigrationSettings`.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url

DRIVER = "postgresql+psycopg"
TLS_SSLMODES = frozenset({"require", "verify-ca", "verify-full"})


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
    # Any parser error, not only ArgumentError: SQLAlchemy raises ValueError for a bad port, and
    # its text holds URL fragments (for example the end of a password with "@" and ":").
    except Exception:  # noqa: BLE001
        url = None
    # Raise outside the except block, so the new error has no __context__ with the URL text.
    if url is None:
        raise ValueError(f"{name} is not a valid database URL")
    if url.drivername != DRIVER:
        raise ValueError(f"{name} must use the {DRIVER} scheme")
    if not tls_required:
        return
    # A repeated query key gives a tuple. Reject it: libpq would use only one of the values.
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
