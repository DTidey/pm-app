# Add team board drag and the board position

**Spec file:** `docs/specs/079-team-board-drag-position.md`  
**Spec slug:** team-board-drag-position  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-21

## Problem statement

- Packet 076 (build packet I3-02 of `docs/specs/065-increment-3-design.md`) added the team board screen. It has Move to, but no drag and no reorder controls.
- The API already has the team board paths: `POST /api/v1/tasks/{id}/reorder` and the drop of `POST /api/v1/tasks/{id}/move` accept `board: team` (packets 017 and 044).
- Back to board restores the filters and the sort. It does not restore the loaded pages or the scroll position. DEC-47.17 places this "usable position" of KX-07 in Increment 3.
- This packet is the build packets I3-03 and I3-04 of spec 065, in one PR, as the build plan allows. DEC-52.16 approves that plan. DEC-52.15 selects the session-bound memory store.
- Goal:
  - I3-03: drag, the drop position and the reorder controls on the team board, through the existing API paths with `board: team`.
  - I3-04: Back to board restores the loaded pages and the scroll position on both boards.
- Expected outcome: a Contributor member or an administrator orders cards on a team board as on a project board. A return from a task page brings back the cards and the place on the page.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KX-04 | C | `docs/requirements/01-work-management.md` | Each board has its own order. A drag to another column places the card at the drop position on the board of the drag, and at the bottom on the other board (DEC-27). A sorted drag places it at the bottom on both boards |
| KX-07 | C | `docs/requirements/01-work-management.md` | Return to board restores the usable position. The history state holds IDs and keys only (DEC-29.5) |
| KX-10 | C | `docs/requirements/01-work-management.md` | Drag within a column and the non-drag actions Move up, Move down, Move to top and Move to bottom on the team board |
| KX-11 | C | `docs/requirements/01-work-management.md` | While a sort is active, the reorder actions are off and a drag to another column sends no position |
| AC-02 | C | `docs/requirements/03-access-control.md` | A Portfolio viewer gets no drag and no reorder controls. The API answers direct requests as for a missing task |
| AC-08 | C | `docs/requirements/03-access-control.md` | Reorder needs the move authority. Move to top and Move to bottom use the whole column (note 13). A hidden neighbour counts as left (note 12, P) |
| AC-18 | C | `docs/requirements/03-access-control.md` | A team board drop and reorder need the team board. A restricted project task stays hidden from a member without access |
| AC-28 | C | `docs/requirements/03-access-control.md` | The reorder and the move use the existing protected write paths. This packet changes no server code |
| AC-29 rule 7 | C | `docs/requirements/03-access-control.md` | Sign-out, an account switch and a session end clear the position store with the other page memory |
| DEC-29.5 | C | `docs/requirements/07-decision-register.md` | The history state gets a random key only, no count, no offset and no card ID |
| DEC-47.17 | C | `docs/requirements/07-decision-register.md` | Increment 3 delivers the KX-07 usable position |
| DEC-52.15 | C | `docs/requirements/07-decision-register.md` | Option A: a session-bound memory store in the tab. A reload loses the position |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | The build packets I3-03 and I3-04 of spec 065 |

Acceptance tests (06 and 03): AT-95 (team board parts), AT-139 (team board), AT-92 (team board, C part and P part). The KX-07 usable position has no AT-nn.

## Scope

In scope:

- I3-03, web:
  - `boardApi.ts`: `reorderTask()` and `moveTask()` take the board kind. A team board sends `board: team`.
  - `useBoard.ts`: each reorder and move sends the kind of its board target.
  - `Board.tsx`: the team board passes drag and the reorder controls, as the project board does. The packet 076 `draggable` switch goes.
- I3-03, tests: pytest of the existing `board: team` paths, with and without an active sort. Vitest and Playwright on the team board.
- I3-04, web:
  - `boardPosition.ts` (new): the position store, the key and the scroll capture and restore.
  - `App.tsx`: the store lives next to the text memory in `Screen`.
  - `Board.tsx`, `useBoard.ts`, `BoardColumn.tsx`: save on the way to a task page, restore on a return.
  - `route.ts`, `TaskDetail.tsx`: the optional `position` key in the board return states.
- I3-04, tests: Vitest for each rule and Playwright for Back to board.

Out of scope / non-goals:

- I3-05: the live team board. The team board subscribes to no topic.
- API changes, migrations and new dependencies.
- Comments, bulk actions, custom fields and the worker.
- Changes to the requirement documents, the register and spec 065. "Follow-ups" lists the needed document changes.
- The packet 076 follow-ups.

## Assumptions

