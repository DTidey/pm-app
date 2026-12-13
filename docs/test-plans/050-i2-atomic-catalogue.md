# Test Plan: i2-atomic-catalogue

Path: `docs/test-plans/050-i2-atomic-catalogue.md`

## What changed
- New file `docs/acceptance/increment-2-catalogue.md`: the atomic child cases of Increment 2 (TEST-01, DEC-47.10).
- 44 parents and 282 child cases. Every case has the state Not run.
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
| AC1 | The catalogue check lists 22 parents of the 06 index, each with at least one case. The parent table 9.1 has 22 rows | 22 parents, 160 cases |
| AC2 | The catalogue check lists the 22 access parents. Section 2.1 states the rule, and table 9.2 gives the source of each parent | 22 parents, 122 cases |
| AC3 | The catalogue check: each case row has eight cells and a basis that starts with C or P. The `AT-nn.k` IDs have no gap in the numbering | 282 rows, 0 problems |
| AC4 | The catalogue check: the state cell of each row is "Not run". Review: each outcome cell holds one outcome | 0 problems |
| AC5 | Review of section 10 against the 06 index notes, DEC-45.15, DEC-47.2, DEC-47.4, DEC-47.5 and DEC-47.7 | 46 rows |
| AC6 | The catalogue check: the IDs of the gap table (section 11) equal the cases whose evidence is "Gap" | 13 gaps, equal |
| AC7 | The catalogue check counts the cases for each packet. Section 12 and table 9.3 give the same counts | 029: 25, 030: 9, 032: 9, 033: 13, 049: 7 |
| AC8 | The catalogue check finds each cited pytest function (`def` or `async def`) and each cited Vitest or Playwright title in its file | 187 pytest and 34 title references, 0 missing |
| AC9 | `git diff --stat main` lists only the packet files. Section 14 holds five questions | Only packet files |
| AC10 | The style check, `make lint`, `make precommit` and `validate_pr.py` | Refer to "Commands" |

## Catalogue check
Run from the repository root with `python3 -I`. The script reads the catalogue (or the file in its first argument) and prints the counts.

```python
"""Check docs/acceptance/increment-2-catalogue.md (packet 050). Run from the repo root."""

import collections, pathlib, re, sys

text = pathlib.Path(
    sys.argv[1] if len(sys.argv) > 1 else "docs/acceptance/increment-2-catalogue.md"
).read_text(encoding="utf-8")
rows = [
    l
    for l in text.split("## 9. Coverage tables")[0].splitlines()
    if re.match(r"^\| AT-\d+\.\d+ \|", l)
]
problems, per_parent, kinds, by_packet, gaps = (
    [],
    collections.OrderedDict(),
    collections.Counter(),
    collections.defaultdict(list),
    [],
)
seen = set()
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
    for path, name in re.findall(r"`((?:api|tests)/[\w/]+\.py)::(\w+)`", evidence):
        f = pathlib.Path(path)
        if not f.exists() or not re.search(rf"^(async )?def {name}\(", f.read_text(), re.M):
            problems.append(f"missing pytest {path}::{name} ({cid})")
    for path, title in re.findall(r"`((?:web|e2e)/[\w/.-]+\.tsx?)` \"([^\"]+)\"", evidence):
        f = pathlib.Path(path)
        if not f.exists() or title not in f.read_text():
            problems.append(f'missing title {path} "{title}" ({cid})')
gap_table = re.findall(r"^\| (AT-\d+\.\d+) \|", text.split("## 11.")[1].split("## 12.")[0], re.M)
if sorted(gap_table) != sorted(gaps):
    problems.append(f"gap table {sorted(gap_table)} != {sorted(gaps)}")
for parent, ks in per_parent.items():
    if ks != list(range(1, len(ks) + 1)):
        problems.append(f"numbering {parent}: {ks}")
print("parents", len(per_parent), "cases", len(rows))
for parent, ks in per_parent.items():
    print(f"  {parent}: {len(ks)}")
print("kinds", dict(kinds))
for p, ids in sorted(by_packet.items()):
    print("packet", p, len(ids), ids)
print("gaps", len(gaps), gaps)
print("problems", len(problems))
[print("  ", p) for p in problems]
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

## Evidence review by hand
The catalogue check proves that a cited test exists. It does not prove that the test covers the case. These cases were read in the test code:
- `test_membership_removal_closes` measures the closure time, so it is the evidence of AT-88.4.
- `test_viewer_reads_counts` checks the counts, the absence of `T-` IDs and the absent restricted project (AT-41.1, AT-41.2, AT-41.6).
- `test_project_defaults_and_display_numbers` checks that project display numbers increase and are unique (AT-98.11).
- `BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" covers the reload notice of AT-96.8.
- `test_same_404` reads a restricted-project task, so the viewer read of a readable-project task stays a gap (AT-38.7, AT-41.4).

## Commands
- `python3 -I <catalogue check>`: 44 parents, 282 cases, 0 problems.
- `python3 -I <style check> <each new Markdown file>`: 0 errors and 0 long sentences in each file.
- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make precommit`
- `GITHUB_EVENT_PATH=<event with the PR draft as body> uv run --no-sync python .github/scripts/validate_pr.py`

## Not covered
- The catalogue check cannot judge whether an outcome is truly one outcome. The review did that by hand.
- No test runs. The acceptance run of Increment 2 reruns every cited test on the acceptance commit.
- `make test` and `make security` are not in the Definition of Done of this docs packet. No code changes.
