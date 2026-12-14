"""Helpers for the identity and session tests -- packet 007-identity-sessions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode

from fastapi import FastAPI
from sqlalchemy import Engine, text

import fake_issuer
from asgi_client import Result, request
from pm.auth.cookies import LOGIN_COOKIE, SESSION_COOKIE
from pm.auth.csrf import CSRF_HEADER, SAFE_METHODS
from pm.auth.tokens import csrf_token
from pm.config import IdentitySettings

USER_MARKER = {"x-pm-interaction": "user"}


def identity_settings(**overrides: Any) -> IdentitySettings:
    values: dict[str, Any] = {
        "environment": "test",
        "oidc_issuer": fake_issuer.ISSUER,
        "oidc_client_id": fake_issuer.CLIENT_ID,
        "oidc_client_secret": fake_issuer.CLIENT_SECRET,
        "oidc_redirect_uri": fake_issuer.REDIRECT_URI,
    }
    values.update(overrides)
    return IdentitySettings(**values)


def cookie_value(set_cookie: str) -> str:
    return set_cookie.split(";", 1)[0].split("=", 1)[1]


@dataclass
class Browser:
    """A cookie jar for one browser. Later Set-Cookie headers replace or delete cookies."""

    app: FastAPI
    cookies: dict[str, str] = field(default_factory=dict)

    async def send(self, method: str, path: str, *, bind: bool = True, **kwargs: Any) -> Result:
        """Packet 051 (DEC-48): a read carries the token of the session cookie, as the web client
        does. `bind=False`, or an explicit `x-pm-csrf-token`, sends the headers as given."""
        headers = dict(kwargs.pop("headers", None) or {})
        token = self.cookies.get(SESSION_COOKIE)
        if bind and method in SAFE_METHODS and token and CSRF_HEADER not in headers:
            headers[CSRF_HEADER] = csrf_token(token)
        result = await request(
            self.app, method, path, cookies=dict(self.cookies), headers=headers, **kwargs
        )
        for name, header in result.set_cookies().items():
            value = cookie_value(header)
            if "max-age=0" in header.lower() or not value or value == '""':
                self.cookies.pop(name, None)
            else:
                self.cookies[name] = value
        return result

    async def me(self, *, user_action: bool = True) -> Result:
        return await self.send("GET", "/api/v1/me", headers=USER_MARKER if user_action else {})

    async def logout(self, csrf: str, origin: str = fake_issuer.ORIGIN) -> Result:
        headers = {"origin": origin, "x-pm-csrf-token": csrf, **USER_MARKER}
        return await self.send("POST", "/auth/logout", headers=headers)

    @property
    def session_token(self) -> str | None:
        return self.cookies.get(SESSION_COOKIE)


async def start_login(browser: Browser) -> Result:
    result = await browser.send("GET", "/auth/login")
    assert result.status == 302, result.body
    assert LOGIN_COOKIE in browser.cookies
    return result


async def callback(browser: Browser, params: dict[str, str]) -> Result:
    return await browser.send("GET", "/auth/callback", query=urlencode(params))


async def sign_in(
    browser: Browser, issuer: fake_issuer.FakeIssuer, subject: str, **claims: Any
) -> Result:
    """The whole code flow against the fake issuer. Return the callback response."""
    login = await start_login(browser)
    location = login.header("location")
    assert location is not None
    params = issuer.authorize(location, subject, **claims)
    return await callback(browser, params)


def scalar(engine: Engine, sql: str, **params: Any) -> Any:
    with engine.connect() as connection:
        return connection.execute(text(sql), params).scalar()


def execute(engine: Engine, sql: str, **params: Any) -> None:
    with engine.begin() as connection:
        connection.execute(text(sql), params)
