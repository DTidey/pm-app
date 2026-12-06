from __future__ import annotations

import importlib.util
import json
import subprocess  # nosec B404
from pathlib import Path

import pytest


def _load_validate_pr_module():
    script_path = Path(".github/scripts/validate_pr.py")
    spec = importlib.util.spec_from_file_location("validate_pr", script_path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_is_docs_only_allows_markdown_and_known_root_files() -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/specs/009-new-feature.md",
        ".ai/roles/00_spec_writer.md",
        ".github/PULL_REQUEST_TEMPLATE.md",
        "README.md",
        "CHANGELOG.md",
    ]
    assert mod.is_docs_only(files) is True


def test_is_docs_only_rejects_code_like_changes_under_dot_github() -> None:
    mod = _load_validate_pr_module()
    files = [
        ".github/scripts/validate_pr.py",
        ".github/workflows/ci.yml",
    ]
    assert mod.is_docs_only(files) is False


def test_is_docs_only_rejects_non_markdown_under_docs_and_ai() -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/generator.py",
        ".ai/templates/spec_template.yaml",
    ]
    assert mod.is_docs_only(files) is False


def test_is_docs_only_rejects_dependency_and_tooling_changes() -> None:
    mod = _load_validate_pr_module()
    files = [
        "pyproject.toml",
        "uv.lock",
        "Makefile",
        ".pre-commit-config.yaml",
    ]
    assert mod.is_docs_only(files) is False


def test_extract_spec_link_returns_first_match() -> None:
    mod = _load_validate_pr_module()
    body = """
## Spec
- Link to docs/specs/001-first-spec.md
- Backup link docs/specs/002-second-spec.md
"""
    assert mod.extract_spec_link(body) == "docs/specs/001-first-spec.md"


def test_checked_ac_ids_parses_only_checked_items() -> None:
    mod = _load_validate_pr_module()
    body = """
## Acceptance criteria
- [x] AC1 implemented
- [X] AC2 implemented
- [ ] AC3 pending
"""
    assert mod.checked_ac_ids(body) == {"AC1", "AC2"}


