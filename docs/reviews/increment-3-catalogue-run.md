# Increment 3 catalogue run on the acceptance commit

| | |
|---|---|
| **Document** | `docs/reviews/increment-3-catalogue-run.md` |
| **Packet** | 118 (`docs/specs/118-i3-acceptance-run.md`), build plan row I3-23 of spec 065 |
| **Date** | 2026-12-25 |
| **Acceptance commit** | `c702e18` (merge of PR #180, packet 114), the first run (sections 2 to 9) |
| **Rerun** | `ac06552` (merge of PR #204, packet 140), 2026-12-28, packet 141 (`docs/specs/141-i3-acceptance-rerun.md`), section 10 |
| **Catalogue** | `docs/acceptance/increment-3-catalogue.md` (packet 115, evidence at `db2de8c`) |
| **Status** | Evidence for the approver. This record decides nothing. David Tidey accepted Increment 3 on 2026-12-28 (DEC-60.6). The "Answer (2026-12-28, DEC-60.n)" lines of section 10 give the answers (revised 2026-12-28, DEC-60) |
| **Approver** | David Tidey (DEC-37.1) |

## 1. Purpose and scope

This record holds the run of the atomic Increment 3 catalogue on one acceptance commit (TEST-01, I3-23).

- Each of the 548 child cases of the catalogue has one state in this record.
- The case texts stay in the catalogue. This record repeats the expected outcome of each case only to make the tables readable.
- `docs/reviews/increment-3-acceptance.md` uses these results for the parent tests, the deliverables and the items for the approver.
- This record decides nothing. It changes no requirement, marker, decision, test or case text.
- DEC-60.5 allows one pointer to this record in the status line of the catalogue. Nothing else in the catalogue changes. (revised 2026-12-28, DEC-60.5) Superseded by DEC-60.5: "The catalogue file does not change. Spec 115 does not allow a later packet to edit it, so its header status line also stays unchanged."
- The state column and the counts of section 10 give the rerun on `ac06552`. The "Answer (2026-12-28, DEC-60.n)" lines of section 10 give the current state. (added 2026-12-28, DEC-60)

## 2. Acceptance commit and runs

Sections 2 to 9 give the first run, on `c702e18`. Section 10 gives the rerun on `ac06552` (packet 141).

The worktree of packet 118 started from `c702e18`. Packet 118 changes no code and no test, so each run on the worktree is a run on `c702e18`. Every run used throwaway containers. No run connected to `pm_app_dev` or `pm_app_demo`.

| Run | Command or source | Result on `c702e18` |
|---|---|---|
| pytest | `UV_NO_SYNC=1 make test`, with a JUnit report | 5,359 passed, 0 failed, 0 skipped, in 25.8 minutes |
| Vitest | `make test` | 1,532 passed and 1 failed of 1,533 tests in 75 files. The failed test is `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it". At line 683, `aria-disabled` was null, not "true". No case cites this test. It passed alone (1.7 s), and its whole file passed alone (72 tests, 42.4 s), at a load average of 5.8 |
| Web build and the no-eval check | `npm --prefix web run build` and `npm --prefix web run check:no-eval` | `make test` stopped after the Vitest failure, so these two steps ran alone on the same worktree. The production build passed. "No eval or Function constructor in dist." |
| Playwright smoke test | `flock /dev/shm/pm-e2e.lock make e2e-dev`, in parallel with `make test` | 142 passed, 0 failed, 0 skipped of 142 tests in 47 files, in 13.9 minutes. The load average was about 4 to 7. "Cleanup: no container, network, volume, image tag or folder of the run remains." `make e2e-clean` did not run, because the run left nothing and the command also removes the runs of other packets |
| Second run, with the packet files | `UV_NO_SYNC=1 make test` and `flock /dev/shm/pm-e2e.lock make e2e-dev` on the packet commit, which adds only Markdown files | pytest: 5,359 passed in 25.4 minutes. Vitest: 1,532 passed and 1 failed. The failed test is `web/src/DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed". The preview form still showed "The choices are being refreshed." without the comment text. No case cites this test. It passed alone, and its whole file passed alone (32 tests). The whole Vitest suite then passed alone: 1,533 passed in 75 files. The build and the no-eval check passed alone. Playwright: 142 passed, 0 failed, in 13.9 minutes. Cleanup complete |
| `E2E` workflow run 51808712067 | GitHub, push to `main` on `c702e18`, read with the public REST API at about 16:20 UTC | Completed, conclusion success. Job `e2e` ran from 15:59:05 to 16:17:45 UTC |
| `CI` workflow run 51808712030 | GitHub, push to `main` on `c702e18`, read with the public REST API at about 16:20 UTC | Completed, conclusion failure. Job `test` failed in its "Test" step at 16:10:35 UTC. The check annotation names `web/src/CloseOutFocus.test.tsx` "a Move to on the narrow view gives the focus to the column selector", line 102: "AssertionError: expected '' to be 'board-column-choice'". The job log needs authentication, so this packet did not read it. No case cites this test. It passed in the local `make test`. Alone, it failed in 3 of 13 local runs with the same assertion, at a load average of about 2.5 to 3 |

The test inventories of `c702e18` hold 5,359 pytest tests, 1,140 Vitest titles and 142 Playwright tests in 47 files. A script checked that each test that the catalogue cites is in these inventories. All 447 test citations are present.

The check scripts are scratch files of the job in `/dev/shm/p118/tools`. They are not kept. A reader can repeat each check with this method:

1. Inventories: run `pytest --collect-only -q -o addopts=""` from the repository root. Run `npx vitest list --json=<file>` in `web/`. Run `npx playwright test --list` in `e2e/`, with any value in `PM_E2E_BASE_URL`.
2. Case rows: read each row of section 9 that starts with `| AT-nn.m |`. Take the third cell as the state. Count the states for each parent and in total, and compare them with section 4.
3. Citations: in the fourth cell, find each `` `path::test` `` reference and each `` `path` "title" `` reference. Look up the pytest name with and without its parameters. Look up a Vitest title as the whole name or as the part after the last " > ". Look up a Playwright title as the last part of a list line. Look up a Playwright step title in the source of its spec file.
4. Results: run pytest with `--junitxml`. A cited pytest test passes when every parameter set of it passes. A cited Playwright test passes when the list reporter of `make e2e-dev` marks it with a pass mark and no retry failed.
5. Changed tests: run `git diff --stat db2de8c c702e18 -- api/tests web/src e2e tests`. Compare the body of each changed test that the catalogue cites.

The logs of the runs are in `/dev/shm/p118` on the run host: `make-test-1.log`, `pytest-junit.xml`, `e2e-1.log`, `pytest-ids.txt`, `vitest-list.json` and `pw-list.txt`. They are scratch files of the job, and they are not kept.

## 3. State values

| State | Meaning |
|---|---|
| Pass | Every test that the case cites passed in the runs of section 2. A Playwright case cites the local `make e2e-dev` run and `E2E` run 51808712067 (DEC-47.11) |
| Fail | A cited test fails on the acceptance commit. The row gives the cause that the log shows |
| Manual pending | A manual session that David runs: `docs/reviews/increment-3-manual-sessions.md` |
| Gap | No evidence on main for the whole expected outcome. "Partial:" names a test that proves a part |
| Deferred | A decision defers the evidence of the case with the four DEC-37.2 fields. The row cites the decision |

Rules of this run:

- 06, 03 and 07 decide each expected outcome. A test that proves less gives a Gap, never a Pass.
- A case fails when one run on the acceptance commit fails. A failed test runs again alone once, and the row gives both results.
- A manual case keeps Manual pending until its session passes. Its partial automated check does not make it Pass.
- The Gap rows keep the text of the catalogue, so the reader sees what is missing.
- "(updated)" after the evidence marks a case whose evidence differs from the catalogue.
- No case is Deferred. Catalogue section 10 holds the parts of later increments. They give no case, and no DEC defers an Increment 3 case.

## 4. Counts

### 4.1 Totals

David Tidey ran the five manual cases on `733ab54`, a later commit of main than the acceptance commit, as the session script allows.

| State | Cases on `c702e18` (five manual cases on `733ab54`) |
|---|---|
| Pass | 453 |
| Fail | 0 |
| Manual pending | 0 |
| Gap | 95 |
| Deferred | 0 |
| **Total** | **548** |

Pass cases that rest on a reading for David (`docs/reviews/increment-3-acceptance.md`, section 9.2). These 18 cases stay Pass unless David reads the rule differently. No state or count changes:

- item 9: AT-106.16 and AT-106.20
- item 11: AT-29.3 and AT-29.6
- item 15: AT-58.5 and AT-58.6
- item 21: AT-80.4 and AT-81.1 to AT-81.5
- item 24: AT-97.25 and AT-97.26
- item 25: AT-61.5, AT-61.10 and AT-61.21
- item 32: AT-11.2.

### 4.2 Counts per catalogue section

| Section of the catalogue | Parents | Pass | Fail | Manual pending | Gap | Deferred | Total |
|---|---|---|---|---|---|---|---|
| 4. Core workflow and team board | 10 | 89 | 0 | 0 | 9 | 0 | 98 |
| 5. Real-time | 3 | 9 | 0 | 0 | 13 | 0 | 22 |
| 6. Custom fields | 12 | 206 | 0 | 0 | 27 | 0 | 233 |
| 7. Access (03) | 26 | 149 | 0 | 0 | 46 | 0 | 195 |
| **Total** | **51** | **453** | **0** | **0** | **95** | **0** | **548** |

### 4.3 Counts per parent, Increment 3 parts only

The counts cover the Increment 3 child cases of each parent. TEST-01 reports a parent as passed only when all its child cases pass. So the full parent verdict stays pending until the parts of the other increments pass.

| Parent | Section | Pass | Fail | Manual pending | Gap | Deferred | Total |
|---|---|---|---|---|---|---|---|
| AT-04 | 4 | 9 | 0 | 0 | 1 | 0 | 10 |
| AT-06 | 4 | 4 | 0 | 0 | 0 | 0 | 4 |
| AT-08 | 4 | 14 | 0 | 0 | 1 | 0 | 15 |
| AT-09 | 4 | 6 | 0 | 0 | 2 | 0 | 8 |
| AT-10 | 4 | 8 | 0 | 0 | 1 | 0 | 9 |
| AT-11 | 4 | 4 | 0 | 0 | 1 | 0 | 5 |
| AT-29 | 4 | 10 | 0 | 0 | 1 | 0 | 11 |
| AT-31 | 4 | 8 | 0 | 0 | 0 | 0 | 8 |
| AT-95 | 4 | 16 | 0 | 0 | 2 | 0 | 18 |
| AT-139 | 4 | 10 | 0 | 0 | 0 | 0 | 10 |
| AT-62 | 5 | 7 | 0 | 0 | 10 | 0 | 17 |
| AT-64 | 5 | 2 | 0 | 0 | 1 | 0 | 3 |
| AT-130 | 5 | 0 | 0 | 0 | 2 | 0 | 2 |
| AT-54 | 6 | 11 | 0 | 0 | 0 | 0 | 11 |
| AT-55 | 6 | 42 | 0 | 0 | 2 | 0 | 44 |
| AT-56 | 6 | 13 | 0 | 0 | 0 | 0 | 13 |
| AT-57 | 6 | 12 | 0 | 0 | 1 | 0 | 13 |
| AT-58 | 6 | 11 | 0 | 0 | 5 | 0 | 16 |
| AT-59 | 6 | 5 | 0 | 0 | 2 | 0 | 7 |
| AT-60 | 6 | 15 | 0 | 0 | 5 | 0 | 20 |
| AT-61 | 6 | 20 | 0 | 0 | 2 | 0 | 22 |
| AT-97 | 6 | 26 | 0 | 0 | 3 | 0 | 29 |
| AT-99 | 6 | 14 | 0 | 0 | 5 | 0 | 19 |
| AT-122 | 6 | 21 | 0 | 0 | 1 | 0 | 22 |
| AT-123 | 6 | 16 | 0 | 0 | 1 | 0 | 17 |
| AT-15 | 7 | 6 | 0 | 0 | 0 | 0 | 6 |
| AT-16 | 7 | 8 | 0 | 0 | 0 | 0 | 8 |
| AT-18 | 7 | 2 | 0 | 0 | 0 | 0 | 2 |
| AT-38 | 7 | 3 | 0 | 0 | 2 | 0 | 5 |
| AT-41 | 7 | 6 | 0 | 0 | 1 | 0 | 7 |
| AT-70 | 7 | 10 | 0 | 0 | 0 | 0 | 10 |
| AT-71 | 7 | 7 | 0 | 0 | 3 | 0 | 10 |
| AT-72 | 7 | 7 | 0 | 0 | 4 | 0 | 11 |
| AT-73 | 7 | 2 | 0 | 0 | 4 | 0 | 6 |
| AT-75 | 7 | 3 | 0 | 0 | 1 | 0 | 4 |
| AT-78 | 7 | 5 | 0 | 0 | 0 | 0 | 5 |
| AT-79 | 7 | 0 | 0 | 0 | 7 | 0 | 7 |
| AT-80 | 7 | 6 | 0 | 0 | 0 | 0 | 6 |
| AT-81 | 7 | 5 | 0 | 0 | 0 | 0 | 5 |
| AT-82 | 7 | 1 | 0 | 0 | 6 | 0 | 7 |
| AT-83 | 7 | 2 | 0 | 0 | 0 | 0 | 2 |
| AT-84 | 7 | 8 | 0 | 0 | 7 | 0 | 15 |
| AT-86 | 7 | 7 | 0 | 0 | 1 | 0 | 8 |
| AT-87 | 7 | 5 | 0 | 0 | 0 | 0 | 5 |
| AT-92 | 7 | 12 | 0 | 0 | 0 | 0 | 12 |
| AT-100 | 7 | 2 | 0 | 0 | 1 | 0 | 3 |
| AT-101 | 7 | 12 | 0 | 0 | 0 | 0 | 12 |
| AT-104 | 7 | 6 | 0 | 0 | 4 | 0 | 10 |
| AT-105 | 7 | 6 | 0 | 0 | 0 | 0 | 6 |
| AT-106 | 7 | 8 | 0 | 0 | 4 | 0 | 12 |
| AT-107 | 7 | 10 | 0 | 0 | 1 | 0 | 11 |

## 5. Cases that are not Pass

### 5.1 Fail

No case fails. Three tests failed outside the cited evidence. Section 2 gives each one:

- `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" failed once in the local `make test` and passed alone.
- `web/src/CloseOutFocus.test.tsx` "a Move to on the narrow view gives the focus to the column selector" failed in `CI` run 51808712030 and in 3 of 13 local runs alone. `docs/reviews/increment-3-acceptance.md`, item N2, names it for the approver.
- `web/src/DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed" failed once in the second local `make test` and passed alone.

### 5.2 Manual pending

No case is Manual pending. David Tidey ran sessions S1 to S5 of `docs/reviews/increment-3-manual-sessions.md` on 2026-12-28 on `733ab54`. Each session passed:

| Case | Session | Result | Partial automated check |
|---|---|---|---|
| AT-31.10 | S1 | Pass | `e2e/tests/comments.spec.ts` adds the comment and opens the edit by keyboard, but clicks "Save comment" |
| AT-31.11 | S2 | Pass | The Playwright journey clicks Hide and Unhide. The Vitest test presses Enter in jsdom, not in a browser |
| AT-31.12 | S3 | Pass | None |
| AT-31.13 | S4 | Pass | The Playwright journey clicks Hide and Unhide in Chromium |
| AT-31.17 | S5 | Pass | The Vitest test checks the focus and the draft, not the speech |

### 5.3 Gap

95 cases are Gap. Section 9 gives each one with the text of the catalogue. `docs/reviews/increment-3-acceptance.md`, section 8, groups them by a proposed closing packet.

## 6. Changes since the catalogue evidence at `db2de8c`

Packets 115, 116 and 114 merged after `db2de8c`. Packets 116 and 114 changed tests:

| File | Change | Effect on the catalogue |
|---|---|---|
| `api/tests/test_field_change_api.py` | Packet 116 adds `test_malformed_option_id_rejected` and `test_organisation_change_reaches_every_state`, and imports `RESEARCH` | The cited tests of the file keep their names and bodies |
| `api/tests/test_field_change_activity.py` (new) | Packet 114 adds six tests of the one-statement activity write and of the job entries | `test_job_entries_removal_to_empty` closes AT-60.8 |
| `api/tests/test_field_change_live.py` | Packet 116 builds the checks with `TaskIds.of(...)` | No cited test |
| `api/tests/test_field_change_recovery.py` | Packet 116 corrects a comment | No cited test |
| `api/tests/test_live_check_size.py` (new) | Packet 116 adds the live check size tests | No cited test |

Cases that changed state against the catalogue plan:

| Case | Catalogue plan | State on `c702e18` | Reason |
|---|---|---|---|
| AT-60.8 | Gap. Partial: `test_multi_select_removal` checks the stored values only | Pass (updated) | `api/tests/test_field_change_activity.py::test_job_entries_removal_to_empty` (packet 114, PR #180) removes an option of a multi-select field with the mapping to empty. It reads exactly one job entry for each of the two changed tasks |

No cited test was renamed or moved. Every other case cites the test name of the catalogue.

## 7. Parallel packets

- Packet 117 (field change state on the task page, field list refresh) runs at the same time. It is not on `c702e18`. This record does not read its files.
- Its scope is near AT-58 and the screen cases of AT-54 and AT-57. We recommend a rerun of their cited tests on the next acceptance commit after packet 117 merges.

## 8. The catalogue

The catalogue `docs/acceptance/increment-3-catalogue.md` holds the full text of each case: basis, setup, action, expected outcome, source and planned evidence. Its sections 10 to 14 hold the parts of later increments, the gaps, the manual cases, the open items and the questions for David. This record does not repeat them.

## 9. Cases per parent

### AT-04 Project and team board membership

Counts on `c702e18`: Pass 9, Gap 1. Total 10.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-04.1 | The board shows the task of Platform and the task of Data | Pass | `api/tests/test_team_board_api.py::test_at04_team_board_membership` |
| AT-04.2 | The board holds the Platform project task and the Platform operational task | Pass | `api/tests/test_team_board_api.py::test_at04_team_board_membership` |
| AT-04.3 | The board holds no task of Data, project or operational | Pass | `api/tests/test_team_board_api.py::test_at04_team_board_membership` |
| AT-04.4 | The board holds the Data project task and the Data operational task | Pass | `api/tests/test_team_board_api.py::test_at04_team_board_membership` |
| AT-04.5 | The board holds no task of Platform, project or operational | Pass | `api/tests/test_team_board_api.py::test_at04_team_board_membership` |
| AT-04.6 | The Data task is not on the Platform team board | Pass | `api/tests/test_team_board_api.py::test_assignment_does_not_place_a_card` |
| AT-04.7 | The screen shows the project cards and the operational cards together in the same columns | Pass | `web/src/TeamBoard.test.tsx` "AT-04, AT-06: the team board shows project and operational cards together in four columns" |
| AT-04.8 | Both cards are on the Platform team board | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-04, AT-06: both cards are on the team board with the team name" |
| AT-04.9 | The Data team board shows no Platform task | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" |
| AT-04.10 | The screen shows the cards of both teams | Gap | Gap. Partial: `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" shows cards of Platform only |

### AT-06 Four workflow columns

Counts on `c702e18`: Pass 4. Total 4.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-06.4 | The columns are To Do, In Progress, Blocked and Done, in this order | Pass | `api/tests/test_team_board_api.py::test_at06_empty_team_board_shape` |
| AT-06.5 | Each task is in the column of its state | Pass | `api/tests/test_team_board_api.py::test_at06_each_state_in_its_column` |
| AT-06.6 | The screen shows the four labelled columns in the fixed order | Pass | `web/src/TeamBoard.test.tsx` "AT-04, AT-06: the team board shows project and operational cards together in four columns" |
| AT-06.7 | The task is in the Blocked column of the team board | Pass | `api/tests/test_team_board_order_api.py::test_at95_operational_drop_on_team_board` |

### AT-08 Comments, edit and hide

Counts on `c702e18`: Pass 14, Gap 1. Total 15.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-08.1 | The comment is saved with the Contributor as its author | Pass | `api/tests/test_comments_api.py::test_at08_contributor_adds` |
| AT-08.2 | The new comment shows in the Discussion section | Pass | `web/src/TaskDiscussion.test.tsx` "AT-08: a Contributor adds a comment, and focus returns to the box" |
| AT-08.3 | The edit succeeds and the comment holds the new body | Pass | `api/tests/test_comments_api.py::test_author_edits` |
| AT-08.4 | The comment shows the new body with the "Edited" marker | Pass | `web/src/TaskDiscussion.test.tsx` "AT-08: the author edits their own comment, and only their own" |
| AT-08.5 | The request gets 403 | Pass | `api/tests/test_comments_api.py::test_only_author_edits` |
| AT-08.6 | The stored comment does not change | Gap | Gap. Partial: `api/tests/test_comments_api.py::test_only_author_edits` asserts the 403 only, not the stored body |
| AT-08.7 | The comment has no Edit control | Pass | `web/src/TaskDiscussion.test.tsx` "AT-08: the author edits their own comment, and only their own" |
| AT-08.8 | The comment is marked hidden | Pass | `api/tests/test_comments_api.py::test_at29_hidden_placeholder`, `api/tests/test_comments_api.py::test_at29_hide_and_unhide` |
| AT-08.9 | The comment and its body stay retained | Pass | `api/tests/test_comments_api.py::test_hidden_not_editable`, `api/tests/test_comments_api.py::test_at29_hidden_placeholder` |
| AT-08.10 | The comment stays in the list with the "Hidden" marker | Pass | `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" |
| AT-08.11 | Each request gets 403 | Pass | `api/tests/test_comments_api.py::test_at29_hide_and_unhide` |
| AT-08.12 | The request gets the answer for a missing task | Pass | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` |
| AT-08.13 | No comment is stored | Pass | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` |
| AT-08.14 | The section has no comment box and no comment control | Pass | `web/src/TaskDiscussion.test.tsx` "CO-01: a Portfolio viewer gets no comment controls" |
| AT-08.15 | The request gets the answer for a missing task | Pass | `api/tests/test_comments_api.py::test_at15_unreadable_task_is_missing` |

### AT-09 Shared task across two boards

Counts on `c702e18`: Pass 6, Gap 2. Total 8.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-09.1 | A read of the project board by another user shows the task in the new column | Pass | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` |
| AT-09.2 | A read of the team board by another user shows the task in the new column | Pass | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` |
| AT-09.3 | The team board loads again and shows the card in the new column | Pass | `web/src/TeamBoard.test.tsx` "AT-09: Move to sends the revisions with no drop position and reloads the team board" |
| AT-09.4 | The team board shows the card in the new column | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", steps "AT-09: Move to changes the status of the task on the team board" and "KX-07: Back to board returns to the team board with its sort and text" |
| AT-09.5 | A read of the team board shows the task in the new column | Gap | Gap. Partial: `api/tests/test_task_drop_api.py::test_drop_between_neighbours` checks the stored team order, not a read of the team board route |
| AT-09.6 | The team board shows the card in Blocked | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-09: a status change on the project board shows on the team board" |
| AT-09.7 | The discussion shows the same comment | Pass | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role", step "AT-09: the owner opens the task from the team board and reads the same discussion" |
| AT-09.8 | The discussion shows the same comment | Gap | Gap. Partial: `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" adds the comment from the project board only |

### AT-10 Task reassigned between teams

Counts on `c702e18`: Pass 8, Gap 1. Total 9.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-10.1 | A read of the Platform team board does not show the task | Gap | Gap. Partial: `api/tests/test_task_edit_api.py::test_team_change` reads only the stored order of the Data board. `api/tests/test_live_team_board.py::test_at86_team_change_departure` checks the live departure frame, not a read |
| AT-10.2 | The Platform team board does not show the task | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" |
| AT-10.3 | The task is in the Blocked column of the Data team board | Pass | `api/tests/test_task_edit_api.py::test_team_change` |
| AT-10.4 | The Data team board shows the card in Blocked | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" |
| AT-10.5 | The display ID is the same as before the change | Pass | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` |
| AT-10.6 | The card shows the display ID that the task had on the Platform board | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" |
| AT-10.7 | The task is still on the board of its project | Pass | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` |
| AT-10.8 | The card names the same project as before the change | Pass | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" |
| AT-10.9 | The discussion is the same as before the change | Pass | `api/tests/test_comments_api.py::test_at10_comments_kept_after_team_change` |

### AT-11 Single counting of a shared task

Counts on `c702e18`: Pass 4, Gap 1. Total 5.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-11.1 | The To Do total of the team board counts the task once | Pass | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` |
| AT-11.2 | The To Do total of the project board counts the task once | Pass | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` |
| AT-11.3 | The task is one card with its three assignees | Pass | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` |
| AT-11.4 | The page holds the task once and its total is 1 | Pass | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` |
| AT-11.5 | The To Do count of the project counts the task once | Gap | Gap |

### AT-29 Hidden comment placeholder

Counts on `c702e18`: Pass 10, Gap 1. Total 11.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-29.1 | The comment is a placeholder with its author, its times and the hidden flag | Pass | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` |
| AT-29.2 | The response holds no body text of the hidden comment | Pass | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` |
| AT-29.3 | The preview holds the hidden comment without its body | Pass | `api/tests/test_link_preview_api.py::test_at105_preview_content`, `api/tests/test_link_preview_api.py::test_at29_hidden_comment_on_a_later_page` |
| AT-29.4 | The inbox holds no text of the comment | Pass | `api/tests/test_task_notifications.py::test_hidden_comment_text_never_in_inbox` |
| AT-29.5 | The placeholder shows and no body text shows | Pass | `web/src/TaskDiscussion.test.tsx` "AT-29: an ordinary reader sees the placeholder of a hidden comment" |
| AT-29.6 | The answer holds the retained body, marked hidden | Pass | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` |
| AT-29.7 | The retained body shows with the "Hidden" marker | Pass | `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" |
| AT-29.8 | The record names the administrator who hid it | Pass | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` |
| AT-29.9 | The record holds the time of the hide | Pass | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` |
| AT-29.10 | The screen names the administrator who hid it | Pass | `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" |
| AT-29.11 | The screen shows the time of the hide | Gap | Gap. Partial: `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" matches only the start "Hidden by Ada Admin", not the time |

### AT-31 Responsive and accessible journeys

Counts on `c702e18`, with the manual cases on `733ab54`: Pass 8. Total 8.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-31.10 | The journey completes without a pointer | Pass | Session S1 of `docs/reviews/increment-3-manual-sessions.md`, run by David Tidey on 2026-12-28 on `733ab54`. Partial: `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" adds the comment and opens the edit by keyboard, but clicks "Save comment" |
| AT-31.11 | The journey completes without a pointer | Pass | Session S2 of `docs/reviews/increment-3-manual-sessions.md`, run by David Tidey on 2026-12-28 on `733ab54`. Partial: the Playwright journey clicks Hide and Unhide. The Vitest test `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" presses Enter in jsdom, not in a browser |
| AT-31.12 | The journey completes without a drag | Pass | Session S3 of `docs/reviews/increment-3-manual-sessions.md`, run by David Tidey on 2026-12-28 on `733ab54` |
| AT-31.13 | The journey completes without a drag | Pass | Session S4 of `docs/reviews/increment-3-manual-sessions.md`, run by David Tidey on 2026-12-28 on `733ab54`. Partial: the Playwright journey of AT-31.10 clicks Hide and Unhide in Chromium |
| AT-31.14 | The focus of B stays in the comment box | Pass | `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" |
| AT-31.15 | The draft of B stays in the comment box | Pass | `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" |
| AT-31.16 | The edit text of B stays | Pass | `web/src/TaskDiscussion.test.tsx` "an open edit survives a refetch and closes when its comment is hidden" |
| AT-31.17 | No session finds an announcement that moves the focus or interrupts the input | Pass | Session S5 of `docs/reviews/increment-3-manual-sessions.md`, run by David Tidey on 2026-12-28 on `733ab54`. Partial: `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" checks the focus and the draft, not the speech |

### AT-95 Manual reorder and per-board order

Counts on `c702e18`: Pass 16, Gap 2. Total 18.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-95.12 | The position does not change | Pass | `api/tests/test_comments_api.py::test_at95_revisions_and_ranks` |
| AT-95.13 | The card is at the bottom of its column on that team board | Gap | Gap. Partial: `api/tests/test_task_edit_api.py::test_team_change` and `api/tests/test_bulk_api.py::test_team_change_cards_at_bottom` check the bottom of the column on the new team board only. `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` changes the team back but checks no position |
| AT-95.15 | The project board order does not change | Pass | `api/tests/test_team_board_order_api.py::test_at95_team_reorder_keeps_project_order` |
| AT-95.16 | The client sends one reorder for the team board and the column | Pass | `web/src/TeamBoardOrder.test.tsx` "AT-95: a drag within a team board column reorders on the team board" |
| AT-95.17 | The team board shows the card at the new place | Pass | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-95: a drag within To Do reorders the team board" |
| AT-95.18 | The card is at the bottom of To Do on the team board | Pass | `api/tests/test_gap_order_api.py::test_at95_2_new_task_at_bottom_of_every_board` |
| AT-95.19 | The card is at the bottom of To Do on the team board | Pass | `api/tests/test_gap_order_api.py::test_at95_2_new_task_at_bottom_of_every_board` |
| AT-95.20 | The card is at the drop position on the team board | Pass | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop`, `web/src/TeamBoardOrder.test.tsx` "AT-95: a drop %s of another team board column sends the team drop position" (onto T-12) |
| AT-95.21 | The card is at the bottom of the destination column on the project board | Pass | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` |
| AT-95.22 | The card is at the drop position on the team board | Pass | `api/tests/test_team_board_order_api.py::test_at95_operational_drop_on_team_board` |
| AT-95.23 | The team board shows the card at the drop position | Pass | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-95: a drag to a card of In Progress places the card at the drop position" |
| AT-95.24 | The order is the same | Pass | `api/tests/test_team_board_order_api.py::test_at95_team_reorder_keeps_project_order` |
| AT-95.25 | The order is the same | Pass | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` |
| AT-95.26 | The team board shows the same order | Pass | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-95: a drag to a card of In Progress places the card at the drop position" |
| AT-95.27 | The card is at the bottom of In Progress on the team board | Gap | Gap. Partial: `api/tests/test_task_move_api.py::test_move_goes_to_bottom_on_both_boards` compares the team ranks of the moved cards only, not with cards already in the column |
| AT-95.28 | The team board position does not change | Pass | `api/tests/test_task_edit_api.py::test_edit_title_and_description` |
| AT-95.29 | The team board position does not change | Pass | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position` |
| AT-95.30 | The team board position does not change | Pass | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position` |

### AT-139 Reorder actions and cross-column drops while sorted

Counts on `c702e18`: Pass 10. Total 10.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-139.8 | Move up, Move down, Move to top and Move to bottom are off | Pass | `web/src/TeamBoardOrder.test.tsx` "AT-139: a sorted team board has no reorder controls and drops send no position" |
| AT-139.9 | No card has the reorder controls | Pass | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-139: with Sort by the reorder controls are off and a drop goes to the bottom" |
| AT-139.10 | The card is at the bottom of the destination column on the team board | Pass | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom`, `web/src/TeamBoardOrder.test.tsx` "AT-139: a sorted team board has no reorder controls and drops send no position" |
| AT-139.11 | The card is at the bottom of the destination column on the team board | Pass | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom`, `web/src/TeamBoard.test.tsx` "AT-09: Move to sends the revisions with no drop position and reloads the team board" |
| AT-139.12 | The card is at the bottom of the destination column on the project board | Pass | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` |
| AT-139.13 | The card is at the bottom of the destination column on the project board | Pass | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` |
| AT-139.14 | The moved card is at the bottom of its new column in the manual order of the team board | Pass | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` |
| AT-139.15 | The moved card is at the bottom of its new column in the manual order of the team board | Pass | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` |
| AT-139.16 | The moved card is at the bottom of its new column | Pass | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-139: with Sort by the reorder controls are off and a drop goes to the bottom" |
| AT-139.17 | The team board shows the manual order of the server | Pass | `web/src/TeamBoardOrder.test.tsx` "AT-139: clearing the sort on the team board shows the manual order with the controls" |

### AT-62 Live board propagation and drag

Counts on `c702e18`: Pass 7, Gap 10. Total 17.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-62.21 | B sees the card in its new column without a manual refresh | Pass | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A moves the task: B sees it in In Progress (AT-84 move)"). Time: AT-130.11 |
| AT-62.22 | The new card shows on the team board of B without a manual refresh | Pass | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A creates a task: B's team board counts it, then shows it on top (AT-84, AT-62)") |
| AT-62.23 | The card of B shows the new title without a manual refresh | Pass | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A edits the title: B sees the new title (AT-84 edit)") |
| AT-62.24 | The card of B shows the new assignees without a manual refresh | Gap | Gap |
| AT-62.25 | The card shows on the Data team board of B without a manual refresh | Gap | Gap. Partial: `api/tests/test_live_team_board.py::test_at86_team_change_departure` checks the `column.changed` frame on the Data board of the administrator, not the screen |
| AT-62.26 | Each frame that B receives holds only identifiers and a change type | Pass | `api/tests/test_live_team_board.py::test_at84_create_edit_move` |
| AT-62.27 | The client reloads the column through the normal API | Pass | `web/src/TeamBoardLive.test.tsx` "a team board frame reloads the column once, without the activity marker" |
| AT-62.28 | The To Do count of B changes in place | Pass | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A creates a task: B's team board counts it, then shows it on top (AT-84, AT-62)") |
| AT-62.29 | The dragged card of B does not move until B drops it | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends" runs on the project board only |
| AT-62.30 | The dragged card of B does not move until B drops it | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends" runs on the project board only |
| AT-62.31 | The move of B gets the CON-01 conflict answer | Gap | Gap. Partial: `web/src/TeamBoardOrder.test.tsx` "a team board card that changed during the drag sends nothing and says why" uses Refresh, not a live frame, and sends no request to the server |
| AT-62.32 | The move of B does not save | Gap | Gap. Partial: `web/src/TeamBoardOrder.test.tsx` "a team board card that changed during the drag sends nothing and says why" uses Refresh, not a live frame |
| AT-62.33 | The move of B saves | Gap | Gap |
| AT-62.34 | The task leaves the team board of B | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task" runs on the project board only |
| AT-62.35 | B sees a short notice that the task left the team board | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task" runs on the project board only |
| AT-62.36 | The indicator shows Live | Pass | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "B opens the Platform team board: it shows Live (AT-83)") |
| AT-62.37 | The indicator shows Reconnecting with the time of the last update received | Gap | Gap. Partial: `web/src/BoardLive.test.tsx` "the indicator shows Live, then Reconnecting with the time of the last update" runs on the project board only. `web/src/TeamBoardLive.test.tsx` "a reconnect subscribes to the team board again and loads it without the marker" reads only Live |

### AT-64 Live notifications and polling fallback

Counts on `c702e18`: Pass 2, Gap 1. Total 3.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-64.14 | The notification list of B shows the comment notification without a manual refresh | Pass | `e2e/tests/comment-notifications.spec.ts` "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)" |
| AT-64.15 | The unread count of B updates without a manual refresh | Gap | Gap. Partial: `e2e/tests/comment-notifications.spec.ts` "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)" checks the count only after a later move. `api/tests/test_task_notifications.py::test_at64_comment_reaches_open_inbox_live` checks the server count after three events, with no screen |
| AT-64.16 | B has one comment notification for the task | Pass | `api/tests/test_task_notifications.py::test_nt01_at64_comment_notifies_assignees_not_author` |

### AT-130 Live-update metric

Counts on `c702e18`: Gap 2. Total 2.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-130.11 | The sample holds team board changes | Gap | Gap. Partial: `e2e/tests/measure/at130.spec.ts` "AT-130: live delivery from the saved acknowledgement in A to the paint in B" (`make measure-at130`) adds a team board subscription of B (packet 081), but measures only project board paints |
| AT-130.13 | The sample holds changes that affect two boards | Gap | Gap. Partial: `e2e/tests/measure/at130.spec.ts` "AT-130: live delivery from the saved acknowledgement in A to the paint in B" measures the paint on one project board only |

### AT-54 Custom field tiers and record types

Counts on `c702e18`: Pass 11. Total 11.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-54.1 | The system creates an active organisation field with the record type task | Pass | `api/tests/test_fields_api.py::test_at54_create_organisation_field` |
| AT-54.2 | The new field shows in the list of active organisation fields | Pass | `web/src/AdminFields.test.tsx` "AT-54: Create sends a text field with the CSRF token and no key, then reloads the list", `e2e/tests/field-admin.spec.ts` "AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field" |
| AT-54.3 | Each active organisation task field appears in all three reads | Pass | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project` |
| AT-54.4 | The system creates a project custom field of P1 with the record type task | Pass | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project` |
| AT-54.5 | The new field shows in the project fields of P1 | Pass | `web/src/ProjectFields.test.tsx` "AT-54: the owner creates a project field. The body names the project and has no Show on cards", `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it" |
| AT-54.6 | The project custom field appears on the task | Pass | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project`, `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order` |
| AT-54.7 | The project custom field of P1 does not appear on the task | Pass | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project`, `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order` |
| AT-54.8 | The system rejects the request and creates no field | Pass | `api/tests/test_fields_api.py::test_cf02_record_type_not_available` (project) |
| AT-54.9 | The field receives a key that the system generates | Pass | `api/tests/test_fields_api.py::test_at54_create_organisation_field`, `web/src/AdminFields.test.tsx` "AT-54: Create sends a text field with the CSRF token and no key, then reloads the list" |
| AT-54.10 | The key of the field does not change | Pass | `api/tests/test_fields_api.py::test_at54_key_is_immutable` |
| AT-54.11 | The system rejects the edit | Pass | `api/tests/test_fields_api.py::test_at54_key_is_immutable` |

### AT-55 Field type validation and value limits

Counts on `c702e18`: Pass 42, Gap 2. Total 44.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-55.1 | The read gives back the saved value unchanged | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (text) |
| AT-55.2 | The read gives back the saved value unchanged | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (long_text) |
| AT-55.3 | The read gives back the saved value unchanged | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (url) |
| AT-55.4 | The read gives back the saved value unchanged | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (number) |
| AT-55.5 | The read gives back the saved value unchanged | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (date) |
| AT-55.6 | The stored value is the option that the request sent | Pass | `api/tests/test_field_values_api.py::test_cf03_select_values` |
| AT-55.7 | The stored value holds the two options that the request sent | Pass | `api/tests/test_field_values_api.py::test_cf03_select_values` |
| AT-55.8 | The stored value holds the 20 people that the request sent | Pass | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` |
| AT-55.9 | The read gives back each saved value unchanged | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (checkbox, True and False) |
| AT-55.10 | The save succeeds and the page shows Saved. | Pass | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (eight types), `web/src/TaskFields.test.tsx` "AT-122: the person editor picks a person and writes the ID with If-Match", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" |
| AT-55.11 | The system accepts the value | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (text, 500 characters) |
| AT-55.12 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (text, 501 characters) |
| AT-55.13 | The system accepts the value | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (long_text, 10,000 characters) |
| AT-55.14 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (long_text, 10,001 characters) |
| AT-55.15 | The system accepts the value | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (url, 2,000 characters) |
| AT-55.16 | The system accepts the value | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (url, `http://example.org/a?b=c`) |
| AT-55.17 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (url, 2,001 characters) |
| AT-55.18 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (url, `javascript:alert(1)`) |
| AT-55.19 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (url, `ftp://example.org/file`) |
| AT-55.20 | The system accepts each value | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (number, LIMIT and -LIMIT) |
| AT-55.21 | The system accepts the value | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (number, 1.123456) |
| AT-55.22 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (number, LIMIT + 1) |
| AT-55.23 | The system rejects the value | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` checks LIMIT + 1 only, not a value below -10^15 |
| AT-55.24 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (number, 1.1234567) |
| AT-55.25 | The system accepts the value | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (date, 2027-02-28) |
| AT-55.26 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (date, 2027-02-30 and the other date forms) |
| AT-55.27 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (single_select, a list) |
| AT-55.28 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (single_select, opt_zzzzzz) |
| AT-55.29 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_cf03_select_values` |
| AT-55.30 | The system rejects the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (multi_select, opt_zzzzzz) |
| AT-55.31 | The system rejects the value | Pass | `api/tests/test_person_values_api.py::test_at55_new_selection_needs_enabled_user`, `api/tests/test_person_values_api.py::test_create_checks_enabled_people` |
| AT-55.32 | The list holds enabled users only | Pass | `api/tests/test_people_api.py::test_at80_enabled_users_only`, `api/tests/test_people_operational_api.py::test_operational_search_excludes_inactive` |
| AT-55.33 | The picker does not offer the inactive person | Pass | `web/src/PersonPicker.test.tsx` "AT-122: a stored inactive person shows as inactive and is never offered again" |
| AT-55.34 | The system rejects each value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (checkbox, "true" and 1) |
| AT-55.35 | The system stores the value as plain text, unchanged | Gap | Gap |
| AT-55.36 | The page shows the value as escaped text | Pass | `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value" |
| AT-55.37 | The card shows the value as escaped text | Pass | `web/src/BoardCardFields.test.tsx` "AT-56: a project board card shows its card field values" |
| AT-55.38 | The system stores no part of the value | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` |
| AT-55.39 | The editor keeps the whole value that the user typed | Pass | `web/src/TaskFields.test.tsx` "AT-55: field_value_not_valid shows next to its editor and keeps the draft" |
| AT-55.40 | The error names the field | Pass | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` |
| AT-55.41 | The error message names the field | Pass | `web/src/TaskFields.test.tsx` "AT-55: field_value_not_valid shows next to its editor and keeps the draft", `web/src/MoreFields.test.tsx` "AT-55: a value refusal of the create shows next to its field" |
| AT-55.42 | The value stays stored | Pass | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` |
| AT-55.43 | The task page shows the person as inactive | Pass | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive`, `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value" |
| AT-55.44 | The card shows the person as inactive | Pass | `api/tests/test_card_values_api.py::test_at55_inactive_person_on_cards` |

### AT-56 Optional and required fields, display

Counts on `c702e18`: Pass 13. Total 13.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-56.1 | The system creates the task | Pass | `api/tests/test_field_values_api.py::test_at56_create_with_kx06_inputs_only` |
| AT-56.2 | The system creates the task | Pass | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" |
| AT-56.3 | The "More fields" section is closed | Pass | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" |
| AT-56.4 | The section lists the organisation task fields and the project custom fields of the project | Pass | `web/src/MoreFields.test.tsx` "AT-56: the opened section offers both tiers and sends only the filled values" |
| AT-56.5 | The section shows the project custom fields of that project | Pass | `web/src/MoreFields.test.tsx` "AT-56: on a team board the project fields follow the project choice" |
| AT-56.6 | The task stores both values | Pass | `api/tests/test_field_values_api.py::test_dec52_11_create_with_values` |
| AT-56.7 | The card shows the field value | Pass | `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (project-board, project-column), `web/src/BoardCardFields.test.tsx` "AT-56: a project board card shows its card field values", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" |
| AT-56.8 | The card shows the field value | Pass | `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (team-board, team-column), `web/src/BoardCardFields.test.tsx` "AT-56: a team board card shows the organisation card fields" |
| AT-56.9 | The card does not show the field | Pass | `api/tests/test_card_values_api.py::test_at56_show_on_cards_off_and_on` |
| AT-56.10 | The card shows the chosen project custom field | Pass | `api/tests/test_fields_api.py::test_cf06_card_fields`, `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (project-board, project-column), `web/src/ProjectFields.test.tsx` "CF-06: Save card fields keeps the earlier choices first, then adds new ones in list order" |
| AT-56.11 | The card does not show the second project custom field | Pass | `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (project-board, project-column) |
| AT-56.12 | No card shows a project custom field | Pass | `api/tests/test_card_values_api.py::test_project_field_never_on_team_board` |
| AT-56.13 | The task page shows every active project custom field of P1 | Pass | `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order`, `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value" |

### AT-57 Retire and restore

Counts on `c702e18`: Pass 12, Gap 1. Total 13.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-57.1 | The task page does not show the field | Pass | `api/tests/test_field_values_api.py::test_at60_retired_field_entry_without_values`, `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order` |
| AT-57.2 | The editor and the field leave the task page | Pass | `web/src/TaskFields.test.tsx` "AT-57: a reload without the edited field closes its editor" |
| AT-57.3 | The list does not hold the retired field | Pass | `api/tests/test_fields_api.py::test_at57_retire_and_restore` |
| AT-57.4 | The cards do not show the retired fields | Pass | `api/tests/test_card_values_api.py::test_retired_fields_leave_cards` (four board reads) |
| AT-57.5 | The board does not filter by the retired field | Pass | `api/tests/test_board_field_filters_api.py::test_at57_retired_field_is_ignored`, `api/tests/test_board_field_reads_api.py::test_at57_notice_on_every_read` |
| AT-57.6 | The filter controls do not offer the retired field | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-107: a retired field loses its options, its filter value and its sort after view.refetch", `web/src/boardFieldFilters.test.ts` "AC-24 rule 7: a team board keeps organisation fields only, and no retired field" |
| AT-57.7 | The stored value stays in the database unchanged | Pass | `api/tests/test_fields_api.py::test_at57_retire_and_restore` |
| AT-57.8 | The definition stays in the database | Pass | `api/tests/test_fields_api.py::test_at57_retire_and_restore`, `api/tests/test_field_migration.py::test_runtime_role_limits` |
| AT-57.9 | The field shows again in the active field list | Pass | `api/tests/test_fields_api.py::test_at57_retire_and_restore` |
| AT-57.10 | The task shows the same value as before the retirement | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at57_retire_and_restore` checks the stored value in the database, not on the task read |
| AT-57.11 | The filter matches the same tasks as before the retirement | Pass | `api/tests/test_board_field_filters_api.py::test_at57_retired_field_is_ignored` |
| AT-57.12 | The field is active again | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited`, `web/src/AdminFields.test.tsx` "AT-57: Restore sends the restore of the retired field", `e2e/tests/field-admin.spec.ts` "AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field" |
| AT-57.13 | The field is active again | Pass | `api/tests/test_fields_api.py::test_at57_retire_and_restore`, `web/src/ProjectFields.test.tsx` "AT-57: the owner retires and restores a project field" |

### AT-58 Type changes and option removal mapping

Counts on `c702e18`: Pass 11, Gap 5. Total 16.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-58.1 | Every stored value stays the same | Pass | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` (text-long-text) |
| AT-58.2 | Every stored value keeps its option | Pass | `api/tests/test_field_change_api.py::test_at58_single_to_multi_select` |
| AT-58.3 | Every stored value stays the same number in text form | Pass | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` (number-text) |
| AT-58.4 | Every stored value stays the same date in text form | Pass | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` (date-text) |
| AT-58.5 | The system rejects the request | Pass | `api/tests/test_field_change_api.py::test_at58_other_changes_rejected` (8 pairs) |
| AT-58.6 | The message states that a new field is necessary | Pass | `api/tests/test_field_change_api.py::test_at58_other_changes_rejected` (8 pairs) |
| AT-58.7 | Every place that uses the option shows the new label | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_cf10_option_edits` checks the field definition only, not a task, card, filter or activity read |
| AT-58.8 | The stored values do not change | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_cf10_option_edits` checks that the option keeps its ID, but reads no stored task value |
| AT-58.9 | The system rejects the removal | Pass | `api/tests/test_fields_api.py::test_cf10_option_edits`, `api/tests/test_field_change_api.py::test_option_removal_requests` |
| AT-58.10 | Every affected task holds the target option | Pass | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` |
| AT-58.11 | No affected task holds the removed option, and a value with only that option is empty | Pass | `api/tests/test_field_change_api.py::test_multi_select_removal` |
| AT-58.12 | The background job applies the mapping | Gap | Gap. Partial: `api/tests/test_outbox_purge_field_change.py::test_late_worker_start_dispatches_pending_change` checks that the relay creates the job, not that the job applies the mapping |
| AT-58.13 | Every task keeps its old value | Gap | Gap. Partial: `api/tests/test_field_change_process.py::test_sigkill_on_every_claim_ends_failed` and `api/tests/test_field_change_recovery.py::test_job_with_disclosure_lock_held` stop the job before it changes a value |
| AT-58.14 | The read shows all old values or all new values, never a mix | Gap | Gap. Partial: `api/tests/test_field_change_recovery.py::test_value_writes_wait_bounded_while_job_holds_locks` holds the job transaction open, but reads no value before the commit |
| AT-58.15 | Each changed task gets exactly one activity event | Pass | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target`, `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` |
| AT-58.16 | No task holds the removed option | Pass | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target`, `api/tests/test_field_change_api.py::test_multi_select_removal` |

### AT-59 Definition limits

Counts on `c702e18`: Pass 5, Gap 2. Total 7.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-59.1 | The system rejects the field | Pass | `api/tests/test_fields_api.py::test_at59_organisation_limit`, `web/src/AdminFields.test.tsx` "AT-59: a create at the active field limit shows the limit next to Create" |
| AT-59.2 | The system rejects the field | Pass | `api/tests/test_fields_api.py::test_at59_project_limit`, `web/src/ProjectFields.test.tsx` "AT-59: the 31st project field shows the project limit next to Create" |
| AT-59.3 | The system rejects each request | Pass | `api/tests/test_fields_api.py::test_at59_option_limit`, `web/src/AdminFields.test.tsx` "AT-59: the refusal of the 101st option names the option limit next to the options" |
| AT-59.4 | The system accepts the field | Pass | `api/tests/test_fields_api.py::test_at59_organisation_limit` |
| AT-59.5 | The system accepts the field | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at59_organisation_limit` checks retired organisation fields only |
| AT-59.6 | The system rejects the restore | Pass | `api/tests/test_fields_api.py::test_at59_restore_at_limit`, `web/src/AdminFields.test.tsx` "AT-57, AT-59: a restore at the limit shows the limit in the Dialog and keeps it open" |
| AT-59.7 | The system rejects the restore | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at59_restore_at_limit` checks an organisation field only |

### AT-60 Custom field activity and audit

Counts on `c702e18`: Pass 15, Gap 5. Total 20.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-60.1 | Task activity has one entry for the field with the before value High and the after value Low | Pass | `api/tests/test_field_values_api.py::test_at79_value_activity` |
| AT-60.2 | One activity entry holds both changes, each with its before and after value | Pass | `api/tests/test_field_values_api.py::test_set_and_clear_in_one_patch` |
| AT-60.3 | Task activity has an edit entry for the field that shows no values | Pass | `api/tests/test_field_values_api.py::test_at79_value_activity` |
| AT-60.4 | The edit entry and the stored activity row hold no old text | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_at79_value_activity` sets a long text value once, so there is no old text to leave out |
| AT-60.5 | The entry shows the field label and "changed", with no values | Pass | `api/tests/test_field_values_api.py::test_at60_retired_field_entry_without_values` |
| AT-60.6 | Each of the two changed tasks gets exactly one new activity entry | Pass | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` |
| AT-60.7 | The task with High gets no new activity entry | Pass | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` |
| AT-60.8 | Each changed task gets exactly one new activity entry | Pass | `api/tests/test_field_change_activity.py::test_job_entries_removal_to_empty`. Added by packet 114 (PR #180). It reads the job entries of a multi-select removal to empty: one entry for each changed task. (updated) |
| AT-60.9 | Each task with a value gets exactly one new activity entry | Pass | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` |
| AT-60.10 | The administrator audit has a `field.created` entry for the field | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-60.11 | The administrator audit has a `field.changed` entry with the before and after value | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-60.12 | The administrator audit has a `field.retired` entry for the field | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-60.13 | The administrator audit has a `field.restored` entry for the field | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-60.14 | The administrator audit has one `field.promoted` entry that names the field as it was before the promotion | Pass | `api/tests/test_fields_api.py::test_cf14_promotion` |
| AT-60.15 | The administrator audit has an entry for the new field | Pass | `api/tests/test_field_values_move.py::test_definition_audit_log_without_labels` |
| AT-60.16 | The administrator audit has a `field.changed` entry for the field | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` makes the change but reads no audit entry |
| AT-60.17 | The administrator audit has a `field.retired` entry for the field | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` makes the change but reads no audit entry |
| AT-60.18 | The administrator audit has a `field.restored` entry for the field | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` makes the change but reads no audit entry |
| AT-60.19 | The administrator audit has a `field.option_removed` entry with the removed option and the target option | Pass | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` |
| AT-60.20 | The administrator audit has an entry for the type change | Gap | Gap. Partial: `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` checks the values, the activity and the new type, but no audit entry |

### AT-61 Board filters, search and promotion

Counts on `c702e18`: Pass 20, Gap 2. Total 22.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-61.1 | Each board shows only the cards with a matching value | Pass | `api/tests/test_board_field_filters_api.py::test_at61_option_filters_on_both_boards` |
| AT-61.2 | Each board shows only the cards with a value inside the range, bounds included | Pass | `api/tests/test_board_field_filters_api.py::test_at61_ranges_are_inclusive` |
| AT-61.3 | The filter bar has a control for single-select, multi-select, checkbox, date range, number range and person | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" |
| AT-61.4 | The board shows only the matching task | Pass | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "AT-61, AT-99: the project board filters by an option and by a number range") |
| AT-61.5 | Each request gets the validation answer that names the parameter | Pass | `api/tests/test_board_field_filters_api.py::test_at61_text_types_refused` |
| AT-61.6 | The filter bar has no control for the text field or the long text field | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" |
| AT-61.7 | The filter bar has no control for the URL field | Gap | Gap. Partial: `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" has no URL field |
| AT-61.8 | The board shows only the matching card, with no field notice | Pass | `api/tests/test_board_field_filters_api.py::test_at72_project_field_scope` |
| AT-61.9 | The filter bar has a control for the project custom field | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" |
| AT-61.10 | The team board ignores the filter as for an unknown key, with the field notice | Pass | `api/tests/test_board_field_filters_api.py::test_at72_project_field_scope`, `api/tests/test_board_field_reads_api.py::test_at72_project_field_on_every_read` |
| AT-61.11 | The filter bar has no control for the project custom field | Pass | `web/src/BoardFieldFilters.test.tsx` "AC-24 rule 7: the team board never offers a project field" |
| AT-61.12 | The filter bar has no control for the project custom field | Pass | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "KX-11, AC-24 rule 7: the team board offers organisation fields only, and filters and sorts") |
| AT-61.13 | The column total is 2, before pagination | Pass | `api/tests/test_board_field_filters_api.py::test_at61_counts_before_pagination` |
| AT-61.14 | The search returns no result | Pass | `api/tests/test_board_field_filters_api.py::test_at61_search_ignores_custom_values` |
| AT-61.15 | The stored value stays unchanged | Pass | `api/tests/test_fields_api.py::test_cf14_promotion` |
| AT-61.16 | The preview states that the field becomes visible across the organisation | Pass | `api/tests/test_fields_api.py::test_cf14_promotion` |
| AT-61.17 | The dialog states that the field becomes visible across the organisation, with its label and options | Pass | `web/src/ProjectFields.test.tsx` "AT-61: an administrator sees the promotion preview and promotes with the revision of the preview" |
| AT-61.18 | The promotion does not save, and the administrator gets a new preview | Pass | `api/tests/test_fields_api.py::test_cf14_promotion_refusals`, `web/src/ProjectFields.test.tsx` "AT-61: a field change after the preview gives a new preview before the promotion" |
| AT-61.19 | The field shows in the active organisation fields | Pass | `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it" |
| AT-61.20 | The team board shows only the matching card, with no field notice | Pass | `api/tests/test_board_field_filters_api.py::test_at61_promoted_field_in_board_filters` |
| AT-61.21 | The request gets the validation answer that names the parameter | Pass | `api/tests/test_board_field_filters_api.py::test_at61_promoted_field_in_board_filters` |
| AT-61.22 | The task detail shows the field with its value | Gap | Gap. Partial: `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` reads a promoted text field in the detail of a moved task that holds no value |

### AT-97 Board Sort by

Counts on `c702e18`: Pass 26, Gap 3. Total 29.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-97.14 | The options are the five standard options, then every sortable field, also the fields that are not on cards | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" |
| AT-97.15 | The column has the order of the field, with no field notice | Pass | `api/tests/test_board_field_sort_api.py::test_at97_team_board_offers_organisation_fields_only` |
| AT-97.16 | The team board shows the manual order with the field notice | Pass | `api/tests/test_board_field_sort_api.py::test_at97_team_board_offers_organisation_fields_only` |
| AT-97.17 | The options hold no project custom field | Pass | `web/src/BoardFieldFilters.test.tsx` "AC-24 rule 7: the team board never offers a project field" |
| AT-97.18 | The options hold no project custom field | Pass | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "KX-11, AC-24 rule 7: the team board offers organisation fields only, and filters and sorts") |
| AT-97.19 | Each column has the alphabetical order of that direction, and the order ignores letter case | Pass | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts` (text case) |
| AT-97.20 | Each column has the alphabetical order of that direction, and the order ignores letter case | Pass | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts` (url case) |
| AT-97.21 | Each column has the numeric order of that direction | Pass | `api/tests/test_board_field_sort_api.py::test_at97_number_and_date_sorts` |
| AT-97.22 | Each column has the date order of that direction | Pass | `api/tests/test_board_field_sort_api.py::test_at97_date_sort` |
| AT-97.23 | Unchecked cards come first in ascending order, and checked cards come first in descending order | Pass | `api/tests/test_board_field_sort_api.py::test_at97_checkbox_sort` |
| AT-97.24 | Each column has the option order of the field, not the alphabetical order of the labels | Pass | `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order` |
| AT-97.25 | Each column has the order of the display names of that direction | Pass | `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` |
| AT-97.26 | Each card sorts by the alphabetically first display name among its people | Pass | `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` |
| AT-97.27 | Each request gets the validation answer of `sort` | Pass | `api/tests/test_board_field_sort_api.py::test_at99_unsortable_types_refused` (long_text case) |
| AT-97.28 | Each request gets the validation answer of `sort` | Pass | `api/tests/test_board_field_sort_api.py::test_at99_unsortable_types_refused` (multi_select case) |
| AT-97.29 | The options hold no long text field | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" |
| AT-97.30 | The options hold no multi-select field | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" |
| AT-97.31 | The cards without a value are last | Pass | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_number_and_date_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_date_sort`, `api/tests/test_board_field_sort_api.py::test_at97_checkbox_sort`, `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order`, `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` |
| AT-97.32 | The cards without a value are last | Pass | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_number_and_date_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_date_sort`, `api/tests/test_board_field_sort_api.py::test_at97_checkbox_sort`, `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order`, `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` |
| AT-97.33 | The task without a value is last in both directions | Pass | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "AT-97: the project board sorts by the number field, empty values last") |
| AT-97.34 | No card is missing or repeated | Pass | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` |
| AT-97.35 | The board says that drag to reorder is off and that cards with no value come last | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" |
| AT-97.36 | Drag-to-reorder in a column is off | Gap | Gap. Partial: `web/src/BoardDrop.test.tsx` "a sorted drop in another column sends no drop position" uses the title sort, not a custom field sort |
| AT-97.37 | The sort and the direction are in the page address | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" |
| AT-97.38 | The board keeps the custom field sort | Pass | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "AT-97: the project board sorts by the number field, empty values last") |
| AT-97.39 | The request gets the validation answer of `sort` | Pass | `api/tests/test_board_field_filters_api.py::test_at97_my_tasks_and_search_refuse_fields` (My tasks `sort` case) |
| AT-97.40 | The request gets the validation answer of `sort` | Pass | `api/tests/test_board_field_filters_api.py::test_at97_my_tasks_and_search_refuse_fields` (search `sort` case) |
| AT-97.41 | My tasks offers no sort by a custom field | Gap | Gap |
| AT-97.42 | The search page offers no sort by a custom field | Gap | Gap |

### AT-99 Custom fields as due date, priority and labels

Counts on `c702e18`: Pass 14, Gap 5. Total 19.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-99.1 | The value is stored and reads back unchanged | Pass | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (date case) |
| AT-99.2 | The value is stored and reads back unchanged | Pass | `api/tests/test_field_values_api.py::test_cf03_select_values` |
| AT-99.3 | The value is stored and reads back unchanged | Pass | `api/tests/test_field_values_api.py::test_cf03_select_values` |
| AT-99.4 | The client sends the date value with If-Match | Pass | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (date case) |
| AT-99.5 | The client sends the new value with If-Match | Pass | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (single_select case) |
| AT-99.6 | The client sends the option list with If-Match | Pass | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (multi_select case) |
| AT-99.7 | Each board shows only the card that matches all three filters | Pass | `api/tests/test_board_field_filters_api.py::test_at99_due_date_priority_and_labels` |
| AT-99.8 | The team board shows only the task with that option, with no field notice | Pass | `api/tests/test_increment3_fixture.py::test_team_board_reads_the_data` |
| AT-99.9 | The filter bar has a date range control, a single-select control and a multi-select control | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" |
| AT-99.10 | Each column has the date order, with empty values last | Pass | `api/tests/test_board_field_sort_api.py::test_at97_date_sort` |
| AT-99.11 | The two earliest due dates come first | Pass | `api/tests/test_increment3_fixture.py::test_team_board_reads_the_data` |
| AT-99.12 | Each column has the option order of the field | Pass | `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order` |
| AT-99.13 | Each request gets the validation answer of `sort` | Pass | `api/tests/test_board_field_sort_api.py::test_at99_unsortable_types_refused` (multi_select case) |
| AT-99.14 | The options hold no multi-select field | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" |
| AT-99.15 | No deadline reminder exists for any of the tasks | Gap | Gap |
| AT-99.16 | No notification refers to these tasks | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_at99_value_change_notifies_nobody` sets one future date and reads the notifications right after the write |
| AT-99.17 | No notification is written | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_at99_value_change_notifies_nobody` changes a date field only |
| AT-99.18 | No notification is written | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_at99_value_change_notifies_nobody` changes a date field only |
| AT-99.19 | The system shows the values only as custom fields, not as a built-in task due date, priority or labels | Gap | Gap |

### AT-122 Person-field cardinality and picker

Counts on `c702e18`: Pass 21, Gap 1. Total 22.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-122.1 | The value is stored | Pass | `api/tests/test_person_values_api.py::test_at122_single_field_takes_one_person` |
| AT-122.2 | The system rejects the value, and nothing is stored | Pass | `api/tests/test_person_values_api.py::test_at122_single_field_takes_one_person` |
| AT-122.3 | The value with the 20 people is stored | Pass | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` |
| AT-122.4 | The system rejects the value | Pass | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` |
| AT-122.5 | The 20 stored people stay, and the rejection names the field key and label | Pass | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` |
| AT-122.6 | At least 21 enabled people are eligible for the picker | Pass | `api/tests/test_people_api.py::test_n021_fixture_has_21_eligible_people` |
| AT-122.7 | One task holds 20 people in that field | Pass | `api/tests/test_increment3_fixture.py::test_person_fixture` |
| AT-122.8 | The system rejects the value | Pass | `api/tests/test_person_values_api.py::test_at122_duplicate_person_refused` |
| AT-122.9 | The picker answer holds no email address | Pass | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` |
| AT-122.10 | Each result holds only the user ID, the name and the team names | Pass | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` |
| AT-122.11 | No result holds a role, an account state or a project membership | Pass | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` |
| AT-122.12 | Each result holds only the user ID, the name and the team names | Pass | `api/tests/test_people_operational_api.py::test_operational_search_allowed` |
| AT-122.13 | The picker lists no suspended user | Pass | `api/tests/test_people_api.py::test_at80_enabled_users_only`, `api/tests/test_people_operational_api.py::test_operational_search_excludes_inactive` |
| AT-122.14 | Each offered person shows the name and the team names only | Pass | `web/src/PersonPicker.test.tsx` "AT-122: the picker searches by name, page by page, and adds people" |
| AT-122.15 | The screen shows no email address | Gap | Gap. Partial: `web/src/PersonPicker.test.tsx` "AT-122: the picker searches by name, page by page, and adds people" stubs answers that hold no email, and asserts no absence |
| AT-122.16 | The new person replaces the old person | Pass | `web/src/PersonPicker.test.tsx` "AT-122: a single person field replaces the chosen person" |
| AT-122.17 | The picker offers no 21st person | Pass | `web/src/PersonPicker.test.tsx` "AT-122: a multiple field offers no 21st person" |
| AT-122.18 | The picker does not offer the inactive person again | Pass | `web/src/PersonPicker.test.tsx` "AT-122: a stored inactive person shows as inactive and is never offered again" |
| AT-122.19 | The task page shows the chosen person | Pass | `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" (step "AT-122: the picker adds a person") |
| AT-122.20 | The field is multiple and the stored person stays | Pass | `api/tests/test_field_change_api.py::test_at122_single_to_multiple_people` |
| AT-122.21 | The system rejects the change, and the field stays multiple | Pass | `api/tests/test_field_change_api.py::test_at122_single_to_multiple_people` |
| AT-122.22 | The rejection message states that a new field is necessary | Pass | `api/tests/test_field_change_api.py::test_at122_single_to_multiple_people` |

### AT-123 Custom values on a project move

Counts on `c702e18`: Pass 16, Gap 1. Total 17.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-123.1 | The preview names the P1 fields whose values the move removes | Pass | `api/tests/test_field_values_move.py::test_cf17_preview_names_removed_fields` |
| AT-123.2 | The confirmation states that the move removes the values of the named P1 fields | Gap | Gap |
| AT-123.3 | The task holds no value of a P1 project custom field | Pass | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` |
| AT-123.4 | The organisation field value stays unchanged | Pass | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` |
| AT-123.5 | The task holds no value of the retired P1 field | Pass | `api/tests/test_field_values_move.py::test_cf17_move_removes_retired_field_value` |
| AT-123.6 | The activity has an entry that records the removal and names the source project | Pass | `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` |
| AT-123.7 | The activity holds no removed value | Pass | `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` |
| AT-123.8 | The task detail holds no removed value | Pass | `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` |
| AT-123.9 | The task page removes the P1 field values and closes the editor | Pass | `web/src/TaskFields.test.tsx` "AT-107: a project move frame removes the project field values and the open editor" |
| AT-123.10 | No board filter finds the moved task by the removed value | Pass | `api/tests/test_board_field_filters_api.py::test_at123_moved_task_leaves_filters` |
| AT-123.11 | The audit entry holds the removed values | Pass | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` |
| AT-123.12 | The moved task has no value in the promoted field | Pass | `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` |
| AT-123.13 | No removed value shows | Pass | `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` |
| AT-123.14 | The task holds no removed value | Pass | `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` |
| AT-123.15 | The task holds no value of a P1 project custom field | Pass | `api/tests/test_field_values_move.py::test_cf17_move_to_operational_removes` |
| AT-123.16 | The request gets `422 link_with_detail_change` | Pass | `api/tests/test_field_values_move.py::test_at123_combined_patch_refused` |
| AT-123.17 | The project link, the stored values and the revisions do not change | Pass | `api/tests/test_field_values_move.py::test_at123_combined_patch_refused` |

### AT-15 Removal of access routes

Counts on `c702e18`: Pass 6. Total 6.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-15.8 | The read succeeds | Pass | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` |
| AT-15.9 | The add succeeds | Pass | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` |
| AT-15.10 | The edit succeeds | Pass | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` |
| AT-15.11 | The request gets the answer for a missing task | Pass | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access`, `api/tests/test_comments_api.py::test_at15_author_loses_access` |
| AT-15.12 | The request gets the answer for a missing task | Pass | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` |
| AT-15.13 | The request gets the answer for a missing task | Pass | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access`, `api/tests/test_comments_api.py::test_at15_author_loses_access` |

### AT-16 Ungranted user and restricted tasks

Counts on `c702e18`: Pass 8. Total 8.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-16.8 | The task is absent from the cards | Pass | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent` |
| AT-16.9 | The To Do total does not count the task | Pass | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent` |
| AT-16.10 | Private budget is absent from the choices | Pass | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent` |
| AT-16.11 | No page holds a Private budget card | Pass | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent_from_paging` |
| AT-16.12 | Each page total excludes the Private budget cards | Pass | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent_from_paging` |
| AT-16.13 | The answer is the same as for an unknown project | Pass | `api/tests/test_team_board_filters_api.py::test_restricted_project_same_as_unknown` |
| AT-16.14 | The page answers with no conflict, and its total does not count the hidden tasks | Pass | `api/tests/test_team_board_filters_api.py::test_hidden_card_gives_no_conflict` |
| AT-16.15 | No card of the restricted project shows on the team board of B | Pass | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A changes tasks of the restricted project: B sees nothing of them (AT-100)") |

### AT-18 Permitted project-link change

Counts on `c702e18`: Pass 2. Total 2.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-18.7 | The discussion holds the same comment | Pass | `api/tests/test_link_preview_api.py::test_at18_comments_persist_after_link` |
| AT-18.8 | The read succeeds, because destination visibility applies | Pass | `api/tests/test_link_preview_api.py::test_at18_comments_persist_after_link` |

### AT-38 Viewer is read-only

Counts on `c702e18`: Pass 3, Gap 2. Total 5.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-38.12 | The request gets the answer for a missing task | Pass | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` |
| AT-38.13 | No comment is stored | Pass | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` |
| AT-38.14 | The request is denied | Gap | Gap |
| AT-38.15 | Each request is denied | Gap | Gap |
| AT-38.16 | The section offers no comment box and no comment control | Pass | `web/src/TaskDiscussion.test.tsx` "CO-01: a Portfolio viewer gets no comment controls" |

### AT-41 Viewer task counts without details

Counts on `c702e18`: Pass 6, Gap 1. Total 7.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-41.12 | Each request gets the answer for a missing record | Pass | `api/tests/test_team_board_api.py::test_at41_viewer_gets_missing_record`, `api/tests/test_team_board_api.py::test_denied_reader_gets_404_before_input_checks` |
| AT-41.13 | No Team boards link shows | Pass | `web/src/teamBoardNav.test.tsx` "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found" |
| AT-41.14 | The not-found message shows and no board shows | Pass | `web/src/teamBoardNav.test.tsx` "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found", `web/src/TeamBoard.test.tsx` "AT-41: a 404 gives %s the not-found message and no board" (a Portfolio viewer) |
| AT-41.15 | The request gets the answer for a missing task | Pass | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` |
| AT-41.16 | The request gets the answer for a missing task | Pass | `api/tests/test_project_link_options.py::test_unreadable_task` |
| AT-41.17 | The request gets the answer for a missing task | Gap | Gap. Partial: `api/tests/test_link_preview_api.py::test_preview_page_cursor_rules` sends the request as a Contributor without access, not as a Portfolio viewer |
| AT-41.18 | No Discussion section shows | Pass | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" (step "CO-01: a Portfolio viewer reads no discussion") |

### AT-70 Organisation custom field administration

Counts on `c702e18`: Pass 10. Total 10.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-70.1 | Every request is denied | Pass | `api/tests/test_fields_api.py::test_at70_organisation_field_denied` |
| AT-70.2 | The request is denied | Pass | `api/tests/test_fields_api.py::test_at70_organisation_field_denied` |
| AT-70.3 | No definition changed | Pass | `api/tests/test_fields_api.py::test_at70_organisation_field_denied` |
| AT-70.4 | Each request succeeds | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited`, `api/tests/test_fields_api.py::test_audit_route`, `api/tests/test_fields_api.py::test_cf14_promotion` |
| AT-70.5 | The audit holds a `field.created` row with the label, type and settings | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-70.6 | The audit holds a `field.changed` row with the label before and after each change | Pass | `api/tests/test_fields_api.py::test_audit_route` |
| AT-70.7 | The audit holds a `field.changed` row with the mark before and after | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-70.8 | The audit holds a `field.retired` row | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-70.9 | The audit holds a `field.restored` row | Pass | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` |
| AT-70.10 | The audit holds one `field.promoted` row that names the field as it was before the promotion | Pass | `api/tests/test_fields_api.py::test_cf14_promotion` |

### AT-71 Project custom field administration

Counts on `c702e18`: Pass 7, Gap 3. Total 10.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-71.1 | The create succeeds | Pass | `api/tests/test_fields_api.py::test_at71_project_field_authority` |
| AT-71.2 | The change succeeds | Pass | `api/tests/test_fields_api.py::test_at71_project_field_authority` |
| AT-71.3 | The field is retired | Pass | `api/tests/test_fields_api.py::test_at71_project_field_authority` |
| AT-71.4 | The field is active | Pass | `api/tests/test_fields_api.py::test_at71_project_field_authority` |
| AT-71.5 | Each request is denied | Pass | `api/tests/test_fields_api.py::test_at71_project_field_authority` |
| AT-71.6 | The request is denied | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` sends no restore request for this Contributor |
| AT-71.7 | Each request is denied | Pass | `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case viewer) |
| AT-71.8 | The request is denied | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case viewer) sends no restore request |
| AT-71.9 | Each request is denied | Pass | `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case suspended) |
| AT-71.10 | The request is denied | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case suspended) sends no restore request |

