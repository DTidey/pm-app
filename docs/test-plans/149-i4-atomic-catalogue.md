# Test Plan: i4-atomic-catalogue

Path: `docs/test-plans/149-i4-atomic-catalogue.md`

## What changed

- New file `docs/acceptance/increment-4-catalogue.md`: the atomic child cases of Increment 4 (TEST-01, spec 147 row I4-18).
- 50 parents and 1085 child cases. Every case has the state Not run.
- New spec, this test plan, the PR draft, the changelog fragment and the log file.
- No change in `docs/requirements/`, `docs/specs/147-increment-4-design.md`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`.

## Acceptance tests (06)

This packet runs no acceptance test and records no result. The catalogue maps every Increment 4 parent to child cases:

- 06 index parents: AT-02, AT-03, AT-12, AT-25–AT-27, AT-51, AT-54–AT-60, AT-62, AT-93, AT-95, AT-98, AT-120, AT-121 and AT-130.
- 03 index parents: AT-14, AT-19, AT-24, AT-38, AT-39, AT-70, AT-71, AT-74, AT-76–AT-78, AT-83, AT-85, AT-87, AT-88, AT-91, AT-102, AT-103, AT-106 and AT-107.
- DEC parents: AT-137 (DEC-54.1), AT-141 (DEC-52.5) and AT-143 (DEC-52.9).
- Regression parents: AT-01, AT-15, AT-28, AT-37, AT-45 and AT-92.

## Acceptance criteria coverage

| AC | Check | Result |
|---|---|---|
| AC1 | The catalogue check compares the parents with the expected 50. It asserts one section 11.1 row for each parent, with its case count and every build packet of its cases | 50 parents, 1085 cases, 0 problems |
| AC2 | The catalogue check: each case row has eight cells, a basis that starts with C or P, no empty cell and the state "Not run". An expected outcome with two joined clauses is a problem, except the reviewed list of single outcomes. A sentence of more than 25 words in a case cell is a problem | 1085 rows, 0 problems. Basis C 1024, P 61. 13 two-clause hits, all in the reviewed list |
| AC3 | The catalogue check: the new IDs of each parent start after its highest earlier catalogue ID and have no hole. The three kept IDs are allowed. Each case ID in the text outside the case tables exists in a catalogue | 0 problems |
| AC4 | The catalogue check reads each cited file at `17d294d` and finds each pytest function and each Vitest title. Each case names exactly one build packet of spec 147. The section 11.3 rows equal the counts, each case counted once, and sum to the case total | 15 cases cite a test on main, 0 missing. 1069 cite a label. 1 is manual. Sum 1085 |
| AC5 | Review of section 12. The catalogue check asserts the AT-57 bullet 1 row in section 12. It also asserts that each "Refer to question Qn" points to a question that names the parent. For AT-120, it asserts the cases of each LIF-03 row and state, read from 01-work-management. A task row must also name the operational task in at least one Open and one Archived task setup | Present, 0 problems |
| AC6 | The catalogue check asserts six DEC-61.1 cases under AT-91, each with I4-04 | 6 cases, 0 problems |
| AC7 | The catalogue check compares the manual table with the manual cases. Review of sections 14 and 15 | 1 manual case, equal. 27 open items, 9 questions |
| AC8 | `git diff --name-only origin/main...HEAD`, the style check and `validate_pr.py` | Refer to "Commands" |

## Catalogue check

Run from the repository root with `python3 -I`. The script reads the catalogue and prints the counts. It reads each cited test file at `17d294d`. It records a problem for each failed assert and prints the list.

```python
"""Check docs/acceptance/increment-4-catalogue.md (packet 149). Run from the repo root."""

import collections
import pathlib
import re
import subprocess

