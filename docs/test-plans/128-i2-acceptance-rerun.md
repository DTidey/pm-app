# Test Plan: i2-acceptance-rerun

Path: `docs/test-plans/128-i2-acceptance-rerun.md`

## What changed
- `docs/reviews/increment-2-catalogue-run.md`: the rerun of the 9 open cases on `9a86c0d`, the new counts, the runs and the regression check.
- `docs/reviews/increment-2-acceptance.md`: new section 11, "Rerun on `9a86c0d`". Notes in sections 1, 3.3, 8.3 and 10 point to it.
- `docs/reviews/increment-2-manual-sessions.md`: the set-up and the control names for the screen reader rerun of M4 and M7 on the demo.
- New spec, this test plan, the PR draft, a changelog fragment and `log/128-i2-acceptance-rerun.md`.
- No change to code, tests, the catalogue, `docs/requirements/`, ADRs, DECs, other specs or `.github/`.

## Acceptance tests (06)
This packet changes no test. It reruns these Increment 2 child cases on `9a86c0d`:
- AT-136 (AT-136.2, AT-136.3, AT-136.9, AT-136.11, AT-136.20, AT-136.24)
- AT-137 (AT-137.12)
- AT-18 (AT-18.4, in 03-access-control)
- AT-31 (AT-31.7).

The regression check covers every other Increment 2 case through its cited tests.

| Case | Evidence on `9a86c0d` |
|---|---|
| AT-136.2, AT-136.20, AT-136.24 | `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits". `web/src/BoardPending.test.tsx` |
| AT-136.3 | `web/src/PendingFeedback.test.tsx` "AT-136.3: a failed Move to replaces the pending indicator with the failure state". `web/src/BoardPending.test.tsx` |
| AT-136.11 | `e2e/tests/feedback-timing.spec.ts`, four tests, in `make e2e-dev` |
| AT-18.4 | `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` and DEC-54.2 |
| AT-137.12 | DEC-54.1 |
| AT-31.7, AT-136.9 | Manual sessions M4 and M7. The automated checks of `e2e/tests/manual-m4-*.spec.ts`, `manual-m1-keyboard.spec.ts` and `manual-m2-pointer.spec.ts` |

## Runs on the rerun commit
| Run | Command | Log |
|---|---|---|
| Playwright smoke test | `UV_NO_SYNC=1 PYTHONPATH=api/src flock /dev/shm/pm-e2e.lock make e2e-dev` | `/dev/shm/p128/e2e-dev.log` |
| pytest, Vitest, web build and the no-eval check | `UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make test` | `/dev/shm/p128/test.log` |
| The two pytest cases alone | `uv run --no-sync pytest <AT-18.4 test> <AT-137.12 partial test>` | `/dev/shm/p128/pytest-cases.log` |
| Test inventories | `pytest --collect-only -q -o addopts=""`, `vitest list --json`, `playwright test --list` | `/dev/shm/p128/pytest-collect.txt`, `vitest-list.json`, `pw-list.txt` |
| GitHub runs | The public REST API, read-only: `actions/runs/51923294016` and `actions/runs/51923294090` | |

The logs in `/dev/shm/p128` are scratch files of the job. They are not kept. The run record gives the counts.

## Acceptance criteria coverage
| AC | Check |
|---|---|
| AC1 | The run record, section 2.1, names `9a86c0d` and each run with its counts. It gives `CI` run 51923294016 and `E2E` run 51923294090 with their result or "not read" |
| AC2 | Each of the 9 rows in section 9 starts with "Rerun on `9a86c0d`" and keeps "Before (`66f6ed9`):". The citation script reads one state of six in each row. AT-136.11 gives the samples against 100 ms |
| AC3 | The citation script counts the states of the 442 rows. It finds 428 Pass, 0 Fail, 2 Manual pending, 1 Gap, 4 Deferred and 7 Out of Increment 2. The totals and the parent counts of section 4 equal these counts |
| AC4 | The citation script finds each `path::test` and each `path` "title" citation in the inventories of `9a86c0d`. The logs of `make test` and `make e2e-dev` show no failed cited test |
| AC5 | Review checklist: section 11 gives the counts, the 9 cases, the regression check and the GitHub runs. Section 10.6 lists what still blocks the rule, the options and a recommendation. The record decides nothing |
| AC6 | Control check: each control that M4 names is in `web/src/` on `9a86c0d`. The script names `https://pm-demo.tidey.com` |
| AC7 | `git diff --stat 9a86c0d` lists only the packet files. `git diff 9a86c0d -- docs/acceptance/` is empty. The style check of the added lines, the make targets and `validate_pr.py` |

## Scripts
The scripts are scratch files of the job in `/dev/shm/p128/scripts`. They are not kept.
- `cites.py <run record> <pytest list> <vitest list> <playwright list>`: reads each case row of section 9, counts the states and checks each citation against the inventories. A parametrised title matches with `%s`, `%i` and `$name` as wildcards.
- `rows.py <json>`: rewrites the named rows. It stops when a row is missing or its old state differs.

## Adversarial cases
1. A `test.fails` mark that a packet removed: the case changes to Pass only when the unchanged test passes. The script checks the title, and the Vitest log shows no expected failure.
2. A measurement that passes but covers fewer browsers than UX-01 names: AT-136.11 stays Gap with "Partial:", not Pass.
3. A deferral by a DEC: AT-137.12 is Deferred, and the four DEC-37.2 fields are in the row. It does not count as Pass.
4. A Playwright title that changed with the removal of a `test.fixme`: the record cites the title of the inventory on `9a86c0d`.
5. The AT-130 run on an older commit: the record checks the paint path files between `c9395f6` and `9a86c0d`. It does not reuse the argument of `66f6ed9`.

## Edge cases
- A cited test that fails under host load: it runs alone once, and the record gives both results.
- A manual case: the automated checks pass, but the case stays Manual pending (DEC-50.8).

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make lint
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make test
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make security
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src make changelog-check
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src flock /dev/shm/pm-e2e.lock make e2e-dev
```
