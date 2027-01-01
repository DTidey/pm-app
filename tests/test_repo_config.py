"""CI, Dependabot, tooling and line-ending configuration.

Packet 001-adopt-spec-first-workflow, extended by packets 002-api-web-skeleton,
004-dependency-lines, 005-dependabot-python-line and 006-dependabot-node-line.
"""

from __future__ import annotations

import os
import re
import subprocess  # nosec B404 - the dev-certs test runs make with a fixed argument list
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml
from workflow_support import SETUP_UV, mask_setup_uv

WORKFLOWS = Path(".github/workflows")
MAKE_TARGETS = [
    "sync", "lint", "test", "test-shard", "security", "precommit", "dev-certs", "spike-0008",
    "spike-0008-v11", "e2e-dev", "e2e-clean", "measure-live", "measure-at130", "measure-fields",
    "changelog-check", "changelog-preview", "changelog-release",
]  # fmt: skip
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


CI_USES = ["actions/checkout@v7", SETUP_UV, "actions/setup-node@v7"]


NODE_WITH = {
    "node-version-file": "web/.nvmrc",
    "cache": "npm",
    "cache-dependency-path": "web/package-lock.json",
}
PYTEST_SHARDS = [1, 2, 3, 4]
# Packet 169: the summary job fails unless every needed job reports `success`.
SUMMARY_RUN = (
    'echo "checks: $CHECKS, pytest: $PYTEST, web: $WEB"\n'
    '[ "$CHECKS" = success ] && [ "$PYTEST" = success ] && [ "$WEB" = success ]'
)


def _node_step(steps: list[dict]) -> dict:
    (node,) = [step for step in steps if step.get("uses") == "actions/setup-node@v7"]
    return node


# AC5 (packet 001), packet 002 AC12, packet 003 AC13, packet 169 AC1: read-only permissions and
# the jobs `checks`, `pytest`, `web` and `test`. No job sets a name, so the checks keep the job ids.
def test_ci_workflow_shape() -> None:
    workflow = _load(WORKFLOWS / "ci.yml")
    assert workflow["name"] == "CI"
    assert set(_trigger(workflow)) == {"pull_request", "push"}
    assert _trigger(workflow)["push"] == {"branches": ["main"]}
    assert workflow["permissions"] == {"contents": "read"}
    assert list(workflow["jobs"]) == ["checks", "pytest", "web", "test"]
    assert all("name" not in job for job in workflow["jobs"].values())


# Packet 169 AC1: `checks` installs, validates the PR (pull requests only), lints and audits
def test_ci_checks_job() -> None:
    job = _load(WORKFLOWS / "ci.yml")["jobs"]["checks"]
    steps = job["steps"]
    # Packet 020: any full setup-uv tag on the 10 line. e2e.yml must use the same tag.
    assert mask_setup_uv(_uses(steps)) == CI_USES
    assert steps[0]["with"] == {"fetch-depth": 0}
    assert _node_step(steps)["with"] == NODE_WITH
    assert _runs(steps) == [
        "make sync",
        "uv run python .github/scripts/validate_pr.py",
        "make lint",
        "make security",
    ]
    (validate,) = [step for step in steps if "validate_pr.py" in step.get("run", "")]
    assert validate["if"] == "github.event_name == 'pull_request'"


# Packet 169 AC1, AC5: four pytest shards without fail-fast. Only the image shard builds the image.
def test_ci_pytest_job() -> None:
    job = _load(WORKFLOWS / "ci.yml")["jobs"]["pytest"]
    assert job["strategy"] == {"fail-fast": False, "matrix": {"shard": PYTEST_SHARDS}}
    steps = job["steps"]
    assert mask_setup_uv(_uses(steps)) == CI_USES
    assert steps[0]["with"] == {"fetch-depth": 0}
    assert _node_step(steps)["with"] == NODE_WITH
    assert _runs(steps) == [
        "make sync",
        'image=$(uv run python .github/scripts/test_shards.py --shard "$SHARD" --of 4'
        ' --needs-image)\necho "image=$image" >> "$GITHUB_OUTPUT"',
        "docker build --tag pm-app:ci .",
        'make test-shard SHARD="$SHARD" SHARDS=4',
    ]
    shard, build, test = [step for step in steps if "run" in step][1:]
    assert shard["id"] == "shard" and shard["env"] == {"SHARD": "${{ matrix.shard }}"}
    assert build["if"] == "steps.shard.outputs.image == 'true'"
    assert test["env"] == {"SHARD": "${{ matrix.shard }}"}
    assert "if" not in test