COMMIT = "17d294d"
PATH = "docs/acceptance/increment-4-catalogue.md"
EXPECTED = set(
    ("AT-" + n)
    for n in (
        "02 03 12 25 26 27 51 54 55 56 57 58 59 60 62 93 95 98 120 121 130 "
        "14 19 24 38 39 70 71 74 76 77 78 83 85 87 88 91 102 103 106 107 "
        "137 141 143 01 15 28 37 45 92"
    ).split()
)
KEPT = {"AT-95.14", "AT-130.12", "AT-137.12"}
LABELS = {
    "I4-01",
    "I4-02",
    "I4-03",
    "I4-04",
    "I4-05",
    "I4-06",
    "I4-07",
    "I4-08",
    "I4-09a",
    "I4-09b",
    "I4-10",
    "I4-11",
    "I4-12a",
    "I4-12b",
    "I4-12c",
    "I4-13",
    "I4-14",
    "I4-15a",
    "I4-15b",
    "I4-16a",
    "I4-16b",
    "I4-17",
    "I4-19",
}
# Joins of two clauses in one expected outcome.
JOIN = re.compile(
    r", and | and no | and the | and it | and a | and an | and each | and its | and nothing "
    r"| and every | and they | but | while |, or "
)
# Hits reviewed by hand: one observation with a list of nouns, not two outcomes.
REVIEWED = {
    "A new history entry holds Not rated, the reason, the actor and the time",
    "Each frame that B receives holds only identifiers and a change type",
    "Each rating shows its text and a colour together",
    "The frame that B receives holds only identifiers and a change type",
    "The project history gets one entry with the field key and the before and after values",
    "The project history gets one new entry with the value, the reason, the actor and the time",
    "The read succeeds with the standard fields and the task counts",
    "The revisions hold the original body and the corrected body, each with its actor, time "
    "and reason",
    "The screen offers no control for the action (Move to and the drag of the card)",
    "The start date and the target date do not change",
    "The status, the priority and the dates do not change",
}


def section(name, end):
    return text.split(name)[1].split(end)[0]


def git_show(file):
    return subprocess.run(
        ["git", "show", f"{COMMIT}:{file}"], capture_output=True, text=True, check=False
    ).stdout


text = pathlib.Path(PATH).read_text(encoding="utf-8")
cases_text = text.split("## 11. Coverage tables")[0]
rows = [line for line in cases_text.splitlines() if re.match(r"^\| AT-\d+\.\d+ \|", line)]
earlier = collections.defaultdict(int)
for old in ("docs/acceptance/increment-2-catalogue.md", "docs/acceptance/increment-3-catalogue.md"):
    for parent, k in re.findall(r"^\| (AT-\d+)\.(\d+) \|", pathlib.Path(old).read_text(), re.M):
        earlier[parent] = max(earlier[parent], int(k))
problems, by_parent, basis, kinds = (
    [],
    collections.defaultdict(list),
    collections.Counter(),
    collections.Counter(),
)
per_packet, labels_of, joins = collections.Counter(), collections.defaultdict(set), []
for row in rows:
    cells = [cell.strip() for cell in row.strip().strip("|").split(" | ")]
    if len(cells) != 8 or any(not cell for cell in cells):
        problems.append(("cells", cells[0]))
        continue
    cid, b, _, _, outcome, _, ev, state = cells
    # AGENTS.md documentation style: sentences of 25 words or fewer.
    for cell in cells[1:6]:
        if any(len(part.split()) > 25 for part in re.split(r"(?<=[.!?])\s+", cell)):
            problems.append(("long sentence", cid))
    parent, k = cid.rsplit(".", 1)
    by_parent[parent].append((cid, int(k)))
    basis[b[0]] += 1
    if b[0] not in "CP" or state != "Not run":
        problems.append(("basis or state", cid))
    if JOIN.search(outcome):
        joins.append(cid)
        if outcome not in REVIEWED:
            problems.append(("two outcomes", cid, outcome))
    if ev.startswith("Manual"):
        kinds["manual"] += 1
        continue
    found = set(re.findall(r"I4-\d\d[abc]?", ev))
    if len(found) != 1 or not found <= LABELS:
        problems.append(("label", cid, ev))
    per_packet.update(found)
    labels_of[parent] |= found
    if ev.startswith("`"):
        kinds["main"] += 1
        for ref in re.findall(r"`([^`]+)`", ev):
            file, _, name = ref.partition("::")
            if name and not re.search(rf"def {re.escape(name)}\(", git_show(file)):
                problems.append(("missing test", cid, ref))
        for file, title in re.findall(r'`(web/[^`]+)` "([^"]+)"', ev):
            if title not in git_show(file):
                problems.append(("missing title", cid, title))
    else:
        kinds["packet"] += 1