def test_spec_ac_ids_extracts_defined_acceptance_criteria(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(
        "\n".join(
            [
                "# Feature",
                "",
                "## Acceptance criteria",
                "- AC1: first requirement",
                "- AC2: second requirement",
                "- AC10: tenth requirement",
            ]
        ),
        encoding="utf-8",
    )
    assert mod.spec_ac_ids(str(spec_file)) == {"AC1", "AC2", "AC10"}


def test_checked_acs_can_be_compared_against_spec_ids(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(
        "\n".join(
            [
                "## Acceptance criteria",
                "- AC1: first requirement",
                "- AC2: second requirement",
            ]
        ),
        encoding="utf-8",
    )
    body = """
- [x] AC1 done
- [x] AC3 done
"""
    unknown = sorted(mod.checked_ac_ids(body) - mod.spec_ac_ids(str(spec_file)))
    assert unknown == ["AC3"]


def test_changed_specs_ignores_specs_readme() -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/specs/README.md",
        "docs/specs/001-feature-a.md",
        "docs/specs/002-feature-b.md",
    ]
    assert mod.changed_specs(files) == {
        "docs/specs/001-feature-a.md",
        "docs/specs/002-feature-b.md",
    }


def test_is_dependabot_dependency_only_allows_dependency_files() -> None:
    mod = _load_validate_pr_module()
    files = [
        "pyproject.toml",
        "uv.lock",
        ".github/workflows/ci.yml",
    ]
    assert mod.is_dependabot_dependency_only(files) is True


def test_is_dependabot_dependency_only_rejects_regular_source_changes() -> None:
    mod = _load_validate_pr_module()
    files = [
        "pyproject.toml",
        "backend/app/main.py",
    ]
    assert mod.is_dependabot_dependency_only(files) is False


def test_linked_spec_must_be_in_changed_specs() -> None:
    files = {
        "docs/specs/001-other-spec.md",
        "docs/specs/002-second-spec.md",
    }
    assert "docs/specs/003-linked-spec.md" not in files


def test_missing_acs_can_be_compared_against_spec_ids(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(
        "\n".join(
            [
                "## Acceptance criteria",
                "- AC1: first requirement",
                "- AC2: second requirement",
                "- AC10: tenth requirement",
            ]
        ),
        encoding="utf-8",
    )
    body = """
- [x] AC1 done
"""
    missing = sorted(mod.spec_ac_ids(str(spec_file)) - mod.checked_ac_ids(body))
    assert missing == ["AC10", "AC2"]


def test_test_plan_path_matches_spec_slug() -> None:
    mod = _load_validate_pr_module()
    assert (
        mod.test_plan_path_for_spec("docs/specs/003-linked-spec.md")
        == "docs/test-plans/003-linked-spec.md"
    )


def test_pr_draft_path_matches_spec_slug() -> None:
    mod = _load_validate_pr_module()
    assert (
        mod.pr_draft_path_for_spec("docs/specs/003-linked-spec.md")
        == ".ai/pr-description/003-linked-spec.md"
    )


def test_artifact_has_spec_link_detects_matching_spec(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    draft_file = tmp_path / "003-linked-spec.md"
    draft_file.write_text(
        "\n".join(
            [
                "## Spec",
                "- Spec: docs/specs/003-linked-spec.md",
            ]
        ),
        encoding="utf-8",
    )
    assert mod.artifact_has_spec_link(str(draft_file), "docs/specs/003-linked-spec.md") is True


def test_artifact_checked_ac_ids_reads_from_file(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    draft_file = tmp_path / "003-linked-spec.md"
    draft_file.write_text(
        "\n".join(
            [
                "## Acceptance Criteria",
                "- [x] AC1 done",
                "- [X] AC2 done",
                "- [ ] AC3 pending",
            ]
        ),
        encoding="utf-8",
    )
    assert mod.artifact_checked_ac_ids(str(draft_file)) == {"AC1", "AC2"}


def test_has_numbered_packet_name_requires_three_digit_prefix() -> None:
    mod = _load_validate_pr_module()
    assert mod.has_numbered_packet_name("docs/specs/003-linked-spec.md") is True
    assert mod.has_numbered_packet_name("docs/specs/linked-spec.md") is False


@pytest.mark.parametrize(
    "path",
    [
        "docs/specs/03-linked-spec.md",
        "docs/specs/0003-linked-spec.md",
        "docs/test-plans/03-linked-spec.md",
        ".ai/pr-description/0003-linked-spec.md",
    ],
)
def test_has_numbered_packet_name_rejects_two_and_four_digit_prefixes(path: str) -> None:
    mod = _load_validate_pr_module()
    assert mod.has_numbered_packet_name(path) is False


@pytest.mark.parametrize(
    "body",
    [
        "Spec: docs/specs/03-linked-spec.md",
        "Spec: docs/specs/0003-linked-spec.md",
    ],
)
def test_spec_link_rejects_two_and_four_digit_prefixes(body: str) -> None:
    mod = _load_validate_pr_module()
    assert mod.has_spec_link(body) is False
    assert mod.extract_spec_link(body) is None


def test_spec_link_accepts_three_digit_prefix() -> None:
    mod = _load_validate_pr_module()
    body = "Spec: `docs/specs/001-adopt-spec-first-workflow.md`"
    assert mod.extract_spec_link(body) == "docs/specs/001-adopt-spec-first-workflow.md"


# Packet 002 AC14: the uv files and the two web npm files, nothing else in web/
def test_dependabot_allowed_root_files_are_exact() -> None:
    mod = _load_validate_pr_module()
    assert mod.DEPENDABOT_ALLOWED_ROOT_FILES == {
        "pyproject.toml",
        "uv.lock",
        "web/package.json",
        "web/package-lock.json",
        "Dockerfile",
        "deploy/compose/compose.yaml",
        "e2e/package.json",
        "e2e/package-lock.json",
        "e2e/Dockerfile",
    }
    assert mod.is_dependabot_dependency_only(["requirements.txt"]) is False
    # Packet 016 AC7: the e2e npm files and the runner image only, not the rest of e2e/.
    assert mod.is_dependabot_dependency_only(["e2e/package.json", "e2e/package-lock.json"])
    assert mod.is_dependabot_dependency_only(["e2e/Dockerfile"]) is True
    assert mod.is_dependabot_dependency_only(["e2e/package.json", "e2e/run_e2e.py"]) is False
    assert mod.is_dependabot_dependency_only(["e2e/tests/sign-in.spec.ts"]) is False
    # Packet 003 AC12: the Dockerfile and the compose file only, not the rest of deploy/.
    assert mod.is_dependabot_dependency_only(["Dockerfile", "deploy/compose/compose.yaml"])
    assert mod.is_dependabot_dependency_only(["Dockerfile", "deploy/nginx/nginx.conf"]) is False
    assert mod.is_dependabot_dependency_only(["web/package.json"]) is True
    assert mod.is_dependabot_dependency_only(["web/package.json", "web/src/App.tsx"]) is False
    assert mod.is_dependabot_dependency_only(["package.json"]) is False


SPEC_TEXT = "# Spec\n\n## Acceptance criteria\n- AC1: first\n- AC2: second\n"
CHECKED = "- [x] AC1 first\n- [x] AC2 second\n"


def _git(repo: Path, *args: str) -> str:
    cmd = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args]
    return subprocess.check_output(cmd, text=True).strip()  # nosec B603


def _packet_repo(tmp_path: Path, stem: str, draft_body: str) -> tuple[str, str]:
    """Create a repository with one base commit and one packet commit. Return the two SHAs."""
    _git(tmp_path, "init", "-q")
    (tmp_path / "README.md").write_text("base\n", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")
    files = {
        f"docs/specs/{stem}.md": SPEC_TEXT,
        f"docs/test-plans/{stem}.md": "# Test plan\n",
        f".ai/pr-description/{stem}.md": draft_body,
        "Makefile": "test:\n\ttrue\n",
    }
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "packet")
    return base, _git(tmp_path, "rev-parse", "HEAD")


def _run_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stem: str, body: str) -> int:
    spec_link = f"docs/specs/{stem}.md"
    base, head = _packet_repo(tmp_path, stem, f"Spec: `{spec_link}`\n{CHECKED}")
    event = {"pull_request": {"body": body, "base": {"sha": base}, "head": {"sha": head}}}
    event_path = tmp_path / "event.json"
    event_path.write_text(json.dumps(event), encoding="utf-8")
    module = _load_validate_pr_module()
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    monkeypatch.chdir(tmp_path)
    return module.main()


def test_main_passes_for_complete_three_digit_packet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    body = f"Spec: `docs/specs/001-new-thing.md`\n{CHECKED}"
    assert _run_main(tmp_path, monkeypatch, "001-new-thing", body) == 0


def test_main_fails_when_one_ac_is_unchecked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    body = "Spec: `docs/specs/001-new-thing.md`\n- [x] AC1 first\n- [ ] AC2 second\n"
    assert _run_main(tmp_path, monkeypatch, "001-new-thing", body) == 1
    assert "must check every acceptance criterion" in capsys.readouterr().out


@pytest.mark.parametrize("stem", ["01-new-thing", "0001-new-thing"])
def test_main_fails_for_two_and_four_digit_packets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], stem: str
) -> None:
    body = f"Spec: `docs/specs/{stem}.md`\n{CHECKED}"
    assert _run_main(tmp_path, monkeypatch, stem, body) == 1
    assert "three-digit prefix" in capsys.readouterr().out


