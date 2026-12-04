"""Secret values never reach exception text, tracebacks, repr() or logs -- packet 007, round 2.

AC24 (finding 3 and the general check of the review): SQLAlchemy bound parameters, the
exception chain of the OIDC client, and the repr of the objects that hold secrets.
"""

from __future__ import annotations

import ast
import logging
import traceback
import uuid
from pathlib import Path

import httpx2
import pytest
from fastapi import FastAPI
from sqlalchemy.exc import IntegrityError

from fake_issuer import FakeIssuer
from identity_support import Browser, identity_settings, start_login
from pm.auth import login_requests
from pm.auth.dependencies import CurrentSession
from pm.auth.login_requests import LoginRequest
from pm.auth.models import Role
from pm.auth.oidc import OidcClient, ProviderUnavailableError, SignInError
from pm.auth.sessions import ActiveSession

PM_SRC = Path(__file__).parents[1] / "src" / "pm"
ENGINE_FACTORIES = {"create_async_engine", "create_engine"}
SECRET_STATE = "state-secret-5d1f0c"
SECRET_VERIFIER = "verifier-secret-a83e44"
# A traceback quotes source lines, so the tests pass the code through this name.
SECRET_CODE = "code-secret-3b"


def _full_text(exc: BaseException) -> str:
    return "".join(traceback.format_exception(exc))


# AC24 (finding 3): a database error on an insert that carries secrets shows no bound value,
# neither in the exception text nor in the log
async def test_database_error_hides_parameters(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    monkeypatch.setattr(login_requests, "new_token", lambda: "fixed-handle")
    attempt = LoginRequest(state=SECRET_STATE, nonce="nonce-secret", code_verifier=SECRET_VERIFIER)
    async with app.state.engine.begin() as connection:
        await login_requests.start_login(connection, attempt)
    with pytest.raises(IntegrityError) as error:
        async with app.state.engine.begin() as connection:
            await login_requests.start_login(connection, attempt)
    text = _full_text(error.value) + "\n".join(r.getMessage() for r in caplog.records)
    assert "login_request" in text  # the statement is still there for diagnosis
    for secret in (SECRET_STATE, SECRET_VERIFIER, "nonce-secret"):
        assert secret not in text, secret


def _engines_without_hidden_parameters(root: Path) -> list[str]:
    found = []
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name not in ENGINE_FACTORIES:
                continue
            hidden = [
                k
                for k in node.keywords
                if k.arg == "hide_parameters"
                and isinstance(k.value, ast.Constant)
                and k.value.value is True
            ]
            if not hidden:
                found.append(f"{path.relative_to(root).as_posix()}:{node.lineno}")
    return found


# AC24 (finding 3): every engine in the application passes hide_parameters=True
def test_every_engine_hides_parameters() -> None:
    assert _engines_without_hidden_parameters(PM_SRC) == []


# AC24 adversarial: the scan finds a new engine that forgets the option
def test_adversarial_engine_without_hidden_parameters_detected(tmp_path: Path) -> None:
    (tmp_path / "new.py").write_text(
        "from sqlalchemy.ext.asyncio import create_async_engine\n"
        "engine = create_async_engine(url, pool_pre_ping=True)\n"
        "other = sqlalchemy.create_engine(url, hide_parameters=False)\n"
        "good = create_async_engine(url, hide_parameters=True)\n",
        encoding="utf-8",
    )
    assert sorted(_engines_without_hidden_parameters(tmp_path)) == ["new.py:2", "new.py:3"]


# AC24: repr() of the objects that hold secrets shows none of them
def test_repr_hides_secrets() -> None:
    attempt = LoginRequest(state=SECRET_STATE, nonce="n-secret", code_verifier=SECRET_VERIFIER)
    assert repr(attempt) == "LoginRequest()"
    active = ActiveSession(
        session_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        name="Ada",
        email=None,
        role=Role.PORTFOLIO_VIEWER,
    )
    current = CurrentSession(active, csrf_token="csrf-secret-77")
    assert "csrf-secret-77" not in repr(current)
    settings = identity_settings(oidc_client_secret="client-secret-91")
    assert "client-secret-91" not in repr(settings)
    assert "client-secret-91" not in str(settings.model_dump())


# AC24: a failing token exchange keeps no exception chain, so a traceback shows no URL, no
# provider text and no code
async def test_exchange_error_has_no_chain(issuer: FakeIssuer) -> None:
    def failing(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/token":
            body = request.content.decode()
            raise httpx2.ConnectError(f"connection lost while sending {body}", request=request)
        return issuer._handle(request)

    client = OidcClient(identity_settings(), transport=httpx2.MockTransport(failing))
    attempt = LoginRequest(state="s", nonce="n", code_verifier=SECRET_VERIFIER)
    with pytest.raises(ProviderUnavailableError) as error:
        await client.exchange(SECRET_CODE, attempt)
    assert error.value.__cause__ is None
    assert error.value.__suppress_context__ is True
    text = _full_text(error.value)
    for secret in (SECRET_CODE, SECRET_VERIFIER, "test-only-client-secret"):
        assert secret not in text, secret


# AC24: a provider error text in the token response is not kept either
async def test_token_error_response_has_no_chain(issuer: FakeIssuer) -> None:
    def refusing(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/token":
            return httpx2.Response(
                400, json={"error": "invalid_grant", "error_description": SECRET_CODE}
            )
        return issuer._handle(request)

    client = OidcClient(identity_settings(), transport=httpx2.MockTransport(refusing))
    attempt = LoginRequest(state="s", nonce="n", code_verifier="v")
    with pytest.raises(SignInError) as error:
        await client.exchange(SECRET_CODE, attempt)
    assert error.value.reason == "token_exchange_failed"
    assert SECRET_CODE not in _full_text(error.value)


# AC24: a refused callback logs one fixed line, never the query string values
async def test_refused_callback_logs_no_query(
    browser: Browser, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    await start_login(browser)
    await browser.send("GET", "/auth/callback", query="code=code-secret-3b&state=state-xyz")
    logged = "\n".join(r.getMessage() for r in caplog.records)
    assert "code-secret-3b" not in logged and "state-xyz" not in logged