if set(by_parent) != EXPECTED:
    problems.append(("parents", set(by_parent) ^ EXPECTED))
for parent, ids in by_parent.items():
    new = [k for cid, k in ids if cid not in KEPT]
    if new and new != list(range(earlier[parent] + 1, earlier[parent] + 1 + len(new))):
        problems.append(("numbering", parent, new[:3]))
# AC1: one row in section 11.1 for each parent, with its count and its build packets.
cover = {}
for line in section("### 11.1", "### 11.2").splitlines():
    cells = [cell.strip() for cell in line.strip().strip("|").split(" | ")]
    if re.fullmatch(r"AT-\d+", cells[0]):
        cover[cells[0]] = cells
for parent in EXPECTED:
    cells = cover.get(parent)
    if not cells or cells[4] != str(len(by_parent[parent])):
        problems.append(("11.1 row", parent))
    elif not labels_of[parent] <= set(re.findall(r"I4-\d\d[abc]?", cells[5])):
        problems.append(("11.1 packets", parent))
# Section 11.3: each case counts once, and the rows sum to the case total.
table = dict(
    re.findall(r"^\| (I4-\d\d[abc]?|Manual) \| (\d+) \|", section("### 11.3", "## 12."), re.M)
)
counted = {label: str(per_packet.get(label, 0)) for label in LABELS} | {
    "Manual": str(kinds["manual"])
}
if table != counted or sum(int(n) for n in table.values()) != len(rows):
    problems.append(("11.3 counts", table, counted))
# AC5: the AT-57 bullet 1 row of section 12.
if not re.search(r"^\| AT-57 \| Bullet 1", section("## 12.", "## 13."), re.M):
    problems.append(("section 12", "AT-57 bullet 1"))
# AC6: six note 8 cases under AT-91, each owned by I4-04.
note8 = [r for r in rows if r.startswith("| AT-91.") and "DEC-61.1" in r and "| I4-04 |" in r]
if len(note8) != 6:
    problems.append(("note 8", len(note8)))
# Each "Refer to question Qn" points to a question that names the parent.
questions = dict(
    re.findall(r"^- \*\*(Q\d+)\.(.*?)(?=^- \*\*Q|\Z)", section("## 15.", "\0"), re.M | re.S)
)
current = None
for line in text.splitlines():
    current = (re.match(r"^### (AT-\d+) ", line) or [None, current])[1]
    for q in re.findall(r"Refer to question (Q\d+)", line):
        if current not in questions.get(q, ""):
            problems.append(("question", current, q))
# AT-120: each pair of a LIF-03 row and a state column has its cases (06: "each pair").
lif03 = pathlib.Path("docs/requirements/01-work-management.md").read_text(encoding="utf-8")
lif03 = lif03.split("| Action | Open | Closed | Archived project | Archived task |")[1]
pairs = {}
for line in lif03.split("\n\n")[0].splitlines()[2:]:
    action, *cells = [cell.strip() for cell in line.strip().strip("|").split(" | ")]
    pairs[action] = [cell.split(".")[0] for cell in cells]
STATES = ["Open", "Closed", "Archived project", "Archived task"]
at120 = collections.defaultdict(list)
for row in rows:
    cells = [cell.strip() for cell in row.strip().strip("|").split(" | ")]
    pair = re.fullmatch(r'C \(LIF-03, row "(.+)", (.+)\)', cells[1])
    if cells[0].startswith("AT-120.") and pair:
        at120[pair.groups()].append(cells)
