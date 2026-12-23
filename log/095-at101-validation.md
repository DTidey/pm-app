# Packet 095: AT-101 validation

## 2026-12-23: scope and fixture

- Spec 065, build plan row I3-22, and DEC-45, build-plan condition 3: AT-101 as written, project-link case, and the N-005 reconnect case.
- N-005 (`docs/reviews/openai-recheck-raw.md`) asks for "two tabs with identical topics and different loaded cards". That text sets the N-005 test.
- Project A is Private budget, the destination is Finance review. The contributor is a member of the retired team Legacy, which has a team grant to Finance review. The fixture shows that a retired team grant gives no read (`EXPECTED_VISIBLE`). `test_live_team_board.py::test_departure_to_old_scope_only_watcher` already relies on this.
- Watchers 2 to 4 of the pytest cases are new users with a person grant. Four tabs of one reader do not show that each reader gets its own departure.
- The server does not know what a client loaded or filtered. So the pytest case sets the client states with REST reads only, and the browser case checks how the web client handles them.

## 2026-12-23: result on main

- All four pytest cases pass on `main` (`99ef12d`). The server side has no defect.
- Mutation check: `record_link()` with an empty `boards` list for the departure. All four cases fail. I restored the code with an edit, and `git status` showed no change in `api/src/`.

## 2026-12-23: watcher 4

- "Watcher 4 loaded T and then reconnected" has two readings. The AT test keeps watcher 4 connected during the move, so it can receive the departure, and then reconnects it. The N-005 test covers a tab that is disconnected during the move.
- The check of "no replay" waits 1.5 seconds on the new connection, and then sends a readable create. When the create arrives, the hub is past the time of any replay.

## 2026-12-23: browser case

- Watcher 3 needs T on a page that it did not load. The test reads the To Do total of the owner. It adds filler tasks in Intranet refresh until the To Do column has a next page. The test reads the page size from the board answer, not from a constant. Watchers 1 and 4 select Load more until T shows.
- The fillers stay in the throwaway database of the run. Later tests of the run use their own projects or relative counts.
- Each tab routes its live socket through the test with `page.routeWebSocket()` and `connectToServer()`. The test forwards every frame unchanged and records it. To reconnect tab 4, the test closes both sides of its socket. The client reconnects after its backoff of 1 to 5 seconds.

## 2026-12-23: defect found by the browser case

- The first full `make e2e-dev` run failed in the `at101` project at the watcher 3 step. The departure frames reached all four tabs, and tabs 1 and 4 dropped the card. The To Do heading of tab 3 stayed at 74. The expected value was 73.
- Cause: `liveColumns()` in `web/src/useBoard.ts` adds a column to the reload only when a loaded column shows the departed card. Tab 3 never loaded T, so no column reloaded. Its total kept counting T, a task that it can no longer read.
- DEC-29.1 (C): "The client then refetches through the normal REST API". The client did no refetch, so the defect is in the client.
- Fix (4 lines): when no loaded column shows the card, reload each column that has a next page. Only such a column can hold the card. A column without a next page shows all its cards, so it cannot hold T.
- Rejected: a full board load. It reads every column and resets the loaded pages of the watcher.
- Rejected: a reload of every column. The columns without a next page need no read.
- The Vitest case fails without the fix and passes with it.
- `BoardLive.test.tsx` has the focus test "a focused Move to button keeps the focus during a held live reload and after it".
- With the fix, at a load of 7 to 8.5, the focus test failed in 3 of 4 runs of `BoardLive.test.tsx` together with `TeamBoardLive.test.tsx`. It passed in 3 of 3 such runs without the fix, and in a run of `BoardLive.test.tsx` alone with the fix. That test sends no `task.left_board`, so it never reaches the new branch. The difference is possibly the scheduling of the two test files: without the fix, the new TeamBoardLive case waits for a timeout. Refer to the PR draft.

## 2026-12-23: final runs

- Final full `make e2e-dev` with the fix: 117 passed, 1 failed, 11 skipped. `at101` passes. The failure was `at108-first-frame.spec.ts:272` (AT-108.39, a Cache Storage delete still running), on the task page. It passed alone.
- `make test`: pytest 4916 passed. Vitest 1334 passed and 4 expected fail, with the focus test of `BoardLive.test.tsx` passing.

## 2026-12-23: review round 2

- STE fixes in the added Markdown: long sentences split, one banned modal verb and one perfect tense removed. The AC1 and AC3 text stays the same in the spec and the PR draft.
- `test_at101_second_move_sends_nothing` reads the revision of the second link from the answer of the first link. Every link and `PATCH` now takes `If-Match` from the create or link answer.
- The browser case no longer copies the server page size of 50. It adds fillers until the To Do answer of the owner has a next page. Then it checks that T is not on the first page.
- Playwright runs the projects in the order of the config, with one worker. The later projects do not depend on an absolute card count of Platform or Intranet refresh:
  - `comment-notifications` checks the live frames and the Live indicator on the team board only.
  - `live-notifications` uses its own project and unread counts. A task create with no assignee makes no notification.
  - `purge-invalidation` reads unread counts only.
  - The `manual-sessions` counts are on their own seeded projects. The `at108` cases use the Data warehouse board. `axe` scans only.
