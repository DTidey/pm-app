# Test Plan: at101-validation

Path: `docs/test-plans/095-at101-validation.md`

## What changed
- `api/tests/test_live_at101.py`: four pytest live cases. They run AT-101, the N-005 reconnect case and two adversarial cases.
- `e2e/tests/at101-left-board.spec.ts`: one Playwright case of AT-101 in the browser.
- `e2e/playwright.config.ts`: the project `at101`.
- `web/src/useBoard.ts`: the fix of the watcher 3 defect. A departure of an unloaded card reloads each column with a next page.
- `web/src/TeamBoardLive.test.tsx`: three Vitest cases for the fix.
- `web/src/BoardLive.test.tsx`: one Vitest case for the fix on the project board.
- No change in `api/src/` or the migrations.

## Fixture
- Project A: Private budget, restricted to the owner. The destination: Finance review. No watcher reads it.
- pytest: watcher 1 is the owner. Watchers 2 to 4 are new Contributor members of Platform with a person grant to Private budget. Watcher 5 is a new Contributor member of Platform with no grant. The admin moves T and watches the board as the control.
- Browser: watchers 1 to 4 are four tabs of the owner. Watcher 5 is the contributor. The admin moves T.

## Acceptance tests (06)

| AT | Test | What it checks |
|---|---|---|
| AT-101 | `test_live_at101.py::test_at101_project_link_case[link]` | The five watchers and the move through the link endpoint. Every expected result of the AT text |
| AT-101 | `test_live_at101.py::test_at101_project_link_case[patch]` | The same, with the move through `PATCH /api/v1/tasks/<id>` and `project_id` |
| AT-101 (N-005 reconnect case) | `test_live_at101.py::test_at101_n005_reconnect_two_tabs` | Two tabs with the same topic and different loaded cards. No replay after a reconnect, and each refetch omits T |
| AT-101 | `test_live_at101.py::test_at101_second_move_sends_nothing` | A second move between two projects that the watchers do not read sends them nothing |
| AT-101 (watcher 3, client) | `web/src/TeamBoardLive.test.tsx` "AT-101: task.left_board of an unloaded card reloads the column with a next page" | The To Do total drops from 3 to 2. No other column reloads |
| AT-101 (watcher 3, client) | `web/src/TeamBoardLive.test.tsx` "AT-101: a held task.left_board of an unloaded card reloads the column with a next page after the drop" | No reload during the drag. After the drop, To Do reloads once and its total drops from 3 to 2 |
| AT-101 (watcher 3, client) | `web/src/TeamBoardLive.test.tsx` "AT-101: task.left_board of an unknown card reloads no column when no column has a next page" | No column reloads. A later column frame reloads its column, so the frames reach the board |
| AT-101 (watcher 3, client) | `web/src/BoardLive.test.tsx` "AT-101: task.left_board of an unloaded card reloads the project board column with a next page" | The same fix on the project board |
| AT-101 | `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" | The loaded, filtered, unloaded and reconnected states of the web client, and the frames of every tab |

## Acceptance criteria coverage
- AC1: `test_at101_project_link_case` checks that watchers 1 to 4 each get exactly `task.left_board` for T. Before the move, the REST reads set up the states:
  - Watcher 1 reads T.
  - Watcher 2 reads with `project=<Intranet refresh>`. Without the filter, its board holds T. With the filter, it holds the Intranet refresh card and not T.
  - Watcher 3 reads one card and keeps the cursor. The next page of that cursor holds T.
  - Watcher 4 reads T.
  - Each watcher reads T with answer 200.
  The browser case checks a departure frame for each of the four tabs.
  - Tab 2 shows the project filter notice and a smaller To Do total than tab 1. It loads every filtered page, shows a card of Intranet refresh and does not show T.
- AC2: watcher 4 reconnects after the move. Its frames for 1.5 seconds are empty. Then a readable task create reaches it, so the new subscription is live. In the browser, the test closes the live socket of tab 4. The client reconnects and refetches the board. The new connection has no departure frame and no frame that names T.
- AC3: `_refetches_omit()` reads three views. They are the full board (watchers 1 and 4), the filtered board (watcher 2) and the next page with the old cursor (watcher 3). None holds the ID of T or of the destination. `GET /api/v1/tasks/<T>` answers as for a missing task for each watcher. In the browser, the To Do count of tab 3 drops by one, and Load more never shows T.
- AC4: watcher 5 gets no frame other than `view.refetch` during the move. Then the readable create reaches it. No frame of watcher 5 holds the ID of T.
- AC5: every frame passes `clean()` (no title, count, rank, revision or other forbidden key). No frame holds the ID of Finance review. The browser case checks the text of every frame for the ID and the name of Finance review and for the title of T.
- AC6: `test_at101_n005_reconnect_two_tabs`.
- AC7: `make e2e-dev`, project `at101`.
- AC8: every test name holds `at101` or "AT-101".
- AC9: the first Vitest case fails without the fix (the heading stays "To Do (3)") and passes with it. The browser step of watcher 3 failed on `main` (74, expected 73).

## Adversarial cases
1. The move through the general update (`PATCH` with `project_id`) instead of the link endpoint. Both write paths give the same frames.
2. A second move, from Finance review to Board pack. None of the watchers reads either project, so they get no second frame. The admin gets a second column reload, so the event reached the hub.
3. A tab that is disconnected during the move (N-005). On its reconnect it gets no replay, although the other tab of the same user received the departure.
4. The admin, who reads T in both scopes, watches the same board. It gets the column reload and never the departure.
5. The departure arrives during a drag. The drop gives it to the column reloads.
6. The departure names a card that no column shows, and no column has a next page. No column reloads.

## Positive controls
- Each check that a view omits T has a control. The same view holds T before the move, or the same view without the filter holds T.
  - pytest: before the move, the boards of watchers 1, 2 (no filter) and 4 hold T.
  - pytest: before the move, the next page of watcher 3 holds T, and each watcher reads T.
  - Browser: tabs 1 and 4 show T, and tab 2 loads every filtered page. The setup checks that T is on a later page than the first.
  - The N-005 case: tab a holds T before the move.
- Each check that a watcher gets no frame has a control. A readable create reaches the same connection later. The second move gives the admin a column reload.
- Each precondition of AT-101 has a direct check, not only the fixture:
  - pytest: before the move, watcher 5 gets the missing-task answer for T. In the second-move case, w2 reads T and w5 does not.
  - pytest: after the second move, w2 and w5 get the missing-task answer, so neither reads Board pack.
  - Browser: before the move, watcher 5 gets 404 for T. After the move, the owner gets 404 for T.
  - Browser: watcher 5 keeps the same board connection for the whole move. That connection also receives the readable create.
- The disclosure checks (no destination ID, no title in a frame) have no positive control. A correct server never sends these values to a watcher.

## Resources
- The browser case closes its three browser contexts in a `finally` block, also when a step fails.
- The pytest cases open each WebSocket client with `async with`. The test browsers are cookie jars only.
- The Vitest cases dispose each live client and clean up the render in `afterEach`.

## Mutation check
- Without the `useBoard.ts` fix, three new Vitest cases fail. The case without a next page passes.
- With a fix that reloads every column, all four new Vitest cases fail.
- With the fix, all four cases pass.
- With `record_link()` changed to leave out the team board, all four pytest cases fail. Then I restored the code. Refer to the log file.

## Commands
- `UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_live_at101.py -q`
- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
