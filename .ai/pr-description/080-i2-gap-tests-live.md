## Summary
- Packet 080 is part B of the test-only packet of DEC-50.7 and DEC-50.21 row 2. It adds tests for the live, session and browser Gap cases of the Increment 2 run record. Part A (packet 078) holds the API and access cases.
- Spec: `docs/specs/080-i2-gap-tests-live.md`. Test plan: `docs/test-plans/080-i2-gap-tests-live.md`.
- Result for the 52 cases:
  - Pass: 47 cases.
  - Expected fail: AT-136.2, AT-136.20 and AT-136.24. AT-136.3 passes for the task detail and is an expected fail for the board. The board shows no visible pending indicator.
  - No test: AT-136.11. It is a deferral candidate.
- The packet changes no application code, migration, dependency or requirement.

## Changes
- `api/tests/test_live_i2_gap_access.py` (new): the AT-88 closures on the restricted board, AT-88.5, AT-90.5 and two connections for AT-107.1, AT-107.6 and AT-107.8.
- `api/tests/test_live_i2_gap_deadlines.py` (new): AT-66.2 and AT-89.2, AT-89.6 and AT-89.8 with event frames that flow until the deadline or the suspension.
- `api/tests/test_live_i2_gap_handoff.py` (new): AT-100.2 with `detail_revision`, and the AT-102 points with a clock that starts at the commit of the removal.
- `web/src/LiveGap.test.tsx` (new): the live board and task page cases of AT-62, AT-65 and AT-90.
- `web/src/LiveGapTabs.test.tsx` (new): the two-tab cases of AT-107, AT-108.12 and AT-108.34.
- `web/src/PendingFeedback.test.tsx` (new): the AT-136 pending and saved feedback cases.
- `e2e/tests/at108-account-switch-gap.spec.ts` (new): AT-108.5, AT-108.6, AT-108.22 and AT-108.23.
- `tests/test_e2e_at108.py`: registers the new Playwright file in `CASES` and `LIVE_CASES`. An account switch has no signed-out phase, so the file gets the same `sessionEndPhases` exemption as `at108-account-switch.spec.ts`.
- Spec, test plan, this PR draft, `docs/changelog/unreleased/080-i2-gap-tests-live.md` and `log/080-i2-gap-tests-live.md`.
- Review round 2 (Claude review of `9fa50f8`, a new commit on top):
  - AT-107.2: tab one opens the filters, so the stored query data of R include the people list. The test no longer claims a purge of browser storage. The app stores no R value there, so the test records every storage write and cache opening of the run.
  - AT-107.3: the reloads after the purge answer with the board again. A drop of the old drag on the real In Progress column sends no move. A new drag with the same drop sends the move, as the control.
  - AT-102.4: an Intranet subscription and an Intranet event during the stop. After the restart, only the Intranet event arrives.
  - Generalising check: every negative assertion in the seven new files now has a positive control in the same test. The test plan lists each control.
  - AT-65.9: the move route of the store now updates the task too. The hand-written state change after the requests is gone.

## Tests

