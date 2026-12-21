"""End-to-end sign-in through the pinned Dex image -- packet 007-identity-sessions.

AC21 (LOCAL-01, LOCAL-02, ID-01). The test starts Dex with `deploy/dex/config.dev.yaml`, runs
`dev-seed`, then signs in each synthetic user: the Dex login form, the callback, the session
cookie and `/api/v1/me`. The API reaches Dex through a transport that sends the issuer URL
`https://pm.localhost:8443/dex` to the container on loopback. Nothing else changes: the real
discovery document, the real JWK set and the real signed ID tokens of Dex.

Packet 066 (DEC-51): the same flow with a Dex that has the public origin
`https://demo.example.org`, and an API whose issuer, callback and allowed origin use it.

The Docker rule of packet 002 applies: skip without Docker, fail in CI without Docker.
"""

from __future__ import annotations

import asyncio
import http.client
import os
import subprocess  # nosec B404 - the test runs the docker CLI with fixed arguments
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import httpx2
import pytest
import yaml
from fastapi import FastAPI
from sqlalchemy import Engine

from docker_gate import require_docker
from identity_support import USER_MARKER, Browser, callback, identity_settings, scalar
from pm.auth.oidc import OidcClient
from pm.config import RuntimeSettings
from pm.main import create_app
from pm.operator.__main__ import main
from pm.operator.access_fixture import EXPECTED_VISIBLE, PROJECTS
from pm.operator.demo_fixture import KIOSK, WAREHOUSE, WEBSITE
from pm.operator.dev_seed import DEV_USERS, DEX_ISSUER

ROOT = Path(__file__).parents[2]
DEX_CONFIG = ROOT / "deploy/dex/config.dev.yaml"
COMPOSE_FILE = ROOT / "deploy/compose/compose.yaml"
REDIRECT_URI = "https://pm.localhost:8443/auth/callback"
PUBLIC_ORIGIN = "https://demo.example.org"
PUBLIC_ISSUER = f"{PUBLIC_ORIGIN}/dex"
PUBLIC_REDIRECT_URI = f"{PUBLIC_ORIGIN}/auth/callback"


def _docker(*args: str, timeout: int = 600) -> str:
    result = subprocess.run(  # nosec B603 B607 - fixed docker CLI arguments
        ["docker", *args], capture_output=True, text=True, timeout=timeout, check=True
    )
    return result.stdout


def _run_dex(*environment: str) -> Iterator[int]:
    require_docker(os.environ)
    image = yaml.safe_load(COMPOSE_FILE.read_text(encoding="utf-8"))["services"]["dex"]["image"]
    name = f"pm-p007-test-dex-{uuid.uuid4().hex[:12]}"
    try:
        _docker(
            *("run", "--detach", "--name", name, "--publish", "127.0.0.1::5556", *environment),
            *("--volume", f"{DEX_CONFIG}:/etc/dex/config.yaml:ro", image),
            *("dex", "serve", "/etc/dex/config.yaml"),
        )
        port = int(_docker("port", name, "5556/tcp").splitlines()[0].rsplit(":", 1)[1])
        _wait_for_discovery(port)
        yield port
    finally:
        subprocess.run(  # nosec B603 B607
            ["docker", "rm", "--force", "--volumes", name], capture_output=True, check=False
        )


@pytest.fixture(scope="module")
def dex_port() -> Iterator[int]:
    yield from _run_dex()


@pytest.fixture(scope="module")
def public_dex_port() -> Iterator[int]:
    yield from _run_dex("--env", f"PM_DEV_PUBLIC_ORIGIN={PUBLIC_ORIGIN}")


def _get(port: int, path: str) -> http.client.HTTPResponse:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    connection.request("GET", path)
    response = connection.getresponse()
    response.read()
    return response


def _wait_for_discovery(port: int) -> None:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            if _get(port, "/dex/.well-known/openid-configuration").status == 200:
                return
        except OSError:
            pass
        time.sleep(0.5)
    pytest.fail("Dex did not start within 60 seconds")


