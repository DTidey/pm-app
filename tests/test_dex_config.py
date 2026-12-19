"""Development identity provider (Dex) -- packet 003-local-stack (AC11, LOCAL-01), packet 015 (AC2).

The static tests read `deploy/dex/config.dev.yaml` and the README. The container tests start
the pinned Dex image with that file, read the discovery document and sign in each user.
Packet 015: the Dex image entry point renders the file with gomplate. The port of the issuer and
of the redirect URI comes from PM_DEV_HTTPS_PORT, default 8443. Packet 066 (DEC-51): a set and
non-empty PM_DEV_PUBLIC_ORIGIN replaces https://pm.localhost:<port> in both values.
"""

from __future__ import annotations

import base64
import http.client
import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
import yaml
from container_support import (
    COMPOSE_FILE,
    answers,
    http_get,
    published_port,
    remove_container,
    require_docker_daemon,
    run,
    unique_name,
    wait_until,
)

CONFIG = Path("deploy/dex/config.dev.yaml").resolve()
ORIGIN = "https://pm.localhost:8443"
ISSUER = f"{ORIGIN}/dex"
CLIENT_ID = "pm-app-dev"
CLIENT_SECRET = "dev-only-client-secret"
REDIRECT_URI = f"{ORIGIN}/auth/callback"
PORT_TEMPLATE = '{{ getenv "PM_DEV_HTTPS_PORT" "8443" }}'
# Packet 066: the origin expression holds the port expression as its default.
ORIGIN_TEMPLATE = (
    '{{ getenv "PM_DEV_PUBLIC_ORIGIN" (print "https://pm.localhost:" (getenv "PM_DEV_HTTPS_PORT"'
    ' "8443")) }}'
)
CUSTOM_PORT = "18443"
PUBLIC_ORIGIN = "https://demo.example.org"
USERS = {
    "admin": "admin@example.invalid",
    "owner": "owner@example.invalid",
    "contributor": "contributor@example.invalid",
    "viewer": "viewer@example.invalid",
}


def render(text: str, port: str = "8443", public_origin: str = "") -> str:
    """The gomplate result for this file: the origin expression is its only template action.

    gomplate `getenv` gives the default for an unset or an empty variable.
    """
    assert text.count("{{") == text.count(ORIGIN_TEMPLATE), "another template action"
    return text.replace(ORIGIN_TEMPLATE, public_origin or f"https://pm.localhost:{port}")


def _config(port: str = "8443", public_origin: str = "") -> dict:
    return yaml.safe_load(render(CONFIG.read_text(encoding="utf-8"), port, public_origin))


def _password(username: str) -> str:
    return f"dev-only-{username}-password"


def _dex_image() -> str:
    services = yaml.safe_load(COMPOSE_FILE.read_text(encoding="utf-8"))["services"]
    return services["dex"]["image"]


# AC11 (LOCAL-01): one exact issuer, memory storage, one client with the callback redirect URI
def test_config_issuer_and_client() -> None:
    config = _config()
    assert config["issuer"] == ISSUER
    assert config["storage"] == {"type": "memory"}
    assert config["enablePasswordDB"] is True
    (client,) = config["staticClients"]
    assert client["id"] == CLIENT_ID
    assert client["secret"] == CLIENT_SECRET
    assert client["redirectURIs"] == [REDIRECT_URI]


# Packet 015 AC2: the port expression is in the issuer and in the redirect URI only. A custom
# port changes these two values and nothing else. Packet 066: inside the origin expression.
def test_config_port_template() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    lines = [line.strip() for line in text.splitlines() if "{{" in line]
    assert lines == [f"issuer: {ORIGIN_TEMPLATE}/dex", f"- {ORIGIN_TEMPLATE}/auth/callback"]
    assert ORIGIN_TEMPLATE.count(PORT_TEMPLATE.strip("{} ")) == 1
    custom = _config(CUSTOM_PORT)
    assert custom["issuer"] == f"https://pm.localhost:{CUSTOM_PORT}/dex"
    assert custom["staticClients"][0]["redirectURIs"] == [
        f"https://pm.localhost:{CUSTOM_PORT}/auth/callback"
    ]
    default = _config()
    default["issuer"] = custom["issuer"]
    default["staticClients"][0]["redirectURIs"] = custom["staticClients"][0]["redirectURIs"]
    assert default == custom


