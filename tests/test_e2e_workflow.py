"""The `E2E` workflow -- packet 016-e2e-ci (AC1-AC4).

The workflow runs `make e2e-dev` on push to main and on manual start only. These tests parse
the YAML. They never start the workflow or the smoke test.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from pathlib import Path, PurePosixPath

import pytest
import yaml
from workflow_support import SETUP_UV, is_setup_uv_line, mask_setup_uv

WORKFLOWS = Path(".github/workflows")
E2E_WORKFLOW = WORKFLOWS / "e2e.yml"
TIMEOUT_MINUTES = 45
RUN_STEP = "mkdir -p e2e/test-results\nmake e2e-dev 2>&1 | tee e2e/test-results/run.log"
UPLOAD_PATHS = [
    "e2e/test-results/run.log",
    "e2e/test-results/*/stack.log",
    "e2e/test-results/*/playwright/**/*.png",
]
UPLOAD = {
    "name": "e2e-failure-${{ github.run_id }}-${{ github.run_attempt }}",
    "path": "\n".join(UPLOAD_PATHS) + "\n",
    "retention-days": 7,
}
RUN = "e2e/test-results/0123456789ab"
FAILED_TEST = f"{RUN}/playwright/sign-in-admin-signs-in-sign-in"
# Packet 016 round 2: every file that can be in e2e/test-results/ after a failed run. Playwright
# 1.65.2 names (lib/index.js): trace.zip, test-failed-<n>.png, error-context.md, video.webm,
# attachments/, .last-run.json. The run script writes stack.log, the job writes run.log.
SAFE_FILES = [
    "e2e/test-results/run.log",
    f"{RUN}/stack.log",
    f"{FAILED_TEST}/test-failed-1.png",
    f"{RUN}/playwright/walk-through-viewer/test-failed-2.png",
]
UNSAFE_FILES = [
    f"{FAILED_TEST}/trace.zip",
    f"{FAILED_TEST}/trace-1.zip",
    f"{FAILED_TEST}/error-context.md",
    f"{FAILED_TEST}/video.webm",
    f"{FAILED_TEST}/attachments/cookies-0123.json",
    f"{RUN}/playwright/.last-run.json",
    f"{RUN}/playwright/.playwright-artifacts-0/traces/page.png",
    f"{RUN}/trace.zip",
    "e2e/test-results/trace.zip",
    "e2e/test-results/stack.log.zip",
]


def _load(path: Path = E2E_WORKFLOW) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _trigger(workflow: dict) -> dict:
    # PyYAML (YAML 1.1) loads the bare key `on` as boolean True.
    return workflow.get("on", workflow.get(True))


def _job(workflow: dict) -> dict:
    return workflow["jobs"]["e2e"]


def _steps(workflow: dict) -> list[dict]:
    return _job(workflow)["steps"]


def _step(workflow: dict, name: str) -> dict:
    (step,) = [step for step in _steps(workflow) if step.get("name") == name]
    return step


def trigger_problems(workflow: dict) -> list[str]:
    """Empty when the triggers are exactly push to main and a manual start with no inputs."""
    trigger = _trigger(workflow)
    if not isinstance(trigger, dict):
        return [f"trigger is not a mapping: {trigger!r}"]
    problems = []
    if set(trigger) != {"push", "workflow_dispatch"}:
        problems.append(f"events {sorted(trigger)}")
    if trigger.get("push") != {"branches": ["main"]}:
        problems.append(f"push {trigger.get('push')}")
    if trigger.get("workflow_dispatch") is not None:
        problems.append("workflow_dispatch has inputs or options")
    return problems


def permission_problems(workflow: dict) -> list[str]:
    problems = []
    if workflow.get("permissions") != {"contents": "read"}:
        problems.append(f"workflow permissions {workflow.get('permissions')}")
    problems += [f"job {name} sets permissions" for name, job in workflow["jobs"].items()
                 if "permissions" in job]  # fmt: skip
    return problems


def _uses(workflow: dict) -> dict[str, str]:
    """Action name -> version of every `uses` in every job."""
    pairs = [
        step["uses"].split("@", 1)
        for job in workflow["jobs"].values()
        for step in job["steps"]
        if "uses" in step
    ]
    return dict(pairs)


# AC1: one job `e2e` with no `name` key, so GitHub reports the check as `e2e`
def test_e2e_workflow_name_and_job() -> None:
    workflow = _load()
    assert workflow["name"] == "E2E"
    assert list(workflow["jobs"]) == ["e2e"]
    assert "name" not in _job(workflow)
    assert _job(workflow)["runs-on"] == "ubuntu-latest"


# AC1: push to main and a manual start only. Never a pull request trigger or a schedule
def test_e2e_workflow_triggers() -> None:
    workflow = _load()
    assert trigger_problems(workflow) == []
    text = E2E_WORKFLOW.read_text(encoding="utf-8")
    for event in ("pull_request", "pull_request_target", "schedule", "workflow_run"):
        assert event not in _trigger(workflow), event
    assert "pull_request" not in text


# AC1 adversarial: every added or widened trigger is detected
@pytest.mark.parametrize(
    "mutate",
    [
        lambda t: t.__setitem__("pull_request", None),
        lambda t: t.__setitem__("pull_request_target", {"branches": ["main"]}),
        lambda t: t.__setitem__("schedule", [{"cron": "0 3 * * *"}]),
        lambda t: t.__setitem__("push", {"branches": ["main", "hermes/**"]}),
        lambda t: t.__setitem__("push", None),
        lambda t: t.__setitem__("workflow_dispatch", {"inputs": {"ref": {"type": "string"}}}),
        lambda t: t.pop("workflow_dispatch"),
    ],
    ids=["pr", "pr-target", "schedule", "other-branch", "every-push", "inputs", "no-manual"],
)
def test_adversarial_e2e_trigger_drift_detected(mutate: Callable[[dict], None]) -> None:
    workflow = copy.deepcopy(_load())
    mutate(_trigger(workflow))
    assert trigger_problems(workflow) != []


# AC2: a read-only token at workflow level, and no job widens it
def test_e2e_workflow_permissions() -> None:
    assert permission_problems(_load()) == []


# AC2 adversarial: a write permission or a job-level permission is detected
@pytest.mark.parametrize(
    "mutate",
    [
        lambda w: w["permissions"].__setitem__("contents", "write"),
        lambda w: w["permissions"].__setitem__("actions", "write"),
        lambda w: w.__setitem__("permissions", "write-all"),
        lambda w: w.pop("permissions"),
        lambda w: w["jobs"]["e2e"].__setitem__("permissions", {"pull-requests": "write"}),
    ],
    ids=["contents-write", "actions-write", "write-all", "default-token", "job-level"],
)
def test_adversarial_e2e_permission_drift_detected(mutate: Callable[[dict], None]) -> None:
    workflow = copy.deepcopy(_load())
    mutate(workflow)
    assert permission_problems(workflow) != []


# AC2: no secret reaches the job
def test_e2e_workflow_has_no_secrets() -> None:
    text = E2E_WORKFLOW.read_text(encoding="utf-8")
    assert "secrets." not in text and "secrets[" not in text
    assert "GITHUB_TOKEN" not in text and "github.token" not in text


# AC2: one run per ref at a time, never cancelled, and a job limit
def test_e2e_workflow_concurrency_and_timeout() -> None:
    workflow = _load()
    assert workflow["concurrency"] == {
        "group": "e2e-${{ github.ref }}",
        "cancel-in-progress": False,
    }
    assert _job(workflow)["timeout-minutes"] == TIMEOUT_MINUTES


def action_problems(workflow: dict, ci: dict) -> list[str]:
    """Empty when the actions are checkout and setup-uv at the ci.yml versions, and upload-artifact.

    Packet 020: ci.yml and e2e.yml must use the same setup-uv tag."""
    uses = _uses(workflow)
    ci_uses = _uses(ci)
    expected = {
        "actions/checkout": ci_uses["actions/checkout"],
        "astral-sh/setup-uv": ci_uses["astral-sh/setup-uv"],
        "actions/upload-artifact": "v7",
    }
    problems = [f"{name}@{uses.get(name)}, expected @{version}"
                for name, version in expected.items() if uses.get(name) != version]  # fmt: skip
    return problems + [f"unexpected action {name}" for name in uses if name not in expected]


# AC3: checkout and setup-uv as in ci.yml, upload-artifact pinned the same way (major tag)
def test_e2e_workflow_actions_match_ci() -> None:
    uses = _uses(_load())
    assert action_problems(_load(), _load(WORKFLOWS / "ci.yml")) == []
    assert "actions/setup-node" not in uses, "the host needs no Node: the runner image has it"


def _set_setup_uv(workflow: dict, tag: str) -> None:
    for job in workflow["jobs"].values():
        for step in job["steps"]:
            if step.get("uses", "").startswith("astral-sh/setup-uv@"):
                step["uses"] = f"astral-sh/setup-uv@{tag}"


def _next_patch(tag: str) -> str:
    """`v10.4.1` -> `v10.4.2`: another tag on the same line."""
    major, minor, patch = tag.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


# Packet 020 AC3, AC4: a different setup-uv tag in one of the two files is a mismatch, even when
# both tags are on the 10 line
@pytest.mark.parametrize("changed", ["e2e", "ci"])
def test_adversarial_e2e_setup_uv_mismatch_detected(changed: str) -> None:
    workflows = {"e2e": _load(), "ci": _load(WORKFLOWS / "ci.yml")}
    copies = copy.deepcopy(workflows)
    current = {_uses(workflow)["astral-sh/setup-uv"] for workflow in workflows.values()}
    new_tag = _next_patch(_uses(workflows[changed])["astral-sh/setup-uv"])
    assert new_tag not in current, "the mutation must change the tag"
    assert is_setup_uv_line(f"astral-sh/setup-uv@{new_tag}")
    _set_setup_uv(copies[changed], new_tag)
    assert _uses(copies[changed])["astral-sh/setup-uv"] == new_tag
    assert action_problems(workflows["e2e"], workflows["ci"]) == []
    assert action_problems(copies["e2e"], copies["ci"]) != []
    # The same new tag in both files is no mismatch.
    _set_setup_uv(copies["e2e" if changed == "ci" else "ci"], new_tag)
    assert action_problems(copies["e2e"], copies["ci"]) == []


STEP_USES = ["actions/checkout@v7", SETUP_UV, "actions/upload-artifact@v7"]
STEP_LABELS = [STEP_USES[0], SETUP_UV, "Browser smoke test", STEP_USES[2], "Remove leftovers"]


def _step_labels(steps: list[dict]) -> list[object]:
    """The `uses` value of each step, or its name when it has none, with setup-uv masked."""
    return mask_setup_uv([step.get("uses", step.get("name")) for step in steps])


def _step_uses(steps: list[dict]) -> list[str]:
    return [step["uses"] for step in steps if "uses" in step]


# AC3: Python 3.14 only, no project install, and `make e2e-dev` with pipefail and a run log
def test_e2e_workflow_steps() -> None:
    workflow = _load()
    assert _job(workflow)["env"] == {"UV_NO_PROJECT": "1"}
    steps = _steps(workflow)
    assert _step_labels(steps) == STEP_LABELS
    assert mask_setup_uv(_step_uses(steps)) == STEP_USES
    assert "with" not in steps[0], "the smoke test needs no git history"
    smoke = _step(workflow, "Browser smoke test")
    # `shell: bash` runs `bash -eo pipefail`, so the tee does not hide a failed run.
    assert smoke["shell"] == "bash"
    assert smoke["run"].strip() == RUN_STEP
    assert "if" not in smoke
    runs = "\n".join(step.get("run", "") for step in steps)
    assert "make sync" not in runs and "npm" not in runs and "uv sync" not in runs


# Packet 020 review round 2: the old placeholder text, the repr of the placeholder and a v11 tag
# fail the step check. action_problems alone passes them, because ci.yml gets the same value.
@pytest.mark.parametrize("tag", ["<v10 line>", "<setup-uv v10 line>", "v11.0.0"])
def test_adversarial_e2e_setup_uv_literal_detected(tag: str) -> None:
    workflows = {"e2e": _load(), "ci": _load(WORKFLOWS / "ci.yml")}
    for workflow in workflows.values():
        _set_setup_uv(workflow, tag)
    assert action_problems(workflows["e2e"], workflows["ci"]) == []
    assert _step_labels(_steps(workflows["e2e"])) != STEP_LABELS
    assert mask_setup_uv(_step_uses(_steps(workflows["e2e"]))) != STEP_USES


# Packet 020 review round 2: a step that only has the name of the setup-uv action is no setup-uv
# step. The label list alone cannot tell a name from a `uses` value.
def test_adversarial_e2e_setup_uv_as_step_name_detected() -> None:
    workflow = _load()
    (setup,) = [step for step in _steps(workflow) if "setup-uv" in step.get("uses", "")]
    setup["name"] = setup.pop("uses")
    setup["run"] = "true"
    assert _step_labels(_steps(workflow)) == STEP_LABELS
    assert mask_setup_uv(_step_uses(_steps(workflow))) != STEP_USES


# AC4: the failure files are uploaded only after a failure, for 7 days, then the cleanup runs
def test_e2e_workflow_failure_artifact() -> None:
    workflow = _load()
    upload = _step(workflow, "Upload failure files")
    assert upload["if"] == "failure()"
    assert upload["uses"] == "actions/upload-artifact@v7"
    # No `include-hidden-files`: the action leaves hidden files out by default.
    assert upload["with"] == UPLOAD


def uploaded(patterns: list[str], path: str) -> bool:
    """Whether an include-only path list selects a file, with the globstar of @actions/glob.

    Upload-artifact also leaves out hidden files by default, as the action does."""
    if any(part.startswith(".") for part in PurePosixPath(path).parts):
        return False
    return any(PurePosixPath(path).full_match(pattern) for pattern in patterns)


def artifact_problems(upload: dict) -> list[str]:
    """Empty when the upload is an include-only allowlist that selects every safe file and no
    trace, page snapshot, video, attachment or other file of the result folder."""
    patterns = [line.strip() for line in upload["with"]["path"].splitlines() if line.strip()]
    problems = [f"exclude pattern {p}" for p in patterns if p.startswith("!")]
    if upload["with"].get("include-hidden-files") not in (None, False):
        problems.append("include-hidden-files")
    problems += [f"missing {path}" for path in SAFE_FILES if not uploaded(patterns, path)]
    problems += [f"uploads {path}" for path in UNSAFE_FILES if uploaded(patterns, path)]
    return problems


# Packet 016 round 2, AC4: no trace, page snapshot or video can go into the public artifact
def test_e2e_artifact_holds_no_trace() -> None:
    upload = _step(_load(), "Upload failure files")
    assert artifact_problems(upload) == []
    # The config writes only the failure files that the allowlist knows: no video.
    config = Path("e2e/playwright.config.ts").read_text(encoding="utf-8")
    assert 'trace: "retain-on-failure",' in config
    assert 'screenshot: "only-on-failure",' in config
    assert "video" not in config


# Packet 016 round 2, AC4 adversarial: the whole folder, a wildcard, a trace pattern, an
# exclude list or hidden files each put a trace or a snapshot into the artifact
@pytest.mark.parametrize(
    "path",
    [
        "e2e/test-results/",
        "e2e/test-results/**",
        "e2e/test-results/**/*",
        "e2e/test-results/*/playwright/**",
        "e2e/test-results/*/playwright/**/*.zip",
        "e2e/test-results/*/playwright/**/*.md",
        "e2e/test-results/\n!e2e/test-results/**/trace.zip",
    ],
    ids=["folder", "globstar", "everything", "playwright", "zip", "md", "exclude-list"],
)
def test_adversarial_e2e_artifact_drift_detected(path: str) -> None:
    upload = copy.deepcopy(_step(_load(), "Upload failure files"))
    upload["with"]["path"] = path
    assert artifact_problems(upload) != []


def test_adversarial_e2e_artifact_hidden_files_detected() -> None:
    upload = copy.deepcopy(_step(_load(), "Upload failure files"))
    upload["with"]["include-hidden-files"] = True
    assert artifact_problems(upload) != []


# AC4: `make e2e-clean` always runs, after the upload
def test_e2e_workflow_clean_always() -> None:
    workflow = _load()
    clean = _step(workflow, "Remove leftovers")
    assert clean["if"] == "always()"
    assert clean["run"].strip() == "make e2e-clean"
    steps = _steps(workflow)
    assert steps.index(clean) == steps.index(_step(workflow, "Upload failure files")) + 1