- The API paths of packets 017 and 044 stay as they are on main at `0e34840`. Their `board: team` checks (AC-18 through `authorize_team_board()`) stay the server authority.
- Spec 065, section h, is P (DEC-52.16) except the C rules that it cites. This packet keeps its design, with the one detail that "Decision log" names.
- The page scrolls as a whole. The board columns have no scroll area of their own (`web/src/styles/index.css`).

## Proposed behavior / API

### Public interface

- No new route and no new request field. The client now sends `board: "team"` on a team board in:
  - `POST /api/v1/tasks/{id}/reorder`: `{ board, column, before_id | after_id | to }`
  - `POST /api/v1/tasks/{id}/move`: `drop: { board, before_id | after_id | to }`
- The history state of a board return gets one optional field, `position`. It is a key of 20 random lower-case letters. It is no count and no offset.

### Inputs / outputs

Team board order (I3-03). The rules of the project board apply without change:

- Drag within a column sends one reorder with the column and the neighbours that the user saw (KX-10).
- Drag to another column sends one move with the drop position on the team board (KX-04, DEC-27). The server places the card at the bottom of the destination column on the project board.
- A drop on an empty column sends the move with no position. The card goes to the bottom on both boards.
- Move up, Move down, Move to top and Move to bottom work by keyboard and by tap. Move to top and Move to bottom name the column edge, so the server uses the whole column (AC-08 note 13).
- With an active sort, the reorder controls are off. A drop in the same column sends nothing. A drop in another column sends no position (KX-11).
- A Portfolio viewer gets no drag and no reorder controls (AC-02).
- A failed reorder shows its reason and reloads the column, as on the project board.

KX-07 usable position (I3-04), for both boards:

- When the user opens a task from the board, the board saves the position of the visit in the store:
  - the number of loaded cards of each column
  - the first card in the viewport, with its distance from the top of the viewport
  - the scroll offset of the page.
- The key of the visit is in the board entry and in the task page entry of the history. Back to board and the browser Back button bring it back.
- The store keeps at most 20 visits. The oldest visit goes first.
- On a return with a stored visit:
  - the board read gives the first page of each column, as before
  - each column with fewer cards than its count reads its first `count` cards again on the column route.
  - that read uses `limit` up to 200 (`MAX_LIMIT`), then the next pages (`fetchRange()` of packet 017)
  - the board applies the extended answer once, so the page does not shrink and grow again
  - the page then scrolls the anchor card back to its place, or to the stored offset when the anchor card is gone.
- A count of 0, or a count within the first page, sends no column request. So no request has `limit=0`.
- Every full load of the return view extends the columns in the same way, for example the reload after a move. A filter, sort or Done change ends the restore.
- A return without a stored visit opens the board at the top with its filters and sort. Examples are a reload, an unknown key and a key that is not 20 letters.

### Examples

- A team board user drags T-1 onto T-12 in In Progress. The client sends `drop: { board: "team", before_id: <T-11>, after_id: <T-12> }`.
- A user loads 100 To Do cards, scrolls down and opens T-55. Back to board reads `columns/todo?...&limit=100` and shows T-55 at the same place in the viewport.

## Acceptance criteria

- AC1: On a team board, a drag within a column sends one reorder with `board: team`, the column and the neighbours that the column showed. The column reloads in the server order (KX-10, AT-95 bullet 1).
- AC2: On a team board without an active sort, a drag to another column sends one move with `drop.board: team`. The drop target is a card or the column area. The move holds the neighbours of the drop. A drop on an empty column sends no position (KX-04, DEC-27, AT-95 bullet 3).
- AC3: A writer gets Move up, Move down, Move to top and Move to bottom on each team board card. They work by keyboard and send `board: team`. Move to top and Move to bottom send the column edge (KX-10, AC-08 note 13).
- AC4: With an active sort on a team board (KX-11, AT-139):
  - the reorder controls are off
  - a drop in the same column sends nothing
  - a drop in another column sends no position
  - clearing the sort shows the manual order with the moved card at the bottom.
- AC5: A Portfolio viewer gets no drag and no reorder controls on a team board. A reorder that the server answers with 409, 403 or 404 shows its reason and reloads the column (AT-92).
- AC6: API tests through the team board read routes show for `board: team`:
  - a team reorder changes only the team board. A project reorder changes only the project board. Both stay after a reload (AT-95 bullets 1 and 7)
  - a team drop places the card on the team board and at the bottom of the project board column (AT-95 bullet 3)
  - a move without a position goes to the bottom on both boards, and the sorted team board shows the sort (AT-139)
  - a Portfolio viewer's direct requests get the answer of a missing task, and no order changes (AT-92, C part)
  - a reorder of hidden cards by a granted Contributor leaves no sign for a member without access (AT-92, C part)
  - a hidden neighbour gets the same answer as a missing card (AT-92, P part).
