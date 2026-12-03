"""CI, Dependabot, tooling and line-ending configuration.

Packet 001-adopt-spec-first-workflow, extended by packet 002-api-web-skeleton.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(".github/workflows")
MAKE_TARGETS = ["sync", "lint", "test", "security", "precommit"]
GITATTRIBUTES = [
    "* text=auto eol=lf",
    "docs/requirements/*.md -text",
    "docs/ARCHITECTURE.md -text",
    "docs/adr/*.md -text",
    "docs/reviews/** -text",
    "docs/STE-CHECKLIST.md -text",
    "history/** -text",
    "*.diff -text",
]


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _trigger(workflow: dict) -> dict:
    # PyYAML (YAML 1.1) loads the bare key `on` as boolean True.
    return workflow.get("on", workflow.get(True))


def _uses(steps: list[dict]) -> list[str]:
    return [step["uses"] for step in steps if "uses" in step]


def _runs(steps: list[dict]) -> list[str]:
    return [step["run"].strip() for step in steps if "run" in step]


# AC5 (packet 001), packet 002 AC12: job `test`, read-only permissions, Node 22 from
# web/.nvmrc and the required step order
def test_ci_workflow_shape() -> None:
    workflow = _load(WORKFLOWS / "ci.yml")
    assert workflow["name"] == "CI"
    assert set(_trigger(workflow)) == {"pull_request", "push"}
    assert _trigger(workflow)["push"] == {"branches": ["main"]}
    assert workflow["permissions"] == {"contents": "read"}
    assert list(workflow["jobs"]["test"]) == ["runs-on", "steps"], "the job must not set a name"
    assert list(workflow["jobs"]) == ["test"]
    steps = workflow["jobs"]["test"]["steps"]
    assert _uses(steps) == [
        "actions/checkout@v7",
        "astral-sh/setup-uv@v10.4.1",
        "actions/setup-node@v7",
    ]
    assert steps[0]["with"] == {"fetch-depth": 0}
    (node,) = [step for step in steps if step.get("uses") == "actions/setup-node@v7"]
    assert node["with"] == {
        "node-version-file": "web/.nvmrc",
        "cache": "npm",
        "cache-dependency-path": "web/package-lock.json",
    }
    assert _runs(steps) == [
        "make sync",
        "uv run python .github/scripts/validate_pr.py",
        "make lint",
        "make security",
        "make test",
    ]
    (validate,) = [step for step in steps if "validate_pr.py" in step.get("run", "")]
    assert validate["if"] == "github.event_name == 'pull_request'"


def _pull_request_types(workflow: dict) -> list[str]:
    """The activity types that start the workflow. GitHub's default omits `edited`."""
    config = _trigger(workflow)["pull_request"] or {}
    return config.get("types") or ["opened", "synchronize", "reopened"]


# AC5: CI runs again when the PR body changes, so an unchecked AC turns the check red
def test_ci_pull_request_types_include_edited() -> None:
    workflow = _load(WORKFLOWS / "ci.yml")
    assert _trigger(workflow)["pull_request"] == {
        "types": ["opened", "edited", "synchronize", "reopened"]
    }
    assert "edited" in _pull_request_types(workflow)


# AC5 adversarial: a bare `pull_request:` trigger (default types) does not rerun on body edits
def test_adversarial_ci_default_pull_request_types_miss_edited() -> None:
    workflow = _load(WORKFLOWS / "ci.yml")
    _trigger(workflow)["pull_request"] = None
    assert "edited" not in _pull_request_types(workflow)


# AC5: the job name gives the check names `analyze (actions)`, `analyze (python)` and
# `analyze (javascript-typescript)`. A bare `analyze` with a matrix reports
# `analyze (actions, none)`.
def test_codeql_job_name_is_language_only() -> None:
    job = _load(WORKFLOWS / "codeql.yml")["jobs"]["analyze"]
    assert job["name"] == "analyze (${{ matrix.language }})"


# AC5 (packet 001), packet 002 AC13: CodeQL analyses actions, python and
# javascript-typescript, all with build-mode none and no autobuild step
def test_codeql_workflow_shape() -> None:
    workflow = _load(WORKFLOWS / "codeql.yml")
    job = workflow["jobs"]["analyze"]
    assert job["strategy"]["matrix"]["include"] == [
        {"language": "actions", "build-mode": "none"},
        {"language": "python", "build-mode": "none"},
        {"language": "javascript-typescript", "build-mode": "none"},
    ]
    assert "Packet 002" not in (WORKFLOWS / "codeql.yml").read_text(encoding="utf-8")
    uses = _uses(job["steps"])
    assert "github/codeql-action/init@v4" in uses
    assert "github/codeql-action/analyze@v4" in uses
    assert not any("autobuild" in item for item in uses)
    assert set(_trigger(workflow)) == {"push", "pull_request", "schedule"}


# AC5: the PR title check job name matches the required status check
def test_pr_title_workflow_job_name() -> None:
    workflow = _load(WORKFLOWS / "pr-title-check.yml")
    assert workflow["jobs"]["main"]["name"] == "Validate PR title"
    assert list(_trigger(workflow)) == ["pull_request"]


