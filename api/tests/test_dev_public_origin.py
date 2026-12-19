"""The public origin of the development stack -- packet 066 (DEC-51).

AC1-AC6. `PM_DEV_PUBLIC_ORIGIN` is one optional https origin in development only. With it, the
Dex issuer and the callback use it, and production and test refuse it. No Docker.
"""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError
from starlette.datastructures import Headers

from pm.auth.csrf import request_allowed
from pm.auth.tokens import csrf_token
from pm.config import (
    DEVELOPMENT_ISSUERS,
    Environment,
    IdentityMode,
    IdentitySettings,
    OperatorSettings,
    check_dev_public_origin,
    check_issuer,
    development_issuers,
)
from pm.operator.__main__ import EXIT_INVALID
from pm.operator.__main__ import main as operator_main
from pm.operator.dev_seed import dex_issuer, is_dex_issuer

ORIGIN = "https://demo.example.org"
LOCAL_ISSUER = "https://pm.localhost:8443/dex"
LOCAL_CALLBACK = "https://pm.localhost:8443/auth/callback"
DATABASE_URL = "postgresql+psycopg://u:p@db.example.invalid:5432/pm?sslmode=require"
DEVELOPMENT: dict[str, Any] = {
    "environment": "development",
    "identity_mode": "development",
    "oidc_issuer": LOCAL_ISSUER,
    "oidc_client_id": "pm-app-dev",
    "oidc_client_secret": "dev-only-client-secret",
    "oidc_redirect_uri": LOCAL_CALLBACK,
}
PUBLIC: dict[str, Any] = {
    **DEVELOPMENT,
    "dev_public_origin": ORIGIN,
    "oidc_issuer": f"{ORIGIN}/dex",
    "oidc_redirect_uri": f"{ORIGIN}/auth/callback",
}
OKTA: dict[str, Any] = {
    "environment": "production",
    "oidc_issuer": "https://example.okta.com",
    "oidc_client_id": "0oa-client",
    "oidc_client_secret": "prod-secret",
    "oidc_redirect_uri": "https://pm.example.org/auth/callback",
}


# AC1: a lower-case DNS name with two or more labels, as https://<host>
@pytest.mark.parametrize(
    "value",
    ["https://demo.example.org", "https://a.b.example.org", "https://pm-demo.example.org"],
)
def test_public_origin_accepted(value: str) -> None:
    assert check_dev_public_origin(value) == value


# AC1: each value differs from https://demo.example.org in one rule
REFUSED_ORIGINS = {
    "http": "http://demo.example.org",
    "path": "https://demo.example.org/demo",
    "slash": "https://demo.example.org/",
    "query": "https://demo.example.org?x=1",
    "empty-query": "https://demo.example.org?",
    "fragment": "https://demo.example.org#x",
    "port": "https://demo.example.org:8443",
    "default-port": "https://demo.example.org:443",
    "user-information": "https://user@demo.example.org",
    "upper-case": "https://Demo.example.org",
    "upper-case-scheme": "HTTPS://demo.example.org",
    "wildcard": "https://*.example.org",
    "ipv4": "https://192.0.2.10",
    "ipv6": "https://[2001:db8::1]",
    "single-label": "https://demo",
    "localhost": "https://localhost",
    "local-sub-domain": "https://pm.localhost",
    "trailing-dot": "https://demo.example.org.",
    "leading-hyphen": "https://-demo.example.org",
    "underscore": "https://demo_x.example.org",
    "space": "https://demo .example.org",
    "two-origins": "https://demo.example.org,https://other.example.org",
    "no-host": "https://",
}


@pytest.mark.parametrize("value", REFUSED_ORIGINS.values(), ids=REFUSED_ORIGINS.keys())
def test_public_origin_refused(value: str) -> None:
    with pytest.raises(ValueError, match="PM_DEV_PUBLIC_ORIGIN"):
        check_dev_public_origin(value)


# Packet 066 round 3 (Codex point 4): a malformed value with credentials gives an error that does
# not repeat them, also through the settings classes and the printed operator error. The NFKC case
# made urlsplit() raise with the whole authority in its message before round 3.
PASTED = "p066pastedpassword"
LEAKY_ORIGINS = {
    "bad-port": f"https://user:{PASTED}@demo.example.org:x",
    "nfkc-netloc": f"https://user:{PASTED}@demo\uff1aexample.org",
    "bad-ipv6": f"https://user:{PASTED}@[demo.example.org",
    "port-range": f"https://user:{PASTED}@demo.example.org:99999",
}


