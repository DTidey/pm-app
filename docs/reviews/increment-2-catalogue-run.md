# Increment 2 catalogue run on the acceptance commit

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-catalogue-run.md` |
| **Packet** | 098 (`docs/specs/098-i2-acceptance-rerun.md`). First run: packet 060. Rerun of the changed cases: packet 128 (`docs/specs/128-i2-acceptance-rerun.md`) |
| **Date** | 2026-12-24 (first run 2026-12-17). Rerun 2026-12-26 |
| **Acceptance commit** | `66f6ed9` (merge of PR #160, packet 097). First run: `9f15750`. Rerun: `9a86c0d` (merge of PR #188, packet 122) |
| **Catalogue** | `docs/acceptance/increment-2-catalogue.md` (packet 050, evidence at `dfc61a1`) |
| **Status** | Evidence for the approver. This record decides nothing |
| **Approver** | David Tidey (DEC-37.1) |

## 1. Purpose and scope

This record holds the run of the atomic Increment 2 catalogue on one acceptance commit (TEST-01, DEC-47.10).

- Each of the 442 child cases of the catalogue has one state in this record.
- The case texts stay in the catalogue. This record repeats the expected outcome of each case only to make the tables readable.
- `docs/reviews/increment-2-acceptance.md` uses these results for the parent tests, the gates and the items for the approver.
- This record decides nothing. It changes no requirement, marker, decision or test.
- Packet 098 reruns the catalogue on `66f6ed9`. Every row of "Work before Increment 2 acceptance (DEC-50.21)" in 07-decision-register merged or ran. Section 4 keeps the counts of the first run on `9f15750` as a "before" column.
- Packet 128 reruns the 9 cases that were not Pass and not Deferred on `66f6ed9`. It uses the new acceptance commit `9a86c0d` (review record, section 10.5, step 4). It also checks that every other cited test still passes. Section 2.1 gives the runs.
- Each changed row of section 9 starts with "Rerun on `9a86c0d`". It keeps its `66f6ed9` text after "Before (`66f6ed9`):".
- The state column and the counts give the run on `9a86c0d`. The "Answer (2026-12-26, DEC-57.n)" lines give the current state. (added 2026-12-26, DEC-57)

## 2. Acceptance commit and runs

The worktree of packet 098 started from `66f6ed9`. Packet 098 changes no code and no test, so each run on the worktree is a run on `66f6ed9`. Every run used throwaway containers. No run connected to `pm_app_dev` or `pm_app_demo`.

| Run | Command or source | Result on `66f6ed9` | Result on `9f15750` (packet 060) |
|---|---|---|---|
| pytest | `UV_NO_SYNC=1 make test` | 5,058 passed, 0 failed, in 34.6 minutes | 3,826 passed, 0 failed |
| Vitest | `make test` | 1,360 passed and 4 expected failures in 63 files. The 4 expected failures are the `test.fails` cases of AT-136.2, AT-136.20, AT-136.24 and AT-136.3 | 956 passed in 41 files |
| Web build and the no-eval check | `make test` | The production build passed. "No eval or Function constructor in dist." | Passed |
| Playwright smoke test | `flock /dev/shm/pm-e2e.lock make e2e-dev` | 118 passed, 2 failed and 11 skipped of 131 tests in 41 files, in 13.0 minutes, at a load average of about 6 to 7. Two tests failed. The first failed test follows. `e2e/tests/manual-m2-pointer.spec.ts` "M2 (AT-31.2): the journey and Up, Down, Top and Bottom complete with single clicks and no drag". The notice "moved to the top" did not show in 20 s (27.6 s). The second failed test follows. `e2e/tests/manual-m5-denied.spec.ts` "M5 denied writes with a stubbed 403 (AT-136.1) › drag to another column: You cannot move this task. The board is reloaded.". No alert showed in 20 s (22.5 s). Both passed alone in a rerun at a load average of 4.5 (6.3 s and 3.0 s). The 11 skipped tests are the `test.fixme` cases of packet 063 (section 5.3). Cleanup complete | 46 passed in 14 files |
| Playwright smoke test, review round 2 | `flock /dev/shm/pm-e2e.lock make e2e-dev`, alone on the host | 120 passed, 0 failed and 11 skipped of 131 tests, in 12.2 minutes. Load average 3.49 at the start. The 11 skipped tests are the same `test.fixme` cases. Cleanup complete | |
| Playwright smoke test, review rounds 3 and 4 | The same command, alone on the host | Each run gave 120 passed, 0 failed and 11 skipped, at a load average of 6.68 and 7.23 at the start | |
| AT-130 measurement (DEC-50.18) | `make measure-at130` | Run `2570a4ac191e` on `c9395f6`, on a quiet host: Pass. p95 618.7 ms of 200 changes, 0 misses. Section 6 gives why it applies to `66f6ed9` | Run `f4ee35ef14fa`: Fail, p95 1,171.8 ms. Rerun `34d600c83bdb`: p95 862.2 ms |
| `E2E` workflow run 51535966591 | GitHub, on `66f6ed9` | Not read. The run environment of packet 098 denies `gh`. Hermes reports the result in the PR | Run 50048800750: success (DEC-50.16) |
| `CI` workflow run 51535966795 | GitHub, on `66f6ed9` | Not read. The run environment of packet 098 denies `gh`. Hermes reports the result in the PR | Run 50048800568: success (DEC-50.16) |

The test inventories of `66f6ed9` hold 5,058 pytest tests, 1,007 Vitest titles in 63 files and 131 Playwright tests in 41 files. A script checked that each test that this record cites is in these inventories. Every citation is present.

The check scripts were scratch files of the job in `/dev/shm/p98`. They are not kept. A reader can repeat each check with this method:

1. Inventories: run `pytest --collect-only -p no:cacheprovider` from the repository root. Run `npx vitest list --json=<file>` in `web/`. Run `npx playwright test --list` in `e2e/`, with any value in `PM_E2E_BASE_URL`.
2. Case rows: read each row of section 9 that starts with `| AT-nn.m |`. Take the third cell as the state. Count the states for each parent and in total, and compare them with section 4.
3. Citations: in the fourth cell, find each `` `path::test` `` reference and each `` `path` "title" `` reference. Look up the pytest name without its parameters. Look up a Vitest title as the whole name or as the part after the last " > ". Look up a Playwright title as the last part of a list line, or as the describe and test parts joined by " › ".
4. Pass rows: each Pass row needs a test citation, a manual session of DEC-50.8 or the AT-130 run.
5. Changed tests: for each cited test, compare its body on `9f15750` and on `66f6ed9` with `git show <sha>:<path>`. A pytest body is its function. A Vitest or Playwright body runs from its title to the next `test(` or `it(`. Helpers are not compared.

The logs of the runs are in `/dev/shm/p98` on the run host: `test.log`, `e2e.log`, `pytest-collect.txt`, `vitest-list.json` and `pw-list.txt`. These logs were scratch files of the job, and they are not kept.

### 2.1 Rerun on `9a86c0d` (packet 128, 2026-12-26)

The worktree of packet 128 started from `9a86c0d` (merge of PR #188). Packet 128 changes no code and no test, so each run on the worktree is a run on `9a86c0d`. Every run used throwaway containers. No run connected to `pm_app_dev` or `pm_app_demo`.

| Run | Command or source | Result on `9a86c0d` |
|---|---|---|
| Playwright smoke test | `flock /dev/shm/pm-e2e.lock make e2e-dev`, run first and without `make test` | 143 passed, 0 failed and 0 skipped of 143 tests in 47 files, in 13.6 minutes. Load average 2.45 near the start. The axe scans found 0 violations. Cleanup complete: no container, network, volume, image tag or folder of the run remained |
| pytest, Vitest, web build and the no-eval check | `UV_NO_SYNC=1 make test`, run after `make e2e-dev` | pytest 5,440 passed, 0 failed, in 26.3 minutes. Vitest 1,571 passed, 0 failed and no expected failure, in 80 files. The production build passed. "No eval or Function constructor in dist." |
| The AT-18.4 and AT-137.12 pytest tests alone | `uv run --no-sync pytest` with the two node IDs | 2 passed |
| `CI` workflow run 51923294016 | GitHub, on `9a86c0d` (push) | Success. Job `test` completed at 2026-12-26 09:07:49 UTC. Read with the public GitHub REST API on 2026-12-26 |
| `E2E` workflow run 51923294090 | GitHub, on `9a86c0d` (push) | Success. Job `e2e` completed at 2026-12-26 08:57:30 UTC. Read with the public GitHub REST API on 2026-12-26 |

The test inventories of `9a86c0d` hold 5,440 pytest tests, 1,175 Vitest titles in 80 files and 143 Playwright tests in 47 files. The method of section 2 found every citation of section 9 in these inventories: 296 pytest, 152 Vitest and 75 Playwright citations. No cited test is renamed or moved.

Regression check of the other Increment 2 cases:
- Every test that section 9 cites as Pass evidence is present on `9a86c0d`.
- `make e2e-dev` and `make test` report no failed test, so every cited test passed. The 11 former `test.fixme` checks of packet 063 ran and passed.
- So each case that is Pass, Deferred or Manual pending on `66f6ed9` keeps its state on `9a86c0d`.
- The manual results of DEC-50.8 ran on `8eb6ac7`. They count as recorded. Packet 128 did not repeat a manual session.
- The AT-130 cases cite the quiet-host run of DEC-50.18 on `c9395f6`. Section 6.5 gives the files of the paint path that changed after that commit.

The logs are in `/dev/shm/p128` on the run host: `e2e-dev.log`, `test.log`, `pytest-cases.log`, `pytest-collect.txt`, `vitest-list.json` and `pw-list.txt`. They are scratch files of the job, and they are not kept.

## 3. State values

| State | Meaning |
|---|---|
| Pass | Every test that the case cites passed in the runs of section 2. A Playwright case cites the local `make e2e-dev` run and `E2E` run 51535966591 (DEC-47.11). A manual case cites the session result of DEC-50.8 |
| Fail | A cited test or measurement fails on the acceptance commit. A `test.fails` mark that records missing behaviour counts as Fail |
| Manual pending | A manual session that David runs: `docs/reviews/increment-2-manual-sessions.md` |
| Gap | No evidence on main for the whole expected outcome. "Partial:" names a test that proves a part. "Changed rule:" names a test that now asserts another result |
| Deferred | A decision defers the evidence of the case with the four DEC-37.2 fields. The row cites the decision |
| Out of Increment 2 | A decision moves the case to a later increment or removes it. The case leaves the Increment 2 count. The row cites the decision |

Rules of this run:

- 06, 03 and 07 decide each expected outcome. A test that proves less gives a Gap, never a Pass.
- The rules of the first run stay. A case fails when one run on the acceptance commit fails.
- One exception applies to a case whose Pass rests on a manual session of DEC-50.8. An automated check of packet 063 can fail under host load and pass alone. Then the case keeps its Pass. The row gives both results. This applies to AT-31.2 and AT-136.1.
- DEC-50.18 names the quiet-host AT-130 run as the acceptance evidence of AT-130.1. So the AT-130 cases cite that run.
- "(updated)" after the evidence marks a case whose evidence differs from the catalogue.

## 4. Counts

### 4.1 Totals

| State | Cases on `9a86c0d` (rerun, packet 128) | Cases on `66f6ed9` | Cases on `9f15750` (before) |
|---|---|---|---|
| Pass | 428 | 423 | 321 |
| Fail | 0 | 4 | 1 |
| Manual pending | 2 | 2 | 9 |
| Gap | 1 | 3 | 111 |
| Deferred | 4 | 3 | 0 |
| **Increment 2 cases** | **435** | **435** | **442** |
| Out of Increment 2 | 7 | 7 | 0 |
| **Catalogue cases** | **442** | **442** | **442** |

The "before" column is the state of the first run on `9f15750`. It does not include the manual results of 2026-12-18 (DEC-50.8).

The rerun on `9a86c0d` changes 7 cases. Section 6.4 lists them. The other 428 cases keep their state.

### 4.2 Counts per parent, Increment 2 parts only

The counts cover the Increment 2 child cases of each parent. TEST-01 reports a parent as passed only when all its child cases pass. So the full parent verdict stays pending until the parts of later increments run.

| Parent | Pass | Fail | Manual pending | Gap | Deferred | Total | Out of Increment 2 | Before: Pass, Fail, Manual pending, Gap (`9f15750`) |
|---|---|---|---|---|---|---|---|---|
| AT-01 | 7 | 0 | 0 | 0 | 0 | 7 | 0 | 5, 0, 0, 2 |
| AT-05 | 8 | 0 | 0 | 0 | 0 | 8 | 0 | 8, 0, 0, 0 |
| AT-06 | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 3, 0, 0, 0 |
| AT-07 | 9 | 0 | 0 | 0 | 0 | 9 | 0 | 8, 0, 0, 1 |
| AT-13 | 4 | 0 | 0 | 0 | 0 | 4 | 0 | 4, 0, 0, 0 |
| AT-28 | 11 | 0 | 0 | 0 | 0 | 11 | 0 | 8, 0, 0, 3 |
| AT-31 | 8 | 0 | 1 | 0 | 0 | 9 | 0 | 5, 0, 4, 0 |
| AT-37 | 11 | 0 | 0 | 0 | 0 | 11 | 0 | 10, 0, 0, 1 |
| AT-62 | 20 | 0 | 0 | 0 | 0 | 20 | 0 | 14, 0, 0, 6 |
| AT-63 | 7 | 0 | 0 | 0 | 0 | 7 | 0 | 7, 0, 0, 0 |
| AT-64 | 13 | 0 | 0 | 0 | 0 | 13 | 0 | 11, 0, 0, 2 |
| AT-65 | 9 | 0 | 0 | 0 | 0 | 9 | 0 | 7, 0, 0, 2 |
| AT-66 | 7 | 0 | 0 | 0 | 0 | 7 | 0 | 6, 0, 0, 1 |
| AT-95 | 11 | 0 | 0 | 0 | 0 | 11 | 3 | 10, 0, 0, 4 |
| AT-96 | 13 | 0 | 0 | 0 | 0 | 13 | 0 | 10, 0, 0, 3 |
| AT-97 | 13 | 0 | 0 | 0 | 0 | 13 | 0 | 10, 0, 0, 3 |
| AT-98 | 15 | 0 | 0 | 0 | 0 | 15 | 0 | 12, 0, 0, 3 |
| AT-130 | 11 | 0 | 0 | 0 | 0 | 11 | 3 | 10, 1, 0, 3 |
| AT-133 | 6 | 0 | 0 | 0 | 0 | 6 | 0 | 3, 0, 0, 3 |
| AT-136 | 21 | 4 | 1 | 1 | 2 | 29 | 0 | 14, 0, 5, 10 |
| AT-137 | 12 | 0 | 0 | 1 | 0 | 13 | 0 | 11, 0, 0, 2 |
| AT-139 | 7 | 0 | 0 | 0 | 0 | 7 | 0 | 7, 0, 0, 0 |
| AT-15 | 7 | 0 | 0 | 0 | 0 | 7 | 0 | 5, 0, 0, 2 |
| AT-16 | 7 | 0 | 0 | 0 | 0 | 7 | 0 | 7, 0, 0, 0 |
| AT-17 | 5 | 0 | 0 | 0 | 0 | 5 | 0 | 5, 0, 0, 0 |
| AT-18 | 5 | 0 | 0 | 1 | 0 | 6 | 0 | 6, 0, 0, 0 |
| AT-22 | 5 | 0 | 0 | 0 | 0 | 5 | 0 | 1, 0, 0, 4 |
| AT-24 | 9 | 0 | 0 | 0 | 0 | 9 | 0 | 9, 0, 0, 0 |
| AT-38 | 11 | 0 | 0 | 0 | 0 | 11 | 0 | 9, 0, 0, 2 |
| AT-39 | 5 | 0 | 0 | 0 | 0 | 5 | 0 | 5, 0, 0, 0 |
| AT-41 | 11 | 0 | 0 | 0 | 0 | 11 | 0 | 10, 0, 0, 1 |
| AT-83 | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 3, 0, 0, 0 |
| AT-86 | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 3, 0, 0, 0 |
| AT-88 | 9 | 0 | 0 | 0 | 0 | 9 | 0 | 3, 0, 0, 6 |
| AT-89 | 8 | 0 | 0 | 0 | 0 | 8 | 0 | 5, 0, 0, 3 |
| AT-90 | 5 | 0 | 0 | 0 | 0 | 5 | 0 | 2, 0, 0, 3 |
| AT-92 | 13 | 0 | 0 | 0 | 0 | 13 | 0 | 11, 0, 0, 2 |
| AT-100 | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 2, 0, 0, 1 |
| AT-102 | 11 | 0 | 0 | 0 | 0 | 11 | 0 | 4, 0, 0, 7 |
| AT-105 | 4 | 0 | 0 | 0 | 0 | 4 | 0 | 4, 0, 0, 0 |
| AT-106 | 12 | 0 | 0 | 0 | 0 | 12 | 0 | 10, 0, 0, 2 |
| AT-107 | 9 | 0 | 0 | 0 | 0 | 9 | 0 | 2, 0, 0, 7 |
| AT-108 | 39 | 0 | 0 | 0 | 1 | 40 | 0 | 23, 0, 0, 17 |
| AT-110 | 6 | 0 | 0 | 0 | 0 | 6 | 0 | 5, 0, 0, 1 |
| AT-111 | 7 | 0 | 0 | 0 | 0 | 7 | 1 | 4, 0, 0, 4 |
| **Total** | **423** | **4** | **2** | **3** | **3** | **435** | **7** | **321, 1, 9, 111** |

The table above gives the counts on `66f6ed9`. The rerun on `9a86c0d` changes three parents. The other parents keep their counts:

| Parent | Pass | Fail | Manual pending | Gap | Deferred | Total | Changed cases |
|---|---|---|---|---|---|---|---|
| AT-136 | 25 | 0 | 1 | 1 | 2 | 29 | AT-136.2, AT-136.3, AT-136.20 and AT-136.24: Fail to Pass |
| AT-137 | 12 | 0 | 0 | 0 | 1 | 13 | AT-137.12: Gap to Deferred |
| AT-18 | 6 | 0 | 0 | 0 | 0 | 6 | AT-18.4: Gap to Pass |
| **Total, all parents, on `9a86c0d`** | **428** | **0** | **2** | **1** | **4** | **435** | |

## 5. Cases that are not Pass

### 5.1 Fail, Manual pending and Gap

The "State" column gives the state on `66f6ed9`. The last column gives the state of the rerun on `9a86c0d` (packet 128).

| Case | State | Reason | State on `9a86c0d` |
|---|---|---|---|
| AT-136.2 | Fail | The board shows no pending indicator while a Move to waits (KX-07). The `test.fails` case of packet 080 records it | Pass (packet 105) |
| AT-136.20 | Fail | The same, for a drag drop | Pass (packet 105) |
| AT-136.24 | Fail | The same, for a reorder | Pass (packet 105) |
| AT-136.3 | Fail | The board has no pending indicator for the failure state to replace. The task-detail part passes | Pass (packet 105) |
| AT-31.7 | Manual pending | Manual session M4 needs a screen reader. No screen reader was available (DEC-50.8). The `test.fixme` checks of spec 063, items 1 and 4, record known defects of steps 4 and 6 (section 5.3) | Manual pending. Packet 105 fixed items 1 and 4, and their checks pass. Answer (2026-12-26, DEC-57.1): Pass |
| AT-136.9 | Manual pending | The M4 repeat of manual session M7 needs a screen reader (DEC-50.8) | Manual pending. Answer (2026-12-26, DEC-57.1): Pass |
| AT-136.11 | Gap | No measurement of the optimistic feedback target. Three of the four board actions show no pending feedback to time. Packet 080 names it a deferral candidate | Gap. Partial: packet 105 measures Chromium only. The UX-01 target names all supported browsers. Answer (2026-12-26, DEC-57.2): Deferred, with the Chromium part measured |
| AT-137.12 | Gap | Main has no risk/issue record, so no test shows that search leaves one out. Risks and issues come in Increment 4. Packet 078 names it a deferral candidate | Deferred (DEC-54.1) |
| AT-18.4 | Gap | Changed rule. Packet 077 refuses every general update with a link change and a text change, with `422 link_with_detail_change`. The test proves the refusal, not the link check over the whole update | Pass (DEC-54.2) |

### 5.2 Deferred and Out of Increment 2

| Case | State | Decision |
|---|---|---|
| AT-108.33 | Deferred | DEC-50.10. Replacement gate: the first packet that stores shared data in the browser |
| AT-136.8 | Deferred | DEC-50.8 (M6). Replacement gate: a moderated session before the pilot, in Increment 7 |
| AT-136.29 | Deferred | DEC-50.8 (M9). The same replacement gate |
| AT-137.12 | Deferred (rerun on `9a86c0d`) | DEC-54.1. Replacement gate: the Increment 4 packet that adds risk/issue records. Increment 4 acceptance checks it |
| AT-130.11, AT-130.12, AT-130.13 | Out of Increment 2 | DEC-50.3. Team board and two-board samples in Increment 3, project page sample in Increment 4 |
| AT-95.12, AT-95.13, AT-95.14 | Out of Increment 2 | DEC-50.4. Comment and team-change parts in Increment 3, restore part in Increment 4 |
| AT-111.8 | Out of Increment 2 | DEC-50.5. The refused downgrade writes no audit row, so the case does not exist |

### 5.3 Known defects that `test.fixme` cases record

Packet 063 (PR #117) automates the manual sessions. It found defects that the manual run of 2026-12-18 did not report. Spec 063, "Questions for David", items 1 to 5, gives them. No DEC answers them. Each check stays `test.fixme`, so `make e2e-dev` skips it:

| Spec 063 item | Defect | Skipped checks | Cases that the manual step names |
|---|---|---|---|
| 1 | A keyboard reorder loses the focus, because the board sets `disabled` on the focused button during its own write | `manual-m4-reorder-focus.spec.ts`, 2 tests | AT-31.4 step 9, AT-31.7 step 4 |
| 3 | The focus goes to the page after "Create project", "Create", a "Move to" to another column, "Save", "Edit", the pending create and "Clear filters" | `manual-m1-focus.spec.ts`, 6 tests. `manual-m3-focus.spec.ts`, 1 test | AT-31.1 steps 1 to 4, AT-31.4 steps 3 and 4 |
| 4 | A second change of the same user is not announced again | `manual-m4-announce.spec.ts`, 1 test | AT-31.7 step 6 |
| 5 | The editor form shows no current title after a Save conflict | `manual-m5-conflict-values.spec.ts`, 1 test | AT-136.1 (M5 conflicts) |

Spec 063, item 2 (the outline of a native date field), has no skipped test.

The case outcomes stay as recorded. AT-31.1 asks that the journey completes without a pointer, and AT-31.4 that each control works. The main automated checks of M1 and M3 pass, and DEC-50.8 records the manual passes. The defects are against steps of the manual script. `docs/reviews/increment-2-acceptance.md`, section 8.3, item 7, gives the item.

Rerun on `9a86c0d` (2026-12-26, packet 128): packet 105 (PR #170) fixed spec 063, items 1, 3, 4 and 5. It added the CSS rule of item 2. It removed the 11 `test.fixme` marks, with no change of their checks. `make e2e-dev` on `9a86c0d` runs the 11 checks and skips no test. Section 2.1 gives the result. Packet 105 also adds `e2e/tests/manual-m1-date-outline.spec.ts` for item 2.

## 6. Changes since the run on `9f15750`

### 6.1 Cases that changed state

| Source | From | To | Cases |
|---|---|---|---|
| Packet 078 (PR #127), DEC-50.7 and DEC-50.6 | Gap | Pass | 38 cases: AT-01.3, AT-01.7, AT-07.6, AT-15.3, AT-15.6, AT-22.2 to AT-22.5, AT-28.1, AT-28.3, AT-28.7, AT-37.4, AT-38.7, AT-38.11, AT-41.4, AT-92.8, AT-92.12, AT-95.2, AT-96.1, AT-96.5, AT-96.11, AT-97.1, AT-97.2, AT-97.11, AT-98.5, AT-98.11, AT-98.13, AT-106.7, AT-106.12, AT-110.5, AT-111.2, AT-111.6, AT-111.7, AT-133.2, AT-133.4, AT-133.6 and AT-137.9 |
| Packet 080 (PR #129), DEC-50.7 | Gap | Pass | 47 cases: AT-62.2, AT-62.4, AT-62.10, AT-62.13, AT-62.17, AT-62.18, AT-65.6, AT-65.9, AT-66.2, AT-88.2 to AT-88.5, AT-88.8, AT-88.9, AT-89.2, AT-89.6, AT-89.8, AT-90.3 to AT-90.5, AT-100.2, AT-102.1, AT-102.4, AT-102.7 to AT-102.11, AT-107.1 to AT-107.4, AT-107.6, AT-107.8, AT-107.9, AT-108.5, AT-108.6, AT-108.12, AT-108.22, AT-108.23, AT-108.34, AT-136.13, AT-136.16, AT-136.21, AT-136.25 and AT-136.28 |
| Packet 080 (PR #129) | Gap | Fail | AT-136.2, AT-136.20, AT-136.24 and AT-136.3. The packet adds `test.fails` cases that show the missing board pending indicator |
| Packets 071 (PR #123), 073 (PR #130) and 085 (PR #137), DEC-50.9 | Gap | Pass | AT-108.1, AT-108.19, AT-108.21, AT-108.24 and AT-108.35 to AT-108.40 |
| Packet 070 (PR #123), DEC-50.19 | Gap | Pass | AT-64.8 and AT-64.10 |
| DEC-50.18, quiet-host run `2570a4ac191e` | Fail | Pass | AT-130.1 |
| DEC-50.8, manual sessions of 2026-12-18 | Manual pending | Pass | AT-31.1, AT-31.2, AT-31.4, AT-136.1 and AT-136.10. Packet 072 (PR #123) adds the real-denial (403) evidence of AT-136.1 (DEC-50.20) |
| DEC-50.8 | Manual pending | Deferred | AT-136.8 and AT-136.29 |
| DEC-50.10 | Gap | Deferred | AT-108.33 |
| DEC-50.3, DEC-50.4 and DEC-50.5, applied by packet 074 (PR #124) | Gap | Out of Increment 2 | AT-130.11 to AT-130.13, AT-95.12 to AT-95.14 and AT-111.8 |
| Packet 077 (PR #131) | Pass | Gap | AT-18.4 |

The run of packet 080 lists AT-136.11 with no test. Packet 078 lists AT-137.12 with no test. Both stay Gap.

### 6.2 Changed tests

- A script compared the body of each test that the first run cites, on `9f15750` and on `66f6ed9`. Four cited tests changed:
  - `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` (AT-18.4). Packet 077 changed it to assert the `422 link_with_detail_change` refusal. Section 5.1 gives the result.
  - `web/src/TaskLiveApp.test.tsx`: packet 073 renamed a test of AT-63.4. The old title is "a 4001 close removes the task page and its draft at once, and only /me goes out". The new title ends "... after the purge, and only /me goes out". The test still asserts the removal, after the purge of AC-29 rule 7.
  - `e2e/tests/at108-screen-signed-out.spec.ts`, the parametrised test of AT-108.9. Packet 073 keeps the signed-in view during the held purge, as AC-29 rule 7 asks. The test still asserts the same purge in both orders. The record now cites the two titles of the parametrised test.
  - `web/src/BoardOrder.test.tsx`: packet 078 added a comment after the AT-139.3 and AT-139.6 test. The test is unchanged.
- The script compares test bodies only. It does not compare the helpers that a test calls.

### 6.3 The AT-130 run and the acceptance commit

- DEC-50.18 asks for the AT-130 run on a quiet host as the acceptance evidence. The run `2570a4ac191e` ran on 2026-12-23 at 23:01 UTC on `c9395f6`, on pvectaidev with no other job running.
- `git diff --stat c9395f6 66f6ed9` lists 29 files of packet 097 (board custom field filters and the sort API).
- No file under `web/src/`, `e2e/` or `api/src/pm/live/` changes. So the browser paint path and the live hub of the measurement do not change.
- Packet 097 changes the board read service. With no custom field filter and no custom field sort, `resolve_fields()` returns at once and runs no query. The measurement uses neither.
- The `live-acceptance-measurement.md` record, section 20, gives both quiet-host runs.

### 6.4 Cases that changed state on `9a86c0d` (packet 128)

| Source | From | To | Cases |
|---|---|---|---|
| Packet 105 (PR #170) | Fail | Pass | AT-136.2, AT-136.20, AT-136.24 and AT-136.3. The four `test.fails` marks are gone, and the unchanged tests pass |
| DEC-54.1 (packet 106, PR #169) | Gap | Deferred | AT-137.12 |
| DEC-54.2 (packet 106, PR #169) | Gap | Pass | AT-18.4 |

Three of the 9 cases keep their state:
- AT-31.7 and AT-136.9 stay Manual pending. No screen reader session ran after 2026-12-18.
- AT-136.11 stays Gap. Packet 105 adds a measurement, but it covers Chromium only. The UX-01 target applies on the supported browsers and devices of 04, section 6.2. Section 9, AT-136, gives the numbers.

### 6.5 The AT-130 run and the rerun commit

- DEC-50.18 names the quiet-host run `2570a4ac191e` on `c9395f6` as the acceptance evidence of AT-130.1. Packet 128 does not run AT-130 again.
- `git log c9395f6..9a86c0d` lists 11 packets that change files of the board paint path or of the live hub. The files are `web/src/useBoard.ts`, `Board.tsx`, `BoardCard.tsx`, `BoardColumn.tsx`, `useLiveBoard.ts` and files under `api/src/pm/live/`. The packets are 095, 100, 102, 104, 105, 107, 109, 110, 111, 113 and 116.
- So the paint path of the AT-130 measurement is not the same on `9a86c0d`. The argument of section 6.3 does not apply to `9a86c0d`.
- The state of the AT-130 cases does not change, because DEC-50.18 names the run. The review record, section 11, gives the item.

## 7. Parallel packets

Every packet that DEC-50.21 names is on `66f6ed9`.

Hermes checked GitHub on 2026-12-24 at 11:55 UTC. No PR was open. Three PRs merged at 11:53 UTC, after `66f6ed9`. They are #161 (packet 095, AT-101 validation), #162 (packet 099, field administration screens) and #163 (packet 102, card field and picker API). The record stays on `66f6ed9`.

A read-only check of the files of the three merges on `origin/main` found no change to the state of an Increment 2 case. No cited test is removed or renamed. Three cited tests change:

- `api/tests/test_demo_slice.py::test_reload_shows_saved_state` (AT-01.5) also expects the new `card_values` key of packet 102.
- `api/tests/test_task_assignees_api.py::test_cards_show_assignees` (AT-05.2) also expects the same key.
- `web/src/BoardLive.test.tsx` "subscription.closed purges the board at once and the reload shows the denial" (AT-88.6) has a new mock answer. It answers the project read of packet 099 apart from the board reads.

Each test still asserts the expected outcome of its case. AT-101 is not an Increment 2 case (DEC-45.15). Packets 099 and 102 are Increment 3 work (I3-15). This check reads files only. No test ran on `origin/main`.

## 8. The catalogue

Spec 050 says that the acceptance run adds its results "to a copy or a record". This record is that record. Packet 098 does not change the catalogue (DEC-50.13). Every case of the catalogue keeps the state "Not run".

## 9. Cases per parent

### AT-01 Project creation and initial owner

Counts on `66f6ed9`: Pass 7. Total 7. On `9f15750`: Pass 5, Gap 2. Total 7.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-01.1 | The new project is in the combined project list | Pass | `api/tests/test_project_create_api.py::test_contributors_create_projects`, `api/tests/test_project_create_api.py::test_created_project_in_every_list` |
| AT-01.7 | The new project is in the combined project list | Pass | `api/tests/test_gap_projects_api.py::test_at01_7_administrator_project_in_combined_list`. Added by packet 078 (PR #127) |
| AT-01.2 | The created project names the creator as its owner | Pass | `api/tests/test_project_create_api.py::test_contributors_create_projects` |
| AT-01.3 | The project has a board with four empty columns | Pass | `api/tests/test_gap_projects_api.py::test_at01_3_new_project_has_four_empty_columns`. Added by packet 078 (PR #127) |
| AT-01.4 | The request is denied | Pass | `api/tests/test_project_create_api.py::test_viewer_cannot_create` |
| AT-01.6 | No project is created | Pass | `api/tests/test_project_create_api.py::test_viewer_cannot_create` |
| AT-01.5 | The project and its task are still there | Pass | `api/tests/test_demo_slice.py::test_reload_shows_saved_state` |

### AT-05 One responsible team, equal assignees

Counts on `66f6ed9`: Pass 8. Total 8. On `9f15750`: Pass 8. Total 8.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-05.1 | The task has exactly one responsible team | Pass | `api/tests/test_task_detail_api.py::test_detail` |
| AT-05.8 | The request is rejected | Pass | `api/tests/test_task_create_api.py::test_team_required` |
| AT-05.2 | The card shows the three assignees | Pass | `api/tests/test_task_assignees_api.py::test_cards_show_assignees`, `api/tests/test_task_assignees_api.py::test_add_assignee` |
| AT-05.3 | The task holds every selected assignee | Pass | `api/tests/test_task_create_assignees_api.py::test_create_with_several_assignees` |
| AT-05.5 | The create request names the two people that stay chosen | Pass | `web/src/TaskFormAssignees.test.tsx` "the picker adds and removes people, and the body names the chosen ones" |
| AT-05.6 | The notes before save name the project owner, the chosen team and the organisation visibility | Pass | `web/src/TaskFormAssignees.test.tsx` "the notes of an organisation project follow the chosen team" |
| AT-05.7 | The notes before save say that only users with access to the project read the task | Pass | `web/src/TaskFormAssignees.test.tsx` "the notes of a restricted project say who reads the task" |
| AT-05.4 | The change of each assignee succeeds | Pass | `api/tests/test_task_assignees_api.py::test_assignees_have_equal_authority`. Added by packet 049 (updated) |

### AT-06 Four workflow columns

Counts on `66f6ed9`: Pass 3. Total 3. On `9f15750`: Pass 3. Total 3.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-06.1 | The columns are To Do, In Progress, Blocked and Done, in this order | Pass | `api/tests/test_board_api.py::test_empty_board_shape` |
| AT-06.2 | The screen shows the four labelled columns in the fixed order | Pass | `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" |
| AT-06.3 | The task is in the Blocked column | Pass | `api/tests/test_task_move_api.py::test_any_state_to_any_other` |

### AT-07 Cross-team editing, viewers cannot write

Counts on `66f6ed9`: Pass 9. Total 9. On `9f15750`: Pass 8, Gap 1. Total 9.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-07.1 | The move succeeds | Pass | `api/tests/test_task_move_api.py::test_who_moves` |
| AT-07.2 | The edit succeeds | Pass | `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes`. Added by packet 049 (updated) |
| AT-07.3 | The edit succeeds | Pass | `api/tests/test_task_edit_denials.py::test_who_can_write` |
| AT-07.8 | The edit succeeds | Pass | `api/tests/test_task_change_revision.py::test_save_after_assignee_change`. Added by packet 030. The owner is assigned, an unassigned Contributor saves the title (updated) |
| AT-07.4 | Each request gets 404 | Pass | `api/tests/test_task_edit_denials.py::test_not_readable` |
| AT-07.6 | The task does not change | Pass | `api/tests/test_gap_task_writes_api.py::test_at07_6_viewer_writes_change_nothing`. Added by packet 078 (PR #127) |
| AT-07.5 | The request gets 404 | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-07.7 | The card does not move | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-07.9 | The request gets 404 | Pass | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` |

### AT-13 New task defaults and transitions

Counts on `66f6ed9`: Pass 4. Total 4. On `9f15750`: Pass 4. Total 4.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-13.1 | The task is in To Do | Pass | `api/tests/test_task_create_api.py::test_create_project_task` |
| AT-13.2 | The task saves with no assignee | Pass | `api/tests/test_task_create_assignees_api.py::test_create_without_assignees_unchanged` |
| AT-13.3 | The task reopens in To Do | Pass | `api/tests/test_task_move_api.py::test_any_state_to_any_other` |
| AT-13.4 | Each move succeeds | Pass | `api/tests/test_task_move_api.py::test_any_state_to_any_other` |

### AT-28 Stale write rejection

Counts on `66f6ed9`: Pass 11. Total 11. On `9f15750`: Pass 8, Gap 3. Total 11.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-28.1 | The write gets a conflict answer with a reload message | Pass | `api/tests/test_gap_task_writes_api.py::test_at28_1_stale_write_gets_reload_message`. Added by packet 078 (PR #127) |
| AT-28.2 | Exactly one write commits | Pass | `api/tests/test_task_edit_concurrency.py::test_concurrent_edits` |
| AT-28.7 | The committed edit is not overwritten by the other write | Pass | `api/tests/test_gap_task_writes_api.py::test_at28_7_committed_edit_not_overwritten`. Added by packet 078 (PR #127) |
| AT-28.3 | No field of the stale write is committed | Pass | `api/tests/test_gap_task_writes_api.py::test_at28_3_stale_write_commits_no_field`. Added by packet 078 (PR #127) |
| AT-28.4 | The move gets a conflict answer | Pass | `api/tests/test_task_move_api.py::test_stale_workflow_revision` |
| AT-28.11 | Exactly one move commits | Pass | `api/tests/test_task_move_api.py::test_adversarial_concurrent_moves` |
| AT-28.8 | The card does not move | Pass | `api/tests/test_task_move_api.py::test_stale_workflow_revision` |
| AT-28.5 | The conflict message shows | Pass | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" |
| AT-28.9 | The unsaved text stays in the editor | Pass | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" |
| AT-28.6 | The board shows the conflict message | Pass | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" |
| AT-28.10 | The board reloads from the server | Pass | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" |

### AT-31 Responsive and accessible journeys

Counts on `66f6ed9`: Pass 8, Manual pending 1. Total 9. On `9f15750`: Pass 5, Manual pending 4. Total 9.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-31.1 | The journey completes without a pointer | Pass | Manual session M1 of `docs/reviews/increment-2-manual-sessions.md`, passed on `8eb6ac7` on 2026-12-18 (DEC-50.8). Automated checks of packet 063 (PR #117) pass. `e2e/tests/manual-m1-keyboard.spec.ts` "M1 (AT-31.1): the journey completes by keyboard only, with a visible focus". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. The `test.fixme` focus checks of `manual-m1-focus.spec.ts` record spec 063, item 3 (section 5.3) |
| AT-31.2 | The journey completes without a drag | Pass | Manual session M2 of `docs/reviews/increment-2-manual-sessions.md`, passed on `8eb6ac7` on 2026-12-18 (DEC-50.8). Automated checks of packet 063 (PR #117) pass. `e2e/tests/manual-m2-pointer.spec.ts` "M2 (AT-31.2): the journey and Up, Down, Top and Bottom complete with single clicks and no drag". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. The automated check failed once in the loaded full run and passed alone in a rerun (section 2). The Pass rests on manual session M2 (DEC-50.8). The full run of review round 2 passed the check |
| AT-31.3 | A labelled column selector with counts shows | Pass | `web/src/BoardNarrow.test.tsx` "a narrow viewport shows the column selector with counts and only the chosen column" |
| AT-31.8 | Only the chosen column shows | Pass | `web/src/BoardNarrow.test.tsx` "a narrow viewport shows the column selector with counts and only the chosen column" |
| AT-31.4 | Each control works | Pass | Manual session M3 of `docs/reviews/increment-2-manual-sessions.md`, passed on `8eb6ac7` on 2026-12-18 (DEC-50.8). Automated checks of packet 063 (PR #117) pass. `e2e/tests/manual-m3-narrow.spec.ts` "M3 (AT-31.4): the 375 px view with the Column selector works by keyboard, and 1280 px shows four columns". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. The `test.fixme` checks of `manual-m4-reorder-focus.spec.ts` and `manual-m3-focus.spec.ts` record spec 063, items 1 and 3 (section 5.3) |
| AT-31.5 | The announcement does not move the focus of B | Pass | `web/src/BoardLive.test.tsx` "a live reload keeps the focus on a control that stays on the page", `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it", `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 (updated) |
| AT-31.9 | The drag of B is not interrupted | Pass | `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends", `web/src/BoardLive.test.tsx` "a drop sends its write first, and the held live reload goes after the write". Added by packet 029 (updated) |
| AT-31.6 | The input of B is not interrupted | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-31.7 | No session finds an announcement that moves the focus or interrupts the input | Manual pending | Answer (2026-12-26, DEC-57.1): Pass. David Tidey ran M4 with Windows Narrator in Microsoft Edge on Windows 11 (versions not recorded), on the demo on `a0fbc40`. No blocking accessibility fault. Manual session M4 of `docs/reviews/increment-2-manual-sessions.md`. Not run, because no screen reader was available (DEC-50.8). One automated check passes. `e2e/tests/manual-m4-live.spec.ts` "M4 (AT-31.7, AT-136.9): live changes of A never move the focus of B, never interrupt a drag and keep the typed text". It does not replace the screen reader session (DEC-50.8). Rerun on `9a86c0d` (2026-12-26, packet 128): still Manual pending. No screen reader session ran after 2026-12-18. Packet 105 (PR #170) fixed spec 063, items 1 and 4, and removed their `test.fixme` marks. These checks now pass in `make e2e-dev` on `9a86c0d`: `e2e/tests/manual-m4-announce.spec.ts` "a second change of the same user is announced again in the editor of B (AT-31.7 step 6)", `e2e/tests/manual-m4-reorder-focus.spec.ts` "Up, Down, Top and Bottom by keyboard keep the focus on the reorder control at 1280 CSS pixels (AT-31.4, AT-31.7)" and `e2e/tests/manual-m4-reorder-focus.spec.ts` "Up, Down, Top and Bottom by keyboard keep the focus on the reorder control at 375 CSS pixels (AT-31.4, AT-31.7)". They do not replace the screen reader session |

### AT-37 Field boundaries and pagination

Counts on `66f6ed9`: Pass 11. Total 11. On `9f15750`: Pass 10, Gap 1. Total 11.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-37.1 | The title reads back unchanged | Pass | `api/tests/test_task_create_api.py::test_longest_title` |
| AT-37.2 | The request is rejected | Pass | `api/tests/test_task_edit_api.py::test_invalid_body` |
| AT-37.8 | The stored value does not change, so no truncated text is stored | Pass | `api/tests/test_task_edit_api.py::test_invalid_body` |
| AT-37.3 | The request is rejected | Pass | `api/tests/test_project_create_api.py::test_validation` |
| AT-37.10 | The request is rejected | Pass | `api/tests/test_task_create_api.py::test_validation` |
| AT-37.9 | No project is created | Pass | `api/tests/test_project_create_api.py::test_validation` |
| AT-37.4 | Each request is rejected | Pass | `api/tests/test_gap_task_writes_api.py::test_at37_4_each_text_field_refuses_nul`, `api/tests/test_gap_task_writes_api.py::test_at37_4_control_without_nul`. Added by packet 078 (PR #127) |
| AT-37.5 | Each card appears exactly once | Pass | `api/tests/test_board_paging_api.py::test_each_card_once` |
| AT-37.6 | The complete count is the total before paging | Pass | `api/tests/test_projects_api.py::test_adversarial_total_before_pagination` |
| AT-37.7 | Hidden cards stay hidden | Pass | `api/tests/test_board_paging_api.py::test_column_page_access` |
| AT-37.11 | No page holds a hidden project | Pass | `api/tests/test_projects_api.py::test_adversarial_forged_cursor_stays_filtered` |

### AT-62 Live board propagation and drag

Counts on `66f6ed9`: Pass 20. Total 20. On `9f15750`: Pass 14, Gap 6. Total 20.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-62.1 | B sees the card in its new column without a manual refresh | Pass | `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)", `web/src/BoardLive.test.tsx` "a move gives one reload for each named column, and the counts update in place", `api/tests/test_live_frames.py::test_create_and_move_frames`. E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029. AT-130 measures the time (updated) |
| AT-62.2 | The new card shows on the board of B without a manual refresh | Pass | `web/src/LiveGap.test.tsx` "AT-62.2: a task that A creates shows as a new card on the board of B without a manual refresh". Added by packet 080 (PR #129) |
| AT-62.3 | The card of B shows the new title without a manual refresh | Pass | `api/tests/test_live_subscribe.py::test_subscribe_each_topic`, `web/src/BoardLive.test.tsx` "a live reload keeps the focus on a control that stays on the page". Added by packet 029. The web test shows the new title (updated) |
| AT-62.4 | The card of B shows the new assignees without a manual refresh | Pass | `web/src/LiveGap.test.tsx` "AT-62.4: the card of B shows the assignees that A set, without a manual refresh". Added by packet 080 (PR #129) |
| AT-62.18 | The card of B shows the new team without a manual refresh | Pass | `web/src/LiveGap.test.tsx` "AT-62.18: the card of B shows the responsible team that A set, without a manual refresh". Added by packet 080 (PR #129) |
| AT-62.5 | The task detail of B shows the new value without a manual refresh | Pass | `api/tests/test_live_task_page.py::test_changes_reach_the_task_page`, `web/src/TaskLive.test.tsx` "a task.changed frame reloads the page once and shows the new values, without the marker", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-62.19 | The task detail of B shows the new status without a manual refresh | Pass | `api/tests/test_live_task_page.py::test_changes_reach_the_task_page`, `web/src/TaskLive.test.tsx` "a task.changed frame reloads the page once and shows the new values, without the marker", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-62.20 | The task detail of B shows the new assignees without a manual refresh | Pass | `api/tests/test_live_task_page.py::test_changes_reach_the_task_page`, `web/src/TaskLive.test.tsx` "an assignee change shows the notice, and the save with the base revision succeeds", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-62.6 | The frame that B receives holds only identifiers and a change type | Pass | `api/tests/test_live_frames.py::test_create_and_move_frames` |
| AT-62.7 | The client of B refetches the card through the normal API | Pass | `web/src/BoardLive.test.tsx` "a move gives one reload for each named column, and the counts update in place". Added by packet 029 (updated) |
| AT-62.8 | The column counts of B change in place | Pass | `web/src/BoardLive.test.tsx` "a move gives one reload for each named column, and the counts update in place", `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 (updated) |
| AT-62.9 | The dragged card of B does not move until B drops it | Pass | `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends". Added by packet 029 (updated) |
| AT-62.14 | The dragged card of B does not move until B drops it | Pass | `web/src/BoardLive.test.tsx` "%s gives the departure notice once after the drop". Added by packet 029 (updated) |
| AT-62.10 | The move of B gets the CON-01 conflict answer | Pass | `web/src/LiveGap.test.tsx` "AT-62.10, AT-62.17: a drop after a live move of the dragged card gets the CON-01 conflict and does not save". Added by packet 080 (PR #129) |
| AT-62.17 | The move of B does not save | Pass | `web/src/LiveGap.test.tsx` "AT-62.10, AT-62.17: a drop after a live move of the dragged card gets the CON-01 conflict and does not save". Added by packet 080 (PR #129) |
| AT-62.15 | The move of B saves | Pass | `web/src/BoardLive.test.tsx` "a drop sends its write first, and the held live reload goes after the write", `api/tests/test_task_drop_api.py::test_drop_between_neighbours`. Added by packet 029 (updated) |
| AT-62.11 | The task leaves the board of B | Pass | `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task". Added by packet 029 (updated) |
| AT-62.16 | B sees a short notice that the task left the board | Pass | `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task", `web/src/BoardLive.test.tsx` "a filter departure from a paginated column gives the notice after the check". Added by packet 029 (updated) |
| AT-62.12 | The indicator shows Live | Pass | `web/src/BoardLive.test.tsx` "the indicator shows Live, then Reconnecting with the time of the last update", `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 (updated) |
| AT-62.13 | The indicator shows Reconnecting with the time of the last update received | Pass | `web/src/LiveGap.test.tsx` "AT-62.13: after a drop the indicator shows Reconnecting with the time of the last update received". Added by packet 080 (PR #129) |

### AT-63 Open editor change notice

Counts on `66f6ed9`: Pass 7. Total 7. On `9f15750`: Pass 7. Total 7.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-63.1 | B sees "Changed by A" | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `web/src/TaskLive.test.tsx` "the notice names the last actor %#", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-63.2 | B sees the new values | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-63.3 | The unsaved text of B stays | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-63.4 | The client purge of AC-29 removes the task data from the editor | Pass | `web/src/TaskLive.test.tsx` "subscription.closed purges the page and the editor at once, then the reload shows not found", `web/src/TaskLiveApp.test.tsx` "a 4001 close removes the task page and its draft after the purge, and only /me goes out". Added by packet 030. Packet 073 (PR #130) renamed the test: the purge comes before the removal (updated) |
| AT-63.7 | The editor closes with a notice that discloses nothing of the task | Pass | `web/src/TaskLive.test.tsx` "subscription.closed purges the page and the editor at once, then the reload shows not found", `web/src/TaskLive.test.tsx` "a not-found reload after a frame closes the editor and discards the draft". Added by packet 030 (updated) |
| AT-63.5 | The save gets the CON-01 conflict answer | Pass | `web/src/TaskLive.test.tsx` "after an edit of another user, the save conflicts, keeps the draft and ends the notice", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |
| AT-63.6 | The unsaved text of B is still available | Pass | `web/src/TaskLive.test.tsx` "after an edit of another user, the save conflicts, keeps the draft and ends the notice", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 030 (updated) |

### AT-64 Live notifications and polling fallback

Counts on `66f6ed9`: Pass 13. Total 13. On `9f15750`: Pass 11, Gap 2. Total 13.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-64.1 | The notification list of B updates without a manual refresh | Pass | `e2e/tests/live-notifications.spec.ts` "an assignment reaches the open inbox and the count of B live (AT-64.1, AT-64.2)", `web/src/NotificationLive.test.tsx` "notifications.changed reloads the count and the open inbox once after 300 ms". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.2 | The unread count of B updates without a manual refresh | Pass | `e2e/tests/live-notifications.spec.ts` "an assignment reaches the open inbox and the count of B live (AT-64.1, AT-64.2)", `web/src/NotificationLive.test.tsx` "notifications.changed reloads the count and the open inbox once after 300 ms". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.3 | The client polls for notifications at most every 60 seconds | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "polling runs every 60 seconds while the connection is not open, without the marker". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.4 | The notification shows for B within one polling interval | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "a new notification shows at the next poll while the connection is not open". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.5 | Live delivery resumes | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "polling stops when the connection is open again". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.6 | The client refetches the notification list | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "subscribed reloads once, also after a reconnect". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.9 | The client refetches the unread count | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "subscribed reloads once, also after a reconnect". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.7 | No notification shows twice | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "a reload whose pages overlap shows no row twice". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 032 (updated) |
| AT-64.11 | The refresh holds the late notification | Pass | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_bottom_cutoff` |
| AT-64.12 | The refresh holds the late notification | Pass | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_top_cutoff` |
| AT-64.13 | The open inbox shows the late notification | Pass | `web/src/NotificationLive.test.tsx` "a late notification below the cutoff shows after a live reload", `web/src/NotificationLive.test.tsx` "a late row below the old bottom row shows after 60 newer rows". Added by packet 032 (updated) |
| AT-64.8 | B receives the invalidation of the purged row | Pass | `e2e/tests/purge-invalidation.spec.ts` "the purge reaches the open inbox of B live, and a hidden row sends B no frame (AT-64.8, AT-64.10)", step "AT-64.8: the purge of the readable row removes it from the open inbox live". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 070 (PR #123) (DEC-50.19) |
| AT-64.10 | A purged row of a task that B cannot read sends no frame to B | Pass | `e2e/tests/purge-invalidation.spec.ts` "the purge reaches the open inbox of B live, and a hidden row sends B no frame (AT-64.8, AT-64.10)", steps "AT-64.10: the purge of the hidden row publishes no inbox event" and "AT-64.10: B got exactly one frame for both purges, with no reconnect and no reload". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 070 (PR #123) (DEC-50.19) |

### AT-65 Reconnect refetch

Counts on `66f6ed9`: Pass 9. Total 9. On `9f15750`: Pass 7, Gap 2. Total 9.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-65.1 | After the refetch, the board matches the saved state | Pass | `web/src/BoardLive.test.tsx` "a reconnect drops the reloads of the old connection and loads the board again", `api/tests/test_live_restart.py::test_restart_closes_reconnects_and_matches_the_saved_state`. Added by packet 029 (updated) |
| AT-65.2 | After the refetch, the task detail matches the saved state | Pass | `web/src/TaskLive.test.tsx` "a reconnect drops the window of the old connection and reloads once after subscribed". Added by packet 030. Web test with a stubbed socket (updated) |
| AT-65.3 | The board matches the saved state | Pass | `web/src/BoardLive.test.tsx` "a server restart with refused attempts ends with one load of the saved state". Added by packet 029 (updated) |
| AT-65.4 | The board matches the saved state | Pass | `web/src/BoardLive.test.tsx` "a server restart with refused attempts ends with one load of the saved state". Added by packet 029 (updated) |
| AT-65.7 | After the refetch, the task detail matches the saved state | Pass | `web/src/TaskLive.test.tsx` "a long outage with many changes ends with one load of the saved state". Added by packet 030 (updated) |
| AT-65.8 | After the refetch, the task detail matches the saved state | Pass | `web/src/TaskLive.test.tsx` "a long outage with many changes ends with one load of the saved state". Added by packet 030 (updated) |
| AT-65.9 | After the refetch, both open views match the saved state | Pass | `web/src/LiveGap.test.tsx` "AT-65.9: after a real reconnect, the board and the task page of B both match the state that A saved". Added by packet 080 (PR #129) |
| AT-65.5 | The server replays no missed event | Pass | `api/tests/test_live_cutoff.py::test_late_event_is_not_replayed` |
| AT-65.6 | No presence ("who is viewing") shows | Pass | `web/src/LiveGap.test.tsx` "AT-65.6: a board that two users have open shows no presence indicator". Added by packet 080 (PR #129) |

### AT-66 Live traffic, idle session and dashboards

Counts on `66f6ed9`: Pass 7. Total 7. On `9f15750`: Pass 6, Gap 1. Total 7.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-66.1 | The idle clock of B does not change | Pass | `api/tests/test_live_activity.py::test_live_traffic_is_not_activity` |
| AT-66.2 | The received event frames do not change the idle clock of B | Pass | `api/tests/test_live_i2_gap_deadlines.py::test_at66_2_received_event_frames_do_not_change_the_idle_clock`. Added by packet 080 (PR #129) |
| AT-66.3 | The refetch does not change the idle clock | Pass | `web/src/BoardLive.test.tsx` "a reorder frame reloads the column in the new order, once for two frames, without the marker", `api/tests/test_session_activity.py::test_no_refresh_without_marker`. Added by packet 029 (updated) |
| AT-66.7 | The refetch does not change the idle clock | Pass | `web/src/BoardLive.test.tsx` "a reconnect drops the reloads of the old connection and loads the board again", `api/tests/test_session_activity.py::test_no_refresh_without_marker`. Added by packet 029 (updated) |
| AT-66.4 | The poll does not change the idle clock | Pass | `api/tests/test_inbox_poll_activity.py::test_poll_does_not_change_the_idle_clock`, `api/tests/test_inbox_poll_activity.py::test_repeated_polls_do_not_extend`. Added by packet 032 (updated) |
| AT-66.5 | The server closes the live connection at the deadline | Pass | `api/tests/test_live_deadlines.py::test_idle_deadline` |
| AT-66.6 | The request is rejected | Pass | `api/tests/test_sessions.py::test_idle_deadline_with_tolerance` |

### AT-95 Manual reorder and per-board order

Counts on `66f6ed9`: Pass 11. Total 11. Out of Increment 2: 3, not in the total. On `9f15750`: Pass 10, Gap 4. Total 14.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-95.1 | The team board order does not change | Pass | `api/tests/test_task_reorder_api.py::test_other_board_keeps_order` |
| AT-95.2 | The card is at the bottom of To Do on every board where it appears | Pass | `api/tests/test_gap_order_api.py::test_at95_2_new_task_at_bottom_of_every_board`. Added by packet 078 (PR #127) |
| AT-95.3 | The card is at the drop position on the project board | Pass | `api/tests/test_task_drop_api.py::test_drop_between_neighbours`, `web/src/BoardDrop.test.tsx` "a drop of %s sends the move with its drop position" |
| AT-95.4 | The card is at the bottom of the destination column in the team order | Pass | `api/tests/test_task_drop_api.py::test_drop_between_neighbours` |
| AT-95.5 | The card is at the bottom of the destination column | Pass | `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` |
| AT-95.6 | The position does not change | Pass | `api/tests/test_task_edit_api.py::test_edit_title_and_description` |
| AT-95.7 | The position does not change | Pass | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position`. Added by packet 049. Both board orders stay the same after two assignee additions (updated) |
| AT-95.8 | The position does not change | Pass | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position`. Added by packet 049 (updated) |
| AT-95.9 | The card is at the bottom of its column on that board | Pass | `api/tests/test_project_link_api.py::test_leave_and_return_goes_to_bottom` |
| AT-95.10 | The order is the same | Pass | `api/tests/test_task_reorder_api.py::test_order_survives_reload` |
| AT-95.11 | The order is the same | Pass | `api/tests/test_task_drop_api.py::test_drop_survives_reload` |
| AT-95.12 | The position does not change | Out of Increment 2 | DEC-50.4: the comment and team-change parts of AT-95 come in Increment 3, the restore part in Increment 4. Packet 074 (PR #124) revised the AT-95 index entry |
| AT-95.13 | The card is at the bottom of its column on that team board | Out of Increment 2 | DEC-50.4: the comment and team-change parts of AT-95 come in Increment 3, the restore part in Increment 4. Packet 074 (PR #124) revised the AT-95 index entry |
| AT-95.14 | The card is at the bottom of its column on that board | Out of Increment 2 | DEC-50.4: the comment and team-change parts of AT-95 come in Increment 3, the restore part in Increment 4. Packet 074 (PR #124) revised the AT-95 index entry |

### AT-96 Non-drag reorder, concurrent reorders and live propagation

Counts on `66f6ed9`: Pass 13. Total 13. On `9f15750`: Pass 10, Gap 3. Total 13.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-96.1 | Each action moves the card | Pass | `e2e/tests/manual-m1-keyboard-reorder.spec.ts` "AT-96.1: Move up, Move down, Move to top and Move to bottom by keyboard alone each move the card". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 078 (PR #127) |
| AT-96.2 | Each action sends the right request | Pass | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" |
| AT-96.3 | The card goes to the top or the bottom of the whole column | Pass | `api/tests/test_task_reorder_api.py::test_top_and_bottom_whole_column` |
| AT-96.4 | Both requests succeed | Pass | `api/tests/test_task_reorder_api.py::test_concurrent_reorders_both_succeed` |
| AT-96.11 | The last write sets the final position | Pass | `api/tests/test_gap_order_api.py::test_at96_11_last_write_sets_final_position`. Added by packet 078 (PR #127) |
| AT-96.5 | The reorder does not conflict with the detail edit | Pass | `api/tests/test_gap_order_api.py::test_at96_5_reorder_does_not_conflict_with_detail_edit`. Added by packet 078 (PR #127) |
| AT-96.6 | No task activity event is written | Pass | `api/tests/test_task_reorder_api.py::test_narrow_operation` |
| AT-96.7 | The reorder is rejected | Pass | `api/tests/test_task_reorder_api.py::test_intended_column`, `api/tests/test_task_reorder_api.py::test_reorder_races_move` |
| AT-96.13 | The request names the board and the column that the user saw | Pass | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" |
| AT-96.12 | No other column changes | Pass | `api/tests/test_task_reorder_api.py::test_intended_column`, `api/tests/test_task_reorder_api.py::test_reorder_races_move` |
| AT-96.8 | A sees a reload notice | Pass | `web/src/BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" |
| AT-96.9 | The new order shows for B without a manual refresh | Pass | `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)", `web/src/BoardLive.test.tsx` "a reorder frame reloads the column in the new order, once for two frames, without the marker", `api/tests/test_live_at96.py::test_reorder_reaches_a_second_board_subscriber`. E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029. AT-130 measures the time (updated) |
| AT-96.10 | The card is placed relative to its visible neighbours | Pass | `api/tests/test_task_reorder_api.py::test_filtered_reorder_uses_visible_neighbours`, `web/src/BoardFilters.test.tsx` "%s under a filter sends the visible neighbours". Added by packet 049 (updated) |

### AT-97 Board Sort by

Counts on `66f6ed9`: Pass 13. Total 13. On `9f15750`: Pass 10, Gap 3. Total 13.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-97.1 | The options are manual order (default), task ID, title, time in the current column and last updated | Pass | `api/tests/test_gap_order_api.py::test_at97_1_sort_options_listed`, `web/src/BoardOrder.test.tsx` "AT-97.1: Sort by lists manual order (default), task ID, title, time in column and last updated". Added by packet 078 (PR #127) |
| AT-97.2 | Each column has the order of that option and direction | Pass | `api/tests/test_gap_order_api.py::test_at97_2_every_column_sorted`. Added by packet 078 (PR #127) |
| AT-97.3 | The order ignores letter case | Pass | `api/tests/test_board_sort_api.py::test_title_is_case_insensitive` |
| AT-97.4 | No card is missing or repeated | Pass | `api/tests/test_board_paging_api.py::test_each_card_once` |
| AT-97.5 | Drag-to-reorder in a column is off | Pass | `web/src/BoardDrop.test.tsx` "a sorted drop in another column sends no drop position" |
| AT-97.12 | The board says that the sort turns reordering off | Pass | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" |
| AT-97.6 | The move succeeds | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` |
| AT-97.13 | Move to to another column is still offered | Pass | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" |
| AT-97.7 | The manual order shows unchanged | Pass | `api/tests/test_board_sort_api.py::test_default_and_cleared_sort` |
| AT-97.8 | The sort is in the page address | Pass | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" |
| AT-97.9 | The board loads with that sort | Pass | `web/src/BoardOrder.test.tsx` "a board address with a sort loads the sorted board" |
| AT-97.10 | The board keeps the sort | Pass | `web/src/TaskDetail.test.tsx` "Back to board with state %j" |
| AT-97.11 | The manual order shows | Pass | `api/tests/test_gap_order_api.py::test_at97_11_board_without_sort_shows_manual_order`. Added by packet 078 (PR #127) |

### AT-98 Display IDs

Counts on `66f6ed9`: Pass 15. Total 15. On `9f15750`: Pass 12, Gap 3. Total 15.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-98.1 | The task has a display ID of the form `T-n` | Pass | `api/tests/test_task_create_api.py::test_create_project_task` |
| AT-98.2 | The display IDs are unique | Pass | `api/tests/test_task_create_api.py::test_display_numbers_increase` |
| AT-98.12 | The display numbers increase in creation order | Pass | `api/tests/test_task_create_api.py::test_display_numbers_increase` |
| AT-98.3 | The display ID does not change | Pass | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change`. Added by packet 049 (updated) |
| AT-98.4 | The display ID does not change | Pass | `api/tests/test_project_link_api.py::test_identity_and_history_kept` |
| AT-98.5 | Each card shows its display ID | Pass | `web/src/Board.test.tsx` "AT-98.5: each card in each column shows its display ID". Added by packet 078 (PR #127) |
| AT-98.6 | The detail holds the display ID | Pass | `api/tests/test_task_detail_api.py::test_detail` |
| AT-98.14 | The page shows the display ID | Pass | `web/src/TaskDetail.test.tsx` "shows the KX-07 items in order" |
| AT-98.7 | The result holds that task | Pass | `api/tests/test_search_api.py::test_exact_display_id_of_new_task` |
| AT-98.8 | The result holds the matching tasks | Pass | `api/tests/test_search_api.py::test_task_id_prefix` |
| AT-98.9 | The result is the same as for a display ID that does not exist | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-98.15 | The result holds no task that the user cannot read | Pass | `api/tests/test_search_api.py::test_task_id_prefix` |
| AT-98.10 | The project has a display ID with the prefix `P-` | Pass | `api/tests/test_project_create_api.py::test_contributors_create_projects` |
| AT-98.11 | The project display IDs are unique | Pass | `api/tests/test_gap_projects_api.py::test_at98_11_13_project_display_ids_through_api`. Added by packet 078 (PR #127) |
| AT-98.13 | The project display numbers increase in creation order | Pass | `api/tests/test_gap_projects_api.py::test_at98_11_13_project_display_ids_through_api`. Added by packet 078 (PR #127) |

### AT-130 Live-update metric

Counts on `66f6ed9`: Pass 11. Total 11. Out of Increment 2: 3, not in the total. On `9f15750`: Pass 10, Fail 1, Gap 3. Total 14.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-130.1 | The 95th percentile of the intervals is at most one second | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): p95 618.7 ms of 200 changes, at most 1,000 ms. 0 misses, no problem. Without the 10 planned reconnects: p95 524.5 ms. `docs/reviews/live-acceptance-measurement.md`, section 20. Earlier runs: `f4ee35ef14fa` on `9f15750` failed (p95 1,171.8 ms), `bf4f2c972f90` on `85bf841` was an invalid sample |
| AT-130.2 | The sample holds project board changes | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): 70 moves and 30 reorders on the project board |
| AT-130.3 | The sample holds task detail changes | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): 100 title edits on the task page |
| AT-130.11 | The sample holds team board changes | Out of Increment 2 | DEC-50.3: the team board and two-board samples come in Increment 3, the project page sample in Increment 4. Packet 074 (PR #124) revised the AT-130 index entry |
| AT-130.12 | The sample holds project page changes | Out of Increment 2 | DEC-50.3: the team board and two-board samples come in Increment 3, the project page sample in Increment 4. Packet 074 (PR #124) revised the AT-130 index entry |
| AT-130.13 | The sample holds changes that affect two boards | Out of Increment 2 | DEC-50.3: the team board and two-board samples come in Increment 3, the project page sample in Increment 4. Packet 074 (PR #124) revised the AT-130 index entry |
| AT-130.7 | The sample holds changes made during client reconnects | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): 10 of 10 planned reconnect changes saved inside their reconnect window |
| AT-130.8 | Every change that must appear is in the sample | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): 200 changes saved, 200 in the sample, none missing, no write refused |
| AT-130.9 | Each interval runs from the saved acknowledgement in the acting browser to the paint in the other browser | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host). Each interval runs from the saved acknowledgement in A to the paint in B. The live measurement record, section 3.1, gives the method |
| AT-130.10 | The delayed save does not shorten the interval | Pass | `api/tests/test_measure_stats.py::test_delayed_save_does_not_shorten_the_interval`. `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host). The 6 delayed-request changes have a p50 of 329.4 ms, like the normal changes (p50 346.8 ms) |
| AT-130.14 | The record measures the save against the write response target, apart from the live interval | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): save time p95 108.7 ms, within the 1,000 ms write response target |
| AT-130.4 | The record counts it as a miss over one second | Pass | `api/tests/test_measure_stats.py::test_missing_paint_is_a_miss`. `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): 0 misses |
| AT-130.5 | The record counts it as 0 ms | Pass | `api/tests/test_measure_stats.py::test_paint_before_acknowledgement_is_zero`. `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): the 4 delayed-response changes count as 0 ms |
| AT-130.6 | The record shows them as diagnostics only, not as a pass criterion | Pass | `make measure-at130` run `2570a4ac191e` on `c9395f6` (DEC-50.18, quiet host): the result file gives the component timings under `diagnostics_only`, apart from the pass value |

### AT-133 Start-up catch-up after a restart

Counts on `66f6ed9`: Pass 6. Total 6. On `9f15750`: Pass 3, Gap 3. Total 6.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-133.1 | The outbox purge runs at start-up | Pass | `api/tests/test_outbox_purge.py::test_timer_runs_at_start_and_repeats`, `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks` |
| AT-133.2 | The catch-up runs again every hour | Pass | `api/tests/test_session_purge.py::test_at133_2_6_catch_up_repeats_every_hour`. Added by packet 078 (PR #127) |
| AT-133.3 | Only rows older than 24 hours are deleted | Pass | `api/tests/test_outbox_purge.py::test_purge_boundary` |
| AT-133.4 | The session purge timer runs | Pass | `api/tests/test_session_purge.py::test_at133_4_start_up_runs_session_purge`. Added by packet 078 (PR #127) |
| AT-133.6 | The session purge runs again | Pass | `api/tests/test_session_purge.py::test_at133_2_6_catch_up_repeats_every_hour`. Added by packet 078 (PR #127) |
| AT-133.5 | Only the ended sessions are deleted | Pass | `api/tests/test_session_purge.py::test_purge_ended_sessions` |

### AT-136 Usability checklist and optimistic feedback

Counts on `9a86c0d` (rerun, packet 128): Pass 25, Manual pending 1, Gap 1, Deferred 2. Total 29. On `66f6ed9`: Pass 21, Fail 4, Manual pending 1, Gap 1, Deferred 2. Total 29. On `9f15750`: Pass 14, Manual pending 5, Gap 10. Total 29.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-136.1 | The record holds a verdict, passed or failed, and evidence for each C item | Pass | Manual session M5 of `docs/reviews/increment-2-manual-sessions.md`, passed on `8eb6ac7` on 2026-12-18 (DEC-50.8). Automated checks of packet 063 (PR #117) pass. `e2e/tests/manual-m5-held.spec.ts` "M5 held requests (AT-136.1) › task page Save: Saving., Save and Cancel off, then Saved.". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Packet 072 adds the real-denial (403) cells. `e2e/tests/manual-m5-real-denied.spec.ts` "M5 denied writes with the real 403 of the server (AT-136.1) › task page Save: You cannot edit this task.", `e2e/tests/manual-m5-real-denied.spec.ts` "M5 Create project, option D: the real 403 of POST /api/v1/projects after a role change (AT-136.1)", `api/tests/test_demo_fixture.py::test_kiosk_task_writes_are_denied`. Added by packet 072 (PR #123) (DEC-50.20). The stubbed drag test of `manual-m5-denied.spec.ts` failed once in the loaded full run and passed alone (section 2). The full run of review round 2 passed it. The `test.fixme` check of `manual-m5-conflict-values.spec.ts` records spec 063, item 5 (section 5.3) |
| AT-136.2 | A visible pending indicator shows on the board | Pass | Rerun on `9a86c0d` (2026-12-26, packet 128): Pass. Packet 105 (PR #170) adds the board pending indicator and removes the `test.fails` mark. The unchanged test passes in `make test`: `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits", row AT-136.2 (Move to). Also `web/src/BoardPending.test.tsx` "%s board: Move to shows Saving. on the card while it waits, and the saved notice replaces it", on the project board and the team board. Before (`66f6ed9`): Fail. `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits", row AT-136.2 (Move to), is marked `test.fails`. The board shows no pending indicator while the move waits (KX-07). Packet 080 (PR #129) |
| AT-136.12 | The form shows the pending text Saving. | Pass | `web/src/TaskDetail.test.tsx` "pending save" |
| AT-136.13 | The form shows Saved. only after the server answers | Pass | `web/src/PendingFeedback.test.tsx` "AT-136.13: the task-detail form shows Saved. only after the server answers". Added by packet 080 (PR #129) |
| AT-136.14 | The form shows the denied message | Pass | `web/src/TaskDetail.test.tsx` "denied save keeps the text" |
| AT-136.15 | The form shows the conflict state with the current values | Pass | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" |
| AT-136.16 | The saved message shows only after the server answers | Pass | `web/src/PendingFeedback.test.tsx` "%s: the saved message of %s shows only after the server answers", row AT-136.16 (Move to). Added by packet 080 (PR #129) |
| AT-136.17 | The board shows the denied message | Pass | `web/src/Board.test.tsx` "a move answered with %i shows its reason and reloads the board" (403) |
| AT-136.18 | The board shows the conflict message | Pass | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" |
| AT-136.20 | A visible pending indicator shows on the board | Pass | Rerun on `9a86c0d` (2026-12-26, packet 128): Pass. Packet 105 (PR #170) removes the `test.fails` mark. The unchanged test passes in `make test`: `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits", row AT-136.20 (drag drop). Also `web/src/BoardPending.test.tsx` "%s board: a drop shows Saving. while it waits, and the 409 alert replaces it". Before (`66f6ed9`): Fail. `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits", row AT-136.20 (drag drop), is marked `test.fails`. The board shows no pending indicator while the drop waits (KX-07). Packet 080 (PR #129) |
| AT-136.21 | The saved message shows only after the server answers | Pass | `web/src/PendingFeedback.test.tsx` "%s: the saved message of %s shows only after the server answers", row AT-136.21 (drag drop). Added by packet 080 (PR #129) |
| AT-136.22 | The board shows the denied message | Pass | `web/src/BoardDrop.test.tsx` "a drop answered with %i %s restores the board" (403) |
| AT-136.23 | The board shows the conflict message | Pass | `web/src/BoardDrop.test.tsx` "a drop answered with %i %s restores the board" (409) |
| AT-136.24 | A visible pending indicator shows on the board | Pass | Rerun on `9a86c0d` (2026-12-26, packet 128): Pass. Packet 105 (PR #170) removes the `test.fails` mark. The unchanged test passes in `make test`: `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits", row AT-136.24 (reorder). Also `web/src/BoardPending.test.tsx` "%s board: a keyboard reorder shows Saving. while it waits, and the 403 alert replaces it". Before (`66f6ed9`): Fail. `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits", row AT-136.24 (reorder), is marked `test.fails`. The board shows no pending indicator while the reorder waits (KX-07). Packet 080 (PR #129) |
| AT-136.25 | The saved message shows only after the server answers | Pass | `web/src/PendingFeedback.test.tsx` "%s: the saved message of %s shows only after the server answers", row AT-136.25 (reorder). Added by packet 080 (PR #129) |
| AT-136.26 | The board shows the denied message | Pass | `web/src/BoardOrder.test.tsx` "a reorder answered with %i shows its reason and reloads the column" (403) |
| AT-136.27 | The board shows the conflict message | Pass | `web/src/BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" |
| AT-136.28 | The pending text Saving. no longer shows | Pass | `web/src/PendingFeedback.test.tsx` "AT-136.28, AT-136.3: a task-detail Save answered with %i replaces Saving. with the failure". Added by packet 080 (PR #129) |
| AT-136.3 | The failure state replaces the pending feedback | Pass | Rerun on `9a86c0d` (2026-12-26, packet 128): Pass. Packet 105 (PR #170) removes the `test.fails` mark. Both parts pass in `make test`. Board part: `web/src/PendingFeedback.test.tsx` "AT-136.3: a failed Move to replaces the pending indicator with the failure state". Also `web/src/BoardPending.test.tsx` "%s board: a Move to that fails on the network ends the pending state". Task-detail part: `web/src/PendingFeedback.test.tsx` "AT-136.28, AT-136.3: a task-detail Save answered with %i replaces Saving. with the failure". Before (`66f6ed9`): Fail. Board part: `web/src/PendingFeedback.test.tsx` "AT-136.3: a failed Move to replaces the pending indicator with the failure state" is marked `test.fails`. The board has no pending indicator to replace. Task-detail part passes: `web/src/PendingFeedback.test.tsx` "AT-136.28, AT-136.3: a task-detail Save answered with %i replaces Saving. with the failure". Packet 080 (PR #129) |
| AT-136.4 | The column shows the empty-column text | Pass | `web/src/BoardNarrow.test.tsx` "an empty column and a filtered empty column have different text on the narrow view" |
| AT-136.19 | The column shows a no-match text that differs from the empty-column text | Pass | `web/src/BoardNarrow.test.tsx` "an empty column and a filtered empty column have different text on the narrow view" |
| AT-136.5 | The denied message shows | Pass | `web/src/BoardNarrow.test.tsx` "a board answered with %i on the narrow view has its message and no selector" (403) |
| AT-136.6 | The loading-failure message shows | Pass | `web/src/BoardNarrow.test.tsx` "a board answered with %i on the narrow view has its message and no selector" (500) |
| AT-136.7 | The failure offers Try again | Pass | `web/src/Search.test.tsx` "a failure offers Try again" |
| AT-136.8 | Each moderated core journey completes without help | Deferred | Deferred (DEC-50.8). Manual session M6 of `docs/reviews/increment-2-manual-sessions.md`. Replacement gate: a moderated session before the pilot, in Increment 7 |
| AT-136.9 | No session finds a blocking accessibility fault with live updates | Manual pending | Answer (2026-12-26, DEC-57.1): Pass. David Tidey ran the M4 repeat of M7 with Windows Narrator in Microsoft Edge on Windows 11 (versions not recorded), on the demo on `a0fbc40`. No blocking accessibility fault. Rerun on `9a86c0d` (2026-12-26, packet 128): still Manual pending. The M4 repeat of M7 needs a screen reader, and no session ran after 2026-12-18. The three automated checks pass in `make e2e-dev` on `9a86c0d`: `e2e/tests/manual-m1-keyboard.spec.ts` "M7 (AT-136.9): the M1 journey by keyboard while user A changes the same board and task", `e2e/tests/manual-m2-pointer.spec.ts` "M7 (AT-136.9): the M2 journey by clicks while user A changes the same board and task" and `e2e/tests/manual-m4-live.spec.ts` "M4 (AT-31.7, AT-136.9): live changes of A never move the focus of B, never interrupt a drag and keep the typed text". They do not replace the screen reader session (DEC-50.8). Before (`66f6ed9`): Manual session M7 of `docs/reviews/increment-2-manual-sessions.md`. The M1 and M2 repeats passed on `8eb6ac7` on 2026-12-18. The M4 repeat is not run, because no screen reader was available (DEC-50.8). Two automated checks pass. `e2e/tests/manual-m1-keyboard.spec.ts` "M7 (AT-136.9): the M1 journey by keyboard while user A changes the same board and task", `e2e/tests/manual-m2-pointer.spec.ts` "M7 (AT-136.9): the M2 journey by clicks while user A changes the same board and task". They do not replace the screen reader session |
| AT-136.10 | The screens of the journeys follow the design-system item | Pass | Manual session M8 of `docs/reviews/increment-2-manual-sessions.md`, passed on `8eb6ac7` on 2026-12-18 (DEC-50.8) |
| AT-136.29 | The record states the number of participants | Deferred | Deferred (DEC-50.8). Manual session M9 of `docs/reviews/increment-2-manual-sessions.md`. Replacement gate: a moderated session before the pilot, in Increment 7 |
| AT-136.11 | The result meets the optimistic feedback target | Gap | Answer (2026-12-26, DEC-57.2): Deferred, with the Chromium part measured. DEC-57.2 defers the Firefox and Safari part with the four DEC-37.2 fields. Owner David Tidey. Replacement gate: the browser check of the pilot fleet in Increment 7 (DEC-47.7). A deferral is not automatic acceptance (DEC-37.2). Rerun on `9a86c0d` (2026-12-26, packet 128): Gap. Partial: packet 105 (PR #170) adds `e2e/tests/feedback-timing.spec.ts`. Its four tests pass in `make e2e-dev` on `9a86c0d`: `e2e/tests/feedback-timing.spec.ts` "AT-136.11: Move to, drag drop and keyboard reorder show pending feedback within 100 ms at 1280 CSS pixels", the same test at 375 CSS pixels, and `e2e/tests/feedback-timing.spec.ts` "AT-136.11: the task-detail Save shows Saving. within 100 ms at 1280 CSS pixels" and at 375 CSS pixels. Five samples for each action and size, in Chromium. Each sample is an upper bound, the second frame after the feedback showed. Highest sample of each action: Move to 30.2 ms (1280) and 30.0 ms (375). Drag drop 28.8 ms and 26.8 ms. Keyboard reorder 27.3 ms and 23.5 ms. Task-detail Save 29.6 ms and 32.0 ms. Every one of the 40 samples meets the UX-01 target of 100 ms. The result covers Chromium only. UX-01 applies the target "on the supported browsers and devices" of 04, section 6.2: Edge, Chrome, Firefox, Safari, Firefox ESR and mobile Safari and Chrome. A partial test is no evidence (DEC-50.7). No DEC defers the other browsers. The catalogue lists the case as MANUAL. The review record, section 11.4, gives the item. Before (`66f6ed9`): Gap. No test. Packet 080 (PR #129) names it a deferral candidate: three of the four board actions show no pending feedback to time. No DEC defers it |

### AT-137 Display-ID lookup and CSV identifier

Counts on `9a86c0d` (rerun, packet 128): Pass 12, Deferred 1. Total 13. On `66f6ed9`: Pass 12, Gap 1. Total 13. On `9f15750`: Pass 11, Gap 2. Total 13.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-137.1 | The results hold task display IDs only | Pass | `api/tests/test_search_api.py::test_task_prefix_scope` |
| AT-137.10 | The exact match is first | Pass | `api/tests/test_search_api.py::test_task_prefix_scope` |
| AT-137.2 | The results hold the tasks whose display ID starts with it | Pass | `api/tests/test_search_api.py::test_task_id_prefix` |
| AT-137.3 | The results hold projects only | Pass | `api/tests/test_search_api.py::test_project_prefix_scope` |
| AT-137.13 | The exact match is first | Pass | `api/tests/test_search_api.py::test_project_prefix_scope` |
| AT-137.4 | The results hold the task and project numbers and the title or name matches | Pass | `api/tests/test_search_api.py::test_number_alone_order` |
| AT-137.11 | The results are in the FND-01 order | Pass | `api/tests/test_search_api.py::test_number_alone_order` |
| AT-137.5 | Records whose title holds the term as text match | Pass | `api/tests/test_search_api.py::test_text_and_ri_terms` |
| AT-137.12 | No risk/issue is in the results | Deferred | Rerun on `9a86c0d` (2026-12-26, packet 128): Deferred (DEC-54.1). Owner David Tidey. Reason: no risk/issue record exists before Increment 4. Replacement gate: the Increment 4 packet that adds risk/issue records runs AT-137.12, and Increment 4 acceptance checks it. A deferral is not automatic acceptance (DEC-37.2). Before (`66f6ed9`): Gap. Partial: `api/tests/test_search_api.py::test_text_and_ri_terms` shows the text matches, but main has no risk/issue record to leave out. Packet 078 (PR #127) names it a deferral candidate (risks and issues come in Increment 4). No DEC defers it |
| AT-137.6 | The canonical ID matches nothing | Pass | `api/tests/test_search_api.py::test_canonical_id_not_a_term`, `api/tests/test_search_terms.py::test_uuid_term_matches_nothing` |
| AT-137.7 | The two responses are the same | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-137.8 | No field shows a sequence position or how many numbers were issued | Pass | `api/tests/test_search_api.py::test_no_sequence_disclosure` |
| AT-137.9 | The cursor shows no sequence position and no count of issued numbers | Pass | `api/tests/test_search_api.py::test_at137_9_cursor_holds_no_sequence_position`. Added by packet 078 (PR #127) |

### AT-139 Reorder actions and cross-column drops while sorted

Counts on `66f6ed9`: Pass 7. Total 7. On `9f15750`: Pass 7. Total 7.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-139.1 | Move up, Move down, Move to top and Move to bottom are off | Pass | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" |
| AT-139.2 | The card is at the bottom of the destination column on that board | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`, `web/src/BoardDrop.test.tsx` "a sorted drop in another column sends no drop position" |
| AT-139.3 | The card is at the bottom of the destination column on that board | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`, `web/src/BoardOrder.test.tsx` "Move to while sorted, then a cleared sort shows the card at the bottom". Added by packet 049 (updated) |
| AT-139.7 | The card is at the bottom of the destination column in the team order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`. Added by packet 049 (updated) |
| AT-139.4 | The card is at the bottom of the destination column in the team order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` |
| AT-139.5 | The moved card is at the bottom of its new column in the manual order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` |
| AT-139.6 | The moved card is at the bottom of its new column in the manual order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`, `web/src/BoardOrder.test.tsx` "Move to while sorted, then a cleared sort shows the card at the bottom". Added by packet 049 (updated) |

### AT-15 Removal of access routes

Counts on `66f6ed9`: Pass 7. Total 7. On `9f15750`: Pass 5, Gap 2. Total 7.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-15.1 | The project stays readable | Pass | `api/tests/test_access_changes.py::test_removing_routes` |
| AT-15.2 | The next project read is denied | Pass | `api/tests/test_access_changes.py::test_removing_routes` |
| AT-15.7 | The project is absent | Pass | `api/tests/test_access_changes.py::test_removing_routes` |
| AT-15.3 | The task stays readable | Pass | `api/tests/test_gap_access_api.py::test_at15_3_6_one_of_two_routes_removed`. Added by packet 078 (PR #127) |
| AT-15.6 | The task stays writable | Pass | `api/tests/test_gap_access_api.py::test_at15_3_6_one_of_two_routes_removed`. Added by packet 078 (PR #127) |
| AT-15.4 | The read gets 404 | Pass | `api/tests/test_project_link_access.py::test_at106_grant_removal` |
| AT-15.5 | The move gets 404 | Pass | `api/tests/test_task_move_api.py::test_access_loss_applies_next_request` |

### AT-16 Ungranted user and restricted tasks

Counts on `66f6ed9`: Pass 7. Total 7. On `9f15750`: Pass 7. Total 7.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-16.1 | The task is absent from each of them | Pass | `api/tests/test_my_tasks_api.py::test_scope` |
| AT-16.2 | The task is absent | Pass | `api/tests/test_my_tasks_api.py::test_lost_access` |
| AT-16.3 | The read is denied | Pass | `api/tests/test_task_create_assignees_api.py::test_create_assignment_gives_no_access` |
| AT-16.7 | The result is the same as for a missing display ID | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-16.6 | The read gets the missing-task answer | Pass | `api/tests/test_project_link_api.py::test_destination_visibility_applies` |
| AT-16.5 | The Platform member is absent from the list | Pass | `api/tests/test_board_filters_api.py::test_people_list` |
| AT-16.4 | The request gets 422 `invalid_reference` | Pass | `api/tests/test_task_create_assignees_api.py::test_create_ineligible_assignee` |

### AT-17 Task project-link authority

Counts on `66f6ed9`: Pass 5. Total 5. On `9f15750`: Pass 5. Total 5.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-17.1 | The change is denied | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.2 | The change succeeds | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.3 | The change succeeds | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.4 | The change is denied | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.5 | The change succeeds | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |

### AT-18 Permitted project-link change

Counts on `9a86c0d` (rerun, packet 128): Pass 6. Total 6. On `66f6ed9`: Pass 5, Gap 1. Total 6. On `9f15750`: Pass 6. Total 6.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-18.1 | The task keeps its identity, that is the same ID and display ID | Pass | `api/tests/test_project_link_api.py::test_identity_and_history_kept` |
| AT-18.5 | The task keeps its activity | Pass | `api/tests/test_project_link_api.py::test_identity_and_history_kept` |
| AT-18.2 | The read is denied, because destination visibility applies | Pass | `api/tests/test_project_link_api.py::test_destination_visibility_applies` |
| AT-18.6 | The read succeeds | Pass | `api/tests/test_project_link_api.py::test_destination_visibility_applies` |
| AT-18.3 | The same authorisation answers as the link endpoint apply | Pass | `api/tests/test_project_link_api.py::test_general_update_same_answers` |
| AT-18.4 | The link check applies to the whole update | Pass | Rerun on `9a86c0d` (2026-12-26, packet 128): Pass. DEC-54.2 states that the `422 link_with_detail_change` refusal meets AT-18.4, because no text change commits without the link check. The cited test passes in `make test` on `9a86c0d`, alone and in the full run: `api/tests/test_project_link_api.py::test_text_and_link_in_one_update`. It asserts the 422 for a Contributor and for the owner, and that nothing commits (updated). Before (`66f6ed9`): Gap. Changed rule: packet 077 (PR #131, spec 065, round 3) refuses every general update with a link change and a text change. The answer is `422 link_with_detail_change`, before the link check. `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` now proves this refusal for a Contributor and for the owner, and that nothing commits. It no longer proves that the link check applies to the whole update. `docs/reviews/increment-2-acceptance.md`, section 8, gives the item (updated) |

### AT-22 Viewer at first admission

Counts on `66f6ed9`: Pass 5. Total 5. On `9f15750`: Pass 1, Gap 4. Total 5.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-22.1 | The create succeeds | Pass | `api/tests/test_users_api.py::test_role_change_grants_contributor` |
| AT-22.2 | The memberships are the same as before the promotion | Pass | `api/tests/test_gap_access_api.py::test_at22_2_promotion_keeps_memberships`. Added by packet 078 (PR #127) |
| AT-22.3 | The read gets 404 | Pass | `api/tests/test_gap_access_api.py::test_at22_3_promotion_gives_no_restricted_project`. Added by packet 078 (PR #127) |
| AT-22.4 | Each request is denied | Pass | `api/tests/test_gap_access_api.py::test_at22_4_promoted_viewer_gets_no_administration`. Added by packet 078 (PR #127) |
| AT-22.5 | The screen confirms the new role | Pass | `web/src/AdminUsers.test.tsx` "AT-22.5: saving Contributor for a Portfolio viewer confirms the new role". Added by packet 078 (PR #127) |

### AT-24 Local permission changes and suspension

Counts on `66f6ed9`: Pass 9. Total 9. On `9f15750`: Pass 9. Total 9.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-24.1 | The next check uses the new membership | Pass | `api/tests/test_memberships_api.py::test_member_viewer_stays_viewer` |
| AT-24.2 | The next check denies the access that it gave | Pass | `api/tests/test_memberships_api.py::test_remove_member` |
| AT-24.3 | The next request uses the new role | Pass | `api/tests/test_users_api.py::test_role_change` |
| AT-24.9 | The read gets 404 | Pass | `api/tests/test_team_writes_api.py::test_retire_team` |
| AT-24.4 | The read gets 404, because the assignment does not restore access | Pass | `api/tests/test_task_create_assignees_api.py::test_create_assignment_gives_no_access` |
| AT-24.8 | The task is absent | Pass | `api/tests/test_my_tasks_api.py::test_lost_access` |
| AT-24.5 | The request is denied | Pass | `api/tests/test_users_api.py::test_suspend` |
| AT-24.6 | No session is established | Pass | `api/tests/test_sign_in.py::test_suspended_user_refused_without_session` |
| AT-24.7 | The profile stays suspended | Pass | `api/tests/test_sign_in.py::test_suspended_user_refused_without_session` |

### AT-38 Viewer is read-only

Counts on `66f6ed9`: Pass 11. Total 11. On `9f15750`: Pass 9, Gap 2. Total 11.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-38.1 | The read succeeds | Pass | `api/tests/test_projects_api.py::test_viewer_reads_project_detail` |
| AT-38.2 | The request is denied | Pass | `api/tests/test_project_create_api.py::test_viewer_cannot_create` |
| AT-38.3 | The request is denied | Pass | `api/tests/test_task_create_api.py::test_viewer_cannot_create` |
| AT-38.4 | Each request gets 404 | Pass | `api/tests/test_task_edit_denials.py::test_not_readable` |
| AT-38.5 | The request gets 404 | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-38.8 | The request gets 404 | Pass | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` |
| AT-38.9 | The request gets 404 | Pass | `api/tests/test_task_drop_api.py::test_denied_drop_is_not_found` |
| AT-38.10 | Each request gets the missing-task answer | Pass | `api/tests/test_project_link_denials.py::test_denials_match_missing_task` |
| AT-38.11 | The request gets 404 | Pass | `api/tests/test_gap_task_writes_api.py::test_at38_11_viewer_team_change_is_not_found`. Added by packet 078 (PR #127) |
| AT-38.6 | Each request is denied | Pass | `api/tests/test_admin_denials.py::test_non_administrators_denied` |
| AT-38.7 | The request gets 404 | Pass | `api/tests/test_gap_task_writes_api.py::test_at38_7_at41_4_viewer_task_read_is_not_found`. Added by packet 078 (PR #127) |

### AT-39 Grants do not confer Contributor

Counts on `66f6ed9`: Pass 5. Total 5. On `9f15750`: Pass 5. Total 5.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-39.1 | The user stays a Portfolio viewer | Pass | `api/tests/test_memberships_api.py::test_member_viewer_stays_viewer` |
| AT-39.2 | The request is denied | Pass | `api/tests/test_board_api.py::test_viewer_board_denied` |
| AT-39.4 | The request gets 403 | Pass | `api/tests/test_task_create_api.py::test_viewer_cannot_create` |
| AT-39.5 | The request gets 404 | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-39.3 | The next write is denied | Pass | `api/tests/test_users_api.py::test_role_change`, `api/tests/test_project_create_api.py::test_downgraded_owner_cannot_create` |

### AT-41 Viewer task counts without details

Counts on `66f6ed9`: Pass 11. Total 11. On `9f15750`: Pass 10, Gap 1. Total 11.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-41.1 | The task counts of each column are correct | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts` |
| AT-41.2 | The answer holds no task display ID | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts` |
| AT-41.3 | The request is denied | Pass | `api/tests/test_board_api.py::test_viewer_board_denied` |
| AT-41.4 | The request gets 404 | Pass | `api/tests/test_gap_task_writes_api.py::test_at38_7_at41_4_viewer_task_read_is_not_found`. Added by packet 078 (PR #127) |
| AT-41.5 | The request is denied | Pass | `api/tests/test_task_activity_api.py::test_activity_not_readable` |
| AT-41.6 | The restricted project is absent from the list | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts`, `api/tests/test_task_selectors.py::test_counted_project_tasks` |
| AT-41.7 | The counts hold nothing of the restricted project | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts`, `api/tests/test_task_selectors.py::test_counted_project_tasks` |
| AT-41.8 | The answer is the same as for a missing project | Pass | `api/tests/test_projects_api.py::test_invisible_project_same_as_missing` |
| AT-41.9 | The request gets 403 | Pass | `api/tests/test_my_tasks_api.py::test_viewer_forbidden` |
| AT-41.10 | The result is empty | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-41.11 | The project is absent from the results | Pass | `api/tests/test_search_api.py::test_empty_suffix_lists_the_type` |

### AT-83 Viewer live subscriptions

Counts on `66f6ed9`: Pass 3. Total 3. On `9f15750`: Pass 3. Total 3.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-83.1 | The subscription is denied with the answer for a missing record | Pass | `api/tests/test_live_subscribe.py::test_denial_is_not_found` |
| AT-83.2 | The subscription is denied with the answer for a missing record | Pass | `api/tests/test_live_subscribe.py::test_denial_is_not_found` |
| AT-83.3 | The two denials are the same bytes | Pass | `api/tests/test_live_subscribe.py::test_hidden_equals_missing` |

### AT-86 Operational task live events

Counts on `66f6ed9`: Pass 3. Total 3. On `9f15750`: Pass 3. Total 3.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-86.1 | Only Contributor members of the responsible team and administrators receive the event | Pass | `api/tests/test_live_access_change.py::test_operational_task_recipients` |
| AT-86.2 | No frame names the task | Pass | `api/tests/test_live_access_change.py::test_operational_task_recipients` |
| AT-86.3 | No event carries a team label or a field value | Pass | `api/tests/test_live_access_change.py::test_team_change` |

### AT-88 Subscription closure on access loss

Counts on `66f6ed9`: Pass 9. Total 9. On `9f15750`: Pass 3, Gap 6. Total 9.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-88.1 | The server closes the subscription | Pass | `api/tests/test_live_access_change.py::test_membership_removal_closes` |
| AT-88.2 | The server closes the subscription | Pass | `api/tests/test_live_i2_gap_access.py::test_at88_2_at88_8_downgrade_closes_restricted_board`. Added by packet 080 (PR #129) |
| AT-88.3 | The server closes the connection | Pass | `api/tests/test_live_i2_gap_access.py::test_at88_3_at88_9_suspension_closes_connection_on_restricted_board`. Added by packet 080 (PR #129) |
| AT-88.4 | The closure comes within 5 seconds | Pass | `api/tests/test_live_i2_gap_access.py::test_at88_4_membership_removal_closes_within_5s_of_commit`. Added by packet 080 (PR #129) |
| AT-88.8 | The closure comes within 5 seconds | Pass | `api/tests/test_live_i2_gap_access.py::test_at88_2_at88_8_downgrade_closes_restricted_board`. Added by packet 080 (PR #129) |
| AT-88.9 | The closure comes within 5 seconds | Pass | `api/tests/test_live_i2_gap_access.py::test_at88_3_at88_9_suspension_closes_connection_on_restricted_board`. Added by packet 080 (PR #129) |
| AT-88.5 | No frame checked under the old authority arrives | Pass | `api/tests/test_live_i2_gap_access.py::test_at88_5_frame_checked_under_old_authority_not_handed_over`. Added by packet 080 (PR #129) |
| AT-88.6 | The client shows a non-disclosing message | Pass | `web/src/BoardLive.test.tsx` "subscription.closed purges the board at once and the reload shows the denial". Added by packet 029 (updated) |
| AT-88.7 | The subscription stays open | Pass | `api/tests/test_live_access_change.py::test_remaining_route_keeps` |

### AT-89 Live connection and session deadlines

Counts on `66f6ed9`: Pass 8. Total 8. On `9f15750`: Pass 5, Gap 3. Total 8.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-89.1 | The server closes the connection at the deadline | Pass | `api/tests/test_live_deadlines.py::test_idle_deadline` |
| AT-89.2 | The server closes the connection at the deadline | Pass | `api/tests/test_live_i2_gap_deadlines.py::test_at89_2_idle_deadline_closes_while_event_frames_flow`. Added by packet 080 (PR #129) |
| AT-89.3 | The server closes the connection | Pass | `api/tests/test_live_deadlines.py::test_absolute_deadline` |
| AT-89.6 | The server closes the connection at the deadline | Pass | `api/tests/test_live_i2_gap_deadlines.py::test_at89_6_absolute_deadline_closes_while_event_frames_flow`. Added by packet 080 (PR #129) |
| AT-89.4 | The server closes the connection | Pass | `api/tests/test_live_session_end.py::test_sign_out_closes` |
| AT-89.7 | The server closes the connection with `session_ended` | Pass | `api/tests/test_live_at102.py::test_sign_out_first_stops_frame` |
| AT-89.5 | The server closes the connection | Pass | `api/tests/test_live_session_end.py::test_suspension_closes` |
| AT-89.8 | The server closes the connection | Pass | `api/tests/test_live_i2_gap_deadlines.py::test_at89_8_suspension_closes_while_event_frames_flow`. Added by packet 080 (PR #129) |

### AT-90 No replay after access loss

Counts on `66f6ed9`: Pass 5. Total 5. On `9f15750`: Pass 2, Gap 3. Total 5.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-90.1 | The server replays no event | Pass | `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` |
| AT-90.2 | The answer is the non-disclosing not-found answer | Pass | `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` |
| AT-90.5 | The answer is the 404 not-found answer | Pass | `api/tests/test_live_i2_gap_access.py::test_at90_5_lost_board_answer_is_the_not_found_answer`. Added by packet 080 (PR #129) |
| AT-90.3 | The client refetches its open views | Pass | `web/src/LiveGap.test.tsx` "AT-90.3, AT-90.4: a reconnect after access loss refetches the board and the task page, and no project data shows". Added by packet 080 (PR #129) |
| AT-90.4 | No data of that project shows | Pass | `web/src/LiveGap.test.tsx` "AT-90.3, AT-90.4: a reconnect after access loss refetches the board and the task page, and no project data shows". Added by packet 080 (PR #129) |

### AT-92 Reorder denial and restricted-board reorder

Counts on `66f6ed9`: Pass 13. Total 13. On `9f15750`: Pass 11, Gap 2. Total 13.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-92.1 | The request is denied | Pass | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` |
| AT-92.9 | No order changes | Pass | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` |
| AT-92.2 | Each request is denied | Pass | `api/tests/test_live_at92.py::test_viewer_reorder_moves` |
| AT-92.10 | No order changes | Pass | `api/tests/test_live_at92.py::test_viewer_reorder_moves` |
| AT-92.3 | The request is denied | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-92.11 | The card does not move | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-92.4 | The reorder succeeds | Pass | `api/tests/test_task_reorder_api.py::test_who_reorders` |
| AT-92.5 | The Contributor receives no reorder frame | Pass | `api/tests/test_live_frames.py::test_reorder_frame_and_hidden_reorder` |
| AT-92.6 | The order in the answer does not change | Pass | `api/tests/test_live_at92.py::test_ungranted_reads_unchanged` |
| AT-92.12 | The answer holds no hidden card, position or count | Pass | `api/tests/test_gap_order_api.py::test_at92_12_reload_holds_no_hidden_card_position_or_count`. Added by packet 078 (PR #127) |
| AT-92.13 | The subscription is denied with the answer for a missing record | Pass | `api/tests/test_live_subscribe.py::test_denial_is_not_found` (the `contributor` and `board(PRIVATE)` case) |
| AT-92.7 | No frame or answer holds a rank value | Pass | `api/tests/test_live_frames.py::test_reorder_frame_and_hidden_reorder`, `api/tests/test_demo_slice.py::test_no_rank_in_any_response` |
| AT-92.8 | The answer is the same as for a missing neighbour | Pass | `api/tests/test_gap_order_api.py::test_at92_8_hidden_neighbour_same_as_missing`. Added by packet 078 (PR #127) |

### AT-100 No client sequence on live frames

Counts on `66f6ed9`: Pass 3. Total 3. On `9f15750`: Pass 2, Gap 1. Total 3.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-100.1 | The watchers receive the same frames in both runs | Pass | `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` |
| AT-100.2 | The refetches return the same data in both runs | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at100_2_refetches_match_with_detail_revision`. Added by packet 080 (PR #129) |
| AT-100.3 | No frame carries a sequence, a resume token, a count, a field value or the disclosure revision | Pass | `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` |

### AT-102 Revocation during hand-off

Counts on `66f6ed9`: Pass 11. Total 11. On `9f15750`: Pass 4, Gap 7. Total 11.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-102.1 | No event under the old authority is handed over | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at102_1_at102_8_revocation_after_first_check`. Added by packet 080 (PR #129) |
| AT-102.2 | Only the frame handed over before the commit arrives | Pass | `api/tests/test_live_at102.py::test_point1_hand_off_first` |
| AT-102.3 | No queued event under the old authority is handed over | Pass | `api/tests/test_live_at102.py::test_point2_queued_events` |
| AT-102.11 | No queued frame leaves on the strength of its earlier revision | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at102_11_queued_frames_get_no_grace_from_old_revision`. Added by packet 080 (PR #129) |
| AT-102.4 | No event under the old authority is handed over | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at102_4_at102_10_event_during_stopped_fan_out`. Added by packet 080 (PR #129) |
| AT-102.5 | The frame is not handed over | Pass | `api/tests/test_live_at102.py::test_sign_out_first_stops_frame` |
| AT-102.6 | The sign-out waits for the hand-off | Pass | `api/tests/test_live_at102.py::test_hand_off_first_sign_out_waits` |
| AT-102.7 | The closure comes within 5 seconds | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at102_7_stalled_examination_closes_within_5s_of_commit`. Added by packet 080 (PR #129) |
| AT-102.8 | The closure comes within 5 seconds | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at102_1_at102_8_revocation_after_first_check`. Added by packet 080 (PR #129) |
| AT-102.9 | The closure comes within 5 seconds | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at102_9_queued_events_close_within_5s_of_commit`. Added by packet 080 (PR #129) |
| AT-102.10 | The closure comes within 5 seconds | Pass | `api/tests/test_live_i2_gap_handoff.py::test_at102_4_at102_10_event_during_stopped_fan_out`. Added by packet 080 (PR #129) |

### AT-105 Project-link attach and visibility confirmation

Counts on `66f6ed9`: Pass 4. Total 4. On `9f15750`: Pass 4. Total 4.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-105.1 | The request gets the answer for a missing task | Pass | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` |
| AT-105.2 | The request gets the answer for a missing task | Pass | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` |
| AT-105.3 | The change succeeds | Pass | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` |
| AT-105.4 | The confirmation shows the description that becomes visible to readers of B | Pass | `api/tests/test_project_link_options.py::test_restricted_to_organisation_choice`, `web/src/TaskProjectLink.test.tsx` "the confirmation shows what becomes visible" |

### AT-106 Write authority under concurrent revocation

Counts on `66f6ed9`: Pass 12. Total 12. On `9f15750`: Pass 10, Gap 2. Total 12.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-106.1 | The move is rejected | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.10 | Nothing of the move commits | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.2 | The move stays committed | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.3 | The request is denied | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.4 | The move is rejected | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.11 | Nothing of the move commits | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.5 | The move stays committed | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.6 | The request is denied | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.7 | The move is rejected | Pass | `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit`. The paired grant write of DEC-50.6. Added by packet 078 (PR #127) |
| AT-106.12 | Nothing of the move commits | Pass | `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit`. The paired grant write of DEC-50.6. Added by packet 078 (PR #127) |
| AT-106.8 | The move commits | Pass | `api/tests/test_project_link_access.py::test_at106_grant_removal` |
| AT-106.9 | The read gets 404 | Pass | `api/tests/test_project_link_access.py::test_at106_grant_removal` |

### AT-107 Client purge on partial access loss

Counts on `66f6ed9`: Pass 9. Total 9. On `9f15750`: Pass 2, Gap 7. Total 9.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-107.1 | The control names only the affected view | Pass | `api/tests/test_live_i2_gap_access.py::test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control`. Added by packet 080 (PR #129) |
| AT-107.6 | The control carries no disclosure revision | Pass | `api/tests/test_live_i2_gap_access.py::test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control`. Added by packet 080 (PR #129) |
| AT-107.8 | Each connection receives the purge control | Pass | `api/tests/test_live_i2_gap_access.py::test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control`. Added by packet 080 (PR #129) |
| AT-107.2 | Both tabs remove every R card and value from views, caches and stored query data | Pass | `web/src/LiveGapTabs.test.tsx` "AT-107.2: both tabs remove every R card and value from the views and the stored query data, and the browser storage gets no R value". Added by packet 080 (PR #129) |
| AT-107.9 | Both tabs refetch their open views | Pass | `web/src/LiveGapTabs.test.tsx` "AT-107.9: both tabs refetch their open views after the purge control". Added by packet 080 (PR #129) |
| AT-107.3 | The drag is cancelled | Pass | `web/src/LiveGapTabs.test.tsx` "AT-107.3: the purge control cancels the drag on the R task". Added by packet 080 (PR #129) |
| AT-107.4 | The editor shows no R data | Pass | `web/src/LiveGapTabs.test.tsx` "AT-107.4: the editor on another R task shows no R data after the purge control". Added by packet 080 (PR #129) |
| AT-107.5 | The user receives no purge control | Pass | `api/tests/test_live_access_change.py::test_no_refetch_without_difference` |
| AT-107.7 | After the refetch, the view holds no R card or value | Pass | `web/src/BoardLive.test.tsx` "view.refetch drops the queued reloads, purges the board and keeps only what the reload returns". Added by packet 029 (updated) |

### AT-108 Browser state after sign-out and account switch

Counts on `66f6ed9`: Pass 39, Deferred 1. Total 40. On `9f15750`: Pass 23, Gap 17. Total 40.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-108.1 | Tab one clears the signed-in state before it renders | Pass | `e2e/tests/at108-first-frame.spec.ts` "sign-out: tab one before its first render, tab two before its first frame (AT-108)", `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.1: the own sign-out clears storage and history state before the first render", `web/src/AppFirstRender.test.tsx` "AT-108.1: the own sign-out clears the Cache Storage before the first render", `web/src/AppFirstRender.test.tsx` "AT-108.1: the own sign-out on a task page renders nothing before the purge". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.14 | Tab two clears its session storage | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.16 | Tab two shows the signed-out view | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.17 | Tab two holds no board return state of A | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.18 | Local storage and Cache Storage hold no entry of A | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.19 | The history state of each background tab holds no data of A before its first frame | Pass | `e2e/tests/at108-first-frame.spec.ts` "sign-out: tab one before its first render, tab two before its first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.19, AT-108.36: the session signal of another tab clears before the first render". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.20 | No cached page or Cache Storage entry of A reaches a frame of a background tab | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 strict frame check (updated) |
| AT-108.21 | The history state of each background tab holds no data of A before its first frame | Pass | `e2e/tests/at108-first-frame.spec.ts` "account switch: both tabs of A before their first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.21, AT-108.24, AT-108.38, AT-108.40: a 4001 live close clears before the first render". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.22 | No cached page or Cache Storage entry of A reaches a frame of a background tab | Pass | `e2e/tests/at108-account-switch-gap.spec.ts` "account switch: no frame of a background tab shows the filter or the cached page of A (AT-108.22, AT-108.23)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 080 (PR #129) |
| AT-108.23 | No frame of a background tab shows stored query data of A | Pass | `e2e/tests/at108-account-switch-gap.spec.ts` "account switch: no frame of a background tab shows the filter or the cached page of A (AT-108.22, AT-108.23)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 080 (PR #129) |
| AT-108.24 | The history state of each background tab holds no data of A before its first frame | Pass | `e2e/tests/at108-first-frame.spec.ts` "session expiry: both tabs of A before their first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.21, AT-108.24, AT-108.38, AT-108.40: a 4001 live close clears before the first render". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.25 | No cached page or Cache Storage entry of A reaches a frame of a background tab | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 strict frame check (updated) |
| AT-108.26 | No frame of a background tab shows stored query data of A | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 strict frame check (updated) |
| AT-108.35 | Each background tab clears its cached pages before it renders anything | Pass | `e2e/tests/at108-first-frame.spec.ts` "sign-out: tab one before its first render, tab two before its first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.35: the session signal of another tab clears the Cache Storage before the first render", `web/src/AppFirstRender.test.tsx` "AT-108.35, AT-108.36: the session signal of another tab on a task page renders nothing before the purge". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.36 | Each background tab clears its stored query data before it renders anything | Pass | `e2e/tests/at108-first-frame.spec.ts` "sign-out: tab one before its first render, tab two before its first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.19, AT-108.36: the session signal of another tab clears before the first render", `web/src/AppFirstRender.test.tsx` "AT-108.35, AT-108.36: the session signal of another tab on a task page renders nothing before the purge". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.37 | Each background tab clears its cached pages before it renders anything | Pass | `e2e/tests/at108-first-frame.spec.ts` "account switch: both tabs of A before their first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.37, AT-108.39: a 4001 live close clears the Cache Storage before the first render", `web/src/AppFirstRender.test.tsx` "AT-108.37, AT-108.38: a 4001 live close on a task page renders nothing before the purge", `web/src/AppFirstRender.test.tsx` "AT-108.37, AT-108.38: an account switch on a task page renders nothing before the purge". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.38 | Each background tab clears its stored query data before it renders anything | Pass | `e2e/tests/at108-first-frame.spec.ts` "account switch: both tabs of A before their first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.21, AT-108.24, AT-108.38, AT-108.40: a 4001 live close clears before the first render", `web/src/AppFirstRender.test.tsx` "AT-108.37, AT-108.38: a 4001 live close on a task page renders nothing before the purge", `web/src/AppFirstRender.test.tsx` "AT-108.37, AT-108.38: an account switch on a task page renders nothing before the purge". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.39 | Each background tab clears its cached pages before it renders anything | Pass | `e2e/tests/at108-first-frame.spec.ts` "session expiry: both tabs of A before their first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.37, AT-108.39: a 4001 live close clears the Cache Storage before the first render", `web/src/AppFirstRender.test.tsx` "AT-108 session expiry: a screen 401 on a task page renders nothing before the purge". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.40 | Each background tab clears its stored query data before it renders anything | Pass | `e2e/tests/at108-first-frame.spec.ts` "session expiry: both tabs of A before their first frame (AT-108)", `web/src/AppFirstRender.test.tsx` "AT-108.21, AT-108.24, AT-108.38, AT-108.40: a 4001 live close clears before the first render". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packets 071 (PR #123), 073 (PR #130) and 085 (PR #137) (DEC-50.9) |
| AT-108.15 | No frame of tab two shows data of A | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029. The strict check runs before tab two gets the focus (updated) |
| AT-108.2 | No data of A shows | Pass | `e2e/tests/at108-back-forward.spec.ts` "Back and Forward after sign-out, and for the next user, show no data of A (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.3 | No data of A shows | Pass | `e2e/tests/at108-restored-tab.spec.ts` "a tab restored from the back-forward cache shows no data of A (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.4 | Only the fresh screen of B shows | Pass | `web/src/App.test.tsx` "a resumed tab that finds another user shows only the fresh screen of that user" |
| AT-108.31 | The sign-in link shows | Pass | `web/src/App.test.tsx` "a resumed tab that finds no session shows the sign-in link and empty storage" |
| AT-108.34 | The browser storage is empty | Pass | `web/src/LiveGapTabs.test.tsx` "AT-108.34: a resumed tab that finds no session leaves the browser storage empty". Added by packet 080 (PR #129) |
| AT-108.32 | No seeded entry of A remains | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.33 | No entry of A remains | Deferred | Deferred (DEC-50.10). The application stores no shared data in the browser. Replacement gate: the first packet that stores shared data in the browser adds the purge and this test |
| AT-108.5 | No URL or history entry holds a name, title or field value | Pass | `e2e/tests/at108-account-switch-gap.spec.ts` "an account switch with a silent live channel keeps every address ID-only and every answer no-store (AT-108.5, AT-108.6)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 080 (PR #129) |
| AT-108.6 | Each answer carries `Cache-Control: no-store` | Pass | `e2e/tests/at108-account-switch-gap.spec.ts` "an account switch with a silent live channel keeps every address ID-only and every answer no-store (AT-108.5, AT-108.6)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 080 (PR #129) |
| AT-108.7 | No data of A shows | Pass | `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 strict frame check (updated) |
| AT-108.27 | No data of A shows | Pass | `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 strict frame check (updated) |
| AT-108.28 | No frame shows data of A | Pass | `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.8 | No signed-in data shows | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9`. Added by packet 029 strict frame check (updated) |
| AT-108.13 | The next action signs in again | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.29 | No data of A shows | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.30 | No frame shows data of A | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.9 | The purge clears the same state in both orders | Pass | `e2e/tests/at108-screen-signed-out.spec.ts` "a screen 401 and the /me 401 purge the same state: the screen 401 before the /me 401 (AT-108)", `e2e/tests/at108-screen-signed-out.spec.ts` "a screen 401 and the /me 401 purge the same state: the /me 401 before the screen 401 (AT-108)". The citation names the two titles of the parametrised test (updated). E2E run 51535966591 and `make e2e-dev` on `66f6ed9` |
| AT-108.10 | B does not get the stored choice of A | Pass | `web/src/BoardNarrowAccount.test.tsx` "a cold start as account B does not get the stored choice of account A" |
| AT-108.11 | Every stored choice of A is removed | Pass | `web/src/BoardNarrowAccount.test.tsx` "a cold start as account B on the project list removes every choice of account A" |
| AT-108.12 | No queued refetch runs after the session ends | Pass | `web/src/LiveGapTabs.test.tsx` "AT-108.12: after a sign-out in one of two live tabs, no queued refetch runs in either tab". Added by packet 080 (PR #129) |

### AT-110 Administrator bootstrap

Counts on `66f6ed9`: Pass 6. Total 6. On `9f15750`: Pass 5, Gap 1. Total 6.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-110.1 | The person is a Portfolio viewer only | Pass | `api/tests/test_operator.py::test_first_sign_in_without_admin_is_viewer` |
| AT-110.2 | The person is an administrator | Pass | `api/tests/test_operator.py::test_bootstrap_creates_administrator` |
| AT-110.3 | The audit records the run | Pass | `api/tests/test_operator.py::test_bootstrap_creates_administrator` |
| AT-110.4 | No second profile is created | Pass | `api/tests/test_operator.py::test_bootstrap_rerun_changes_nothing` |
| AT-110.5 | The second profile does not change | Pass | `api/tests/test_operator.py::test_at110_5_rerun_keeps_second_profile`. Added by packet 078 (PR #127) |
| AT-110.6 | The command is rejected | Pass | `api/tests/test_operator.py::test_bootstrap_refuses_other_issuer` |

### AT-111 Last-administrator recovery

Counts on `66f6ed9`: Pass 7. Total 7. Out of Increment 2: 1, not in the total. On `9f15750`: Pass 4, Gap 4. Total 8.

| Case | Expected outcome | State | Evidence on `66f6ed9` |
|---|---|---|---|
| AT-111.1 | The suspension succeeds at once, with no transfer step | Pass | `api/tests/test_users_api.py::test_suspend_administrators` |
| AT-111.2 | The service refuses with `409 last_administrator` | Pass | `api/tests/test_gap_admin_api.py::test_at111_2_7_suspend_then_refused_downgrade`. Added by packet 078 (PR #127) |
| AT-111.3 | The person is a Portfolio viewer only | Pass | `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended` |
| AT-111.4 | The command refuses the profile | Pass | `api/tests/test_operator.py::test_bootstrap_refuses_suspended_profile` |
| AT-111.5 | That person is an administrator | Pass | `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended` |
| AT-111.6 | The audit records the command run | Pass | `api/tests/test_operator.py::test_at111_6_audit_records_recovery_run`. Added by packet 078 (PR #127) |
| AT-111.7 | The audit records the suspension of B | Pass | `api/tests/test_gap_admin_api.py::test_at111_2_7_suspend_then_refused_downgrade`, `api/tests/test_gap_admin_api.py::test_at111_7_audit_counts_revoked_session`. Added by packet 078 (PR #127) |
| AT-111.8 | The audit records the downgrade of A | Out of Increment 2 | DEC-50.5: the refused downgrade writes no audit row (DEC-41.2), so AT-111.8 is not a case. Packet 074 (PR #124) revised the AT-111 P sentence |