### AT-72 Hidden project custom field definitions

Counts on `c702e18`: Pass 7, Gap 4. Total 11.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-72.1 | The answer is the same as for an unknown project | Pass | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` |
| AT-72.2 | The answer is the same as for an unknown field ID | Pass | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` |
| AT-72.3 | Each answer is the same as for an unknown field or project | Pass | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` |
| AT-72.4 | No label, help text or option of the field appears | Pass | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` |
| AT-72.5 | No field of Private budget appears | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project` reads the list as the owner, for a field of an organisation-visible project |
| AT-72.6 | No project custom field is offered | Pass | `web/src/BoardFieldFilters.test.tsx` "AC-24 rule 7: the team board never offers a project field" |
| AT-72.7 | The answer is the same as for an unknown key, apart from the echoed key | Pass | `api/tests/test_board_field_filters_api.py::test_at72_restricted_project_field_is_unknown` |
| AT-72.8 | No label or option of the field appears | Pass | `api/tests/test_board_field_filters_api.py::test_at72_restricted_project_field_is_unknown` |
| AT-72.9 | The answer is the same as for an unknown key, apart from the echoed key | Gap | Gap. Partial: `api/tests/test_board_field_reads_api.py::test_at72_project_field_on_every_read` reads the column page as the owner, who can read the project |
| AT-72.10 | The answer is the same as for an unknown key | Gap | Gap. Partial: `api/tests/test_board_field_filters_api.py::test_at97_my_tasks_and_search_refuse_fields` sends only an unknown key |
| AT-72.11 | No label, help text or option of the field appears | Gap | Gap. Partial: `api/tests/test_board_field_filters_api.py::test_at61_search_ignores_custom_values` searches for a value as the owner, not for a label or option |

### AT-73 Custom field values on tasks

Counts on `c702e18`: Pass 2, Gap 4. Total 6.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-73.1 | The change succeeds | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_at73_value_edit_authority` uses a Contributor of the task team Platform. `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes` edits the title only |
| AT-73.2 | The change succeeds | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_at73_value_edit_authority` edits an organisation field only, as a member of the task team |
| AT-73.3 | The request is denied | Pass | `api/tests/test_field_values_api.py::test_at73_value_edit_authority` |
| AT-73.4 | The request is denied | Gap | Gap |
| AT-73.5 | The answer is the same as for a missing task | Pass | `api/tests/test_field_values_api.py::test_at73_value_edit_authority` |
| AT-73.6 | The answer is the same as for a missing task | Gap | Gap. Partial: `api/tests/test_task_detail_api.py::test_same_404` reads a restricted task that has no custom field values |

### AT-75 Update with a field key of another project

Counts on `c702e18`: Pass 3, Gap 1. Total 4.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-75.1 | The whole update is rejected with 422 `field_key_not_available` | Pass | `api/tests/test_field_values_api.py::test_at75_key_of_another_project` |
| AT-75.2 | No value and no revision changed | Pass | `api/tests/test_field_values_api.py::test_at75_key_of_another_project` |
| AT-75.3 | The body names only the sent key, with no label or project of the other field | Pass | `api/tests/test_field_values_api.py::test_at75_key_of_another_project`, `api/tests/test_field_values_api.py::test_ac25_unknown_retired_and_other_project_keys` |
| AT-75.4 | The title does not change | Gap | Gap. Partial: `api/tests/test_field_values_api.py::test_ac25_one_invalid_value_rejects_all` sends a title with an invalid value, not with a key of another project |

### AT-78 Export downloads after a disclosure change

Counts on `c702e18`: Pass 5. Total 5.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-78.1 | The disclosure revision increments by one | Pass | `api/tests/test_fields_api.py::test_at78_revision_bumps` |
| AT-78.2 | The disclosure revision increments by one | Pass | `api/tests/test_fields_api.py::test_at78_revision_bumps` |
| AT-78.3 | The disclosure revision increments by one | Pass | `api/tests/test_fields_api.py::test_at78_revision_bumps` |
| AT-78.4 | The disclosure revision increments by one | Pass | `api/tests/test_fields_api.py::test_at78_revision_bumps` |
| AT-78.5 | The disclosure revision increments by one | Pass | `api/tests/test_fields_api.py::test_at78_revision_bumps` |

### AT-79 Operational task custom field values

Counts on `c702e18`: Gap 7. Total 7.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-79.1 | The answer is the same as for a missing task | Gap | Gap. Partial: `api/tests/test_task_detail_api.py::test_same_404` reads an operational task that has no custom field values |
| AT-79.2 | The answer is the same as for a missing task | Gap | Gap. Partial: `api/tests/test_task_edit_denials.py::test_not_readable` (case stranger, operational, patch) edits the title, not a value |
| AT-79.3 | The answer is the same as for a missing task | Gap | Gap |
| AT-79.4 | The organisation field values appear | Gap | Gap. Partial: `api/tests/test_card_values_api.py::test_project_field_never_on_team_board` shows an operational card value to a Platform member on the team board, not in the task |
| AT-79.5 | The change succeeds | Gap | Gap |
| AT-79.6 | The organisation field values appear | Gap | Gap |
| AT-79.7 | The change succeeds | Gap | Gap |

### AT-80 Person field and an ungranted person

Counts on `c702e18`: Pass 6. Total 6.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-80.1 | The answer is the same as for a missing task | Pass | `api/tests/test_person_values_api.py::test_at80_selection_grants_nothing` |
| AT-80.2 | No notification exists | Pass | `api/tests/test_person_values_api.py::test_at80_selection_grants_nothing` |
| AT-80.3 | The task is absent | Pass | `api/tests/test_person_values_api.py::test_at80_selection_grants_nothing` |
| AT-80.4 | The suspended user is absent | Pass | `api/tests/test_people_api.py::test_at80_enabled_users_only` |
| AT-80.5 | Each candidate holds only the user ID, the name and the team names, with no project detail | Pass | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` |
| AT-80.6 | The answer is the same as for a missing record, with no project detail | Pass | `api/tests/test_people_api.py::test_at80_denials_answer_missing_record` |