| Case | Test (file::test) | Result |
|---|---|---|
| AT-62.2 | `web/src/LiveGap.test.tsx`::"AT-62.2: a task that A creates shows as a new card on the board of B without a manual refresh" | Pass |
| AT-62.4 | `web/src/LiveGap.test.tsx`::"AT-62.4: the card of B shows the assignees that A set, without a manual refresh" | Pass |
| AT-62.10 | `web/src/LiveGap.test.tsx`::"AT-62.10, AT-62.17: a drop after a live move of the dragged card gets the CON-01 conflict and does not save" | Pass |
| AT-62.13 | `web/src/LiveGap.test.tsx`::"AT-62.13: after a drop the indicator shows Reconnecting with the time of the last update received" | Pass |
| AT-62.17 | `web/src/LiveGap.test.tsx`::"AT-62.10, AT-62.17: a drop after a live move of the dragged card gets the CON-01 conflict and does not save" | Pass |
| AT-62.18 | `web/src/LiveGap.test.tsx`::"AT-62.18: the card of B shows the responsible team that A set, without a manual refresh" | Pass |
| AT-65.6 | `web/src/LiveGap.test.tsx`::"AT-65.6: a board that two users have open shows no presence indicator" | Pass |
| AT-65.9 | `web/src/LiveGap.test.tsx`::"AT-65.9: after a real reconnect, the board and the task page of B both match the state that A saved" | Pass |
| AT-66.2 | `api/tests/test_live_i2_gap_deadlines.py::test_at66_2_received_event_frames_do_not_change_the_idle_clock` | Pass |
| AT-88.2 | `api/tests/test_live_i2_gap_access.py::test_at88_2_at88_8_downgrade_closes_restricted_board` | Pass |
| AT-88.3 | `api/tests/test_live_i2_gap_access.py::test_at88_3_at88_9_suspension_closes_connection_on_restricted_board` | Pass |
| AT-88.4 | `api/tests/test_live_i2_gap_access.py::test_at88_4_membership_removal_closes_within_5s_of_commit` | Pass |
| AT-88.5 | `api/tests/test_live_i2_gap_access.py::test_at88_5_frame_checked_under_old_authority_not_handed_over` | Pass |
| AT-88.8 | `api/tests/test_live_i2_gap_access.py::test_at88_2_at88_8_downgrade_closes_restricted_board` | Pass |
| AT-88.9 | `api/tests/test_live_i2_gap_access.py::test_at88_3_at88_9_suspension_closes_connection_on_restricted_board` | Pass |
| AT-89.2 | `api/tests/test_live_i2_gap_deadlines.py::test_at89_2_idle_deadline_closes_while_event_frames_flow` | Pass |
| AT-89.6 | `api/tests/test_live_i2_gap_deadlines.py::test_at89_6_absolute_deadline_closes_while_event_frames_flow` | Pass |
| AT-89.8 | `api/tests/test_live_i2_gap_deadlines.py::test_at89_8_suspension_closes_while_event_frames_flow` | Pass |
| AT-90.3 | `web/src/LiveGap.test.tsx`::"AT-90.3, AT-90.4: a reconnect after access loss refetches the board and the task page, and no project data shows" | Pass |
| AT-90.4 | `web/src/LiveGap.test.tsx`::"AT-90.3, AT-90.4: a reconnect after access loss refetches the board and the task page, and no project data shows" | Pass |
| AT-90.5 | `api/tests/test_live_i2_gap_access.py::test_at90_5_lost_board_answer_is_the_not_found_answer` | Pass |
| AT-100.2 | `api/tests/test_live_i2_gap_handoff.py::test_at100_2_refetches_match_with_detail_revision` | Pass |
| AT-102.1 | `api/tests/test_live_i2_gap_handoff.py::test_at102_1_at102_8_revocation_after_first_check` | Pass |
| AT-102.4 | `api/tests/test_live_i2_gap_handoff.py::test_at102_4_at102_10_event_during_stopped_fan_out` | Pass |
| AT-102.7 | `api/tests/test_live_i2_gap_handoff.py::test_at102_7_stalled_examination_closes_within_5s_of_commit` | Pass |
| AT-102.8 | `api/tests/test_live_i2_gap_handoff.py::test_at102_1_at102_8_revocation_after_first_check` | Pass |
| AT-102.9 | `api/tests/test_live_i2_gap_handoff.py::test_at102_9_queued_events_close_within_5s_of_commit` | Pass |
| AT-102.10 | `api/tests/test_live_i2_gap_handoff.py::test_at102_4_at102_10_event_during_stopped_fan_out` | Pass |
| AT-102.11 | `api/tests/test_live_i2_gap_handoff.py::test_at102_11_queued_frames_get_no_grace_from_old_revision` | Pass |
| AT-107.1 | `api/tests/test_live_i2_gap_access.py::test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control` | Pass |
| AT-107.2 | `web/src/LiveGapTabs.test.tsx`::"AT-107.2: both tabs remove every R card and value from the views and the stored query data, and the browser storage gets no R value" | Pass |
| AT-107.3 | `web/src/LiveGapTabs.test.tsx`::"AT-107.3: the purge control cancels the drag on the R task" | Pass |
| AT-107.4 | `web/src/LiveGapTabs.test.tsx`::"AT-107.4: the editor on another R task shows no R data after the purge control" | Pass |
| AT-107.6 | `api/tests/test_live_i2_gap_access.py::test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control` | Pass |
| AT-107.8 | `api/tests/test_live_i2_gap_access.py::test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control` | Pass |
| AT-107.9 | `web/src/LiveGapTabs.test.tsx`::"AT-107.9: both tabs refetch their open views after the purge control" | Pass |
| AT-108.5 | `e2e/tests/at108-account-switch-gap.spec.ts`::"an account switch with a silent live channel keeps every address ID-only and every answer no-store (AT-108.5, AT-108.6)" | Pass |
| AT-108.6 | `e2e/tests/at108-account-switch-gap.spec.ts`::"an account switch with a silent live channel keeps every address ID-only and every answer no-store (AT-108.5, AT-108.6)" | Pass |
| AT-108.12 | `web/src/LiveGapTabs.test.tsx`::"AT-108.12: after a sign-out in one of two live tabs, no queued refetch runs in either tab" | Pass |
| AT-108.22 | `e2e/tests/at108-account-switch-gap.spec.ts`::"account switch: no frame of a background tab shows the filter or the cached page of A (AT-108.22, AT-108.23)" | Pass |
| AT-108.23 | `e2e/tests/at108-account-switch-gap.spec.ts`::"account switch: no frame of a background tab shows the filter or the cached page of A (AT-108.22, AT-108.23)" | Pass |
| AT-108.34 | `web/src/LiveGapTabs.test.tsx`::"AT-108.34: a resumed tab that finds no session leaves the browser storage empty" | Pass |
| AT-136.2 | `web/src/PendingFeedback.test.tsx`::"%s: a visible pending indicator shows on the board while %s waits" [AT-136.2, Move to] | Expected fail |
| AT-136.3 | `web/src/PendingFeedback.test.tsx`::"AT-136.28, AT-136.3: a task-detail Save answered with %i replaces Saving. with the failure" (task detail) and "AT-136.3: a failed Move to replaces the pending indicator with the failure state" (board) | Pass (task detail), expected fail (board) |
| AT-136.11 | None | Not written, deferral candidate |
| AT-136.13 | `web/src/PendingFeedback.test.tsx`::"AT-136.13: the task-detail form shows Saved. only after the server answers" | Pass |
| AT-136.16 | `web/src/PendingFeedback.test.tsx`::"%s: the saved message of %s shows only after the server answers" [AT-136.16, Move to] | Pass |
| AT-136.20 | `web/src/PendingFeedback.test.tsx`::"%s: a visible pending indicator shows on the board while %s waits" [AT-136.20, a drag drop] | Expected fail |
| AT-136.21 | `web/src/PendingFeedback.test.tsx`::"%s: the saved message of %s shows only after the server answers" [AT-136.21, a drag drop] | Pass |
| AT-136.24 | `web/src/PendingFeedback.test.tsx`::"%s: a visible pending indicator shows on the board while %s waits" [AT-136.24, a reorder] | Expected fail |
| AT-136.25 | `web/src/PendingFeedback.test.tsx`::"%s: the saved message of %s shows only after the server answers" [AT-136.25, a reorder] | Pass |
| AT-136.28 | `web/src/PendingFeedback.test.tsx`::"AT-136.28, AT-136.3: a task-detail Save answered with %i replaces Saving. with the failure" [403, 409] | Pass |