# Packet 066 AC7: the public origin replaces https://pm.localhost:<port> in the issuer and the
# redirect URI, and nothing else. An empty value gives the local origin.
def test_config_origin_template() -> None:
    public = _config(CUSTOM_PORT, PUBLIC_ORIGIN)
    assert public["issuer"] == f"{PUBLIC_ORIGIN}/dex"
    assert public["staticClients"][0]["redirectURIs"] == [f"{PUBLIC_ORIGIN}/auth/callback"]
    assert _config(public_origin="") == _config()
    default = _config()
    default["issuer"] = public["issuer"]
    default["staticClients"][0]["redirectURIs"] = public["staticClients"][0]["redirectURIs"]
    assert default == public


# Packet 015 AC2 adversarial: a second template action is detected
def test_adversarial_second_template_action_detected() -> None:
    changed = CONFIG.read_text(encoding="utf-8") + '\n# {{ getenv "HOME" }}\n'
    with pytest.raises(AssertionError, match="another template action"):
        render(changed)


# AC11: synthetic users with reserved `.invalid` emails and fixed, unique user IDs
def test_config_synthetic_users() -> None:
    users = _config()["staticPasswords"]
    assert {user["username"]: user["email"] for user in users} == USERS
    assert all(user["email"].endswith("@example.invalid") for user in users)
    ids = [user["userID"] for user in users]
    assert len(set(ids)) == len(ids)
    assert all(re.fullmatch(r"\$2[aby]\$10\$[./A-Za-z0-9]{53}", user["hash"]) for user in users)


# AC11: the file marks the values as development-only
def test_config_marked_development_only() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    assert text.startswith("# DEVELOPMENT ONLY (LOCAL-01).")
    assert "Development-only client secret." in text
    assert "Development-only passwords" in text


# AC11, AC15: the README documents the issuer, the origin, the users and their passwords
def test_readme_documents_dex() -> None:
    readme = Path("README.md").read_text(encoding="utf-8")
    for value in [ISSUER, ORIGIN, CLIENT_ID, CLIENT_SECRET, *USERS.values()]:
        assert f"`{value}`" in readme, value
    for username in USERS:
        assert f"`{_password(username)}`" in readme, username
    assert "development-only" in readme


def _start_dex(name: str, environment: tuple[str, ...] = ()) -> int:
    run(
        [
            *("docker", "run", "--detach", "--name", name, "--publish", "127.0.0.1::5556"),
            *environment,
            *("--volume", f"{CONFIG}:/etc/dex/config.yaml:ro", _dex_image()),
            *("dex", "serve", "/etc/dex/config.yaml"),
        ],
        timeout=600,
    )
    port = published_port(name, 5556)
    discovery = "/dex/.well-known/openid-configuration"
    wait_until(lambda: answers(lambda: http_get(port, discovery)), what="Dex")
    return port


@pytest.fixture(scope="module")
def dex() -> Iterator[int]:
    require_docker_daemon(os.environ)
    name = unique_name("dex")
    try:
        yield _start_dex(name)
    finally:
        remove_container(name)


# AC11: the discovery document of the running Dex names the documented issuer
def test_discovery_issuer(dex: int) -> None:
    response = http_get(dex, "/dex/.well-known/openid-configuration")
    assert response.status == 200
    document = json.loads(response.body)
    assert document["issuer"] == ISSUER
    assert document["authorization_endpoint"] == f"{ISSUER}/auth"


# Packet 066 AC7: the real gomplate step of the Dex image uses PM_DEV_PUBLIC_ORIGIN, also with a
# custom port. An empty value gives the local origin, as Compose forwards an unset variable.
@pytest.mark.parametrize(
    ("environment", "issuer"),
    [
        (("--env", f"PM_DEV_PUBLIC_ORIGIN={PUBLIC_ORIGIN}"), f"{PUBLIC_ORIGIN}/dex"),
        (
            (
                "--env",
                f"PM_DEV_HTTPS_PORT={CUSTOM_PORT}",
                "--env",
                f"PM_DEV_PUBLIC_ORIGIN={PUBLIC_ORIGIN}",
            ),
            f"{PUBLIC_ORIGIN}/dex",
        ),
        (("--env", "PM_DEV_PUBLIC_ORIGIN="), ISSUER),
    ],
    ids=["public", "public-custom-port", "empty"],
)
def test_discovery_issuer_public_origin(environment: tuple[str, ...], issuer: str) -> None:
    require_docker_daemon(os.environ)
    name = unique_name("dex-origin")
    try:
        port = _start_dex(name, environment)
        document = json.loads(http_get(port, "/dex/.well-known/openid-configuration").body)
    finally:
        remove_container(name)
    assert document["issuer"] == issuer
    assert document["authorization_endpoint"] == f"{issuer}/auth"


