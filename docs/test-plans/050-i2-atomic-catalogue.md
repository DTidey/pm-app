# Test Plan: i2-atomic-catalogue

Path: `docs/test-plans/050-i2-atomic-catalogue.md`

## What changed
- New file `docs/acceptance/increment-2-catalogue.md`: the atomic child cases of Increment 2 (TEST-01, DEC-47.10).
- 45 parents and 442 child cases. Every case has the state Not run.
- New spec, this test plan, the PR draft, a `CHANGELOG.md` entry and a `log/changelog-2026-12-13.md` entry.
- No change in `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`.

## Acceptance tests (06)
This packet runs no acceptance test and records no result. The catalogue maps every Increment 2 parent to child cases:
- 06 parents: AT-01, AT-05, AT-06, AT-07, AT-13, AT-28, AT-31, AT-37, AT-62–AT-66, AT-95–AT-98, AT-130, AT-133, AT-136, AT-137 and AT-139.
- 03 parents, identity and viewer: AT-15, AT-16, AT-17, AT-18, AT-24, AT-38, AT-39 and AT-41.
- 03 parents, live events and the review findings: AT-83, AT-86, AT-88–AT-90, AT-92, AT-100, AT-102 and AT-105–AT-108.
- 03 parents, bootstrap and recovery: AT-110 and AT-111.

## Acceptance criteria coverage
| AC | Check | Result |
|---|---|---|
| AC1 | The catalogue check compares the parents with the expected 22 parents of the 06 index. Each has at least one case. The parent table 9.1 has 22 rows | 22 parents, 242 cases |
| AC2 | The catalogue check compares the parents with the expected 23 access parents. Section 2.1 states the rule, and table 9.2 gives the source of each parent | 23 parents, 200 cases |
| AC3 | The catalogue check: each case row has eight cells and a basis that starts with C or P. The `AT-nn.k` IDs of each parent are 1 to n, in any order | 442 rows, 0 problems |
| AC4 | The catalogue check: the state cell of each row is "Not run". The outcome review (Round 2, finding 6) found one outcome in each cell | 0 problems |
| AC5 | The catalogue check: each row of section 10 cites a DEC, TEST-01 or the 06 index. Section 10.1 lists the parts that wait for Q3 and Q4 | 42 rows, 6 pending rows |
| AC6 | The catalogue check: the IDs of the gap table (section 11) equal the cases whose evidence is "Gap" | 72 gaps, equal |
| AC7 | The catalogue check compares the packet table (section 12) and the evidence table (9.3) with the case rows: the IDs, the counts and the total | 029: 47, 030: 15, 032: 12, 033: 20, 049: 8. Section 12 and table 9.3 match the case rows |
| AC8 | The catalogue check reads each cited file at `dfc61a1` with `git show`. It finds each cited pytest function (`def` or `async def`) and each Vitest or Playwright title there | 260 pytest and 79 title references, 0 missing |
| AC9 | `git diff --stat main` lists only the packet files. Section 14 holds six questions. AT-22 joins the access parents (round 3) | Only packet files |
| AC10 | The style check, `make lint`, `make precommit` and `validate_pr.py` | Refer to "Commands" |

## Catalogue check
Run from the repository root with `python3 -I`. The script reads the catalogue (or the file in its first argument) and prints the counts. It reads each cited test file at `dfc61a1`, so a test that exists only in the working tree fails.