- The two live board Vitest files ran together 3 times with the fix, at a 1-minute load of 3.80, 3.89 and 3.04. All 3 runs passed.
- A host restart stopped the round. After it, the two files ran together 3 more times, at a 1-minute load of 2.07, 2.30 and 2.15. All 3 runs passed, 76 of 76 tests each.
- The final full `make e2e-dev` after all round 2 edits: 118 passed, 0 failed, 11 skipped. `at101` and `at108-first-frame.spec.ts:272` pass.

## 2026-12-23: review round 3

- Watcher 3 (pytest): before the move, the test reads the next page of the cursor of watcher 3 and finds T. So the check after the move cannot pass on an empty page.
- Positive controls: every check that a view omits T now has one. Before the move, the same view holds T. For a filter, the same board without the filter holds T. Each watcher reads T with answer 200.
- Watcher 2 (browser): T is past the first To Do page without a filter. A check on the first filtered page passes even when the filter does nothing. So tab 2 now checks the project filter notice and a To Do total smaller than tab 1. Then it loads every filtered page and shows a card of Intranet refresh.
- New Vitest cases for the fix:
  - A departure during a drag waits in `heldLeft`. The drop calls `liveColumns()`, and the fix reloads To Do then.
  - No column has a next page. The fix reloads no column. A column frame after it proves that the frames reach the board.
  - The project board shares `liveColumns()`, so one project board case covers it.
- Mutation checks: without the fix, three of the four cases fail. With a fix that reloads every column, all four fail.
- Focus test of `BoardLive.test.tsx`: 10 runs of `BoardLive.test.tsx` and `TeamBoardLive.test.tsx` together, with the final test files.
  - With the fix, at a 1-minute load of 3.17 to 4.30: 5 of 5 passed.
  - Without the fix, at a 1-minute load of 3.78 to 6.44: 5 of 5 passed. Only the 3 new AT-101 cases failed.
  - The new code runs only in the loop over the `task.left_board` IDs. The focus test sends a `column.changed` frame only, so the fix cannot change its path.
  - No failure occurred, so no cause can be traced. The round 1 failures occurred at a load of 7 to 8.5 only. The test stays in the PR draft under "Not in this PR (Follow-ups)".
- The final full `make e2e-dev` after all round 3 edits: 118 passed, 0 failed, 11 skipped. `at101` passes with the new checks of watcher 2.
- Two full `make test` runs: pytest 4915 passed, 1 failed, each time. The failure was `test_live_deadlines.py::test_deadline_passed_during_hello`, an HTTP 403 at the handshake.
  - The test sets a session deadline 0.3 seconds ahead. Under the load of other jobs, the handshake ends after the deadline.
  - It passed alone 3 of 3, and the whole file passed alone 2 of 2. This packet changes neither that test nor the live handshake.
  - The other steps of `make test` ran directly: Vitest 1337 passed and 4 expected fail, the build and the no-eval check pass.

## 2026-12-23: review round 4

- Watcher 5 precondition: the pytest case and the browser case now read T as watcher 5 before the move. Both get the missing-task answer.
- Generalising check of the preconditions: the second-move case reads T as w2 and w5 before and after the move. The browser case reads T as the owner after the move.
- Watcher 5 connection: the first version checked that the recorder of watcher 5 has exactly one connection. It failed in the first full `make e2e-dev` run of round 4.
  - The recorder held two connections. The first is from the page after the sign-in, with one `subscribed` frame only. The second is the board connection.
  - The test now counts the connections when the board of watcher 5 shows Live. At the end, the count is the same, and the last connection holds the readable create.
- Resources: the browser case opens three browser contexts and closes all of them in a `finally` block. Before, only the owner context closed, and only on success.
- Generalising check of the resources: the pytest WebSocket clients use `async with`, and the test browsers are cookie jars. The Vitest cases dispose their live clients in `afterEach`.

## 2026-12-24: round 5 checks

- Round 4 committed `6c2ab18` and then hit the job time limit before the checks ended. Round 5 runs the checks on that commit only and changes no code.
- `make lint`, `make security`, `make changelog-check` and the PR validator pass. The validator used `origin/main` at `66f6ed9` as the base.
- `make e2e-dev`: 118 passed, 0 failed, 11 skipped. `at101` passes.
- `make test`: pytest 4915 passed, 1 failed. The failure is `test_live_deadlines.py::test_deadline_passed_during_hello` again, an HTTP 403 at the handshake.
  - The failing test alone, 3 reruns: passed, passed, passed. This packet changes neither that test nor `api/src`, so I did not change it.
  - The other steps of `make test` ran directly: Vitest 1337 passed and 4 expected fail, the build and the no-eval check pass.
- The first round 5 `make test` run stopped at 65 percent because of a tool time limit, not a test result. The second run gave the result above.
