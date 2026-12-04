"""`GET /api/v1/me`, OpenAPI and `Cache-Control: no-store` -- packet 007-identity-sessions.

AC10 (ARCHITECTURE.md 10.2, DEC-29.5).
"""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import Engine

from fake_issuer import FakeIssuer
from identity_support import Browser, scalar, sign_in
from pm.auth.tokens import csrf_token


# AC10: the signed-in user's ID, name, email, role and the CSRF token of the session
async def test_me_returns_the_signed_in_user(
    browser: Browser, issuer: FakeIssuer, clean_identity: Engine
) -> None:
    await sign_in(browser, issuer, "subject-1", name="Ada Lovelace", email="ada@example.invalid")
    result = await browser.me()
    assert result.status == 200
    token = browser.session_token
    assert token is not None
    assert result.json() == {
        "id": str(scalar(clean_identity, 'SELECT id FROM "user"')),
        "name": "Ada Lovelace",
        "email": "ada@example.invalid",
        "role": "portfolio_viewer",
        "csrf_token": csrf_token(token),
    }


# AC10: a missing email claim gives null, and the name falls back to an empty name
async def test_me_without_email_claim(browser: Browser, issuer: FakeIssuer) -> None:
    from fake_issuer import REMOVE

    await sign_in(browser, issuer, "subject-1", email=REMOVE, name=REMOVE)
    body = (await browser.me()).json()
    assert (body["name"], body["email"]) == ("", None)


# AC10 (DEC-29.5): authenticated and sign-in responses are never stored by the browser
async def test_no_store_on_api_and_auth(browser: Browser, issuer: FakeIssuer) -> None:
    assert (await browser.me()).header("cache-control") == "no-store"  # 401
    login = await browser.send("GET", "/auth/login")
    assert login.header("cache-control") == "no-store"
    await sign_in(browser, issuer, "subject-1")
    assert (await browser.me()).header("cache-control") == "no-store"
    signed_out = await browser.send("GET", "/auth/signed-out")
    assert signed_out.header("cache-control") == "no-store"
    assert (await browser.send("GET", "/healthz")).header("cache-control") is None


# AC10: OpenAPI lists /api/v1/me with its 401 response, and the /auth routes
def test_openapi_lists_routes(app: FastAPI) -> None:
    paths = app.openapi()["paths"]
    me = paths["/api/v1/me"]["get"]
    assert set(me["responses"]) >= {"200", "401"}
    assert set(me["responses"]["200"]["content"]["application/json"]["schema"]) == {"$ref"}
    schema = app.openapi()["components"]["schemas"]["Me"]
    assert set(schema["properties"]) == {"id", "name", "email", "role", "csrf_token"}
    assert set(paths) >= {"/auth/login", "/auth/callback", "/auth/logout", "/auth/signed-out"}
    assert "post" in paths["/auth/logout"]