# Packet 169 AC1: `web` runs the Vitest tests, the build and the eval check of `make test`
def test_ci_web_job() -> None:
    steps = _load(WORKFLOWS / "ci.yml")["jobs"]["web"]["steps"]
    assert _uses(steps) == ["actions/checkout@v7", "actions/setup-node@v7"]
    assert _node_step(steps)["with"] == NODE_WITH
    make_test = _recipes(Path("Makefile").read_text(encoding="utf-8"))["test"]
    assert _runs(steps) == ["npm --prefix web ci", *make_test[1:]]


# Packet 169 AC1: the required check `test` waits for every job, always runs and fails unless
# every job passed
def test_ci_summary_job() -> None:
    workflow = _load(WORKFLOWS / "ci.yml")
    job = workflow["jobs"]["test"]
    assert job["needs"] == [name for name in workflow["jobs"] if name != "test"]
    assert job["if"] == "always()"
    (step,) = job["steps"]
    assert step["env"] == {
        "CHECKS": "${{ needs.checks.result }}",
        "PYTEST": "${{ needs.pytest.result }}",
        "WEB": "${{ needs.web.result }}",
    }
    assert step["run"].strip() == SUMMARY_RUN


def _summary_passes(results: dict[str, str]) -> bool:
    """Run the summary step in bash with the given job results."""
    completed = subprocess.run(  # nosec B603 B607 - bash with the fixed step text
        ["bash", "-e", "-c", SUMMARY_RUN],
        env={"PATH": os.environ["PATH"], **results},
        capture_output=True,
        check=False,
    )
    return completed.returncode == 0


# Packet 169 AC1 adversarial: a failed, cancelled or skipped job, or an empty result, fails `test`
@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped", ""])
@pytest.mark.parametrize("job", ["CHECKS", "PYTEST", "WEB"])
def test_adversarial_summary_fails_unless_all_succeed(job: str, result: str) -> None:
    results = {"CHECKS": "success", "PYTEST": "success", "WEB": "success"}
    assert _summary_passes(results)
    assert not _summary_passes({**results, job: result})


# Packet 020 review round 2: the old placeholder text, the repr of the placeholder and a v11 tag
# in ci.yml fail the shape check
@pytest.mark.parametrize("tag", ["<v10 line>", "<setup-uv v10 line>", "v11.0.0"])
def test_adversarial_ci_setup_uv_literal_detected(tag: str) -> None:
    steps = _load(WORKFLOWS / "ci.yml")["jobs"]["checks"]["steps"]
    (setup,) = [step for step in steps if step.get("uses", "").startswith("astral-sh/setup-uv@")]
    setup["uses"] = f"astral-sh/setup-uv@{tag}"
    assert mask_setup_uv(_uses(steps)) != CI_USES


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


# AC7 (packet 001), packet 002 AC14, packet 003 AC12: Dependabot watches uv, GitHub Actions,
# npm in /web, the Dockerfile and the compose file, weekly, with the agreed label and limit
# Packet 016 AC6: also npm and docker in /e2e
def test_dependabot_config() -> None:
    updates = _load(Path(".github/dependabot.yml"))["updates"]
    assert [(u["package-ecosystem"], u["directory"]) for u in updates] == [
        ("uv", "/"),
        ("github-actions", "/"),
        ("npm", "/web"),
        ("docker", "/"),
        ("docker-compose", "/deploy/compose"),
        ("npm", "/e2e"),
        ("docker", "/e2e"),
    ]
    _assert_dependabot_ignores(updates)
    for update in updates:
        assert update["schedule"] == {"interval": "weekly"}
        assert update["labels"] == ["dependencies"]
        assert update["open-pull-requests-limit"] == 10


def _assert_dependabot_ignores(updates: list[dict]) -> None:
    # Packet 003 AC17: no TypeScript 7 PRs. Minor and patch updates still arrive.
    npm = updates[2]
    assert npm.get("ignore") == [
        {"dependency-name": "typescript", "update-types": ["version-update:semver-major"]}
    ]
    # Packet 005 AC1: no Python 3.15 or later base images (David's decision: 3.14). Patch
    # updates still arrive.
    docker = updates[3]
    assert docker.get("ignore") == [
        {
            "dependency-name": "python",
            "update-types": ["version-update:semver-major", "version-update:semver-minor"],
        },
        # Packet 006 AC1: no Node 23 or later images (David's decision: 22). Minor and patch
        # updates still arrive.
        {"dependency-name": "node", "update-types": ["version-update:semver-major"]},
    ]
    assert [u for u in updates if "ignore" in u] == [npm, docker, *updates[5:7]]
    _assert_e2e_ignores(updates)


