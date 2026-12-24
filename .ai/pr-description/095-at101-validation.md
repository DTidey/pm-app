## Summary
- Spec: `docs/specs/095-at101-validation.md`
- Test plan: `docs/test-plans/095-at101-validation.md`
- PR draft path: `.ai/pr-description/095-at101-validation.md`
- Requirements covered: AT-101 (C), AC-27 rule 12 (C), DEC-29.1 (C), and the replacement gates of R-002 and N-005 (DEC-37.12, DEC-45.15). No requirement, API or migration changes.
- Spec 065, build plan row I3-22: AT-101 as written, with its project-link case and the N-005 reconnect case (DEC-45, build-plan condition 3).
- Result: the server cases pass on `main` (`99ef12d`). The browser case found one client defect for watcher 3. The packet fixes it in 4 lines of `web/src/useBoard.ts`.

## Changes
- `api/tests/test_live_at101.py`: four pytest live cases on a real Uvicorn server with WebSocket clients.
  - `test_at101_project_link_case[link]` and `[patch]`: AT-101 as written, with five watchers and the admin as the control.
  - Before the move, each view that must omit T holds T: the next page of watcher 3, the unfiltered board of watcher 2 and the task read of each watcher.
  - Before the move, watcher 5 gets the missing-task answer for T. After the second move, w2 and w5 get it too.
  - `test_at101_n005_reconnect_two_tabs`: the N-005 reconnect case.
  - `test_at101_second_move_sends_nothing`: an adversarial second move.
- `e2e/tests/at101-left-board.spec.ts`: AT-101 in the browser. Four tabs of the owner, the contributor as watcher 5, and every live frame recorded.
  - Tab 2 shows the project filter notice and a smaller To Do total than tab 1. It loads every filtered page before it checks that T is absent.
  - Watcher 5 gets 404 for T before the move, and keeps the same board connection for the whole move. The owner gets 404 for T after the move.
  - The test closes its three browser contexts in a `finally` block.
- `e2e/playwright.config.ts`: the project `at101`.
- `web/src/useBoard.ts`: in `liveColumns()`, a departed card that no loaded column shows reloads each column with a next page.
- `web/src/TeamBoardLive.test.tsx`: three Vitest cases for the fix:
  - "AT-101: task.left_board of an unloaded card reloads the column with a next page". It fails without the fix.
  - The same departure during a drag, which waits in `heldLeft` until the drop. It fails without the fix.
  - No column reload when no column has a next page. It fails with a fix that reloads every column.
- `web/src/BoardLive.test.tsx`: the same case on the project board, which shares `liveColumns()`. It fails without the fix.
- The packet files: spec, test plan, this draft, `docs/changelog/unreleased/095-at101-validation.md` and `log/095-at101-validation.md`.

## Tests
- [x] AC1: An automated test runs AT-101 as written, project-link case. Watchers 1 to 4 read T. Watcher 1 loaded T. Watcher 2 has a filter that excludes T. Watcher 3 did not load the page of T. Watcher 4 loaded T. Watcher 5 is on the same team board and cannot read A. T moves to a project that none of them reads. Watchers 1 to 4 each receive `task.left_board` for T on the team board.
- [x] AC2: Watcher 4 then reconnects. It receives no replay of the departure and no frame that names T. Its new subscription is live. Its refetch omits T.
- [x] AC3: The refetch of each of watchers 1 to 4 omits T in its own view. The views are the full board, the filtered board and the next page of watcher 3. The task read answers as for a missing task.
- [x] AC4: Watcher 5 receives no frame that names T. Its connection is live during the move.
- [x] AC5: No frame names the destination project or carries a field value, for example a title.
- [x] AC6: The N-005 reconnect case: two tabs of one watcher have the same team board topic and different loaded cards. One tab is disconnected during the move. Both tabs reconnect, receive no replay, and their refetches omit T.
- [x] AC7: The browser case runs AT-101 in Playwright on the e2e stack, with the load, filter, page and reconnect states of the web client.
- [x] AC8: The test names name AT-101. Every case passes on `main`, or the PR draft lists the defect and its fix under "Items for the approver".
- [x] AC9: A `task.left_board` frame for a card on a page that the board did not load reloads each column with a next page. The column total then omits the card.

AT-101 results:

| Case | Test | Result on `main` |
|---|---|---|
| Watcher 1, loaded T | pytest `[link]`, `[patch]`, browser tab 1 | Pass: one `task.left_board`, the card leaves, the refetch omits T |
| Watcher 2, filter excludes T | pytest, browser tab 2 | Pass: one `task.left_board`, the filtered refetch omits T |
| Watcher 3, page of T not loaded | pytest, browser tab 3 | Server: pass. Browser: FAIL on `main`, the To Do count stayed at 74 (expected 73). Pass with the fix |
| Watcher 4, loaded T, then reconnected | pytest, browser tab 4 | Pass: one `task.left_board`, no replay after the reconnect, the refetch omits T |
| Watcher 5, cannot read A | pytest, browser contributor | Pass: no frame names T, the connection stays live |
| No destination, no field value | pytest, browser | Pass |
| N-005 reconnect case | `test_at101_n005_reconnect_two_tabs` | Pass |
| Second move (adversarial) | `test_at101_second_move_sends_nothing` | Pass |

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- The packet adds tests and one background column reload. The reload goes through the REST API, which applies POL-01. The tests check the AT-101 disclosure rule.