for action, cells in pairs.items():
    names = [name for name, _ in at120 if action.startswith(name)]
    if len(set(names)) != 1:
        problems.append(("LIF-03 row", action))
        continue
    for state, cell in zip(STATES, cells, strict=True):
        found = at120.get((names[0], state), [])
        outcomes = {case[4] for case in found}
        if cell == "—":
            ok = not found
        elif cell == "Allowed":
            ok = bool(found) and outcomes == {"The action succeeds"}
        else:
            ok = {"The request is refused", "The data does not change"} <= outcomes
        if not ok:
            problems.append(("LIF-03 pair", names[0], state))
        # A task row (one with an Archived task cell) also covers the operational task.
        if cells[3] != "—" and state in ("Open", "Archived task"):
            if not any("operational task" in case[2] for case in found):
                problems.append(("LIF-03 operational", names[0], state))
for (_, state), found in at120.items():
    wanted = {"Open": "Planned, Active or On Hold", "Closed": "Completed or Cancelled"}.get(state)
    if wanted and any(
        wanted not in case[2] and "operational task" not in case[2] for case in found
    ):
        problems.append(("LIF-03 states", state))
# Every case ID in the text outside the case tables exists in this catalogue or an earlier one.
ids = {row.split(" | ")[0][2:] for row in rows}
for old in ("docs/acceptance/increment-2-catalogue.md", "docs/acceptance/increment-3-catalogue.md"):
    ids |= set(re.findall(r"^\| (AT-\d+\.\d+) \|", pathlib.Path(old).read_text(), re.M))
prose = "\n".join(line for line in text.splitlines() if not re.match(r"^\| AT-\d+\.\d+ \|", line))
for cited in set(re.findall(r"\bAT-\d+\.\d+\b", prose)) - ids:
    problems.append(("unknown ID", cited))
manual = re.findall(r"^\| (AT-\d+\.\d+) \|", section("## 13. Manual cases", "## 14."), re.M)
if len(manual) != kinds["manual"]:
    problems.append(("manual table", manual))
print(
    len(by_parent), "parents", len(rows), "cases", dict(basis), dict(kinds), "note 8:", len(note8)
)
print(
    "two-clause hits:",
    len(joins),
    "reviewed:",
    len(joins) - sum(p[0] == "two outcomes" for p in problems),
)
print("problems:", problems or "none")
```

## Commands

| Command | Result |
|---|---|
| The catalogue check above | Refer to the PR draft, "Checks" |
| `UV_NO_SYNC=1 make lint` | Refer to the PR draft |
| `UV_NO_SYNC=1 make test` | Refer to the PR draft |
| `UV_NO_SYNC=1 make changelog-check` | Refer to the PR draft |
| `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`) | Refer to the PR draft |
| `git diff --name-only origin/main...HEAD` | The six packet files only |

## Adversarial cases

- A case row with seven cells or an empty cell: the check reports "cells".
- A cited pytest name that does not exist at `17d294d`: the check reports "missing test".
- A new ID that reuses an Increment 3 ID, for example AT-62.37: the check reports "numbering".
- A label that is not in the spec 147 build plan, for example I4-20: the check reports "label".
- An expected outcome "The board holds the task, and the count rises": the check reports "two outcomes".
- A section 11.3 row that counts a case twice, for example I4-17 with 2: the check reports "11.3 counts".
- "Refer to question Q6" under AT-141, where Q6 is about AT-77: the check reports "question".
- The round 1 catalogue: the check reports 85 "two outcomes", the "11.3 counts" problem and the AT-141 "question" problem.
- No AT-120 case for the pair "Set RAG rating" and Closed: the check reports "LIF-03 pair".
- An Open case that names only Active, as in round 2: the check reports "LIF-03 states".
- An open item that cites AT-14.99: the check reports "unknown ID".
- A task row Open setup without the operational task, as in round 3: the check reports "LIF-03 operational".
- A setup of 26 words in one sentence, as AT-14.21 had in round 4: the check reports "long sentence".
