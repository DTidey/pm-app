#!/usr/bin/env python3
"""Validate PR process requirements for the multi-agent workflow."""

from __future__ import annotations

import json
import os
import re
import subprocess  # nosec B404
import sys
from pathlib import Path

NON_CODE_ROOT_FILES = {
    "README.md",
    "CHANGELOG.md",
}
NON_CODE_TEXT_EXTENSIONS = {".md", ".rst", ".txt"}
# Exact paths only. Keep in sync with allowedRootFiles in auto-manage-dependabot-prs.yml.
DEPENDABOT_ALLOWED_ROOT_FILES = {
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
# Packet names: three ASCII digits, a hyphen, a lowercase ASCII slug, `.md`. Explicit ASCII
# classes and no IGNORECASE, so Unicode digits and case folding (for example "ſ" to "s") fail.
PACKET_NAME = r"[0-9]{3}-[a-z0-9][a-z0-9-]*\.md"
SPEC_LINK_PATTERN = re.compile(rf"docs/specs/{PACKET_NAME}")
CHECKED_AC_PATTERN = re.compile(r"^- \[[xX]\]\s+(AC\d+)\b", flags=re.MULTILINE)
SPEC_AC_PATTERN = re.compile(r"^\s*-\s*(AC\d+):", flags=re.MULTILINE)
NUMBERED_PACKET_PATTERN = re.compile(PACKET_NAME)
PACKET_DIRS = ("docs/specs/", "docs/test-plans/", ".ai/pr-description/")
PACKET_DIR_EXEMPT_NAMES = {"README.md", ".gitkeep"}
# Changelog rules of packet 083. Same line and heading rules as changelog_fragments.py.
CHANGELOG = "CHANGELOG.md"
UNRELEASED = "## Unreleased"
LEVEL2_HEADING = re.compile(r"##[ \t]+(\S+)")
FRAGMENT_DIR = "docs/changelog/unreleased/"
FRAGMENT_README = FRAGMENT_DIR + "README.md"
PACKET_PREFIX = re.compile(r"[0-9]{3}-")
HUNK_HEADER = re.compile(r"@@ -[0-9]+(?:,[0-9]+)? \+([0-9]+)(?:,[0-9]+)? @@")


def git_paths(*args: str) -> list[str]:
    # Bytes and -z: git does not quote the paths, and text mode cannot turn "\r" into "\n".
    out = subprocess.check_output(["git", *args, "-z"])  # nosec B603 B607
    names = out.split(b"\0")
    if names and names[-1] == b"":
        names.pop()
    return [os.fsdecode(name) for name in names]


def changed_files(base: str, head: str) -> list[str]:
    return git_paths("diff", "--name-only", f"{base}...{head}")


def deleted_files(base: str, head: str) -> set[str]:
    return set(git_paths("diff", "--name-only", "--diff-filter=D", f"{base}...{head}"))


def is_non_code_path(path: str) -> bool:
    if path in NON_CODE_ROOT_FILES:
        return True

    suffix = Path(path).suffix.lower()
    if suffix in NON_CODE_TEXT_EXTENSIONS and path.startswith(("docs/", ".ai/", ".github/")):
        return True

    return False


def is_docs_only(files: list[str]) -> bool:
    if not files:
        return True
    for path in files:
        if is_non_code_path(path):
            continue
        return False
    return True


def has_spec_link(body: str) -> bool:
    return bool(SPEC_LINK_PATTERN.search(body))


def extract_spec_link(body: str) -> str | None:
    match = SPEC_LINK_PATTERN.search(body)
    if not match:
        return None
    return match.group(0)


def has_checked_ac(body: str) -> bool:
    return bool(CHECKED_AC_PATTERN.search(body))


def is_dependabot_allowed_path(path: str) -> bool:
    if path in DEPENDABOT_ALLOWED_ROOT_FILES:
        return True

    if path.startswith(".github/workflows/") and path.endswith((".yml", ".yaml")):
        return True

    return False


def is_dependabot_dependency_only(files: list[str]) -> bool:
    if not files:
        return False
    for path in files:
        if is_dependabot_allowed_path(path):
            continue
        return False
    return True


def checked_ac_ids(body: str) -> set[str]:
    return {ac_id.upper() for ac_id in CHECKED_AC_PATTERN.findall(body)}


def spec_ac_ids(spec_path: str) -> set[str]:
    content = Path(spec_path).read_text(encoding="utf-8")
    return {ac_id.upper() for ac_id in SPEC_AC_PATTERN.findall(content)}


def changed_specs(files: list[str]) -> set[str]:
    return {
        path
        for path in files
        if path.startswith("docs/specs/")
        and path.endswith(".md")
        and path != "docs/specs/README.md"
    }


def has_numbered_packet_name(path: str) -> bool:
    return bool(NUMBERED_PACKET_PATTERN.fullmatch(Path(path).name))


def invalid_packet_paths(files: list[str], deleted: set[str]) -> list[str]:
    """Changed packet-folder files with a bad name. Only deleted files are skipped.

    A changed path that is neither deleted nor a file on disk cannot be checked, so it fails.
    """
    return sorted(
        path
        for path in files
        if path.startswith(PACKET_DIRS)
        and path not in deleted
        and Path(path).name not in PACKET_DIR_EXEMPT_NAMES
        and (not Path(path).is_file() or not has_numbered_packet_name(path))
    )


def test_plan_path_for_spec(spec_path: str) -> str:
    return spec_path.replace("docs/specs/", "docs/test-plans/", 1)


def pr_draft_path_for_spec(spec_path: str) -> str:
    return spec_path.replace("docs/specs/", ".ai/pr-description/", 1)


def artifact_has_spec_link(path: str, spec_path: str) -> bool:
    content = Path(path).read_text(encoding="utf-8")
    return spec_path in content


def artifact_checked_ac_ids(path: str) -> set[str]:
    content = Path(path).read_text(encoding="utf-8")
    return checked_ac_ids(content)


def unreleased_line_numbers(text: str) -> set[int]:
    """1-based numbers of every `## Unreleased` line and its body, up to the next `##` heading."""
    numbers: set[int] = set()
    inside = False
    for number, line in enumerate(text.split("\n"), start=1):
        if line == UNRELEASED:
            inside = True
        elif LEVEL2_HEADING.match(line):
            inside = False
        if inside:
            numbers.add(number)
    return numbers


def added_lines(diff: str) -> list[tuple[int, str]]:
    """(new line number, text) of every added line in a `-U0` unified diff of one file."""
    added: list[tuple[int, str]] = []
    number: int | None = None
    for line in diff.split("\n"):
        header = HUNK_HEADER.match(line)
        if header:
            number = int(header.group(1))
        elif number is not None and line.startswith("+"):
            added.append((number, line[1:]))
            number += 1
    return added


def unreleased_additions(diff: str, head_text: str) -> list[int]:
    """Added non-blank lines that land in the `## Unreleased` section of the head file."""
    section = unreleased_line_numbers(head_text)
    return [n for n, text in added_lines(diff) if n in section and text.strip()]


def fragment_path(body: str, branch: str | None) -> str:
    spec = extract_spec_link(body)
    if spec:
        return FRAGMENT_DIR + Path(spec).name
    if branch:
        return FRAGMENT_DIR + branch_fragment_name(branch)
    return FRAGMENT_DIR + "<packet file stem>.md"


def changelog_errors(base: str, head: str, body: str, branch: str | None) -> list[str]:
    diff = subprocess.check_output(  # nosec B603 B607
        [
            "git",
            "diff",
            "--no-color",
            "--no-ext-diff",
            "--no-textconv",
            "-U0",
            f"{base}...{head}",
            "--",
            CHANGELOG,
        ]
    ).decode("utf-8", errors="replace")
    head_text = subprocess.check_output(  # nosec B603 B607
        ["git", "show", f"{head}:{CHANGELOG}"]
    ).decode("utf-8", errors="replace")
    numbers = unreleased_additions(diff, head_text)
    if not numbers:
        return []
    listed = ", ".join(str(n) for n in numbers)
    return [
        f"{CHANGELOG} adds lines to `{UNRELEASED}` (head lines {listed}). Only "
        f"`make changelog-release` changes that section. Write the entry in "
        f"{fragment_path(body, branch)} instead."
    ]


def branch_fragment_name(branch: str) -> str:
    return branch.removeprefix("hermes/").replace("/", "-") + ".md"


def added_files(base: str, head: str) -> list[str]:
    return git_paths("diff", "--name-only", "--no-renames", "--diff-filter=A", f"{base}...{head}")


def branch_fragment_errors(added: list[str], branch: str) -> list[str]:
    """An added unnumbered fragment must carry the name of the PR head branch."""
    expected = branch_fragment_name(branch)
    return [
        f"Unnumbered changelog fragment {path} does not match the PR head branch "
        f"{branch!r}. Use {FRAGMENT_DIR}{expected}, or the packet file stem."
        for path in sorted(added)
        if path.startswith(FRAGMENT_DIR)
        and path != FRAGMENT_README
        and "/" not in path.removeprefix(FRAGMENT_DIR)
        and not PACKET_PREFIX.match(Path(path).name)
        and Path(path).name != expected
    ]


def head_branch(pull_request: dict[str, object]) -> str | None:
    head = pull_request.get("head")
    ref = head.get("ref") if isinstance(head, dict) else None
    return ref if isinstance(ref, str) and ref else None


def changelog_rule_errors(
    files: list[str], deleted: set[str], base: str, head: str, body: str, branch: str | None
) -> list[str]:
    errors: list[str] = []
    if CHANGELOG in files and CHANGELOG not in deleted:
        errors.extend(changelog_errors(base, head, body, branch))
    if branch is None:
        print("Notice: the event has no pull_request.head.ref. Skipping the fragment branch check.")
    else:
        errors.extend(branch_fragment_errors(added_files(base, head), branch))
    return errors


def main() -> int:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        print("GITHUB_EVENT_PATH is not set.")
        return 1

    payload = json.loads(Path(event_path).read_text(encoding="utf-8"))
    pull_request = payload.get("pull_request")
    if not pull_request:
        print("No pull_request payload found; skipping PR validation.")
        return 0

    body = pull_request.get("body") or ""
    base_sha = pull_request["base"]["sha"]
    head_sha = pull_request["head"]["sha"]
    user = pull_request.get("user") or {}

    files = changed_files(base_sha, head_sha)
    if user.get("login") == "dependabot[bot]" and is_dependabot_dependency_only(files):
        print("Dependabot dependency-only PR detected; skipping spec validation.")
        return 0

    require_spec = not is_docs_only(files)
    touched_specs = changed_specs(files)

    errors: list[str] = []
    if not body.strip():
        errors.append("PR body is empty. Fill in the PR template.")
    if require_spec and not touched_specs:
        errors.append("Code changes detected without a spec update/addition under docs/specs/*.md.")
    deleted = deleted_files(base_sha, head_sha)
    invalid_paths = invalid_packet_paths(files, deleted)
    if invalid_paths:
        errors.append(
            "Packet files in docs/specs/, docs/test-plans/ and .ai/pr-description/ must use "
            "a three-digit prefix like 003-my-change.md: " + ", ".join(invalid_paths)
        )
    if require_spec and not has_spec_link(body):
        errors.append("PR body must include a spec link like docs/specs/003-my-change.md.")
    if require_spec and has_spec_link(body):
        linked_spec = extract_spec_link(body)
        if linked_spec is None:
            errors.append(
                "PR body must include a valid spec link like docs/specs/003-my-change.md."
            )
            linked_spec = ""
        if not Path(linked_spec).is_file():
            errors.append(f"Linked spec file not found: {linked_spec}")
        else:
            if linked_spec not in touched_specs:
                errors.append(
                    "Linked spec must be added or updated in the PR when code changes are present: "
                    f"{linked_spec}"
                )
            valid_acs = spec_ac_ids(linked_spec)
            selected_acs = checked_ac_ids(body)
            missing_acs = sorted(valid_acs - selected_acs)
            unknown_acs = sorted(selected_acs - valid_acs)
            if missing_acs:
                missing_acs_text = ", ".join(missing_acs)
                errors.append(
                    f"PR body must check every acceptance criterion from {linked_spec}: "
                    f"{missing_acs_text}"
                )
            if unknown_acs:
                unknown_acs_text = ", ".join(unknown_acs)
                errors.append(
                    f"Checked acceptance criteria not found in {linked_spec}: {unknown_acs_text}"
                )
            test_plan_path = test_plan_path_for_spec(linked_spec)
            if not Path(test_plan_path).is_file():
                errors.append(f"Expected test plan file not found: {test_plan_path}")
            elif not has_numbered_packet_name(test_plan_path):
                errors.append(
                    "Matching test plans must use a three-digit prefix like "
                    "docs/test-plans/003-my-change.md: "
                    f"{test_plan_path}"
                )
            elif test_plan_path not in files:
                errors.append(
                    "Code-changing PRs must add or update the matching test plan file: "
                    f"{test_plan_path}"
                )
            pr_draft_path = pr_draft_path_for_spec(linked_spec)
            if not Path(pr_draft_path).is_file():
                errors.append(f"Expected PR draft file not found: {pr_draft_path}")
            elif not has_numbered_packet_name(pr_draft_path):
                errors.append(
                    "Matching PR drafts must use a three-digit prefix like "
                    ".ai/pr-description/003-my-change.md: "
                    f"{pr_draft_path}"
                )
            else:
                if pr_draft_path not in files:
                    errors.append(
                        "Code-changing PRs must add or update the matching PR draft file: "
                        f"{pr_draft_path}"
                    )
                if not artifact_has_spec_link(pr_draft_path, linked_spec):
                    errors.append(
                        f"PR draft must link the same spec as the PR body: {pr_draft_path}"
                    )
                draft_selected_acs = artifact_checked_ac_ids(pr_draft_path)
                draft_missing_acs = sorted(valid_acs - draft_selected_acs)
                draft_unknown_acs = sorted(draft_selected_acs - valid_acs)
                if draft_missing_acs:
                    draft_missing_acs_text = ", ".join(draft_missing_acs)
                    errors.append(
                        f"PR draft must check every acceptance criterion from {linked_spec}: "
                        f"{draft_missing_acs_text}"
                    )
                if draft_unknown_acs:
                    draft_unknown_acs_text = ", ".join(draft_unknown_acs)
                    errors.append(
                        f"Checked acceptance criteria not found in {linked_spec} "
                        f"within PR draft {pr_draft_path}: {draft_unknown_acs_text}"
                    )
    errors.extend(
        changelog_rule_errors(files, deleted, base_sha, head_sha, body, head_branch(pull_request))
    )

    if errors:
        print("PR validation failed:")
        for err in errors:
            print(f"- {err}")
        return 1

    print("PR validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