## Items for the approver
- Defect found and fixed (watcher 3, client side):
  - Evidence: the first full `make e2e-dev` run on the unfixed client failed in `at101` at the watcher 3 step. All four tabs received the departure frame, and tabs 1 and 4 dropped the card. The To Do heading of tab 3 stayed at 74, expected 73.
  - Cause: `liveColumns()` in `web/src/useBoard.ts` reloads only the column that shows the departed card. A card on an unloaded page matched no column, so nothing reloaded. The total kept counting a task that the watcher can no longer read. DEC-29.1 (C) says that the client refetches.
  - Fix: 4 lines. When no loaded column shows the card, reload each column with a next page. Only such a column can hold the card. The reload is the existing background column reload, with no activity marker.
  - The server side has no defect.
- A mutation check shows that the tests can fail. I left the team board out of the departure in `record_link()`, and all four pytest cases failed. Then I restored the code.
- "Watcher 4 loaded T and then reconnected" has two readings. The AT test keeps watcher 4 connected during the move and reconnects it after. The N-005 test covers a tab that is disconnected during the move.
- The browser case uses four tabs of the owner for watchers 1 to 4, because the e2e stack has four synthetic users only. The pytest case uses four distinct users.
- The browser case adds filler tasks to Intranet refresh in the throwaway database. It adds them until the To Do column of the owner has a next page. So T is past the first page. No later Playwright project depends on an absolute card count of Platform or Intranet refresh.
- The job ran `make changelog-check` without `UV_NO_SYNC=1`, and the `pm_app.pth` pointer was restored and checked.

## Not in this PR (Follow-ups)
- Watch `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it". The test sends no `task.left_board`, so it never reaches the new branch.
  - Round 1, with the fix, at a 1-minute load of 7 to 8.5: it failed in 3 of 4 combined runs of the two files.
  - Round 1, without the fix: it passed in 3 of 3 such runs.
  - Round 2, with the fix, at a 1-minute load of 3.80, 3.89 and 3.04: 3 of 3 runs passed, 76 of 76 tests each.
  - Round 2 after a host restart, with the fix, at a 1-minute load of 2.07, 2.30 and 2.15: 3 of 3 runs passed, 76 of 76 tests each.
  - It also passed in both full `make test` Vitest runs. The failures occurred only at a high host load.
  - Round 3, 10 runs of the two files together, with the final test files:
    - With the fix, at a 1-minute load of 4.30, 3.70, 3.91, 3.52 and 3.17: the focus test passed 5 of 5. All 79 tests passed each time.
    - Without the fix, at a 1-minute load of 3.78, 4.59, 6.25, 6.44 and 5.61: the focus test passed 5 of 5. The 3 new AT-101 cases failed each time, as expected.
  - Cause: not found, because no failure occurred at a load of up to 6.44. The fix cannot change this test.
    - The new code is in the loop over the `task.left_board` IDs in `liveColumns()`.
    - The focus test sends only a `column.changed` frame, so that loop does not run.
  - The round 1 failures occurred only at a load of 7 to 8.5. We recommend that a reviewer treats the test as sensitive to host load, not to the fix.
- Watch `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello` (packet 027). It sets a session deadline 0.3 seconds ahead. The WebSocket handshake must end before it.
  - Round 3: it failed in two full `make test` runs, at a 1-minute load of about 2.6 to 4.3 with other jobs on the host. It passed alone 3 of 3.
  - This packet changes no file of the live handshake or of that test.
- Watch `e2e/tests/at108-first-frame.spec.ts:272` "session expiry: both tabs of A before their first frame (AT-108)". It failed once in a full run (AT-108.39, a Cache Storage delete still running) and passed alone. It passed in the final full run.
- Watch `e2e/tests/manual-m2-pointer.spec.ts:160` (M2, AT-31.2). It failed once in the first full run. I edited `web/src/useBoard.ts` during that run, so that failure is possibly a hot reload. It passed in the final full run.

## Checks
All results in this list are from round 5, on the final code of round 4 (commit `6c2ab18`), unless a line names another round.

- [x] `UV_NO_SYNC=1 make lint` (with `PYTHONPATH=api/src`): passes.
- [ ] `UV_NO_SYNC=1 make test`: pytest 4915 passed, 1 failed. `make test` stops after pytest, so I ran its other steps directly.
  - The failure: `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello`, an HTTP 403 at the handshake. It is the same timing failure as in round 3. This packet changes neither that test nor `api/src`.
  - The failing test alone, 3 reruns: passed, passed, passed.
  - Vitest: 1337 passed and 4 expected fail. The build and the no-eval check pass.
  - `pytest api/tests/test_live_at101.py` alone: 4 passed.
  - Round 2: pytest 4916 passed, 0 failed.
- [x] `UV_NO_SYNC=1 make security`: Bandit reports nothing. pip-audit, npm audit of `web/` and of `e2e/` find no known vulnerabilities.
- [x] `UV_NO_SYNC=1 make changelog-check`: passes, 29 fragment files.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 118 passed, 0 failed, 11 skipped. `at101` passes. The cleanup reported that nothing remained.
  - The final run of round 3: 118 passed, 0 failed, 11 skipped.
  - The final run of round 2: 118 passed, 0 failed, 11 skipped.
  - The round 2 run before the host restart: 117 passed, 1 failed, 11 skipped. The failure was `at108-first-frame.spec.ts:272` (AT-108.39). It passed alone with `-- --project at108 --grep "session expiry: both tabs"`.
  - Run 1, before the fix: 116 passed, 2 failed (`at101` at watcher 3, the defect above, and `manual-m2-pointer.spec.ts:160`).
  - `at101` alone with the fix (`-- --project at101`): passed.
  - Each run cleanup reported that nothing remained.
- [x] `.github/scripts/validate_pr.py` with a fake event of `base.sha` = `origin/main` (`66f6ed9`) and `head.sha` = `HEAD`: passes.
- [x] Round 3 mutation check of `api/tests/test_live_at101.py`: with the team board left out of `record_link()`, all 4 fail.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