# AC7 (packet 001), packet 002 AC14: Dependabot watches uv, GitHub Actions and npm in /web,
# weekly, with the agreed label and limit
def test_dependabot_config() -> None:
    updates = _load(Path(".github/dependabot.yml"))["updates"]
    assert [(u["package-ecosystem"], u["directory"]) for u in updates] == [
        ("uv", "/"),
        ("github-actions", "/"),
        ("npm", "/web"),
    ]
    for update in updates:
        assert update["schedule"] == {"interval": "weekly"}
        assert update["labels"] == ["dependencies"]
        assert update["open-pull-requests-limit"] == 10


# AC7 (packet 001), packet 002 AC8: pinned Python 3.14 and runtime libraries, the dev group,
# the ruff settings and mypy strict on api/
def test_pyproject_tooling() -> None:
    data = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["requires-python"] == ">=3.14,<3.15"
    assert Path(".python-version").read_text(encoding="utf-8") == "3.14.10\n"
    assert data["project"]["dependencies"] == [
        "alembic==1.20.1",
        "fastapi==0.165.1",
        "psycopg[binary]==3.3.9",
        "pydantic==2.14.4",
        "pydantic-settings==2.16.4",
        "sqlalchemy[asyncio]==2.0.58",
        "uvicorn==0.55.0",
    ]
    dev = set(data["dependency-groups"]["dev"])
    assert {"pytest", "ruff", "bandit", "pip-audit"} <= dev
    assert {"mypy", "pytest-asyncio", "testcontainers[postgres]"} <= dev
    assert data["tool"]["ruff"]["line-length"] == 100
    assert data["tool"]["ruff"]["lint"]["select"] == ["E", "F", "I", "B", "UP"]
    assert data["tool"]["mypy"]["strict"] is True
    assert data["tool"]["mypy"]["files"] == ["api/src", "api/tests"]
    assert data["tool"]["uv"]["build-backend"] == {"module-name": "pm", "module-root": "api/src"}
    assert data["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests", "api/tests"]
    assert Path("uv.lock").is_file()


# Packet 002 AC3 adversarial: only libraries named in ARCHITECTURE.md 3.2 are runtime deps
def test_adversarial_runtime_dependencies_are_named_libraries() -> None:
    data = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    names = {re.split(r"[\[=<>]", dep)[0] for dep in data["project"]["dependencies"]}
    named = {"alembic", "fastapi", "psycopg", "pydantic", "pydantic-settings", "sqlalchemy"}
    assert names == named | {"uvicorn"}
    assert "httpx" not in Path("uv.lock").read_text(encoding="utf-8")


def _recipes(text: str) -> dict[str, list[str]]:
    """Map each Makefile target to its recipe lines, with continuation lines joined."""
    recipes: dict[str, list[str]] = {}
    current: list[str] = []
    for line in text.replace("\\\n", " ").splitlines():
        match = re.match(r"^([a-z]+):", line)
        if match:
            current = recipes.setdefault(match.group(1), [])
        elif line.startswith("\t"):
            current.append(" ".join(line.split()))
    return recipes


# AC7 (packet 001), packet 002 AC8, AC10, AC11: the targets cover api/ and web/ in order
def test_makefile_targets() -> None:
    text = Path("Makefile").read_text(encoding="utf-8")
    targets = re.findall(r"^([a-z]+):", text, flags=re.MULTILINE)
    assert targets == MAKE_TARGETS
    assert "-o pipefail" in text, "a failed `uv export` must fail `make security`"
    assert _recipes(text) == {
        "sync": ["uv sync --locked", "npm --prefix web ci"],
        "lint": [
            "uv run ruff check .",
            "uv run ruff format --check .",
            "uv run mypy",
            "npm --prefix web run typecheck",
        ],
        "test": [
            "uv run pytest",
            "npm --prefix web test",
            "npm --prefix web run build",
            "npm --prefix web run check:no-eval",
        ],
        "security": [
            "uv run bandit -q -r .github/scripts api/src",
            "uv export --locked --format requirements-txt --no-hashes --no-emit-project"
            " | uv run pip-audit --no-deps --disable-pip -r /dev/stdin",
            "npm --prefix web audit --omit=dev --audit-level=high",
        ],
        "precommit": ["uv run pre-commit run --all-files"],
    }


# Packet 002 AC10 adversarial: the eval check runs after the build, so it never checks a stale
# or missing bundle without failing
def test_adversarial_eval_check_follows_build() -> None:
    test_recipe = _recipes(Path("Makefile").read_text(encoding="utf-8"))["test"]
    build = test_recipe.index("npm --prefix web run build")
    assert test_recipe.index("npm --prefix web run check:no-eval") == build + 1


# AC8: .gitattributes keeps only the requirement documents untouched
def test_gitattributes_lines() -> None:
    lines = Path(".gitattributes").read_text(encoding="utf-8").splitlines()
    assert lines == GITATTRIBUTES


# AC8 adversarial: the requirement documents still have CRLF line endings in the working tree
@pytest.mark.parametrize(
    "path",
    sorted(Path("docs/requirements").glob("*.md")) + [Path("docs/ARCHITECTURE.md")],
    ids=str,
)
def test_requirement_documents_keep_crlf(path: Path) -> None:
    assert b"\r\n" in path.read_bytes()


# AC7: the pre-commit hooks are aidev's local ruff hooks, run through uv
def test_precommit_hooks_use_uv() -> None:
    (repo,) = _load(Path(".pre-commit-config.yaml"))["repos"]
    assert repo["repo"] == "local"
    entries = {hook["id"]: hook["entry"] for hook in repo["hooks"]}
    assert entries == {"ruff": "uv run ruff check --fix", "ruff-format": "uv run ruff format"}
