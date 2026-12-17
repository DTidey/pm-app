# Increment 2 catalogue run on the acceptance commit

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-catalogue-run.md` |
| **Packet** | 060 (`docs/specs/060-i2-acceptance-run.md`) |
| **Date** | 2026-12-17 |
| **Acceptance commit** | `9f15750` (merge of PR #111, packet 056) |
| **Catalogue** | `docs/acceptance/increment-2-catalogue.md` (packet 050, evidence at `dfc61a1`) |
| **Status** | Evidence for the approver. This record decides nothing |
| **Approver** | David Tidey (DEC-37.1) |

## 1. Purpose and scope

This record holds the run of the atomic Increment 2 catalogue on one acceptance commit (TEST-01, DEC-47.10).

- Each of the 442 child cases of the catalogue has one state in this record.
- The case texts stay in the catalogue. This record repeats the expected outcome of each case only to make the tables readable.
- `docs/reviews/increment-2-acceptance.md` uses these results for the parent tests, the gates and the items for the approver.
- This record decides nothing. It changes no requirement, marker, decision or test.

## 2. Acceptance commit and runs

The worktree of packet 060 started from `9f15750`. Packet 060 changes no code and no test, so each run on the worktree is a run on `9f15750`. Every run used throwaway containers. No run connected to `pm_app_dev`.

| Run | Command or source | Result |
|---|---|---|
| pytest | `make test` (with `UV_NO_SYNC=1`) | 3,826 passed, 0 failed, in 22 minutes |
| Vitest | `make test` | 956 passed in 41 files, 0 failed |
| Web build and the no-eval check | `make test` | The production build passed. "No eval or Function constructor in dist." |
| Playwright smoke test | `make e2e-dev` on port 28460, then `make e2e-clean` | 46 passed in 3.9 minutes, in 14 files. Cleanup complete |
| AT-130 measurement | `make measure-at130` | Run `f4ee35ef14fa`: Fail. AT-130.1 p95 1,171.8 ms over 1,000 ms, with a valid sample. Rerun `34d600c83bdb`: Pass, p95 862.2 ms. Each Playwright test passed in 3.6 to 3.7 minutes. Host load average about 5 on 4 CPUs. Cleanup complete |
| `E2E` workflow run 50048800750 | GitHub, on `9f15750` | Passed, as David reported on 2026-12-17. Packet 060 did not read it, because the run environment denies `gh` |
| `CI` workflow run 50048800568 | GitHub, on `9f15750` | Not read. It had no result when packet 060 started, and the run environment denies `gh` |

The test inventories of the commit hold 3,826 pytest tests, 688 Vitest titles in 41 files and 46 Playwright tests. A parametrised Vitest title runs once for each row, so Vitest ran 956 tests. A script checked that each test that this record cites is in these inventories.

## 3. State values

| State | Meaning |
|---|---|
| Pass | Every test that the case cites passed in the runs of section 2. A Playwright case cites `E2E` run 50048800750 (DEC-47.11) |
| Fail | A cited test or measurement failed in the runs of section 2 |
| Manual pending | A manual session that David runs: `docs/reviews/increment-2-manual-sessions.md` |
| Gap | No evidence on main for the whole expected outcome. "Partial:" names a test that proves a part. "Contradicting:" names a test that asserts another result. "Pending decision" names the catalogue question |
| Deferred | A decision moves the case to a later increment. The row cites the decision |

Rules of this run:

- 06, 03 and 07 decide each expected outcome. A test that proves less gives a Gap, never a Pass.
- No decision after the catalogue moves a case. So no case is Deferred. The catalogue, section 10, lists the parts that earlier decisions moved. Those parts have no case.
- A case that waits for a catalogue question (Q3 to Q6) is a Gap. No decision moves it yet.
- "(updated)" after the evidence marks a case whose evidence differs from the catalogue.
- A case fails when one run on the acceptance commit fails, also when a rerun passes. The record gives both runs.

## 4. Counts

### 4.1 Totals

| State | Cases |
|---|---|
| Pass | 321 |
| Fail | 1 |
| Manual pending | 9 |
| Gap | 111 |
| Deferred | 0 |
| **Total** | **442** |

### 4.2 Counts per parent, Increment 2 parts only

The counts cover the Increment 2 child cases of each parent. TEST-01 reports a parent as passed only when all its child cases pass. So the full parent verdict stays pending until the parts of later increments run.

| Parent | Pass | Fail | Manual pending | Gap | Deferred | Total |
|---|---|---|---|---|---|---|
| AT-01 | 5 | 0 | 0 | 2 | 0 | 7 |
| AT-05 | 8 | 0 | 0 | 0 | 0 | 8 |
| AT-06 | 3 | 0 | 0 | 0 | 0 | 3 |
| AT-07 | 8 | 0 | 0 | 1 | 0 | 9 |
| AT-13 | 4 | 0 | 0 | 0 | 0 | 4 |
| AT-28 | 8 | 0 | 0 | 3 | 0 | 11 |
| AT-31 | 5 | 0 | 4 | 0 | 0 | 9 |
| AT-37 | 10 | 0 | 0 | 1 | 0 | 11 |
| AT-62 | 14 | 0 | 0 | 6 | 0 | 20 |
| AT-63 | 7 | 0 | 0 | 0 | 0 | 7 |
| AT-64 | 11 | 0 | 0 | 2 | 0 | 13 |
| AT-65 | 7 | 0 | 0 | 2 | 0 | 9 |
| AT-66 | 6 | 0 | 0 | 1 | 0 | 7 |
| AT-95 | 10 | 0 | 0 | 4 | 0 | 14 |
| AT-96 | 10 | 0 | 0 | 3 | 0 | 13 |
| AT-97 | 10 | 0 | 0 | 3 | 0 | 13 |
| AT-98 | 12 | 0 | 0 | 3 | 0 | 15 |
| AT-130 | 10 | 1 | 0 | 3 | 0 | 14 |
| AT-133 | 3 | 0 | 0 | 3 | 0 | 6 |
| AT-136 | 14 | 0 | 5 | 10 | 0 | 29 |
| AT-137 | 11 | 0 | 0 | 2 | 0 | 13 |
| AT-139 | 7 | 0 | 0 | 0 | 0 | 7 |
| AT-15 | 5 | 0 | 0 | 2 | 0 | 7 |
| AT-16 | 7 | 0 | 0 | 0 | 0 | 7 |
| AT-17 | 5 | 0 | 0 | 0 | 0 | 5 |
| AT-18 | 6 | 0 | 0 | 0 | 0 | 6 |
| AT-22 | 1 | 0 | 0 | 4 | 0 | 5 |
| AT-24 | 9 | 0 | 0 | 0 | 0 | 9 |
| AT-38 | 9 | 0 | 0 | 2 | 0 | 11 |
| AT-39 | 5 | 0 | 0 | 0 | 0 | 5 |
| AT-41 | 10 | 0 | 0 | 1 | 0 | 11 |
| AT-83 | 3 | 0 | 0 | 0 | 0 | 3 |
| AT-86 | 3 | 0 | 0 | 0 | 0 | 3 |
| AT-88 | 3 | 0 | 0 | 6 | 0 | 9 |
| AT-89 | 5 | 0 | 0 | 3 | 0 | 8 |
| AT-90 | 2 | 0 | 0 | 3 | 0 | 5 |
| AT-92 | 11 | 0 | 0 | 2 | 0 | 13 |
| AT-100 | 2 | 0 | 0 | 1 | 0 | 3 |
| AT-102 | 4 | 0 | 0 | 7 | 0 | 11 |
| AT-105 | 4 | 0 | 0 | 0 | 0 | 4 |
| AT-106 | 10 | 0 | 0 | 2 | 0 | 12 |
| AT-107 | 2 | 0 | 0 | 7 | 0 | 9 |
| AT-108 | 23 | 0 | 0 | 17 | 0 | 40 |
| AT-110 | 5 | 0 | 0 | 1 | 0 | 6 |
| AT-111 | 4 | 0 | 0 | 4 | 0 | 8 |
| **Total** | **321** | **1** | **9** | **111** | **0** | **442** |

## 5. Gap cases by reason

| Reason | Count | Cases |
|---|---|---|
| Pending decision Q3 (catalogue, section 14) | 3 | AT-130.11, AT-130.12, AT-130.13 |
| Pending decision Q4 (catalogue, section 14) | 3 | AT-95.12, AT-95.13, AT-95.14 |
| Pending decision Q5 (catalogue, section 14) | 1 | AT-111.8 |
| Pending decision Q6 (catalogue, section 14) | 2 | AT-106.7, AT-106.12 |
| Accepted for now by PM-34 A (not a DEC) | 1 | AT-108.33 |
| AT-108 purge before the first frame or render (catalogue open item 11) | 9 | AT-108.19, AT-108.21, AT-108.24, AT-108.35, AT-108.36, AT-108.37, AT-108.38, AT-108.39, AT-108.40 |
| A test proves only a part, AT-01 | 2 | AT-01.7, AT-01.3 |
| A test proves only a part, AT-07 | 1 | AT-07.6 |
| A test proves only a part, AT-28 | 3 | AT-28.1, AT-28.7, AT-28.3 |
| A test proves only a part, AT-37 | 1 | AT-37.4 |
| A test proves only a part, AT-62 | 6 | AT-62.2, AT-62.4, AT-62.18, AT-62.10, AT-62.17, AT-62.13 |
| A test proves only a part, AT-64 | 2 | AT-64.8, AT-64.10 |
| A test proves only a part, AT-65 | 1 | AT-65.9 |
| A test proves only a part, AT-66 | 1 | AT-66.2 |
| A test proves only a part, AT-95 | 1 | AT-95.2 |
| A test proves only a part, AT-96 | 2 | AT-96.11, AT-96.5 |
| A test proves only a part, AT-97 | 3 | AT-97.1, AT-97.2, AT-97.11 |
| A test proves only a part, AT-98 | 3 | AT-98.5, AT-98.11, AT-98.13 |
| A test proves only a part, AT-133 | 3 | AT-133.2, AT-133.4, AT-133.6 |
| A test proves only a part, AT-136 | 9 | AT-136.2, AT-136.13, AT-136.16, AT-136.20, AT-136.21, AT-136.24, AT-136.25, AT-136.28, AT-136.3 |
| A test proves only a part, AT-137 | 1 | AT-137.12 |
| A test proves only a part, AT-22 | 2 | AT-22.4, AT-22.5 |
| A test proves only a part, AT-88 | 6 | AT-88.2, AT-88.3, AT-88.4, AT-88.8, AT-88.9, AT-88.5 |
| A test proves only a part, AT-89 | 3 | AT-89.2, AT-89.6, AT-89.8 |
| A test proves only a part, AT-90 | 3 | AT-90.5, AT-90.3, AT-90.4 |
| A test proves only a part, AT-92 | 1 | AT-92.12 |
| A test proves only a part, AT-100 | 1 | AT-100.2 |
| A test proves only a part, AT-102 | 7 | AT-102.1, AT-102.11, AT-102.4, AT-102.7, AT-102.8, AT-102.9, AT-102.10 |
| A test proves only a part, AT-107 | 7 | AT-107.1, AT-107.6, AT-107.8, AT-107.2, AT-107.9, AT-107.3, AT-107.4 |
| A test proves only a part, AT-108 | 7 | AT-108.1, AT-108.22, AT-108.23, AT-108.34, AT-108.5, AT-108.6, AT-108.12 |
| A test proves only a part, AT-111 | 2 | AT-111.2, AT-111.6 |
| No test on main, AT-65 | 1 | AT-65.6 |
| No test on main, AT-96 | 1 | AT-96.1 |
| No test on main, AT-136 | 1 | AT-136.11 |
| No test on main, AT-137 | 1 | AT-137.9 |
| No test on main, AT-15 | 2 | AT-15.3, AT-15.6 |
| No test on main, AT-22 | 2 | AT-22.2, AT-22.3 |
| No test on main, AT-38 | 2 | AT-38.11, AT-38.7 |
| No test on main, AT-41 | 1 | AT-41.4 |
| No test on main, AT-92 | 1 | AT-92.8 |
| No test on main, AT-110 | 1 | AT-110.5 |
| No test on main, AT-111 | 1 | AT-111.7 |
| **Total** | **111** | |

## 6. Changes to the planned evidence

- The catalogue cites main at `dfc61a1`. It named packets 029, 030, 032, 033 and 049 for 102 cases. Every one of these packets is on main now.
- Four read-only reviews mapped the 154 cases that cited a packet or a gap to the tests on `9f15750`. Each review read the test bodies, not only the titles.
- The packet 033 record gives the method of the measurement cases. Section 2 gives the two AT-130 runs on `9f15750`.
- AT-130.1 failed in the first run and passed in the rerun. `docs/reviews/increment-2-acceptance.md`, section 8, item 13, gives the facts.
- The tests of packets 043 to 048 merged before `dfc61a1`. The catalogue already cites them by name.
- 14 cited tests changed between `dfc61a1` and `9f15750`. A review read each change against its 28 cases. Each test still asserts the expected outcome. Most changes add the session token of DEC-48 to a read, or replace a focus check with the strict frame check of packet 029.
- Round 2 (Codex review of `2d11708`) changed 16 rows:
  - Named by the review: AT-88.5, AT-97.2, AT-107.9, AT-108.12, AT-108.34, AT-136.16, AT-136.21 and AT-136.25 are now Gap. AT-108.6 then cited every AT-108 scenario. Round 3 corrected this claim.
  - A scope check read every Pass row. It compared each scope word of the expected outcome with the cited tests, for example "each", "both" and "only after". It changed AT-90.4, AT-98.5, AT-107.1, AT-107.4, AT-108.22 and AT-136.13 to Gap. AT-108.5 then cited every AT-108 scenario. Round 3 corrected this claim.
- Round 3 (Codex review of `8ea741c`) changed 13 rows to Gap:
  - Closure within 5 seconds of the commit: AT-88.4, AT-102.7, AT-102.9 and AT-102.10. Each test starts its clock after the HTTP answer of the revocation, not at the commit.
  - Setup: AT-90.3 reconnects with access intact. AT-107.3 and AT-107.6 have no two tabs during the access loss.
  - AT-108.1 checks tab one after the signed-out view, not before it renders.
  - AT-108.5 and AT-108.6: the second account-switch test checks no address and records no `Cache-Control` header.
  - AT-64.8 and AT-64.10: the browser end-to-end purge check is missing (spec 032, PM-126 A, DEC-47.15).
  - A generalising check of 140 Pass rows for time bounds, setups, "every" claims and order words changed AT-62.13. Its test freezes `Date.now`.
- Round 4 (Codex review of `f3090e0`, David's answer PM-148 B) changed 5 rows to Gap:
  - AT-65.9: a stubbed reconnect. AT-90.5: the 404 status only.
  - AT-100.2: no `detail_revision` in the comparison. AT-108.23: the filter "page list" of A is not in the frame check.
  - AT-111.2: the administrator is already suspended.

Cases whose state comes from a new test:

71 cases are Pass with evidence that the catalogue named as a packet or a gap. 23 cases named a packet, and the merged packet proves only a part.

| Parent | Now Pass | Named a packet, now Gap |
|---|---|---|
| AT-05 | AT-05.4 | none |
| AT-07 | AT-07.2, AT-07.8 | none |
| AT-31 | AT-31.5, AT-31.9, AT-31.6 | none |
| AT-62 | AT-62.1, AT-62.3, AT-62.5, AT-62.19, AT-62.20, AT-62.7, AT-62.8, AT-62.9, AT-62.14, AT-62.15, AT-62.11, AT-62.16, AT-62.12 | AT-62.2, AT-62.4, AT-62.18, AT-62.10, AT-62.17, AT-62.13 |
| AT-63 | AT-63.1, AT-63.2, AT-63.3, AT-63.4, AT-63.7, AT-63.5, AT-63.6 | none |
| AT-64 | AT-64.1, AT-64.2, AT-64.3, AT-64.4, AT-64.5, AT-64.6, AT-64.9, AT-64.7, AT-64.13 | AT-64.8, AT-64.10 |
| AT-65 | AT-65.1, AT-65.2, AT-65.3, AT-65.4, AT-65.7, AT-65.8 | AT-65.9 |
| AT-66 | AT-66.3, AT-66.7, AT-66.4 | none |
| AT-95 | AT-95.7, AT-95.8 | none |
| AT-96 | AT-96.9, AT-96.10 | none |
| AT-98 | AT-98.3 | none |
| AT-130 | AT-130.2, AT-130.3, AT-130.7, AT-130.8, AT-130.9, AT-130.10, AT-130.14, AT-130.4, AT-130.5, AT-130.6 | none |
| AT-139 | AT-139.3, AT-139.7, AT-139.6 | none |
| AT-88 | AT-88.6 | none |
| AT-107 | AT-107.7 | AT-107.1, AT-107.6, AT-107.2, AT-107.9, AT-107.3, AT-107.4 |
| AT-108 | AT-108.20, AT-108.25, AT-108.26, AT-108.15, AT-108.7, AT-108.27, AT-108.8 | AT-108.19, AT-108.21, AT-108.22, AT-108.23, AT-108.24, AT-108.12 |
| AT-90 | none | AT-90.3, AT-90.4 |

## 7. Parallel packets

These open PRs are not on the acceptance commit. They change no state in this record.

- Packet 058 (CI reliability: the operator scale command, the timing tests and spec 056 AC11). It can change timing tests that the AT-89 and AT-102 cases cite.
- Packet 059 (live follow-ups: `pm.live`, the burst tool, and the Follow-ups of specs 055 and 056). It changes live code. After it merges, a new acceptance commit needs a rerun of the live cases: AT-62 to AT-66, AT-83 to AT-108 and AT-130.

## 8. The catalogue

Spec 050 says that the acceptance run adds its results "to a copy or a record". This record is that record. Packet 060 changes only the status line of the catalogue, so that it points here. Every case of the catalogue keeps the state "Not run".

## 9. Cases per parent

### AT-01 Project creation and initial owner

Counts: Pass 5, Gap 2. Total 7.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-01.1 | The new project is in the combined project list | Pass | `api/tests/test_project_create_api.py::test_contributors_create_projects`, `api/tests/test_project_create_api.py::test_created_project_in_every_list` |
| AT-01.7 | The new project is in the combined project list | Gap | Gap. Partial: `api/tests/test_project_create_api.py::test_contributors_create_projects` creates as an administrator but reads no list |
| AT-01.2 | The created project names the creator as its owner | Pass | `api/tests/test_project_create_api.py::test_contributors_create_projects` |
| AT-01.3 | The project has a board with four empty columns | Gap | Gap. Partial: `api/tests/test_board_api.py::test_empty_board_shape` reads a fixture project, not a new one |
| AT-01.4 | The request is denied | Pass | `api/tests/test_project_create_api.py::test_viewer_cannot_create` |
| AT-01.6 | No project is created | Pass | `api/tests/test_project_create_api.py::test_viewer_cannot_create` |
| AT-01.5 | The project and its task are still there | Pass | `api/tests/test_demo_slice.py::test_reload_shows_saved_state` |

### AT-05 One responsible team, equal assignees

Counts: Pass 8. Total 8.

| Case | Expected outcome | State | Evidence on `9f15750` |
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

Counts: Pass 3. Total 3.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-06.1 | The columns are To Do, In Progress, Blocked and Done, in this order | Pass | `api/tests/test_board_api.py::test_empty_board_shape` |
| AT-06.2 | The screen shows the four labelled columns in the fixed order | Pass | `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" |
| AT-06.3 | The task is in the Blocked column | Pass | `api/tests/test_task_move_api.py::test_any_state_to_any_other` |