```python
"""Check docs/acceptance/increment-2-catalogue.md (packet 050). Run from the repo root."""

import collections
import functools
import pathlib
import re
import subprocess
import sys

COMMIT = "dfc61a1"  # the commit on main that the catalogue cites
INDEXED = "01 05 06 07 13 28 31 37 62 63 64 65 66 95 96 97 98 130 133 136 137 139"
ACCESS = "15 16 17 18 22 24 38 39 41 83 86 88 89 90 92 100 102 105 106 107 108 110 111"
EXPECTED = {f"AT-{n}" for n in (INDEXED + " " + ACCESS).split()}
path = sys.argv[1] if len(sys.argv) > 1 else "docs/acceptance/increment-2-catalogue.md"
text = pathlib.Path(path).read_text(encoding="utf-8")
cases_text = text.split("## 9. Coverage tables")[0]
rows = [line for line in cases_text.splitlines() if re.match(r"^\| AT-\d+\.\d+ \|", line)]


@functools.cache
def at_commit(file: str) -> str | None:
    """The file content at COMMIT, or None when the file is not there."""
    result = subprocess.run(
        ["git", "show", f"{COMMIT}:{file}"], capture_output=True, text=True, check=False
    )
    return result.stdout if result.returncode == 0 else None


problems: list[str] = []
per_parent: dict[str, list[int]] = collections.OrderedDict()
kinds: collections.Counter[str] = collections.Counter()
by_packet: dict[str, list[str]] = collections.defaultdict(list)
gaps: list[str] = []
seen: set[str] = set()
evidence_of: dict[str, str] = {}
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
    evidence_of[cid] = evidence
    per_parent.setdefault(parent, []).append(int(k))
    if not re.match(r"^[CP] \(", basis):
        problems.append(f"basis {cid}: {basis}")
    if state != "Not run":
        problems.append(f"state {cid}: {state}")
    if not all([setup, action, outcome, source, evidence]):
        problems.append(f"empty cell {cid}")
    m = re.search(r"Packet (0\d\d)", evidence)
    if evidence.startswith("Gap"):
        kinds["Gap"] += 1
        gaps.append(cid)
    elif m:
        kinds["Packet " + m.group(1)] += 1
        by_packet[m.group(1)].append(cid)
    elif evidence.startswith("Manual"):
        kinds["Manual"] += 1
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
gap_section = text.split("## 11.")[1].split("## 12.")[0]
gap_table = re.findall(r"^\| (AT-\d+\.\d+) \|", gap_section, re.M)
if sorted(gap_table) != sorted(gaps):
    problems.append(f"gap table {sorted(gap_table)} != {sorted(gaps)}")
for parent, ks in per_parent.items():
    if sorted(ks) != list(range(1, len(ks) + 1)):
        problems.append(f"numbering {parent}: {sorted(ks)}")
if EXPECTED - set(per_parent):
    problems.append(f"missing parents {sorted(EXPECTED - set(per_parent))}")
if set(per_parent) - EXPECTED:
    problems.append(f"unexpected parents {sorted(set(per_parent) - EXPECTED)}")
coverage_text = text.split("## 9. Coverage tables")[1].split("### 9.3")[0]
coverage_rows = re.findall(
    r"^\| (AT-\d+) \| .*\| (AT-\d+)\.(\d+)–(AT-\d+)\.(\d+) \| (\d+) \|$", coverage_text, re.M
)
for parent, first, low, last, high, count_cell in coverage_rows:
    count = len(per_parent.get(parent, []))
    row = f"{parent}: {first}.{low}–{last}.{high} | {count_cell}"
    if first != parent or last != parent or low != "1":
        problems.append(f"coverage row {row} names another parent or start")
    if int(high) != count or int(count_cell) != count:
        problems.append(f"coverage row {row} != {count} cases")
row_parents = collections.Counter(row[0] for row in coverage_rows)
if set(row_parents) != EXPECTED or any(n != 1 for n in row_parents.values()):
    missing = sorted(EXPECTED - set(row_parents))
    twice = sorted(p for p, n in row_parents.items() if n != 1)
    problems.append(f"coverage tables: missing {missing}, more than once {twice}")
deferred = text.split("## 10.")[1].split("### 10.1")[0]
for row in re.findall(r"^\| AT-\d+ \|.*\|$", deferred, re.M):
    if not re.search(r"DEC-|TEST-01|06 index", row.rsplit("|", 2)[1]):
        problems.append(f"deferred row without a deciding source: {row[:60]}")


def expand(cell: str) -> set[str]:
    """Expand 'AT-62.1–AT-62.4, AT-65.2' into single case IDs."""
    found: set[str] = set()
    for first, last in re.findall(r"(AT-\d+\.\d+)(?:–(AT-\d+\.\d+))?", cell):
        if not last:
            found.add(first)
            continue
        parent, low = first.split(".")
        if last.split(".")[0] != parent:
            found.add(f"range across parents: {first}–{last}")
            continue
        found.update(f"{parent}.{k}" for k in range(int(low), int(last.split(".")[1]) + 1))
    return found


manual = {cid for cid, ev in evidence_of.items() if ev.startswith("Manual")}
packet_section = text.split("## 12.")[1].split("## 13.")[0]
packet_rows = re.findall(r"^\| (0\d\d) [^|]*\| ([^|]*) \| (\d+) \|", packet_section, re.M)
PACKETS = ["029", "030", "032", "033", "049"]
if sorted(row[0] for row in packet_rows) != PACKETS:
    problems.append(f"packet table rows {sorted(row[0] for row in packet_rows)} != {PACKETS}")
for packet, cell, count in packet_rows:
    expected_ids = set(by_packet.get(packet, [])) | (manual if packet == "033" else set())
    listed = expand(cell)
    if listed != expected_ids or int(count) != len(expected_ids):
        problems.append(
            f"packet table {packet}: listed {len(listed)}, count {count}, cases {len(expected_ids)}"
        )
kind_rows = dict(re.findall(r"^\| (A test on main|Gap|Packet 0\d\d)[^|]*\| (\d+) \|", text, re.M))
published = {
    "Test on main": kinds["Test on main"],
    "Gap": kinds["Gap"],
    **{f"Packet {p}": len(ids) for p, ids in by_packet.items()},
}
published["Packet 033"] = published.get("Packet 033", 0) + kinds["Manual"]
for label, count in kind_rows.items():
    key = "Test on main" if label == "A test on main" else label
    if int(count) != published.get(key, 0):
        problems.append(f"evidence table {label}: {count} != {published.get(key, 0)}")
total = re.search(r"^\| \*\*Total\*\* \| \*\*(\d+)\*\* \|", text, re.M)
if not total or int(total.group(1)) != len(rows):
    problems.append(f"evidence table total != {len(rows)}")
indexed = sum(len(per_parent.get(f"AT-{n}", [])) for n in INDEXED.split())
print(
    "parents",
    len(per_parent),
    "cases",
    len(rows),
    "indexed",
    indexed,
    "access",
    len(rows) - indexed,
)
for parent, ks in per_parent.items():
    print(f"  {parent}: {len(ks)}")
print("kinds", dict(kinds), "pytest references", refs, "title references", titles)
for packet, ids in sorted(by_packet.items()):
    print("packet", packet, len(ids), ids)
print("gaps", len(gaps), gaps)
print("problems", len(problems))
for problem in problems:
    print("  ", problem)
sys.exit(1 if problems else 0)
```

