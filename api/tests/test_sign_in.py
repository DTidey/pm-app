"""The sign-in routes against a fake issuer with real signed tokens -- packet 007.

AC3, AC4, AC6, AC7 (ID-01, ARCHITECTURE.md 4.1, AT-20, AT-23, AT-24).
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import time
from collections.abc import Callable
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from joserfc.jwk import OctKey, RSAKey
from sqlalchemy import Engine

import fake_issuer
from fake_issuer import REMOVE, FakeIssuer, Grant
from identity_support import Browser, callback, execute, scalar, sign_in, start_login
from pm.auth.cookies import LOGIN_COOKIE, SESSION_COOKIE
from pm.auth.tokens import login_handle_hash, session_token_hash

FAILED_PAGE = b"<h1>Sign-in failed</h1>"


def _attributes(set_cookie: str) -> set[str]:
    return {part.strip().lower() for part in set_cookie.split(";")[1:]}


def _no_session(engine: Engine) -> None:
    assert scalar(engine, "SELECT count(*) FROM session") == 0


# AC3: the login redirect uses the code flow, the scopes, S256 PKCE, the state and the nonce
async def test_login_redirects_with_pkce_state_and_nonce(
    browser: Browser, clean_identity: Engine
) -> None:
    result = await start_login(browser)
    location = result.header("location")
    assert location is not None and location.startswith(fake_issuer.AUTHORIZE_URL + "?")
    query = {k: v[0] for k, v in parse_qs(urlsplit(location).query).items()}
    assert query["response_type"] == "code"
    assert query["client_id"] == fake_issuer.CLIENT_ID
    assert query["redirect_uri"] == fake_issuer.REDIRECT_URI
    assert query["scope"] == "openid profile email"
    assert query["code_challenge_method"] == "S256"
    assert len(query["code_challenge"]) == 43
    assert len(query["state"]) >= 43 and len(query["nonce"]) >= 43
    assert query["state"] != query["nonce"]
    login_cookie = result.set_cookies()[LOGIN_COOKIE]
    assert _attributes(login_cookie) == {
        "httponly",
        "max-age=600",
        "path=/",
        "samesite=lax",
        "secure",
    }
    handle = browser.cookies[LOGIN_COOKIE]
    stored = scalar(clean_identity, "SELECT handle_hash FROM login_request")
    assert bytes(stored) == login_handle_hash(handle)
    assert scalar(clean_identity, "SELECT state FROM login_request") == query["state"]


# AC3 adversarial: two logins get different state, nonce and verifier values
async def test_login_values_are_random(browser: Browser, issuer: FakeIssuer) -> None:
    first = (await start_login(browser)).header("location")
    second = (await start_login(Browser(browser.app))).header("location")
    assert first is not None and second is not None
    one, two = parse_qs(urlsplit(first).query), parse_qs(urlsplit(second).query)
    for name in ("state", "nonce", "code_challenge"):
        assert one[name] != two[name]


# AC7 (AT-20): a valid callback creates one session and the __Host- cookie, then goes to /
async def test_callback_creates_session_and_cookie(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    result = await sign_in(browser, issuer, "subject-1")
    assert result.status == 303
    assert result.header("location") == "/"
    cookie = result.set_cookies()[SESSION_COOKIE]
    assert _attributes(cookie) == {"httponly", "path=/", "samesite=lax", "secure"}
    assert LOGIN_COOKIE not in browser.cookies
    token = browser.session_token
    assert token is not None
    row = _session_row(clean_identity)
    assert bytes(row["token_hash"]) == session_token_hash(token)
    assert row["authenticated_at"] == row["last_user_activity_at"]
    assert row["absolute_expires_at"] - row["authenticated_at"] == timedelta(hours=8)
    assert row["revoked_at"] is None
    assert row["created_by_database"] is True
    # The login request is single use and gone.
    assert scalar(clean_identity, "SELECT count(*) FROM login_request") == 0
    # The PKCE verifier reached the token endpoint and matched the challenge.
    assert issuer.token_requests[0]["code_verifier"]


def _session_row(engine: Engine) -> dict[str, Any]:
    from sqlalchemy import text

    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT token_hash, authenticated_at, last_user_activity_at, absolute_expires_at,"
                " revoked_at, authenticated_at <= now() AS created_by_database FROM session"
            )
        ).one()
    return dict(row._mapping)


# AC7: a new sign-in in the same browser deletes the previous session (session fixation)
async def test_callback_replaces_previous_session(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await sign_in(browser, issuer, "subject-1")
    first = browser.session_token
    await sign_in(browser, issuer, "subject-1")
    assert browser.session_token != first
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 1


def _other_key() -> RSAKey:
    return RSAKey.generate_key(2048, parameters={"kid": "key-1"})


def _hs256(grant: Grant) -> None:
    grant.header = {"alg": "HS256", "kid": "key-1"}
    grant.key = OctKey.import_key(fake_issuer.CLIENT_SECRET.encode())


def _alg_none(grant: Grant) -> None:
    def part(data: dict[str, Any]) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    grant.raw = f"{part({'alg': 'none'})}.{part(grant.claims)}."


def _unknown_kid(grant: Grant) -> None:
    grant.header = {"alg": "RS256", "kid": "key-unknown"}
    grant.key = RSAKey.generate_key(2048, parameters={"kid": "key-unknown"})


def _signed_by_other_key(grant: Grant) -> None:
    grant.key = _other_key()


TOKEN_CASES: list[tuple[str, dict[str, Any], Callable[[Grant], None] | None, str]] = [
    ("wrong-issuer", {"iss": "https://other.test.invalid"}, None, "iss"),
    ("issuer-trailing-slash", {"iss": fake_issuer.ISSUER + "/"}, None, "iss"),
    ("wrong-audience", {"aud": "other-client"}, None, "aud"),
    ("audience-list-without-azp", {"aud": [fake_issuer.CLIENT_ID, "other"]}, None, "azp"),
    ("wrong-nonce", {"nonce": "attacker-nonce"}, None, "nonce"),
    ("missing-nonce", {"nonce": REMOVE}, None, "nonce"),
    ("expired", {"exp": int(time.time()) - 120}, None, "exp"),
    ("missing-exp", {"exp": REMOVE}, None, "exp"),
    ("issued-in-future", {"iat": int(time.time()) + 3600}, None, "iat"),
    ("missing-subject", {"sub": REMOVE}, None, "sub"),
    ("empty-subject", {"sub": ""}, None, "sub"),
    ("long-subject", {"sub": "s" * 256}, None, "sub"),
    ("bad-signature", {}, _signed_by_other_key, "signature"),
    ("hs256-with-client-secret", {}, _hs256, "signature"),
    ("alg-none", {}, _alg_none, "signature"),
    ("unknown-key-id", {}, _unknown_kid, "signature"),
]


# AC4 (ID-01, AT-23): every invalid ID token gives the fixed page and no session
@pytest.mark.parametrize(
    ("case", "claims", "change", "reason"), TOKEN_CASES, ids=[c[0] for c in TOKEN_CASES]
)
async def test_callback_refuses_invalid_id_token(
    browser: Browser,
    issuer: FakeIssuer,
    clean_identity: Engine,
    caplog: pytest.LogCaptureFixture,
    case: str,
    claims: dict[str, Any],
    change: Callable[[Grant], None] | None,
    reason: str,
) -> None:
    caplog.set_level(logging.WARNING, logger="pm.auth")
    login = await start_login(browser)
    location = login.header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1", **claims)
    if change is not None:
        issuer.tamper(params["code"], change)
    result = await callback(browser, params)
    assert result.status == 400, case
    assert FAILED_PAGE in result.body
    (message,) = [r.getMessage() for r in caplog.records if r.name == "pm.auth.router"]
    assert message.startswith("Sign-in refused: id_token_"), message
    assert reason in message, message
    assert SESSION_COOKIE not in browser.cookies
    assert scalar(clean_identity, 'SELECT count(*) FROM "user"') == 0
    _no_session(clean_identity)


# AC4: a list audience with azp equal to the client is accepted (OIDC Core 3.1.3.7)
async def test_callback_accepts_audience_list_with_azp(
    browser: Browser, issuer: FakeIssuer
) -> None:
    claims = {"aud": [fake_issuer.CLIENT_ID, "other"], "azp": fake_issuer.CLIENT_ID}
    result = await sign_in(browser, issuer, "subject-1", **claims)
    assert result.status == 303


# AC4: a wrong or missing state, and a replayed or old login request, give no session
async def test_callback_refuses_state_mismatch(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    location = (await start_login(browser)).header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1")
    handle = browser.cookies[LOGIN_COOKIE]
    result = await callback(browser, {**params, "state": "attacker-state"})
    assert result.status == 400
    _no_session(clean_identity)
    # The login request is gone: the right state does not work afterwards either.
    browser.cookies[LOGIN_COOKIE] = handle
    assert (await callback(browser, params)).status == 400
    assert issuer.token_requests == []


async def test_callback_refuses_missing_state(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    location = (await start_login(browser)).header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1")
    del params["state"]
    assert (await callback(browser, params)).status == 400
    _no_session(clean_identity)


async def test_callback_refuses_without_login_cookie(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    location = (await start_login(browser)).header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1")
    # Login CSRF: the attacker's code and state in a browser that did not start the sign-in.
    result = await callback(Browser(browser.app), params)
    assert result.status == 400
    _no_session(clean_identity)


async def test_callback_refuses_replayed_login_request(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    location = (await start_login(browser)).header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1")
    handle = browser.cookies[LOGIN_COOKIE]
    assert (await callback(browser, params)).status == 303
    replay = Browser(browser.app, {LOGIN_COOKIE: handle})
    second = issuer.authorize(location, "subject-1")
    assert (await callback(replay, second)).status == 400
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 1


async def test_callback_refuses_old_login_request(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    location = (await start_login(browser)).header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1")
    execute(clean_identity, "UPDATE login_request SET created_at = now() - interval '601 seconds'")
    assert (await callback(browser, params)).status == 400
    _no_session(clean_identity)


# AC4: a provider error, a missing code and a refused code exchange give no session
@pytest.mark.parametrize("case", ["provider-error", "missing-code", "token-endpoint-error"])
async def test_callback_refuses_provider_failures(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine, case: str
) -> None:
    location = (await start_login(browser)).header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1")
    if case == "provider-error":
        params = {"error": "access_denied", "state": params["state"]}
    elif case == "missing-code":
        del params["code"]
    else:
        issuer.token_error = "invalid_grant"
    result = await callback(browser, params)
    assert result.status == 400
    assert FAILED_PAGE in result.body
    _no_session(clean_identity)


# AC4: an unreachable provider gives 502 and the fixed page
async def test_provider_unavailable(browser: Browser, issuer: FakeIssuer) -> None:
    issuer.unavailable = True
    result = await browser.send("GET", "/auth/login")
    assert result.status == 502
    assert FAILED_PAGE in result.body


# AC4: the discovery document must name the configured issuer exactly
async def test_discovery_issuer_mismatch(browser: Browser, issuer: FakeIssuer) -> None:
    issuer.discovery["issuer"] = "https://other.test.invalid"
    result = await browser.send("GET", "/auth/login")
    assert result.status == 502


# AC4: a key rotation at the provider loads the key set again
async def test_key_rotation_reloads_keys(browser: Browser, issuer: FakeIssuer) -> None:
    assert (await sign_in(browser, issuer, "subject-1")).status == 303
    new_key = RSAKey.generate_key(2048, parameters={"kid": "key-2"})
    issuer.published = [new_key]
    location = (await start_login(browser)).header("location")
    assert location is not None
    params = issuer.authorize(location, "subject-1")

    def rotate(grant: Grant) -> None:
        grant.header = {"alg": "RS256", "kid": "key-2"}
        grant.key = new_key

    issuer.tamper(params["code"], rotate)
    assert (await callback(browser, params)).status == 303


# AC6 (AT-24, OPS-02): a suspended profile gets 403, no session, and stays suspended
async def test_suspended_user_refused_without_session(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await sign_in(browser, issuer, "subject-1")
    execute(clean_identity, "DELETE FROM session")
    execute(clean_identity, 'UPDATE "user" SET suspended = true')
    result = await sign_in(Browser(browser.app), issuer, "subject-1")
    assert result.status == 403
    assert b"Access suspended" in result.body
    assert SESSION_COOKIE not in result.set_cookies() or "max-age=0" in (
        result.set_cookies()[SESSION_COOKIE].lower()
    )
    _no_session(clean_identity)
    assert scalar(clean_identity, 'SELECT suspended FROM "user"') is True


# AC3 adversarial: the login handle cookie is not the stored value (the table holds its hash)
async def test_adversarial_login_table_holds_no_handle(
    browser: Browser, clean_identity: Engine
) -> None:
    await start_login(browser)
    handle = browser.cookies[LOGIN_COOKIE]
    stored = bytes(scalar(clean_identity, "SELECT handle_hash FROM login_request"))
    assert handle.encode() not in stored
    assert stored == hashlib.sha256(b"pm-login:" + handle.encode()).digest()


# AC4 adversarial (ID-01): with Authlib's claim check switched off, the explicit checks still
# refuse a wrong issuer, audience, nonce or expiry
@pytest.mark.parametrize(
    "claims",
    [
        {"iss": "https://other.test.invalid"},
        {"aud": "other-client"},
        {"nonce": "attacker-nonce"},
        {"exp": int(time.time()) - 120},
    ],
    ids=["iss", "aud", "nonce", "exp"],
)
async def test_adversarial_explicit_checks_without_library_check(
    browser: Browser,
    issuer: FakeIssuer,
    clean_identity: Engine,
    monkeypatch: pytest.MonkeyPatch,
    claims: dict[str, Any],
) -> None:
    monkeypatch.setattr("pm.auth.oidc.CodeIDToken.validate", lambda *_a, **_k: None)
    result = await sign_in(browser, issuer, "subject-1", **claims)
    assert result.status == 400
    _no_session(clean_identity)