### AT-07 Cross-team editing, viewers cannot write

Counts: Pass 8, Gap 1. Total 9.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-07.1 | The move succeeds | Pass | `api/tests/test_task_move_api.py::test_who_moves` |
| AT-07.2 | The edit succeeds | Pass | `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes`. Added by packet 049 (updated) |
| AT-07.3 | The edit succeeds | Pass | `api/tests/test_task_edit_denials.py::test_who_can_write` |
| AT-07.8 | The edit succeeds | Pass | `api/tests/test_task_change_revision.py::test_save_after_assignee_change`. Added by packet 030. The owner is assigned, an unassigned Contributor saves the title (updated) |
| AT-07.4 | Each request gets 404 | Pass | `api/tests/test_task_edit_denials.py::test_not_readable` |
| AT-07.6 | The task does not change | Gap | Gap. Partial: `api/tests/test_task_edit_denials.py::test_not_readable` runs the unassign on a task with no assignee |
| AT-07.5 | The request gets 404 | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-07.7 | The card does not move | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-07.9 | The request gets 404 | Pass | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` |

### AT-13 New task defaults and transitions

Counts: Pass 4. Total 4.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-13.1 | The task is in To Do | Pass | `api/tests/test_task_create_api.py::test_create_project_task` |
| AT-13.2 | The task saves with no assignee | Pass | `api/tests/test_task_create_assignees_api.py::test_create_without_assignees_unchanged` |
| AT-13.3 | The task reopens in To Do | Pass | `api/tests/test_task_move_api.py::test_any_state_to_any_other` |
| AT-13.4 | Each move succeeds | Pass | `api/tests/test_task_move_api.py::test_any_state_to_any_other` |

### AT-28 Stale write rejection

Counts: Pass 8, Gap 3. Total 11.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-28.1 | The write gets a conflict answer with a reload message | Gap | Gap. Partial: `api/tests/test_task_edit_api.py::test_stale_revision` asserts the conflict type, not the reload message |
| AT-28.2 | Exactly one write commits | Pass | `api/tests/test_task_edit_concurrency.py::test_concurrent_edits` |
| AT-28.7 | The committed edit is not overwritten by the other write | Gap | Gap. Partial: `api/tests/test_task_edit_concurrency.py::test_concurrent_edits` reads the answer of the loser, not the stored title |
| AT-28.3 | No field of the stale write is committed | Gap | Gap. Partial: `api/tests/test_task_edit_api.py::test_stale_revision` uses a stale write of one field |
| AT-28.4 | The move gets a conflict answer | Pass | `api/tests/test_task_move_api.py::test_stale_workflow_revision` |
| AT-28.11 | Exactly one move commits | Pass | `api/tests/test_task_move_api.py::test_adversarial_concurrent_moves` |
| AT-28.8 | The card does not move | Pass | `api/tests/test_task_move_api.py::test_stale_workflow_revision` |
| AT-28.5 | The conflict message shows | Pass | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" |
| AT-28.9 | The unsaved text stays in the editor | Pass | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" |
| AT-28.6 | The board shows the conflict message | Pass | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" |
| AT-28.10 | The board reloads from the server | Pass | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" |

### AT-31 Responsive and accessible journeys

Counts: Pass 5, Manual pending 4. Total 9.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-31.1 | The journey completes without a pointer | Manual pending | Manual session M1 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-31.2 | The journey completes without a drag | Manual pending | Manual session M2 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-31.3 | A labelled column selector with counts shows | Pass | `web/src/BoardNarrow.test.tsx` "a narrow viewport shows the column selector with counts and only the chosen column" |
| AT-31.8 | Only the chosen column shows | Pass | `web/src/BoardNarrow.test.tsx` "a narrow viewport shows the column selector with counts and only the chosen column" |
| AT-31.4 | Each control works | Manual pending | Manual session M3 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-31.5 | The announcement does not move the focus of B | Pass | `web/src/BoardLive.test.tsx` "a live reload keeps the focus on a control that stays on the page", `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it", `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)". E2E run 50048800750. Added by packet 029 (updated) |
| AT-31.9 | The drag of B is not interrupted | Pass | `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends", `web/src/BoardLive.test.tsx` "a drop sends its write first, and the held live reload goes after the write". Added by packet 029 (updated) |
| AT-31.6 | The input of B is not interrupted | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-31.7 | No session finds an announcement that moves the focus or interrupts the input | Manual pending | Manual session M4 of `docs/reviews/increment-2-manual-sessions.md`. Not run |

### AT-37 Field boundaries and pagination

Counts: Pass 10, Gap 1. Total 11.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-37.1 | The title reads back unchanged | Pass | `api/tests/test_task_create_api.py::test_longest_title` |
| AT-37.2 | The request is rejected | Pass | `api/tests/test_task_edit_api.py::test_invalid_body` |
| AT-37.8 | The stored value does not change, so no truncated text is stored | Pass | `api/tests/test_task_edit_api.py::test_invalid_body` |
| AT-37.3 | The request is rejected | Pass | `api/tests/test_project_create_api.py::test_validation` |
| AT-37.10 | The request is rejected | Pass | `api/tests/test_task_create_api.py::test_validation` |
| AT-37.9 | No project is created | Pass | `api/tests/test_project_create_api.py::test_validation` |
| AT-37.4 | Each request is rejected | Gap | Gap. Partial: `api/tests/test_storable_text.py::test_project_text_with_nul` and `api/tests/test_storable_text.py::test_task_text_with_nul` cover the create routes, not a task edit |
| AT-37.5 | Each card appears exactly once | Pass | `api/tests/test_board_paging_api.py::test_each_card_once` |
| AT-37.6 | The complete count is the total before paging | Pass | `api/tests/test_projects_api.py::test_adversarial_total_before_pagination` |
| AT-37.7 | Hidden cards stay hidden | Pass | `api/tests/test_board_paging_api.py::test_column_page_access` |
| AT-37.11 | No page holds a hidden project | Pass | `api/tests/test_projects_api.py::test_adversarial_forged_cursor_stays_filtered` |

### AT-62 Live board propagation and drag

Counts: Pass 14, Gap 6. Total 20.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-62.1 | B sees the card in its new column without a manual refresh | Pass | `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)", `web/src/BoardLive.test.tsx` "a move gives one reload for each named column, and the counts update in place", `api/tests/test_live_frames.py::test_create_and_move_frames`. E2E run 50048800750. Added by packet 029. AT-130 measures the time (updated) |
| AT-62.2 | The new card shows on the board of B without a manual refresh | Gap | Gap. Partial: `api/tests/test_live_frames.py::test_create_and_move_frames` and `web/src/BoardLive.test.tsx` "on the narrow view, the column counts follow a live reload" check the frame and the count, not the new card on the board of B (updated) |
| AT-62.3 | The card of B shows the new title without a manual refresh | Pass | `api/tests/test_live_subscribe.py::test_subscribe_each_topic`, `web/src/BoardLive.test.tsx` "a live reload keeps the focus on a control that stays on the page". Added by packet 029. The web test shows the new title (updated) |
| AT-62.4 | The card of B shows the new assignees without a manual refresh | Gap | Gap. Partial: `api/tests/test_outbox_events.py::test_assign_other` checks the detail event only. No test shows the new assignees on the card of B (updated) |
| AT-62.18 | The card of B shows the new team without a manual refresh | Gap | Gap. Partial: `api/tests/test_outbox_events.py::test_edit_with_team_change` checks the outbox events only. No test shows the new team on the card of B (updated) |
| AT-62.5 | The task detail of B shows the new value without a manual refresh | Pass | `api/tests/test_live_task_page.py::test_changes_reach_the_task_page`, `web/src/TaskLive.test.tsx` "a task.changed frame reloads the page once and shows the new values, without the marker", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-62.19 | The task detail of B shows the new status without a manual refresh | Pass | `api/tests/test_live_task_page.py::test_changes_reach_the_task_page`, `web/src/TaskLive.test.tsx` "a task.changed frame reloads the page once and shows the new values, without the marker", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-62.20 | The task detail of B shows the new assignees without a manual refresh | Pass | `api/tests/test_live_task_page.py::test_changes_reach_the_task_page`, `web/src/TaskLive.test.tsx` "an assignee change shows the notice, and the save with the base revision succeeds", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-62.6 | The frame that B receives holds only identifiers and a change type | Pass | `api/tests/test_live_frames.py::test_create_and_move_frames` |
| AT-62.7 | The client of B refetches the card through the normal API | Pass | `web/src/BoardLive.test.tsx` "a move gives one reload for each named column, and the counts update in place". Added by packet 029 (updated) |
| AT-62.8 | The column counts of B change in place | Pass | `web/src/BoardLive.test.tsx` "a move gives one reload for each named column, and the counts update in place", `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)". E2E run 50048800750. Added by packet 029 (updated) |
| AT-62.9 | The dragged card of B does not move until B drops it | Pass | `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends". Added by packet 029 (updated) |
| AT-62.14 | The dragged card of B does not move until B drops it | Pass | `web/src/BoardLive.test.tsx` "%s gives the departure notice once after the drop". Added by packet 029 (updated) |
| AT-62.10 | The move of B gets the CON-01 conflict answer | Gap | Gap. Partial: `api/tests/test_task_drop_api.py::test_stale_revision_with_drop` and `web/src/BoardDrop.test.tsx` "a drop answered with %i %s restores the board" run without a live drag hold (updated) |
| AT-62.17 | The move of B does not save | Gap | Gap. Partial: `api/tests/test_task_drop_api.py::test_stale_revision_with_drop` asserts the unchanged state with no live drag (updated) |
| AT-62.15 | The move of B saves | Pass | `web/src/BoardLive.test.tsx` "a drop sends its write first, and the held live reload goes after the write", `api/tests/test_task_drop_api.py::test_drop_between_neighbours`. Added by packet 029 (updated) |
| AT-62.11 | The task leaves the board of B | Pass | `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task". Added by packet 029 (updated) |
| AT-62.16 | B sees a short notice that the task left the board | Pass | `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task", `web/src/BoardLive.test.tsx` "a filter departure from a paginated column gives the notice after the check". Added by packet 029 (updated) |
| AT-62.12 | The indicator shows Live | Pass | `web/src/BoardLive.test.tsx` "the indicator shows Live, then Reconnecting with the time of the last update", `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)". E2E run 50048800750. Added by packet 029 (updated) |
| AT-62.13 | The indicator shows Reconnecting with the time of the last update received | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "the indicator shows Live, then Reconnecting with the time of the last update" freezes `Date.now`, so it cannot tell the last-update time from the drop time (updated) |

### AT-63 Open editor change notice

Counts: Pass 7. Total 7.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-63.1 | B sees "Changed by A" | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `web/src/TaskLive.test.tsx` "the notice names the last actor %#", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-63.2 | B sees the new values | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-63.3 | The unsaved text of B stays | Pass | `web/src/TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-63.4 | The client purge of AC-29 removes the task data from the editor | Pass | `web/src/TaskLive.test.tsx` "subscription.closed purges the page and the editor at once, then the reload shows not found", `web/src/TaskLiveApp.test.tsx` "a 4001 close removes the task page and its draft at once, and only /me goes out". Added by packet 030 (updated) |
| AT-63.7 | The editor closes with a notice that discloses nothing of the task | Pass | `web/src/TaskLive.test.tsx` "subscription.closed purges the page and the editor at once, then the reload shows not found", `web/src/TaskLive.test.tsx` "a not-found reload after a frame closes the editor and discards the draft". Added by packet 030 (updated) |
| AT-63.5 | The save gets the CON-01 conflict answer | Pass | `web/src/TaskLive.test.tsx` "after an edit of another user, the save conflicts, keeps the draft and ends the notice", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |
| AT-63.6 | The unsaved text of B is still available | Pass | `web/src/TaskLive.test.tsx` "after an edit of another user, the save conflicts, keeps the draft and ends the notice", `e2e/tests/live-task.spec.ts` "changes of user W reach the open editor of user B with no reload (AT-62, AT-63)". E2E run 50048800750. Added by packet 030 (updated) |

