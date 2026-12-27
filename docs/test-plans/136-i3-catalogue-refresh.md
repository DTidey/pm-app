# Test plan: Increment 3 catalogue refresh

**Spec:** `docs/specs/136-i3-catalogue-refresh.md`  
**Date:** 2026-12-27

## Scope

This packet changes documents only. The checks of the catalogue are a check script, a row comparison and a read of each cited test. The other checks are the repository checks, the PR validator and the changelog check. The packet runs no acceptance case and records no result.

## Mapping to the acceptance tests of 06

This packet refreshes the planned evidence of child cases of the 06 and 03 parents, and adds two child cases of AT-141 (06, section 5.15). It runs none of them. The Increment 3 acceptance run gives their states.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC2, AC5 | The catalogue check below: 57 parents, 671 cases, 0 problems | Script |
| AC1 | Read each cited test at `7fcc30c` against the setup, action and expected outcome of its case | Manual |
| AC1 | `grep` finds each cited parameter ID in its test file at `7fcc30c` | Script |
| AC1, AC6 | The row comparison below: only evidence cells change, and only AT-141.51 and AT-141.52 are new | Script |
| AC2 | AT-141.51 and AT-141.52 come from the DEC-59.3 bullet of AT-141 in 06, section 5.15 | Manual |
| AC3, AC4 | Read AT-141.48, AT-145.8 and open items 14 and 38 | Manual |
| AC6 | `git diff --stat origin/main` names only the catalogue and the packet files | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Catalogue check

The script is the check of test plan 133 with the cells of packet 136 at `7fcc30c`. Run it from the repository root with `python3 -I`.

Expected output: `parents 57, cases 671`, basis C 635 and P 36, evidence 664 tests on main, 5 manual and 2 gaps, and `problems: 0`.

