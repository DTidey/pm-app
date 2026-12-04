"""No token, code, state or nonce in any log record -- packet 007-identity-sessions.

AC18 (SES-01 item 10, OPS-04, ARCHITECTURE.md 13). The test captures every record at DEBUG,
including the HTTP client and driver loggers, during a whole sign-in, request and sign-out.
"""

from __future__ import annotations

import logging
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import Engine

import fake_issuer
from fake_issuer import FakeIssuer
from identity_support import Browser, callback, start_login


def _text(record: logging.LogRecord) -> str:
    parts = [record.getMessage()]
    if record.exc_info:
        parts.append(logging.Formatter().formatException(record.exc_info))
    return "\n".join(parts)


# AC18: none of the secret values of a whole sign-in reaches a log record
async def test_no_secret_in_logs(
    browser: Browser,
    issuer: FakeIssuer,
    clean_identity: Engine,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    login = await start_login(browser)
    location = login.header("location")
    assert location is not None
    query = {k: v[0] for k, v in parse_qs(urlsplit(location).query).items()}
    params = issuer.authorize(location, "subject-1")
    login_handle = browser.cookies["__Host-login"]
    assert (await callback(browser, params)).status == 303
    session_token = browser.session_token
    me = (await browser.me()).json()
    assert (await browser.logout(me["csrf_token"])).status == 204
    secrets = {
        "session token": session_token,
        "csrf token": me["csrf_token"],
        "login handle": login_handle,
        "authorization code": params["code"],
        "state": query["state"],
        "nonce": query["nonce"],
        "code verifier": issuer.token_requests[0]["code_verifier"],
        "client secret": fake_issuer.CLIENT_SECRET,
    }
    for index, token in enumerate(issuer.issued):
        secrets[f"issued token {index}"] = token
    logged = "\n".join(_text(record) for record in caplog.records)
    assert caplog.records, "the test must capture records"
    for name, value in secrets.items():
        assert value and value not in logged, name