### AT-64 Live notifications and polling fallback

Counts: Pass 11, Gap 2. Total 13.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-64.1 | The notification list of B updates without a manual refresh | Pass | `e2e/tests/live-notifications.spec.ts` "an assignment reaches the open inbox and the count of B live (AT-64.1, AT-64.2)", `web/src/NotificationLive.test.tsx` "notifications.changed reloads the count and the open inbox once after 300 ms". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.2 | The unread count of B updates without a manual refresh | Pass | `e2e/tests/live-notifications.spec.ts` "an assignment reaches the open inbox and the count of B live (AT-64.1, AT-64.2)", `web/src/NotificationLive.test.tsx` "notifications.changed reloads the count and the open inbox once after 300 ms". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.3 | The client polls for notifications at most every 60 seconds | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "polling runs every 60 seconds while the connection is not open, without the marker". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.4 | The notification shows for B within one polling interval | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "a new notification shows at the next poll while the connection is not open". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.5 | Live delivery resumes | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "polling stops when the connection is open again". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.6 | The client refetches the notification list | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "subscribed reloads once, also after a reconnect". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.9 | The client refetches the unread count | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "subscribed reloads once, also after a reconnect". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.7 | No notification shows twice | Pass | `e2e/tests/live-notifications.spec.ts` "with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", `web/src/NotificationLive.test.tsx` "a reload whose pages overlap shows no row twice". E2E run 50048800750. Added by packet 032 (updated) |
| AT-64.11 | The refresh holds the late notification | Pass | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_bottom_cutoff` |
| AT-64.12 | The refresh holds the late notification | Pass | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_top_cutoff` |
| AT-64.13 | The open inbox shows the late notification | Pass | `web/src/NotificationLive.test.tsx` "a late notification below the cutoff shows after a live reload", `web/src/NotificationLive.test.tsx` "a late row below the old bottom row shows after 60 newer rows". Added by packet 032 (updated) |
| AT-64.8 | B receives the invalidation of the purged row | Gap | Gap. Partial: `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` (server, live client) and `web/src/NotificationLive.test.tsx` "the purge invalidation removes the purged row from the open inbox" (injected frame). The browser end-to-end check is open (spec 032, PM-126 A, DEC-47.15) (updated) |
| AT-64.10 | A purged row of a task that B cannot read sends no frame to B | Gap | Gap. Partial: `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` checks the server side only. The browser end-to-end check is open (spec 032, PM-126 A, DEC-47.15) (updated) |

