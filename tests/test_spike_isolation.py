"""The ADR-0008 spike stays outside the application -- packet 010 AC11, packet 014 AC9. No Docker.

The spike code and tests live in spikes/adr-0008/. Only `make spike-0008` runs them. `make test`
excludes them. Packet 104 (DEC-52.2) moves Procrastinate from the `spike` dependency group to the
runtime dependencies, so the group is gone.
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPIKE = ROOT / "spikes" / "adr-0008"
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def _spike_imports_pm(root: Path) -> list[str]:
    return [str(path) for path in sorted(root.rglob("*.py")) if "pm" in _imported_modules(path)]


def test_procrastinate_is_a_pinned_runtime_dependency() -> None:
    # Packet 104 (DEC-52.2): pinned exactly, in the runtime dependencies only.
    assert "procrastinate==3.12.0" in PYPROJECT["project"]["dependencies"]
    groups = PYPROJECT["dependency-groups"]
    assert "spike" not in groups
    assert not any(dep.startswith("procrastinate") for dep in groups["dev"])


def test_lock_holds_procrastinate_as_a_runtime_dependency() -> None:
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    assert '{ name = "procrastinate", specifier = "==3.12.0" }' in lock
    assert "spike = [" not in lock
    project = lock.split('name = "pm-app"', 1)[1].split("\n[[package]]", 1)[0]
    dependencies = project.split("[package.dev-dependencies]", 1)[0]
    assert '{ name = "procrastinate" }' in dependencies


def test_default_test_paths_exclude_the_spike() -> None:
    testpaths = PYPROJECT["tool"]["pytest"]["ini_options"]["testpaths"]
    assert testpaths == ["tests", "api/tests"]
    assert not any(path.startswith("spikes") for path in testpaths)


def test_make_target_runs_the_spike_tests() -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    target = makefile.split("\nspike-0008:\n", 1)[1].split("\n\n", 1)[0]
    assert "uv run pytest spikes/adr-0008/tests" in target
    assert "spike" not in makefile.split("\ntest:\n", 1)[1].split("\n\n", 1)[0]


# Packet 014 AC9: point 11 runs alone with its own target
def test_make_target_runs_point_11_alone() -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    target = makefile.split("\nspike-0008-v11:\n", 1)[1].split("\n\n", 1)[0]
    assert "uv run pytest spikes/adr-0008/tests/test_v11_check_before_send.py" in target


# Points 1-10 are the ADR-0008 validation points. Point 11 (packet 014) serves ARCHITECTURE.md 6.3.
def test_one_spike_test_module_per_validation_point() -> None:
    modules = sorted(path.name for path in (SPIKE / "tests").glob("test_v*.py"))
    assert [name[:8] for name in modules] == [f"test_v{n:02d}" for n in range(1, 12)]


def test_import_contract_forbids_spike_code_in_pm() -> None:
    contracts = PYPROJECT["tool"]["importlinter"]["contracts"]
    (contract,) = [c for c in contracts if c["name"] == "The pm package imports no spike code"]
    assert contract["type"] == "forbidden"
    assert contract["source_modules"] == ["pm"]
    assert set(contract["forbidden_modules"]) == {"spike0008", "spikes"}


# Packet 014 narrows the packet 010 rule: only the point 11 entitlement module imports pm, to call
# the real selector read-only. The direction pm -> spike stays forbidden (import-linter).
ENTITLEMENT = SPIKE / "spike0008" / "entitlement.py"


def test_only_the_entitlement_module_imports_pm() -> None:
    assert _spike_imports_pm(SPIKE) == [str(ENTITLEMENT)]


# The module imports only the read-side policy code: no write helper, no other table.
READ_SIDE = {"Action", "ProjectRecord", "authorize", "load_actor", "visible_projects", "project"}


def test_entitlement_module_imports_only_read_side_policy_code() -> None:
    assert _imported_names(ENTITLEMENT) == READ_SIDE


def _imported_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("pm.")
        for alias in node.names
    }


# AC11 adversarial: the scans catch a broken isolation
@pytest.mark.parametrize(
    "line",
    ["import pm", "from pm.policy import authorize", "import pm.db.engine as engine"],
    ids=["import", "from-import", "dotted-alias"],
)
def test_adversarial_spike_import_of_pm_detected(tmp_path: Path, line: str) -> None:
    (tmp_path / "bad.py").write_text(f"{line}\n", encoding="utf-8")
    assert _spike_imports_pm(tmp_path) == [str(tmp_path / "bad.py")]


def test_adversarial_relative_import_is_not_pm(tmp_path: Path) -> None:
    (tmp_path / "ok.py").write_text("from . import pm\nimport pmx\n", encoding="utf-8")
    assert _spike_imports_pm(tmp_path) == []
