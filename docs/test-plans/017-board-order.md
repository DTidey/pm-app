# Test Plan: board-order

Path: `docs/test-plans/017-board-order.md`

Spec: `docs/specs/017-board-order.md`

## What changed
- `POST /api/v1/tasks/{task_id}/reorder`: manual reorder within one column of one board, with the inline respace and rank repair.
- The action `task.reorder` with the `task.move` rule.
- `sort` and `dir` on the project board, and a sealed `next_cursor` on each column.
- `GET /api/v1/projects/{project_id}/board/columns/{status}`: the column page of Load more.
- `pm.common.sealing.CursorSealer`: the encrypted and authenticated cursor.
- The board screen: drag within a column, the four non-drag reorder actions, Sort by in the page address and Load more.

## How the tests run
- The API tests use PostgreSQL 17 in testcontainers and the `world` fixture of packet 008. The users are `admin`, `owner`, `contributor`, `viewer`, `stranger` (a Contributor with no relation) and `outsider` (a Portfolio viewer with no relation).
- The API tests call the application in-process with a session row and the CSRF headers of packet 007.
- `task_support.board_order()` reads a whole board column in `(rank, id)` order on the owner role. So a test can check the team board, archived cards and cards that the actor cannot read.
- The concurrency tests replace `lock_columns()` in the reorder module. Two reorders then meet at a barrier after their first read, before the column lock. The race test runs a move at that point instead.
- The rank tests write ranks directly on the owner role: equal keys, and keys of 70 to 80 characters.
- `test_sealed_cursor.py` needs no Docker.
- The web tests use Vitest, jsdom and Testing Library. `testSupport.stubApi()` answers each request by "METHOD path" and fails a test on any other request.
- The Docker tests must run. They ran in the local run. None was skipped.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `test_task_reorder_api.py`: `test_between_neighbours`, `test_before_only`, `test_after_only`, `test_top_and_bottom_whole_column` |
| AC2 | `test_task_reorder_api.py`: `test_other_board_keeps_order`, `test_narrow_operation`, `test_order_survives_reload`, `test_new_task_and_move_to_go_to_bottom` |
| AC3 | `test_task_reorder_api.py`: `test_who_reorders`, `test_reorder_denied`, `test_operational_and_invisible`, `test_viewer_reorder_is_not_found`, `test_team_board_needs_membership`. `test_task_authorize.py`: `test_reorder_matches_move`, `test_adversarial_reorder_wrong_record`. `test_demo_slice.py`: `test_new_routes_need_a_session` (401), `test_posts_need_csrf` (403). `App.test.tsx`: the board writes send the current CSRF token after a rotation (review round 4) |
| AC4 | `test_task_reorder_api.py`: `test_intended_column`, `test_one_neighbour_left`, `test_both_neighbours_left`, `test_unreadable_neighbour_counts_as_left`, `test_archived_neighbour_counts_as_left`, `test_neighbours_out_of_order` |
| AC5 | `test_task_reorder_api.py`: `test_concurrent_reorders_both_succeed`, `test_reorder_races_move`, `test_lock_order`, `test_lock_statement_orders_by_id`, `test_cross_board_respace_does_not_deadlock` |
| AC6 | `test_task_reorder_api.py`: `test_equal_keys_respaced`, `test_long_keys_repaired`, `test_one_long_key_starts_repair` |
| AC7 | `test_board_sort_api.py`: `test_sort_options` (9 cases), `test_title_is_case_insensitive`, `test_default_and_cleared_sort`, `test_sort_changes_nothing`, `test_adversarial_sort_values` |
| AC8 | `test_board_paging_api.py`: `test_each_card_once` (9 sorts), `test_limit_one`, `test_done_scopes` |
| AC9 | `test_board_paging_api.py`: `test_first_page_reloads_loaded_range`, `test_cursor_bound_to_context`, `test_cursor_bound_to_direction`, `test_cursor_bound_to_project`, `test_cursor_bound_to_actor`, `test_adversarial_broken_cursors`, `test_restart_invalidates_cursors`, `test_column_changed` (4 changes), `test_change_after_loaded_range`. `test_sealed_cursor.py`: every test |
| AC10 | `test_demo_slice.py::test_no_rank_in_any_response` (the reorder, its 409, the board with cursors, the column pages and the 400 body). `test_sealed_cursor.py`: `test_payload_is_encrypted`, `test_every_changed_byte_is_refused`. The key-set asserts in each new test file |
| AC11 | `test_demo_slice.py::test_openapi_lists_demo_routes`, `test_viewer_team_exposure.py::test_route_inventory` and the viewer route walk, `test_route_protection.py::test_every_api_route_is_protected`, `test_board_paging_api.py::test_column_page_access`, `test_adversarial_column_parameters` |
| AC12 | `BoardOrder.test.tsx`: "a drag of %s onto %s sends the right body" (3 cases). "a drop in another column or on the same card sends no reorder". "a Portfolio viewer sees no drag and no reorder controls" |
| AC13 | `BoardOrder.test.tsx`: "%s by keyboard sends the right body" (6 cases). "the first and last cards disable the actions that cannot act". "the last loaded card of an incomplete column can move to the bottom". `boardSort.test.ts`: `actionPlacement`, `dropPlacement` |
| AC14 | `BoardOrder.test.tsx`: "a 409 shows the reload notice and reloads the column". The 403, 404 and 503 cases. "a pending reorder disables the other reorder and Move to buttons". "the reload after a reorder asks for every loaded card" |
| AC15 | `BoardOrder.test.tsx`: "Sort by updates the address, reloads, and turns reordering off". "a board address with a sort loads the sorted board". "the address %s gives manual order" (4 cases). `boardSort.test.ts`: `parseOrder`, `orderQuery`. `route.test.ts`: `replaceQuery` |
| AC16 | `BoardOrder.test.tsx`: "Load more appends pages and updates the count". The 409 and 400 cases. "Load more keeps the sort, and a new board answer drops the loaded pages" |
| AC17 | `tests/test_workflow_docs.py::test_readme_demo_slice`. `make e2e-dev` (the walk-through and the leak checks of packet 015) |
| AC18 | `BoardOrder.test.tsx`: "%s: at most one board request is in flight" (8 request types). "Refresh waits for a pending reorder, and the moved order stays". "a reorder waits for a pending Refresh, and the moved order stays". "Load more waits for a pending %s" (reorder, Refresh). The round 1 tests: the long reload, the reload during a column change, the reload failure alerts and the Done window. `Board.test.tsx`: "a failed move with a failed reload says only the reason". "a focus refresh waits for the reload after a move". "Show older Done during a pending move loads the all scope after the move". `TaskForm.test.tsx`: "a failed board refresh keeps the form, and a refresh waits for a pending create" |
| AC19 | `BoardOrder.test.tsx`: "reordering waits for the manual-order answer after the sort is cleared". `boardSort.test.ts`: `parseOrder` with `?sort=task_id&dir=up`, `?sort=bogus` and `?sort=title&dir=` |