@pytest.mark.parametrize("value", LEAKY_ORIGINS.values(), ids=LEAKY_ORIGINS.keys())
def test_public_origin_error_hides_the_value(
    value: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(ValueError, match="PM_DEV_PUBLIC_ORIGIN") as raised:
        check_dev_public_origin(value)
    assert PASTED not in str(raised.value)
    assert raised.value.__context__ is None and raised.value.__cause__ is None
    # hide_input_in_errors keeps the input out of the text. The message must not carry it either.
    with pytest.raises(ValidationError) as error:
        IdentitySettings(**{**PUBLIC, "dev_public_origin": value})
    assert PASTED not in str(error.value)
    assert "PM_DEV_PUBLIC_ORIGIN" in str(error.value)
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("PM_OIDC_ISSUER", f"{ORIGIN}/dex")
    monkeypatch.setenv("PM_ENVIRONMENT", "development")
    monkeypatch.setenv("PM_DEV_PUBLIC_ORIGIN", value)
    assert operator_main(["dev-seed"]) == EXIT_INVALID
    printed = capsys.readouterr()
    assert "PM_DEV_PUBLIC_ORIGIN" in printed.err
    assert PASTED not in printed.out + printed.err


# Packet 066 round 5 (Codex point 2): the DNS limit of 253 characters for the whole host. A host
# with three labels of 63 characters is valid. One character over the total is refused, and the
# error does not repeat the value.
HOST_253 = ".".join(["a" * 63, "b" * 63, "c" * 63, "d" * 61])
HOST_254 = ".".join(["a" * 63, "b" * 63, "c" * 63, "d" * 62])
HOST_LABELS_63 = ".".join(["a" * 63, "b" * 63, "c" * 63])


def test_public_origin_total_length() -> None:
    assert (len(HOST_253), len(HOST_254)) == (253, 254)
    for host in (HOST_253, HOST_LABELS_63):
        assert check_dev_public_origin(f"https://{host}") == f"https://{host}"
    with pytest.raises(ValueError, match="at most 253 characters") as raised:
        check_dev_public_origin(f"https://{HOST_254}")
    assert HOST_254 not in str(raised.value) and "d" * 62 not in str(raised.value)
    issuer = {"oidc_issuer": f"https://{HOST_253}/dex"}
    callback = {"oidc_redirect_uri": f"https://{HOST_253}/auth/callback"}
    settings = IdentitySettings(
        **{**PUBLIC, "dev_public_origin": f"https://{HOST_253}", **issuer, **callback}
    )
    assert settings.allowed_origin == f"https://{HOST_253}"


# AC2: unset and empty keep the local origin, exactly as before packet 066
@pytest.mark.parametrize("value", [None, ""], ids=["unset", "empty"])
def test_unset_or_empty_keeps_local_origin(
    monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    for name, setting in DEVELOPMENT.items():
        monkeypatch.setenv(f"PM_{name.upper()}", setting)
    if value is not None:
        monkeypatch.setenv("PM_DEV_PUBLIC_ORIGIN", value)
    settings = IdentitySettings()
    assert settings.dev_public_origin is None
    assert settings.allowed_origin == "https://pm.localhost:8443"
    assert development_issuers(settings.dev_public_origin) == DEVELOPMENT_ISSUERS


# AC2: with the public origin, the issuer, the callback and the allowed origin all use it
def test_public_origin_sets_issuer_callback_and_origin(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, setting in PUBLIC.items():
        monkeypatch.setenv(f"PM_{name.upper()}", setting)
    settings = IdentitySettings()
    assert settings.dev_public_origin == ORIGIN
    assert settings.allowed_origin == ORIGIN


# AC3: production and test refuse the variable. Development with Okta mode refuses it too.
@pytest.mark.parametrize(
    "overrides",
    [
        {**OKTA, "dev_public_origin": ORIGIN},
        {**PUBLIC, "environment": "test"},
        {**PUBLIC, "environment": "production", "identity_mode": "okta"},
        {**PUBLIC, "identity_mode": "okta"},
    ],
    ids=["production", "test", "production-public-values", "development-okta"],
)
def test_public_origin_refused_outside_development(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="PM_DEV_PUBLIC_ORIGIN"):
        IdentitySettings(**overrides)


# AC3: with the public origin, the issuer and the callback must both be the public ones
@pytest.mark.parametrize(
    "overrides",
    [
        {"oidc_issuer": LOCAL_ISSUER},
        {"oidc_redirect_uri": LOCAL_CALLBACK},
        {"oidc_issuer": "https://other.example.org/dex"},
        {"oidc_issuer": f"{ORIGIN}/dex/"},
        {"oidc_redirect_uri": "https://other.example.org/auth/callback"},
        {"oidc_issuer": LOCAL_ISSUER, "oidc_redirect_uri": LOCAL_CALLBACK},
        {"dev_public_origin": "http://demo.example.org"},
    ],
    ids=[
        "local-issuer",
        "local-callback",
        "other-issuer",
        "issuer-slash",
        "other-callback",
        "both-local",
        "http-origin",
    ],
)
def test_public_origin_needs_its_issuer_and_callback(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="PM_DEV_PUBLIC_ORIGIN"):
        IdentitySettings(**{**PUBLIC, **overrides})


# AC4: the known development issuers are the local one and, when set, the public one
def test_development_issuers() -> None:
    assert development_issuers() == DEVELOPMENT_ISSUERS == {LOCAL_ISSUER}
    assert development_issuers(ORIGIN) == {LOCAL_ISSUER, f"{ORIGIN}/dex"}


# AC4: the public Dex issuer needs development identity mode, like the local one
def test_public_issuer_needs_development_mode() -> None:
    with pytest.raises(ValueError, match="development issuer"):
        check_issuer(f"{ORIGIN}/dex", Environment.DEVELOPMENT, IdentityMode.OKTA, ORIGIN)
    check_issuer(f"{ORIGIN}/dex", Environment.DEVELOPMENT, IdentityMode.DEVELOPMENT, ORIGIN)


# AC4: production still refuses the local issuers and the development values
@pytest.mark.parametrize(
    "overrides",
    [
        {"oidc_issuer": LOCAL_ISSUER},
        {"oidc_issuer": "https://pm.localhost:18443/dex"},
        {"oidc_redirect_uri": LOCAL_CALLBACK},
        {"identity_mode": "development"},
        {"oidc_client_secret": "dev-only-client-secret"},
    ],
    ids=["local-issuer", "local-issuer-port", "local-callback", "mode", "secret"],
)
def test_production_still_refuses_local_issuers(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        IdentitySettings(**{**OKTA, **overrides})


def _headers(origin: str) -> Headers:
    session = "session-token-1"
    return Headers(
        {
            "origin": origin,
            "x-pm-csrf-token": csrf_token(session),
            "cookie": f"__Host-session={session}",
        }
    )


# AC5: the CSRF and Origin check follows the one configured origin
@pytest.mark.parametrize(
    ("origin", "allowed"),
    [
        (ORIGIN, True),
        ("https://DEMO.example.org:443", True),
        ("https://pm.localhost:8443", False),
        ("http://demo.example.org", False),
        ("https://other.example.org", False),
        ("https://demo.example.org.evil.example", False),
    ],
)
def test_csrf_follows_public_origin(origin: str, allowed: bool) -> None:
    settings = IdentitySettings(**PUBLIC)
    assert request_allowed(_headers(origin), settings.allowed_origin) is allowed


# AC6: the operator settings refuse the variable outside development and check its form
@pytest.mark.parametrize(
    ("environment", "origin", "accepted"),
    [
        ("development", ORIGIN, True),
        ("development", "", True),
        ("production", ORIGIN, False),
        ("test", ORIGIN, False),
        ("development", "https://demo.example.org/", False),
        ("development", "https://*.example.org", False),
    ],
    ids=["development", "empty", "production", "test", "path", "wildcard"],
)
def test_operator_settings_public_origin(environment: str, origin: str, accepted: bool) -> None:
    values: dict[str, Any] = {
        "migration_database_url": DATABASE_URL,
        "oidc_issuer": f"{ORIGIN}/dex",
        "environment": environment,
        "dev_public_origin": origin,
    }
    if accepted:
        assert OperatorSettings(**values).dev_public_origin == (origin or None)
        return
    with pytest.raises(ValidationError, match="PM_DEV_PUBLIC_ORIGIN"):
        OperatorSettings(**values)


# AC6: dev-seed accepts the local Dex issuer, and the public one only when it is configured
def test_is_dex_issuer_public_origin() -> None:
    assert is_dex_issuer(dex_issuer(8443), ORIGIN)
    assert is_dex_issuer(f"{ORIGIN}/dex", ORIGIN)
    assert not is_dex_issuer(f"{ORIGIN}/dex")
    assert not is_dex_issuer(f"{ORIGIN}/dex", "https://other.example.org")
    for issuer in (f"{ORIGIN}/dex/", f"{ORIGIN}/dex2", ORIGIN, f"{ORIGIN}:443/dex"):
        assert not is_dex_issuer(issuer, ORIGIN), issuer