## Style check
The repository has no STE checker. This rule script checks the AGENTS.md rules. It finds semicolons, contractions and Latin abbreviations. It finds "should", "may", "might", "would" and "could". It finds sentences of more than 25 words. It skips code spans and quoted source text.

```python
"""Rule check for the AGENTS.md documentation style. Not the Hermes ste_check."""

import re, sys

MODALS = re.compile(r"\b(should|may|might|would|could)\b", re.I)
CONTR = re.compile(r"\b\w+(n't|'re|'ve|'ll|'m|'d)\b", re.I)
LATIN = re.compile(r"\b(e\.g\.|i\.e\.|etc\.|vs\.?|cf\.|via)\b", re.I)
for path in sys.argv[1:]:
    errors = review = 0
    in_code = False
    for n, raw in enumerate(open(path, encoding="utf-8"), 1):
        if raw.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        line = re.sub(r"`[^`]*`", "CODE", raw)  # code spans
        quoted = re.sub(r"\"[^\"]*\"", "Q", line)  # quoted source text
        parts = quoted.split(" | ") if quoted.lstrip().startswith("|") else [quoted]
        for part in parts:
            for issue, rx in (
                ("semicolon", re.compile(";")),
                ("modal", MODALS),
                ("contraction", CONTR),
                ("latin", LATIN),
            ):
                for m in rx.finditer(part):
                    errors += 1
                    print(f"{path}:{n}: {issue}: {m.group(0)!r}")
            for sentence in re.split(r"(?<=[.?!])\s+", part):
                words = re.findall(r"[\w/().,'-]+", sentence)
                if len(words) > 25:
                    review += 1
                    print(
                        f"{path}:{n}: long sentence ({len(words)} words): {sentence.strip()[:90]}"
                    )
    print(f"== {path}: {errors} errors, {review} long sentences")
```

## Adversarial cases
Each case changed a copy of the catalogue in `/tmp` and ran the catalogue check on the copy.
- A state cell changed from "Not run" to "Pass": the check reports `state AT-01.1: Pass`.
- A cited pytest name lost its last letter: the check reports the three rows that cite it.
- A row removed from the gap table: the check reports that the gap table and the gap cases differ.
- A duplicated case ID: the check reports the duplicate and the broken numbering.
- A changed word in a cited Vitest title: the check reports the missing title.
- Round 2: the check with `COMMIT = "6d66c84"` (before packets 028, 043, 044, 045 and 047) reports 85 references that are not at that commit.
- Round 2: the rows of AT-13 removed: the check reports `missing parents ['AT-13']`.
- Round 2: a deferred row with "Test plan 017" as its source: the check reports a deferred row without a deciding source.
- Round 2: a coverage row with the old count of AT-01: the check reports the coverage row.
- Round 3: the coverage row of AT-13 deleted: the check reports `coverage tables miss ['AT-13']`.
- Round 3: the count of packet 032 changed to 12: the check reports the packet table of 032.
- Round 3: AT-66.4 removed from the packet 032 list: the check reports the packet table of 032.
- Round 3: the packet 030 count of table 9.3 changed to 14: the check reports the evidence table.
- Round 3: the evidence total changed to 430: the check reports the total.
- Round 3: the check with `COMMIT = "6d66c84"` now reports 112 references that are not at that commit.
- Round 4: the packet 049 row removed: the check reports the packet table rows.
- Round 4: the AT-13 coverage range ends at `AT-28.4`: the check reports a coverage row that names another parent.
- Round 4: the AT-13 coverage row twice: the check reports a parent in more than one coverage row.
- Round 4: a packet 032 range from `AT-64.1` to `AT-66.10`: the check reports the packet table of 032.

## Evidence review by hand
The catalogue check proves that a cited test exists. It does not prove that the test covers the case. These cases were read in the test code:
- `test_membership_removal_closes` measures the closure time, so it is the evidence of AT-88.4.
- `test_viewer_reads_counts` checks the counts, the absence of `T-` IDs and the absent restricted project (AT-41.1, AT-41.2, AT-41.6).
- `test_project_defaults_and_display_numbers` checks that project display numbers increase and are unique (AT-98.11, AT-98.13).
- `BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" covers the reload notice of AT-96.8.
- `test_same_404` reads a restricted-project task, so the viewer read of a readable-project task stays a gap (AT-38.7, AT-41.4).

## Commands
- `python3 -I <catalogue check>`: 45 parents, 442 cases, 0 problems.
- `python3 -I <style check> <each new Markdown file>`: 0 errors and 0 long sentences in each file.
- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make precommit`
- `GITHUB_EVENT_PATH=<event with the PR draft as body> uv run --no-sync python .github/scripts/validate_pr.py`

## Not covered
- The catalogue check cannot judge whether an outcome is truly one outcome. The review did that by hand.
- No test runs. The acceptance run of Increment 2 reruns every cited test on the acceptance commit.
- `make test` and `make security` are not in the Definition of Done of this docs packet. No code changes.

## Round 2 (Codex review of `8d9898e`)
Hermes judged each finding valid. The catalogue changes:
- Finding 1: AT-106.7 to AT-106.9 now expect what `test_at106_grant_removal` asserts. The move commits in both orders, and the grantee loses read access. Q6 and open item 4 record the conflict with AT-106 in 03.
- Finding 2: the AT-130 sample row left the deferred table. Section 10.1 lists the samples as pending Q3. The three AT-95 rows of Q4 moved there by the same rule. The 03 rows of section 10 now cite TEST-01 and the Increment row.
- Finding 3: AT-65.7 and AT-65.8 repeat the task detail case with a long outage and with many changes (packet 030).
- Finding 4: AT-107.7 drives `view.refetch` (packet 029).
- Finding 5: AT-108.1 is tab one only. AT-108.14 and AT-108.16 cover tab two at its focus. AT-108.15 covers tab two before its session check (packet 029).
- Finding 6: 33 cases split into two, each with the next free ID. 12 outcomes changed to one result without a split. Section "Outcome review" lists them.
- Finding 7: AT-136 has one case for each KX-07 state of the task-detail Save and of a board move. Each KX-09 state also has its own case. AT-136.1 now expects a record with evidence for each C item. The P manual cases expect a passing result.
- Finding 8: the catalogue check reads the cited files at `dfc61a1` and compares the parents with the expected sets. It also checks the coverage rows and the sources of the deferred rows.
- Finding 9: the setup code `MAN` is now `MANUAL`.

### Outcome review
Split cases (33). The first case keeps its ID. The second case takes the next free ID.

| Case | New case |
|---|---|
| AT-01.4 | AT-01.6 |
| AT-07.4 | AT-07.6 |
| AT-07.5 | AT-07.7 |
| AT-15.3 | AT-15.6 |
| AT-18.1 | AT-18.5 |
| AT-24.6 | AT-24.7 |
| AT-28.2 | AT-28.7 |
| AT-28.4 | AT-28.8 |
| AT-28.5 | AT-28.9 |
| AT-28.6 | AT-28.10 |
| AT-31.3 | AT-31.8 |
| AT-37.2 | AT-37.8 |
| AT-37.3 | AT-37.9 |
| AT-41.6 | AT-41.7 |
| AT-64.6 | AT-64.9 |
| AT-64.8 | AT-64.10 |
| AT-92.1 | AT-92.9 |
| AT-92.2 | AT-92.10 |
| AT-92.3 | AT-92.11 |
| AT-92.6 | AT-92.12 |
| AT-96.4 | AT-96.11 |
| AT-96.7 | AT-96.12 |
| AT-97.5 | AT-97.12 |
| AT-98.2 | AT-98.12 |
| AT-98.11 | AT-98.13 |
| AT-106.1 | AT-106.10 |
| AT-106.4 | AT-106.11 |
| AT-107.1 | AT-107.6 |
| AT-108.8 | AT-108.13 |
| AT-108.14 | AT-108.16 |
| AT-137.1 | AT-137.10 |
| AT-137.4 | AT-137.11 |
| AT-137.5 | AT-137.12 |
- One result without a split: AT-05.4, AT-31.4, AT-31.7, AT-62.6, AT-65.1, AT-65.2, AT-66.3, AT-66.4, AT-97.11, AT-139.5, AT-139.6 and AT-136.2. The second part was a mechanism or a restatement of the first.
- Each split case keeps the evidence of its sibling. The review read each cited test and found an assertion for the new outcome.
- Kept as one outcome, because each is one result that fails as a whole:
  - one state with several attributes, or a fixed set or order (AT-06.1, AT-97.1, AT-139.1)
  - one absence check over a set (AT-92.12, AT-100.3, AT-107.2, AT-108.5, AT-137.9)
  - one result with a reason clause (AT-18.2, AT-106.7).

## Round 3 (Codex review of `de511dd`)
Hermes judged all 14 findings valid. Rule of this round: 06, 03 and 07 decide each expected outcome. A test that asserts something else is a gap, with "Partial:" or "Contradicting:".
- Finding 1: section 1 says that a parent passes only when every child case passes, also in later increments (example AT-06).
- Finding 2: AT-95.12 to AT-95.14 and AT-130.11 to AT-130.13 are the six parts that wait for Q4 and Q3. Each is a gap pending a decision.
- Finding 3: AT-106.7 and AT-106.12 keep the rejection of 03 AT-106. `test_at106_grant_removal` contradicts them. They are gaps pending Q6.
- Finding 4: AT-108 has strict before-render cases for sign-out, account switch and session expiry (packet 029). Tab two also has cases for its return state and shared storage.
- Finding 5: AT-102 has a closure case for each revocation point. AT-102.1 and AT-102.4 are gaps with partial evidence. AT-102.7 cites `test_stalled_examination_closes_within_deadline`.
- Finding 6: AT-22 is a new access parent with five cases. Q1 records that the review record does not name it.
- Finding 7: AT-05.5 to AT-05.7 cite the assignee picker and the notes before save in `web/src/TaskFormAssignees.test.tsx`.
- Finding 8: AT-130.1 applies one 95th percentile to the whole mixed sample. The other AT-130 cases check the sample and the measurement rules.
- Finding 9: AT-136.1 expects a verdict and evidence for each item. Drag, Move to, reorder and task-detail Save each have pending, saved, denied and conflict cases. A pending case fails when no visible pending indicator shows.
- Finding 10: AT-62 has the other-card drag case, a drop result for each revision setup, and AT-62.11 split into two.
- Finding 11: AT-41.8 cites `test_invisible_project_same_as_missing`. AT-92.13 cites the restricted-project case of `test_denial_is_not_found`.
- Finding 12: AT-28.3 is a gap with partial evidence. AT-31.4 cites the packet 033 record, with partial web evidence.
- Finding 13: AT-15.4 cites `test_at106_grant_removal`, which reads the task after the final route goes.
- Finding 14: the check compares the coverage, packet and evidence tables with the case rows. Six new mutation runs each report the fault.

### Generalising checks
- A, evidence match: four parallel read-only reviews read every cited test (258 pytest and 72 title references). 38 existing cases changed. 22 became gaps with partial evidence, 13 got a better test or a corrected setup, and 3 packet cases got a partial note.
- A also changed setups only: 12 cases now use the setup code IDENTITY, because their tests use the identity fixture.
- B, parent completeness: each review walked each C sentence and each Increment 2 part of its parents. Round 3 adds 103 cases in total, including AT-22 and the cases of findings 2 to 11.
- B added parts with no earlier case in these parents:
  - AT-05, AT-07, AT-15, AT-16, AT-18, AT-24, AT-28, AT-31, AT-37 and AT-38
  - AT-39, AT-41, AT-62, AT-63, AT-65, AT-66, AT-88, AT-89, AT-90 and AT-96
  - AT-97, AT-98, AT-102, AT-107, AT-108, AT-130, AT-133, AT-136, AT-137 and AT-139.

## Round 4 (final, Codex review of `a954475`, PM-110 B)
The Codex review of the catalogue completeness is best-effort. The Increment 2 acceptance run is the real control. Findings of the same kind after round 4 become catalogue open items.
- Findings 1 and 2: AT-07.2 and AT-05.4 match the setups of packet 049, AC2 and AC1. AT-05.4 expects success for each assignee.
- Finding 3: AT-108.35 to AT-108.40 check the purge of cached pages and stored query data before render. All six are gaps.
- Finding 4: AT-108.31 is split. AT-108.34 checks the empty storage.
- Finding 5: AT-64.11 to AT-64.13 cover the late commit of DEC-45 condition 1.
- Finding 6: AT-62.6 cites `test_create_and_move_frames`.
- Finding 7: AT-111.8 is the P audit of the downgrade, pending Q5.
- Finding 8: four new mutation runs, listed under "Adversarial cases".
- Findings 9 and 10: section 2.2 and the mixed-evidence list are fixed.
- New issues that round 4 found are open items 14 to 16 of the catalogue, not fixes.
