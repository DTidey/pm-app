"""Entry point of the application image -- packet 003-local-stack (AC2).

The script runs with stand-in `uvicorn` and `alembic` programs that print their arguments, so
the tests need no Docker. `test_container_image.py` runs the real script in the image.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess  # nosec B404
from pathlib import Path

import pytest

from pm.operator.__main__ import _parser

ENTRYPOINT = Path("deploy/app/entrypoint.sh").resolve()
SERVE = [
    "uvicorn",
    "--factory",
    "pm.main:create_app",
    "--host",
    "0.0.0.0",
    "--port",
    "8000",
    "--proxy-headers",
    "--forwarded-allow-ips",
    "172.30.103.10",
    "--no-access-log",
    "--ws-max-size",  # packet 027: the 16 KiB live message limit
    "16384",
]
API_ENV = {"PM_FORWARDED_ALLOW_IPS": "172.30.103.10", "PM_DATABASE_URL": "placeholder"}


@pytest.fixture
def fake_bin(tmp_path: Path) -> Path:
    for name in ("uvicorn", "alembic", "python"):
        program = tmp_path / name
        program.write_text(f'#!/bin/sh\nprintf "%s\\n" {name} "$@"\n', encoding="utf-8")
        program.chmod(0o755)
    return tmp_path


def _run(fake_bin: Path, args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess:
    shell = shutil.which("sh")
    assert shell is not None
    environ = {"PATH": f"{fake_bin}:/usr/bin:/bin", **env}
    return subprocess.run(  # nosec B603
        [shell, str(ENTRYPOINT), *args], capture_output=True, text=True, env=environ, timeout=30
    )


# AC2: `api` runs one Uvicorn worker with the proxy headers from the proxy address only
def test_api_command(fake_bin: Path) -> None:
    result = _run(fake_bin, ["api"], API_ENV)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [*SERVE, "--workers", "1"]


# AC2: `api-dev` reloads from the mounted source, in development only
def test_api_dev_command(fake_bin: Path) -> None:
    result = _run(fake_bin, ["api-dev"], {**API_ENV, "PM_ENVIRONMENT": "development"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [*SERVE, "--reload", "--reload-dir", "/app/api/src"]


# AC2: `migrate` runs Alembic with the configuration in the image
def test_migrate_command(fake_bin: Path) -> None:
    result = _run(fake_bin, ["migrate"], {"PM_MIGRATION_DATABASE_URL": "placeholder"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "alembic",
        "-c",
        "/app/api/alembic.ini",
        "upgrade",
        "head",
    ]


@pytest.mark.parametrize(
    ("args", "env", "message"),
    [
        ([], API_ENV, "expected a command"),
        (["workers"], API_ENV, "unknown command 'workers'"),
        (["API"], API_ENV, "unknown command 'API'"),
        (["api", "--workers", "4"], API_ENV, "expected exactly one command"),
        (["api"], {}, "PM_FORWARDED_ALLOW_IPS is not set"),
        (["api"], {"PM_FORWARDED_ALLOW_IPS": ""}, "PM_FORWARDED_ALLOW_IPS is not set"),
        (["api"], {"PM_FORWARDED_ALLOW_IPS": "*"}, "not '*'"),
        (["api"], {"PM_FORWARDED_ALLOW_IPS": "172.30.103.10,*"}, "not '*'"),
        (
            ["api"],
            {**API_ENV, "PM_MIGRATION_DATABASE_URL": "placeholder"},
            "must not receive the migration URL",
        ),
        (
            ["api"],
            {**API_ENV, "PM_MIGRATION_DATABASE_URL": ""},
            "must not receive the migration URL",
        ),
        (["api-dev"], API_ENV, "api-dev needs PM_ENVIRONMENT=development"),
        (
            ["api-dev"],
            {**API_ENV, "PM_ENVIRONMENT": "production"},
            "api-dev needs PM_ENVIRONMENT=development",
        ),
        (
            ["api-dev"],
            {**API_ENV, "PM_ENVIRONMENT": "development", "PM_MIGRATION_DATABASE_URL": "x"},
            "must not receive the migration URL",
        ),
    ],
    ids=[
        "no-command",
        "unknown",
        "upper-case",
        "extra-arguments",
        "no-forwarded-ips",
        "empty-forwarded-ips",
        "trust-all",
        "trust-all-in-list",
        "api-with-migration-url",
        "api-with-empty-migration-url",
        "api-dev-no-environment",
        "api-dev-in-production",
        "api-dev-with-migration-url",
    ],
)
def test_refused(fake_bin: Path, args: list[str], env: dict[str, str], message: str) -> None:
    result = _run(fake_bin, args, env)
    assert result.returncode == 64
    assert result.stdout == "", "the server must not start"
    assert result.stderr.startswith("pm-entrypoint: ")
    assert message in result.stderr


# AC2: the script is POSIX sh, exits on errors and is executable in the image (COPY --chmod)
def test_script_header() -> None:
    lines = ENTRYPOINT.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "#!/bin/sh"
    assert "set -eu" in lines
    assert os.access(ENTRYPOINT, os.R_OK)


# Packet 007 AC17: the operator commands pass their arguments to python -m pm.operator
@pytest.mark.parametrize(
    "args",
    [
        ["admin-bootstrap", "--issuer", "https://example.okta.com", "--subject", "00u1"],
        ["sessions-purge"],
        ["dev-seed"],
        ["admin-bootstrap", "--subject", "a b; echo injected"],
        ["notifications-purge"],  # packet 031 (DEC-45.17)
        ["fixture-scale", "--seed", "46", "--divisor", "10"],  # packet 046 (DEC-47.9)
    ],
    ids=[
        "bootstrap",
        "purge",
        "dev-seed",
        "argument-with-spaces",
        "notifications-purge",
        "fixture-scale",
    ],
)
def test_operator_commands(fake_bin: Path, args: list[str]) -> None:
    result = _run(fake_bin, args, {"PM_MIGRATION_DATABASE_URL": "placeholder"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["python", "-m", "pm.operator", *args]


def _operator_subcommands() -> set[str]:
    """The subcommands of `pm.operator`, from its argument parser."""
    (actions,) = [a for a in _parser()._actions if isinstance(a, argparse._SubParsersAction)]
    return set(actions.choices)


# Packet 031 round 3: every subcommand of `pm.operator` reaches it through the image entry point,
# and the usage text names it. A new operator command without an entry here fails.
def test_every_operator_command_is_dispatched(fake_bin: Path) -> None:
    script = ENTRYPOINT.read_text(encoding="utf-8")
    (usage,) = [line for line in script.splitlines() if line.startswith("COMMANDS=")]
    commands = _operator_subcommands()
    assert "notifications-purge" in commands
    for command in sorted(commands):
        assert command in usage, command
        result = _run(fake_bin, [command], {"PM_MIGRATION_DATABASE_URL": "placeholder"})
        assert result.stdout.splitlines()[:3] == ["python", "-m", "pm.operator"], command


# Packet 104 AC8: `worker` runs the Procrastinate worker and the relay, `python -m pm.worker`
def test_worker_command(fake_bin: Path) -> None:
    result = _run(fake_bin, ["worker"], {"PM_DATABASE_URL": "placeholder"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["python", "-m", "pm.worker"]


# Packet 104 AC8 adversarial: the worker refuses the migration URL (OI-12) and extra arguments
@pytest.mark.parametrize(
    ("args", "env", "message"),
    [
        (["worker"], {"PM_MIGRATION_DATABASE_URL": "x"}, "must not receive the migration URL"),
        (["worker"], {"PM_MIGRATION_DATABASE_URL": ""}, "must not receive the migration URL"),
        (["worker", "--queues", "exports"], {}, "expected exactly one command"),
    ],
    ids=["migration-url", "empty-migration-url", "extra-arguments"],
)
def test_adversarial_worker_refused(
    fake_bin: Path, args: list[str], env: dict[str, str], message: str
) -> None:
    result = _run(fake_bin, args, env)
    assert result.returncode == 64
    assert message in result.stderr
    assert result.stdout == ""
