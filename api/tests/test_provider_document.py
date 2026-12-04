"""The discovered provider endpoints and signing algorithms -- packet 007, review round 2.

AC23 (findings 1 and 2). An http endpoint or an empty algorithm list stops the sign-in before
any secret leaves the API.
"""

from __future__ import annotations

import logging
from typing import Any

import pytest

import fake_issuer
from fake_issuer import FakeIssuer
from identity_support import Browser, identity_settings, sign_in
from pm.auth.oidc import OidcClient, ProviderMetadata, SignInError

INVALID_ENDPOINTS = [
    ("http-token-endpoint", "token_endpoint", "http://issuer.test.invalid/token"),
    ("http-jwks-uri", "jwks_uri", "http://issuer.test.invalid/keys"),
    ("http-authorization-endpoint", "authorization_endpoint", "http://issuer.test.invalid/a"),
    ("no-host", "token_endpoint", "https:///token"),
    ("userinfo", "token_endpoint", "https://user:pw@issuer.test.invalid/token"),
    ("fragment", "jwks_uri", "https://issuer.test.invalid/keys#x"),
    ("not-a-string", "token_endpoint", 42),
    ("missing", "jwks_uri", None),
]


def _reason(caplog: pytest.LogCaptureFixture) -> str:
    (message,) = [r.getMessage() for r in caplog.records if r.name == "pm.auth.router"]
    return message


# AC23 (finding 1): every discovered endpoint must be https with a host, without user
# information or a fragment. Otherwise the login stops with 502 and no request reaches it.
@pytest.mark.parametrize(
    ("case", "name", "value"), INVALID_ENDPOINTS, ids=[c for c, _, _ in INVALID_ENDPOINTS]
)
async def test_invalid_endpoint_refused(
    browser: Browser,
    issuer: FakeIssuer,
    caplog: pytest.LogCaptureFixture,
    case: str,
    name: str,
    value: Any,
) -> None:
    caplog.set_level(logging.WARNING, logger="pm.auth")
    if value is None:
        del issuer.discovery[name]
    else:
        issuer.discovery[name] = value
    result = await browser.send("GET", "/auth/login")
    assert result.status == 502, case
    assert _reason(caplog) == "Sign-in refused: provider_document_invalid"
    assert issuer.token_requests == []


# AC23 (finding 1): a valid endpoint with a port and a query still works
async def test_valid_endpoints_accepted(browser: Browser, issuer: FakeIssuer) -> None:
    issuer.discovery["authorization_endpoint"] = (
        "https://issuer.test.invalid:8443/authorize?tenant=pm"
    )
    result = await sign_in(browser, issuer, "subject-1")
    assert result.status == 303
    authorize = issuer.authorization_requests[0]
    assert authorize["tenant"] == "pm"
    assert authorize["code_challenge_method"] == "S256"


# AC23 (finding 2): offered algorithms without one of ours, or not a list, are refused
@pytest.mark.parametrize("offered", [["HS256"], ["none"], ["HS256", "none"], "RS256"], ids=str)
async def test_no_common_algorithm_refused(
    browser: Browser, issuer: FakeIssuer, caplog: pytest.LogCaptureFixture, offered: Any
) -> None:
    caplog.set_level(logging.WARNING, logger="pm.auth")
    issuer.discovery["id_token_signing_alg_values_supported"] = offered
    assert (await browser.send("GET", "/auth/login")).status == 502
    assert _reason(caplog) == "Sign-in refused: provider_document_invalid"


# AC23 (finding 2): an empty or missing list means RS256 (OIDC Discovery 1.0, section 3)
@pytest.mark.parametrize("offered", [[], None], ids=["empty", "missing"])
async def test_empty_algorithm_list_means_rs256(
    browser: Browser, issuer: FakeIssuer, offered: Any
) -> None:
    if offered is None:
        del issuer.discovery["id_token_signing_alg_values_supported"]
    else:
        issuer.discovery["id_token_signing_alg_values_supported"] = offered
    assert (await sign_in(browser, issuer, "subject-1")).status == 303
    assert (await browser.app.state.oidc.metadata()).algorithms == ("RS256",)


# AC23 (finding 2): the call site refuses an empty algorithm list. joserfc is never called with
# one, because it then uses its own default set.
async def test_empty_algorithms_guard_at_call_site(monkeypatch: pytest.MonkeyPatch) -> None:
    client = OidcClient(identity_settings())
    client._metadata = ProviderMetadata(
        authorization_endpoint=fake_issuer.AUTHORIZE_URL,
        token_endpoint=fake_issuer.TOKEN_URL,
        jwks_uri=fake_issuer.JWKS_URL,
        algorithms=(),
    )

    def decode_must_not_run(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("joserfc must not run with an empty algorithm list")

    monkeypatch.setattr("pm.auth.oidc.jwt.decode", decode_must_not_run)
    with pytest.raises(SignInError, match="no_signing_algorithm"):
        await client.validate_id_token("a.b.c", "nonce")