# Packet 016 AC6: Playwright patch updates only (DEC-38: the 1.65 line), and Node 22 only in
# the runner image, as in the root Dockerfile
E2E_IGNORES = [
    [
        {
            "dependency-name": "@playwright/test",
            "update-types": ["version-update:semver-major", "version-update:semver-minor"],
        }
    ],
    [{"dependency-name": "node", "update-types": ["version-update:semver-major"]}],
]


def _assert_e2e_ignores(updates: list[dict]) -> None:
    e2e = [u for u in updates if u["directory"] == "/e2e"]
    assert [(u["package-ecosystem"], u.get("ignore")) for u in e2e] == [
        ("npm", E2E_IGNORES[0]),
        ("docker", E2E_IGNORES[1]),
    ]


def test_e2e_dependabot_ignores() -> None:
    _assert_e2e_ignores(_load(Path(".github/dependabot.yml"))["updates"])


def _e2e_rule(ecosystem: int) -> Callable[[list[dict]], dict]:
    return lambda updates: updates[5 + ecosystem]["ignore"][0]


# Packet 016 AC6 adversarial: a lost, widened, narrowed or moved e2e rule is detected
@pytest.mark.parametrize(
    "mutate",
    [
        lambda u: u[5].pop("ignore"),
        lambda u: _e2e_rule(0)(u)["update-types"].remove("version-update:semver-minor"),
        lambda u: _e2e_rule(0)(u)["update-types"].append("version-update:semver-patch"),
        lambda u: _e2e_rule(0)(u).pop("update-types"),
        lambda u: _e2e_rule(0)(u).__setitem__("dependency-name", "playwright"),
        lambda u: u[6].pop("ignore"),
        lambda u: _e2e_rule(1)(u)["update-types"].append("version-update:semver-minor"),
        lambda u: _e2e_rule(1)(u).__setitem__("versions", [">=23"]),
        lambda u: u[6].__setitem__("directory", "/"),
    ],
    ids=[
        "playwright-rule-removed",
        "playwright-minor-allowed",
        "playwright-patch-blocked",
        "playwright-all-updates",
        "playwright-renamed",
        "node-rule-removed",
        "node-minor-blocked",
        "node-version-range",
        "docker-moved-to-root",
    ],
)
def test_adversarial_e2e_dependabot_rule_drift_detected(
    mutate: Callable[[list[dict]], None],
) -> None:
    updates = _load(Path(".github/dependabot.yml"))["updates"]
    mutate(updates)
    with pytest.raises(AssertionError):
        _assert_dependabot_ignores(updates)


def _drop_python_rule(updates: list[dict]) -> None:
    del updates[3]["ignore"]


def _add_patch(updates: list[dict]) -> None:
    updates[3]["ignore"][0]["update-types"].append("version-update:semver-patch")


def _major_only(updates: list[dict]) -> None:
    updates[3]["ignore"][0]["update-types"] = ["version-update:semver-major"]


def _all_update_types(updates: list[dict]) -> None:
    del updates[3]["ignore"][0]["update-types"]


def _version_range(updates: list[dict]) -> None:
    updates[3]["ignore"][0]["versions"] = [">=3.14.11"]


def _other_image(updates: list[dict]) -> None:
    updates[3]["ignore"][0]["dependency-name"] = "node"


def _extra_docker_rule(updates: list[dict]) -> None:
    updates[3]["ignore"].append({"dependency-name": "nginxinc/nginx-unprivileged"})


def _ignore_on(index: int) -> Callable[[list[dict]], None]:
    def mutate(updates: list[dict]) -> None:
        updates[index]["ignore"] = [
            {"dependency-name": "python", "update-types": ["version-update:semver-minor"]}
        ]

    return mutate


# Packet 005 AC2 adversarial: the ignore check fails when the Python rule is removed, narrowed,
# widened to patch updates or to a version range, moved to another image, or when another
# ecosystem gets an ignore rule
@pytest.mark.parametrize(
    "mutate",
    [
        _drop_python_rule,
        _add_patch,
        _major_only,
        _all_update_types,
        _version_range,
        _other_image,
        _extra_docker_rule,
        _ignore_on(0),
        _ignore_on(1),
        _ignore_on(4),
    ],
    ids=[
        "rule-removed",
        "patch-added",
        "major-only",
        "all-update-types",
        "version-range",
        "other-image",
        "extra-docker-rule",
        "ignore-on-uv",
        "ignore-on-github-actions",
        "ignore-on-docker-compose",
    ],
)
def test_adversarial_dependabot_python_rule_drift_detected(
    mutate: Callable[[list[dict]], None],
) -> None:
    updates = _load(Path(".github/dependabot.yml"))["updates"]
    mutate(updates)
    with pytest.raises(AssertionError):
        _assert_dependabot_ignores(updates)


