"""The Docker rule for the container tests -- packet 003-local-stack (AC16)."""

from __future__ import annotations

import re

import container_support
import pytest
from container_support import (
    CLI_FAIL_REASON,
    CLI_SKIP_REASON,
    DAEMON_FAIL_REASON,
    DAEMON_SKIP_REASON,
    apply_gate,
    unique_name,
)

SKIPPED = pytest.skip.Exception
FAILED = pytest.fail.Exception


# AC16: without Docker the tests skip outside CI, with the reason that names the tests
@pytest.mark.parametrize(
    ("skip", "fail"), [(CLI_SKIP_REASON, CLI_FAIL_REASON), (DAEMON_SKIP_REASON, DAEMON_FAIL_REASON)]
)
def test_skip_outside_ci(skip: str, fail: str) -> None:
    with pytest.raises(SKIPPED, match="CI runs them"):
        apply_gate(False, {}, skip, fail)


# AC16: without Docker the tests fail when CI is set, to any value
@pytest.mark.parametrize("ci", ["true", "", "false"])
def test_fail_in_ci(ci: str) -> None:
    with pytest.raises(FAILED, match="but CI is set"):
        apply_gate(False, {"CI": ci}, DAEMON_SKIP_REASON, DAEMON_FAIL_REASON)


# AC16: with Docker the tests run
def test_run_with_docker() -> None:
    apply_gate(True, {"CI": "true"}, DAEMON_SKIP_REASON, DAEMON_FAIL_REASON)


# AC16 adversarial: a missing docker program counts as "not available", in CI too
def test_adversarial_missing_docker_program(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(container_support.shutil, "which", lambda name: None)
    assert container_support.compose_cli_available() is False
    with pytest.raises(FAILED, match="but CI is set"):
        container_support.require_docker_daemon({"CI": "1"})
    with pytest.raises(SKIPPED):
        container_support.require_compose_cli({})


# AC16: names are unique and valid for containers, networks and image repositories
def test_unique_names() -> None:
    names = {unique_name("api") for _ in range(100)}
    assert len(names) == 100
    assert all(re.fullmatch(r"pm-p003-test-api-[0-9a-f]{12}", name) for name in names)