### AT-81 Person field with a deactivated user

Counts on `c702e18`: Pass 5. Total 5.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-81.1 | The value still holds Contributor | Pass | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` |
| AT-81.2 | The field shows Contributor with `active` false | Pass | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` |
| AT-81.3 | The field shows the name with "(inactive)" | Pass | `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value", `web/src/PersonPicker.test.tsx` "AT-122: a stored inactive person shows as inactive and is never offered again" |
| AT-81.4 | Each request is rejected with 422 | Pass | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` |
| AT-81.5 | Stranger is absent | Pass | `api/tests/test_people_api.py::test_at80_enabled_users_only` |

### AT-82 Project custom fields after a project move

Counts on `c702e18`: Pass 1, Gap 6. Total 7.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-82.1 | No value of a project custom field of A appears | Gap | Gap. Partial: `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` reads as a Contributor who reads both projects |
| AT-82.2 | No label of a project custom field of A appears | Gap | Gap. Partial: `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` checks the value text only, as a reader of both projects |
| AT-82.3 | No value of a project custom field of A appears | Gap | Gap. Partial: `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` reads as a Contributor who reads both projects |
| AT-82.4 | No label of a project custom field of A appears | Gap | Gap. Partial: `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` checks the entry keys as a reader of both projects |
| AT-82.5 | No value or label of a project custom field of A appears | Gap | Gap. Partial: `web/src/TaskFields.test.tsx` "AT-107: a project move frame removes the project field values and the open editor" covers a page that is open during the move |
| AT-82.6 | The removed values of the fields of A appear | Pass | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` |
| AT-82.7 | The request is denied | Gap | Gap. Partial: `api/tests/test_fields_api.py::test_audit_route` denies non-administrators with a field filter, not a task filter |

### AT-83 Viewer live subscriptions

Counts on `c702e18`: Pass 2. Total 2.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-83.4 | The subscription is denied with the answer for a missing record | Pass | `api/tests/test_live_team_board.py::test_at83_team_board_subscription`, `api/tests/test_live_subscribe.py::test_denial_is_not_found` (the `viewer` and `team-board:{PLATFORM}` case) |
| AT-83.5 | The denial of the real team board is the same as the denial of the missing team board | Pass | `api/tests/test_live_team_board.py::test_at83_team_board_subscription` |

### AT-84 Team board live events and restricted tasks

Counts on `c702e18`: Pass 8, Gap 7. Total 15.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-84.1 | W receives no event about it, including no column event | Pass | `api/tests/test_live_team_board.py::test_at92_team_reorder` (the "Hidden new" create) |
| AT-84.2 | W receives no event about them, including no column event | Pass | `api/tests/test_live_team_board.py::test_at100_team_run` (the `50` case) |
| AT-84.3 | W receives no event about it, including no column event | Pass | `api/tests/test_live_board_comments.py::test_at84_comment_team_board` |
| AT-84.4 | W receives no event about it, including no column event | Gap | Gap. Partial: `api/tests/test_live_team_board.py::test_at92_team_reorder` covers reorders inside one column, not a column move |
| AT-84.5 | No R card shows on the team board of W | Pass | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A changes tasks of the restricted project: B sees nothing of them (AT-100)") |
| AT-84.6 | W receives no event about it | Pass | `api/tests/test_live_board_comments.py::test_at84_comment_team_board` |
| AT-84.7 | The refetch shows no R task | Pass | `e2e/tests/comment-notifications.spec.ts` "a comment on a restricted task reaches only granted board watchers (AT-84 comment case)" (step "B reconnects: the refetch shows no restricted task") |
| AT-84.8 | The column counts of W do not change | Gap | Gap. Partial: `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" checks the counts with no reconnect. `api/tests/test_live_team_board.py::test_at100_team_run` compares frames, not reads |
| AT-84.9 | G receives an invalidation event within about 1 second | Gap | Gap. Partial: `api/tests/test_live_team_board.py::test_at84_create_edit_move` times the create of an organisation-project task, not an R task. Its bound is 2 seconds |
| AT-84.10 | G receives an invalidation event within about 1 second | Gap | Gap. Partial: `api/tests/test_live_team_board.py::test_at100_team_run` (the `50` case) gives G frames that can merge, with no time check |
| AT-84.11 | G receives an invalidation event within about 1 second | Gap | Gap. Partial: `api/tests/test_live_team_board.py::test_at84_create_edit_move` moves an organisation-project task with no time check |
| AT-84.12 | G receives an invalidation event within about 1 second | Pass | `api/tests/test_live_board_comments.py::test_at84_comment_team_board` (bound 2 seconds) |
| AT-84.13 | The refetch of G shows each change | Gap | Gap. Partial: `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" shows the changes of an organisation-project task, not an R task |
| AT-84.14 | The refetch of G shows the change | Gap | Gap. Open item 8 |
| AT-84.15 | No event carries a field value | Pass | `api/tests/test_live_team_board.py::test_at84_create_edit_move`, `api/tests/test_live_board_comments.py::test_at84_comment_team_board`, `e2e/tests/comment-notifications.spec.ts` "a comment on a restricted task reaches only granted board watchers (AT-84 comment case)" |

### AT-86 Operational task live events

Counts on `c702e18`: Pass 7, Gap 1. Total 8.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-86.4 | The member receives `task.left_board` for the task on the Platform team board | Pass | `api/tests/test_live_team_board.py::test_at86_team_change_departure` |
| AT-86.5 | The member receives `task.left_board` for the task on the Platform team board | Gap | Gap. Partial: `api/tests/test_outbox_access.py::test_operational_team_change` checks the outbox row of the old team board, not the frame. `api/tests/test_live_team_board.py::test_at86_team_change_departure` uses a project task |
| AT-86.6 | The member receives `task.left_board` for the task | Pass | `api/tests/test_live_team_board.py::test_at86_team_change_departure` (the watcher makes no board read) |
| AT-86.7 | The frame carries no destination team label | Pass | `api/tests/test_live_team_board.py::test_at86_team_change_departure` |
| AT-86.8 | The frame carries no field value | Pass | `api/tests/test_live_team_board.py::test_at86_team_change_departure` |
| AT-86.9 | The Contributor receives no event that names the task | Pass | `api/tests/test_live_team_board.py::test_team_change_unreadable_task_no_departure` |
| AT-86.10 | Only the administrator receives the event | Pass | `api/tests/test_live_team_board.py::test_operational_task_recipients`. Open item 22 |
| AT-86.11 | The card leaves the team board | Pass | `web/src/TeamBoardLive.test.tsx` "task.left_board removes the card from the team board" |

### AT-87 Live events for a hidden comment and a withdrawn update

Counts on `c702e18`: Pass 5. Total 5.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-87.1 | B receives one event for the task | Pass | `api/tests/test_live_comment_purge.py::test_at87_hide_frame_and_placeholder` |
| AT-87.2 | No event holds retained text or the comment ID | Pass | `api/tests/test_live_comment_purge.py::test_at87_hide_frame_and_placeholder`, `api/tests/test_comments_api.py::test_at87_live_events` |
| AT-87.3 | The hidden comment is a placeholder with no body | Pass | `api/tests/test_live_comment_purge.py::test_at87_hide_frame_and_placeholder` |
| AT-87.4 | Each page shows the placeholder and no hidden text, without a reload | Pass | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" (step "AT-29: both ordinary readers get the placeholder with no reload") |
| AT-87.5 | The body leaves the page and the placeholder shows | Pass | `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" |

