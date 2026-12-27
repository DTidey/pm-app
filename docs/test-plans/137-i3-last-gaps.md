# Test plan: Increment 3, close the last catalogue gaps

**Spec:** `docs/specs/137-i3-last-gaps.md`  
**Date:** 2026-12-27

## Scope

This packet adds one Vitest test, changes one Vitest test and refreshes the catalogue. It changes no application code. The packet runs no acceptance case and records no result.

## Mapping to the acceptance tests of 06

| AT case | Test | Kind | Result |
|---|---|---|---|
| AT-107.17 (03, AT-107) | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17: a direct read finds no R card or value in the views, the stored query data or the browser storage and caches of either tab" | Vitest | Pass |
| AT-107.17 (03, AT-107), directly after the control | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17 (expected to fail: the board keeps the R answer in a ref until the reload answers): the stored query data of both tabs hold no R value at once" | Vitest, `test.fails` | Expected fail |
| AT-60.8 (06, AT-60) | `api/tests/test_field_change_activity.py::test_job_entries_removal_to_empty` (packet 114, unchanged) | pytest | Pass in `make test` |

The other changed cells record answers. Their tests do not change.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1 | The AT-107.17 test passes. Before the loss, the state read finds six R values in tab one: the five values of the R card and `Iris Insider`. In tab two, it finds the other nine R values, without `Iris Insider`. The views control finds every R value. Other controls find a planted R value in the storage writes, the storage and the Cache Storage fake | Vitest |
| AC2 | The expected-fail test fails for the named reason. With the `seenResult` ref cleared on a purge (a local experiment, not committed), Vitest reports "Expect test to fail" | Vitest |
| AC3, AC5 | The catalogue check below: 57 parents, 671 cases, 666 tests on main, 5 manual, no gap, 0 problems | Script |
| AC3 | Read `test_job_entries_removal_to_empty` against AT-60.8 | Manual |
| AC3, AC4 | The row comparison below: 15 changed evidence cells, no added case, no other cell changed | Script |
| AC4 | Read the 15 cells and open items 7, 8, 10, 31, 41 and 42 | Manual |
| AC6 | `git diff --stat origin/main` names only the packet files, the catalogue and the two web test files | Script |
| All | `make lint`, `make test`, `make security`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Catalogue check

The script is the check of test plan 136 with the cells of packet 137 at `HEAD`. `HEAD` holds main at `288bd97` and the test of packet 137. Run it from the repository root with `python3 -I`, after the commit of the packet.

Expected output: `parents 57, cases 671`, basis C 635 and P 36, evidence 666 tests on main and 5 manual, and `problems: 0`.

```python
"""Check docs/acceptance/increment-3-catalogue.md (packets 115 to 137). Run from the repo root."""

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
P137_COMMIT = "HEAD"  # main at 288bd97 and the test of packet 137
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
P137 = {  # the cells that packet 137 changes
    "AT-60.8",
    "AT-71.6",
    "AT-71.8",
    "AT-71.10",
    "AT-84.8",
    "AT-84.9",
    "AT-84.10",
    "AT-84.11",
    "AT-84.13",
    "AT-84.14",
    "AT-104.4",
    "AT-104.7",
    "AT-107.17",
    "AT-130.11",
    "AT-130.13",
}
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
        P137_COMMIT
        if cid in P137
        else P136_COMMIT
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

The script is the row comparison of test plan 136. Run it from the repository root with `python3 -I`. Expected output: 15 changed evidence cells, no added case and no problem.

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

1. The state read has a control for each tab. Before the loss, tab one holds exactly the five values of the R card and one value that only the filter options hold (`Iris Insider`). Tab two holds the other nine R values. A read that misses the hook states, or that misses `useFilterOptions`, fails here.
2. The storage read and the cache read each have a control. The test plants R values, reads them back and removes them before the run. The cache control plants a body with `put` and a request URL with `addAll`. The cache read uses only `keys()` and `match`. So both reads can fail.
7. The write spy has a control. Before the run, the spy records the planted jsdom write of the probe, and the write read finds its R value. So the check of every storage write can fail.
3. The expected-fail test proves that the state read finds data that the views do not show. Directly after the control, the views show no R value, but the read finds the R board answer.
4. A local experiment cleared the `seenResult` ref of `useBoardFieldUpkeep` when the board answer became null. The expected-fail test then passed, and Vitest reported "Expect test to fail". The experiment was reverted. So the finding has exactly this cause.
5. The catalogue check with the packet 137 cells at `288bd97` reports one problem: the AT-107.17 title, which only this packet adds.
6. A `grep` over the added Markdown lines finds no semicolon, no contraction and none of the forbidden words.

## Results

Refer to the PR draft, "Checks".