def _write(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")


def _run_pr(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    body: str,
    head_files: dict[str, str],
    base_files: dict[str, str] | None = None,
    remove: tuple[str, ...] = (),
) -> int:
    """Run main() on a PR that adds `head_files` and removes `remove` from `base_files`."""
    _git(tmp_path, "init", "-q")
    _write(tmp_path, {"README.md": "base\n", **(base_files or {})})
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")
    _write(tmp_path, head_files)
    for rel in remove:
        _git(tmp_path, "rm", "-q", rel)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "change")
    head = _git(tmp_path, "rev-parse", "HEAD")
    event = {"pull_request": {"body": body, "base": {"sha": base}, "head": {"sha": head}}}
    event_path = tmp_path / "event.json"
    event_path.write_text(json.dumps(event), encoding="utf-8")
    module = _load_validate_pr_module()
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    monkeypatch.chdir(tmp_path)
    return module.main()


GOOD_BODY = f"Spec: `docs/specs/001-new-thing.md`\n{CHECKED}"
GOOD_PACKET = {
    "docs/specs/001-new-thing.md": SPEC_TEXT,
    "docs/test-plans/001-new-thing.md": "# Test plan\n",
    ".ai/pr-description/001-new-thing.md": GOOD_BODY,
    "Makefile": "test:\n\ttrue\n",
}
PACKET_DIRS = ["docs/specs", "docs/test-plans", ".ai/pr-description"]
BAD_NAMES = ["01-x.md", "0001-x.md", "x.md"]