### AT-92 Reorder denial and restricted-board reorder

Counts on `c702e18`: Pass 12. Total 12.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-92.14 | Each request is denied | Pass | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` |
| AT-92.15 | No team board order changes | Pass | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` |
| AT-92.16 | The request is denied | Pass | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` |
| AT-92.17 | The card does not move | Pass | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` |
| AT-92.18 | No card is draggable and no reorder control shows | Pass | `web/src/TeamBoardOrder.test.tsx` "AT-92: a Portfolio viewer gets no drag and no reorder controls on a team board" |
| AT-92.19 | The reorder succeeds | Pass | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` |
| AT-92.20 | The Contributor receives no reorder frame | Pass | `api/tests/test_live_team_board.py::test_at92_team_reorder` |
| AT-92.21 | The order in the answer does not change | Pass | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` |
| AT-92.22 | The answers hold no hidden card, position or count | Pass | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` |
| AT-92.23 | The answer is the same as for a missing neighbour | Pass | `api/tests/test_team_board_order_api.py::test_at92_hidden_neighbour_same_as_missing` |
| AT-92.24 | The answer is the same as for a missing neighbour | Pass | `api/tests/test_team_board_order_api.py::test_at92_hidden_neighbour_same_as_missing` |
| AT-92.25 | The board shows the conflict reason and reloads the column, and nothing names a hidden card | Pass | `web/src/TeamBoardOrder.test.tsx` "AT-92: a team board reorder answered with %i shows its reason and reloads" (the 409 case) |

### AT-100 No client sequence on live frames

Counts on `c702e18`: Pass 2, Gap 1. Total 3.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-100.4 | The watcher receives the same frames in both runs | Pass | `api/tests/test_live_team_board.py::test_at100_team_run` (the `0` and `50` cases) |
| AT-100.5 | The refetches return the same data in both runs | Gap | Gap. Partial: `api/tests/test_live_team_board.py::test_at100_team_run` compares frames only. `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" checks the screen with no reconnect and one run |
| AT-100.6 | No frame carries a sequence, a resume token, a count, a field value or the disclosure revision | Pass | `api/tests/test_live_team_board.py::test_at100_team_run` |

