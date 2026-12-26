# Test Plan: i3-gap-tests-live

Path: `docs/test-plans/122-i3-gap-tests-live.md`

## What changed
- New tests for the 25 group C Gap cases of the Increment 3 acceptance run (packet 118), with AT-84.14 after answer A of Q7. No application code changes.
- pytest (PostgreSQL 17 in testcontainers):
  - `api/tests/test_live_i3_gap_team_board.py`: AT-62, AT-84, AT-86.5 and AT-100.5 with a real WebSocket.
  - `api/tests/test_i3_gap_hidden_ranks.py`: AT-104.4, AT-104.6, AT-104.7 and AT-104.9.
- Vitest:
  - `web/src/TeamBoardLiveGap.test.tsx`: the live team board cases of AT-62 and the web part of AT-84.14.
  - `web/src/TeamBoardLiveGapTabs.test.tsx`: AT-107.17 with two tabs.
- Playwright: `e2e/tests/comment-notifications.spec.ts` gets the AT-64.15 count assertion in its first step. No other assertion changes.
- Result: every case passes. No expected failure. No deferral candidate.

## Acceptance tests (06 and 03)
- Acceptance tests: AT-62, AT-64, AT-84, AT-86, AT-100, AT-104 and AT-107, only the cases in the table.

| Case | Level | Test | Result |
|---|---|---|---|
| AT-62.24 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at62_24_assignee_change_reaches_team_board` | Pass |
| AT-62.24 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.24: the team board card of B shows the assignees that A set, without a manual refresh" | Pass |
| AT-62.25 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at62_25_team_change_arrives_on_data_board` | Pass |
| AT-62.25 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.25: a card whose team A changes to Data shows on the Data team board of B, without a manual refresh" | Pass |
| AT-62.29 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.29: the dragged team board card of B does not move when A moves it, until B drops it" | Pass |
| AT-62.30 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.30: the dragged team board card of B does not move when A moves other cards, until B drops it" | Pass |
| AT-62.31, AT-62.32 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at62_31_32_drop_after_live_move_conflicts` | Pass |
| AT-62.31, AT-62.32 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.31, AT-62.32: a team board drop after a live move of the dragged card gets the CON-01 conflict and does not save" | Pass |
| AT-62.33 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at62_33_drop_after_live_moves_of_other_cards_saves` | Pass |
| AT-62.33 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.33: a team board drop after live moves of other cards saves" | Pass |
| AT-62.34, AT-62.35 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.34, AT-62.35: a task that no longer matches the team board filter leaves the board of B with a short notice" | Pass |
| AT-62.37 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-62.37: when the connection of B drops, the team board indicator shows Reconnecting with the time of the last update received" | Pass |
| AT-64.15 | Playwright | `e2e/tests/comment-notifications.spec.ts` "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)" (step "A assigns B, then comments: B sees the comment row with no text") | Pass |
| AT-84.4 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at84_4_restricted_move_gives_w_nothing` | Pass |
| AT-84.8 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at84_8_reconnect_refetch_keeps_w_counts` | Pass |
| AT-84.9, AT-84.10, AT-84.11, AT-84.13 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` | Pass |
| AT-84.14 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at84_14_comment_invalidation_refetch_and_task_page` | Pass |
| AT-84.14 | Vitest | `web/src/TeamBoardLiveGap.test.tsx` "AT-84.14: a comments frame on the team board reloads the column once, and the card shows no comment count" | Pass |
| AT-86.5 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at86_5_operational_task_departure` | Pass |
| AT-100.5 | pytest | `api/tests/test_live_i3_gap_team_board.py::test_at100_5_team_board_refetches_match` | Pass |
| AT-104.4, AT-104.7 | pytest | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_4_7_rank_repair_by_hidden_write` | Pass |
| AT-104.6 | pytest | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_6_hidden_insert_and_bottom_move_leave_r1_order` | Pass |
| AT-104.9 | pytest | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_9_no_answer_contains_a_rank` | Pass |
| AT-107.17 | Vitest | `web/src/TeamBoardLiveGapTabs.test.tsx` "AT-107.17: no R card or value stays in the views, the stored query data or the browser caches of either tab" | Pass |

## Positive controls
- AT-62.25: the Data board of B does not hold the card before the team change.
- AT-62.29, AT-62.30: after the drop, the held reloads run and the board shows the moves of A.
- AT-62.33: the move of A of two other cards gives B column frames before the drop.
- AT-62.34, AT-62.35: the notice is absent before the frame. The task read and the filtered column page run.
- AT-84.4: G gets both column frames of the R move. A readable move then reaches W.
- AT-84.8: the column counts of G change by the R changes.
- AT-84.9 to AT-84.13: W gets no frame in the same time.
- AT-84.14: W gets no frame and cannot read the discussion of the R task.
- AT-86.5: the administrator on the Data board gets the arrival frame. The member read the card before the change.
- AT-100.5: the board of the owner counts 25 more To Do cards after the second run.
- AT-104.4, AT-104.7: G gets the order frame. The readable cards get new rank keys, and no key is longer than the repair limit.
- AT-104.6: the stored order of the whole column changes, and the owner sees it.
- AT-104.9: every answer has its expected status. The leak finder reports a rank key and a rank value in a test object.
- AT-107.17: every R value shows in the tabs before the removal. The kept card shows after the reloads.
- AT-64.15: the link shows the count of the server after the assignment, before the comment.

## Adversarial cases
- AT-62.31: the drop carries a team board drop position, so the conflict check runs on the team drop path.
- AT-104.9: the 409 answer of a drop before a hidden card, and the 409 of a stale drop, hold no rank.
- AT-107.17: a focus after the reloads renders the tabs again, and still no R value shows.
- AT-84.14: the frame of G holds no comment text.

## Commands
- `uv run --no-sync pytest api/tests/test_live_i3_gap_team_board.py api/tests/test_i3_gap_hidden_ranks.py`
- `npm --prefix web test -- src/TeamBoardLiveGap.test.tsx src/TeamBoardLiveGapTabs.test.tsx`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`

## Limits
- The web tests use the live client of the app on a fake socket. An in-memory store answers every request. The API tests prove the server side of the same cases.
- The stored query data of the app are the states of `useBoard`, `useFilterOptions` and the task page. The app has no other query cache. The test reads no hook state directly.
- The AT-107.17 proof is the rendered DOM of both tabs "at once", before any reload answers.
- The `caches.open` assertion of AT-107.17 cannot fail, because the app never calls `caches.open`. It only guards against a later change.
- AT-84.9 to AT-84.11 use the `RT01_SECONDS` bound of 2 seconds. The case says "about 1 second" (record item 10).

## Reruns of failed tests
- Two Vitest tests of other packets timed out in `make test` under host load. Each file passed alone.
- Two Playwright specs of other packets failed once each in a full `make e2e-dev` run under host load:
  - `e2e/tests/manual-m4-live.spec.ts` failed in run 1. It passed alone in round 2.
  - `e2e/tests/manual-m5-denied.spec.ts` failed in run 2. It passed alone in round 2.
- This packet changes none of these four files. The PR draft lists each run.