- AC7: Opening a task from either board saves the counts, the anchor card and the scroll offset in the session-bound store. The store keeps the 20 newest visits. The history state holds the board ID, the query and the random key only (DEC-29.5).
- AC8: Back to board and the browser Back button on either board load each column up to its saved count (KX-07, DEC-47.17):
  - `limit` is equal to the count up to 200, then the next pages follow
  - then the anchor card goes back to its place, or the page goes to the stored offset.
- AC9: A saved count of 0 or a count within the first page sends no column request. No request has `limit=0` (spec 065, section h).
- AC10: A return with no stored visit opens the board at the top with its first page, its filters and its sort. This includes a reload, an unknown key, a key in the wrong form and a board visit with no return state.
- AC11: The store follows the session purge rules. Sign-out, an account switch and a session end drop it. A history entry with an old key then restores nothing for the next user (AC-29 rule 7).
- AC12: The project board keeps its behaviour, except the KX-07 usable position. The existing tests pass. The PR names each changed test and why.
- AC13: A Playwright test on the throwaway e2e stack covers these cases:
  - team board drag and the keyboard reorder controls
  - the sorted drop
  - Back to board with the loaded pages and the scroll position.

## Security considerations

- Authorisation: no server change. The server checks every reorder and drop as before: the move authority (AC-08), the team board for `board: team` (AC-18, `authorize_team_board()`) and the protected write (AC-28). The client controls are presentation only.
- Non-disclosure: the client sends only the IDs of cards that it shows. A hidden neighbour gets the answer of a missing card (AC-08 note 12). The API tests check that a hidden reorder leaves no sign for a member without access (AT-92).
- Browser state:
  - The history state gets one random key of letters. It holds no count, no offset, no card ID, no title and no text (DEC-29.5, AC-29 rule 10).
  - The position lives in page memory only, never in `localStorage` or `sessionStorage`.
  - The store sits in `Screen`, whose key holds the user, the access generation and the session epoch. Sign-out, an account switch and a session end therefore drop it (AC-29 rule 7).
  - The key comes from `crypto.getRandomValues()`. A crafted key only reads an entry of the same store, and it passes a strict form check.
- Denial of service: the restore reads only the counts that the user loaded before. The column route keeps its limit of 200 for each request.
- No new dependency, no migration, no secret.

## Edge cases

- The anchor card left the board, for example after a move by another user. The page goes to the stored offset.
- A column holds fewer cards than its count now. `fetchRange()` stops at the last page.
- A column changes between two pages of the restore (DEC-40 `409`). `fetchRange()` reads the range again once. A second failure keeps the first page and shows the reload alert.
- A board read or a column read of the restore is denied (403 or 404). The board shows the denial, and the restore ends.
- A narrow viewport shows one column. An anchor card in another column is not on the page, so the page goes to the stored offset.
- A drag of a card that changed during the drag sends nothing and says why (packet 044).

## Test guidance

- AC1-AC5: `web/src/TeamBoardOrder.test.tsx`, `web/src/TeamBoard.test.tsx`.
- AC6: `api/tests/test_team_board_order_api.py`.
- AC7-AC10: `web/src/BoardPosition.test.tsx`.
- AC11: `web/src/App.test.tsx`, "KX-07 usable position: Back restores the loaded pages, and an account switch drops them".
- AC12: the full Vitest and pytest runs. The PR lists the changed tests.
- AC13: `e2e/tests/team-board-order.spec.ts`, Playwright project `team-board-order`.
- Adversarial cases beyond the edge cases:
  - a drop of foreign data on the team board sends nothing
  - a key of another visit, and a key that is not 20 letters, restore nothing
  - a history entry with the key of user A restores nothing for user B
  - Move to top on the team board places the card above a hidden card (AC-08 note 13)
  - a team reorder that names the wrong column gets 409, and neither board changes.

## Follow-ups

- ARCHITECTURE.md, section 6.6 "Browser state": the session-bound position store (spec 065, "Follow-ups", DEC-52.15). The later docs packet makes this change.
- Spec 065, section h: the restore extends each full load of the return view, not only the first read. A docs packet can record this detail.

## Decision log

- 2026-12-21: One packet for I3-03 and I3-04, as the build plan of spec 065 allows ("With I3-04").
- 2026-12-21: The restore runs inside the board load. The board read gives the first page, then only the columns with a higher count read again. Reason: the board read gives the header and the Done window. The extended answer applies once, so the page height does not jump.
- 2026-12-21: Each full load of the return view keeps the restore, not only the first one. Reason: without it, a move or a focus load drops the restored pages at once. A view change ends it.
- 2026-12-21: The key is 20 random lower-case letters. Reason: it names no record. It holds no digit, so no test of the history state confuses it with a count.
- 2026-12-21: The position is saved when the user opens a task, not on every scroll. Reason: the history entries of a task page are the only way back to a board visit.