### AT-101 Task that leaves a team board

Counts on `c702e18`: Pass 12. Total 12.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-101.1 | Watcher 1 receives "task T left this board" | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) |
| AT-101.2 | Watcher 2 receives "task T left this board" | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) |
| AT-101.3 | Watcher 3 receives "task T left this board" | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) |
| AT-101.4 | Watcher 4 receives "task T left this board" | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) |
| AT-101.5 | Each of the four tabs receives the departure of T | Pass | `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" |
| AT-101.6 | The To Do total drops by one | Pass | `web/src/TeamBoardLive.test.tsx` "AT-101: task.left_board of an unloaded card reloads the column with a next page", `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" |
| AT-101.7 | Watcher 4 receives no replay | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" |
| AT-101.8 | The refetch omits T | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case` |
| AT-101.9 | Neither tab receives a replay | Pass | `api/tests/test_live_at101.py::test_at101_n005_reconnect_two_tabs` |
| AT-101.10 | Watcher 5 receives no event that names T | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" |
| AT-101.11 | No event names the destination | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" |
| AT-101.12 | No event carries a field value | Pass | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" |

### AT-104 Hidden cards in a team board column

Counts on `c702e18`: Pass 6, Gap 4. Total 10.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-104.1 | R1 receives no frame | Pass | `api/tests/test_live_team_board.py::test_at92_team_reorder` |
| AT-104.2 | R1 receives no frame | Pass | `api/tests/test_live_team_board.py::test_at92_team_reorder` |
| AT-104.3 | R1 receives no frame | Pass | `api/tests/test_live_team_board.py::test_at92_team_reorder` |
| AT-104.4 | R1 receives no frame | Gap | Gap. Partial: `api/tests/test_outbox_events.py::test_reorder_repair_without_change` (the `team` case) shows that a repair with no visible change writes no event, with no hidden card and no watcher |
| AT-104.5 | The refetched order of R1 does not change | Pass | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` |
| AT-104.6 | The refetched order of R1 does not change | Gap | Gap. Partial: `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` inserts the hidden cards before the first read and has no Move to bottom |
| AT-104.7 | The refetched order of R1 does not change | Gap | Gap |
| AT-104.8 | No frame contains a rank value | Pass | `api/tests/test_live_team_board.py::test_at92_team_reorder`, `api/tests/test_live_team_board.py::test_at84_create_edit_move` |
| AT-104.9 | No answer contains a rank value | Gap | Gap. Partial: `api/tests/test_team_board_api.py::test_cards_name_project_or_operational` checks the board read and `api/tests/test_team_board_order_api.py::test_move_to_top_uses_whole_team_column` checks one reorder answer. No test checks the column pages, the drops or the 409 answers |
| AT-104.10 | The card is first in the whole column, as an administrator sees it | Pass | `api/tests/test_team_board_order_api.py::test_move_to_top_uses_whole_team_column` |