@pytest.mark.parametrize("name", BAD_NAMES)
@pytest.mark.parametrize("folder", PACKET_DIRS)
def test_main_fails_for_bad_name_next_to_good_packet(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    folder: str,
    name: str,
) -> None:
    files = {**GOOD_PACKET, f"{folder}/{name}": "# Extra\n"}
    assert _run_pr(tmp_path, monkeypatch, GOOD_BODY, files) == 1
    out = capsys.readouterr().out
    assert "three-digit prefix" in out and f"{folder}/{name}" in out


@pytest.mark.parametrize("name", BAD_NAMES)
@pytest.mark.parametrize("folder", PACKET_DIRS)
def test_main_fails_for_bad_name_in_docs_only_pr(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    folder: str,
    name: str,
) -> None:
    files = {f"{folder}/{name}": "# Notes\n"}
    assert _run_pr(tmp_path, monkeypatch, "Docs only.", files) == 1
    assert f"{folder}/{name}" in capsys.readouterr().out


def test_main_allows_readme_in_packet_folders(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {f"{folder}/README.md": "# Folder\n" for folder in PACKET_DIRS}
    assert _run_pr(tmp_path, monkeypatch, "Docs only.", files) == 0


def test_invalid_packet_paths_exempts_readme_and_gitkeep(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/specs/README.md",
        ".ai/pr-description/.gitkeep",
        ".ai/pr-description/01-x.md",
        "docs/other/01-x.md",
    ]
    _write(tmp_path, dict.fromkeys(files, ""))
    monkeypatch.chdir(tmp_path)
    assert mod.invalid_packet_paths(files, set()) == [".ai/pr-description/01-x.md"]


# Adversarial: renaming a badly named old file to a good name must pass, not flag the old name
def test_main_allows_renaming_a_bad_name_away(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = {"docs/test-plans/01-old.md": "# Old\n"}
    head = {"docs/test-plans/001-old.md": "# Old\n"}
    remove = ("docs/test-plans/01-old.md",)
    assert _run_pr(tmp_path, monkeypatch, "Docs only.", head, base, remove) == 0


# Adversarial: a nested file under a packet folder is checked by its own name
def test_main_fails_for_nested_bad_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    files = {"docs/test-plans/sub/01-x.md": "# Nested\n"}
    assert _run_pr(tmp_path, monkeypatch, "Docs only.", files) == 1


# Regression (Codex re-review of 047ea76): git quotes non-ASCII paths and strip() drops trailing
# spaces, so these names slipped past the packet-folder check.
ODD_NAMES = ["01-café.md", "001-café.md", "001-x.md ", "01-x.md "]


@pytest.mark.parametrize("name", ODD_NAMES, ids=repr)
@pytest.mark.parametrize("folder", PACKET_DIRS)
def test_main_fails_for_non_ascii_or_trailing_space_name(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    folder: str,
    name: str,
) -> None:
    files = {**GOOD_PACKET, f"{folder}/{name}": "# Extra\n"}
    assert _run_pr(tmp_path, monkeypatch, GOOD_BODY, files) == 1
    assert f"{folder}/{name}" in capsys.readouterr().out


def test_changed_files_returns_raw_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _git(tmp_path, "init", "-q")
    _write(tmp_path, {"README.md": "base\n"})
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")
    _write(tmp_path, {"docs/a café.md": "x\n", "docs/b.md ": "x\n"})
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "change")
    module = _load_validate_pr_module()
    monkeypatch.chdir(tmp_path)
    assert module.changed_files(base, "HEAD") == ["docs/a café.md", "docs/b.md "]


# Regression (Codex review of 28c8f79): Unicode digits, case folding and `$` let these names pass.
LOOSE_REGEX_NAMES = ["001-caſe.md", "٠٠١-x.md", "001-Upper.md", "001-x.md\n"]


@pytest.mark.parametrize("name", LOOSE_REGEX_NAMES, ids=repr)
@pytest.mark.parametrize("folder", PACKET_DIRS)
def test_main_fails_for_names_the_loose_regex_accepted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, folder: str, name: str
) -> None:
    files = {**GOOD_PACKET, f"{folder}/{name}": "# Extra\n"}
    assert _run_pr(tmp_path, monkeypatch, GOOD_BODY, files) == 1