def _node_rule(updates: list[dict]) -> dict:
    (rule,) = [r for r in updates[3]["ignore"] if r["dependency-name"] == "node"]
    return rule


def _drop_node_rule(updates: list[dict]) -> None:
    updates[3]["ignore"].remove(_node_rule(updates))


def _node_add(update_type: str) -> Callable[[list[dict]], None]:
    def mutate(updates: list[dict]) -> None:
        _node_rule(updates)["update-types"].append(update_type)

    return mutate


def _node_all_update_types(updates: list[dict]) -> None:
    del _node_rule(updates)["update-types"]


def _node_version_range(updates: list[dict]) -> None:
    _node_rule(updates)["versions"] = [">=23"]


def _node_renamed(updates: list[dict]) -> None:
    _node_rule(updates)["dependency-name"] = "nginxinc/nginx-unprivileged"


def _node_moved_to(index: int) -> Callable[[list[dict]], None]:
    def mutate(updates: list[dict]) -> None:
        rule = _node_rule(updates)
        updates[3]["ignore"].remove(rule)
        updates[index].setdefault("ignore", []).append(rule)

    return mutate


def _node_extra_dependency(updates: list[dict]) -> None:
    updates[3]["ignore"].append(
        {
            "dependency-name": "nginxinc/nginx-unprivileged",
            "update-types": ["version-update:semver-major"],
        }
    )


# Packet 006 AC2 adversarial: the ignore check fails when the Node rule is removed, widened to
# minor or patch updates, to every update or to a version range, renamed, moved to another
# ecosystem, or when another dependency gets the same rule
@pytest.mark.parametrize(
    "mutate",
    [
        _drop_node_rule,
        _node_add("version-update:semver-minor"),
        _node_add("version-update:semver-patch"),
        _node_all_update_types,
        _node_version_range,
        _node_renamed,
        _node_moved_to(2),
        _node_moved_to(4),
        _node_extra_dependency,
    ],
    ids=[
        "rule-removed",
        "minor-added",
        "patch-added",
        "all-update-types",
        "version-range",
        "other-dependency",
        "moved-to-npm",
        "moved-to-docker-compose",
        "extra-dependency",
    ],
)
def test_adversarial_dependabot_node_rule_drift_detected(
    mutate: Callable[[list[dict]], None],
) -> None:
    updates = _load(Path(".github/dependabot.yml"))["updates"]
    mutate(updates)
    with pytest.raises(AssertionError):
        _assert_dependabot_ignores(updates)


# Packet 002 (DEC-11): the agreed runtime libraries, their extras and the supported version
# line. ARCHITECTURE.md 3.2 names SQLAlchemy 2 (2.0 in 3.2), psycopg 3 and Pydantic v2. Packet
# 004 AC1 (David's decision 2026-12-03): the SQLAlchemy 2.1 line. The exact patch version lives
# in pyproject.toml only, so a Dependabot patch bump does not break this test.
RUNTIME_LIBRARIES = {
    "alembic": ("", "1"),
    # Packet 007: the OIDC client (ARCHITECTURE.md 3.2) and the libraries it uses.
    "authlib": ("", "1"),
    "fastapi": ("", "0"),
    # Packet 012: the rank library of ARCHITECTURE.md 5.3 (C, DEC-31.4).
    "fractional-indexing": ("", "0.1"),
    "httpx2": ("", "2"),
    "joserfc": ("", "1"),
    # Packet 104 (DEC-52.2): the job worker of ADR-0008. The 3.12 line: a later release can change
    # the schema, and then needs its own Alembic migration (spec 065 section g).
    "procrastinate": ("", "3.12"),
    "psycopg": ("[binary]", "3"),
    "pydantic": ("", "2"),
    "pydantic-settings": ("", "2"),
    "sqlalchemy": ("[asyncio]", "2.1"),
    "uvicorn": ("", "0"),
    # Packet 027 (DEC-45.2): the WebSocket library of Uvicorn. Its releases have two parts (17.4).
    "websockets": ("", "17"),
}
PIN = re.compile(
    r"(?P<name>[a-z0-9-]+)(?P<extras>\[[a-z0-9,-]+\])?"
    r"==(?P<version>[0-9]+\.[0-9]+(?:\.[0-9]+)?)"
)