### AT-105 Project-link attach and visibility confirmation

Counts on `c702e18`: Pass 6. Total 6.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-105.5 | The preview holds each comment that becomes visible to readers of B | Pass | `api/tests/test_link_preview_api.py::test_at105_preview_content` |
| AT-105.6 | The hidden comment is in the preview without its body | Pass | `api/tests/test_link_preview_api.py::test_at105_preview_content` |
| AT-105.7 | The pages together hold every comment | Pass | `api/tests/test_link_preview_api.py::test_at105_every_comment_in_paged_preview` |
| AT-105.8 | The confirmation lists the comments that become visible | Pass | `web/src/DiscussionPurge.test.tsx` "AT-105: the preview lists the comments without a hidden body" |
| AT-105.9 | The confirmation shows no body of the hidden comment | Pass | `web/src/DiscussionPurge.test.tsx` "AT-105: the preview lists the comments without a hidden body" |
| AT-105.10 | The move is not sent before every comment shows in the confirmation | Pass | `web/src/DiscussionPurge.test.tsx` "AT-105: Move task waits until every preview comment is loaded" |

### AT-106 Write authority under concurrent revocation

Counts on `c702e18`: Pass 8, Gap 4. Total 12.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-106.13 | The bulk team change is rejected | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `revocation`) |
| AT-106.14 | Nothing of the bulk team change commits for any of the three tasks | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `revocation`) |
| AT-106.15 | The team change of the three tasks stays committed | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `bulk`) |
| AT-106.16 | The request is denied | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `bulk`) |
| AT-106.17 | The bulk team change is rejected | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `revocation`) |
| AT-106.18 | Nothing of the bulk team change commits for any of the three tasks | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `revocation`) |
| AT-106.19 | The team change of the three tasks stays committed | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `bulk`) |
| AT-106.20 | The request is denied | Pass | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `bulk`) |
| AT-106.21 | The bulk team change is rejected | Gap | Gap |
| AT-106.22 | Nothing of the bulk team change commits for any of the three tasks | Gap | Gap |
| AT-106.23 | The team change of the three tasks stays committed | Gap | Gap |
| AT-106.24 | The request is denied | Gap | Gap |

### AT-107 Client purge on partial access loss

Counts on `c702e18`: Pass 10, Gap 1. Total 11.