### AT-65 Reconnect refetch

Counts: Pass 7, Gap 2. Total 9.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-65.1 | After the refetch, the board matches the saved state | Pass | `web/src/BoardLive.test.tsx` "a reconnect drops the reloads of the old connection and loads the board again", `api/tests/test_live_restart.py::test_restart_closes_reconnects_and_matches_the_saved_state`. Added by packet 029 (updated) |
| AT-65.2 | After the refetch, the task detail matches the saved state | Pass | `web/src/TaskLive.test.tsx` "a reconnect drops the window of the old connection and reloads once after subscribed". Added by packet 030. Web test with a stubbed socket (updated) |
| AT-65.3 | The board matches the saved state | Pass | `web/src/BoardLive.test.tsx` "a server restart with refused attempts ends with one load of the saved state". Added by packet 029 (updated) |
| AT-65.4 | The board matches the saved state | Pass | `web/src/BoardLive.test.tsx` "a server restart with refused attempts ends with one load of the saved state". Added by packet 029 (updated) |
| AT-65.7 | After the refetch, the task detail matches the saved state | Pass | `web/src/TaskLive.test.tsx` "a long outage with many changes ends with one load of the saved state". Added by packet 030 (updated) |
| AT-65.8 | After the refetch, the task detail matches the saved state | Pass | `web/src/TaskLive.test.tsx` "a long outage with many changes ends with one load of the saved state". Added by packet 030 (updated) |
| AT-65.9 | After the refetch, both open views match the saved state | Gap | Gap. Partial: `web/src/TaskLive.test.tsx` "the board and the task page both reload after a reconnect" uses a stubbed reconnect and stubbed answers, not a real save during a disconnect (updated) |
| AT-65.5 | The server replays no missed event | Pass | `api/tests/test_live_cutoff.py::test_late_event_is_not_replayed` |
| AT-65.6 | No presence ("who is viewing") shows | Gap | Gap. No test asserts that no presence indicator shows |

### AT-66 Live traffic, idle session and dashboards

Counts: Pass 6, Gap 1. Total 7.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-66.1 | The idle clock of B does not change | Pass | `api/tests/test_live_activity.py::test_live_traffic_is_not_activity` |
| AT-66.2 | The received event frames do not change the idle clock of B | Gap | Gap. Partial: `api/tests/test_live_deadlines.py::test_idle_deadline` sends heartbeat frames only, no event frames |
| AT-66.3 | The refetch does not change the idle clock | Pass | `web/src/BoardLive.test.tsx` "a reorder frame reloads the column in the new order, once for two frames, without the marker", `api/tests/test_session_activity.py::test_no_refresh_without_marker`. Added by packet 029 (updated) |
| AT-66.7 | The refetch does not change the idle clock | Pass | `web/src/BoardLive.test.tsx` "a reconnect drops the reloads of the old connection and loads the board again", `api/tests/test_session_activity.py::test_no_refresh_without_marker`. Added by packet 029 (updated) |
| AT-66.4 | The poll does not change the idle clock | Pass | `api/tests/test_inbox_poll_activity.py::test_poll_does_not_change_the_idle_clock`, `api/tests/test_inbox_poll_activity.py::test_repeated_polls_do_not_extend`. Added by packet 032 (updated) |
| AT-66.5 | The server closes the live connection at the deadline | Pass | `api/tests/test_live_deadlines.py::test_idle_deadline` |
| AT-66.6 | The request is rejected | Pass | `api/tests/test_sessions.py::test_idle_deadline_with_tolerance` |

### AT-95 Manual reorder and per-board order

Counts: Pass 10, Gap 4. Total 14.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-95.1 | The team board order does not change | Pass | `api/tests/test_task_reorder_api.py::test_other_board_keeps_order` |
| AT-95.2 | The card is at the bottom of To Do on every board where it appears | Gap | Gap. Partial: `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` checks the project board only |
| AT-95.3 | The card is at the drop position on the project board | Pass | `api/tests/test_task_drop_api.py::test_drop_between_neighbours`, `web/src/BoardDrop.test.tsx` "a drop of %s sends the move with its drop position" |
| AT-95.4 | The card is at the bottom of the destination column in the team order | Pass | `api/tests/test_task_drop_api.py::test_drop_between_neighbours` |
| AT-95.5 | The card is at the bottom of the destination column | Pass | `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` |
| AT-95.6 | The position does not change | Pass | `api/tests/test_task_edit_api.py::test_edit_title_and_description` |
| AT-95.7 | The position does not change | Pass | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position`. Added by packet 049. Both board orders stay the same after two assignee additions (updated) |
| AT-95.8 | The position does not change | Pass | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position`. Added by packet 049 (updated) |
| AT-95.9 | The card is at the bottom of its column on that board | Pass | `api/tests/test_project_link_api.py::test_leave_and_return_goes_to_bottom` |
| AT-95.10 | The order is the same | Pass | `api/tests/test_task_reorder_api.py::test_order_survives_reload` |
| AT-95.11 | The order is the same | Pass | `api/tests/test_task_drop_api.py::test_drop_survives_reload` |
| AT-95.12 | The position does not change | Gap | Gap. Pending decision Q4. No test adds a comment (updated) |
| AT-95.13 | The card is at the bottom of its column on that team board | Gap | Gap. Pending decision Q4. Partial: `api/tests/test_task_edit_api.py::test_team_change` checks the bottom of the column on the new team board (updated) |
| AT-95.14 | The card is at the bottom of its column on that board | Gap | Gap. Pending decision Q4. No test restores a task (updated) |

### AT-96 Non-drag reorder, concurrent reorders and live propagation

