# Test Plan: i2-gap-tests-live

Path: `docs/test-plans/080-i2-gap-tests-live.md`

## What changed
- New tests for 51 of the 52 part B Gap cases of the Increment 2 run record (DEC-50.7, DEC-50.21 row 2). No application code changes.
- pytest (PostgreSQL 17 in testcontainers):
  - `api/tests/test_live_i2_gap_access.py`
  - `api/tests/test_live_i2_gap_deadlines.py`
  - `api/tests/test_live_i2_gap_handoff.py`
- Vitest:
  - `web/src/LiveGap.test.tsx`
  - `web/src/LiveGapTabs.test.tsx`
  - `web/src/PendingFeedback.test.tsx`
- Playwright: `e2e/tests/at108-account-switch-gap.spec.ts`. `tests/test_e2e_at108.py` registers it as an AT-108 case file and a live case file.
- Result: four Vitest tests are expected failures (AT-136.2, AT-136.20, AT-136.24 and the board part of AT-136.3). AT-136.11 has no test.

## Acceptance tests (06 and 03)
- Acceptance tests: AT-62, AT-65, AT-66, AT-88, AT-89, AT-90, AT-100, AT-102, AT-107, AT-108 and AT-136, only the cases in the table.

| Case | Level | Test | Result |
|---|---|---|---|
| AT-62.2 | Vitest | `web/src/LiveGap.test.tsx` "AT-62.2: a task that A creates shows as a new card on the board of B without a manual refresh" | Pass |
| AT-62.4 | Vitest | `web/src/LiveGap.test.tsx` "AT-62.4: the card of B shows the assignees that A set, without a manual refresh" | Pass |
| AT-62.18 | Vitest | `web/src/LiveGap.test.tsx` "AT-62.18: the card of B shows the responsible team that A set, without a manual refresh" | Pass |
| AT-62.10, AT-62.17 | Vitest | `web/src/LiveGap.test.tsx` "AT-62.10, AT-62.17: a drop after a live move of the dragged card gets the CON-01 conflict and does not save" | Pass |
| AT-62.13 | Vitest | `web/src/LiveGap.test.tsx` "AT-62.13: after a drop the indicator shows Reconnecting with the time of the last update received" | Pass |
| AT-65.6 | Vitest | `web/src/LiveGap.test.tsx` "AT-65.6: a board that two users have open shows no presence indicator" | Pass |
| AT-65.9 | Vitest | `web/src/LiveGap.test.tsx` "AT-65.9: after a real reconnect, the board and the task page of B both match the state that A saved" | Pass |
| AT-90.3, AT-90.4 | Vitest | `web/src/LiveGap.test.tsx` "AT-90.3, AT-90.4: a reconnect after access loss refetches the board and the task page, and no project data shows" | Pass |
| AT-107.2 | Vitest | `web/src/LiveGapTabs.test.tsx` "AT-107.2: both tabs remove every R card and value from the views and the stored query data, and the browser storage gets no R value" | Pass |
| AT-107.9 | Vitest | `web/src/LiveGapTabs.test.tsx` "AT-107.9: both tabs refetch their open views after the purge control" | Pass |
| AT-107.3 | Vitest | `web/src/LiveGapTabs.test.tsx` "AT-107.3: the purge control cancels the drag on the R task" | Pass |
| AT-107.4 | Vitest | `web/src/LiveGapTabs.test.tsx` "AT-107.4: the editor on another R task shows no R data after the purge control" | Pass |
| AT-108.12 | Vitest | `web/src/LiveGapTabs.test.tsx` "AT-108.12: after a sign-out in one of two live tabs, no queued refetch runs in either tab" | Pass |
| AT-108.34 | Vitest | `web/src/LiveGapTabs.test.tsx` "AT-108.34: a resumed tab that finds no session leaves the browser storage empty" | Pass |
| AT-136.16, AT-136.21, AT-136.25 | Vitest | `web/src/PendingFeedback.test.tsx` "%s: the saved message of %s shows only after the server answers" | Pass |
| AT-136.2, AT-136.20, AT-136.24 | Vitest | `web/src/PendingFeedback.test.tsx` "%s: a visible pending indicator shows on the board while %s waits" | Expected fail |
| AT-136.3 (board) | Vitest | `web/src/PendingFeedback.test.tsx` "AT-136.3: a failed Move to replaces the pending indicator with the failure state" | Expected fail |
| AT-136.13 | Vitest | `web/src/PendingFeedback.test.tsx` "AT-136.13: the task-detail form shows Saved. only after the server answers" | Pass |
| AT-136.28, AT-136.3 (task detail) | Vitest | `web/src/PendingFeedback.test.tsx` "AT-136.28, AT-136.3: a task-detail Save answered with %i replaces Saving. with the failure" | Pass |
| AT-136.11 | None | No test. Deferral candidate | Not written |
| AT-66.2 | pytest | `api/tests/test_live_i2_gap_deadlines.py::test_at66_2_received_event_frames_do_not_change_the_idle_clock` | Pass |
| AT-89.2 | pytest | `api/tests/test_live_i2_gap_deadlines.py::test_at89_2_idle_deadline_closes_while_event_frames_flow` | Pass |
| AT-89.6 | pytest | `api/tests/test_live_i2_gap_deadlines.py::test_at89_6_absolute_deadline_closes_while_event_frames_flow` | Pass |
| AT-89.8 | pytest | `api/tests/test_live_i2_gap_deadlines.py::test_at89_8_suspension_closes_while_event_frames_flow` | Pass |
| AT-88.4 | pytest | `api/tests/test_live_i2_gap_access.py::test_at88_4_membership_removal_closes_within_5s_of_commit` | Pass |
| AT-88.2, AT-88.8 | pytest | `api/tests/test_live_i2_gap_access.py::test_at88_2_at88_8_downgrade_closes_restricted_board` | Pass |
| AT-88.3, AT-88.9 | pytest | `api/tests/test_live_i2_gap_access.py::test_at88_3_at88_9_suspension_closes_connection_on_restricted_board` | Pass |
| AT-88.5 | pytest | `api/tests/test_live_i2_gap_access.py::test_at88_5_frame_checked_under_old_authority_not_handed_over` | Pass |
| AT-90.5 | pytest | `api/tests/test_live_i2_gap_access.py::test_at90_5_lost_board_answer_is_the_not_found_answer` | Pass |
| AT-107.1, AT-107.6, AT-107.8 | pytest | `api/tests/test_live_i2_gap_access.py::test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control` | Pass |
| AT-102.1, AT-102.8 | pytest | `api/tests/test_live_i2_gap_handoff.py::test_at102_1_at102_8_revocation_after_first_check` | Pass |
| AT-102.11 | pytest | `api/tests/test_live_i2_gap_handoff.py::test_at102_11_queued_frames_get_no_grace_from_old_revision` | Pass |
| AT-102.9 | pytest | `api/tests/test_live_i2_gap_handoff.py::test_at102_9_queued_events_close_within_5s_of_commit` | Pass |
| AT-102.4, AT-102.10 | pytest | `api/tests/test_live_i2_gap_handoff.py::test_at102_4_at102_10_event_during_stopped_fan_out` | Pass |
| AT-102.7 | pytest | `api/tests/test_live_i2_gap_handoff.py::test_at102_7_stalled_examination_closes_within_5s_of_commit` | Pass |
| AT-100.2 | pytest | `api/tests/test_live_i2_gap_handoff.py::test_at100_2_refetches_match_with_detail_revision` | Pass |
| AT-108.5, AT-108.6 | Playwright | `e2e/tests/at108-account-switch-gap.spec.ts` "an account switch with a silent live channel keeps every address ID-only and every answer no-store (AT-108.5, AT-108.6)" | Pass |
| AT-108.22, AT-108.23 | Playwright | `e2e/tests/at108-account-switch-gap.spec.ts` "account switch: no frame of a background tab shows the filter or the cached page of A (AT-108.22, AT-108.23)" | Pass |