| Case | Expected outcome | State | Evidence on `c702e18` |
|---|---|---|---|
| AT-107.10 | The Data team board subscriptions stay open | Pass | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` |
| AT-107.11 | Each connection receives the purge control | Pass | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` |
| AT-107.12 | The control names only the affected view | Pass | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` |
| AT-107.13 | The control carries no disclosure revision | Pass | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` |
| AT-107.14 | The view removes the R card and keeps only what the reload returns | Pass | `web/src/TeamBoardLive.test.tsx` "view.refetch purges the team board and keeps only what the reload returns" |
| AT-107.15 | Both tabs refetch their open views | Pass | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" |
| AT-107.16 | Both tabs remove every R card and value from the views | Pass | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" |
| AT-107.17 | No R card or value stays in the caches or the stored query data | Gap | Gap. Partial: `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" checks the screen only |
| AT-107.18 | The drag is cancelled, and the drop moves nothing | Pass | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" |
| AT-107.19 | The editor shows no R data | Pass | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" |
| AT-107.20 | The Contributor receives no purge control | Pass | `api/tests/test_live_team_board.py::test_unaffected_team_board_no_refetch` |

## 10. Rerun on `ac06552`

Packet 141 (`docs/specs/141-i3-acceptance-rerun.md`) added this section on 2026-12-28. Sections 1 to 9 give the first run, on `c702e18`. They stay unchanged.

### 10.1 Commit and scope

- The acceptance commit of the rerun is `ac06552`, the merge of PR #204 (packet 140).
- The command `git log --first-parent --oneline c702e18..ac06552` lists 24 merges, PRs #181 to #204. They are packets 117 to 140.
- The rerun runs the current catalogue. In the same range, 9 packets changed it: 127, 129, 130, 132, 133 and 136 to 139. It holds 671 child cases of 57 parents. Section 8 of the catalogue holds the 123 cases of AT-140 to AT-145 (DEC-55.2).
- The worktree of packet 141 started from `ac06552`. The packet adds only Markdown files, so each run on the worktree is a run on `ac06552`.
- Every run used throwaway containers. No run connected to `pm_app_dev` or `pm_app_demo`.
- The state values and rules of section 3 apply, with one added value: `E2E` evidence open (section 10.4).

### 10.2 Runs

| Run | Command or source | Result on `ac06552` |
|---|---|---|
| pytest | `UV_NO_SYNC=1 make test`, with a JUnit report, from 19:05 UTC | 5,474 passed, 0 failed, 0 skipped and 0 errors, in 26.2 minutes |
| Vitest | `make test` | 1,584 passed, 0 failed, in 81 files |
| Web build and the no-eval check | `make test` | The production build passed. "No eval or Function constructor in dist." `make test` ended with exit code 0 |
| Playwright smoke test | `flock /dev/shm/pm-e2e.lock make e2e-dev`, in parallel with `make test`, from 19:05 UTC | 143 passed, 0 failed, 0 skipped of 143 tests, in 13.4 minutes. "Cleanup: no container, network, volume, image tag or folder of the run remains." `make e2e-clean` did not run |
| Load average | `uptime` before and after the runs | 2.1 at the start. Up to 7.4 during the runs. 3.0 when Playwright ended and 6.9 when `make test` ended. Other jobs ran on the host at the same time |
| Manual sessions | `docs/reviews/increment-3-manual-sessions.md` | S1 to S5 passed, run by David Tidey on 2026-12-28 on `733ab54` (packet 140). `git diff --stat 733ab54 ac06552 -- api web e2e tests` gives no output. So no code or test changed between the two commits |
| `CI` workflow run 52363998563 | GitHub, push to `main` on `ac06552`, read with the public REST API at about 19:35 UTC | Completed, conclusion success. Job `test` ran from 19:01:25 to 19:29:11 UTC |
| `E2E` workflow run 52363998527 | GitHub, push to `main` on `ac06552`, read with the public REST API at about 19:35 UTC | Completed, conclusion failure. Job `e2e` ran from 19:01:24 to 19:19:15 UTC. The step "Browser smoke test" failed with exit code 2. Run attempt 1. Section 10.7 gives the facts |
| `E2E` workflow run 52363998527, attempt 2 | GitHub, the same run on `ac06552`, started again. Recorded by DEC-60.1 (2026-12-28) | Completed with success on 2026-12-28 at 21:26 UTC. Answer (2026-12-28, DEC-60.1): attempt 2 is the `E2E` evidence under DEC-47.11. Section 10.7 gives the failed tests of attempt 1 |
| AT-130 tool, shared host | `flock /dev/shm/pm-e2e.lock make measure-at130`, after `make test` and `make e2e-dev`, from 19:33 UTC | Run `5f11366f10ce`, evidence only. Playwright status 0, no problem, a valid sample. Whole sample: 400 changes, p95 781.5 ms, 0 misses, pass. Load average 5.0 at the start and 2.3 at the end. Other jobs can run on the host, so this is not a quiet-host run. Section 10.7 gives the numbers |

No test failed in a local run on `ac06552`. So no test ran alone again. The `E2E` run failed (section 10.7). Its log needs a sign-in, so this packet did not read the failed test or run it alone.

### 10.3 Inventories and citations

- The test inventories of `ac06552` hold 5,474 pytest tests, 1,188 Vitest titles in 81 files and 143 Playwright tests in 47 files.
- The list of `make e2e-dev` does not hold `e2e/tests/measure/at130.spec.ts`. Its list with `PM_E2E_MEASURE=at130` holds the one AT-130 test.
- A script read the 666 cases that cite a test. It found 756 citations of 371 distinct tests. The distinct tests are 260 pytest tests, 94 Vitest titles and 17 Playwright tests.
- Every cited test is in the inventories. No cited test was renamed or moved after its catalogue cell. Every case cites the test name of the catalogue.
- Three quoted phrases in the evidence cells are not test titles. They are "Both tabs handle the control" (AT-107.17) and "can write" (AT-145.8, twice). Each is a reading note. The same cell also cites a real title, and the inventory holds it.
- The command `git diff --stat 288bd97 ac06552 -- api web/src e2e tests` shows the changes after the last catalogue cells. It lists 6 files of 3 packets:
  - Packet 137 added `web/src/queryDataTestSupport.ts` and changed `web/src/TeamBoardLiveGapTabs.test.tsx`.
  - Packet 138 changed `web/src/boardFieldUpkeep.ts`, `web/src/boardFieldUpkeep.test.tsx` and `web/src/TeamBoardLiveGapTabs.test.tsx`.
  - Packet 139 changed `web/src/useSearch.ts` and `web/src/Search.test.tsx`.
  - AT-107.17 cites the title of `web/src/TeamBoardLiveGapTabs.test.tsx` that packet 137 gave it. The catalogue cell names it. Packet 138 made the expected-fail test of the file a normal assertion.
  - AT-97.42 cites `web/src/Search.test.tsx` "AT-97.42: the search page offers no sort by a custom field". Packet 139 added two tests to the file. The cited test keeps its title.
- The method of section 2 applies, with one change. The parse script also reads catalogue section 8, the cases of AT-140 to AT-145. The scripts and logs are scratch files in `/dev/shm/p141` on the run host. They are not kept.

### 10.4 Totals

The state values of section 3 have no value for one situation of this rerun. A Playwright case cites the local `make e2e-dev` run and the `E2E` run (DEC-47.11). On `ac06552`, every cited Playwright test passed in the local run. The `E2E` run failed, and the failed test is not known. So these cases are neither Pass nor Fail. This record shows them as "`E2E` evidence open". It does not guess their state.

| State | Cases on `ac06552` | Cases on `c702e18` (section 4.1) |
|---|---|---|
| Pass | 608 | 453 |
| Fail | 0 | 0 |
| Manual pending | 0 | 0 |
| Gap | 2 | 95 |
| Deferred | 0 | 0 |
| `E2E` evidence open | 61 | Not used |
| **Total** | **671** | **548** |

- The 61 cases with the `E2E` evidence open cite a Playwright test. 40 of them cite only Playwright tests. 21 also cite pytest or Vitest tests, and those passed.
- If the failed test of the `E2E` run is not cited, the 61 cases are Pass: 669 Pass and 2 Gap. If a cited test failed, its cases are Fail until a run shows the cause.
- The five manual cases are Pass from the sessions on `733ab54`, as on `c702e18`.
- Of the 95 Gap cases of `c702e18`, 91 are Pass and 2 have the `E2E` evidence open. AT-130.11 and AT-130.13 stay Gap (section 10.7).
- The 123 cases of catalogue section 8 are new. 114 are Pass, and 9 have the `E2E` evidence open.
- No case is Deferred. No DEC defers an Increment 3 case.
- The 18 Pass cases of section 4.1 that rest on a reading for David stay Pass. David has not answered the seven items yet (`docs/reviews/increment-3-acceptance.md`, section 11).
- Answer (2026-12-28, DEC-60.1, DEC-60.2, DEC-60.3): the 61 cases with the `E2E` evidence open are Pass (DEC-60.1). AT-130.11 and AT-130.13 are Pass (DEC-60.2). David Tidey confirmed the seven readings, so the 18 cases stay Pass (DEC-60.3). After DEC-60, all 671 cases are Pass. Section 12.3 of `docs/reviews/increment-3-acceptance.md` gives the counts.

### 10.5 Counts per catalogue section

| Section of the catalogue | Parents | Pass | Fail | Manual pending | Gap | Deferred | `E2E` evidence open | Total |
|---|---|---|---|---|---|---|---|---|
| 4. Core workflow and team board | 10 | 83 | 0 | 0 | 0 | 0 | 15 | 98 |
| 5. Real-time | 3 | 13 | 0 | 0 | 2 | 0 | 7 | 22 |
| 6. Custom fields | 12 | 219 | 0 | 0 | 0 | 0 | 14 | 233 |
| 7. Access (03) | 26 | 179 | 0 | 0 | 0 | 0 | 16 | 195 |
| 8. Increment 3 items of DEC-55.2 | 6 | 114 | 0 | 0 | 0 | 0 | 9 | 123 |
| **Total** | **57** | **608** | **0** | **0** | **2** | **0** | **61** | **671** |

### 10.6 Counts per parent, Increment 3 parts only

The rule of section 4.3 applies. 32 of the 57 parents have every Increment 3 case Pass. 24 parents have only Pass cases and cases with the `E2E` evidence open. AT-130 has 2 Gap cases.

| Parent | Section | Pass | Fail | Manual pending | Gap | Deferred | `E2E` evidence open | Total | Pass on `c702e18` |
|---|---|---|---|---|---|---|---|---|---|
| AT-04 | 4 | 8 | 0 | 0 | 0 | 0 | 2 | 10 | 9 of 10 |
| AT-06 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 4 | 4 of 4 |
| AT-08 | 4 | 15 | 0 | 0 | 0 | 0 | 0 | 15 | 14 of 15 |
| AT-09 | 4 | 4 | 0 | 0 | 0 | 0 | 4 | 8 | 6 of 8 |
| AT-10 | 4 | 5 | 0 | 0 | 0 | 0 | 4 | 9 | 8 of 9 |
| AT-11 | 4 | 5 | 0 | 0 | 0 | 0 | 0 | 5 | 4 of 5 |
| AT-29 | 4 | 11 | 0 | 0 | 0 | 0 | 0 | 11 | 10 of 11 |
| AT-31 | 4 | 8 | 0 | 0 | 0 | 0 | 0 | 8 | 8 of 8 |
| AT-95 | 4 | 15 | 0 | 0 | 0 | 0 | 3 | 18 | 16 of 18 |
| AT-139 | 4 | 8 | 0 | 0 | 0 | 0 | 2 | 10 | 10 of 10 |
| AT-62 | 5 | 12 | 0 | 0 | 0 | 0 | 5 | 17 | 7 of 17 |
| AT-64 | 5 | 1 | 0 | 0 | 0 | 0 | 2 | 3 | 2 of 3 |
| AT-130 | 5 | 0 | 0 | 0 | 2 | 0 | 0 | 2 | 0 of 2 |
| AT-54 | 6 | 9 | 0 | 0 | 0 | 0 | 2 | 11 | 11 of 11 |
| AT-55 | 6 | 43 | 0 | 0 | 0 | 0 | 1 | 44 | 42 of 44 |
| AT-56 | 6 | 10 | 0 | 0 | 0 | 0 | 3 | 13 | 13 of 13 |
| AT-57 | 6 | 12 | 0 | 0 | 0 | 0 | 1 | 13 | 12 of 13 |
| AT-58 | 6 | 16 | 0 | 0 | 0 | 0 | 0 | 16 | 11 of 16 |
| AT-59 | 6 | 7 | 0 | 0 | 0 | 0 | 0 | 7 | 5 of 7 |
| AT-60 | 6 | 20 | 0 | 0 | 0 | 0 | 0 | 20 | 15 of 20 |
| AT-61 | 6 | 19 | 0 | 0 | 0 | 0 | 3 | 22 | 20 of 22 |
| AT-97 | 6 | 26 | 0 | 0 | 0 | 0 | 3 | 29 | 26 of 29 |
| AT-99 | 6 | 19 | 0 | 0 | 0 | 0 | 0 | 19 | 14 of 19 |
| AT-122 | 6 | 21 | 0 | 0 | 0 | 0 | 1 | 22 | 21 of 22 |
| AT-123 | 6 | 17 | 0 | 0 | 0 | 0 | 0 | 17 | 16 of 17 |
| AT-15 | 7 | 6 | 0 | 0 | 0 | 0 | 0 | 6 | 6 of 6 |
| AT-16 | 7 | 7 | 0 | 0 | 0 | 0 | 1 | 8 | 8 of 8 |
| AT-18 | 7 | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 2 of 2 |
| AT-38 | 7 | 5 | 0 | 0 | 0 | 0 | 0 | 5 | 3 of 5 |
| AT-41 | 7 | 6 | 0 | 0 | 0 | 0 | 1 | 7 | 6 of 7 |
| AT-70 | 7 | 10 | 0 | 0 | 0 | 0 | 0 | 10 | 10 of 10 |
| AT-71 | 7 | 10 | 0 | 0 | 0 | 0 | 0 | 10 | 7 of 10 |
| AT-72 | 7 | 11 | 0 | 0 | 0 | 0 | 0 | 11 | 7 of 11 |
| AT-73 | 7 | 6 | 0 | 0 | 0 | 0 | 0 | 6 | 2 of 6 |
| AT-75 | 7 | 4 | 0 | 0 | 0 | 0 | 0 | 4 | 3 of 4 |
| AT-78 | 7 | 5 | 0 | 0 | 0 | 0 | 0 | 5 | 5 of 5 |
| AT-79 | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 7 | 0 of 7 |
| AT-80 | 7 | 6 | 0 | 0 | 0 | 0 | 0 | 6 | 6 of 6 |
| AT-81 | 7 | 5 | 0 | 0 | 0 | 0 | 0 | 5 | 5 of 5 |
| AT-82 | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 7 | 1 of 7 |
| AT-83 | 7 | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 2 of 2 |
| AT-84 | 7 | 12 | 0 | 0 | 0 | 0 | 3 | 15 | 8 of 15 |
| AT-86 | 7 | 8 | 0 | 0 | 0 | 0 | 0 | 8 | 7 of 8 |
| AT-87 | 7 | 4 | 0 | 0 | 0 | 0 | 1 | 5 | 5 of 5 |
| AT-92 | 7 | 12 | 0 | 0 | 0 | 0 | 0 | 12 | 12 of 12 |
| AT-100 | 7 | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 2 of 3 |
| AT-101 | 7 | 6 | 0 | 0 | 0 | 0 | 6 | 12 | 12 of 12 |
| AT-104 | 7 | 10 | 0 | 0 | 0 | 0 | 0 | 10 | 6 of 10 |
| AT-105 | 7 | 6 | 0 | 0 | 0 | 0 | 0 | 6 | 6 of 6 |
| AT-106 | 7 | 12 | 0 | 0 | 0 | 0 | 0 | 12 | 8 of 12 |
| AT-107 | 7 | 7 | 0 | 0 | 0 | 0 | 4 | 11 | 10 of 11 |
| AT-140 | 8 | 8 | 0 | 0 | 0 | 0 | 0 | 8 | Not in the catalogue |
| AT-141 | 8 | 51 | 0 | 0 | 0 | 0 | 1 | 52 | Not in the catalogue |
| AT-142 | 8 | 17 | 0 | 0 | 0 | 0 | 1 | 18 | Not in the catalogue |
| AT-143 | 8 | 19 | 0 | 0 | 0 | 0 | 0 | 19 | Not in the catalogue |
| AT-144 | 8 | 8 | 0 | 0 | 0 | 0 | 5 | 13 | Not in the catalogue |
| AT-145 | 8 | 11 | 0 | 0 | 0 | 0 | 2 | 13 | Not in the catalogue |
| **Total** | | **608** | **0** | **0** | **2** | **0** | **61** | **671** | **453 of 548** |

### 10.7 Cases that are not Pass

| Case | State | Reason |
|---|---|---|
| AT-130.11 | Gap | The evidence is the quiet-host run of `make measure-at130` on the acceptance commit (catalogue open item 7, confirmed by David Tidey on 2026-12-27). `make test` and `make e2e-dev` do not run it. Other jobs ran on the host during this packet, so no run of this packet is a quiet-host run. The unit test of the tool plan passes. Answer (2026-12-28, DEC-60.2): Pass. David Tidey accepts the shared-host run `5f11366f10ce` on `ac06552` as the evidence. Its sample holds 70 team board moves and 30 team board reorders |
| AT-130.13 | Gap | The same reason. The unit test of the check for a missing two-board change passes. Answer (2026-12-28, DEC-60.2): Pass. David Tidey accepts the shared-host run `5f11366f10ce` on `ac06552` as the evidence. Its sample holds 100 two-board moves |
| 61 cases, section 10.8 and 10.9 | `E2E` evidence open | `E2E` run 52363998527 on `ac06552` failed in its step "Browser smoke test", with exit code 2. The one check annotation says only "Process completed with exit code 2." The job log needs a sign-in, so this packet did not read it. The run has one artifact, `e2e-failure-52363998527-1`. It also needs a sign-in. The local run passed all 143 tests. Answer (2026-12-28, DEC-60.1): Pass. Attempt 2 of the run completed with success. "Answer on the `E2E` run (DEC-60.1)" after this table gives the facts |

Answer on the `E2E` run (DEC-60.1): (added 2026-12-28, DEC-60)

- Attempt 1 of `E2E` run 52363998527 on `ac06552` failed 2 of 143 tests in its step "Browser smoke test".
- The first failed test is `e2e/tests/live-notifications.spec.ts:161` (AT-64.1, AT-64.2).
- The second failed test is `e2e/tests/manual-m4-live.spec.ts:34` (AT-31.7, AT-136.9).
- Each test waited 20 s for a live change that did not arrive.
- Each test also failed once alone in `E2E` runs 51977785300 and 51965119581 (2026-12-26), and passed in later runs.
- No Increment 3 case cites either test. Neither spec file is in the catalogue or in this record.
- Attempt 2 of the same run on `ac06552` completed with success on 2026-12-28 at 21:26 UTC. It is the `E2E` evidence under DEC-47.11.
- So the 61 cases with the `E2E` evidence open are Pass. This includes the 61 rows of sections 10.8 and 10.9 with that state.
- The two tests are an open follow-up, a live-update flake on the GitHub runner. They are not a defect of a case.

Facts about the `E2E` run:

- The `E2E` run 52179645385 on `733ab54` completed with success. The command `git diff --stat 733ab54 ac06552` lists only the 7 Markdown files of packet 140. So the two runs used the same code, tests and workflow.
- Section 11.8 of `docs/reviews/increment-3-acceptance.md` asks David how to close the `E2E` evidence.

For information, the shared-host run `5f11366f10ce` of `make measure-at130` on `ac06552` gives these numbers. It is not the quiet-host run that the two cases need. Answer (2026-12-28, DEC-60.2): David Tidey accepts this run as the evidence of AT-130.11 and AT-130.13, and of AT-130.1 again (DEC-55.6). No quiet-host run follows. The result file is `e2e/test-results/5f11366f10ce/at130-result.json` in the worktree of packet 141, and it is not kept.

| Kind | Samples | p50 (ms) | p95 (ms) | Maximum (ms) | Misses |
|---|---|---|---|---|---|
| move (project board) | 70 | 547.3 | 2,603.1 | 3,727.9 | 0 |
| reorder (project board) | 30 | 483.1 | 513.7 | 518.2 | 0 |
| edit (task page) | 100 | 334.8 | 395.8 | 4,917.5 | 0 |
| team-move (AT-130.11) | 70 | 534.7 | 3,238.8 | 4,344.9 | 0 |
| team-reorder (AT-130.11) | 30 | 468.3 | 489.7 | 493.4 | 0 |
| two-board-move (AT-130.13) | 100 | 572.8 | 781.5 | 4,690.9 | 0 |
| Whole sample (AT-130.1) | 400 | 511.4 | 781.5 | 4,917.5 | 0 |

- Completeness: 400 changes saved, 400 in the sample, none missing, no write refused. The 20 planned reconnect changes all saved inside their reconnect window.
- The runner reported no problem. The two-board delayed-response problem of packet 126 did not occur.
- Save time: p95 139.3 ms of 400 changes, pass.
- The workload: 3,692 requests in 580.1 seconds. The write response p95 was 65.9 ms. The longest outbox lock wait was 9.4 ms.
- So the sample holds team board changes and changes that affect two boards.

### 10.8 Cases of the first run that changed state or evidence

Dated note: 2026-12-28, packet 141. The table lists the 146 cases of the first run whose state or catalogue evidence changed on `ac06552`. The catalogue gives the full evidence cell. The five AT-31 manual cases keep their state and their session evidence, so the table does not list them. Packets 120 to 123, 126, 135, 136 and 137 closed the gaps (catalogue section 9.3).

- 91 cases change from Gap to Pass.
- 2 cases change from Gap to `E2E` evidence open.
- 50 cases change from Pass to `E2E` evidence open, because of the `E2E` run (section 10.7).
- AT-60.8 stays Pass. Packet 137 changed its catalogue cell. The cited test does not change.
- AT-130.11 and AT-130.13 stay Gap. Packet 136 changed their catalogue cells to cite the tool of packet 126.
- Answer (2026-12-28, DEC-60.1, DEC-60.2): every row of this table with the `E2E` evidence open is Pass (DEC-60.1). AT-130.11 and AT-130.13 are Pass (DEC-60.2). Section 10.7 gives the answers.

| Case | State on `c702e18` | State on `ac06552` | Cited tests on `ac06552` |
|---|---|---|---|
| AT-04.8 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-04.9 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-04.10 | Gap | Pass | `web/src/Board.test.tsx` "AT-04.10: the project board shows the cards of both teams" |
| AT-08.6 | Gap | Pass | `api/tests/test_comments_api.py::test_only_author_edits` |
| AT-09.4 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-09.5 | Gap | Pass | `api/tests/test_i3_gap_boards_api.py::test_at09_5_project_drop_shows_on_team_board_read` |
| AT-09.6 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-09.7 | Pass | `E2E` evidence open | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-09.8 | Gap | `E2E` evidence open | `e2e/tests/comments.spec.ts` "AT-09.8: a comment added from the team board shows on the task opened from the project board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-10.1 | Gap | Pass | `api/tests/test_i3_gap_boards_api.py::test_at10_1_old_team_board_does_not_show_task` |
| AT-10.2 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-10.4 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-10.6 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-10.8 | Pass | `E2E` evidence open | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-11.5 | Gap | Pass | `api/tests/test_i3_gap_boards_api.py::test_at11_5_project_list_counts_shared_task_once` |
| AT-29.11 | Gap | Pass | `web/src/TaskDiscussion.test.tsx` "AT-29.11: the screen shows the time of the hide to an administrator" |
| AT-95.13 | Gap | Pass | `api/tests/test_i3_gap_boards_api.py::test_at95_13_team_change_back_goes_to_bottom` |
| AT-95.17 | Pass | `E2E` evidence open | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-95.23 | Pass | `E2E` evidence open | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-95.26 | Pass | `E2E` evidence open | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-95.27 | Gap | Pass | `api/tests/test_i3_gap_boards_api.py::test_at95_27_move_to_goes_below_existing_team_cards` |
| AT-139.9 | Pass | `E2E` evidence open | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-139.16 | Pass | `E2E` evidence open | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-62.21 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-62.22 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-62.23 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-62.24 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at62_24_assignee_change_reaches_team_board`, `web/src/TeamBoardLiveGap.test.tsx` "AT-62.24: the team board card of B shows the assignees that A set, without a manual refresh" |
| AT-62.25 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at62_25_team_change_arrives_on_data_board`, `web/src/TeamBoardLiveGap.test.tsx` "AT-62.25: a card whose team A changes to Data shows on the Data team board of B, without a manual refresh" |
| AT-62.28 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-62.29 | Gap | Pass | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.29: the dragged team board card of B does not move when A moves it, until B drops it" |
| AT-62.30 | Gap | Pass | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.30: the dragged team board card of B does not move when A moves other cards, until B drops it" |
| AT-62.31 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at62_31_32_drop_after_live_move_conflicts`, `web/src/TeamBoardLiveGap.test.tsx` "AT-62.31, AT-62.32: a team board drop after a live move of the dragged card gets the CON-01 conflict and does not save" |
| AT-62.32 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at62_31_32_drop_after_live_move_conflicts`, `web/src/TeamBoardLiveGap.test.tsx` "AT-62.31, AT-62.32: a team board drop after a live move of the dragged card gets the CON-01 conflict and does not save" |
| AT-62.33 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at62_33_drop_after_live_moves_of_other_cards_saves`, `web/src/TeamBoardLiveGap.test.tsx` "AT-62.33: a team board drop after live moves of other cards saves" |
| AT-62.34 | Gap | Pass | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.34, AT-62.35: a task that no longer matches the team board filter leaves the board of B with a short notice" |
| AT-62.35 | Gap | Pass | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.34, AT-62.35: a task that no longer matches the team board filter leaves the board of B with a short notice" |
| AT-62.36 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-62.37 | Gap | Pass | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.37: when the connection of B drops, the team board indicator shows Reconnecting with the time of the last update received" |
| AT-64.14 | Pass | `E2E` evidence open | `e2e/tests/comment-notifications.spec.ts` "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-64.15 | Gap | `E2E` evidence open | `e2e/tests/comment-notifications.spec.ts` "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-130.11 | Gap | Gap | Gap. Partial: `tests/test_e2e_measure.py::test_packet_126_plan` passes. It checks the plan of the tool, not a sample. No quiet-host run of `make measure-at130` (`e2e/tests/measure/at130.spec.ts`) ran on `ac06552`. Answer (2026-12-28, DEC-60.2): Pass. The evidence is run `5f11366f10ce` on `ac06552` (section 10.7) |
| AT-130.13 | Gap | Gap | Gap. Partial: `tests/test_e2e_measure.py::test_packet_126_missing_two_board_change_fails` passes. It checks the check of the tool, not a sample. No quiet-host run of `make measure-at130` (`e2e/tests/measure/at130.spec.ts`) ran on `ac06552`. Answer (2026-12-28, DEC-60.2): Pass. The evidence is run `5f11366f10ce` on `ac06552` (section 10.7) |
| AT-54.2 | Pass | `E2E` evidence open | `web/src/AdminFields.test.tsx` "AT-54: Create sends a text field with the CSRF token and no key, then reloads the list", `e2e/tests/field-admin.spec.ts` "AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-54.5 | Pass | `E2E` evidence open | `web/src/ProjectFields.test.tsx` "AT-54: the owner creates a project field. The body names the project and has no Show on cards", `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-55.10 | Pass | `E2E` evidence open | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match", `web/src/TaskFields.test.tsx` "AT-122: the person editor picks a person and writes the ID with If-Match", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-55.23 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at55_23_number_below_lower_limit_refused` |
| AT-55.35 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at55_35_html_text_stored_unchanged` |
| AT-56.2 | Pass | `E2E` evidence open | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-56.3 | Pass | `E2E` evidence open | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-56.7 | Pass | `E2E` evidence open | `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read`, `web/src/BoardCardFields.test.tsx` "AT-56: a project board card shows its card field values", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-57.10 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at57_10_restore_shows_same_value_on_task` |
| AT-57.12 | Pass | `E2E` evidence open | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited`, `web/src/AdminFields.test.tsx` "AT-57: Restore sends the restore of the retired field", `e2e/tests/field-admin.spec.ts` "AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-58.7 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at58_7_option_rename_shows_new_label_everywhere` |
| AT-58.8 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at58_8_option_rename_keeps_stored_values` |
| AT-58.12 | Gap | Pass | `api/tests/test_i3_gap_field_job.py::test_at58_12_late_worker_after_purge_applies_mapping` |
| AT-58.13 | Gap | Pass | `api/tests/test_i3_gap_field_job.py::test_at58_13_failed_job_after_some_tasks_keeps_old_values` |
| AT-58.14 | Gap | Pass | `api/tests/test_i3_gap_field_job.py::test_at58_14_read_during_open_job_is_all_old_or_all_new` |
| AT-59.5 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at59_5_retired_project_fields_do_not_count` |
| AT-59.7 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at59_7_project_restore_at_limit_refused` |
| AT-60.4 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at60_4_long_text_edit_holds_no_old_text` |
| AT-60.8 | Pass | Pass | `api/tests/test_field_change_activity.py::test_job_entries_removal_to_empty` |
| AT-60.16 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` |
| AT-60.17 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` |
| AT-60.18 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at60_16_17_18_owner_project_field_changes_audited` |
| AT-60.20 | Gap | Pass | `api/tests/test_i3_gap_field_job.py::test_at60_20_type_conversion_audited` |
| AT-61.4 | Pass | `E2E` evidence open | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-61.7 | Gap | Pass | `web/src/BoardFieldFilters.test.tsx` "AT-61.7: the filter bar has no control for the URL field" |
| AT-61.12 | Pass | `E2E` evidence open | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-61.19 | Pass | `E2E` evidence open | `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-61.22 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at61_22_promoted_field_shows_value_in_detail` |
| AT-97.18 | Pass | `E2E` evidence open | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-97.33 | Pass | `E2E` evidence open | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-97.36 | Gap | Pass | `web/src/BoardDrop.test.tsx` "AT-97.36: a custom field sort turns drag-to-reorder in a column off" |
| AT-97.38 | Pass | `E2E` evidence open | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-97.41 | Gap | Pass | `web/src/MyTasks.test.tsx` "AT-97.41: My tasks offers no sort by a custom field" |
| AT-97.42 | Gap | Pass | `web/src/Search.test.tsx` "AT-97.42: the search page offers no sort by a custom field" |
| AT-99.15 | Gap | Pass | `api/tests/test_i3_gap_due_dates.py::test_at99_15_at99_16_passed_due_dates_create_no_reminder` |
| AT-99.16 | Gap | Pass | `api/tests/test_i3_gap_due_dates.py::test_at99_15_at99_16_passed_due_dates_create_no_reminder` |
| AT-99.17 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at99_17_priority_change_notifies_nobody` |
| AT-99.18 | Gap | Pass | `api/tests/test_i3_gap_field_values.py::test_at99_18_labels_change_notifies_nobody` |
| AT-99.19 | Gap | Pass | `api/tests/test_i3_gap_due_dates.py::test_at99_19_values_only_as_custom_fields` |
| AT-122.15 | Gap | Pass | `web/src/TaskFields.test.tsx` "AT-122.15: the person picker on the task page shows no email address" |
| AT-122.19 | Pass | `E2E` evidence open | `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-123.2 | Gap | Pass | `web/src/TaskProjectLink.test.tsx` "AT-123.2: the move confirmation states that the move removes the values of the named P1 fields" |
| AT-16.15 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-38.14 | Gap | Pass | `api/tests/test_i3_gap_comments_api.py::test_at38_14_viewer_comment_edit_denied` |
| AT-38.15 | Gap | Pass | `api/tests/test_i3_gap_comments_api.py::test_at38_15_viewer_hide_and_unhide_denied` |
| AT-41.17 | Gap | Pass | `api/tests/test_i3_gap_comments_api.py::test_at41_17_viewer_preview_page_is_missing_task` |
| AT-41.18 | Pass | `E2E` evidence open | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-71.6 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at71_6_non_owner_restore_denied` |
| AT-71.8 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at71_8_10_former_owner_restore_denied` |
| AT-71.10 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at71_8_10_former_owner_restore_denied` |
| AT-72.5 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at72_5_field_list_hides_private_budget` |
| AT-72.9 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at72_9_team_column_page_same_as_unknown_key` |
| AT-72.10 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at72_10_search_same_as_unknown_key` |
| AT-72.11 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at72_11_search_shows_no_label_or_option` |
| AT-73.1 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at73_1_2_non_member_sets_values` |
| AT-73.2 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at73_1_2_non_member_sets_values` |
| AT-73.4 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at73_4_viewer_project_value_edit_denied` |
| AT-73.6 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at73_6_restricted_task_with_values_is_missing` |
| AT-75.4 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at75_4_other_project_key_keeps_title` |
| AT-79.1 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` |
| AT-79.2 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` |
| AT-79.3 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at79_1_3_non_member_gets_missing_task` |
| AT-79.4 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values` |
| AT-79.5 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values` |
| AT-79.6 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values` |
| AT-79.7 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at79_4_7_member_and_administrator_values` |
| AT-82.1 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at82_1_2_task_read_after_move` |
| AT-82.2 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at82_1_2_task_read_after_move` |
| AT-82.3 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at82_3_4_activity_after_move` |
| AT-82.4 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at82_3_4_activity_after_move` |
| AT-82.5 | Gap | Pass | `web/src/TaskFields.test.tsx` "AT-82.5: a task page opened after the move shows no value or label of a field of A" |
| AT-82.7 | Gap | Pass | `api/tests/test_i3_gap_fields_api.py::test_at82_7_audit_denied_after_move` |
| AT-84.4 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at84_4_restricted_move_gives_w_nothing` |
| AT-84.5 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-84.7 | Pass | `E2E` evidence open | `e2e/tests/comment-notifications.spec.ts` "a comment on a restricted task reaches only granted board watchers (AT-84 comment case)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-84.8 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at84_8_reconnect_refetch_keeps_w_counts` |
| AT-84.9 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` |
| AT-84.10 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` |
| AT-84.11 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` |
| AT-84.13 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` |
| AT-84.14 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at84_14_comment_invalidation_refetch_and_task_page`, `web/src/TeamBoardLiveGap.test.tsx` "AT-84.14: a comments frame on the team board reloads the column once, and the card shows no comment count" |
| AT-84.15 | Pass | `E2E` evidence open | `api/tests/test_live_team_board.py::test_at84_create_edit_move`, `api/tests/test_live_board_comments.py::test_at84_comment_team_board`, `e2e/tests/comment-notifications.spec.ts` "a comment on a restricted task reaches only granted board watchers (AT-84 comment case)". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-86.5 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at86_5_operational_task_departure` |
| AT-87.4 | Pass | `E2E` evidence open | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-100.5 | Gap | Pass | `api/tests/test_live_i3_gap_team_board.py::test_at100_5_team_board_refetches_match` |
| AT-101.5 | Pass | `E2E` evidence open | `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-101.6 | Pass | `E2E` evidence open | `web/src/TeamBoardLive.test.tsx` "AT-101: task.left_board of an unloaded card reloads the column with a next page", `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-101.7 | Pass | `E2E` evidence open | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-101.10 | Pass | `E2E` evidence open | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-101.11 | Pass | `E2E` evidence open | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-101.12 | Pass | `E2E` evidence open | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-104.4 | Gap | Pass | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_4_7_rank_repair_by_hidden_write` |
| AT-104.6 | Gap | Pass | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_6_hidden_insert_and_bottom_move_leave_r1_order` |
| AT-104.7 | Gap | Pass | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_4_7_rank_repair_by_hidden_write` |
| AT-104.9 | Gap | Pass | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_9_no_answer_contains_a_rank` |
| AT-106.21 | Gap | Pass | `api/tests/test_i3_gap_bulk_api.py::test_at106_21_22_owner_transfer_first_rejects_bulk` |
| AT-106.22 | Gap | Pass | `api/tests/test_i3_gap_bulk_api.py::test_at106_21_22_owner_transfer_first_rejects_bulk` |
| AT-106.23 | Gap | Pass | `api/tests/test_i3_gap_bulk_api.py::test_at106_23_24_bulk_first_stays_then_denied` |
| AT-106.24 | Gap | Pass | `api/tests/test_i3_gap_bulk_api.py::test_at106_23_24_bulk_first_stays_then_denied` |
| AT-107.15 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-107.16 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-107.17 | Gap | Pass | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17: a direct read finds no R card or value in the views, the stored query data or the browser storage and caches of either tab", `web/src/TeamBoardLiveGapTabs.test.tsx` "Both tabs handle the control" |
| AT-107.18 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-107.19 | Pass | `E2E` evidence open | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |

### 10.9 New cases of catalogue section 8

Dated note: 2026-12-28, packet 141. Packets 127, 130, 133 and 136 added these 123 cases. Every cited test passed in the local runs. 114 cases are Pass. 9 cases cite a Playwright test, so their `E2E` evidence is open (section 10.7).

Answer (2026-12-28, DEC-60.1): the 9 cases with the `E2E` evidence open are Pass. Section 10.7 gives the answer.

| Case | State on `ac06552` | Cited tests on `ac06552` |
|---|---|---|
| AT-140.1 | Pass | `api/tests/test_task_notifications.py::test_nt01_status_notifies_assignees_not_actor` |
| AT-140.2 | Pass | `api/tests/test_i3_gap_section8_api.py::test_at140_2_removed_assignee_gets_no_status_notification` |
| AT-140.3 | Pass | `api/tests/test_task_notifications.py::test_assignee_without_access_not_notified` |
| AT-140.4 | Pass | `api/tests/test_task_notifications.py::test_operational_member_left_not_notified` |
| AT-140.5 | Pass | `api/tests/test_task_notifications.py::test_ineligible_assignee_not_notified` |
| AT-140.6 | Pass | `web/src/Inbox.test.tsx` "labels the status and comment kinds (NT-01, AT-64)" |
| AT-140.7 | Pass | `api/tests/test_task_notifications.py::test_nt01_status_notifies_assignees_not_actor` |
| AT-140.8 | Pass | `api/tests/test_task_notifications.py::test_nt01_status_notifies_assignees_not_actor` |
| AT-141.1 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_1_replacement_stores_y_in_place_of_x` |
| AT-141.2 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_2_4_replacement_keeps_third_assignee` |
| AT-141.3 | `E2E` evidence open | `e2e/tests/bulk-selection.spec.ts` "BK-01, BK-02, DEC-52.6, ON-03: select mode on the project board removes a person". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-141.4 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_2_4_replacement_keeps_third_assignee` |
| AT-141.5 | Pass | `api/tests/test_bulk_api.py::test_team_change_of_three_tasks` |
| AT-141.6 | Pass | `api/tests/test_bulk_api.py::test_bk02_denied_closed_project` |
| AT-141.7 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_7_9_10_closed_project_team_change_refused` |
| AT-141.8 | Pass | `api/tests/test_retire_closed_projects.py::test_open_tasks_still_block` |
| AT-141.9 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_7_9_10_closed_project_team_change_refused` |
| AT-141.10 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_7_9_10_closed_project_team_change_refused` |
| AT-141.11 | Pass | `api/tests/test_bulk_api.py::test_bk02_denied_items` |
| AT-141.12 | Pass | `api/tests/test_bulk_api.py::test_bk01_hundred_ids` |
| AT-141.13 | Pass | `api/tests/test_bulk_api.py::test_bk01_body_refused` |
| AT-141.14 | Pass | `api/tests/test_bulk_api.py::test_bk01_body_refused` |
| AT-141.15 | Pass | `web/src/BoardSelect.test.tsx` "bk01 the selection holds at most 100 cards, and leaving select mode clears it" |
| AT-141.16 | Pass | `api/tests/test_bulk_api.py::test_preview_team_change_changes_nothing` |
| AT-141.17 | Pass | `api/tests/test_bulk_api.py::test_preview_team_change_changes_nothing` |
| AT-141.18 | Pass | `api/tests/test_bulk_api.py::test_preview_team_change_changes_nothing` |
| AT-141.19 | Pass | `api/tests/test_bulk_api.py::test_preview_replacement_shows_assignees` |
| AT-141.20 | Pass | `web/src/BoardSelect.test.tsx` "bk02 preview then confirm sends the selected IDs and the preview revisions" |
| AT-141.21 | Pass | `web/src/BoardSelect.test.tsx` "bk02 preview then confirm sends the selected IDs and the preview revisions" |
| AT-141.22 | Pass | `web/src/BoardSelect.test.tsx` "bk02 cancel closes the dialog and sends no write" |
| AT-141.23 | Pass | `web/src/BoardSelect.test.tsx` "AT-141.23: the confirmation dialog shows the action" |
| AT-141.24 | Pass | `api/tests/test_bulk_api.py::test_bk02_last_of_hundred_hidden` |
| AT-141.25 | Pass | `api/tests/test_bulk_api.py::test_bk02_denied_items` |
| AT-141.26 | Pass | `api/tests/test_bulk_api.py::test_destination_team_refused` |
| AT-141.27 | Pass | `api/tests/test_bulk_api.py::test_replacement_ineligible_person` |
| AT-141.28 | Pass | `api/tests/test_bulk_api.py::test_bk02_denied_items` |
| AT-141.29 | Pass | `api/tests/test_bulk_api.py::test_bk02_stale_after_preview` |
| AT-141.30 | Pass | `api/tests/test_bulk_api.py::test_bk02_stale_after_preview` |
| AT-141.31 | Pass | `api/tests/test_bulk_api.py::test_bk02_denied_items` |
| AT-141.32 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_32_refused_replacement_keeps_x` |
| AT-141.33 | Pass | `api/tests/test_bulk_api.py::test_bk02_partial_failure_changes_nothing` |
| AT-141.34 | Pass | `api/tests/test_bulk_api.py::test_bk02_partial_failure_changes_nothing` |
| AT-141.35 | Pass | `api/tests/test_bulk_api.py::test_bk02_last_of_hundred_hidden` |
| AT-141.36 | Pass | `web/src/BoardSelect.test.tsx` "bk02 a rejected preview counts a not_found item and never names it" |
| AT-141.37 | Pass | `api/tests/test_bulk_api.py::test_team_change_of_three_tasks` |
| AT-141.38 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_38_one_activity_event_for_each_replaced_task` |
| AT-141.39 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_39_40_reader_changes_team` |
| AT-141.40 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_39_40_reader_changes_team` |
| AT-141.41 | Pass | `api/tests/test_bulk_live.py::test_departures_only_for_readable_tasks` |
| AT-141.42 | Pass | `api/tests/test_bulk_api.py::test_retirement_checklist` |
| AT-141.43 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_43_member_of_both_teams_changes_operational_team` |
| AT-141.44 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_44_45_operational_replacement_refused` |
| AT-141.45 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_44_45_operational_replacement_refused` |
| AT-141.46 | Pass | `api/tests/test_bulk_api.py::test_viewer_forbidden` |
| AT-141.47 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_47_hidden_and_missing_task_same_write_answer` |
| AT-141.48 | Pass | `api/tests/test_bulk_api.py::test_bk02_replacement_hidden` |
| AT-141.49 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_49_unchanged_team_writes_no_activity` |
| AT-141.50 | Pass | `api/tests/test_i3_gap_section8_bulk.py::test_at141_50_task_without_x_gets_no_activity` |
| AT-141.51 | Pass | `api/tests/test_bulk_api.py::test_bk02_last_of_hundred_hidden` |
| AT-141.52 | Pass | `api/tests/test_bulk_api.py::test_bk02_replacement_hidden` |
| AT-142.1 | Pass | `api/tests/test_bulk_api.py::test_retirement_checklist` |
| AT-142.2 | Pass | `api/tests/test_retire_closed_projects.py::test_open_tasks_still_block` |
| AT-142.3 | Pass | `api/tests/test_bulk_api.py::test_outstanding_tasks_project_item` |
| AT-142.4 | Pass | `api/tests/test_i3_gap_section8_api.py::test_at142_4_outstanding_lists_planned_project_tasks` |
| AT-142.5 | Pass | `api/tests/test_bulk_api.py::test_outstanding_tasks_project_item` |
| AT-142.6 | Pass | `api/tests/test_bulk_api.py::test_outstanding_tasks_paged` |
| AT-142.7 | Pass | `api/tests/test_retire_closed_projects.py::test_done_and_archived_with_closed` |
| AT-142.8 | Pass | `api/tests/test_bulk_api.py::test_retirement_checklist` |
| AT-142.9 | Pass | `api/tests/test_i3_gap_section8_api.py::test_at142_9_retire_after_listed_tasks_done` |
| AT-142.10 | Pass | `api/tests/test_retire_closed_projects.py::test_open_tasks_still_block` |
| AT-142.11 | `E2E` evidence open | `web/src/AdminRetireTeam.test.tsx` "dec41.1 the checklist moves the selected tasks to another team, repeats, then retires", `e2e/tests/bulk-selection.spec.ts` "DEC-41.1, BK-02: the retirement checklist moves the outstanding tasks and retires the team". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-142.12 | Pass | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` |
| AT-142.13 | Pass | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` |
| AT-142.14 | Pass | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` |
| AT-142.15 | Pass | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` |
| AT-142.16 | Pass | `api/tests/test_retire_closed_projects.py::test_reopened_project_after_retirement` |
| AT-142.17 | Pass | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` |
| AT-142.18 | Pass | `api/tests/test_i3_gap_section8_api.py::test_at142_18_retire_with_open_task_of_other_team_only` |
| AT-143.1 | Pass | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` |
| AT-143.2 | Pass | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` |
| AT-143.3 | Pass | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` |
| AT-143.4 | Pass | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` |
| AT-143.5 | Pass | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_operational_needs_membership` |
| AT-143.6 | Pass | `web/src/BoardSelect.test.tsx` "on03 the card shows the handover flag" |
| AT-143.7 | Pass | `api/tests/test_needs_active_assignee.py::test_on02_filter_needs_active_on_project_board` |
| AT-143.8 | Pass | `api/tests/test_needs_active_assignee.py::test_on02_filter_needs_active_on_team_board` |
| AT-143.9 | Pass | `web/src/BoardSelect.test.tsx` "on02 the filter value goes to the API and to the address" |
| AT-143.10 | Pass | `api/tests/test_inactive_owner_projects.py::test_on02_list_names_suspended_and_viewer_owners` |
| AT-143.11 | Pass | `api/tests/test_inactive_owner_projects.py::test_on02_list_excludes_enabled_contributor_owners` |
| AT-143.12 | Pass | `web/src/AdminRetireTeam.test.tsx` "on02 the users page lists the projects with an inactive owner, read-only" |
| AT-143.13 | Pass | `web/src/AdminRetireTeam.test.tsx` "AT-143.13: the inactive-owner list offers no control that changes a project or its owner" |
| AT-143.14 | Pass | `web/src/BoardSelect.test.tsx` "on03 the card shows the handover flag" |
| AT-143.15 | Pass | `api/tests/test_needs_active_assignee.py::test_on02_filter_needs_active_on_team_board` |
| AT-143.16 | Pass | `api/tests/test_inactive_owner_projects.py::test_on02_list_for_administrators_only` |
| AT-143.17 | Pass | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` |
| AT-143.18 | Pass | `api/tests/test_inactive_owner_projects.py::test_on02_list_names_suspended_and_viewer_owners` |
| AT-143.19 | Pass | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_follows_project_access` |
| AT-144.1 | Pass | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor" |
| AT-144.2 | `E2E` evidence open | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor", `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-144.3 | Pass | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor" |
| AT-144.4 | `E2E` evidence open | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor", `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-144.5 | Pass | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" |
| AT-144.6 | Pass | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" |
| AT-144.7 | `E2E` evidence open | `web/src/BoardPosition.test.tsx` "KX-07 usable position: %s opens the board at the top", `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-144.8 | Pass | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" |
| AT-144.9 | Pass | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" |
| AT-144.10 | `E2E` evidence open | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state", `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-144.11 | `E2E` evidence open | `web/src/BoardPosition.test.tsx` "KX-07 usable position: %s opens the board at the top", `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-144.12 | Pass | `web/src/BoardPosition.test.tsx` "KX-07 usable position: an anchor that left the board gives the stored offset" |
| AT-144.13 | Pass | `web/src/BoardPosition.test.tsx` "AT-144.13: an anchor that left the team board gives the stored offset" |
| AT-145.1 | Pass | `web/src/MoreFields.test.tsx` "AT-56: the opened section offers both tiers and sends only the filled values" |
| AT-145.2 | `E2E` evidence open | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-145.3 | Pass | `api/tests/test_field_values_api.py::test_at56_create_with_kx06_inputs_only` |
| AT-145.4 | `E2E` evidence open | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field". All passed in the local runs. `E2E` run 52363998527 failed, and the failed test is not known |
| AT-145.5 | Pass | `api/tests/test_task_create_api.py::test_validation` |
| AT-145.6 | Pass | `api/tests/test_task_create_api.py::test_team_required` |
| AT-145.7 | Pass | `web/src/TeamBoardCreate.test.tsx` "KX-06: Create without a Project or Operational choice shows the error and sends nothing" |
| AT-145.8 | Pass | `web/src/MoreFields.test.tsx` "AT-145.8: More fields shows only the task fields that the creator can write", `web/src/MoreFields.test.tsx` "can write" |
| AT-145.9 | Pass | `web/src/MoreFields.test.tsx` "AT-56: on a team board the project fields follow the project choice" |
| AT-145.10 | Pass | `web/src/MoreFields.test.tsx` "AT-56: on a team board the project fields follow the project choice" |
| AT-145.11 | Pass | `api/tests/test_task_create_api.py::test_validation` |
| AT-145.12 | Pass | `api/tests/test_task_create_api.py::test_team_required` |
| AT-145.13 | Pass | `web/src/TeamBoardCreate.test.tsx` "KX-06: Create without a Project or Operational choice shows the error and sends nothing" |
