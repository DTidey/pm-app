"""Packet 083: the changelog rules of `.github/scripts/validate_pr.py`."""

from __future__ import annotations

import importlib.util
import json
import subprocess  # nosec B404
from pathlib import Path
from types import ModuleType

import pytest

SCRIPTS = Path(".github/scripts").resolve()
FRAGMENTS = "docs/changelog/unreleased"
HEADER = (
    "# Changelog\n\nRelease policy:\n- A packet does not edit this file.\n\n"
    "## Unreleased\n\n### Added\n- Old entry one.\n- Old entry two.\n\n"
)
RELEASED = "## 0.1.0 - 2026-01-01\n\n### Added\n- First release.\n"
CHANGELOG = HEADER + RELEASED
BASE_FILES = {
    "CHANGELOG.md": CHANGELOG,
    f"{FRAGMENTS}/README.md": "# Fragments\n",
}
BODY = "Docs-only change.\n"
BRANCH = "hermes/fix/typo"
GOOD_FRAGMENT = "### Fixed\n- A typo.\n"


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str) -> str:
    cmd = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args]
    return subprocess.check_output(cmd, text=True).strip()  # nosec B603


def _write(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")


def _commit(repo: Path, message: str) -> str:
    _git(repo, "add", "-A", ".")
    _git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _base(repo: Path, extra: dict[str, str] | None = None) -> str:
    _git(repo, "init", "-q")
    _write(repo, {**BASE_FILES, **(extra or {})})
    return _commit(repo, "base")


def _run(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    base: str,
    head_ref: str | None = BRANCH,
    body: str = BODY,
    commit: bool = True,
) -> int:
    head = _commit(repo, "change") if commit else _git(repo, "rev-parse", "HEAD")
    head_part: dict[str, str] = {"sha": head}
    if head_ref is not None:
        head_part["ref"] = head_ref
    event = {"pull_request": {"body": body, "base": {"sha": base}, "head": head_part}}
    event_path = repo.parent / f"{repo.name}-event.json"
    event_path.write_text(json.dumps(event), encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    monkeypatch.chdir(repo)
    return int(_load("validate_pr").main())


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    return path


# AC2: an added line in `## Unreleased` is refused, and the message names the fragment.
@pytest.mark.parametrize(
    ("body", "fragment"),
    [
        (BODY, f"{FRAGMENTS}/fix-typo.md"),
        (
            "Spec: docs/specs/083-changelog-ci-checks.md\n",
            f"{FRAGMENTS}/083-changelog-ci-checks.md",
        ),
    ],
)
def test_added_unreleased_line_refused(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    body: str,
    fragment: str,
) -> None:
    base = _base(repo)
    text = CHANGELOG.replace("- Old entry two.\n", "- Old entry two.\n- New entry.\n")
    _write(repo, {"CHANGELOG.md": text})
    assert _run(repo, monkeypatch, base, body=body) == 1
    out = capsys.readouterr().out
    assert "adds lines to `## Unreleased` (head lines 11)" in out
    assert f"Write the entry in {fragment} instead." in out


def test_missing_ref_and_spec_names_the_stem_placeholder(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    base = _base(repo)
    _write(repo, {"CHANGELOG.md": CHANGELOG.replace("## Unreleased\n\n", "## Unreleased\n\n- X\n")})
    assert _run(repo, monkeypatch, base, head_ref=None) == 1
    assert f"{FRAGMENTS}/<packet file stem>.md instead" in capsys.readouterr().out


# AC2: a changed line counts as an added line.
def test_changed_unreleased_line_refused(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base = _base(repo)
    _write(repo, {"CHANGELOG.md": CHANGELOG.replace("Old entry one.", "Old entry 1.")})
    assert _run(repo, monkeypatch, base) == 1


# AC3: a release PR made by `changelog_fragments.py release` passes.
def test_release_pr_passes(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base = _base(repo, {f"{FRAGMENTS}/fix-typo.md": GOOD_FRAGMENT})
    release = _load("changelog_fragments").main
    assert release(["--root", str(repo), "release", "0.2.0", "--date", "2026-12-22"]) == 0
    text = (repo / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## Unreleased\n\n## 0.2.0 - 2026-12-22\n" in text
    assert not (repo / FRAGMENTS / "fix-typo.md").exists()
    assert _run(repo, monkeypatch, base) == 0


# AC3: edits outside `## Unreleased` pass.
@pytest.mark.parametrize(
    "text",
    [
        CHANGELOG.replace(
            "- A packet does not edit", "- New policy line.\n- A packet does not edit"
        ),
        CHANGELOG.replace("- First release.", "- First release, corrected."),
        CHANGELOG.replace("- Old entry two.\n", ""),
        CHANGELOG.replace("### Added\n- Old entry one.\n", "### Added\n- Old entry one.\n\n"),
    ],
    ids=["policy-line", "released-section", "deleted-line", "blank-line"],
)
def test_changes_outside_unreleased_pass(
    repo: Path, monkeypatch: pytest.MonkeyPatch, text: str
) -> None:
    base = _base(repo)
    _write(repo, {"CHANGELOG.md": text})
    assert _run(repo, monkeypatch, base) == 0


# AC3: a PR that does not touch CHANGELOG.md passes.
def test_pr_without_changelog_passes(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base = _base(repo)
    _write(repo, {f"{FRAGMENTS}/fix-typo.md": GOOD_FRAGMENT})
    assert _run(repo, monkeypatch, base) == 0


# Adversarial: a line at the end of the section, a second Unreleased heading, diff-like text.
@pytest.mark.parametrize(
    "text",
    [
        CHANGELOG.replace(RELEASED, "- Sneaked in.\n" + RELEASED),
        CHANGELOG + "\n## Unreleased\n\n- Second section.\n",
        CHANGELOG.replace("- Old entry two.\n", "- Old entry two.\n+++ b/CHANGELOG.md\n"),
        CHANGELOG.replace("- Old entry two.\n", "- Old entry two.\n@@ -1 +40 @@\n- Next.\n"),
        CHANGELOG.replace("## Unreleased\n", "## Unreleased\n### Security\n- New.\n"),
    ],
    ids=["before-next-heading", "second-unreleased", "plus-line", "hunk-like-line", "heading"],
)
def test_adversarial_additions_refused(
    repo: Path, monkeypatch: pytest.MonkeyPatch, text: str
) -> None:
    base = _base(repo)
    _write(repo, {"CHANGELOG.md": text})
    assert _run(repo, monkeypatch, base) == 1


# Adversarial: the head working tree differs from head.sha. The rule reads the commit.
def test_rule_reads_head_commit_not_working_tree(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _base(repo)
    _write(
        repo, {"CHANGELOG.md": CHANGELOG.replace("- Old entry two.\n", "- Old entry two.\n- X\n")}
    )
    _commit(repo, "add")
    _write(repo, {"CHANGELOG.md": CHANGELOG})
    assert _run(repo, monkeypatch, base, commit=False) == 1


# AC4: the name of an added unnumbered fragment must match the head branch.
@pytest.mark.parametrize(
    ("ref", "name", "code"),
    [
        (BRANCH, "fix-typo.md", 0),
        ("fix/typo", "fix-typo.md", 0),
        (BRANCH, "fix-typos.md", 1),
        (BRANCH, "hermes-fix-typo.md", 1),
        ("hermes/packet-083-changelog-ci-checks", "fix-typo.md", 1),
    ],
)
def test_unnumbered_fragment_name_checked(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    ref: str,
    name: str,
    code: int,
) -> None:
    base = _base(repo)
    _write(repo, {f"{FRAGMENTS}/{name}": GOOD_FRAGMENT})
    assert _run(repo, monkeypatch, base, head_ref=ref) == code
    out = capsys.readouterr().out
    expected = ref.removeprefix("hermes/").replace("/", "-")
    assert (f"Use {FRAGMENTS}/{expected}.md" in out) is (code == 1)


# AC4: numbered fragments, the folder README, edits and deletes are outside the branch rule.
@pytest.mark.parametrize(
    "change",
    ["numbered", "readme", "edit", "delete", "nested"],
)
def test_branch_rule_ignores_other_changes(
    repo: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    other = f"{FRAGMENTS}/other-branch.md"
    base = _base(repo, {other: GOOD_FRAGMENT})
    if change == "numbered":
        _write(repo, {f"{FRAGMENTS}/083-changelog-ci-checks.md": GOOD_FRAGMENT})
    elif change == "readme":
        _write(repo, {f"{FRAGMENTS}/README.md": "# Fragments, new text\n"})
    elif change == "edit":
        _write(repo, {other: "### Fixed\n- Another typo.\n"})
    elif change == "delete":
        (repo / other).unlink()
    else:
        _write(repo, {f"{FRAGMENTS}/sub/x.md": GOOD_FRAGMENT})
    assert _run(repo, monkeypatch, base) == 0


# Adversarial: a rename of another fragment to a wrong name counts as an added file.
def test_renamed_fragment_checked(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    other = f"{FRAGMENTS}/other-branch.md"
    base = _base(repo, {other: GOOD_FRAGMENT})
    _git(repo, "mv", other, f"{FRAGMENTS}/wrong-name.md")
    assert _run(repo, monkeypatch, base) == 1


# AC5: no head.ref, an empty or a non-string ref skips the branch rule with one notice line.
@pytest.mark.parametrize("ref", [None, "", 7])
def test_missing_head_ref_skips_branch_rule(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    ref: object,
) -> None:
    base = _base(repo)
    _write(repo, {f"{FRAGMENTS}/not-the-branch.md": GOOD_FRAGMENT})
    head = _commit(repo, "change")
    head_part: dict[str, object] = {"sha": head}
    if ref is not None:
        head_part["ref"] = ref
    event = {"pull_request": {"body": BODY, "base": {"sha": base}, "head": head_part}}
    event_path = repo.parent / "event.json"
    event_path.write_text(json.dumps(event), encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    monkeypatch.chdir(repo)
    assert _load("validate_pr").main() == 0
    out = capsys.readouterr().out
    notices = [line for line in out.splitlines() if line.startswith("Notice:")]
    assert notices == [
        "Notice: the event has no pull_request.head.ref. Skipping the fragment branch check."
    ]
    assert "PR validation passed." in out


def test_added_lines_numbers() -> None:
    mod = _load("validate_pr")
    diff = (
        "diff --git a/CHANGELOG.md b/CHANGELOG.md\n--- a/CHANGELOG.md\n+++ b/CHANGELOG.md\n"
        "@@ -3 +3,2 @@\n-old\n+new\n+next\n@@ -9,0 +11 @@\n++++ text\n"
        "\\ No newline at end of file\n"
    )
    assert mod.added_lines(diff) == [(3, "new"), (4, "next"), (11, "+++ text")]


def test_unreleased_line_numbers() -> None:
    mod = _load("validate_pr")
    text = "# C\n- see ## Unreleased\n## Unreleased\n\n- a\n##\tv1\n- b\n## Unreleased\n- c"
    assert mod.unreleased_line_numbers(text) == {3, 4, 5, 8, 9}