## Acceptance criteria coverage
- AC1: the four AT-88 tests in `test_live_i2_gap_access.py`.
- AC2: the four tests in `test_live_i2_gap_deadlines.py`.
- AC3: `test_at90_5_lost_board_answer_is_the_not_found_answer` and `test_at107_1_at107_6_at107_8_each_connection_gets_the_purge_control`.
- AC4: the six tests in `test_live_i2_gap_handoff.py`.
- AC5: the eight tests in `web/src/LiveGap.test.tsx`.
- AC6: the six tests in `web/src/LiveGapTabs.test.tsx`.
- AC7: the tests in `web/src/PendingFeedback.test.tsx`. Four of them are expected failures.
- AC8: the two tests in `e2e/tests/at108-account-switch-gap.spec.ts`.
- AC9: no test. The PR draft lists AT-136.11 under "Items for the approver".
- AC10: `git diff --stat main` lists test files, `tests/test_e2e_at108.py` and documents only.

## Edge cases
- From spec:
  - The closure clock starts before the commit (AT-88) or at the commit (AT-102), never at the HTTP answer.
  - The deadline and suspension cases send event frames, not only heartbeats.
  - The two-tab cases keep both tabs open during the access loss.
  - The reconnect cases use the backoff of the live client, with no `online` event.
  - The indicator case does not freeze `Date.now`.