## Acceptance tests (06-delivery-and-acceptance)
- AT-95 (C), project-board parts:
  - per-board order: `test_other_board_keeps_order`
  - a new task at the bottom of To Do, Move to at the bottom on both boards: `test_new_task_and_move_to_go_to_bottom`
  - the order stays after a reload: `test_order_survives_reload`.
- AT-96 (C):
  - the four actions by keyboard and tap: the AC13 web tests
  - top and bottom on the whole column, with cards that are not loaded: `test_top_and_bottom_whole_column`
  - both concurrent reorders succeed, the last write wins: `test_concurrent_reorders_both_succeed`
  - no conflict with a detail edit, no task activity: `test_narrow_operation` (no revision changes and no event)
  - the intended column, no change to another column, the reload notice: `test_intended_column`, `test_reorder_races_move`, and the web 409 test.
- AT-97 (C), standard-field parts:
  - the five options: `test_sort_options`, and the Sort by select in `BoardOrder.test.tsx`
  - empty values last: no standard option can be empty (all are `NOT NULL`). The ordering uses `NULLS LAST`
  - within each column and across paging, no card missing or repeated: `test_each_card_once`
  - drag off with the notice, a move to another column still possible: "Sort by updates the address, reloads, and turns reordering off"
  - clearing the sort returns the manual order: `test_default_and_cleared_sort` and the web Sort by test
  - the sort in the page address, not saved: `test_default_and_cleared_sort` (another user gets the manual order) and the web address tests.
- AT-139 (C), project-board part:
  - the four actions off while sorted: the web Sort by test
  - Move to goes to the bottom of the destination column on both boards: `test_new_task_and_move_to_go_to_bottom`. The move route ignores the sort, so the sorted case is the same server path
  - clearing the sort shows the manual order: the web Sort by test.