def _pyproject() -> dict:
    return tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))


def _locked_versions() -> dict[str, str]:
    lock = tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))
    return {
        package["name"]: package["version"] for package in lock["package"] if "version" in package
    }


def _runtime_pin_problems(dependencies: list[str], locked: dict[str, str]) -> list[str]:
    """Unknown, missing, inexact, unsupported or unlocked runtime pins, read from the files."""
    problems, seen = [], set()
    for dependency in dependencies:
        match = PIN.fullmatch(dependency)
        if match is None:
            problems.append(f"not an exact X.Y.Z or X.Y pin: {dependency}")
            continue
        name, version = match["name"], match["version"]
        seen.add(name)
        if name not in RUNTIME_LIBRARIES:
            problems.append(f"unknown library: {name}")
            continue
        extras, line = RUNTIME_LIBRARIES[name]
        if (match["extras"] or "") != extras:
            problems.append(f"{name}: extras {match['extras']}")
        if not version.startswith(f"{line}."):
            problems.append(f"{name}: {version} is not on line {line}")
        if locked.get(name) != version:
            problems.append(f"{name}: pyproject {version}, uv.lock {locked.get(name)}")
    problems += [f"missing library: {name}" for name in RUNTIME_LIBRARIES.keys() - seen]
    return problems


# AC7 (packet 001), packet 002 AC3, AC8: Python 3.14, the agreed runtime pins that agree with
# uv.lock, the dev group, the ruff settings and mypy strict on api/
def test_pyproject_tooling() -> None:
    data = _pyproject()
    assert data["project"]["requires-python"] == ">=3.14,<3.15"
    version = Path(".python-version").read_text(encoding="utf-8")
    assert re.fullmatch(r"3\.14\.[0-9]+\n", version), "an exact 3.14.x release"
    assert _runtime_pin_problems(data["project"]["dependencies"], _locked_versions()) == []
    dev = set(data["dependency-groups"]["dev"])
    assert {"pytest", "ruff", "bandit", "pip-audit"} <= dev
    assert {"mypy", "pytest-asyncio", "testcontainers[postgres]"} <= dev
    assert data["tool"]["ruff"]["line-length"] == 100
    assert data["tool"]["ruff"]["lint"]["select"] == ["E", "F", "I", "B", "UP"]
    assert data["tool"]["mypy"]["strict"] is True
    assert data["tool"]["mypy"]["files"] == ["api/src", "api/tests"]
    assert data["tool"]["uv"]["build-backend"] == {"module-name": "pm", "module-root": "api/src"}
    assert data["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests", "api/tests"]
    # Packet 004 AC3: SQLAlchemy deprecations fail the run
    assert data["tool"]["pytest"]["ini_options"]["filterwarnings"] == [
        "error::sqlalchemy.exc.SADeprecationWarning",
        "error::sqlalchemy.exc.SAPendingDeprecationWarning",
    ]


def _replace_pin(dependencies: list[str], name: str, new: str | None) -> list[str]:
    kept = [
        dep
        for dep in dependencies
        if PIN.fullmatch(dep) is None or PIN.fullmatch(dep)["name"] != name
    ]
    return kept if new is None else [*kept, new]


# Packet 002 AC3 adversarial: a range, an unknown library, a missing library, wrong extras and
# a major or minor jump past the named line are each detected
@pytest.mark.parametrize(
    ("name", "new"),
    [
        ("fastapi", "fastapi>=0.165"),
        ("fastapi", "fastapi~=0.165.1"),
        ("httpx", "httpx==0.28.1"),
        ("uvicorn", None),
        ("psycopg", "psycopg==3.3.9"),
        ("sqlalchemy", "sqlalchemy==2.1.9"),
        ("pydantic", "pydantic==3.0.0"),
        ("alembic", "alembic==2.0.0"),
        # Packet 027: the two-part websockets pin keeps the same checks
        ("websockets", None),
        ("websockets", "websockets==18.0"),
        ("websockets", "websockets==17"),
    ],
    ids=lambda v: str(v),
)
def test_adversarial_python_pin_drift_detected(name: str, new: str | None) -> None:
    dependencies = _replace_pin(_pyproject()["project"]["dependencies"], name, new)
    assert _runtime_pin_problems(dependencies, _locked_versions()) != []


