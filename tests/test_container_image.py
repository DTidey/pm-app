"""The built images -- packet 003-local-stack (AC1, AC2, AC3).

The `images` fixture (tests/conftest.py) builds each Dockerfile target once with a unique tag.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

import pytest
from container_support import (
    IDENTITY_ENV_ARGS,
    answers,
    health_status,
    http_get,
    published_port,
    remove_container,
    run,
    unique_name,
    wait_until,
)

PASSWORD = "not-a-real-password-p003"
UNREACHABLE_URL = f"postgresql+psycopg://pm_app:{PASSWORD}@db.invalid:5432/pm?sslmode=require"


def _user(tag: str) -> str:
    return run(["docker", "image", "inspect", "-f", "{{.Config.User}}", tag]).stdout.strip()


# AC1: the application image runs as UID 10001. The other images run as fixed non-root users.
def test_image_user_is_not_root(images: dict[str, str]) -> None:
    assert _user(images["app"]) == "10001:10001"
    uid = run(["docker", "run", "--rm", "--entrypoint", "id", images["app"], "-u"]).stdout
    assert uid.strip() == "10001"
    assert _user(images["proxy"]) == "101:101"
    assert _user(images["proxy-dev"]) == "101:101"
    assert _user(images["web-dev"]) == "1000:1000"


FIND_FORBIDDEN = (
    "find / -xdev \\( -name node_modules -o -name '.env' -o -name '.env.*' "
    "-o -path /app/tests -o -path /app/api/tests -o -path /app/web -o -path /app/deploy "
    "-o -name '*.pem' -path '/app/*' \\) -print; "
    "for tool in uv uvx gcc cc make npm node; do command -v $tool; done; true"
)


# AC1: no .env file, no tests, no web sources, no node_modules and no build tools
def test_image_contents(images: dict[str, str]) -> None:
    result = run(
        ["docker", "run", "--rm", "--entrypoint", "sh", images["app"], "-c", FIND_FORBIDDEN]
    )
    assert result.stdout == "", result.stdout
    listing = run(["docker", "run", "--rm", "--entrypoint", "ls", images["app"], "-A", "/app"])
    assert listing.stdout.split() == [
        ".python-version",
        ".venv",
        "README.md",
        "api",
        "pyproject.toml",
        "uv.lock",
    ]
    owner = run(
        [
            "docker",
            "run",
            "--rm",
            "--entrypoint",
            "stat",
            images["app"],
            "-c",
            "%u",
            "/app/api/src/pm",
        ]
    )
    assert owner.stdout.strip() == "0", "the application user must not own the code"


# AC2: the real entry point in the image refuses an unknown command
# Packet 104: `worker` is a command now, so `workers` is the unknown one.
@pytest.mark.parametrize("args", [[], ["workers"], ["api"]], ids=["none", "unknown", "no-proxy-ip"])
def test_entrypoint_in_image_refuses(images: dict[str, str], args: list[str]) -> None:
    result = run(["docker", "run", "--rm", images["app"], *args], check=False)
    assert result.returncode == 64
    assert result.stderr.startswith("pm-entrypoint: ")


@pytest.fixture
def api_container(images: dict[str, str]) -> Iterator[str]:
    name = unique_name("api")
    try:
        run(
            [
                *("docker", "run", "--detach", "--name", name, "--publish", "127.0.0.1::8000"),
                *("--env", f"PM_DATABASE_URL={UNREACHABLE_URL}"),
                *("--env", "PM_FORWARDED_ALLOW_IPS=127.0.0.1"),
                *IDENTITY_ENV_ARGS,
                images["app"],
                "api",
            ]
        )
        yield name
    finally:
        remove_container(name)


# AC3 (packet 002 AC4, AC5): with no reachable database, /healthz is 200 and /readyz is 503
def test_api_health_without_database(api_container: str) -> None:
    port = published_port(api_container, 8000)
    wait_until(lambda: answers(lambda: http_get(port, "/healthz")), what="the API")
    health = http_get(port, "/healthz")
    assert (health.status, json.loads(health.body)) == (200, {"status": "ok"})
    ready = http_get(port, "/readyz")
    assert (ready.status, json.loads(ready.body)) == (503, {"status": "unavailable"})
    logs = run(["docker", "logs", api_container])
    assert PASSWORD not in logs.stdout + logs.stderr
    assert "GET /healthz" not in logs.stdout + logs.stderr, "no Uvicorn access log"


# AC3: the image HEALTHCHECK calls /healthz, so Docker reports the container healthy
def test_image_healthcheck_reports_healthy(api_container: str) -> None:
    wait_until(lambda: health_status(api_container) == "healthy", timeout=60, what="healthy")


# AC2 adversarial: `migrate` against an unreachable database fails and shows no password
def test_migrate_fails_without_database(images: dict[str, str]) -> None:
    name = unique_name("migrate")
    try:
        result = run(
            [
                *("docker", "run", "--name", name),
                *("--env", f"PM_MIGRATION_DATABASE_URL={UNREACHABLE_URL}"),
                images["app"],
                "migrate",
            ],
            check=False,
        )
    finally:
        remove_container(name)
    assert result.returncode != 0
    assert PASSWORD not in result.stdout + result.stderr
