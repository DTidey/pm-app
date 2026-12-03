"""Docker rule for the database tests -- packet 002-api-web-skeleton (AC7)."""

from __future__ import annotations

import pytest

import docker_gate
from docker_gate import FAIL_REASON, SKIP_REASON, docker_decision, require_docker


# AC7: run with Docker, skip without Docker outside CI, fail without Docker in CI
@pytest.mark.parametrize(
    ("available", "environ", "expected"),
    [
        (True, {}, "run"),
        (True, {"CI": "true"}, "run"),
        (False, {}, "skip"),
        (False, {"CI": "true"}, "fail"),
    ],
)
def test_docker_decision(available: bool, environ: dict[str, str], expected: str) -> None:
    assert docker_decision(available, environ) == expected


# AC7 adversarial: any CI value, also empty or "false", still fails without Docker
@pytest.mark.parametrize("value", ["", "false", "0"])
def test_adversarial_any_ci_value_fails(value: str) -> None:
    assert docker_decision(False, {"CI": value}) == "fail"


# AC7 adversarial: a lowercase `ci` variable is not `CI`
def test_adversarial_lowercase_ci_is_not_ci() -> None:
    assert docker_decision(False, {"ci": "true"}) == "skip"


# AC7: the fixture helper skips with the clear reason outside CI
def test_require_docker_skips_outside_ci(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(docker_gate, "docker_available", lambda: False)
    with pytest.raises(pytest.skip.Exception, match="Docker is not available"):
        require_docker({})
    assert "skipped" in SKIP_REASON


# AC7: the fixture helper fails in CI
def test_require_docker_fails_in_ci(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(docker_gate, "docker_available", lambda: False)
    with pytest.raises(pytest.fail.Exception, match="must run in CI"):
        require_docker({"CI": "true"})
    assert "CI is set" in FAIL_REASON


# AC7 adversarial: an unreachable Docker host counts as "not available", not as a crash
def test_adversarial_unreachable_docker_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_HOST", "unix:///nonexistent/pm-app-docker.sock")
    assert docker_gate.docker_available() is False