## Items for the approver
- Built behaviour that differs from the case (AT-136.2, AT-136.20, AT-136.24 and the board part of AT-136.3):
  - KX-07 (C, DEC-03) asks that every write action shows a pending state.
  - While Move to, a drop or a reorder waits, the board only disables its controls (`web/src/BoardColumn.tsx:167`, `web/src/ReorderControls.tsx:45`, `web/src/Board.tsx:305`).
  - The status region at `web/src/Board.tsx:334` stays empty until the answer. No board element sets `aria-busy` or a progress role.
  - The run record says that disabled controls alone do not prove the case. So the four tests are marked `test.fails`. Each one has a passing twin with the same setup.
  - With the mark removed, each test failed only at the pending-indicator assertion.
  - David passed M5 (AT-136.1) on 2026-12-18 (DEC-50.8). Options: A, a code packet adds a visible pending indicator, and the four marks go. B, a DEC states that the disabled controls are the pending state of KX-07, and the four tests change to match. We recommend A, because KX-07 asks that the pending feedback looks different from a saved confirmation.
- Deferral candidate (AT-136.11):
  - UX-01 (P) gives a 100 ms target for pending feedback on the supported browsers and devices. It names a drag, Move to, a reorder and a task-detail Save.
  - Three of the four actions show no pending feedback, so nothing can be timed. The case setup is MANUAL, and no Increment 2 measurement method is recorded.
  - A measurement of the task-detail Save alone proves a part, and DEC-50.7 does not select option C.
  - Proposed: a DEC defers AT-136.11 with the four DEC-37.2 fields, until the board pending indicator exists. Then a Playwright measurement times each of the four actions from the input to the first frame with the feedback.
