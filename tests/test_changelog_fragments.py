"""Packet 067: changelog fragments and the release script.

The script is `.github/scripts/changelog_fragments.py`. Every release test runs on a temporary
copy in tmp_path, never on the real CHANGELOG.md.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import stat
import subprocess  # nosec B404
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(".github/scripts/changelog_fragments.py")
CHANGELOG = """# Changelog

Release policy text.

## Unreleased

### Added
- Old added one (packet `001-a`):
  - nested detail
- Old added two.

### Fixed
- Old fix.

## 0.1.0 - 2026-01-01

### Added
- First release.
"""


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("changelog_fragments", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load()


def _tree(tmp_path: Path, fragments: dict[str, str], changelog: str = CHANGELOG) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    folder = tmp_path / "docs" / "changelog" / "unreleased"
    folder.mkdir(parents=True)
    (folder / "README.md").write_text("# Fragments\n\nNot a fragment.\n", encoding="utf-8")
    specs = tmp_path / "docs" / "specs"
    specs.mkdir(parents=True)
    for name, text in fragments.items():
        (folder / name).write_text(text, encoding="utf-8")
        if name[:3].isdigit():
            (specs / name).write_text("# spec\n", encoding="utf-8")
    return tmp_path


REPO = Path(__file__).resolve().parents[1]
FRAGMENTS = REPO / "docs/changelog/unreleased"


def _not_repo(root: Path) -> None:
    # Round 2: release and make changelog-release never run on the real repository.
    assert not root.resolve().is_relative_to(REPO), root


def _run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    _not_repo(root)
    return subprocess.run(  # nosec B603
        [sys.executable, "-I", str(SCRIPT.resolve()), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def _section_lines(text: str, heading: str) -> list[str]:
    """The lines under the exact heading line, up to the next level-2 heading. Round 4: the same
    line rule and heading syntax as the script."""
    lines = MOD.lines_of(text)
    start = lines.index(heading) + 1
    later = range(start, len(lines))
    end = next((i for i in later if MOD.LEVEL2_HEADING.match(lines[i])), len(lines))
    return lines[start:end]


# AC2: a valid fragment parses into its sections, with nested bullets kept verbatim
def test_parse_valid_fragment() -> None:
    text = "### Fixed\n- A fix.\n\n### Added\n- New (packet `067-x`):\n  - detail\n    - deeper\n"
    sections = MOD.parse_sections(text, "f.md")
    assert sections == {
        "Fixed": ["- A fix."],
        "Added": ["- New (packet `067-x`):\n  - detail\n    - deeper"],
    }


# AC2: each content rule fails with the file, the line and the rule
@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "is empty"),
        ("\n\n", "is empty"),
        ("- no heading\n", "line 1: a bullet needs a heading above it"),
        ("### Notes\n- x\n", "line 1: unknown heading"),
        ("### added\n- x\n", "line 1: unknown heading"),
        ("## Added\n- x\n", "line 1: not a heading or a bullet"),
        ("### Added\nplain text\n", "line 2: not a heading or a bullet"),
        ("### Added\n* star\n", "line 2: not a heading or a bullet"),
        ("### Added\n-\n", "line 2: not a heading or a bullet"),
        ("### Added\n- \n", "line 2: empty bullet"),
        ("### Added\n\t- tab\n", "line 2: not a heading or a bullet"),
        ("### Added\n  - nested first\n", "line 2: a nested bullet needs a bullet above it"),
        ("### Added\n- a\n    - two levels\n", "line 3: indent more than one level"),
        ("### Added\n- a\n - odd\n", "line 3: indent is not a multiple of 2"),
        ("### Added\n\n### Fixed\n- x\n", "line 1: heading with no bullet"),
        ("### Added\n- x\n### Added\n- y\n", "line 3: heading repeats"),
        ("### Added\n- x\n\n### Fixed\n", "line 4: heading with no bullet"),
        ("### Added\r\n- x\r\n", "CRLF"),
        ("# Title\n### Added\n- x\n", "line 1: not a heading or a bullet"),
    ],
)
def test_parse_errors(text: str, message: str) -> None:
    with pytest.raises(MOD.FragmentError) as error:
        MOD.parse_sections(text, "bad.md")
    assert str(error.value).startswith("bad.md")
    assert message in str(error.value)


# AC2, decision 3: a fragment records the outcome, never a review round
@pytest.mark.parametrize(
    "bullet",
    [
        "- Review round 2: x.",
        "- Review round  2: x.",
        "- Review round\t2: x.",
        "- Round 3 (Codex): x.",
        "  - round 10 fixes",
    ],
)
def test_round_bullets_refused(bullet: str) -> None:
    text = f"### Added\n- Feature.\n{bullet}\n"
    errors = MOD.round_errors(text, "f.md")
    assert errors == ["f.md: line 3: looks like a review round, write the outcome instead"]


# AC2 adversarial: words that only look like a round stay allowed
def test_round_lookalikes_allowed() -> None:
    text = "### Added\n- A round trip test.\n- Rounds of 20,000 units.\n- Around 3 seconds.\n"
    assert MOD.round_errors(text, "f.md") == []


# AC2: the file name rule
@pytest.mark.parametrize(
    "name", ["067-changelog-fragments.md", "fix-ci-cache.md", "codex-fix-1.md", "a.md"]
)
def test_name_accepted(name: str) -> None:
    assert MOD.name_error(name) is None


@pytest.mark.parametrize(
    "name",
    [
        "067-Changelog.md",
        "067_changelog.md",
        "-leading.md",
        "hermes/067-x.md",
        "067-x.txt",
        "067-x.md.bak",
        "notes",
        ".gitkeep",
        "067-x .md",
        "０６７-x.md",
    ],
)
def test_name_refused(name: str) -> None:
    assert MOD.name_error(name) is not None


# AC2: check passes on a good tree, and README.md is not a fragment
def test_check_good_tree(tmp_path: Path) -> None:
    root = _tree(tmp_path, {"067-x.md": "### Added\n- New (packet `067-x`).\n"})
    result = _run(root, "check")
    assert result.returncode == 0, result.stderr
    assert "1 fragment" in result.stdout


# AC2: check reports every bad fragment with a non-zero exit
def test_check_bad_tree(tmp_path: Path) -> None:
    root = _tree(tmp_path, {"067-x.md": "### Notes\n- x\n", "fix-y.md": ""})
    (root / "docs/changelog/unreleased/Bad Name.md").write_text("### Added\n- x\n", "utf-8")
    result = _run(root, "check")
    assert result.returncode == 1
    for part in ["067-x.md: line 1: unknown heading", "fix-y.md: is empty", "Bad Name.md"]:
        assert part in result.stderr, part


# AC2 adversarial: a numbered fragment needs the spec of its packet
def test_check_numbered_fragment_needs_spec(tmp_path: Path) -> None:
    root = _tree(tmp_path, {})
    (root / "docs/changelog/unreleased/068-typo.md").write_text("### Added\n- x\n", "utf-8")
    result = _run(root, "check")
    assert result.returncode == 1
    assert "docs/specs/068-typo.md" in result.stderr


# AC2 adversarial: a folder or a non-Markdown file in the fragment folder fails the check
def test_check_refuses_other_entries(tmp_path: Path) -> None:
    root = _tree(tmp_path, {})
    (root / "docs/changelog/unreleased/sub").mkdir()
    (root / "docs/changelog/unreleased/.gitkeep").write_text("", "utf-8")
    result = _run(root, "check")
    assert result.returncode == 1
    assert "sub" in result.stderr and ".gitkeep" in result.stderr


# AC2 adversarial: a CRLF fragment on disk fails, although text mode would hide the CR
def test_check_refuses_crlf_file(tmp_path: Path) -> None:
    root = _tree(tmp_path, {})
    (root / "docs/changelog/unreleased/fix-crlf.md").write_bytes(b"### Added\r\n- x\r\n")
    result = _run(root, "check")
    assert result.returncode == 1 and "fix-crlf.md: has CRLF" in result.stderr


# AC2: check also parses the Unreleased section of CHANGELOG.md
def test_check_bad_changelog(tmp_path: Path) -> None:
    root = _tree(tmp_path, {}, CHANGELOG.replace("- Old fix.", "Old fix."))
    result = _run(root, "check")
    assert result.returncode == 1
    assert "CHANGELOG.md" in result.stderr


@pytest.mark.parametrize(
    "changelog",
    [CHANGELOG.replace("## Unreleased", "## Next"), CHANGELOG + "\n## Unreleased\n"],
)
def test_check_needs_one_unreleased(tmp_path: Path, changelog: str) -> None:
    result = _run(_tree(tmp_path, {}, changelog), "check")
    assert result.returncode == 1
    assert "one `## Unreleased` line" in result.stderr


# AC3: with no fragment, the preview holds the same bullets in the same order. The fixture
# headings are already in the fixed order, so the output equals the section.
def test_preview_without_fragments_keeps_bullets(tmp_path: Path) -> None:
    result = _run(_tree(tmp_path, {}), "preview")
    assert result.returncode == 0, result.stderr
    start = CHANGELOG.index("\n## Unreleased\n") + 1
    assert result.stdout == CHANGELOG[start : CHANGELOG.index("\n## 0.1.0") + 1]


# AC3: with no fragment and headings out of order, the preview uses the fixed heading order and
# keeps the bullet text and the bullet order inside each heading
def test_preview_without_fragments_uses_fixed_order(tmp_path: Path) -> None:
    unreleased = (
        "## Unreleased\n\n### Fixed\n- Fix one.\n- Fix two.\n  - nested\n\n"
        "### Security\n- Sec.\n\n### Added\n- Add one.\n- Add two.\n\n"
    )
    changelog = "# Changelog\n\n" + unreleased + "## 0.1.0 - 2026-01-01\n\n### Added\n- x\n"
    result = _run(_tree(tmp_path, {}, changelog), "preview")
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "## Unreleased\n\n### Added\n- Add one.\n- Add two.\n\n"
        "### Fixed\n- Fix one.\n- Fix two.\n  - nested\n\n### Security\n- Sec.\n\n"
    )


# AC3: the preview merges by heading order, then by file name, after the old content
def test_preview_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fragments = {
        "067-b.md": "### Security\n- Sec B.\n\n### Added\n- Add B (packet `067-b`).\n",
        "066-a.md": (
            "### Fixed\n- Fix A.\n\n### Changed\n- Change A (packet `066-a`).\n  - detail A\n"
        ),
        "fix-z.md": "### Deprecated\n- Dep Z.\n\n### Removed\n- Rem Z.\n\n### Added\n- Add Z.\n",
    }
    root = _tree(tmp_path, fragments)
    # Round 4: the folder lists in reverse name order, so only the sort gives the right order.
    listing = Path.iterdir
    monkeypatch.setattr(Path, "iterdir", lambda self: iter(sorted(listing(self), reverse=True)))
    _before, merged, _after, _fragments = MOD.gather(root)
    assert MOD.render(MOD.UNRELEASED, merged) == (
        "## Unreleased\n\n"
        "### Added\n- Old added one (packet `001-a`):\n  - nested detail\n- Old added two.\n"
        "- Add B (packet `067-b`).\n- Add Z.\n\n"
        "### Changed\n- Change A (packet `066-a`).\n  - detail A\n\n"
        "### Deprecated\n- Dep Z.\n\n"
        "### Removed\n- Rem Z.\n\n"
        "### Fixed\n- Old fix.\n- Fix A.\n\n"
        "### Security\n- Sec B.\n\n"
    )


# AC3: preview refuses to run on a bad fragment and changes no file
def test_preview_refuses_bad_fragment(tmp_path: Path) -> None:
    root = _tree(tmp_path, {"067-x.md": "### Notes\n- x\n"})
    result = _run(root, "preview")
    assert result.returncode == 1 and result.stdout == ""
    assert (root / "CHANGELOG.md").read_text("utf-8") == CHANGELOG


# AC4: release writes the version section under an empty Unreleased and deletes the fragments
def test_release(tmp_path: Path) -> None:
    fragments = {
        "067-b.md": "### Added\n- Add B (packet `067-b`).\n",
        "fix-z.md": "### Fixed\n- Fix Z.\n",
    }
    root = _tree(tmp_path, fragments)
    result = _run(root, "release", "0.2.0", "--date", "2026-12-20")
    assert result.returncode == 0, result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == (
        "# Changelog\n\nRelease policy text.\n\n"
        "## Unreleased\n\n"
        "## 0.2.0 - 2026-12-20\n\n"
        "### Added\n- Old added one (packet `001-a`):\n  - nested detail\n- Old added two.\n"
        "- Add B (packet `067-b`).\n\n"
        "### Fixed\n- Old fix.\n- Fix Z.\n\n"
        "## 0.1.0 - 2026-01-01\n\n### Added\n- First release.\n"
    )
    folder = root / "docs/changelog/unreleased"
    assert sorted(p.name for p in folder.iterdir()) == ["README.md"]
    assert (root / "docs/specs/067-b.md").exists()
    assert _run(root, "check").returncode == 0


# AC4: a second release after the first one sees an empty Unreleased
def test_release_twice(tmp_path: Path) -> None:
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B (packet `067-b`).\n"})
    assert _run(root, "release", "0.2.0", "--date", "2026-12-20").returncode == 0
    (root / "docs/changelog/unreleased/fix-c.md").write_text("### Fixed\n- C.\n", "utf-8")
    assert _run(root, "release", "0.3.0", "--date", "2026-12-21").returncode == 0
    text = (root / "CHANGELOG.md").read_text("utf-8")
    assert "## Unreleased\n\n## 0.3.0 - 2026-12-21\n\n### Fixed\n- C.\n\n## 0.2.0" in text


# AC4: release refuses a bad, an existing or a lower version, and changes no file
@pytest.mark.parametrize(
    ("version", "message"),
    [
        ("1.2", "MAJOR.MINOR.PATCH"),
        ("v1.2.3", "MAJOR.MINOR.PATCH"),
        ("01.2.3", "MAJOR.MINOR.PATCH"),
        ("1.2.3-rc1", "MAJOR.MINOR.PATCH"),
        ("1.2.3\n", "MAJOR.MINOR.PATCH"),
        ("１.2.3", "MAJOR.MINOR.PATCH"),
        ("", "MAJOR.MINOR.PATCH"),
        ("0.1.0", "already exists"),
        ("0.0.9", "not higher than 0.1.0"),
    ],
)
def test_release_refuses_version(tmp_path: Path, version: str, message: str) -> None:
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B (packet `067-b`).\n"})
    result = _run(root, "release", version, "--date", "2026-12-20")
    assert result.returncode == 1
    assert message in result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == CHANGELOG
    assert (root / "docs/changelog/unreleased/067-b.md").exists()


# AC4 adversarial: release refuses a bad fragment, a bad date and an empty release
def test_release_refuses_bad_input(tmp_path: Path) -> None:
    root = _tree(
        tmp_path, {"067-b.md": "### Added\n- Add B (packet `067-b`).\n", "fix-c.md": "text\n"}
    )
    result = _run(root, "release", "0.2.0", "--date", "2026-12-20")
    assert result.returncode == 1 and "fix-c.md" in result.stderr
    (root / "docs/changelog/unreleased/fix-c.md").unlink()
    result = _run(root, "release", "0.2.0", "--date", "20-12-2026")
    assert result.returncode == 1 and "YYYY-MM-DD" in result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == CHANGELOG
    assert (root / "docs/changelog/unreleased/067-b.md").exists()


# AC4 edge case: the first release of a file with no earlier version section
def test_release_first_version(tmp_path: Path) -> None:
    root = _tree(tmp_path, {"fix-a.md": "### Fixed\n- A.\n"}, "# Changelog\n\n## Unreleased\n")
    assert _run(root, "release", "0.1.0", "--date", "2026-12-20").returncode == 0
    text = (root / "CHANGELOG.md").read_text("utf-8")
    assert text == "# Changelog\n\n## Unreleased\n\n## 0.1.0 - 2026-12-20\n\n### Fixed\n- A.\n"


def test_release_refuses_empty(tmp_path: Path) -> None:
    changelog = "# Changelog\n\n## Unreleased\n\n## 0.1.0 - 2026-01-01\n\n### Added\n- x\n"
    root = _tree(tmp_path, {}, changelog)
    result = _run(root, "release", "0.2.0", "--date", "2026-12-20")
    assert result.returncode == 1 and "nothing to release" in result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == changelog


# AC4 adversarial: a version heading with text after the version still counts as existing
def test_release_existing_version_with_suffix(tmp_path: Path) -> None:
    changelog = CHANGELOG.replace("## 0.1.0 - 2026-01-01", "## 0.1.0")
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B (packet `067-b`).\n"}, changelog)
    result = _run(root, "release", "0.1.0", "--date", "2026-12-20")
    assert result.returncode == 1 and "already exists" in result.stderr


# AC2: a numbered fragment names its packet file stem in a top-level bullet
@pytest.mark.parametrize(
    "text",
    [
        "### Added\n- New.\n",
        "### Added\n- New.\n  - detail (packet `067-x`)\n",
        "### Added\n- New (packet `067-y`).\n",
        "### Added\n- New (packet `067-x-v2`).\n",
        "### Added\n- New (packet `1067-x`).\n",
    ],
)
def test_check_numbered_fragment_needs_reference(tmp_path: Path, text: str) -> None:
    root = _tree(tmp_path, {"067-x.md": text})
    result = _run(root, "check")
    assert result.returncode == 1
    assert "067-x.md: no top-level bullet names the packet" in result.stderr


# AC2: a branch fragment needs no packet reference
def test_check_branch_fragment_needs_no_reference(tmp_path: Path) -> None:
    result = _run(_tree(tmp_path, {"fix-ci-cache.md": "### Fixed\n- The CI cache.\n"}), "check")
    assert result.returncode == 0, result.stderr


def _outside(tmp_path: Path) -> Path:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "fix-a.md").write_text("### Fixed\n- A.\n", "utf-8")
    return outside


# AC2, AC4 adversarial: a linked folder on the fragment path is refused, and release deletes
# nothing through it
@pytest.mark.parametrize("linked", ["docs", "docs/changelog", "docs/changelog/unreleased"])
def test_linked_folder_refused(tmp_path: Path, linked: str) -> None:
    root = _tree(tmp_path / "repo", {"fix-a.md": "### Fixed\n- A.\n"})
    elsewhere = tmp_path / "elsewhere"
    (root / linked).rename(elsewhere)
    (root / linked).symlink_to(elsewhere, target_is_directory=True)
    fragment = root / "docs/changelog/unreleased/fix-a.md"
    assert fragment.resolve().is_relative_to(elsewhere)
    for command in (["check"], ["release", "0.2.0", "--date", "2026-12-20"]):
        result = _run(root, *command)
        assert result.returncode == 1, command
        assert f"{linked}: is a symbolic link" in result.stderr, command
    assert fragment.read_text("utf-8") == "### Fixed\n- A.\n"
    assert (root / "CHANGELOG.md").read_text("utf-8") == CHANGELOG


# AC2, AC4 adversarial: a fragment entry that is a link is refused, and its target stays
def test_linked_fragment_refused(tmp_path: Path) -> None:
    outside = _outside(tmp_path)
    root = _tree(tmp_path / "repo", {})
    (root / "docs/changelog/unreleased/fix-a.md").symlink_to(outside / "fix-a.md")
    for command in (["check"], ["release", "0.2.0", "--date", "2026-12-20"]):
        result = _run(root, *command)
        assert result.returncode == 1, command
        assert "fix-a.md: is a symbolic link" in result.stderr, command
    assert (root / "docs/changelog/unreleased/fix-a.md").is_symlink()
    assert (outside / "fix-a.md").read_text("utf-8") == "### Fixed\n- A.\n"
    assert (root / "CHANGELOG.md").read_text("utf-8") == CHANGELOG


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted((root / "docs/changelog").rglob("*"))
        if path.is_file()
    } | {"CHANGELOG.md": (root / "CHANGELOG.md").read_bytes()}


# AC4 fault injection: the second fragment cannot move. Release changes no file, puts the first
# fragment back and leaves no staging folder.
def test_release_fault_on_fragment_changes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fragments = {
        "067-b.md": "### Added\n- Add B (packet `067-b`).\n",
        "fix-z.md": "### Fixed\n- Z.\n",
    }
    root = _tree(tmp_path, fragments)
    before = _snapshot(root)
    real_replace, real_unlink = os.replace, Path.unlink

    def replace(source: object, target: object) -> None:
        if Path(str(source)).name == "fix-z.md":
            raise OSError("injected move failure")
        real_replace(source, target)  # type: ignore[arg-type]

    def unlink(self: Path, missing_ok: bool = False) -> None:
        if self.name == "fix-z.md":
            raise OSError("injected delete failure")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(MOD.os, "replace", replace)
    monkeypatch.setattr(Path, "unlink", unlink)
    _not_repo(root)
    with pytest.raises(MOD.FragmentError, match="changed no file"):
        MOD.release(root, "0.2.0", "2026-12-20")
    assert _snapshot(root) == before
    assert sorted(p.name for p in (root / "docs/changelog").iterdir()) == ["unreleased"]


# AC4 fault injection: the changelog write fails after both fragments moved. Both come back.
def test_release_fault_on_write_changes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fragments = {
        "067-b.md": "### Added\n- Add B (packet `067-b`).\n",
        "fix-z.md": "### Fixed\n- Z.\n",
    }
    root = _tree(tmp_path, fragments)
    before = _snapshot(root)
    real_replace = os.replace

    def replace(source: object, target: object) -> None:
        if Path(str(target)).name == "CHANGELOG.md":
            raise OSError("injected write failure")
        real_replace(source, target)  # type: ignore[arg-type]

    monkeypatch.setattr(MOD.os, "replace", replace)
    _not_repo(root)
    with pytest.raises(MOD.FragmentError, match="changed no file"):
        MOD.release(root, "0.2.0", "2026-12-20")
    assert _snapshot(root) == before
    assert sorted(p.name for p in (root / "docs/changelog").iterdir()) == ["unreleased"]
    assert sorted(p.name for p in root.iterdir()) == ["CHANGELOG.md", "docs"]


# AC4: a version heading above `## Unreleased` counts for the duplicate and lower checks
@pytest.mark.parametrize(
    ("version", "message"), [("0.3.0", "already exists"), ("0.2.0", "not higher than 0.3.0")]
)
def test_release_sees_versions_above_unreleased(tmp_path: Path, version: str, message: str) -> None:
    changelog = CHANGELOG.replace("## Unreleased", "## 0.3.0 - 2026-06-01\n\n## Unreleased")
    root = _tree(tmp_path, {"fix-z.md": "### Fixed\n- Z.\n"}, changelog)
    result = _run(root, "release", version, "--date", "2026-12-20")
    assert result.returncode == 1 and message in result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == changelog


# AC4: the text after the new section stays byte for byte, also its end
@pytest.mark.parametrize("end", ["", "\n", "\n\n", "\n\n\n"])
def test_release_keeps_later_sections(tmp_path: Path, end: str) -> None:
    changelog = CHANGELOG.removesuffix("\n") + end
    root = _tree(tmp_path, {"fix-z.md": "### Fixed\n- Z.\n"}, changelog)
    assert _run(root, "release", "0.2.0", "--date", "2026-12-20").returncode == 0
    text = (root / "CHANGELOG.md").read_text("utf-8")
    after = changelog[changelog.index("\n## 0.1.0") + 1 :]
    assert text.endswith("- Old fix.\n- Z.\n\n" + after)


def _make_copy(tmp_path: Path) -> Path:
    """A temporary copy with the Makefile and the script, so Make never runs on the real tree."""
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B (packet `067-b`).\n"})
    shutil.copy("Makefile", root / "Makefile")
    (root / ".github/scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, root / SCRIPT)
    return root


def _make_release(root: Path, version: str) -> subprocess.CompletedProcess[str]:
    _not_repo(root)
    env = {**os.environ, "UV_PYTHON": sys.executable, "UV_NO_SYNC": "1"}
    return subprocess.run(  # nosec B603 B607
        [
            "make",
            "--no-print-directory",
            "-C",
            str(root),
            "changelog-release",
            f"VERSION={version}",
        ],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


# AC5 adversarial: `make changelog-release` passes VERSION as raw text and after `--`. Make
# does not run a `$(shell ...)` value, an option-like value is not an option, and no file
# changes. Make runs on a temporary copy only.
@pytest.mark.parametrize("version", ["$(shell touch {marker})", "--help", "-x", "--date"])
def test_make_release_refuses_bad_values(tmp_path: Path, version: str) -> None:
    marker = tmp_path / "ran"
    root = _make_copy(tmp_path / "repo")
    before = _snapshot(root)
    result = _make_release(root, version.format(marker=marker))
    assert result.returncode != 0, result.stdout
    assert "MAJOR.MINOR.PATCH" in result.stderr
    assert not marker.exists()
    assert _snapshot(root) == before


# AC5: `make changelog-release` works on a temporary copy
def test_make_release_on_copy(tmp_path: Path) -> None:
    root = _make_copy(tmp_path)
    result = _make_release(root, "0.2.0")
    assert result.returncode == 0, result.stderr
    assert "## 0.2.0 - " in (root / "CHANGELOG.md").read_text("utf-8")
    assert not (root / "docs/changelog/unreleased/067-b.md").exists()


# AC5: the real tree passes the check, so CI fails on a bad fragment. No assertion names a
# packet, so the test stays true after a release and after later packets.
def test_real_tree_check() -> None:
    result = subprocess.run(  # nosec B603
        [sys.executable, "-I", str(SCRIPT), "check"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


# AC5: the real preview keeps every line of the current Unreleased section, whatever it holds
def test_real_preview_keeps_unreleased() -> None:
    result = subprocess.run(  # nosec B603
        [sys.executable, "-I", str(SCRIPT), "preview"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("## Unreleased\n")
    # Round 3: the exact heading line, not an inline mention in the release policy. The bullet
    # lines of the preview must equal those of the section plus those of every fragment, so an
    # empty or skipped section cannot pass.
    section = _section_lines(Path("CHANGELOG.md").read_text("utf-8"), "## Unreleased")
    fragments = [p for p in FRAGMENTS.iterdir() if p.name != "README.md"]
    expected = _bullet_lines(section) + [
        line for path in fragments for line in _bullet_lines(MOD.lines_of(path.read_text("utf-8")))
    ]
    shown = _bullet_lines(MOD.lines_of(result.stdout))
    assert sorted(shown) == sorted(expected)


# AC5, round 3: the section helper finds the exact heading line, not an inline mention, and the
# content it returns is not empty
def test_section_lines_skips_inline_mention() -> None:
    text = "Policy: the `## Unreleased` section below.\n\n## Unreleased\n\n- a\n  - b\n\n## 0.1.0\n"
    assert _bullet_lines(_section_lines(text, "## Unreleased")) == ["- a", "  - b"]


def _bullet_lines(lines: list[str]) -> list[str]:
    return [line for line in lines if line and not line.startswith("#")]


# AC7: the packet log file has dated entries, and no old daily log file names packet 067.
# A release never touches log/, so these stay true.
def test_packet_067_log() -> None:
    log = Path("log/067-changelog-fragments.md").read_text("utf-8")
    assert log.startswith("# ") and "\n## 2026-12-20" in log
    dailies = sorted(Path("log").glob("changelog-*.md"))
    assert dailies, "the old daily log files stay"
    for daily in dailies:
        assert "067-changelog-fragments" not in daily.read_text("utf-8"), daily


# AC7: the 067 fragment, on a temporary copy, passes the check and a release moves it into the
# version section and out of Unreleased
def test_packet_067_fragment_on_copy(tmp_path: Path) -> None:
    text = "### Added\n- Changelog fragments (packet `067-changelog-fragments`):\n  - the script\n"
    root = _tree(tmp_path, {"067-changelog-fragments.md": text})
    assert _run(root, "check").returncode == 0
    assert _run(root, "release", "0.2.0", "--date", "2026-12-20").returncode == 0
    changelog = (root / "CHANGELOG.md").read_text("utf-8")
    released = changelog.split("\n## 0.2.0 - 2026-12-20\n", 1)
    assert "067-changelog-fragments" not in released[0]
    assert "- Changelog fragments (packet `067-changelog-fragments`):" in released[1]


# AC2 adversarial, round 3: a linked CHANGELOG.md is refused before it is opened. The target is
# a FIFO, so a read blocks and the subprocess time limit fails the test.
@pytest.mark.parametrize("command", [["check"], ["preview"], ["release", "0.2.0"]])
def test_linked_changelog_never_read(tmp_path: Path, command: list[str]) -> None:
    root = _tree(tmp_path / "repo", {"fix-a.md": "### Fixed\n- A.\n"})
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    (root / "CHANGELOG.md").unlink()
    (root / "CHANGELOG.md").symlink_to(fifo)
    result = _run_quick(root, *command)
    assert result.returncode == 1
    assert result.stderr == "CHANGELOG.md: is a symbolic link\n"
    assert (root / "docs/changelog/unreleased/fix-a.md").exists()


def _run_quick(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    _not_repo(root)
    return subprocess.run(  # nosec B603
        [sys.executable, "-I", str(SCRIPT.resolve()), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )


# AC4, round 3: a version heading after a tab or after two spaces counts for the duplicate and
# the lower-version checks
@pytest.mark.parametrize(
    "heading", ["## 0.1.0\t- 2026-01-01", "##  0.1.0 - 2026-01-01", "##\t0.1.0 - 2026-01-01"]
)
@pytest.mark.parametrize(
    ("version", "message"), [("0.1.0", "already exists"), ("0.0.9", "not higher than 0.1.0")]
)
def test_release_sees_spaced_version_headings(
    tmp_path: Path, heading: str, version: str, message: str
) -> None:
    changelog = CHANGELOG.replace("## 0.1.0 - 2026-01-01", heading)
    root = _tree(tmp_path, {"fix-z.md": "### Fixed\n- Z.\n"}, changelog)
    result = _run(root, "release", version, "--date", "2026-12-20")
    assert result.returncode == 1 and message in result.stderr, result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == changelog


# AC2, round 4: every bad line of a fragment gets its own message
def test_parse_reports_every_bad_line() -> None:
    text = "### Added\n* star\n- ok\nplain text\n### Notes\n- x\n"
    with pytest.raises(MOD.FragmentError) as error:
        MOD.parse_sections(text, "bad.md")
    assert str(error.value).split("\n") == [
        "bad.md: line 2: not a heading or a bullet",
        "bad.md: line 4: not a heading or a bullet",
        "bad.md: line 5: unknown heading, use one of " + ", ".join(MOD.SECTIONS),
    ]


# AC2, AC4, round 4: a Unicode line separator inside a bullet stays in that bullet. The release
# writes it into one line, and the released file passes the next check.
@pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\u0085", "\x0c", "\x1e"])
def test_release_keeps_unicode_separator_in_bullet(tmp_path: Path, separator: str) -> None:
    bullet = f"- Text{separator}## Unreleased"
    root = _tree(tmp_path, {"fix-u.md": f"### Fixed\n{bullet}\n"})
    assert _run(root, "check").returncode == 0
    result = _run(root, "release", "0.2.0", "--date", "2026-12-20")
    assert result.returncode == 0, result.stderr
    text = (root / "CHANGELOG.md").read_text("utf-8", newline="")
    assert text.split("\n").count("## Unreleased") == 1
    assert f"- Old fix.\n{bullet}\n\n## 0.1.0" in text
    assert _run(root, "check").returncode == 0, _run(root, "check").stderr


# AC5, round 4: the helper ends the section at a level-2 heading after a tab, as the script does
def test_section_lines_ends_at_tab_heading() -> None:
    text = "## Unreleased\n\n- a\n\n##\t0.1.0 - 2026-01-01\n\n- old\n"
    assert _bullet_lines(_section_lines(text, "## Unreleased")) == ["- a"]


# AC2, round 5: a syntax error does not hide a round bullet. check reports both, each with its
# line number
def test_check_reports_round_next_to_syntax_error(tmp_path: Path) -> None:
    text = "### Added\n- Feature (packet `067-x`).\nstray text\n- Review round 2.\n"
    result = _run(_tree(tmp_path, {"067-x.md": text}), "check")
    assert result.returncode == 1
    assert "067-x.md: line 3: not a heading or a bullet" in result.stderr
    assert "067-x.md: line 4: looks like a review round" in result.stderr


def _interrupt(when: str, name: str) -> object:
    """An os.replace that raises KeyboardInterrupt once, before or after the real call for
    `name`. Once only, so the rollback moves run as after a real interrupt."""
    real = os.replace
    fired: list[bool] = []

    def replace(source: object, target: object) -> None:
        hit = not fired and name in (Path(str(source)).name, Path(str(target)).name)
        if hit:
            fired.append(True)
        if hit and when == "before":
            raise KeyboardInterrupt
        real(source, target)  # type: ignore[arg-type]
        if hit and when == "after":
            raise KeyboardInterrupt

    return replace


# AC4, round 5: an interrupt at the move of the second fragment, before or after the real move.
# Every fragment goes back, CHANGELOG.md stays unchanged and no staging folder stays.
@pytest.mark.parametrize("when", ["before", "after"])
def test_release_interrupt_at_fragment_move(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, when: str
) -> None:
    fragments = {
        "067-b.md": "### Added\n- Add B (packet `067-b`).\n",
        "fix-z.md": "### Fixed\n- Z.\n",
    }
    root = _tree(tmp_path, fragments)
    before = _snapshot(root)
    monkeypatch.setattr(MOD.os, "replace", _interrupt(when, "fix-z.md"))
    _not_repo(root)
    with pytest.raises(KeyboardInterrupt):
        MOD.release(root, "0.2.0", "2026-12-20")
    assert _snapshot(root) == before
    assert sorted(p.name for p in (root / "docs/changelog").iterdir()) == ["unreleased"]


# AC4, round 5: an interrupt right after the new CHANGELOG.md is in place. No fragment comes
# back, so the next release cannot repeat them. The message names the staging folder.
def test_release_interrupt_after_changelog_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fragments = {
        "067-b.md": "### Added\n- Add B (packet `067-b`).\n",
        "fix-z.md": "### Fixed\n- Z.\n",
    }
    root = _tree(tmp_path, fragments)
    monkeypatch.setattr(MOD.os, "replace", _interrupt("after", "CHANGELOG.md"))
    _not_repo(root)
    # BaseException: a leaked KeyboardInterrupt must fail this test, not stop the whole run.
    with pytest.raises(BaseException) as caught:
        MOD.release(root, "0.2.0", "2026-12-20")
    assert caught.type is MOD.FragmentError, caught.type
    assert "wrote CHANGELOG.md, but delete the staging folder" in str(caught.value)
    text = (root / "CHANGELOG.md").read_text("utf-8")
    assert "## 0.2.0 - 2026-12-20" in text and "- Add B (packet `067-b`)." in text
    assert sorted(p.name for p in (root / "docs/changelog/unreleased").iterdir()) == ["README.md"]
    (staging,) = [p for p in (root / "docs/changelog").iterdir() if p.name != "unreleased"]
    assert sorted(p.name for p in staging.iterdir()) == ["067-b.md", "fix-z.md"]
    assert not [p for p in root.iterdir() if p.name.startswith(".changelog-")]


# AC4, round 5: the release keeps the permission bits of CHANGELOG.md
@pytest.mark.parametrize("mode", [0o644, 0o664])
def test_release_keeps_changelog_mode(tmp_path: Path, mode: int) -> None:
    root = _tree(tmp_path, {"fix-z.md": "### Fixed\n- Z.\n"})
    (root / "CHANGELOG.md").chmod(mode)
    assert _run(root, "release", "0.2.0", "--date", "2026-12-20").returncode == 0
    assert stat.S_IMODE((root / "CHANGELOG.md").stat().st_mode) == mode


# AC4, round 6: the rename of CHANGELOG.md fails and the delete of the temporary file fails too.
# The fragment restore still runs. The message names every path to recover and never says
# "changed no file". With `restore_fails`, the moves back fail as well.
@pytest.mark.parametrize("restore_fails", [False, True])
def test_release_rollback_steps_run_independently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, restore_fails: bool
) -> None:
    fragments = {
        "067-b.md": "### Added\n- Add B (packet `067-b`).\n",
        "fix-z.md": "### Fixed\n- Z.\n",
    }
    root = _tree(tmp_path, fragments)
    before = _snapshot(root)
    real_replace, real_unlink = os.replace, Path.unlink

    def replace(source: object, target: object) -> None:
        if Path(str(target)).name == "CHANGELOG.md":
            raise OSError("injected rename failure")
        if restore_fails and Path(str(source)).parent.name.startswith(".release-"):
            raise OSError("injected restore failure")
        real_replace(source, target)  # type: ignore[arg-type]

    def unlink(self: Path, missing_ok: bool = False) -> None:
        if self.name.startswith(".changelog-"):
            raise OSError("injected delete failure")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(MOD.os, "replace", replace)
    monkeypatch.setattr(Path, "unlink", unlink)
    _not_repo(root)
    with pytest.raises(MOD.FragmentError) as caught:
        MOD.release(root, "0.2.0", "2026-12-20")
    message = str(caught.value)
    assert "changed no file" not in message
    (temporary,) = [p for p in root.iterdir() if p.name.startswith(".changelog-")]
    assert f"delete the temporary file {temporary}" in message
    assert (root / "CHANGELOG.md").read_bytes() == before["CHANGELOG.md"]
    if restore_fails:
        (staging,) = [p for p in (root / "docs/changelog").iterdir() if p.name != "unreleased"]
        assert f"move each fragment in {staging} back" in message
        assert sorted(p.name for p in staging.iterdir()) == ["067-b.md", "fix-z.md"]
    else:
        assert "move each fragment" not in message
        assert _snapshot(root) == before