Counts: Pass 10, Gap 3. Total 13.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-96.1 | Each action moves the card | Gap | Gap. No test activates the four card menu actions by keyboard alone |
| AT-96.2 | Each action sends the right request | Pass | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" |
| AT-96.3 | The card goes to the top or the bottom of the whole column | Pass | `api/tests/test_task_reorder_api.py::test_top_and_bottom_whole_column` |
| AT-96.4 | Both requests succeed | Pass | `api/tests/test_task_reorder_api.py::test_concurrent_reorders_both_succeed` |
| AT-96.11 | The last write sets the final position | Gap | Gap. Partial: `api/tests/test_task_reorder_api.py::test_concurrent_reorders_both_succeed` accepts either final order |
| AT-96.5 | The reorder does not conflict with the detail edit | Gap | Gap. Partial: `api/tests/test_task_reorder_api.py::test_narrow_operation` changes no revision, but runs no detail edit at the same time |
| AT-96.6 | No task activity event is written | Pass | `api/tests/test_task_reorder_api.py::test_narrow_operation` |
| AT-96.7 | The reorder is rejected | Pass | `api/tests/test_task_reorder_api.py::test_intended_column`, `api/tests/test_task_reorder_api.py::test_reorder_races_move` |
| AT-96.13 | The request names the board and the column that the user saw | Pass | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" |
| AT-96.12 | No other column changes | Pass | `api/tests/test_task_reorder_api.py::test_intended_column`, `api/tests/test_task_reorder_api.py::test_reorder_races_move` |
| AT-96.8 | A sees a reload notice | Pass | `web/src/BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" |
| AT-96.9 | The new order shows for B without a manual refresh | Pass | `e2e/tests/live-board.spec.ts` "a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)", `web/src/BoardLive.test.tsx` "a reorder frame reloads the column in the new order, once for two frames, without the marker", `api/tests/test_live_at96.py::test_reorder_reaches_a_second_board_subscriber`. E2E run 50048800750. Added by packet 029. AT-130 measures the time (updated) |
| AT-96.10 | The card is placed relative to its visible neighbours | Pass | `api/tests/test_task_reorder_api.py::test_filtered_reorder_uses_visible_neighbours`, `web/src/BoardFilters.test.tsx` "%s under a filter sends the visible neighbours". Added by packet 049 (updated) |

### AT-97 Board Sort by

Counts: Pass 10, Gap 3. Total 13.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-97.1 | The options are manual order (default), task ID, title, time in the current column and last updated | Gap | Gap. Partial: `api/tests/test_board_sort_api.py::test_sort_options` sorts by each option, but does not read the list of options |
| AT-97.2 | Each column has the order of that option and direction | Gap | Gap. Partial: `api/tests/test_board_sort_api.py::test_sort_options` puts every card in To Do, so it shows the order of one populated column only |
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
| AT-97.11 | The manual order shows | Gap | Gap. Partial: `api/tests/test_board_sort_api.py::test_default_and_cleared_sort` reads the board without a sort as another user |

### AT-98 Display IDs

Counts: Pass 12, Gap 3. Total 15.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-98.1 | The task has a display ID of the form `T-n` | Pass | `api/tests/test_task_create_api.py::test_create_project_task` |
| AT-98.2 | The display IDs are unique | Pass | `api/tests/test_task_create_api.py::test_display_numbers_increase` |
| AT-98.12 | The display numbers increase in creation order | Pass | `api/tests/test_task_create_api.py::test_display_numbers_increase` |
| AT-98.3 | The display ID does not change | Pass | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change`. Added by packet 049 (updated) |
| AT-98.4 | The display ID does not change | Pass | `api/tests/test_project_link_api.py::test_identity_and_history_kept` |
| AT-98.5 | Each card shows its display ID | Gap | Gap. Partial: `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" checks the ID of the To Do card only, not of the Blocked card |
| AT-98.6 | The detail holds the display ID | Pass | `api/tests/test_task_detail_api.py::test_detail` |
| AT-98.14 | The page shows the display ID | Pass | `web/src/TaskDetail.test.tsx` "shows the KX-07 items in order" |
| AT-98.7 | The result holds that task | Pass | `api/tests/test_search_api.py::test_exact_display_id_of_new_task` |
| AT-98.8 | The result holds the matching tasks | Pass | `api/tests/test_search_api.py::test_task_id_prefix` |
| AT-98.9 | The result is the same as for a display ID that does not exist | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-98.15 | The result holds no task that the user cannot read | Pass | `api/tests/test_search_api.py::test_task_id_prefix` |
| AT-98.10 | The project has a display ID with the prefix `P-` | Pass | `api/tests/test_project_create_api.py::test_contributors_create_projects` |
| AT-98.11 | The project display IDs are unique | Gap | Gap. Partial: `api/tests/test_access_migration.py::test_project_defaults_and_display_numbers` inserts projects with SQL, not through the API |
| AT-98.13 | The project display numbers increase in creation order | Gap | Gap. Partial: `api/tests/test_access_migration.py::test_project_defaults_and_display_numbers` inserts projects with SQL, not through the API |

### AT-130 Live-update metric

Counts: Pass 10, Fail 1, Gap 3. Total 14.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-130.1 | The 95th percentile of the intervals is at most one second | Fail | `make measure-at130` run `f4ee35ef14fa` on `9f15750`: p95 1,171.8 ms of 200 changes, over the 1,000 ms threshold. The sample is valid, with 0 misses. The 10 reconnect changes took 1,431.9 to 5,062.4 ms, so the p95 is the largest other value, one move of 1,171.8 ms. Host load average about 5 on 4 CPUs. Second run `34d600c83bdb`: p95 862.2 ms, pass |
| AT-130.2 | The sample holds project board changes | Pass | run `f4ee35ef14fa` and run `34d600c83bdb`: 70 moves and 30 reorders on the project board. `docs/reviews/live-acceptance-measurement.md`, section 3.1, gives the method |
| AT-130.3 | The sample holds task detail changes | Pass | run `f4ee35ef14fa` and run `34d600c83bdb`: 100 title edits on the task page |
| AT-130.11 | The sample holds team board changes | Gap | Gap. Pending decision Q3. The measurement has no team board change (updated) |
| AT-130.12 | The sample holds project page changes | Gap | Gap. Pending decision Q3. The measurement has no project page change (updated) |
| AT-130.13 | The sample holds changes that affect two boards | Gap | Gap. Pending decision Q3. The measurement has no change that affects two boards (updated) |
| AT-130.7 | The sample holds changes made during client reconnects | Pass | run `f4ee35ef14fa` and run `34d600c83bdb`: 10 of 10 planned reconnect changes saved inside their reconnect window |
| AT-130.8 | Every change that must appear is in the sample | Pass | run `f4ee35ef14fa` and run `34d600c83bdb`: 200 changes saved, 200 in the sample, none missing, no write refused |
| AT-130.9 | Each interval runs from the saved acknowledgement in the acting browser to the paint in the other browser | Pass | run `f4ee35ef14fa` and run `34d600c83bdb`: each interval runs from the saved acknowledgement in A to the paint in B (live measurement record, section 3.1) |
| AT-130.10 | The delayed save does not shorten the interval | Pass | `api/tests/test_measure_stats.py::test_delayed_save_does_not_shorten_the_interval`. run `f4ee35ef14fa` and run `34d600c83bdb`: the 6 delayed-request changes have a p50 of 338.9 and 363.8 ms, like the normal changes |
| AT-130.14 | The record measures the save against the write response target, apart from the live interval | Pass | run `f4ee35ef14fa` and run `34d600c83bdb`: save time p95 128.1 ms and 142.8 ms, within the 1,000 ms write response target |
| AT-130.4 | The record counts it as a miss over one second | Pass | `api/tests/test_measure_stats.py::test_missing_paint_is_a_miss`. run `f4ee35ef14fa` and run `34d600c83bdb`: 0 misses |
| AT-130.5 | The record counts it as 0 ms | Pass | `api/tests/test_measure_stats.py::test_paint_before_acknowledgement_is_zero`. run `f4ee35ef14fa` and run `34d600c83bdb`: the 4 delayed-response changes count as 0 ms |
| AT-130.6 | The record shows them as diagnostics only, not as a pass criterion | Pass | run `f4ee35ef14fa` and run `34d600c83bdb`: the result file gives the component timings under `diagnostics_only`, apart from the pass value |

### AT-133 Start-up catch-up after a restart

Counts: Pass 3, Gap 3. Total 6.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-133.1 | The outbox purge runs at start-up | Pass | `api/tests/test_outbox_purge.py::test_timer_runs_at_start_and_repeats`, `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks` |
| AT-133.2 | The catch-up runs again every hour | Gap | Gap. Partial: `api/tests/test_outbox_purge.py::test_timer_runs_at_start_and_repeats` proves the repeat with a short interval, not the one-hour period |
| AT-133.3 | Only rows older than 24 hours are deleted | Pass | `api/tests/test_outbox_purge.py::test_purge_boundary` |
| AT-133.4 | The session purge timer runs | Gap | Gap. Partial: `api/tests/test_session_purge.py::test_timer_runs_session_purge` calls the purge directly, and `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks` proves the start-up through the outbox only |
| AT-133.6 | The session purge runs again | Gap | Gap. Partial: `api/tests/test_session_purge.py::test_timer_runs_session_purge` shows a repeat only |
| AT-133.5 | Only the ended sessions are deleted | Pass | `api/tests/test_session_purge.py::test_purge_ended_sessions` |

### AT-136 Usability checklist and optimistic feedback

Counts: Pass 14, Manual pending 5, Gap 10. Total 29.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-136.1 | The record holds a verdict, passed or failed, and evidence for each C item | Manual pending | Manual session M5 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-136.2 | A visible pending indicator shows on the board | Gap | Gap. Partial: `web/src/Board.test.tsx` "nothing moves on screen before the server answers, and the buttons wait" shows only that the card stays and the buttons wait |
| AT-136.12 | The form shows the pending text Saving. | Pass | `web/src/TaskDetail.test.tsx` "pending save" |
| AT-136.13 | The form shows Saved. only after the server answers | Gap | Gap. Partial: `web/src/TaskDetail.test.tsx` "pending save" checks Saving. while the answer is held and Saved. after it. It does not check that Saved. is absent before the answer |
| AT-136.14 | The form shows the denied message | Pass | `web/src/TaskDetail.test.tsx` "denied save keeps the text" |
| AT-136.15 | The form shows the conflict state with the current values | Pass | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" |
| AT-136.16 | The saved message shows only after the server answers | Gap | Gap. Partial: `web/src/Board.test.tsx` "Move to sends the card's revisions with the CSRF token, then reloads without the marker" checks the status "T-1 moved to Blocked." after the answer. It does not hold the answer and check that the status is absent before it |
| AT-136.17 | The board shows the denied message | Pass | `web/src/Board.test.tsx` "a move answered with %i shows its reason and reloads the board" (403) |
| AT-136.18 | The board shows the conflict message | Pass | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" |
| AT-136.20 | A visible pending indicator shows on the board | Gap | Gap. Partial: `web/src/BoardDrop.test.tsx` "a pending drop keeps the board still and blocks other drops" shows no pending indicator |
| AT-136.21 | The saved message shows only after the server answers | Gap | Gap. Partial: `web/src/BoardDrop.test.tsx` "a pending drop keeps the board still and blocks other drops" holds the answer but checks no saved message |
| AT-136.22 | The board shows the denied message | Pass | `web/src/BoardDrop.test.tsx` "a drop answered with %i %s restores the board" (403) |
| AT-136.23 | The board shows the conflict message | Pass | `web/src/BoardDrop.test.tsx` "a drop answered with %i %s restores the board" (409) |
| AT-136.24 | A visible pending indicator shows on the board | Gap | Gap. Partial: `web/src/BoardOrder.test.tsx` "a pending reorder disables the other reorder and Move to buttons" shows no pending indicator |
| AT-136.25 | The saved message shows only after the server answers | Gap | Gap. Partial: `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" checks the status after the answer. It does not hold the answer and check that the status is absent before it |
| AT-136.26 | The board shows the denied message | Pass | `web/src/BoardOrder.test.tsx` "a reorder answered with %i shows its reason and reloads the column" (403) |
| AT-136.27 | The board shows the conflict message | Pass | `web/src/BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" |
| AT-136.28 | The pending text Saving. no longer shows | Gap | Gap. Partial: `web/src/TaskDetail.test.tsx` "denied save keeps the text" shows the alert only |
| AT-136.3 | The failure state replaces the pending feedback | Gap | Gap. Partial: `web/src/BoardNarrow.test.tsx` "a failed move on the narrow view gives an alert" shows the alert only |
| AT-136.4 | The column shows the empty-column text | Pass | `web/src/BoardNarrow.test.tsx` "an empty column and a filtered empty column have different text on the narrow view" |
| AT-136.19 | The column shows a no-match text that differs from the empty-column text | Pass | `web/src/BoardNarrow.test.tsx` "an empty column and a filtered empty column have different text on the narrow view" |
| AT-136.5 | The denied message shows | Pass | `web/src/BoardNarrow.test.tsx` "a board answered with %i on the narrow view has its message and no selector" (403) |
| AT-136.6 | The loading-failure message shows | Pass | `web/src/BoardNarrow.test.tsx` "a board answered with %i on the narrow view has its message and no selector" (500) |
| AT-136.7 | The failure offers Try again | Pass | `web/src/Search.test.tsx` "a failure offers Try again" |
| AT-136.8 | Each moderated core journey completes without help | Manual pending | Manual session M6 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-136.9 | No session finds a blocking accessibility fault with live updates | Manual pending | Manual session M7 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-136.10 | The screens of the journeys follow the design-system item | Manual pending | Manual session M8 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-136.29 | The record states the number of participants | Manual pending | Manual session M9 of `docs/reviews/increment-2-manual-sessions.md`. Not run |
| AT-136.11 | The result meets the optimistic feedback target | Gap | Gap. No packet planned. The optimistic feedback time has no measurement |

### AT-137 Display-ID lookup and CSV identifier

Counts: Pass 11, Gap 2. Total 13.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-137.1 | The results hold task display IDs only | Pass | `api/tests/test_search_api.py::test_task_prefix_scope` |
| AT-137.10 | The exact match is first | Pass | `api/tests/test_search_api.py::test_task_prefix_scope` |
| AT-137.2 | The results hold the tasks whose display ID starts with it | Pass | `api/tests/test_search_api.py::test_task_id_prefix` |
| AT-137.3 | The results hold projects only | Pass | `api/tests/test_search_api.py::test_project_prefix_scope` |
| AT-137.13 | The exact match is first | Pass | `api/tests/test_search_api.py::test_project_prefix_scope` |
| AT-137.4 | The results hold the task and project numbers and the title or name matches | Pass | `api/tests/test_search_api.py::test_number_alone_order` |
| AT-137.11 | The results are in the FND-01 order | Pass | `api/tests/test_search_api.py::test_number_alone_order` |
| AT-137.5 | Records whose title holds the term as text match | Pass | `api/tests/test_search_api.py::test_text_and_ri_terms` |
| AT-137.12 | No risk/issue is in the results | Gap | Gap. Partial: `api/tests/test_search_api.py::test_text_and_ri_terms` shows the text matches, but main has no risk/issue record to leave out |
| AT-137.6 | The canonical ID matches nothing | Pass | `api/tests/test_search_api.py::test_canonical_id_not_a_term`, `api/tests/test_search_terms.py::test_uuid_term_matches_nothing` |
| AT-137.7 | The two responses are the same | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-137.8 | No field shows a sequence position or how many numbers were issued | Pass | `api/tests/test_search_api.py::test_no_sequence_disclosure` |
| AT-137.9 | The cursor shows no sequence position and no count of issued numbers | Gap | Gap. No test reads the content of a next-page cursor |

### AT-139 Reorder actions and cross-column drops while sorted

Counts: Pass 7. Total 7.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-139.1 | Move up, Move down, Move to top and Move to bottom are off | Pass | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" |
| AT-139.2 | The card is at the bottom of the destination column on that board | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`, `web/src/BoardDrop.test.tsx` "a sorted drop in another column sends no drop position" |
| AT-139.3 | The card is at the bottom of the destination column on that board | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`, `web/src/BoardOrder.test.tsx` "Move to while sorted, then a cleared sort shows the card at the bottom". Added by packet 049 (updated) |
| AT-139.7 | The card is at the bottom of the destination column in the team order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`. Added by packet 049 (updated) |
| AT-139.4 | The card is at the bottom of the destination column in the team order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` |
| AT-139.5 | The moved card is at the bottom of its new column in the manual order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` |
| AT-139.6 | The moved card is at the bottom of its new column in the manual order | Pass | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`, `web/src/BoardOrder.test.tsx` "Move to while sorted, then a cleared sort shows the card at the bottom". Added by packet 049 (updated) |

### AT-15 Removal of access routes

Counts: Pass 5, Gap 2. Total 7.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-15.1 | The project stays readable | Pass | `api/tests/test_access_changes.py::test_removing_routes` |
| AT-15.2 | The next project read is denied | Pass | `api/tests/test_access_changes.py::test_removing_routes` |
| AT-15.7 | The project is absent | Pass | `api/tests/test_access_changes.py::test_removing_routes` |
| AT-15.3 | The task stays readable | Gap | Gap. No test removes one of two routes to the project of a task, then reads the task |
| AT-15.6 | The task stays writable | Gap | Gap. No test removes one of two routes to the project of a task, then edits the task |
| AT-15.4 | The read gets 404 | Pass | `api/tests/test_project_link_access.py::test_at106_grant_removal` |
| AT-15.5 | The move gets 404 | Pass | `api/tests/test_task_move_api.py::test_access_loss_applies_next_request` |

### AT-16 Ungranted user and restricted tasks

Counts: Pass 7. Total 7.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-16.1 | The task is absent from each of them | Pass | `api/tests/test_my_tasks_api.py::test_scope` |
| AT-16.2 | The task is absent | Pass | `api/tests/test_my_tasks_api.py::test_lost_access` |
| AT-16.3 | The read is denied | Pass | `api/tests/test_task_create_assignees_api.py::test_create_assignment_gives_no_access` |
| AT-16.7 | The result is the same as for a missing display ID | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-16.6 | The read gets the missing-task answer | Pass | `api/tests/test_project_link_api.py::test_destination_visibility_applies` |
| AT-16.5 | The Platform member is absent from the list | Pass | `api/tests/test_board_filters_api.py::test_people_list` |
| AT-16.4 | The request gets 422 `invalid_reference` | Pass | `api/tests/test_task_create_assignees_api.py::test_create_ineligible_assignee` |

### AT-17 Task project-link authority

Counts: Pass 5. Total 5.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-17.1 | The change is denied | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.2 | The change succeeds | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.3 | The change succeeds | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.4 | The change is denied | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |
| AT-17.5 | The change succeeds | Pass | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` |

