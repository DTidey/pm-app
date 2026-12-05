"""Helpers for the container tests -- packet 003-local-stack (AC16).

The Docker rule is the packet 002 rule in `api/tests/docker_gate.py`: Docker present, run.
Docker missing and `CI` not set, skip with a clear reason. Docker missing and `CI` set, fail.
"""

from __future__ import annotations

import http.client
import importlib.util
import os
import re
import shutil
import socket
import ssl
import subprocess  # nosec B404 - the tests run the docker CLI with fixed arguments
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# Packet 007: production identity settings (placeholders). Without them the API refuses to
# start (LOCAL-01 start-up checks). As `docker run` arguments.
IDENTITY_ENV_ARGS = (
    *("--env", "PM_OIDC_ISSUER=https://issuer.example.invalid"),
    *("--env", "PM_OIDC_CLIENT_ID=pm-app"),
    *("--env", "PM_OIDC_CLIENT_SECRET=placeholder-secret"),
    *("--env", "PM_OIDC_REDIRECT_URI=https://pm.example.invalid/auth/callback"),
)
COMPOSE_FILE = ROOT / "deploy/compose/compose.yaml"
BUILD_TIMEOUT = 1800
RUN_TIMEOUT = 120

CLI_SKIP_REASON = (
    "The docker CLI with Compose v2 is not available, so the Compose configuration tests are "
    "skipped. CI runs them. Install Docker to run them locally."
)
CLI_FAIL_REASON = "The docker CLI with Compose v2 is not available, but CI is set."
DAEMON_SKIP_REASON = (
    "Docker is not available, so the image, proxy and Dex container tests are skipped. "
    "CI runs them. Start Docker to run them locally."
)
DAEMON_FAIL_REASON = "Docker is not available, but CI is set. The container tests must run in CI."


def _load_docker_gate():
    path = ROOT / "api/tests/docker_gate.py"
    spec = importlib.util.spec_from_file_location("p003_docker_gate", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


docker_gate = _load_docker_gate()


# The only variables that a `docker compose` child process gets. PM_* values in the shell
# override --env-file values in Compose interpolation, and COMPOSE_* values change the file,
# the project and the profiles. The Docker connection settings stay.
COMPOSE_ENV_KEEP = (
    "PATH",
    "HOME",
    "CI",
    "DOCKER_HOST",
    "DOCKER_CONTEXT",
    "DOCKER_CONFIG",
    "DOCKER_CERT_PATH",
    "DOCKER_TLS_VERIFY",
)


def compose_environment(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    source = os.environ if environ is None else environ
    return {name: source[name] for name in COMPOSE_ENV_KEEP if name in source}


def run(
    args: Sequence[str],
    timeout: int = RUN_TIMEOUT,
    check: bool = True,
    env: Mapping[str, str] | None = None,
):
    return subprocess.run(  # nosec B603 - fixed argument lists, no shell
        list(args),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=check,
        cwd=ROOT,
        env=None if env is None else dict(env),
    )


def compose_cli_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        version = run(["docker", "compose", "version"], check=False, env=compose_environment())
        return version.returncode == 0
    except OSError, subprocess.SubprocessError:
        return False


def apply_gate(available: bool, environ: Mapping[str, str], skip: str, fail: str) -> None:
    decision = docker_gate.docker_decision(available, environ)
    if decision == "skip":
        pytest.skip(skip)
    if decision == "fail":
        pytest.fail(fail)


def require_compose_cli(environ: Mapping[str, str]) -> None:
    apply_gate(compose_cli_available(), environ, CLI_SKIP_REASON, CLI_FAIL_REASON)


def require_docker_daemon(environ: Mapping[str, str]) -> None:
    available = shutil.which("docker") is not None and docker_gate.docker_available()
    apply_gate(available, environ, DAEMON_SKIP_REASON, DAEMON_FAIL_REASON)


def unique_name(purpose: str) -> str:
    """A lowercase name that no other test run uses, for containers, networks and tags."""
    return f"pm-p003-test-{purpose}-{uuid.uuid4().hex[:12]}"


def build_image(target: str, tag: str) -> None:
    run(["docker", "build", "--target", target, "--tag", tag, "."], timeout=BUILD_TIMEOUT)


def postgres_test_image() -> str:
    """The pinned PostgreSQL 17 test image (DEC-11). `api/tests/conftest.py` is the one source."""
    text = (ROOT / "api/tests/conftest.py").read_text(encoding="utf-8")
    match = re.search(r"^POSTGRES_IMAGE = \(\s*\"([^\"]+)\"\s*\)", text, re.M)
    assert match, "POSTGRES_IMAGE not found in api/tests/conftest.py"
    return match.group(1)


def remove_container(name: str) -> None:
    run(["docker", "rm", "--force", "--volumes", name], check=False)


def remove_network(name: str) -> None:
    run(["docker", "network", "rm", name], check=False)


def remove_image_tag(tag: str) -> None:
    run(["docker", "image", "rm", tag], check=False)


def published_port(container: str, port: int) -> int:
    output = run(["docker", "port", container, f"{port}/tcp"]).stdout
    return int(output.splitlines()[0].rsplit(":", 1)[1])


def wait_until(check: Callable[[], bool], timeout: float = 60, what: str = "condition") -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.5)
    pytest.fail(f"timed out after {timeout} s waiting for {what}")


def health_status(container: str) -> str:
    return run(["docker", "inspect", "-f", "{{.State.Health.Status}}", container]).stdout.strip()


def self_signed_cert(folder: Path, names: Sequence[str]) -> Path:
    """A throwaway certificate and key in `folder`, readable by the Nginx user (UID 101)."""
    folder.mkdir(mode=0o755, exist_ok=True)
    folder.chmod(0o755)
    alt_names = ",".join(f"IP:{n}" if n[0].isdigit() else f"DNS:{n}" for n in names)
    run(
        [
            *("openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256"),
            *("-noenc", "-days", "1", "-subj", f"/CN={names[0]}"),
            *("-addext", f"subjectAltName={alt_names}"),
            *("-keyout", str(folder / "key.pem"), "-out", str(folder / "cert.pem")),
        ]
    )
    (folder / "key.pem").chmod(0o644)
    return folder


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes


class _LoopbackHTTPS(http.client.HTTPSConnection):
    """Connect to 127.0.0.1, but send `host` in TLS SNI, in the certificate check and in Host."""

    def connect(self) -> None:
        sock = socket.create_connection(("127.0.0.1", self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def _request(connection: http.client.HTTPConnection, path: str, headers: Mapping[str, str]):
    connection.request("GET", path, headers=dict(headers))
    response = connection.getresponse()
    body = b"" if response.status == 101 else response.read()
    connection.close()
    return Response(response.status, {k.lower(): v for k, v in response.getheaders()}, body)


def https_get(
    port: int, host: str, path: str, cafile: Path, headers: Mapping[str, str] | None = None
) -> Response:
    context = ssl.create_default_context(cafile=str(cafile))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    connection = _LoopbackHTTPS(host, port, context=context, timeout=15)
    return _request(connection, path, headers or {})


def http_get(port: int, path: str, headers: Mapping[str, str] | None = None) -> Response:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    return _request(connection, path, headers or {})


def answers(get: Callable[[], Response]) -> bool:
    try:
        get()
    except OSError, http.client.HTTPException:
        return False
    return True