These wait for later work:
- AT-96 live bullet and AT-97 live events while sorted: the live updates behind ADR-0008 (Proposed).
- AT-96 filter bullet: board filters (KX-03).
- AT-95 bullet 3 and AT-139 bullet 2, drag part: a drag to another column with a drop position.
- AT-95 bullets 5 and 6: comments, edits, assignee changes, team and project-link changes and restore do not exist yet.
- AT-95, AT-97 and AT-139 team-board parts, and the AT-97 custom-field bullets: Increment 3.

## Adversarial cases beyond the spec edge cases
1. `test_adversarial_bodies`: eight bodies that are not valid. Each gives `422`, and the row does not change. The bodies are:
   - no neighbour and no edge, and both forms together
   - an unknown edge, an unknown board and an unknown column
   - an extra `rank` field, a bad UUID and no board.
2. `test_adversarial_self_and_same_neighbours`: the same card as both neighbours, and the card as its own neighbour.
3. `test_unreadable_neighbour_counts_as_left`: a hidden card as a neighbour gives the same body as a card that does not exist (AC-08 note 12).
4. `test_adversarial_sort_values`: `sort=evil`, `sort=rank`, `dir=sideways`, `sort=manual&dir=desc`, `dir=desc` alone and a custom-field style key. Each gives `422` without the value in the body.
5. `test_adversarial_broken_cursors`: a changed byte, a cut cursor, an empty cursor, 2,000 characters, `!!!!`, `%00` and a cursor of another key. Each gives `400`, never `500`.
6. `test_cursor_bound_to_actor` and `test_cursor_bound_to_project`: a cursor reused by another user, or on another readable project.
7. `test_every_changed_byte_is_refused`: one flipped bit at every position of a sealed cursor.
8. Web: "the address %s gives manual order" with `__proto__` and `?dir=desc` alone. `boardSort.test.ts` with `toString` and `constructor`.
9. Web: "no request body holds a rank".

## Review round 1 (Codex)
- The four findings were in `web/src/useColumnPages.ts`: a late Load more answer, the 200-card reload limit, silent reload failures and a dropped `done_window`. Each has a test under AC18.
- The generalising check looked at every async path of the board for three patterns:
  - state read before an `await` and written after it
  - an `ApiResult` kind without a visible outcome
  - a field of an answer that the client drops.
- It found one more case: Move to said "The board is reloaded." before the board reload answered. `useApiData().reload()` now resolves with the kind of the newest answer, and the move message uses it. The new `Board.test.tsx` test covers it.

## Review round 2 (Codex)
- API: the reorder locked the moved task first, and the respace then wrote other task rows. Now `lock_task_rows()` locks the moved task and every task of the named column in `id` order before any write.
  - `test_lock_order` checks the order of the lock steps and that the locked IDs are the sorted IDs of the column.
  - `test_lock_statement_orders_by_id` checks the SQL: `ORDER BY task.id FOR NO KEY UPDATE`.
  - `test_cross_board_respace_does_not_deadlock` runs a project-board reorder and a team-board reorder that respace the same two tasks. Both meet at a barrier after their column locks. Both succeed, and the deadlock retry never runs.
- Web: a column answer of an older board answer changed the columns of the newer one. A new board answer now makes every pending column request stale. Two tests cover it:
  - "a reload of an older board answer does not drop a newer Done page"
  - "a late Load more answer of an older board answer changes nothing".
- Web: clearing Sort by turned reordering on for the sorted cards that were still on screen. Each board answer now keeps its order and Done scope. The AC19 tests cover the gate and the parameters of Load more.
- The generalising check looked at every pair of state from two answers. Each pair now uses the identity of the shown answer:
  - the board answer and the column pages
  - the order and the shown cards
  - the Done scope and the shown Done column
  - the cursors and the current sort.

## Review round 3 (Codex, David's decision 2026-12-07)
- Every round found another web answer that arrived out of order. One rule now replaces the per-case guards: the board runs at most one request at a time, through `useSerialQueue()`. While the queue is busy, Refresh, Move to, Load more, drag and the reorder actions are disabled.
- Finding 1 and finding 2 (a Refresh and a reorder that overtake each other): the two "waits for a pending" tests. Both end with the moved order on screen.
- Finding 3: `parseOrder()` gives manual order for an unknown direction too.
- Every request type has a test that counts the requests in flight. A focus, a sort change and a Done scope change start while the first request is held. At most one request is in flight.
- Deleted tests, because they covered only the removed guard code:
  - "a late Load more answer does not overwrite a newer reload" (round 1)
  - "a reload of an older board answer does not drop a newer Done page" (round 2)
  - "a late Load more answer of an older board answer changes nothing" (round 2)
  - "Load more sends the sort of the shown answer while another sort loads" (round 2)
  - "Load more sends the Done scope of the shown answer while another scope loads" (round 2).