def _with_locked_sqlalchemy(version: str) -> tuple[list[str], dict[str, str]]:
    """The current pins and lock with SQLAlchemy moved to `version` in both files."""
    dependencies = _replace_pin(
        _pyproject()["project"]["dependencies"], "sqlalchemy", f"sqlalchemy[asyncio]=={version}"
    )
    locked = _locked_versions()
    locked["sqlalchemy"] = version
    return dependencies, locked


# Packet 004 AC1 adversarial: a return to the 2.0 line, or a jump to 2.2, fails, even when uv.lock
# agrees. Only the line check fails.
@pytest.mark.parametrize("version", ["2.0.58", "2.0.99", "2.0.0", "2.2.0"])
def test_adversarial_sqlalchemy_off_line_pin_rejected(version: str) -> None:
    dependencies, locked = _with_locked_sqlalchemy(version)
    assert _runtime_pin_problems(dependencies, locked) == [
        f"sqlalchemy: {version} is not on line 2.1"
    ]


# Packet 004 AC1: a 2.1.x patch bump in pyproject.toml and uv.lock together passes
def test_sqlalchemy_2_1_patch_bump_passes() -> None:
    dependencies = _pyproject()["project"]["dependencies"]
    (pin,) = [dep for dep in dependencies if dep.startswith("sqlalchemy[")]
    match = PIN.fullmatch(_bump_patch(pin))
    assert match is not None
    assert match["version"].startswith("2.1.")
    assert _runtime_pin_problems(*_with_locked_sqlalchemy(match["version"])) == []


# Packet 002 AC3 adversarial: a pyproject pin that disagrees with uv.lock is detected
def test_adversarial_python_lock_mismatch_detected() -> None:
    locked = _locked_versions()
    locked["fastapi"] = "0.1.0"
    problems = _runtime_pin_problems(_pyproject()["project"]["dependencies"], locked)
    assert [p for p in problems if p.startswith("fastapi:")] != []


def _bump_patch(dependency: str) -> str:
    match = PIN.fullmatch(dependency)
    assert match is not None
    major, minor, *patch = match["version"].split(".")
    bumped = int(patch[0]) + 1 if patch else 1  # a two-part release gets its first patch
    return dependency.replace(match["version"], f"{major}.{minor}.{bumped}")


# Packet 002 AC3: a patch bump applied to pyproject.toml and uv.lock together passes
def test_consistent_python_patch_bump_passes() -> None:
    bumped = [_bump_patch(dep) for dep in _pyproject()["project"]["dependencies"]]
    locked = _locked_versions()
    for dependency in bumped:
        match = PIN.fullmatch(dependency)
        assert match is not None
        locked[match["name"]] = match["version"]
    assert _runtime_pin_problems(bumped, locked) == []


# Packet 002 AC3 adversarial: the test client library of FastAPI is not in the lock
def test_adversarial_no_httpx_locked() -> None:
    assert "httpx" not in _locked_versions()


def _recipes(text: str) -> dict[str, list[str]]:
    """Map each Makefile target to its recipe lines, with continuation lines joined."""
    recipes: dict[str, list[str]] = {}
    current: list[str] = []
    for line in text.replace("\\\n", " ").splitlines():
        match = re.match(r"^([a-z][a-z0-9-]*):", line)
        if match:
            current = recipes.setdefault(match.group(1), [])
        elif line.startswith("\t"):
            current.append(" ".join(line.split()))
    return recipes


