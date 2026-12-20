"""STE checks of the packet 029 documents -- packet 029 round 2 (finding 11).

AGENTS.md, "Documentation style": sentences of 25 words or fewer, no semicolons, and no
"should", "may", "might", "would" or "could" (round 3, finding 10). The check
reads the spec, the test plan, the PR draft, the packet 029 entry of CHANGELOG.md and the packet
029 part of the log. Code spans, fenced code, tables and quoted source text are not prose.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAX_WORDS = 25
MODALS = re.compile(r"\b(should|may|might|would|could)\b", re.IGNORECASE)


ENTRY_START = "- The live project board in the web client (packet `029-live-board`"


def _changelog_entry(text: str | None = None) -> str:
    """The packet 029 bullet and its nested bullets only. Packet 067 round 6: the entry ends at
    the next top-level bullet or heading, so later bullets, for example those that a release
    adds from fragments, are not part of it."""
    if text is None:
        text = (ROOT / "CHANGELOG.md").read_text("utf-8")
    start = text.index(ENTRY_START)
    ends = [i for i in (text.find("\n- ", start), text.find("\n#", start)) if i != -1]
    return text[start : min(ends, default=len(text))]


def _log_part() -> str:
    text = (ROOT / "log" / "changelog-2026-12-13.md").read_text("utf-8")
    later = (ROOT / "log" / "changelog-2026-12-14.md").read_text("utf-8")
    return text[text.index("# Packet 029") :] + later[later.index("# Packet 029") :]


DOCUMENTS = {
    "spec": lambda: (ROOT / "docs/specs/029-live-board.md").read_text("utf-8"),
    "test plan": lambda: (ROOT / "docs/test-plans/029-live-board.md").read_text("utf-8"),
    "PR draft": lambda: (ROOT / ".ai/pr-description/029-live-board.md").read_text("utf-8"),
    "changelog entry": _changelog_entry,
    "log": _log_part,
}


def prose_lines(text: str) -> list[str]:
    """The prose of a Markdown text: no fenced code, tables, quotes or code spans."""
    lines: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced or line.lstrip().startswith(("|", ">")):
            continue
        lines.append(re.sub(r"`[^`]*`", "X", line))
    return lines


def problems(text: str) -> list[str]:
    found = []
    for line in prose_lines(text):
        if ";" in line:
            found.append(f"semicolon: {line.strip()[:80]}")
        if MODALS.search(line):
            found.append(f"modal: {line.strip()[:80]}")
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            if len(sentence.split()) > MAX_WORDS:
                found.append(f"{len(sentence.split())} words: {sentence.strip()[:80]}")
    return found


@pytest.mark.parametrize("name", sorted(DOCUMENTS))
def test_packet_029_documents_follow_the_sentence_rules(name: str) -> None:
    assert problems(DOCUMENTS[name]()) == []


# Adversarial: the check finds a long sentence and a semicolon, and ignores code and tables
def test_the_check_finds_long_sentences_and_semicolons() -> None:
    long = " ".join(["word"] * 26) + "."
    assert problems(long) != []
    assert problems("One clause; another clause.") != []
    assert problems("A tab could ping-pong.") != []
    assert problems("It would start again.") != []
    assert problems("`a; b` is code.\n| a; b | c |\n```\nx; y\n```") == []
    assert problems(" ".join(["word"] * 25) + ".") == []


def _release_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "changelog_fragments", ROOT / ".github/scripts/changelog_fragments.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Packet 067 round 6: after a release, a valid fragment bullet that follows the packet 029
# entry under `### Added` is not part of the 029 entry, so this check reads only packet 029
def test_changelog_entry_ends_before_released_fragment(tmp_path: Path) -> None:
    entry = f"{ENTRY_START}):\n  - the board.\n"
    (tmp_path / "CHANGELOG.md").write_text(
        "# Changelog\n\n## Unreleased\n\n### Added\n" + entry + "\n### Fixed\n- A fix.\n",
        "utf-8",
    )
    words = " ".join(f"word{n}" for n in range(25))
    assert len(words.split()) == MAX_WORDS
    folder = tmp_path / "docs/changelog/unreleased"
    folder.mkdir(parents=True)
    (folder / "fix-long.md").write_text(f"### Added\n- {words}.\n", "utf-8")
    _release_script().release(tmp_path, "0.1.0", "2026-12-20")
    released = (tmp_path / "CHANGELOG.md").read_text("utf-8")
    assert f"{entry}- {words}.\n" in released
    assert _changelog_entry(released) == entry.removesuffix("\n")
    assert problems(_changelog_entry(released)) == []
