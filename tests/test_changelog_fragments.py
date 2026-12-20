"""Packet 067: changelog fragments and the release script.

The script is `.github/scripts/changelog_fragments.py`. Every release test runs on a temporary
copy in tmp_path, never on the real CHANGELOG.md.
"""

from __future__ import annotations

import importlib.util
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


def _run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # nosec B603
        [sys.executable, "-I", str(SCRIPT.resolve()), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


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
    "bullet", ["- Review round 2: x.", "- Round 3 (Codex): x.", "  - round 10 fixes"]
)
def test_round_bullets_refused(bullet: str) -> None:
    text = f"### Added\n- Feature.\n{bullet}\n"
    errors = MOD.round_errors(MOD.parse_sections(text, "f.md"), "f.md")
    assert errors and "review round" in errors[0]


# AC2 adversarial: words that only look like a round stay allowed
def test_round_lookalikes_allowed() -> None:
    text = "### Added\n- A round trip test.\n- Rounds of 20,000 units.\n- Around 3 seconds.\n"
    assert MOD.round_errors(MOD.parse_sections(text, "f.md"), "f.md") == []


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
    root = _tree(tmp_path, {"067-x.md": "### Added\n- New.\n"})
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


# AC3: with no fragment, the preview is the Unreleased section unchanged
def test_preview_without_fragments_is_unchanged(tmp_path: Path) -> None:
    result = _run(_tree(tmp_path, {}), "preview")
    assert result.returncode == 0, result.stderr
    start = CHANGELOG.index("## Unreleased")
    assert result.stdout == CHANGELOG[start : CHANGELOG.index("## 0.1.0")]


# AC3: the preview merges by heading order, then by file name, after the old content
def test_preview_order(tmp_path: Path) -> None:
    fragments = {
        "067-b.md": "### Security\n- Sec B.\n\n### Added\n- Add B.\n",
        "066-a.md": "### Fixed\n- Fix A.\n\n### Changed\n- Change A.\n  - detail A\n",
        "fix-z.md": "### Deprecated\n- Dep Z.\n\n### Removed\n- Rem Z.\n\n### Added\n- Add Z.\n",
    }
    result = _run(_tree(tmp_path, fragments), "preview")
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "## Unreleased\n\n"
        "### Added\n- Old added one (packet `001-a`):\n  - nested detail\n- Old added two.\n"
        "- Add B.\n- Add Z.\n\n"
        "### Changed\n- Change A.\n  - detail A\n\n"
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
    fragments = {"067-b.md": "### Added\n- Add B.\n", "fix-z.md": "### Fixed\n- Fix Z.\n"}
    root = _tree(tmp_path, fragments)
    result = _run(root, "release", "0.2.0", "--date", "2026-12-20")
    assert result.returncode == 0, result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == (
        "# Changelog\n\nRelease policy text.\n\n"
        "## Unreleased\n\n"
        "## 0.2.0 - 2026-12-20\n\n"
        "### Added\n- Old added one (packet `001-a`):\n  - nested detail\n- Old added two.\n"
        "- Add B.\n\n"
        "### Fixed\n- Old fix.\n- Fix Z.\n\n"
        "## 0.1.0 - 2026-01-01\n\n### Added\n- First release.\n"
    )
    folder = root / "docs/changelog/unreleased"
    assert sorted(p.name for p in folder.iterdir()) == ["README.md"]
    assert (root / "docs/specs/067-b.md").exists()
    assert _run(root, "check").returncode == 0


# AC4: a second release after the first one sees an empty Unreleased
def test_release_twice(tmp_path: Path) -> None:
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B.\n"})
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
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B.\n"})
    result = _run(root, "release", version, "--date", "2026-12-20")
    assert result.returncode == 1
    assert message in result.stderr
    assert (root / "CHANGELOG.md").read_text("utf-8") == CHANGELOG
    assert (root / "docs/changelog/unreleased/067-b.md").exists()


# AC4 adversarial: release refuses a bad fragment, a bad date and an empty release
def test_release_refuses_bad_input(tmp_path: Path) -> None:
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B.\n", "fix-c.md": "text\n"})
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
    root = _tree(tmp_path, {"067-b.md": "### Added\n- Add B.\n"}, changelog)
    result = _run(root, "release", "0.1.0", "--date", "2026-12-20")
    assert result.returncode == 1 and "already exists" in result.stderr


# AC5: the real tree passes the check, so CI fails on a bad fragment
def test_real_tree_check() -> None:
    result = subprocess.run(  # nosec B603
        [sys.executable, "-I", str(SCRIPT), "check"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


# AC5: the real preview keeps every line of the current Unreleased section
def test_real_preview_keeps_unreleased() -> None:
    result = subprocess.run(  # nosec B603
        [sys.executable, "-I", str(SCRIPT), "preview"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    text = Path("CHANGELOG.md").read_text("utf-8")
    unreleased = text[text.index("## Unreleased") :]
    for line in unreleased.splitlines():
        if line.startswith("## ") and line != "## Unreleased":
            break
        assert line in result.stdout.splitlines(), line
    assert "packet `067-changelog-fragments`" in result.stdout


# AC6: this packet writes a fragment and a log file, not a CHANGELOG.md entry or a daily log
def test_packet_067_files() -> None:
    fragment = Path("docs/changelog/unreleased/067-changelog-fragments.md")
    assert "packet `067-changelog-fragments`" in fragment.read_text("utf-8")
    assert "067-changelog-fragments" not in Path("CHANGELOG.md").read_text("utf-8")
    log = Path("log/067-changelog-fragments.md").read_text("utf-8")
    assert log.startswith("# ") and "\n## 2026-12-20" in log
    for daily in Path("log").glob("changelog-*.md"):
        assert "067-changelog-fragments" not in daily.read_text("utf-8"), daily


# AC5 adversarial: `make changelog-release` passes VERSION as raw text. Make does not run a
# `$(shell ...)` value, and the script refuses it, so CHANGELOG.md and the fragments stay.
def test_make_release_refuses_make_text(tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    before = Path("CHANGELOG.md").read_bytes()
    fragments = sorted(Path("docs/changelog/unreleased").iterdir())
    result = subprocess.run(  # nosec B603 B607
        ["make", "--no-print-directory", "changelog-release", f"VERSION=$(shell touch {marker})"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "MAJOR.MINOR.PATCH" in result.stderr
    assert not marker.exists()
    assert Path("CHANGELOG.md").read_bytes() == before
    assert sorted(Path("docs/changelog/unreleased").iterdir()) == fragments