### AT-18 Permitted project-link change

Counts: Pass 6. Total 6.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-18.1 | The task keeps its identity, that is the same ID and display ID | Pass | `api/tests/test_project_link_api.py::test_identity_and_history_kept` |
| AT-18.5 | The task keeps its activity | Pass | `api/tests/test_project_link_api.py::test_identity_and_history_kept` |
| AT-18.2 | The read is denied, because destination visibility applies | Pass | `api/tests/test_project_link_api.py::test_destination_visibility_applies` |
| AT-18.6 | The read succeeds | Pass | `api/tests/test_project_link_api.py::test_destination_visibility_applies` |
| AT-18.3 | The same authorisation answers as the link endpoint apply | Pass | `api/tests/test_project_link_api.py::test_general_update_same_answers` |
| AT-18.4 | The link check applies to the whole update | Pass | `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` |

### AT-22 Viewer at first admission

Counts: Pass 1, Gap 4. Total 5.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-22.1 | The create succeeds | Pass | `api/tests/test_users_api.py::test_role_change_grants_contributor` |
| AT-22.2 | The memberships are the same as before the promotion | Gap | Gap. No test reads the memberships after a viewer promotion |
| AT-22.3 | The read gets 404 | Gap | Gap. No test reads a restricted project after a promotion |
| AT-22.4 | Each request is denied | Gap | Gap. Partial: `api/tests/test_admin_denials.py::test_non_administrators_denied` uses a fixture Contributor, not a promoted viewer |
| AT-22.5 | The screen confirms the new role | Gap | Gap. Partial: `web/src/AdminUsers.test.tsx` changes the role of an administrator, not of a viewer |

### AT-24 Local permission changes and suspension

Counts: Pass 9. Total 9.

| Case | Expected outcome | State | Evidence on `9f15750` |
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

Counts: Pass 9, Gap 2. Total 11.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-38.1 | The read succeeds | Pass | `api/tests/test_projects_api.py::test_viewer_reads_project_detail` |
| AT-38.2 | The request is denied | Pass | `api/tests/test_project_create_api.py::test_viewer_cannot_create` |
| AT-38.3 | The request is denied | Pass | `api/tests/test_task_create_api.py::test_viewer_cannot_create` |
| AT-38.4 | Each request gets 404 | Pass | `api/tests/test_task_edit_denials.py::test_not_readable` |
| AT-38.5 | The request gets 404 | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-38.8 | The request gets 404 | Pass | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` |
| AT-38.9 | The request gets 404 | Pass | `api/tests/test_task_drop_api.py::test_denied_drop_is_not_found` |
| AT-38.10 | Each request gets the missing-task answer | Pass | `api/tests/test_project_link_denials.py::test_denials_match_missing_task` |
| AT-38.11 | The request gets 404 | Gap | Gap. No test sends a team change as a Portfolio viewer |
| AT-38.6 | Each request is denied | Pass | `api/tests/test_admin_denials.py::test_non_administrators_denied` |
| AT-38.7 | The request gets 404 | Gap | Gap. No test sends a viewer `GET /api/v1/tasks/{id}` on a readable project |

### AT-39 Grants do not confer Contributor

Counts: Pass 5. Total 5.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-39.1 | The user stays a Portfolio viewer | Pass | `api/tests/test_memberships_api.py::test_member_viewer_stays_viewer` |
| AT-39.2 | The request is denied | Pass | `api/tests/test_board_api.py::test_viewer_board_denied` |
| AT-39.4 | The request gets 403 | Pass | `api/tests/test_task_create_api.py::test_viewer_cannot_create` |
| AT-39.5 | The request gets 404 | Pass | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` |
| AT-39.3 | The next write is denied | Pass | `api/tests/test_users_api.py::test_role_change`, `api/tests/test_project_create_api.py::test_downgraded_owner_cannot_create` |

### AT-41 Viewer task counts without details