# AC7 (packet 001), packet 002 AC8, AC10, AC11, packet 003 AC10, packet 008 AC12: the targets
# cover api/ and web/ in order, and `dev-certs` writes the development certificate into .dev-certs/
# Packet 010 AC11: `spike-0008` runs the spike tests, and `security` audits every group
# Packet 014 AC9: `spike-0008-v11` runs point 11 alone
# Packet 015 AC10, AC14: `e2e-dev` and `e2e-clean` run the smoke test script, and `security`
# also audits the e2e lock file
# Packet 033 AC17: `measure-live` and `measure-at130` run the measurement tools, outside `test`
def test_makefile_targets() -> None:
    text = Path("Makefile").read_text(encoding="utf-8")
    # Packet 066 round 2: one target-specific variable line, not a second target.
    targets = re.findall(r"^([a-z][a-z0-9-]*):(?! override export)", text, flags=re.MULTILINE)
    assert targets == MAKE_TARGETS
    assert re.findall(r"^[a-z][a-z0-9-]*: override export .*$", text, flags=re.MULTILINE) == [
        "dev-certs: override export PM_DEV_PUBLIC_HOST := $(value PM_DEV_PUBLIC_HOST)",
        # Packet 067: the raw release version, checked by the script.
        "changelog-release: override export VERSION := $(value VERSION)",
    ]
    assert "-o pipefail" in text, "a failed `uv export` must fail `make security`"
    assert _recipes(text) == {
        "sync": ["uv sync --locked", "npm --prefix web ci"],
        "lint": [
            "uv run ruff check .",
            "uv run ruff format --check .",
            "uv run mypy",
            "uv run lint-imports --no-cache --no-logo",
            "npm --prefix web run typecheck",
            "npm --prefix web run lint",
        ],
        "test": [
            "uv run pytest",
            "npm --prefix web test",
            "npm --prefix web run build",
            "npm --prefix web run check:no-eval",
        ],
        # Packet 169: one CI shard. An empty file list never runs the whole suite.
        "test-shard": [
            'files=$$(uv run python .github/scripts/test_shards.py --shard "$(SHARD)"'
            ' --of "$(SHARDS)") && [ -n "$$files" ] && uv run pytest --durations=25 $$files'
        ],
        "security": [
            "uv run bandit -q -r .github/scripts api/src",
            "uv export --locked --all-groups --format requirements-txt --no-hashes"
            " --no-emit-project"
            " | uv run pip-audit --no-deps --disable-pip -r /dev/stdin",
            "npm --prefix web audit --omit=dev --audit-level=high",
            "npm --prefix e2e audit --audit-level=high",
        ],
        "precommit": ["uv run pre-commit run --all-files"],
        "dev-certs": [
            '@command -v mkcert >/dev/null || { echo "mkcert is not installed. See README.md." >&2;'
            " exit 1; }",
            '@case "$${PM_DEV_PUBLIC_HOST:-}" in *[!a-z0-9.-]*) echo "PM_DEV_PUBLIC_HOST must be'
            ' a host name, for example demo.example.org." >&2; exit 1;; esac',
            '@[ "$${#PM_DEV_PUBLIC_HOST}" -le 253 ] || { echo "PM_DEV_PUBLIC_HOST is longer than'
            ' 253 characters." >&2; exit 1; }',
            "install -d -m 700 .dev-certs",
            "mkcert -cert-file .dev-certs/cert.pem -key-file .dev-certs/key.pem pm.localhost"
            " $${PM_DEV_PUBLIC_HOST:-}",
            "chmod 644 .dev-certs/key.pem",
            'install -m 644 "$$(mkcert -CAROOT)/rootCA.pem" .dev-certs/rootCA.pem',
        ],
        # Packet 104: Procrastinate is a runtime dependency, so no `spike` group.
        "spike-0008": ["uv run pytest spikes/adr-0008/tests -p no:cacheprovider -s"],
        "spike-0008-v11": [
            "uv run pytest spikes/adr-0008/tests/test_v11_check_before_send.py"
            " -p no:cacheprovider -s"
        ],
        "e2e-dev": ["uv run python e2e/run_e2e.py"],
        "e2e-clean": ["uv run python e2e/run_e2e.py --clean"],
        "measure-live": [
            "@PYTHONPATH=api/src:api/tests uv run python -m measure live $(MEASURE_ARGS)"
        ],
        "measure-at130": ["@uv run python e2e/run_measure.py $(MEASURE_ARGS)"],
        # Packet 112: the Increment 3 measurement, outside `test`
        "measure-fields": [
            "@PYTHONPATH=api/src:api/tests uv run python -m measure fields $(MEASURE_ARGS)"
        ],
        "changelog-check": ["uv run python .github/scripts/changelog_fragments.py check"],
        "changelog-preview": ["@uv run python .github/scripts/changelog_fragments.py preview"],
        "changelog-release": [
            'uv run python .github/scripts/changelog_fragments.py release -- "$$VERSION"'
        ],
    }


# Packet 002 AC10 adversarial: the eval check runs after the build, so it never checks a stale
# or missing bundle without failing
def test_adversarial_eval_check_follows_build() -> None:
    test_recipe = _recipes(Path("Makefile").read_text(encoding="utf-8"))["test"]
    build = test_recipe.index("npm --prefix web run build")
    assert test_recipe.index("npm --prefix web run check:no-eval") == build + 1


