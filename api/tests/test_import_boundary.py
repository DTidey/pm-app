"""The import-linter contracts of the policy boundary -- packet 008 AC12. No Docker.

ARCHITECTURE.md 4.5 "Boundary enforcement", POL-01, POL-02: only `pm.policy` and the module
`service.py` files import the protected tables. Each adversarial case copies the package,
adds one forbidden import, and runs `lint-imports` with the contracts of `pyproject.toml`.
Packet 010 AC11 adds the fourth contract: `pm` imports no ADR-0008 spike code.
"""

from __future__ import annotations

import os
import shutil
import subprocess  # nosec B404: runs the lint-imports tool of this virtual environment
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
PACKAGE = ROOT / "api" / "src" / "pm"
LINT_IMPORTS = Path(sys.executable).parent / "lint-imports"


def _lint(cwd: Path, python_path: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    if python_path is not None:
        env["PYTHONPATH"] = str(python_path)
    return subprocess.run(  # nosec B603: fixed arguments, no shell
        [str(LINT_IMPORTS), "--no-cache", "--no-logo"],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


# AC12: the contracts pass on the code
def test_contracts_kept() -> None:
    result = _lint(ROOT)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "4 kept, 0 broken" in result.stdout


# AC12 adversarial: one added import breaks the matching contract
@pytest.mark.parametrize(
    ("module", "line", "contract"),
    [
        (
            "modules/projects/router.py",
            "from pm.modules.projects.models import project",
            "Route modules import no table module and no SQLAlchemy",
        ),
        (
            "modules/teams/router.py",
            "import sqlalchemy",
            "Route modules import no table module and no SQLAlchemy",
        ),
        (
            "modules/users/router.py",
            "from pm.policy.models import disclosure_revision",
            "Only the policy and the module services import the protected tables",
        ),
        (
            "auth/sessions.py",
            "from pm.modules.teams.models import team_membership",
            "Only the policy and the module services import the protected tables",
        ),
        (
            "operator/dev_seed.py",
            "from pm.modules.projects.models import project",
            "Only the policy and the module services import the protected tables",
        ),
        (
            "db/engine.py",
            "from pm.modules.projects.models import project",
            "Only the policy and the module services import the protected tables",
        ),
        (
            "modules/users/router.py",
            "from sqlalchemy import select",
            "Route modules import no table module and no SQLAlchemy",
        ),
        (
            "policy/actor.py",
            "from pm.modules.projects import service",
            "The policy package does not depend on module services or routes",
        ),
        (
            "main.py",
            "import spike0008",
            "The pm package imports no spike code",
        ),
        (
            "modules/projects/service.py",
            "from spike0008.outbox import Event",
            "The pm package imports no spike code",
        ),
    ],
    ids=[
        "router-table",
        "router-sqlalchemy",
        "users-router",
        "auth",
        "operator",
        "db-beside-registry",
        "users-router-sqlalchemy",
        "policy",
        "main-spike",
        "service-spike",
    ],
)
def test_adversarial_forbidden_import_fails(
    tmp_path: Path, module: str, line: str, contract: str
) -> None:
    source = tmp_path / "src"
    shutil.copytree(PACKAGE, source / "pm", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "pyproject.toml", tmp_path / "pyproject.toml")
    target = source / "pm" / module
    target.write_text(f"{line}  # noqa\n" + target.read_text(encoding="utf-8"), encoding="utf-8")
    result = _lint(tmp_path, source)
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"{contract} BROKEN" in result.stdout