```python
"""Check docs/acceptance/increment-3-catalogue.md (packets 115 to 136). Run from the repo root."""

import collections
import functools
import pathlib
import re
import subprocess
import sys

COMMIT = "db2de8c"  # the commit on main that sections 4 to 7 cite
INDEXED = "04 06 08 09 10 11 29 31 54 55 56 57 58 59 60 61 62 64 95 97 99 122 123 130 139"
ACCESS = "15 16 18 38 41 70 71 72 73 75 78 79 80 81 82 83 84 86 87 92 100 101 104 105 106 107"
NEW_COMMIT = "9a86c0d"
P130_COMMIT = "572d242"
P133_COMMIT = "a999ba5"
P136_COMMIT = "7fcc30c"
NEW_PARENTS = {f"AT-{n}" for n in range(140, 146)}
P130 = (
    {"AT-140.8", "AT-144.12"}
    | {f"AT-141.{k}" for k in range(12, 47)}
    | {f"AT-143.{k}" for k in range(16, 20)}
)
P133 = {"AT-141.47", "AT-141.48", "AT-141.49", "AT-141.50", "AT-144.13"}
P136 = {  # the cells that packet 136 changes or adds
    "AT-04.10",
    "AT-08.6",
    "AT-09.5",
    "AT-09.8",
    "AT-10.1",
    "AT-11.5",
    "AT-29.11",
    "AT-38.14",
    "AT-38.15",
    "AT-41.17",
    "AT-55.23",
    "AT-55.35",
    "AT-57.10",
    "AT-58.7",
    "AT-58.8",
    "AT-58.12",
    "AT-58.13",
    "AT-58.14",
    "AT-59.5",
    "AT-59.7",
    "AT-60.4",
    "AT-60.16",
    "AT-60.17",
    "AT-60.18",
    "AT-60.20",
    "AT-61.7",
    "AT-61.22",
    "AT-62.24",
    "AT-62.25",
    "AT-62.29",
    "AT-62.30",
    "AT-62.31",
    "AT-62.32",
    "AT-62.33",
    "AT-62.34",
    "AT-62.35",
    "AT-62.37",
    "AT-64.15",
    "AT-71.6",
    "AT-71.8",
    "AT-71.10",
    "AT-72.5",
    "AT-72.9",
    "AT-72.10",
    "AT-72.11",
    "AT-73.1",
    "AT-73.2",
    "AT-73.4",
    "AT-73.6",
    "AT-75.4",
    "AT-79.1",
    "AT-79.2",
    "AT-79.3",
    "AT-79.4",
    "AT-79.5",
    "AT-79.6",
    "AT-79.7",
    "AT-82.1",
    "AT-82.2",
    "AT-82.3",
    "AT-82.4",
    "AT-82.5",
    "AT-82.7",
    "AT-84.4",
    "AT-84.8",
    "AT-84.9",
    "AT-84.10",
    "AT-84.11",
    "AT-84.13",
    "AT-84.14",
    "AT-86.5",
    "AT-95.13",
    "AT-95.27",
    "AT-97.36",
    "AT-97.41",
    "AT-97.42",
    "AT-99.15",
    "AT-99.16",
    "AT-99.17",
    "AT-99.18",
    "AT-99.19",
    "AT-100.5",
    "AT-104.4",
    "AT-104.6",
    "AT-104.7",
    "AT-104.9",
    "AT-106.21",
    "AT-106.22",
    "AT-106.23",
    "AT-106.24",
    "AT-107.17",
    "AT-122.15",
    "AT-123.2",
    "AT-130.11",
    "AT-130.13",
    "AT-140.2",
    "AT-141.1",
    "AT-141.2",
    "AT-141.4",
    "AT-141.7",
    "AT-141.9",
    "AT-141.10",
    "AT-141.23",
    "AT-141.32",
    "AT-141.38",
    "AT-141.39",
    "AT-141.40",
    "AT-141.43",
    "AT-141.44",
    "AT-141.45",
    "AT-141.47",
    "AT-141.48",
    "AT-141.49",
    "AT-141.50",
    "AT-141.51",
    "AT-141.52",
    "AT-142.4",
    "AT-142.9",
    "AT-142.18",
    "AT-143.13",
    "AT-144.13",
    "AT-145.8",
}
P133 -= P136
EXPECTED = {f"AT-{n}" for n in (INDEXED + " " + ACCESS).split()} | NEW_PARENTS
I2_CATALOGUE = "docs/acceptance/increment-2-catalogue.md"
KEPT = {"AT-95.12", "AT-95.13", "AT-130.11", "AT-130.13"}  # DEC-50.3, DEC-50.4
path = sys.argv[1] if len(sys.argv) > 1 else "docs/acceptance/increment-3-catalogue.md"
text = pathlib.Path(path).read_text(encoding="utf-8")
cases_text = text.split("## 9. Coverage tables")[0]
rows = [line for line in cases_text.splitlines() if re.match(r"^\| AT-\d+\.\d+ \|", line)]
i2_max: dict[str, int] = collections.defaultdict(int)
i2_text = pathlib.Path(I2_CATALOGUE).read_text(encoding="utf-8").split("## 9. Coverage")[0]
for parent, k in re.findall(r"^\| (AT-\d+)\.(\d+) \|", i2_text, re.M):
    i2_max[parent] = max(i2_max[parent], int(k))


@functools.cache
def at_commit(file: str, commit: str = COMMIT) -> str | None:
    """The file content at COMMIT, or None when the file is not there."""
    result = subprocess.run(
        ["git", "show", f"{commit}:{file}"], capture_output=True, text=True, check=False
    )
    return result.stdout if result.returncode == 0 else None


def section_ids(number: str) -> list[str]:
    """The case IDs in the first column of the table of section `number`."""
    part = re.split(rf"^## {number}\. ", text, flags=re.M)[1]
    part = re.split(r"^## \d+\. ", part, flags=re.M)[0]
    return re.findall(r"^\| (AT-\d+\.\d+) \|", part, re.M)


problems: list[str] = []
per_parent: dict[str, list[int]] = collections.OrderedDict()
kinds: collections.Counter[str] = collections.Counter()
bases: collections.Counter[str] = collections.Counter()
gaps: list[str] = []
manual: list[str] = []
seen: set[str] = set()
refs = 0
titles = 0
for line in rows:
    cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
    if len(cells) != 8:
        problems.append(f"cells {len(cells)}: {line[:60]}")
        continue
    cid, basis, setup, action, outcome, source, evidence, state = cells
    parent, k = cid.split(".")
    commit = (
        P136_COMMIT
        if cid in P136
        else P133_COMMIT
        if cid in P133
        else P130_COMMIT
        if cid in P130
        else NEW_COMMIT
        if parent in NEW_PARENTS
        else COMMIT
    )
    if cid in seen:
        problems.append(f"duplicate {cid}")
    seen.add(cid)
    per_parent.setdefault(parent, []).append(int(k))
    if not re.match(r"^[CP] \(", basis):
        problems.append(f"basis {cid}: {basis}")
    bases[basis[0]] += 1
    if state != "Not run":
        problems.append(f"state {cid}: {state}")
    if not all([setup, action, outcome, source, evidence]):
        problems.append(f"empty cell {cid}")
    if ";" in line:
        problems.append(f"semicolon {cid}")
    if evidence.startswith("Gap"):
        kinds["Gap"] += 1
        gaps.append(cid)
    elif evidence.startswith("Manual"):
        kinds["Manual"] += 1
        manual.append(cid)
    else:
        kinds["Test on main"] += 1
    for file, name in re.findall(r"`((?:api|tests)/[\w/]+\.py)::(\w+)`", evidence):
        refs += 1
        content = at_commit(file, commit)
        if content is None or not re.search(rf"^(async )?def {name}\(", content, re.M):
            problems.append(f"not at {commit}: {file}::{name} ({cid})")
    for file, title in re.findall(r"`((?:web|e2e)/[\w/.-]+\.tsx?)` \"([^\"]+)\"", evidence):
        titles += 1
        content = at_commit(file, commit)
        if content is None or title not in content:
            problems.append(f'not at {commit}: {file} "{title}" ({cid})')
if sorted(section_ids("11")) != sorted(gaps):
    problems.append(f"gap table differs: {sorted(set(section_ids('11')) ^ set(gaps))}")
if sorted(section_ids("12")) != sorted(manual):
    problems.append(f"manual table differs: {sorted(set(section_ids('12')) ^ set(manual))}")
for parent, ks in per_parent.items():
    start = i2_max[parent] + 1
    kept = sorted(int(c.split(".")[1]) for c in KEPT if c.startswith(parent + "."))
    new = sorted(k for k in ks if k not in kept)
    if new != list(range(start, start + len(new))):
        problems.append(f"numbering {parent}: {sorted(ks)} (first new {start})")
if EXPECTED - set(per_parent):
    problems.append(f"missing parents {sorted(EXPECTED - set(per_parent))}")
if set(per_parent) - EXPECTED:
    problems.append(f"extra parents {sorted(set(per_parent) - EXPECTED)}")
deferred = re.split(r"^## 10\. ", text, flags=re.M)[1].split("\n## ")[0]
for line in re.findall(r"^\| AT-\d+ \|.*\|$", deferred, re.M):
    if not re.search(r"DEC-\d+|TEST-01|06 index", line.split(" | ")[-1]):
        problems.append(f"deferred row without a source: {line[:70]}")
print(f"parents {len(per_parent)}, cases {len(rows)}")
print("cases per parent:", {p: len(ks) for p, ks in per_parent.items()})
print("basis:", dict(bases))
print("evidence:", dict(kinds))
print(f"pytest references {refs}, title references {titles}")
print("problems:", len(problems))
for problem in problems:
    print(" ", problem)
sys.exit(1 if problems else 0)
```

