# Test Plan: i2-acceptance-run

Path: `docs/test-plans/060-i2-acceptance-run.md`

## What changed
- New run record `docs/reviews/increment-2-catalogue-run.md`: the state of each of the 442 catalogue cases on `9f15750`.
- New manual session script `docs/reviews/increment-2-manual-sessions.md` for David.
- `docs/reviews/increment-2-acceptance.md`: updated to `9f15750`, with a new section 8.
- `docs/acceptance/increment-2-catalogue.md`: the header status line only.
- New spec, this test plan, the PR draft, a `CHANGELOG.md` entry and `log/changelog-2026-12-17.md`.
- No change to code, tests, `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs or `.github/`.

## Acceptance tests (06)
This packet runs the Increment 2 acceptance tests through their atomic child cases (TEST-01). It changes no test. The run record maps each case to its parent:
- 06 parents: AT-01, AT-05, AT-06, AT-07, AT-13, AT-28, AT-31, AT-37, AT-62 to AT-66, AT-95 to AT-98, AT-130, AT-133, AT-136, AT-137 and AT-139.
- 03 parents: AT-15, AT-16, AT-17, AT-18, AT-22, AT-24, AT-38, AT-39, AT-41, AT-83, AT-86, AT-88 to AT-90, AT-92, AT-100, AT-102 and AT-105 to AT-111.

## Runs on the acceptance commit
| Run | Command | Log |
|---|---|---|
| pytest, Vitest, web build and the no-eval check | `UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make test` | `/dev/shm/p60/make-test.log` |
| Playwright smoke test | `PM_E2E_HTTPS_PORT=28460 make e2e-dev`, then `make e2e-clean` | `/dev/shm/p60/e2e-dev.log` |
| AT-130 measurement | `make measure-at130` | `/dev/shm/p60/measure-at130.log` |
| Test inventories | `pytest --collect-only -q`, `vitest list --json`, `playwright test --list` | `/dev/shm/p60/pytest-collect.txt`, `vitest-list.json`, `pw-list.txt` |

The logs are on the host only. The run record gives the counts.

## Acceptance criteria coverage
| AC | Check |
|---|---|
| AC1 | The run record, section 2, names `9f15750` and each run with its counts. It gives the `E2E` and CI run IDs |
| AC2 | The run record check: 45 parent tables, 442 case rows, one state of five in each row, counts that add up to 442 |
| AC3 | The run record check: each citation of a Pass row exists in the test inventories of `9f15750`. No cited test failed in `make test` or `make e2e-dev`. Each Playwright Pass row names run 50048800750 |
| AC4 | The run record check: no row cites "Packet 029", "Packet 030", "Packet 032", "Packet 033" or "Packet 049" as its evidence |
| AC5 | `git diff 9f15750 -- docs/acceptance/increment-2-catalogue.md` shows one changed line, the status line |
| AC6, AC7 | Review checklist: each row of section 7.2 has "Closed" with its packet and PR, or "Open". Section 8 holds the five named questions. Each item has facts, options and a recommendation |
| AC8 | Manual script checklist: nine cases, each with steps, expected outcomes and empty result fields. The session fields hold date, browser and device |
| AC9 | The run record, section 7, names packets 058 and 059 |
| AC10 | `git diff --stat 9f15750` lists only the packet files. The style check gives 0 errors on each new or changed Markdown file. The make targets and `validate_pr.py` pass |

## Run record check
Run from the repository root with `python3 -I`. It reads the run record and the test inventories in `/dev/shm/p60`.

```python
"""Check docs/reviews/increment-2-catalogue-run.md (packet 060). Run from the repo root."""

import collections
import json
import pathlib
import re

STATES = {"Pass", "Fail", "Manual pending", "Gap", "Deferred"}
text = pathlib.Path("docs/reviews/increment-2-catalogue-run.md").read_text(encoding="utf-8")
rows = [line for line in text.splitlines() if re.match(r"^\| AT-\d+\.\d+ \|", line)]
cells = [[c.strip() for c in row.strip().strip("|").split(" | ")] for row in rows]
problems = [row[0] for row in cells if len(row) != 4 or row[2] not in STATES]
ids = [row[0] for row in cells]
catalogue = pathlib.Path("docs/acceptance/increment-2-catalogue.md").read_text(encoding="utf-8")
expected = set(re.findall(r"^\| (AT-\d+\.\d+) \| [CP]", catalogue, flags=re.M))
stale = [row[0] for row in cells if re.search(r"\bPacket 0(29|30|32|33|49)\b", row[3])]
pytest_ids = {
    line.split("[")[0].strip()
    for line in open("/dev/shm/p60/pytest-collect.txt", encoding="utf-8")
    if "::" in line
}
missing = [
    f"{row[0]}: {path}::{name}"
    for row in cells
    if row[2] == "Pass"
    for path, name in re.findall(r"`(api/tests/[\w/]+\.py)::(\w+)`", row[3])
    if f"{path}::{name}" not in pytest_ids
]
no_run_id = [
    row[0]
    for row in cells
    if row[2] == "Pass" and "e2e/tests/" in row[3] and "50048800750" not in row[3]
]
print("parents", len(re.findall(r"^### AT-\d+ ", text, flags=re.M)))
print("rows", len(rows), "unique", len(set(ids)), "equal to catalogue", set(ids) == expected)
print("states", dict(collections.Counter(row[2] for row in cells)))
print("problems", problems, "stale", stale, "missing", missing, "no run id", no_run_id)
print("vitest titles", len(json.load(open("/dev/shm/p60/vitest-list.json", encoding="utf-8"))))
```

The Vitest and Playwright titles are checked by `/dev/shm/p60/tools/check_evidence.py` against `vitest list --json` and `playwright test --list` of the commit.

## Adversarial checks
- A cited test that changed after `dfc61a1`: a script compared the source of each cited test at `dfc61a1` and `9f15750`. A review read each of the changed tests against its cases.
- A Pass row whose test proves only a part: each mapped case was read against the test body. A weaker test gives a Gap.
- A row that hides a missing test behind a packet number: the check rejects "Packet 0nn" evidence.
- A Playwright case with no recorded run: the check rejects a Pass row without the run ID.

## Commands
- `UV_NO_SYNC=1 make lint`, `UV_NO_SYNC=1 make test`, `UV_NO_SYNC=1 make security`, `UV_NO_SYNC=1 make precommit`, with `PYTHONPATH=$PWD/api/src`.
- `make e2e-dev`, then `make e2e-clean`.
- The style check on each new or changed Markdown file, one file for each call.
- `python3 .github/scripts/validate_pr.py` on the PR draft.