FAKE_MKCERT = """#!/bin/sh
if [ "$1" = -CAROOT ]; then echo "$FAKE_CAROOT"; exit 0; fi
echo "$*" > "$FAKE_ARGS"
touch .dev-certs/cert.pem .dev-certs/key.pem
"""


def _dev_certs(tmp_path: Path, host: str | None, *, command_line: bool = False) -> tuple[int, str]:
    """Run `make dev-certs` in tmp_path with a fake mkcert. Return the status and its arguments.

    `command_line=True` uses the documented form `make dev-certs PM_DEV_PUBLIC_HOST=<host>`.
    """
    (tmp_path / "bin").mkdir(exist_ok=True)
    (tmp_path / "caroot").mkdir(exist_ok=True)
    (tmp_path / "caroot/rootCA.pem").write_text("root", "utf-8")
    fake = tmp_path / "bin/mkcert"
    fake.write_text(FAKE_MKCERT, "utf-8")
    fake.chmod(0o755)
    args = tmp_path / "args"
    args.unlink(missing_ok=True)
    env = {
        "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
        "FAKE_CAROOT": str(tmp_path / "caroot"),
        "FAKE_ARGS": str(args),
    }
    extra = []
    if host is not None and command_line:
        extra = [f"PM_DEV_PUBLIC_HOST={host}"]
    elif host is not None:
        env["PM_DEV_PUBLIC_HOST"] = host
    makefile = Path("Makefile").resolve()
    result = subprocess.run(
        ["make", "-s", "-C", str(tmp_path), "-f", str(makefile), "dev-certs", *extra],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode, args.read_text("utf-8").strip() if args.exists() else ""


MKCERT_ARGS = "-cert-file .dev-certs/cert.pem -key-file .dev-certs/key.pem pm.localhost"
HOST_253 = ".".join(["a" * 63, "b" * 63, "c" * 63, "d" * 61])
HOST_254 = ".".join(["a" * 63, "b" * 63, "c" * 63, "d" * 62])


# Packet 066 AC10: `make dev-certs` adds PM_DEV_PUBLIC_HOST to the certificate when it is set. It
# reads the value from the environment as data, and refuses other characters before mkcert runs.
@pytest.mark.parametrize(
    ("host", "status", "arguments"),
    [
        (None, 0, MKCERT_ARGS),
        ("", 0, MKCERT_ARGS),
        ("demo.example.org", 0, f"{MKCERT_ARGS} demo.example.org"),
        ("demo.example.org other.example.org", 2, ""),
        ('x";touch pwned;"', 2, ""),
        ("$(touch pwned)", 2, ""),
        ("Demo.example.org", 2, ""),
        (HOST_253, 0, f"{MKCERT_ARGS} {HOST_253}"),
        (HOST_254, 2, ""),
    ],
    ids=[
        "unset",
        "empty",
        "set",
        "two-names",
        "quote",
        "command",
        "upper-case",
        "total-253",
        "total-254",
    ],
)
def test_dev_certs_public_host(
    tmp_path: Path, host: str | None, status: int, arguments: str
) -> None:
    assert _dev_certs(tmp_path, host) == (status, arguments)
    assert not (tmp_path / "pwned").exists()


# Packet 066 round 2 AC10 (Codex finding 3): the documented command-line form passes the raw
# text to the check. Without the target-specific export, Make expands `$(...)` first: `$(id)`
# becomes empty and `demo$(shell echo x).example.org` becomes a valid name.
@pytest.mark.parametrize(
    ("host", "status", "arguments"),
    [
        ("demo.example.org", 0, f"{MKCERT_ARGS} demo.example.org"),
        ("", 0, MKCERT_ARGS),
        ("$(id)", 2, ""),
        ("demo$(shell echo x).example.org", 2, ""),
        ("$(shell touch pwned)", 2, ""),
        ("$$(id)", 2, ""),
        ('x";touch pwned;"', 2, ""),
        # Round 5 (Codex point 2): the DNS limit of 253 characters for the whole name.
        (HOST_253, 0, f"{MKCERT_ARGS} {HOST_253}"),
        (HOST_254, 2, ""),
    ],
    ids=[
        "set",
        "empty",
        "make-reference",
        "make-function",
        "make-shell",
        "escaped",
        "quote",
        "total-253",
        "total-254",
    ],
)
def test_dev_certs_public_host_command_line(
    tmp_path: Path, host: str, status: int, arguments: str
) -> None:
    assert _dev_certs(tmp_path, host, command_line=True) == (status, arguments)
    assert not (tmp_path / "pwned").exists()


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
