# Test Plan: team-board-drag-position

Path: `docs/test-plans/079-team-board-drag-position.md`

## What changed

- `web/src/boardApi.ts`, `web/src/useBoard.ts`: the reorder and the drop send the board kind of the board target.
- `web/src/Board.tsx`: drag and the reorder controls on the team board. The position of the visit is saved on the way to a task page and restored on a return.
- `web/src/boardPosition.ts` (new): the session-bound position store, the key, the capture and the scroll restore.
- `web/src/useBoard.ts`: a full load of the return view extends each column to its saved count before it applies.
- `web/src/route.ts`, `web/src/TaskDetail.tsx`: the optional `position` key of the board return states.
- `web/src/BoardColumn.tsx`: a `data-card-id` attribute on each card, the anchor of the scroll restore.
- `web/src/App.tsx`: the store sits in `Screen` next to the text memory.
- `e2e/tests/team-board-order.spec.ts` (new) and the Playwright project `team-board-order`.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-95, bullet 1 (team board) | A reorder on the team board does not change the project board, and the reverse | pytest, Vitest, Playwright | `test_at95_team_reorder_keeps_project_order`. "AT-95: a drag within a team board column reorders on the team board". `team-board-order.spec.ts`, step "AT-95: a drag within To Do reorders the team board" |
| AT-95, bullet 3 (drag on a team board) | The drop position on the team board, the bottom on the project board | pytest, Vitest, Playwright | `test_at95_team_drag_places_at_drop`, `test_at95_operational_drop_on_team_board`. "AT-95: a drop %s of another team board column sends the team drop position" (2 cases). Playwright step "AT-95: a drag to a card of In Progress places the card at the drop position" |
| AT-95, bullet 7 (team board) | Every order stays after a reload | pytest, Playwright | `test_at95_team_reorder_keeps_project_order`, `test_at95_team_drag_places_at_drop` (reads of another user). The Playwright step above reloads the page |
| AT-139 (team board) | Reorder actions off while sorted. A drag to another column goes to the bottom on both boards. Clearing the sort shows the manual order | pytest, Vitest, Playwright | `test_at139_sorted_team_drop_goes_to_bottom`, `test_at139_sorted_team_column_ignores_manual_order`. "AT-139: a sorted team board has no reorder controls and drops send no position", "AT-139: clearing the sort on the team board shows the manual order with the controls". Playwright step "AT-139: with Sort by the reorder controls are off and a drop goes to the bottom" |
| AT-92 (team board, C part) | A Portfolio viewer's direct requests are denied. A hidden reorder leaves no sign | pytest, Vitest | `test_at92_viewer_direct_team_requests_denied`, `test_at92_hidden_reorder_leaves_no_sign`. "AT-92: a Portfolio viewer gets no drag and no reorder controls on a team board" |
| AT-92 (team board, P part) | A hidden neighbour gets the answer of a missing card | pytest, Vitest | `test_at92_hidden_neighbour_same_as_missing`. "AT-92: a team board reorder answered with %i shows its reason and reloads" (409, 403, 404) |
| KX-07 usable position (DEC-47.17) | No AT-nn names it | Vitest, Playwright | `BoardPosition.test.tsx` (every test name starts with "KX-07 usable position"). The App test of AC11. `team-board-order.spec.ts`, "KX-07 usable position: Back to board restores the loaded pages and the scroll position" |

The live part of AT-92 ("receives no live event") belongs to I3-05.

## Acceptance criteria coverage

- AC1: `TeamBoardOrder.test.tsx` "AT-95: a drag within a team board column reorders on the team board". Playwright step "AT-95: a drag within To Do reorders the team board".
- AC2:
  - `TeamBoardOrder.test.tsx` "AT-95: a drop %s of another team board column sends the team drop position" (2 cases).
  - `TeamBoardOrder.test.tsx` "a drop in an empty team board column sends the move with no position".
  - Playwright step "AT-95: a drag to a card of In Progress ...".
