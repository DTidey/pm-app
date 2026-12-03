"""When the database tests run, skip or fail.

Docker present: run. Docker missing and `CI` not set: skip with a clear reason.
Docker missing and `CI` set, to any value: fail, so CI never passes without the database tests.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Literal

import docker
import pytest
from docker.errors import DockerException

Decision = Literal["run", "skip", "fail"]

SKIP_REASON = (
    "Docker is not available, so the PostgreSQL 17 testcontainers tests are skipped. "
    "CI runs them. Start Docker to run them locally."
)
# requests errors (no daemon, bad socket) are OSError subclasses.
UNAVAILABLE_ERRORS = (DockerException, OSError)
FAIL_REASON = (
    "Docker is not available, but CI is set. The PostgreSQL 17 testcontainers tests must run in CI."
)


def docker_decision(available: bool, environ: Mapping[str, str]) -> Decision:
    if available:
        return "run"
    return "fail" if "CI" in environ else "skip"


def docker_available() -> bool:
    try:
        client = docker.from_env()
        try:
            client.ping()
        finally:
            client.close()
    except UNAVAILABLE_ERRORS:
        return False
    return True


def require_docker(environ: Mapping[str, str]) -> None:
    decision = docker_decision(docker_available(), environ)
    if decision == "skip":
        pytest.skip(SKIP_REASON)
    if decision == "fail":
        pytest.fail(FAIL_REASON)