## Row comparison

Run it from the repository root with `python3 -I`. Expected output: 120 changed evidence cells, the added cases AT-141.51 and AT-141.52, and no problem. The 120 cells are the 119 refreshed cases and the F2 note of AT-141.48. AT-141.48 is in the packet 136 set of the check script, so its test is read at `7fcc30c`.

```python
"""Compare case rows of origin/main and the working tree: only the evidence cell may change."""

import re, subprocess, sys


def rows(text):
    out = {}
    for l in text.split("## 9. Coverage tables")[0].splitlines():
        m = re.match(r"^\| (AT-\d+\.\d+) \|", l)
        if m:
            out[m.group(1)] = [c.strip() for c in l.strip().strip("|").split(" | ")]
    return out


old = rows(
    subprocess.run(
        ["git", "show", "origin/main:docs/acceptance/increment-3-catalogue.md"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
)
new = rows(open("docs/acceptance/increment-3-catalogue.md", encoding="utf-8").read())
problems = [c for c in old if c not in new]
changed = [c for c in old if c in new and old[c] != new[c]]
for c in changed:
    if [x for i, x in enumerate(old[c]) if i != 6] != [x for i, x in enumerate(new[c]) if i != 6]:
        problems.append(f"non-evidence cell changed: {c}")
added = sorted(set(new) - set(old))
print(f"changed evidence {len(changed)}, added {added}, problems {problems}")
sys.exit(1 if problems else 0)
```

## Adversarial cases

1. The catalogue check with every commit set to `7fcc30c` also gives 0 problems. So no citation of the other cases is lost on current main.
2. The catalogue check with the packet 136 cells at `a999ba5` gives 24 problems. These are the 24 tests of packet 135, which are not on main at `a999ba5`. So the new commit is necessary.
3. AT-107.17 does not cite the packet 122 test as full evidence. The test reads no stored query data.
4. AT-60.8 stays a gap. Its test comes from packet 114, which is outside this round.
5. AT-08.6 cites only the `owner` parameter. The `admin` parameter is not another Contributor.
6. AT-141.51 does not cite the packet 135 test. That test sends writes only, not previews.
7. The new IDs continue after AT-141.50 with no hole. The numbering check of the script proves it.
8. A `grep` over the added lines finds no semicolon, no contraction and none of the forbidden words.

## Results

Refer to the PR draft, "Checks".