Counts: Pass 10, Gap 1. Total 11.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-41.1 | The task counts of each column are correct | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts` |
| AT-41.2 | The answer holds no task display ID | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts` |
| AT-41.3 | The request is denied | Pass | `api/tests/test_board_api.py::test_viewer_board_denied` |
| AT-41.4 | The request gets 404 | Gap | Gap. No test sends a viewer `GET /api/v1/tasks/{id}` on a readable project |
| AT-41.5 | The request is denied | Pass | `api/tests/test_task_activity_api.py::test_activity_not_readable` |
| AT-41.6 | The restricted project is absent from the list | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts`, `api/tests/test_task_selectors.py::test_counted_project_tasks` |
| AT-41.7 | The counts hold nothing of the restricted project | Pass | `api/tests/test_task_counts.py::test_viewer_reads_counts`, `api/tests/test_task_selectors.py::test_counted_project_tasks` |
| AT-41.8 | The answer is the same as for a missing project | Pass | `api/tests/test_projects_api.py::test_invisible_project_same_as_missing` |
| AT-41.9 | The request gets 403 | Pass | `api/tests/test_my_tasks_api.py::test_viewer_forbidden` |
| AT-41.10 | The result is empty | Pass | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` |
| AT-41.11 | The project is absent from the results | Pass | `api/tests/test_search_api.py::test_empty_suffix_lists_the_type` |

### AT-83 Viewer live subscriptions

Counts: Pass 3. Total 3.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-83.1 | The subscription is denied with the answer for a missing record | Pass | `api/tests/test_live_subscribe.py::test_denial_is_not_found` |
| AT-83.2 | The subscription is denied with the answer for a missing record | Pass | `api/tests/test_live_subscribe.py::test_denial_is_not_found` |
| AT-83.3 | The two denials are the same bytes | Pass | `api/tests/test_live_subscribe.py::test_hidden_equals_missing` |

### AT-86 Operational task live events

Counts: Pass 3. Total 3.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-86.1 | Only Contributor members of the responsible team and administrators receive the event | Pass | `api/tests/test_live_access_change.py::test_operational_task_recipients` |
| AT-86.2 | No frame names the task | Pass | `api/tests/test_live_access_change.py::test_operational_task_recipients` |
| AT-86.3 | No event carries a team label or a field value | Pass | `api/tests/test_live_access_change.py::test_team_change` |

### AT-88 Subscription closure on access loss

Counts: Pass 3, Gap 6. Total 9.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-88.1 | The server closes the subscription | Pass | `api/tests/test_live_access_change.py::test_membership_removal_closes` |
| AT-88.2 | The server closes the subscription | Gap | Gap. Partial: `api/tests/test_live_access_change.py::test_downgrade_closes` uses an organisation-visible board. `api/tests/test_live_set_examination.py::test_set_examination_matches_per_user` decides a restricted board closure without a socket (updated) |
| AT-88.3 | The server closes the connection | Gap | Gap. Partial: `api/tests/test_live_access_change.py::test_suspension_closes_connection` uses an organisation-visible board, not a restricted one |
| AT-88.4 | The closure comes within 5 seconds | Gap | Gap. Partial: `api/tests/test_live_access_change.py::test_membership_removal_closes` starts its clock after the HTTP answer of the removal (`_leave_platform()`), not at the commit. A slow answer can hide a late closure |
| AT-88.8 | The closure comes within 5 seconds | Gap | Gap. Partial: `api/tests/test_live_access_change.py::test_downgrade_closes` uses an organisation-visible board |
| AT-88.9 | The closure comes within 5 seconds | Gap | Gap. Partial: `api/tests/test_live_session_end.py::test_suspension_closes` uses no board subscription |
| AT-88.5 | No frame checked under the old authority arrives | Gap | Gap. Partial: `api/tests/test_live_at102.py::test_point1_revocation_first` holds the hand-off before the first access check, not after a frame was checked under the old authority |
| AT-88.6 | The client shows a non-disclosing message | Pass | `web/src/BoardLive.test.tsx` "subscription.closed purges the board at once and the reload shows the denial". Added by packet 029 (updated) |
| AT-88.7 | The subscription stays open | Pass | `api/tests/test_live_access_change.py::test_remaining_route_keeps` |

### AT-89 Live connection and session deadlines

Counts: Pass 5, Gap 3. Total 8.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-89.1 | The server closes the connection at the deadline | Pass | `api/tests/test_live_deadlines.py::test_idle_deadline` |
| AT-89.2 | The server closes the connection at the deadline | Gap | Gap. Partial: `api/tests/test_live_deadlines.py::test_idle_deadline` sends heartbeat frames only, no event frames |
| AT-89.3 | The server closes the connection | Pass | `api/tests/test_live_deadlines.py::test_absolute_deadline` |
| AT-89.6 | The server closes the connection at the deadline | Gap | Gap. Partial: `api/tests/test_live_deadlines.py::test_absolute_deadline` sends heartbeat frames only, no event frames |
| AT-89.4 | The server closes the connection | Pass | `api/tests/test_live_session_end.py::test_sign_out_closes` |
| AT-89.7 | The server closes the connection with `session_ended` | Pass | `api/tests/test_live_at102.py::test_sign_out_first_stops_frame` |
| AT-89.5 | The server closes the connection | Pass | `api/tests/test_live_session_end.py::test_suspension_closes` |
| AT-89.8 | The server closes the connection | Gap | Gap. Partial: `api/tests/test_live_session_end.py::test_suspension_closes` sends no event frames during the suspension |

### AT-90 No replay after access loss

Counts: Pass 2, Gap 3. Total 5.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-90.1 | The server replays no event | Pass | `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` |
| AT-90.2 | The answer is the non-disclosing not-found answer | Pass | `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` |
| AT-90.5 | The answer is the 404 not-found answer | Gap | Gap. Partial: `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` checks the 404 status only, not the not-found body (03-access-control, section 5.2) |
| AT-90.3 | The client refetches its open views | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a reconnect drops the reloads of the old connection and loads the board again" and `web/src/TaskLive.test.tsx` "the board and the task page both reload after a reconnect" reconnect with access intact, not after access loss (updated) |
| AT-90.4 | No data of that project shows | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a reconnect to a lost board shows the denial and removes every card" covers the board only, not the task page (updated) |

### AT-92 Reorder denial and restricted-board reorder

Counts: Pass 11, Gap 2. Total 13.

| Case | Expected outcome | State | Evidence on `9f15750` |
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
| AT-92.12 | The answer holds no hidden card, position or count | Gap | Gap. Partial: `api/tests/test_live_at92.py::test_ungranted_reads_unchanged` compares two reads, but does not assert that hidden cards, positions or counts are absent |
| AT-92.13 | The subscription is denied with the answer for a missing record | Pass | `api/tests/test_live_subscribe.py::test_denial_is_not_found` (the `contributor` and `board(PRIVATE)` case) |
| AT-92.7 | No frame or answer holds a rank value | Pass | `api/tests/test_live_frames.py::test_reorder_frame_and_hidden_reorder`, `api/tests/test_demo_slice.py::test_no_rank_in_any_response` |
| AT-92.8 | The answer is the same as for a missing neighbour | Gap | Gap. No project board reorder names a hidden neighbour. `test_unreadable_neighbour_counts_as_left` uses a team board |

### AT-100 No client sequence on live frames

Counts: Pass 2, Gap 1. Total 3.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-100.1 | The watchers receive the same frames in both runs | Pass | `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` |
| AT-100.2 | The refetches return the same data in both runs | Gap | Gap. Partial: `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` compares the refetches of both runs, but leaves `detail_revision` out of the comparison |
| AT-100.3 | No frame carries a sequence, a resume token, a count, a field value or the disclosure revision | Pass | `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` |

### AT-102 Revocation during hand-off

Counts: Pass 4, Gap 7. Total 11.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-102.1 | No event under the old authority is handed over | Gap | Gap. Partial: `api/tests/test_live_at102.py::test_point1_revocation_first` holds the hand-off before the first access check, not after it |
| AT-102.2 | Only the frame handed over before the commit arrives | Pass | `api/tests/test_live_at102.py::test_point1_hand_off_first` |
| AT-102.3 | No queued event under the old authority is handed over | Pass | `api/tests/test_live_at102.py::test_point2_queued_events` |
| AT-102.11 | No queued frame leaves on the strength of its earlier revision | Gap | Gap. Partial: `api/tests/test_live_at102.py::test_point2_queued_events` implies it, but does not isolate the revision |
| AT-102.4 | No event under the old authority is handed over | Gap | Gap. Partial: `api/tests/test_live_at102.py::test_point3_fan_out_stopped` creates no event while the fan-out is stopped |
| AT-102.5 | The frame is not handed over | Pass | `api/tests/test_live_at102.py::test_sign_out_first_stops_frame` |
| AT-102.6 | The sign-out waits for the hand-off | Pass | `api/tests/test_live_at102.py::test_hand_off_first_sign_out_waits` |
| AT-102.7 | The closure comes within 5 seconds | Gap | Gap. Partial: `api/tests/test_live_watch_order.py::test_stalled_examination_closes_within_deadline` starts its clock after the HTTP answer of the removal, not at the commit |
| AT-102.8 | The closure comes within 5 seconds | Gap | Gap. Partial: `api/tests/test_live_at102.py::test_point1_revocation_first` holds the hand-off before the first access check |
| AT-102.9 | The closure comes within 5 seconds | Gap | Gap. Partial: `api/tests/test_live_at102.py::test_point2_queued_events` starts its clock after the removal returns, not at the commit |
| AT-102.10 | The closure comes within 5 seconds | Gap | Gap. Partial: `api/tests/test_live_at102.py::test_point3_fan_out_stopped` starts its clock after the removal returns, not at the commit |

### AT-105 Project-link attach and visibility confirmation