class LoopbackTransport(httpx2.AsyncBaseTransport):
    """Sends requests for the Dex issuer URL to the Dex container on loopback."""

    def __init__(self, port: int, issuer: str = DEX_ISSUER) -> None:
        self._port = port
        self._issuer = issuer
        self._inner = httpx2.AsyncHTTPTransport()

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        url = str(request.url)
        assert url.startswith(self._issuer + "/"), url
        await request.aread()
        headers = [(k, v) for k, v in request.headers.raw if k.lower() != b"host"]
        forwarded = httpx2.Request(
            request.method,
            f"http://127.0.0.1:{self._port}/dex" + url.removeprefix(self._issuer),
            headers=headers,
            content=request.content,
        )
        return await self._inner.handle_async_request(forwarded)

    async def aclose(self) -> None:
        await self._inner.aclose()


def _local(location: str) -> str:
    parts = urlsplit(location)
    return parts.path + (f"?{parts.query}" if parts.query else "")


def dex_login(
    port: int,
    authorization_url: str,
    email: str,
    password: str,
    redirect_uri: str = REDIRECT_URI,
) -> dict[str, str]:
    """The browser part at Dex: open the login form, post it, return the callback parameters."""
    path = _local(authorization_url)
    for _ in range(5):
        response = _get(port, path)
        location = response.getheader("location")
        if response.status not in (302, 303) or location is None:
            break
        path = _local(location)
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = urlencode({"login": email, "password": password})
    connection.request(
        "POST", path, body=body, headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    response = connection.getresponse()
    response.read()
    location = response.getheader("location") or ""
    for _ in range(5):
        if location.startswith(redirect_uri):
            break
        follow = _get(port, _local(location))
        location = follow.getheader("location") or ""
    assert location.startswith(redirect_uri), "Dex did not redirect to the callback"
    query = urlsplit(location).query
    return dict(item.split("=", 1) for item in query.split("&"))


@pytest.fixture
async def dex_app(
    dex_port: int, identity_urls: tuple[str, str], clean_identity: Engine
) -> AsyncIterator[FastAPI]:
    identity = identity_settings(
        identity_mode="development",
        oidc_issuer=DEX_ISSUER,
        oidc_client_id="pm-app-dev",
        oidc_client_secret="dev-only-client-secret",
        oidc_redirect_uri=REDIRECT_URI,
    )
    app = create_app(RuntimeSettings(database_url=identity_urls[1]), identity)
    app.state.oidc = OidcClient(identity, transport=LoopbackTransport(dex_port))
    yield app
    await app.state.engine.dispose()


EXPECTED_ROLES = {name: role.value for name, (_user_id, role) in DEV_USERS.items()}


# AC21 (LOCAL-01, LOCAL-02): after dev-seed, each synthetic user signs in through Dex and has
# the seeded role. The seeded (issuer, subject) pairs match the real Dex tokens, because a
# mismatch would create a new Portfolio viewer profile instead.
# Packet 008 AC13: each user then sees the projects of the access fixture.
async def test_sign_in_through_dex_as_each_role(
    dex_app: FastAPI,
    dex_port: int,
    identity_urls: tuple[str, str],
    clean_identity: Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", identity_urls[0])
    monkeypatch.setenv("PM_ENVIRONMENT", "development")
    monkeypatch.setenv("PM_OIDC_ISSUER", DEX_ISSUER)
    assert await asyncio.to_thread(main, ["dev-seed"]) == 0
    for username, role in EXPECTED_ROLES.items():
        browser = Browser(dex_app)
        login = await browser.send("GET", "/auth/login")
        assert login.status == 302
        location = login.header("location") or ""
        assert location.startswith(f"{DEX_ISSUER}/auth?")
        params = await asyncio.to_thread(
            dex_login,
            dex_port,
            location,
            f"{username}@example.invalid",
            f"dev-only-{username}-password",
        )
        result = await callback(browser, params)
        assert result.status == 303, result.body
        assert browser.session_token is not None
        me = (await browser.me()).json()
        assert (me["name"], me["email"], me["role"]) == (
            username,
            f"{username}@example.invalid",
            role,
        )
        projects = (await browser.send("GET", "/api/v1/projects", headers=USER_MARKER)).json()
        # Packet 012: dev-seed adds the demo projects after the access fixture. Packet 072: every
        # user also sees the Completed demo project Kiosk rollout.
        demo = [WEBSITE, KIOSK] if role == "portfolio_viewer" else [WEBSITE, WAREHOUSE, KIOSK]
        assert [item["name"] for item in projects["items"]] == [
            fixture.name for fixture in PROJECTS if fixture.name in EXPECTED_VISIBLE[username]
        ] + demo
        assert (
            await browser.logout(me["csrf_token"], origin="https://pm.localhost:8443")
        ).status == 204
    assert scalar(clean_identity, 'SELECT count(*) FROM "user"') == len(DEV_USERS)


# AC21: a wrong Dex password gives no callback, so no profile and no session
async def test_wrong_password_gives_no_session(
    dex_app: FastAPI, dex_port: int, clean_identity: Engine
) -> None:
    browser = Browser(dex_app)
    location = (await browser.send("GET", "/auth/login")).header("location") or ""
    with pytest.raises(AssertionError, match="did not redirect"):
        await asyncio.to_thread(
            dex_login, dex_port, location, "admin@example.invalid", "wrong-password"
        )
    assert scalar(clean_identity, 'SELECT count(*) FROM "user"') == 0
    assert scalar(clean_identity, "SELECT count(*) FROM session") == 0


@pytest.fixture
async def public_dex_app(
    public_dex_port: int, identity_urls: tuple[str, str], clean_identity: Engine
) -> AsyncIterator[FastAPI]:
    identity = identity_settings(
        environment="development",
        identity_mode="development",
        dev_public_origin=PUBLIC_ORIGIN,
        oidc_issuer=PUBLIC_ISSUER,
        oidc_client_id="pm-app-dev",
        oidc_client_secret="dev-only-client-secret",
        oidc_redirect_uri=PUBLIC_REDIRECT_URI,
    )
    assert identity.allowed_origin == PUBLIC_ORIGIN
    app = create_app(RuntimeSettings(database_url=identity_urls[1]), identity)
    app.state.oidc = OidcClient(
        identity, transport=LoopbackTransport(public_dex_port, PUBLIC_ISSUER)
    )
    yield app
    await app.state.engine.dispose()


# Packet 066 AC5, AC6 (DEC-51): with the public origin, dev-seed accepts the public issuer, and
# each synthetic user signs in through the public Dex issuer with the seeded role. The session
# cookie is a __Host- cookie without Domain. The Origin check accepts the public origin only.
async def test_sign_in_through_public_dex(
    public_dex_app: FastAPI,
    public_dex_port: int,
    identity_urls: tuple[str, str],
    clean_identity: Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", identity_urls[0])
    monkeypatch.setenv("PM_ENVIRONMENT", "development")
    monkeypatch.setenv("PM_OIDC_ISSUER", PUBLIC_ISSUER)
    monkeypatch.setenv("PM_DEV_PUBLIC_ORIGIN", PUBLIC_ORIGIN)
    assert await asyncio.to_thread(main, ["dev-seed"]) == 0
    for username, role in EXPECTED_ROLES.items():
        browser = Browser(public_dex_app)
        login = await browser.send("GET", "/auth/login")
        location = login.header("location") or ""
        assert location.startswith(f"{PUBLIC_ISSUER}/auth?")
        assert "redirect_uri=https%3A%2F%2Fdemo.example.org%2Fauth%2Fcallback" in location
        params = await asyncio.to_thread(
            dex_login,
            public_dex_port,
            location,
            f"{username}@example.invalid",
            f"dev-only-{username}-password",
            PUBLIC_REDIRECT_URI,
        )
        result = await callback(browser, params)
        assert result.status == 303, result.body
        cookie = result.set_cookies()["__Host-session"].lower()
        assert "secure" in cookie and "path=/" in cookie and "domain" not in cookie
        me = (await browser.me()).json()
        assert (me["name"], me["role"]) == (username, role)
        local = await browser.logout(me["csrf_token"], origin="https://pm.localhost:8443")
        assert local.status == 403
        assert (await browser.logout(me["csrf_token"], origin=PUBLIC_ORIGIN)).status == 204
    issuers = scalar(clean_identity, "SELECT string_agg(DISTINCT okta_issuer, ',') FROM \"user\"")
    assert issuers == PUBLIC_ISSUER
