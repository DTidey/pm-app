# Test Plan: i3-atomic-catalogue

Path: `docs/test-plans/115-i3-atomic-catalogue.md`

## What changed

- New file `docs/acceptance/increment-3-catalogue.md`: the atomic child cases of Increment 3 (TEST-01, spec 065 row I3-21).
- 51 parents and 548 child cases. Every case has the state Not run.
- `docs/specs/065-increment-3-design.md`: seven statements that called the catalogue questions Q3 and Q4 open now give DEC-50.3 A and DEC-50.4 A. One dated decision log line.
- New spec, this test plan, the PR draft, the changelog fragment and the log file.
- No change in `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`.

## Acceptance tests (06)

This packet runs no acceptance test and records no result. The catalogue maps every Increment 3 parent to child cases:

- 06 parents: AT-04, AT-06, AT-08–AT-11, AT-29, AT-31, AT-54–AT-62, AT-64, AT-95, AT-97, AT-99, AT-122, AT-123, AT-130 and AT-139.
- 03 parents, identity, viewer and comments: AT-15, AT-16, AT-18, AT-38, AT-41, AT-87 and AT-105.
- 03 parents, custom fields: AT-70–AT-73, AT-75 and AT-78–AT-82.
- 03 parents, live team board and revocation: AT-83, AT-84, AT-86, AT-92, AT-100, AT-101, AT-104, AT-106 and AT-107.

## Acceptance criteria coverage

| AC | Check | Result |
|---|---|---|
| AC1 | The catalogue check compares the parents with the 50 index parents and AT-31. Each has at least one case | 51 parents, 548 cases. 25 parents of 06 (353 cases), 26 of 03 (195 cases) |
| AC2 | The catalogue check: each case row has eight cells, a basis that starts with C or P, no empty cell and the state "Not run" | 548 rows, 0 problems. Basis C 512, P 36 |
| AC3 | The catalogue check: the new IDs of each parent start after its highest Increment 2 catalogue ID and have no hole. The four kept IDs are allowed | 0 problems |
| AC4 | The catalogue check: each row of section 10 cites a DEC, TEST-01 or the 06 index | 38 rows, 0 problems |
| AC5 | The catalogue check compares the gap table (section 11) and the manual table (section 12) with the case rows. Their IDs equal the Gap and Manual cases | 96 gaps, 5 manual cases, equal |
| AC6 | The catalogue check reads each cited file at `db2de8c` with `git show`. It finds each pytest function (`def` or `async def`) and each Vitest or Playwright title | 443 pytest and 163 title references, 0 missing |
| AC7 | Review of sections 8, 13 and 14 | 6 row items, 31 open items, 7 questions |
| AC8 | `grep -n "Q3\|Q4" docs/specs/065-increment-3-design.md` | Each statement gives DEC-50.3 A or DEC-50.4 A, or names a dependency only (build plan row I3-21) |
| AC9 | `git diff --name-only origin/main...HEAD`, the style check and `validate_pr.py` | Only packet files and spec 065. Refer to "Commands" |

## Catalogue check

Run from the repository root with `python3 -I`. The script reads the catalogue (or the file in its first argument) and prints the counts. It reads each cited test file at `db2de8c`, so a test that exists only in the working tree fails.

```python
"""Check docs/acceptance/increment-3-catalogue.md (packet 115). Run from the repo root."""

import collections
import functools
import pathlib
import re
import subprocess
import sys

COMMIT = "db2de8c"  # the commit on main that the catalogue cites
INDEXED = "04 06 08 09 10 11 29 31 54 55 56 57 58 59 60 61 62 64 95 97 99 122 123 130 139"
ACCESS = "15 16 18 38 41 70 71 72 73 75 78 79 80 81 82 83 84 86 87 92 100 101 104 105 106 107"
EXPECTED = {f"AT-{n}" for n in (INDEXED + " " + ACCESS).split()}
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
def at_commit(file: str) -> str | None:
    """The file content at COMMIT, or None when the file is not there."""
    result = subprocess.run(
        ["git", "show", f"{COMMIT}:{file}"], capture_output=True, text=True, check=False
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
        content = at_commit(file)
        if content is None or not re.search(rf"^(async )?def {name}\(", content, re.M):
            problems.append(f"not at {COMMIT}: {file}::{name} ({cid})")
    for file, title in re.findall(r"`((?:web|e2e)/[\w/.-]+\.tsx?)` \"([^\"]+)\"", evidence):
        titles += 1
        content = at_commit(file)
        if content is None or title not in content:
            problems.append(f'not at {COMMIT}: {file} "{title}" ({cid})')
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

## Style check

- A `grep` over the packet Markdown finds no semicolon and no contraction. It also finds none of the words that the documentation style forbids.
- A word count over each line and each table cell finds no sentence over 25 words, outside code and quoted titles.

## Edge cases

- From spec:
  - A parent with an Increment 2 part and an Increment 3 part: AT-62 starts at AT-62.21. The numbering check proves it.
  - A moved case keeps its ID: AT-95.12, AT-95.13, AT-130.11 and AT-130.13 are in the `KEPT` set of the check.
  - A part that the index shows as 3, but whose feature comes later: the deferred rows of AT-57, AT-58, AT-60 and AT-123 cite TEST-01.
- Additional adversarial cases:
  - A cited pytest name that exists only in a later commit fails the check, because the check reads `db2de8c` with `git show`.
  - A gap case that is missing from section 11, or a row in section 11 that is not a gap, fails the table comparison.
  - A semicolon in a case row fails the check. A semicolon elsewhere fails the style check.
  - An extra parent that the index does not name fails the parent comparison.

## Commands

- `python3 -I <the check above>`: 51 parents, 548 cases, 0 problems.
- `make lint`, `make test`, `make security`, `make changelog-check`, `flock /dev/shm/pm-e2e.lock make e2e-dev` and `.github/scripts/validate_pr.py`. The PR draft records the results.

## Notes

- No pytest, Vitest or Playwright test changes. The packet is documentation only.
- The Increment 3 acceptance run (I3-23) reruns every cited test on its acceptance commit.