@pytest.mark.parametrize("folder", PACKET_DIRS)
def test_main_passes_for_valid_extra_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, folder: str
) -> None:
    files = {**GOOD_PACKET, f"{folder}/002-valid-name-2.md": "# Extra\n"}
    assert _run_pr(tmp_path, monkeypatch, GOOD_BODY, files) == 0


@pytest.mark.parametrize(
    "name", ["01-x.md", "001-x.md\n", "001-caſe.md", "001-Upper.md", "٠٠١-x.md"], ids=repr
)
def test_has_numbered_packet_name_rejects_loose_names(name: str) -> None:
    assert _load_validate_pr_module().has_numbered_packet_name(f"docs/specs/{name}") is False


@pytest.mark.parametrize(
    "body",
    [
        "Spec: docs/specs/001-caſe.md",
        "Spec: docs/specs/٠٠١-x.md",
        "Spec: docs/specs/001-Upper.md",
        "Spec: DOCS/SPECS/001-x.md",
    ],
)
def test_spec_link_rejects_loose_forms(body: str) -> None:
    assert _load_validate_pr_module().extract_spec_link(body) is None


# Regression (Codex review of 28c8f79): text mode turned `\r` into `\n`, so the name was skipped.
def test_main_fails_for_carriage_return_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {**GOOD_PACKET, "docs/test-plans/01-x.md\r": "# Extra\n"}
    assert _run_pr(tmp_path, monkeypatch, GOOD_BODY, files) == 1


def test_changed_files_keeps_carriage_return(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _git(tmp_path, "init", "-q")
    _write(tmp_path, {"README.md": "base\n"})
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")
    _write(tmp_path, {"docs/test-plans/01-x.md\r": "x\n"})
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "change")
    module = _load_validate_pr_module()
    monkeypatch.chdir(tmp_path)
    assert module.changed_files(base, "HEAD") == ["docs/test-plans/01-x.md\r"]


# A changed packet path that is not on disk and not deleted cannot be checked, so it fails.
def test_invalid_packet_paths_flags_missing_files_that_are_not_deleted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mod = _load_validate_pr_module()
    monkeypatch.chdir(tmp_path)
    files = ["docs/test-plans/001-gone.md", "docs/test-plans/001-missing.md"]
    deleted = {"docs/test-plans/001-gone.md"}
    assert mod.invalid_packet_paths(files, deleted) == ["docs/test-plans/001-missing.md"]