# Packet 015 AC2: the real gomplate step of the Dex image uses PM_DEV_HTTPS_PORT
def test_discovery_issuer_custom_port() -> None:
    require_docker_daemon(os.environ)
    name = unique_name("dex-port")
    try:
        port = _start_dex(name, ("--env", f"PM_DEV_HTTPS_PORT={CUSTOM_PORT}"))
        document = json.loads(http_get(port, "/dex/.well-known/openid-configuration").body)
    finally:
        remove_container(name)
    assert document["issuer"] == f"https://pm.localhost:{CUSTOM_PORT}/dex"
    assert document["authorization_endpoint"] == f"https://pm.localhost:{CUSTOM_PORT}/dex/auth"


def _local_path(location: str) -> str:
    """Dex writes issuer URLs into Location. The test reaches the same path on loopback."""
    parts = urlsplit(location)
    return parts.path + (f"?{parts.query}" if parts.query else "")


def _follow(port: int, path: str) -> tuple[str, str]:
    """Follow redirects inside Dex. Return the last Dex path and the first outside location."""
    for _ in range(5):
        response = http_get(port, path)
        location = response.headers.get("location")
        if response.status not in (302, 303) or location is None:
            return path, ""
        if location.startswith(REDIRECT_URI):
            return path, location
        path = _local_path(location)
    pytest.fail("too many redirects")


def sign_in(port: int, email: str, password: str) -> str | None:
    """Run the authorization code flow up to the callback. Return the code, or None."""
    query = urlencode(
        {
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "state": "p003-state",
        }
    )
    login_path, _ = _follow(port, f"/dex/auth?{query}")
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = urlencode({"login": email, "password": password})
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    connection.request("POST", login_path, body=body, headers=headers)
    response = connection.getresponse()
    response.read()
    location = response.getheader("location")
    connection.close()
    if response.status not in (302, 303) or location is None:
        return None
    _, callback = (
        ("", location)
        if location.startswith(REDIRECT_URI)
        else _follow(port, _local_path(location))
    )
    params = parse_qs(urlsplit(callback).query)
    assert params.get("state") == ["p003-state"]
    return params["code"][0]


def redeem(port: int, code: str) -> dict:
    """Exchange the code with the client secret. Return the ID token claims."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    credentials = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    body = urlencode(
        {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI}
    )
    headers = {
        "Authorization": f"Basic {credentials}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    connection.request("POST", "/dex/token", body=body, headers=headers)
    response = connection.getresponse()
    payload = json.loads(response.read())
    connection.close()
    assert response.status == 200, payload
    claims = payload["id_token"].split(".")[1]
    return json.loads(base64.urlsafe_b64decode(claims + "=" * (-len(claims) % 4)))


# AC11 (LOCAL-02 part): each user signs in with the README password and gets an ID token
@pytest.mark.parametrize("username", list(USERS))
def test_user_signs_in(dex: int, username: str) -> None:
    code = sign_in(dex, USERS[username], _password(username))
    assert code is not None
    claims = redeem(dex, code)
    assert claims["iss"] == ISSUER
    assert claims["aud"] == CLIENT_ID
    assert claims["email"] == USERS[username]
    assert claims["sub"]


# AC11 adversarial: a wrong password or another user's password gives no code
@pytest.mark.parametrize(
    ("email", "password"),
    [
        (USERS["admin"], "wrong-password"),
        (USERS["admin"], _password("viewer")),
        ("someone@example.org", _password("admin")),
    ],
    ids=["wrong", "other-users-password", "unknown-user"],
)
def test_adversarial_bad_password_refused(dex: int, email: str, password: str) -> None:
    assert sign_in(dex, email, password) is None