- Rewritten tests, because the queue changes their timing:
  - `Board.test.tsx`: "Show older Done during a pending move keeps the all scope after the move" became "... loads the all scope after the move". The scope load now waits for the move.
  - `Board.test.tsx`: "a stalled reload after a move does not keep the move buttons disabled" is now:
    "a focus refresh waits for the reload after a move".
    Under the rule, no request overtakes a pending one.
  - `TaskForm.test.tsx`: "a failed board refresh during a pending create keeps the form" is now:
    "a failed board refresh keeps the form, and a refresh waits for a pending create".
- `useApiData.ts` and `useApiData.test.tsx` are the packet 013 versions again.
- The generalising check listed every async path of the board. Each one goes through the queue:
  - the first board load, Refresh, a window focus, a sort change and a Done scope change: a queued board load
  - Load more: a queued unit, and its column reload runs in the same unit
  - a reorder by drag or by button: a queued unit with its column reload
  - Move to: a queued unit with its board load
  - Create task: the create request runs in the queue, and the board load after it is queued.
- The team list of the Create task form is not board data. It keeps its own `useApiData` load.

## Review round 4 (Codex)
- The board kept the CSRF token of its first render. A focus check can rotate the token while the board stays mounted.
- `useBoard()` now reads the current token when each write starts.
- `App.test.tsx`: "a focus check that returns the same user keeps the draft and the board" has two new steps after the rotation:
  - a reorder, which sends `csrf-new`
  - a Move to, which sends `csrf-new`.
- With the old code, the test failed: the reorder sent `csrf-abc`. With the fix, it passes.

## Review round 5 (Codex)
- Finding 1: `TaskForm` reads the CSRF token when the create starts. `App.test.tsx`: "a create queued behind a Refresh sends the token rotated meanwhile". It failed on the old code with `csrf-abc` and passes with the fix.
- The other writes with the CSRF header:
  - Move to and reorder: in the board queue, and they read the current token since round 4
  - Create project: on the project list, not in the board queue. It sends at once
  - Sign out: in the app shell, not in the board queue. It sends at once.
- Finding 2: every board request goes through `request()` in `useBoard`. A closed board stops the unit. The tests in `BoardOrder.test.tsx` are:
  - "a reorder that answers after the board closed sends no column reload"
  - "a Load more that answers after the board closed sends no reload".
  Both failed on the round 4 code with one column reload, and pass with the fix.
- Finding 3: no code change. The spec decision log records David's decision.
- "a reload keeps every loaded card of a column with more than 200 cards" has a 20-second timeout. It took more than 5 seconds in a full run on the loaded test machine. Alone, it took about 2 seconds with and without this round's change.

## Review round 6 (Codex)
- Create task now uses the guarded board queue. The raw queue moved into `useBoard.ts` and is private there. No file outside `useBoard.ts` can call it.
- `TaskForm.test.tsx`: "a create queued behind a Refresh sends nothing after the board closes". The test checks that no POST goes out, that no refresh follows and that no sign-out handler runs.
- On dd3f1ae the test failed: the POST went out. With the fix, it passes.
- `App.test.tsx`: "a 401 while the account switch clears the browser state stops the switch" failed with the first version of the fix. A late `401` was dropped. Now a late `401` still reaches the app shell, and the test passes.

## Mutation checks
- Review round 3: with a queue that never waits, 11 tests failed, among them every in-flight test. With the controls enabled while the queue is busy, 6 tests failed.
- Review round 2: with only the moved task locked, `test_lock_order` failed and the cross-board test timed out after a deadlock retry. Without the board check, the older-board reload test failed. Without the shown-order gate, the cleared-sort test failed. With the newest order and Done scope in `fetchColumn`, both parameter tests failed.
- Review round 1: without the generation check in `loadMore`, the late Load more test failed. Without the cursor loop of the reload, both long reload tests failed. Without the kept `done_window`, both Done window tests failed.
- The fingerprint check removed from `column_page()`: `test_column_changed` failed for `move-out` and `archive`.
- The respace call removed from the reorder: `test_equal_keys_respaced` failed.
- Both changes were restored, and the tests passed again.

## Limits
- jsdom does not turn Enter or Space on a button into a click. The keyboard tests check a focusable, named `button`, then fire the click on the focused element. Browsers fire that click for Enter and Space.
- No new Playwright test (packet 016 owns the e2e suite). `make e2e-dev` ran the packet 015 smoke test against the new board markup.
