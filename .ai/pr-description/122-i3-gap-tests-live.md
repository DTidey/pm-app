## Summary
- Packet 122 is part C of the Increment 3 gap tests. It adds tests for the live team board Gap cases of the Increment 3 acceptance run (packet 118, group C).
- David approved the packet on 2026-12-25. He also chose answer A of Q7, so AT-84.14 joins group C.
- Spec: `docs/specs/122-i3-gap-tests-live.md`. Test plan: `docs/test-plans/122-i3-gap-tests-live.md`.
- Result for the 25 cases: every case passes. No expected failure. No deferral candidate.
- The packet changes no application code, migration, dependency, requirement or other spec.

## Changes
- `api/tests/test_live_i3_gap_team_board.py` (new): AT-62 (live part), AT-84, AT-86.5 and AT-100.5 with a real WebSocket.
- `api/tests/test_i3_gap_hidden_ranks.py` (new): AT-104.4, AT-104.6, AT-104.7 and AT-104.9.
- `web/src/TeamBoardLiveGap.test.tsx` (new): the live team board cases of AT-62 and the web part of AT-84.14.
- `web/src/TeamBoardLiveGapTabs.test.tsx` (new): AT-107.17 with two tabs.
- `e2e/tests/comment-notifications.spec.ts`: the first step of the AT-64 comment test checks the unread count link right after the comment (AT-64.15). No other assertion changes.
- Spec, test plan, this PR draft, `docs/changelog/unreleased/122-i3-gap-tests-live.md` and `log/122-i3-gap-tests-live.md`.

## Tests