Counts: Pass 4. Total 4.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-105.1 | The request gets the answer for a missing task | Pass | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` |
| AT-105.2 | The request gets the answer for a missing task | Pass | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` |
| AT-105.3 | The change succeeds | Pass | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` |
| AT-105.4 | The confirmation shows the description that becomes visible to readers of B | Pass | `api/tests/test_project_link_options.py::test_restricted_to_organisation_choice`, `web/src/TaskProjectLink.test.tsx` "the confirmation shows what becomes visible" |

### AT-106 Write authority under concurrent revocation

Counts: Pass 10, Gap 2. Total 12.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-106.1 | The move is rejected | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.10 | Nothing of the move commits | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.2 | The move stays committed | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.3 | The request is denied | Pass | `api/tests/test_project_link_access.py::test_at106_downgrade` |
| AT-106.4 | The move is rejected | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.11 | Nothing of the move commits | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.5 | The move stays committed | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.6 | The request is denied | Pass | `api/tests/test_project_link_access.py::test_at106_owner_transfer` |
| AT-106.7 | The move is rejected | Gap | Gap. Pending decision Q6. Contradicting: `api/tests/test_project_link_access.py::test_at106_grant_removal` asserts that the move commits in this order (updated) |
| AT-106.12 | Nothing of the move commits | Gap | Gap. Pending decision Q6. Contradicting: `api/tests/test_project_link_access.py::test_at106_grant_removal` asserts that the move commits in this order (updated) |
| AT-106.8 | The move commits | Pass | `api/tests/test_project_link_access.py::test_at106_grant_removal` |
| AT-106.9 | The read gets 404 | Pass | `api/tests/test_project_link_access.py::test_at106_grant_removal` |

### AT-107 Client purge on partial access loss

Counts: Pass 2, Gap 7. Total 9.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-107.1 | The control names only the affected view | Gap | Gap. Partial: `api/tests/test_live_access_change.py::test_membership_removal_closes` closes only the R subscription of one connection. No test has two tabs on the R board (updated) |
| AT-107.6 | The control carries no disclosure revision | Gap | Gap. Partial: `api/tests/test_live_access_change.py::test_membership_removal_closes` checks the control frame of one connection. No test has two tabs during the access loss (updated) |
| AT-107.8 | Each connection receives the purge control | Gap | Gap. Partial: `api/tests/test_live_access_change.py::test_membership_removal_closes` uses one connection |
| AT-107.2 | Both tabs remove every R card and value from views, caches and stored query data | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a purge with the create form and the filters open leaves no text of any read answer" checks the page text of one tab, not caches or stored query data (updated) |
| AT-107.9 | Both tabs refetch their open views | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "subscription.closed purges the board at once and the reload shows the denial" shows the refetch of one tab. No test has two tabs (updated) |
| AT-107.3 | The drag is cancelled | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "subscription.closed during a drag ends the drag with the lost-drag notice" covers one rendered board. No test has two tabs during the access loss (updated) |
| AT-107.4 | The editor shows no R data | Gap | Gap. Partial: `web/src/TaskLive.test.tsx` "subscription.closed purges the page and the editor at once, then the reload shows not found" covers the editor of one tab, not both tabs (updated) |
| AT-107.5 | The user receives no purge control | Pass | `api/tests/test_live_access_change.py::test_no_refetch_without_difference` |
| AT-107.7 | After the refetch, the view holds no R card or value | Pass | `web/src/BoardLive.test.tsx` "view.refetch drops the queued reloads, purges the board and keeps only what the reload returns". Added by packet 029 (updated) |

### AT-108 Browser state after sign-out and account switch

Counts: Pass 23, Gap 17. Total 40.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-108.1 | Tab one clears the signed-in state before it renders | Gap | Gap. Partial: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" checks the history state and storage of tab one after the signed-out view shows, not before it renders |
| AT-108.14 | Tab two clears its session storage | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 50048800750 |
| AT-108.16 | Tab two shows the signed-out view | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 50048800750 |
| AT-108.17 | Tab two holds no board return state of A | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 50048800750 |
| AT-108.18 | Local storage and Cache Storage hold no entry of A | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 50048800750 |
| AT-108.19 | The history state of each background tab holds no data of A before its first frame | Gap | Gap. Partial: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" checks the history state after the signed-out view, not before the first frame (updated) |
| AT-108.20 | No cached page or Cache Storage entry of A reaches a frame of a background tab | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 50048800750. Added by packet 029 strict frame check (updated) |
| AT-108.21 | The history state of each background tab holds no data of A before its first frame | Gap | Gap. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" checks the history state after B shows, not before the first frame (updated) |
| AT-108.22 | No cached page or Cache Storage entry of A reaches a frame of a background tab | Gap | Gap. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" seeds only session storage, so A has no Cache Storage entry to leak (updated) |
| AT-108.23 | No frame of a background tab shows stored query data of A | Gap | Gap. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" runs the strict frame check, but its forbidden list leaves out the board filter "page list" of A (updated) |
| AT-108.24 | The history state of each background tab holds no data of A before its first frame | Gap | Gap. Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" checks the history state after the signed-out view only (updated) |
| AT-108.25 | No cached page or Cache Storage entry of A reaches a frame of a background tab | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 50048800750. Added by packet 029 strict frame check (updated) |
| AT-108.26 | No frame of a background tab shows stored query data of A | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 50048800750. Added by packet 029 strict frame check (updated) |
| AT-108.35 | Each background tab clears its cached pages before it renders anything | Gap | Gap. Partial: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" proves the clear with no focus, not before the first render (updated) |
| AT-108.36 | Each background tab clears its stored query data before it renders anything | Gap | Gap. Partial: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" checks the storage after the signed-out view, not before the first render (updated) |
| AT-108.37 | Each background tab clears its cached pages before it renders anything | Gap | Gap. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" checks the clear after B shows, not before the first render (updated) |
| AT-108.38 | Each background tab clears its stored query data before it renders anything | Gap | Gap. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" checks the storage after B shows, not before the first render (updated) |
| AT-108.39 | Each background tab clears its cached pages before it renders anything | Gap | Gap. Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" checks the clear after the signed-out view, not before the first render (updated) |
| AT-108.40 | Each background tab clears its stored query data before it renders anything | Gap | Gap. Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" checks the storage after the signed-out view, not before the first render (updated) |
| AT-108.15 | No frame of tab two shows data of A | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 50048800750. Added by packet 029. The strict check runs before tab two gets the focus (updated) |
| AT-108.2 | No data of A shows | Pass | `e2e/tests/at108-back-forward.spec.ts` "Back and Forward after sign-out, and for the next user, show no data of A (AT-108)". E2E run 50048800750 |
| AT-108.3 | No data of A shows | Pass | `e2e/tests/at108-restored-tab.spec.ts` "a tab restored from the back-forward cache shows no data of A (AT-108)". E2E run 50048800750 |
| AT-108.4 | Only the fresh screen of B shows | Pass | `web/src/App.test.tsx` "a resumed tab that finds another user shows only the fresh screen of that user" |
| AT-108.31 | The sign-in link shows | Pass | `web/src/App.test.tsx` "a resumed tab that finds no session shows the sign-in link and empty storage" |
| AT-108.34 | The browser storage is empty | Gap | Gap. Partial: `web/src/App.test.tsx` "a resumed tab that finds no session shows the sign-in link and empty storage" checks `localStorage` only, not `sessionStorage`, IndexedDB or Cache Storage |
| AT-108.32 | No seeded entry of A remains | Pass | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)". E2E run 50048800750 |
| AT-108.33 | No entry of A remains | Gap | Gap. Accepted for now by PM-34 A. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" finds no shared entry, but A stores none (updated) |
| AT-108.5 | No URL or history entry holds a name, title or field value | Gap | Gap. Partial: the eight AT-108 scenario tests of AT-108.6 check every address and history write. `e2e/tests/at108-account-switch.spec.ts` "after an account switch the task opening comes from the answer to B (AT-108)" checks history writes but no address (updated) |
| AT-108.6 | Each answer carries `Cache-Control: no-store` | Gap | Gap. Partial: eight AT-108 scenario tests record the `Cache-Control` header of every `/api/v1/` answer. `e2e/tests/at108-account-switch.spec.ts` "after an account switch the task opening comes from the answer to B (AT-108)" records none (updated) |
| AT-108.7 | No data of A shows | Pass | `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)". E2E run 50048800750. Added by packet 029 strict frame check (updated) |
| AT-108.27 | No data of A shows | Pass | `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)". E2E run 50048800750. Added by packet 029 strict frame check (updated) |
| AT-108.28 | No frame shows data of A | Pass | `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)". E2E run 50048800750 |
| AT-108.8 | No signed-in data shows | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 50048800750. Added by packet 029 strict frame check (updated) |
| AT-108.13 | The next action signs in again | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 50048800750 |
| AT-108.29 | No data of A shows | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 50048800750 |
| AT-108.30 | No frame shows data of A | Pass | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)". E2E run 50048800750 |
| AT-108.9 | The purge clears the same state in both orders | Pass | `e2e/tests/at108-screen-signed-out.spec.ts` "a screen 401 and the /me 401 purge the same state: ${order.name} (AT-108)". E2E run 50048800750 |
| AT-108.10 | B does not get the stored choice of A | Pass | `web/src/BoardNarrowAccount.test.tsx` "a cold start as account B does not get the stored choice of account A" |
| AT-108.11 | Every stored choice of A is removed | Pass | `web/src/BoardNarrowAccount.test.tsx` "a cold start as account B on the project list removes every choice of account A" |
| AT-108.12 | No queued refetch runs after the session ends | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a 4001 close reports the session end and no queued reload goes out after it" and `web/src/AppLive.test.tsx` "a %s drops the stale board units that are %s" cover one tab. No test signs out in one of two tabs (updated) |

### AT-110 Administrator bootstrap

Counts: Pass 5, Gap 1. Total 6.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-110.1 | The person is a Portfolio viewer only | Pass | `api/tests/test_operator.py::test_first_sign_in_without_admin_is_viewer` |
| AT-110.2 | The person is an administrator | Pass | `api/tests/test_operator.py::test_bootstrap_creates_administrator` |
| AT-110.3 | The audit records the run | Pass | `api/tests/test_operator.py::test_bootstrap_creates_administrator` |
| AT-110.4 | No second profile is created | Pass | `api/tests/test_operator.py::test_bootstrap_rerun_changes_nothing` |
| AT-110.5 | The second profile does not change | Gap | Gap. No test reruns the command with a second profile |
| AT-110.6 | The command is rejected | Pass | `api/tests/test_operator.py::test_bootstrap_refuses_other_issuer` |

### AT-111 Last-administrator recovery

Counts: Pass 4, Gap 4. Total 8.

| Case | Expected outcome | State | Evidence on `9f15750` |
|---|---|---|---|
| AT-111.1 | The suspension succeeds at once, with no transfer step | Pass | `api/tests/test_users_api.py::test_suspend_administrators` |
| AT-111.2 | The service refuses with `409 last_administrator` | Gap | Gap. Partial: `api/tests/test_users_api.py::test_suspended_administrator_does_not_count` starts with a fixture administrator that is already suspended. It does not suspend and then downgrade in that order |
| AT-111.3 | The person is a Portfolio viewer only | Pass | `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended` |
| AT-111.4 | The command refuses the profile | Pass | `api/tests/test_operator.py::test_bootstrap_refuses_suspended_profile` |
| AT-111.5 | That person is an administrator | Pass | `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended` |
| AT-111.6 | The audit records the command run | Gap | Gap. Partial: `api/tests/test_operator.py::test_bootstrap_creates_administrator` checks the audit of a first bootstrap, not of the recovery run |
| AT-111.7 | The audit records the suspension of B | Gap | Gap. No test reads the audit of an administrator suspension |
| AT-111.8 | The audit records the downgrade of A | Gap | Gap. Pending decision Q5. No test reads the audit of the downgrade (updated) |
