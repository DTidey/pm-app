"""Sign-in routes of the BFF pattern (ARCHITECTURE.md 4.1).

`GET /auth/login`, `GET /auth/callback`, `POST /auth/logout` and `GET /auth/signed-out`.
The log gets fixed reason codes and profile IDs only, never a token, code, state or nonce
(SES-01 item 10).
"""

from __future__ import annotations

import logging
import secrets

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth import pages
from pm.auth.cookies import (
    LOGIN_COOKIE,
    LOGIN_COOKIE_SECONDS,
    SESSION_COOKIE,
    clear_cookie,
    set_cookie,
)
from pm.auth.identity import sign_in_profile
from pm.auth.login_requests import LoginRequest, start_login, take_login
from pm.auth.oidc import IdentityClaims, OidcClient, ProviderUnavailableError, SignInError
from pm.auth.sessions import SessionLimits, create_session, delete_session
from pm.auth.tokens import new_token, same, session_token_hash

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])

# RFC 7636: 43 to 128 characters. 48 random bytes give 64 URL-safe characters.
CODE_VERIFIER_BYTES = 48


def _engine(request: Request) -> AsyncEngine:
    engine: AsyncEngine = request.app.state.engine
    return engine


def _refused(reason: str, status_code: int) -> HTMLResponse:
    logger.warning("Sign-in refused: %s", reason)
    response = pages.sign_in_failed(status_code)
    clear_cookie(response, LOGIN_COOKIE)
    return response


@router.get("/login", response_class=RedirectResponse, status_code=302)
async def login(request: Request) -> Response:
    """Start the code flow with PKCE, state and nonce. Redirect to the provider."""
    oidc: OidcClient = request.app.state.oidc
    attempt = LoginRequest(
        state=new_token(),
        nonce=new_token(),
        code_verifier=secrets.token_urlsafe(CODE_VERIFIER_BYTES),
    )
    try:
        url = await oidc.authorization_url(attempt)
    except ProviderUnavailableError as exc:
        return _refused(exc.reason, 502)
    async with _engine(request).begin() as connection:
        handle = await start_login(connection, attempt)
    response = RedirectResponse(url, status_code=302)
    set_cookie(response, LOGIN_COOKIE, handle, max_age=LOGIN_COOKIE_SECONDS)
    return response


async def _validated_claims(
    request: Request, code: str | None, state: str | None, error: str | None
) -> IdentityClaims:
    handle = request.cookies.get(LOGIN_COOKIE)
    if not handle:
        raise SignInError("login_request_missing")
    async with _engine(request).begin() as connection:
        attempt = await take_login(connection, handle)
    if attempt is None:
        raise SignInError("login_request_unknown")
    if state is None or not same(state, attempt.state):
        raise SignInError("state_mismatch")
    if error is not None:
        raise SignInError("provider_error")
    if not code:
        raise SignInError("code_missing")
    oidc: OidcClient = request.app.state.oidc
    return await oidc.exchange(code, attempt)


@router.get("/callback", response_class=RedirectResponse, status_code=303)
async def callback(
    request: Request, code: str | None = None, state: str | None = None, error: str | None = None
) -> Response:
    """Validate the response, find or create the profile (ID-01) and start the session."""
    try:
        claims = await _validated_claims(request, code, state, error)
    except ProviderUnavailableError as exc:
        return _refused(exc.reason, 502)
    except SignInError as exc:
        return _refused(exc.reason, 400)
    limits: SessionLimits = request.app.state.session_limits
    previous = request.cookies.get(SESSION_COOKIE)
    async with _engine(request).begin() as connection:
        profile = await sign_in_profile(
            connection, claims.issuer, claims.subject, claims.name, claims.email
        )
        if previous:
            # Session fixation: a sign-in never continues an earlier session of this browser.
            await delete_session(connection, session_token_hash(previous))
        token = None if profile.suspended else await create_session(connection, profile.id, limits)
    if token is None:
        logger.warning("Sign-in refused: user %s is suspended", profile.id)
        response: Response = pages.suspended()
        clear_cookie(response, LOGIN_COOKIE)
        clear_cookie(response, SESSION_COOKIE)
        return response
    logger.info("Sign-in succeeded for user %s", profile.id)
    response = RedirectResponse("/", status_code=303)
    clear_cookie(response, LOGIN_COOKIE)
    set_cookie(response, SESSION_COOKIE, token)
    return response


@router.post("/logout", status_code=204)
async def logout(request: Request) -> Response:
    """Delete the session row and clear the cookie. The CSRF middleware checked the request."""
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        async with _engine(request).begin() as connection:
            await delete_session(connection, session_token_hash(token))
    response = Response(status_code=204)
    clear_cookie(response, SESSION_COOKIE)
    return response


@router.get("/signed-out", response_class=HTMLResponse)
async def signed_out() -> HTMLResponse:
    """The signed-out page. It needs no session and shows no user data."""
    return pages.signed_out()