- AC3: `TeamBoardOrder.test.tsx` "KX-10: %s by keyboard reorders on the team board" (Up, Down, Top, Bottom). `TeamBoard.test.tsx` "a team board card is draggable and has the reorder controls". Playwright step "KX-10: Move to top by keyboard sends board team and the whole-column edge".
- AC4:
  - `TeamBoardOrder.test.tsx` "AT-139: a sorted team board has no reorder controls and drops send no position".
  - `TeamBoardOrder.test.tsx` "AT-139: clearing the sort on the team board shows the manual order with the controls".
  - Playwright step "AT-139: ...".
- AC5:
  - `TeamBoardOrder.test.tsx` "AT-92: a Portfolio viewer gets no drag and no reorder controls on a team board".
  - `TeamBoardOrder.test.tsx` "AT-92: a team board reorder answered with %i shows its reason and reloads".
- AC6: `api/tests/test_team_board_order_api.py`, all ten tests.
- AC7: `BoardPosition.test.tsx` "KX-07 usable position: the store keeps the 20 newest board visits", "... the key is 20 random letters with no number", "... opening a task from the %s stores the position, not in the history state" (both boards).
- AC8: `BoardPosition.test.tsx` "... Back to the %s loads each column up to its count and scrolls to the anchor" (both boards), "... a count above 200 on the %s reads 200 cards, then the next page" (both boards), "... an anchor that left the board gives the stored offset". Playwright "KX-07 usable position: ...", steps "Back to board link" and "browser Back".
- AC9: `BoardPosition.test.tsx` "... a saved count of 0 on the %s sends no column request" (both boards).
- AC10: `BoardPosition.test.tsx` "... %s opens the board at the top" (empty store, key of another visit, key in the wrong form), "... a new visit with no return state restores nothing". Playwright step "a reload loses the position".
- AC11: `App.test.tsx` "KX-07 usable position: Back restores the loaded pages, and an account switch drops them".
- AC12: the full Vitest run. Changed tests:
  - `Board.test.tsx` "cards show assignees and open the task through the title": the expected state also holds the random key.
  - `BoardFilters.test.tsx` "opening a task marks the board entry with the sort and the filter keys": the same.
  - `BoardNarrow.test.tsx` "Enter on a reorder action and on the task link works on the narrow view": the same.
  - `TeamBoard.test.tsx` "a card link carries the team board return state with the sort and filter keys": the same.
  - `TeamBoard.test.tsx` "a team board card is not draggable and has no reorder controls" changes. I3-03 reverses the packet 076 rule.
  - Its new name is "a team board card is draggable and has the reorder controls".
- AC13: `e2e/tests/team-board-order.spec.ts`, Playwright project `team-board-order`, run with `flock /dev/shm/pm-e2e.lock make e2e-dev`.

## Edge cases

- From spec:
  - The anchor card left the board: "an anchor that left the board gives the stored offset".
  - A column with fewer cards than its count: `fetchRange()` stops at the last page. The packet 017 tests cover it.
  - A column change between two pages: the packet 017 `columnRange` tests cover the retry.
  - A denied read during the restore: `extend()` returns the denial, and the board shows it. The packet 029 denial tests cover the board side.
  - A narrow viewport: the fallback to the stored offset is the same path as the anchor test.
  - A card that changed during the drag: "a team board card that changed during the drag sends nothing and says why".
- Additional adversarial cases:
  - "a drop of foreign data on the team board sends nothing".
  - "... %s opens the board at the top" with a key of another visit and a key in the wrong form.
  - The App test: a history entry with the key of user A restores nothing for user B.
  - `test_move_to_top_uses_whole_team_column`: Move to top places the card above a hidden card, and the answer holds no rank.
  - `test_team_reorder_in_wrong_column`: 409 with the current card, and neither board changes.

## Notes

- Commands:
  - `UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_team_board_order_api.py -q`
  - `npm --prefix web test -- src/TeamBoardOrder.test.tsx src/BoardPosition.test.tsx`
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`
- The API tests read the boards through the team board routes of packet 075, so they show what a user sees.