- Readings to confirm:
  - AT-108.22: the test reads the case in two parts. No content of the Cache Storage entry of A shows in a frame of a background tab. The entry is gone before the tab shows B. Packet 071 records the stricter reading (no entry at the first frame) as an expected failure. Packet 073 changes that test.
  - AT-65.9, AT-90.3 and AT-107: the web tests use the live client of the app with its own reconnect backoff, on a fake socket. One in-memory store answers every request, and the writes of A go through the same routes. The API tests prove the server side.
  - AT-65.9: the store is test code, not the API. Round 1 changed the stored task by hand after the two requests of A. Round 2 moved that change into the move route of the store, and the test asserts both answers and the stored state before the reconnect.
  - AT-107.2: the app writes no R value to browser storage. Its only entry is the column choice, with IDs only (DEC-29.5). So the test proves that no R value is written during the run. It does not prove a purge of such an entry, because none exists.
  - AT-107.3: after the purge the columns are gone, so the test answers the reloads with the board again to get a real drop target. That answer stands for a later read, not for the lost access.
  - AT-108.12: the two tabs are two module copies in one jsdom window. They share the storage and the session channel.
  - AT-108.34: the application opens no IndexedDB database. The test checks that no database exists after the purge.
  - AT-88.2 to AT-88.9: the clock starts before the revocation request, which is earlier than the commit. The AT-102 tests record the time in the SQLAlchemy `commit` event.
  - AT-100.2: between the runs, the test restores the title and both revision counters of the shown task with SQL. So both runs start from the same state.

## Not in this PR (Follow-ups)
- A docs packet records the new results in the run record. The catalogue stays unchanged (DEC-50.13).
- The board pending indicator, or the DEC of option B above.
- Part A cases (packet 078). Packet 073 files.

## Spec
- Spec: `docs/specs/080-i2-gap-tests-live.md`
- Test plan: `docs/test-plans/080-i2-gap-tests-live.md`
- PR draft path: `.ai/pr-description/080-i2-gap-tests-live.md`

## Checks
- [x] AC1: (AT-88.2, AT-88.3, AT-88.4, AT-88.5, AT-88.8, AT-88.9) Restricted board through one team. Each closure within 5 seconds, on a clock that starts before the commit. No frame checked under the old authority arrives.
- [x] AC2: (AT-66.2, AT-89.2, AT-89.6, AT-89.8) Event frames flow. They do not change the idle clock. Each deadline and the suspension close the connection.
- [x] AC3: (AT-90.5, AT-107.1, AT-107.6, AT-107.8) The full not-found answer. Each of two connections gets one control that names only the R view and holds no revision.
- [x] AC4: (AT-100.2, AT-102.1, AT-102.4, AT-102.7, AT-102.8, AT-102.9, AT-102.10, AT-102.11) The hand-off points with the clock at the commit, and the refetches compared with `detail_revision`.
- [x] AC5: (AT-62.2, AT-62.4, AT-62.10, AT-62.13, AT-62.17, AT-62.18, AT-65.6, AT-65.9, AT-90.3, AT-90.4) The live web views.
- [x] AC6: (AT-107.2, AT-107.3, AT-107.4, AT-107.9, AT-108.12, AT-108.34) The two-tab purge and sign-out cases, and the empty storage.
- [x] AC7: (AT-136.2, AT-136.3, AT-136.13, AT-136.16, AT-136.20, AT-136.21, AT-136.24, AT-136.25, AT-136.28) The saved messages show only after the answer. The board indicator tests are expected failures.
- [x] AC8: (AT-108.5, AT-108.6, AT-108.22, AT-108.23) The Playwright account-switch cases.
- [x] AC9: (AT-136.11) No test. Listed above as a deferral candidate.
- [x] AC10: No application code change. Expected failures name their case. `tests/test_e2e_at108.py` registers the new file.
- [x] Security review: tests only, no meaningful security impact. The tests prove the AC-27 and AC-29 closure and purge rules.
- Results of round 2, on the round 2 commit. The checks ran before the last edit of this PR draft, so the code is the same (all with `UV_NO_SYNC=1`):
  - `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
  - `make test`: pytest 4381 passed in 24 minutes 54 seconds. Vitest 1109 passed and 5 expected fail (4 of this packet, 1 of packet 071), in 51 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make changelog-check`: 12 fragment files pass.
  - `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`: 110 passed, 11 skipped (the existing packet 063 `test.fixme` cases), in 12.1 minutes. "[e2e] PASSED". The three companion cases of packet 071 failed as expected. Both new tests passed with their new controls.
- Results of round 1, on `9fa50f8`:
  - `make test` had one failure under host load: `web/scripts/eslint-config.test.mjs` timed out at 5,220 ms against its 5,000 ms limit. That file passed alone, 6 of 6. This packet changes no such file.
  - Every other check passed.