| Case | Test (file::test) | Result |
|---|---|---|
| AT-62.24 | `api/tests/test_live_i3_gap_team_board.py::test_at62_24_assignee_change_reaches_team_board` and `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.24: the team board card of B shows the assignees that A set, without a manual refresh" | Pass |
| AT-62.25 | `api/tests/test_live_i3_gap_team_board.py::test_at62_25_team_change_arrives_on_data_board` and `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.25: a card whose team A changes to Data shows on the Data team board of B, without a manual refresh" | Pass |
| AT-62.29 | `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.29: the dragged team board card of B does not move when A moves it, until B drops it" | Pass |
| AT-62.30 | `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.30: the dragged team board card of B does not move when A moves other cards, until B drops it" | Pass |
| AT-62.31 | `api/tests/test_live_i3_gap_team_board.py::test_at62_31_32_drop_after_live_move_conflicts` and `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.31, AT-62.32: a team board drop after a live move of the dragged card gets the CON-01 conflict and does not save" | Pass |
| AT-62.32 | `api/tests/test_live_i3_gap_team_board.py::test_at62_31_32_drop_after_live_move_conflicts` and `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.31, AT-62.32: a team board drop after a live move of the dragged card gets the CON-01 conflict and does not save" | Pass |
| AT-62.33 | `api/tests/test_live_i3_gap_team_board.py::test_at62_33_drop_after_live_moves_of_other_cards_saves` and `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.33: a team board drop after live moves of other cards saves" | Pass |
| AT-62.34 | `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.34, AT-62.35: a task that no longer matches the team board filter leaves the board of B with a short notice" | Pass |
| AT-62.35 | `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.34, AT-62.35: a task that no longer matches the team board filter leaves the board of B with a short notice" | Pass |
| AT-62.37 | `web/src/TeamBoardLiveGap.test.tsx`::"AT-62.37: when the connection of B drops, the team board indicator shows Reconnecting with the time of the last update received" | Pass |
| AT-64.15 | `e2e/tests/comment-notifications.spec.ts`::"comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)" (step "A assigns B, then comments: B sees the comment row with no text") | Pass |
| AT-84.4 | `api/tests/test_live_i3_gap_team_board.py::test_at84_4_restricted_move_gives_w_nothing` | Pass |
| AT-84.8 | `api/tests/test_live_i3_gap_team_board.py::test_at84_8_reconnect_refetch_keeps_w_counts` | Pass |
| AT-84.9 | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` | Pass |
| AT-84.10 | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` | Pass |
| AT-84.11 | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` | Pass |
| AT-84.13 | `api/tests/test_live_i3_gap_team_board.py::test_at84_9_10_11_13_granted_watcher_follows_restricted_task` | Pass |
| AT-84.14 | `api/tests/test_live_i3_gap_team_board.py::test_at84_14_comment_invalidation_refetch_and_task_page` and `web/src/TeamBoardLiveGap.test.tsx`::"AT-84.14: a comments frame on the team board reloads the column once, and the card shows no comment count" | Pass |
| AT-86.5 | `api/tests/test_live_i3_gap_team_board.py::test_at86_5_operational_task_departure` | Pass |
| AT-100.5 | `api/tests/test_live_i3_gap_team_board.py::test_at100_5_team_board_refetches_match` | Pass |
| AT-104.4 | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_4_7_rank_repair_by_hidden_write` | Pass |
| AT-104.6 | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_6_hidden_insert_and_bottom_move_leave_r1_order` | Pass |
| AT-104.7 | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_4_7_rank_repair_by_hidden_write` | Pass |
| AT-104.9 | `api/tests/test_i3_gap_hidden_ranks.py::test_at104_9_no_answer_contains_a_rank` | Pass |
| AT-107.17 | `web/src/TeamBoardLiveGapTabs.test.tsx`::"AT-107.17: no R card or value stays in the views, the stored query data or the browser caches of either tab" | Pass |

## Items for the approver
- Expected failures: none. No test showed built behaviour that differs from its case.
- Deferral candidates: none. Every case runs on the features of main.
- Readings to confirm:
  - AT-84.14 follows answer A of Q7 (David, 2026-12-25). The board outcome is the `comments` invalidation and the column refetch. The task page outcome is the discussion read of G. No DEC records the answer yet.
  - AT-84.9, AT-84.10 and AT-84.11: the bound is `RT01_SECONDS`, 2 seconds, from before the write request. The case says "about 1 second" (record item 10). AT-130 is the time measure.
  - AT-84.8: the setup names LIVE and WEB. The test proves the counts with the API reads of W after the reconnect. The screen shows the column total of that read.
  - AT-104.4 and AT-104.7: main has no scheduled rank maintenance. The test starts the rank repair of ARCHITECTURE.md 5.3 with a long key on a hidden card, set with SQL.
  - AT-107.17: the trigger is the membership removal (Q4). The stored query data are the hook states of the app. The test reads no hook state directly.
    - The proof is the rendered DOM of both tabs before any reload answers.
    - The `caches.open` assertion cannot fail, because the app never calls `caches.open`. It only guards against a later change.
  - AT-100.5: between the runs, the test restores the title and both revision counters of the shown task with SQL. So both runs start from the same state.
  - The web tests use the live client of the app on a fake socket. One in-memory store answers every request. The API tests prove the server side.

## Not in this PR (Follow-ups)
- A docs packet records the new results in the run record. The catalogue stays unchanged.
- A DEC that records answer A of Q7.
- The cases of groups A, B and D, and the other group E cases.

## Spec
- Spec: `docs/specs/122-i3-gap-tests-live.md`
- Test plan: `docs/test-plans/122-i3-gap-tests-live.md`
- PR draft path: `.ai/pr-description/122-i3-gap-tests-live.md`

## Checks
- [x] AC1: (AT-62.24, AT-62.25, AT-62.29 to AT-62.35, AT-62.37) The team board of B follows the writes of A live.
- [x] AC2: (AT-64.15) The unread count link of B shows the comment right after it, with no reload.
- [x] AC3: (AT-84.4, AT-84.8 to AT-84.11, AT-84.13, AT-84.14) W gets nothing of R. G gets each invalidation within the bound, and each refetch shows the change.
- [x] AC4: (AT-86.5) The operational task leaves the Platform team board of the member.
- [x] AC5: (AT-100.5) The team board refetches match in both runs.
- [x] AC6: (AT-104.4, AT-104.6, AT-104.7, AT-104.9) Hidden writes and the rank repair leave no sign, and no answer holds a rank.
- [x] AC7: (AT-107.17) No R card or value stays in either tab, and no R value goes to the browser storage.
- [x] AC8: No application code change. Each case ID is in a test name or title.
- [x] Security review: tests only, no meaningful security impact. The tests prove the AC-27, AC-29 and AC-08 note 13 rules.
- Results (all with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`):
  - `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
  - `make test`: pytest 5377 passed in 30 minutes 22 seconds. Vitest 1560 passed and 2 failed, in 80 files. Both failures were timeouts under host load, while the e2e run went on at the same time:
    - `web/scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" (5,000 ms limit).
    - `web/src/AdminFields.test.tsx` "AT-59: the refusal of the 101st option names the option limit next to the options" (20,000 ms limit).
    - Both files ran again alone: 29 of 29 passed. This packet changes neither file.
  - `make test` stopped at Vitest, so the last two steps ran alone: the web build and the no-eval check pass.
  - The new tests alone: pytest 13 of 13 passed, Vitest 10 of 10 passed.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make changelog-check`: 56 fragment files and the Unreleased section pass.
  - `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`, run 1: 141 passed, 1 failed, in 15.8 minutes. The failure was `manual-m4-live.spec.ts` "M4 (AT-31.7, AT-136.9) ..." step 3, a 20-second wait for a card. `make test` loaded the host at the same time.
  - `make e2e-dev`, run 2 on a quieter host: 141 passed, 1 failed, in 14.7 minutes. The M4 test passed. `manual-m5-denied.spec.ts` "drag to another column" failed on a 20-second wait for the alert. It passed in run 1.
  - This packet changes neither of the two files. The AT-64 test with the new AT-64.15 assertion passed in both runs.
  - Both runs reported that no container, network, volume, image tag or folder of the run remains.
- Round 2 reruns, each spec alone under `flock /dev/shm/pm-e2e.lock`, with the command of the `e2e-dev` target and `-- --project=manual-sessions tests/<spec>.spec.ts`:
  - `manual-m4-live.spec.ts`: 5 passed (4 `sign-in` dependency tests and the M4 test). "[e2e] PASSED".
  - `manual-m5-denied.spec.ts`: 10 passed (4 `sign-in` tests and 6 M5 tests, "drag to another column" included). "[e2e] PASSED".
  - Both specs pass alone, so no run on `origin/main` was necessary.
  - A first attempt passed `--project manual-sessions` with a space. Playwright then read the file path as a project name and ran no test. The runs above use `--project=`.
- Round 2: `flock /dev/shm/pm-e2e.lock make e2e-clean` after the last e2e run: "no container, network, volume, image tag or temporary folder of a run remains". Exit 0.
- Every test that failed in a run of this packet, with its rerun alone:

| Run | Failed test | Rerun alone |
|---|---|---|
| `make test`, Vitest | `web/scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" (timeout) | Pass, with its file |
| `make test`, Vitest | `web/src/AdminFields.test.tsx` "AT-59: the refusal of the 101st option names the option limit next to the options" (timeout) | Pass, with its file |
| `make e2e-dev`, run 1 | `e2e/tests/manual-m4-live.spec.ts` "M4 (AT-31.7, AT-136.9) ..." step 3 | Pass |
| `make e2e-dev`, run 2 | `e2e/tests/manual-m5-denied.spec.ts` "drag to another column ..." | Pass |

- pytest had no failure in `make test`. The new test files had failures only while they were written, before the first commit. Their final versions pass alone: pytest 13 of 13, Vitest 10 of 10.