- Additional adversarial cases:
  - AT-102.11: a temporary mutation made the check before send trust the earlier screen. The test then failed with a `column.changed` frame. The mutation is not in the packet.
  - AT-108.12: a temporary mutation removed the sign-out and the 4001 close. The test then failed on the read count.
  - AT-107: an Intranet event after the removal reaches both connections, and a Research event reaches neither. A closure of the whole connection fails the test.
  - AT-102.4: an Intranet event commits during the stop too. Only it arrives after the restart, so a stopped hub that drops every event fails the test.
  - AT-62.13: the shown time must equal the last update time and differ from both the first load time and the drop time.
  - AT-136: each expected-fail test has a passing twin with the same setup. So the setup is not the cause of the failure.
- Positive controls (round 2). Each negative assertion has a control in the same test:
  - AT-88.2, AT-88.4 and AT-88.8: an owner connection on the Research board receives the later Research event that the Contributor does not receive.
  - AT-88.3 and AT-88.9: a Research event before the suspension arrives. A second Research event after the suspension does not arrive before the close.
  - AT-90.5: events commit during the disconnect, and the reconnect replays none. A new Intranet event then arrives.
  - AT-66.2: the test sets the idle clock 10 minutes back first. A user action on the same session then moves the clock.
  - AT-102.1, AT-102.8, AT-102.9 and AT-102.11: after the closure, one Research and one Intranet event commit. Only the Intranet event arrives, so the connection still delivers.
  - AT-107.2: the people list of R shows in tab one before the loss. Every R value shows before the loss.
  - AT-107.3: a new drag with the same drop on the same column sends the move.
  - AT-65.6: the label scan reads at least one label, and the indicator shows Live after the presence frame.
  - AT-65.9, AT-90.3 and AT-90.4: each text that the test expects to be absent shows before the change.
  - AT-108.5 and AT-108.6: at least one `/api/v1/` answer is read, a tab address is a task address, and history writes of A and of B exist.
  - AT-108.22 and AT-108.23: the same frame checks find the private project, the filter summary and the filter field value in the frames before the switch.
- Temporary mutations in round 2 (not in the packet):
  - The purge kept the board answer (`ctx.clear()` removed in `web/src/useBoard.ts`). AT-107.2 then failed "at once", and AT-107.3 failed because the old drop sent a move.
  - The lost-drag effect kept the dragged card (`web/src/boardDrag.ts`). AT-107.3 still passed, because the purge unmounts the columns and the drag state goes with them.

## Notes
- Flaky risks: medium for the timing tests on a loaded host. Two runs of the hand-off file and two runs of the access files passed at a load average of about 7.
- Determinism considerations: the deadline tests use a short idle limit and wait on frames, not on sleeps.
- The web tests answer from an in-memory store. The API tests prove the server side.
