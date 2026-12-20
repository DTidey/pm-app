#!/usr/bin/env python3
"""Check, preview and release the changelog fragments of packet 067.

Each packet writes its entry in docs/changelog/unreleased/<packet file stem>.md. This script
checks the fragments, prints the merged Unreleased section, and on an explicit release request
writes it into CHANGELOG.md as a version section and deletes the fragments it used.
Standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

SECTIONS = ("Added", "Changed", "Deprecated", "Removed", "Fixed", "Security")
FRAGMENT_DIR = Path("docs/changelog/unreleased")
# Release deletes files in the fragment folder, so no part of its path may be a link.
GUARDED_PATHS = (Path("docs"), Path("docs/changelog"), FRAGMENT_DIR, Path("CHANGELOG.md"))
FOLDER_README = "README.md"
UNRELEASED = "## Unreleased"
# Explicit ASCII classes: Unicode digits and upper case fail, as in validate_pr.py.
NAME_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]*\.md")
PACKET_PREFIX = re.compile(r"[0-9]{3}-")
VERSION_PATTERN = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
HEADING_PATTERN = re.compile(r"### (.*)")
BULLET_PATTERN = re.compile(r"( *)- (.*)")
# A level-2 heading and its first word, after any spaces or tabs.
LEVEL2_HEADING = re.compile(r"##[ \t]+(\S+)")
ROUND_PATTERN = re.compile(r"\bround[ \t]+[0-9]+\b", flags=re.IGNORECASE)

Sections = dict[str, list[str]]


class FragmentError(Exception):
    """A fragment, the Unreleased section or the release request breaks a rule."""


def _read(path: Path) -> str:
    # Bytes first: text mode turns CRLF into LF, and the CRLF rule then never sees it.
    return path.read_bytes().decode("utf-8")


def _line_error(name: str, number: int, rule: str) -> FragmentError:
    return FragmentError(f"{name}: line {number}: {rule}")


def _add_bullet(
    sections: Sections, heading: str | None, bullet: re.Match[str], at: tuple[str, int]
) -> None:
    name, number = at
    line, indent, text = bullet.group(0), len(bullet.group(1)), bullet.group(2)
    if heading is None:
        raise _line_error(name, number, "a bullet needs a heading above it")
    items = sections[heading]
    if indent == 0:
        items.append(line)
        _check_text(text, at)
        return
    if indent % 2:
        raise _line_error(name, number, "indent is not a multiple of 2")
    if not items:
        raise _line_error(name, number, "a nested bullet needs a bullet above it")
    previous = lines_of(items[-1])[-1]
    if indent > len(previous) - len(previous.lstrip(" ")) + 2:
        raise _line_error(name, number, "indent more than one level")
    items[-1] += "\n" + line
    _check_text(text, at)


def _check_text(text: str, at: tuple[str, int]) -> None:
    if not text.strip():
        raise _line_error(*at, "empty bullet")


def _start_section(sections: Sections, heading: str, at: tuple[str, int]) -> None:
    name, number = at
    repeats = heading in sections
    # The section exists even on an error, so the bullets below it are still checked.
    sections.setdefault(heading, [])
    if heading not in SECTIONS:
        raise _line_error(name, number, f"unknown heading, use one of {', '.join(SECTIONS)}")
    if repeats:
        raise _line_error(name, number, "heading repeats")


def lines_of(text: str) -> list[str]:
    """The one line rule of this script: split on LF only. Unicode separators such as U+2028
    stay inside their line, in every command, so a release never makes a new line."""
    return text.split("\n")


def _parse_line(
    sections: Sections, heading: str | None, line: str, at: tuple[str, int]
) -> str | None:
    """Parse one non-empty line. Return the current heading."""
    if found := HEADING_PATTERN.fullmatch(line):
        _start_section(sections, found.group(1), at)
        return found.group(1)
    if bullet := BULLET_PATTERN.fullmatch(line):
        _add_bullet(sections, heading, bullet, at)
        return heading
    raise _line_error(*at, "not a heading or a bullet")


def parse_sections(text: str, name: str, *, allow_empty: bool = False) -> Sections:
    """Parse `### <Section>` headings, each followed by `- ` bullets. Nothing else. Report every
    bad line, not only the first one."""
    if "\r" in text:
        raise FragmentError(f"{name}: has CRLF or CR line endings, use LF")
    sections: Sections = {}
    heading: str | None = None
    starts: dict[str, int] = {}
    errors: list[str] = []
    for number, line in enumerate(lines_of(text), start=1):
        if not line:
            continue
        try:
            heading = _parse_line(sections, heading, line, (name, number))
        except FragmentError as error:
            errors.append(str(error))
            if found := HEADING_PATTERN.fullmatch(line):
                heading = found.group(1)  # a bad heading still owns the bullets below it
        if heading is not None:
            starts.setdefault(heading, number)
    errors += [
        str(_line_error(name, starts[section], "heading with no bullet"))
        for section, items in sections.items()
        if not items
    ]
    if errors:
        raise FragmentError("\n".join(errors))
    if not sections and not allow_empty:
        raise FragmentError(f"{name}: is empty")
    return sections


def round_errors(text: str, name: str) -> list[str]:
    """Decision 3: a fragment records the outcome once, never a review round. Round 5: the
    check reads the raw lines, so a syntax error elsewhere does not hide it."""
    return [
        str(_line_error(name, number, "looks like a review round, write the outcome instead"))
        for number, line in enumerate(lines_of(text), start=1)
        if ROUND_PATTERN.search(line)
    ]


def name_error(name: str) -> str | None:
    if NAME_PATTERN.fullmatch(name):
        return None
    return (
        f"{name}: the name must be the packet file stem or the branch name without 'hermes/',"
        " in lower-case ASCII letters, digits and hyphens, with '.md'"
    )


def reference_errors(sections: Sections, name: str) -> list[str]:
    """A numbered fragment names its packet file stem in at least one top-level bullet."""
    if not PACKET_PREFIX.match(name):
        return []
    stem = name.removesuffix(".md")
    # The complete stem: `067-x` does not match `067-x-v2` or `1067-x`.
    pattern = re.compile(rf"(?<![A-Za-z0-9-]){re.escape(stem)}(?![A-Za-z0-9-])")
    if any(pattern.search(lines_of(item)[0]) for items in sections.values() for item in items):
        return []
    return [f"{name}: no top-level bullet names the packet, for example (packet `{stem}`)"]


def _fragment_errors(root: Path, path: Path) -> tuple[Sections, list[str]]:
    name = path.name
    if path.is_symlink():
        return {}, [f"{name}: is a symbolic link, the folder holds fragment files only"]
    if not path.is_file():
        return {}, [f"{name}: not a file, the folder holds fragment files only"]
    if error := name_error(name):
        return {}, [error]
    spec = f"docs/specs/{name}"
    if PACKET_PREFIX.match(name) and not (root / spec).is_file():
        return {}, [f"{name}: no packet spec {spec}, use the packet file stem"]
    try:
        text = _read(path)
    except UnicodeDecodeError as error:
        return {}, [f"{name}: {error}"]
    rounds = round_errors(text, name)
    try:
        sections = parse_sections(text, name)
    except FragmentError as error:
        return {}, lines_of(str(error)) + rounds
    return sections, rounds + reference_errors(sections, name)


def link_errors(root: Path) -> list[str]:
    return [f"{path}: is a symbolic link" for path in GUARDED_PATHS if (root / path).is_symlink()]


def load_fragments(root: Path) -> tuple[list[tuple[Path, Sections]], list[str]]:
    """Return the fragments sorted by file name, and every error found."""
    fragments: list[tuple[Path, Sections]] = []
    errors: list[str] = []
    if not (root / FRAGMENT_DIR).is_dir():
        return [], [f"{FRAGMENT_DIR}: the fragment folder is missing"]
    entries = sorted((root / FRAGMENT_DIR).iterdir(), key=lambda p: p.name)
    for path in entries:
        if path.name == FOLDER_README:
            continue
        sections, found = _fragment_errors(root, path)
        errors.extend(found)
        if not found:
            fragments.append((path, sections))
    return fragments, errors


def split_changelog(text: str) -> tuple[str, str, str]:
    """Split CHANGELOG.md into the text before, the Unreleased body and the text after."""
    parts = lines_of(text)
    lines = [part + "\n" for part in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
    starts = [i for i, line in enumerate(lines) if line.removesuffix("\n") == UNRELEASED]
    if len(starts) != 1:
        raise FragmentError(f"CHANGELOG.md: needs exactly one `{UNRELEASED}` line")
    start = starts[0]
    later = range(start + 1, len(lines))
    end = next((i for i in later if LEVEL2_HEADING.match(lines[i])), len(lines))
    before, body, after = lines[:start], lines[start + 1 : end], lines[end:]
    return "".join(before), "".join(body), "".join(after)


def merge(base: Sections, fragments: list[tuple[Path, Sections]]) -> Sections:
    merged: Sections = {section: list(base.get(section, [])) for section in SECTIONS}
    for _path, sections in fragments:
        for section, items in sections.items():
            merged[section].extend(items)
    return {section: items for section, items in merged.items() if items}


def render(heading: str, sections: Sections) -> str:
    parts = [f"{heading}\n\n"]
    for section, items in sections.items():
        parts.append(f"### {section}\n" + "\n".join(items) + "\n\n")
    return "".join(parts)


def gather(root: Path) -> tuple[str, Sections, str, list[tuple[Path, Sections]]]:
    """Check everything. Return the text before, the merged sections, the text after and the
    fragments. Raise FragmentError with every problem found."""
    # Round 3: a linked guarded path is refused before any file is opened or listed.
    if links := link_errors(root):
        raise FragmentError("\n".join(links))
    fragments, errors = load_fragments(root)
    before, body, after = "", "", ""
    base: Sections = {}
    try:
        before, body, after = split_changelog(_read(root / "CHANGELOG.md"))
        base = parse_sections(body, "CHANGELOG.md (Unreleased)", allow_empty=True)
    except (FragmentError, OSError, UnicodeDecodeError) as error:
        errors.append(str(error))
    if errors:
        raise FragmentError("\n".join(errors))
    return before, merge(base, fragments), after, fragments


def _versions(text: str) -> list[tuple[int, ...]]:
    found = []
    for line in lines_of(text):
        heading = LEVEL2_HEADING.match(line)
        if heading and VERSION_PATTERN.fullmatch(word := heading.group(1)):
            found.append(tuple(int(part) for part in word.split(".")))
    return found


def check_release_request(version: str, date: str, changelog: str) -> None:
    if not VERSION_PATTERN.fullmatch(version):
        raise FragmentError(f"version '{version}' must be MAJOR.MINOR.PATCH, for example 0.2.0")
    try:
        valid_date = bool(DATE_PATTERN.fullmatch(date)) and bool(datetime.date.fromisoformat(date))
    except ValueError:
        valid_date = False
    if not valid_date:
        raise FragmentError(f"date '{date}' must be a real date in the form YYYY-MM-DD")
    wanted = tuple(int(part) for part in version.split("."))
    existing = _versions(changelog)
    if wanted in existing:
        raise FragmentError(f"version {version} already exists in CHANGELOG.md")
    if existing and wanted < max(existing):
        newest = ".".join(str(part) for part in max(existing))
        raise FragmentError(f"version {version} is not higher than {newest}")


def write_temporary(handle: int, temporary: Path, path: Path, text: str) -> None:
    """Write the new text to the open temporary file, with the permission bits of `path`. The
    caller owns the temporary file and deletes it on an error."""
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    # mkstemp creates mode 0600. The release keeps the mode of the existing file.
    os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))


def release_text(before: str, merged: Sections, after: str, heading: str) -> str:
    """Only the new section is normalised. The text before and after stays byte for byte."""
    section = render(heading, merged).rstrip("\n") + "\n"
    return before + f"{UNRELEASED}\n\n" + section + ("\n" + after if after else "")


def _restore(moved: list[tuple[Path, Path]], staging: Path) -> bool:
    """Move each staged fragment back. A failed move does not stop the next one. Return True
    when every fragment is back and the staging folder is gone."""
    restored = True
    for staged, original in reversed(moved):
        if not staged.exists():  # an interrupt can stop a recorded move before it runs
            continue
        try:
            os.replace(staged, original)
        except OSError:
            restored = False
    if restored:
        try:
            staging.rmdir()
        except OSError:
            restored = False
    return restored


def _roll_back(moved: list[tuple[Path, Path]], staging: Path, temporary: Path | None) -> None:
    """Undo steps 1 and 2 before the rename. Both cleanups run, even when one fails. Raise
    FragmentError with every path that needs manual recovery."""
    left: list[str] = []
    if temporary is not None:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            left.append(f"delete the temporary file {temporary}")
    if not _restore(moved, staging):
        left.append(f"move each fragment in {staging} back to {FRAGMENT_DIR}, then delete it")
    if left:
        raise FragmentError("release failed, CHANGELOG.md is unchanged, " + " and ".join(left))


def write_and_remove(changelog: Path, text: str, fragments: list[Path]) -> None:
    """Move the fragments to a staging folder, write the changelog, then delete the staging
    folder. On any error, the fragments go back and the changelog stays unchanged."""
    staging = Path(tempfile.mkdtemp(dir=changelog.parent / FRAGMENT_DIR.parent, prefix=".release-"))
    moved: list[tuple[Path, Path]] = []
    temporary: Path | None = None
    try:
        for path in fragments:
            moved.append((staging / path.name, path))  # recorded before the move
            os.replace(path, staging / path.name)
        handle, name = tempfile.mkstemp(dir=changelog.parent, prefix=".changelog-", text=True)
        temporary = Path(name)
        write_temporary(handle, temporary, changelog, text)
        os.replace(temporary, changelog)
    except BaseException as error:
        if temporary is not None and not temporary.exists():
            # The new CHANGELOG.md is in place and holds the fragments, so never restore them.
            message = f"wrote CHANGELOG.md, but delete the staging folder {staging}"
            raise FragmentError(message) from error
        _roll_back(moved, staging, temporary)
        raise
    try:
        shutil.rmtree(staging)
    except OSError as error:
        message = f"wrote CHANGELOG.md, but delete the staging folder {staging}"
        raise FragmentError(message) from error


def release(root: Path, version: str, date: str) -> int:
    before, merged, after, fragments = gather(root)
    changelog = root / "CHANGELOG.md"
    check_release_request(version, date, _read(changelog))
    if not merged:
        raise FragmentError("nothing to release: no fragment and an empty Unreleased section")
    text = release_text(before, merged, after, f"## {version} - {date}")
    try:
        write_and_remove(changelog, text, [path for path, _sections in fragments])
    except OSError as error:
        raise FragmentError(f"release failed and changed no file: {error}") from error
    return len(fragments)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=lines_of(__doc__)[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check every fragment and the Unreleased section")
    commands.add_parser("preview", help="print the Unreleased section as a release writes it")
    release_command = commands.add_parser("release", help="write a version section")
    release_command.add_argument("version", help="MAJOR.MINOR.PATCH, for example 0.2.0")
    release_command.add_argument("--date", default=datetime.date.today().isoformat())
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    root: Path = args.root
    try:
        if args.command == "check":
            fragments = gather(root)[3]
            print(f"{len(fragments)} fragment file(s) and the Unreleased section pass the check.")
        elif args.command == "preview":
            _before, merged, _after, _fragments = gather(root)
            sys.stdout.write(render(UNRELEASED, merged))
        else:
            used = release(root, args.version, args.date)
            print(f"Wrote {args.version} to CHANGELOG.md and deleted {used} fragment file(s).")
    except FragmentError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
