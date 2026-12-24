# Test Plan: i2-acceptance-rerun

Path: `docs/test-plans/098-i2-acceptance-rerun.md`

## What changed
- `docs/reviews/increment-2-catalogue-run.md`: the state of each of the 442 catalogue cases on `66f6ed9`, with the `9f15750` counts as a "before" column.
- `docs/reviews/increment-2-acceptance.md`: updated to `66f6ed9`, with section 8.3 (current items) and section 10 (decision for David).
- `docs/reviews/live-acceptance-measurement.md`: new section 20, the two quiet-host AT-130 runs of DEC-50.18.
- New spec, this test plan, the PR draft, a changelog fragment and `log/098-i2-acceptance-rerun.md`.
- No change to code, tests, the catalogue, `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs or `.github/`.

## Acceptance tests (06)
This packet runs the Increment 2 acceptance tests through their atomic child cases (TEST-01). It changes no test. The run record maps each case to its parent:
- 06 parents: AT-01, AT-05, AT-06, AT-07, AT-13, AT-28, AT-31, AT-37, AT-62 to AT-66, AT-95 to AT-98, AT-130, AT-133, AT-136, AT-137 and AT-139.
- 03 parents: AT-15, AT-16, AT-17, AT-18, AT-22, AT-24, AT-38, AT-39, AT-41, AT-83, AT-86, AT-88 to AT-90, AT-92, AT-100, AT-102 and AT-105 to AT-111.

## Runs on the acceptance commit
| Run | Command | Log |
|---|---|---|
| pytest, Vitest, web build and the no-eval check | `UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make test` | `/dev/shm/p98/test.log` |
| Playwright smoke test | `flock /dev/shm/pm-e2e.lock make e2e-dev` | `/dev/shm/p98/e2e.log` |
| Test inventories | `pytest --collect-only`, `vitest list --json`, `playwright test --list` | `/dev/shm/p98/pytest-collect.txt`, `vitest-list.json`, `pw-list.txt` |
| AT-130 measurement | Not run by this packet. The result files of Hermes, `e2e/test-results/2570a4ac191e/` and `bf4f2c972f90/` in the checkout of David | |

The logs in `/dev/shm/p98` were scratch files of the job. They are not kept. The run record gives the counts.

## Acceptance criteria coverage
| AC | Check |
|---|---|
| AC1 | The run record, section 2, names `66f6ed9` and each run with its counts. It gives the `E2E` and `CI` run IDs and "Not read" |
| AC2 | The evidence script: 442 case rows, one state of six in each row, no duplicate. The totals in section 4 equal the script counts. The "before" column equals the counts of the packet 060 record |
| AC3 | The evidence script: each pytest, Vitest and Playwright citation exists in the inventories of `66f6ed9`. No cited test failed in `make test` or `make e2e-dev`. The changed-test script lists the cited tests whose body changed since `9f15750`, and the record explains each one |
| AC4 | `git diff 66f6ed9 -- docs/acceptance/increment-2-catalogue.md` is empty |
| AC5, AC6 | Review checklist: section 1.3 lists every merge of `git log --merges 9f15750..66f6ed9`. Each row of sections 4.1, 4.2 and 7.2 names its closing packet and PR, or "Open". Each open item of section 8.3 has facts, options and a recommendation |
| AC7 | AT-130 checklist: the numbers of section 20 equal the two result files. `git diff --stat c9395f6 66f6ed9` lists only packet 097 files, and none under `web/src/`, `e2e/` or `api/src/pm/live/` |
| AC8 | Section 10 lists the 9 cases that are not Pass and not Deferred, the options A to C and one recommendation. It names DEC-37.16 and DEC-47.13 |
| AC9 | `git diff --stat 66f6ed9` lists only the packet files. The style checks of the added Markdown lines look for long sentences, semicolons, contractions, modals of possibility, Latin abbreviations and the perfect tense. They find none in prose. The make targets and `validate_pr.py` pass |

## Scripts
The scripts below were scratch files of the job in `/dev/shm/p98`. They are not kept. The run record, section 2, gives the method to repeat the checks of AC2 and AC3.

- `/dev/shm/p98/tools/check_evidence.py <run record> /dev/shm/p98`: parses each case row, counts the states and checks each citation against the inventories. A Pass row needs a test citation, a manual session or the AT-130 run.
- `/dev/shm/p98/tools/changed_tests.py <packet 060 run record> 9f15750 66f6ed9`: compares the body of each cited test on both commits.
- `/dev/shm/p98/tools/update_rows.py`: applies the new states. It stops when a named case is missing.

## Adversarial cases
1. A test that a later packet renamed: the evidence script finds the old title missing (AT-63.4). The record cites the new title.
2. A cited test whose body now asserts another rule: the changed-test script finds it (AT-18.4). The record gives a Gap, not a Pass.
3. A `test.fails` case passes in Vitest, but it records missing behaviour. The record gives Fail for AT-136.2, AT-136.20, AT-136.24 and AT-136.3, not Pass.
4. A parametrised Playwright title with `${order.name}` is not in the inventory. The record cites the two expanded titles (AT-108.9).
5. The AT-130 run is on another commit. The record gives the diff and the reason why the paint path is the same.

## Edge cases
- A case that a decision moves out of Increment 2 stays in its table with "Out of Increment 2". It does not count in the 435 Increment 2 cases.
- A manual case cites the session of DEC-50.8 and the automated checks of packet 063, but the automated checks alone do not make it Pass.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make lint
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make test
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make security
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```

The evidence check of AC2 and AC3 has no kept command. Follow the method of the run record, section 2.
