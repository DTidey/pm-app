## Summary
- Implements David's decision 2026-12-06 (packet 017 scope, Increment 2, GATE-I2 passed per DEC-37).
- The project board gets manual card order, board Sort by on standard fields and Load more.
- API:
  - `POST /api/v1/tasks/{task_id}/reorder` (KX-10, ARCHITECTURE.md 5.3). The body names the board, the column that the user saw and the new neighbours, or `to: top|bottom` of the whole column. It changes only that board's rank. It checks and changes no revision and writes no activity event. A task outside the named column gives `409 reorder_conflict` with the current card. One neighbour that left places the card next to the other. Both gone gives `409`. Equal keys are respaced and keys over 64 characters are repaired inline, under the column lock.
  - `sort` (`manual`, `task_id`, `title`, `state_entered_at`, `updated_at`) and `dir` on the board, with ties on `id` (KX-11).
  - A sealed `next_cursor` on each column and `GET /api/v1/projects/{project_id}/board/columns/{status}` for Load more (KX-04). The cursor binds the project, the column, the sort, the direction, the Done scope and the actor. A foreign cursor gives `400`. A changed loaded range or total gives `409 column_changed`.
- Web (`/projects/<project_id>`, and `/projects/<project_id>?sort=<option>&dir=<asc|desc>`):
  - drag a card onto another card of the same column (HTML drag-and-drop events, no library)
  - Move up, Move down, Move to top and Move to bottom on each card: real labelled buttons for keyboard and tap (WCAG 2.5.7)
  - Sort by and Direction in the page address. While sorted, drag and the four actions are off and the board says "Sorted by <option> — drag to reorder is off." Move to stays
  - Load more under each column with more cards, with "N of M shown".
- Review round 1 (Codex), board columns:
  - a reload follows the cursors, so a column with more than 200 loaded cards keeps all of them
  - a failed column reload shows an alert, and a message says "reloaded" only after a successful reload
  - the Done window note shows the `done_window` of the newest Done column answer
  - generalising check: Move to also says "The board is reloaded." only after the board reload worked.
- No new dependency. No migration. No change to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/` or the `e2e/` configuration.

- Review round 2 (Codex):
  - API: the reorder locks the moved task and every task row of the named column in `id` order before any write (DEC-29.4 step 4). The respace and the repair then write only locked rows
  - web: each board answer keeps its order and Done scope. Reordering is on only for cards loaded in manual order, and Load more sends the parameters that its cursor is bound to.
- Review round 3 (Codex, David's decision 2026-12-07):
  - web: one rule replaces the per-case guards of rounds 1 and 2. The board runs at most one request at a time through one serial queue in `useBoard()`
  - the queue runs board loads, Refresh, focus, sort and Done scope changes, column reloads, Load more, Move to, reorders and Create task
  - while the queue is busy, Refresh, Move to, Load more, drag and the four reorder actions are disabled. A write and its reload are one unit, and the reload reads the current board answer
  - an unknown `dir` in the address gives manual order
  - `useApiData` is the packet 013 version again, and `useMoveTask.ts`, `useReorderTask.ts` and `useColumnPages.ts` are gone. The production web code is smaller than in round 2.
- Review round 4 (Codex):
  - finding: the board kept the CSRF token of its first render. A focus check can rotate the token, and the board stays mounted. Move to and reorder then sent the old token and got `403`
  - fix: `useBoard()` reads the current token when each write starts
  - test: `App.test.tsx` rotates the token to `csrf-new`. A reorder and a Move to after the rotation send `csrf-new`. The test fails on the old code.

- Review round 6 (Codex, David's decision 2026-12-07):
  - finding: Create task used the raw board queue, so a create queued behind a Refresh still sent its POST after the board closed
  - fix: Create goes through the guarded queue. When the board closed, the create sends nothing, and the form does nothing more. The raw queue is now private to `useBoard.ts`, so no call site can bypass the guard
  - a late `401` still reaches the app shell, because it ends the session (packet 013)
  - test: a create queued behind a Refresh sends nothing after the board closes. It fails on dd3f1ae and passes with the fix.
- Review round 5 (Codex, David's decision 2026-12-07):
  - finding 1: Create task read the CSRF token at submit. A create that waits behind a Refresh now reads the current token when it starts
  - finding 2: a column reload or Load more of a closed board still ran. Every board request now goes through one check, and a closed board stops the unit
  - finding 3: accepted as the spec reading. The spec decision log and the Open Risks record it.

## Spec
- Spec: `docs/specs/017-board-order.md`
- Test plan: `docs/test-plans/017-board-order.md`
- PR draft path: `.ai/pr-description/017-board-order.md`
- Requirements covered:
  - KX-04 (C, DEC-23) and its paging guarantees (C, DEC-04), KX-10 (C), KX-11 (C, standard fields)
  - ARCHITECTURE.md 5.3 (C, DEC-31.4, with the 64-character repair length and the ICU root collation as P), the DEC-29.4 lock order
  - POL-01, POL-02, CON-01, ACT-01, AC-08 and its notes 9 to 13 and 15, AC-02, LIF-03 reorder cells
  - AT-95 (project-board parts), AT-96 (without the live and filter bullets), AT-97 (standard fields), AT-139 (project-board part).

## Acceptance Criteria
- [x] AC1: `POST /api/v1/tasks/{task_id}/reorder` places the card between two neighbours, after `before_id` only or before `after_id` only. It also places the card at the top or the bottom of the whole column. Top and bottom also pass cards that the actor cannot read and archived cards. The answer is `200` with exactly the card keys.
- [x] AC2: A reorder changes only the named board's rank. The other board keeps its order. `detail_revision`, `workflow_revision`, `scope_revision`, `updated_at` and `updated_by` stay. No activity event is written. The order stays after a reload.
- [x] AC3: An administrator, the project owner and a Contributor who can view the task reorder it. A Contributor without move authority gets `403` (Closed project, archived project, archived task) or `404` (operational task of another team, invisible project). A Portfolio viewer gets the same `404` as a missing task. Without a session the answer is `401`, and without the CSRF token `403`. On the team board, a Contributor who is not a member of the team gets `403`.
- [x] AC4: A reorder that names a column or a board without the task gives `409 reorder_conflict` with the current card. Nothing changes. One named neighbour that left the column places the card next to the other. A neighbour that the actor cannot read counts as left. All named neighbours left gives `409`. Neighbours out of order place the card after `before_id`.
- [x] AC5: Two reorders in the same column at the same moment both succeed, and the last write sets the final position. A reorder that races a move out of the named column gives `409`, and the move stays. The reorder takes the named column lock after the project row. Then it locks the moved task and the column's task rows in `id` order, before any write. Two reorders on different boards that respace the same tasks both succeed without a deadlock retry.
- [x] AC6: Equal neighbour keys are respaced in the same transaction, and the card lands at the asked place. A column with a key longer than 64 characters is rewritten in the same order with every key at most 64 characters.
- [x] AC7: The board and the column route sort each column by `manual`, `task_id`, `title` (case-insensitive), `state_entered_at` and `updated_at`. Each sort works ascending and descending, with ties on `id`. An unknown `sort` or `dir`, and `manual` with `desc`, give `422`.
- [x] AC8: Each column has `next_cursor`. The column route returns the next page. With unchanged data, paging under every sort and both Done scopes returns each card exactly once, in order. The last page has `next_cursor` `null`.
- [x] AC9: A cursor used with another project, column, sort, direction, Done scope or actor gives `400 invalid_cursor`. A cursor that is changed, cut, empty or too long also gives `400`. A changed loaded range or total gives `409 column_changed`. A first page without a cursor reloads the loaded range.
- [x] AC10: No answer, cursor or error body holds a rank key or a rank value. The tests check the exact key sets of the card, the column, the column page and the problem bodies. The cursor opens only with the key of the process. Its bytes do not show the payload.
- [x] AC11: Both new routes are in OpenAPI under `/api/v1` with their answers. They are interactive and in the route inventory. A viewer gets `403` on the column route of a visible project and `404` on an invisible or missing one.
- [x] AC12: Web: a drag onto another card of the same column sends the reorder with the right neighbours and the CSRF token. A drop in another column sends nothing. A viewer gets no draggable card and no reorder controls.
- [x] AC13: Web: Move up, Move down, Move to top and Move to bottom are labelled buttons that work by keyboard and by click. Each sends the right body. The first and last cards disable the buttons that cannot act. Success announces the reorder in the status line.
- [x] AC14: Web: after a reorder, a `409` or another failure, the client reloads every loaded card of that column, also past 200 cards. It shows the message. The board runs one request at a time, and Refresh, Move to, Load more, drag and the reorder actions are disabled while a request runs.
- [x] AC15: Web: Sort by changes the page address, reloads the board with `sort` and `dir`, and survives a page reload. An unknown address value gives manual order. While sorted, drag and the four reorder actions are off, the notice shows, and Move to stays.
- [x] AC16: Web: Load more appends the next page and updates "N of M shown". The button goes away on the last page. A `400` or `409` reloads the loaded range of the column with the message.
- [x] AC17: `README.md` lists the new routes. `CHANGELOG.md` and `log/changelog-2026-12-06.md` record the packet. The browser smoke test (`make e2e-dev`) passes.
- [x] AC18: Web: at most one board request is in flight at a time, for every request type. A Refresh and a reorder never overtake each other, and the screen ends with the moved order. A failed column reload shows an alert, and no message claims a reload that failed. The Done window note shows the Done window of the newest Done column answer.
- [x] AC19: Web: drag and the four reorder actions are on only for cards that were loaded in manual order. Load more and column reloads send the sort and the Done scope of the shown answer. An unknown sort or direction in the address gives manual order.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The reorder runs in `run_protected_write()` and checks `task.reorder` with the fresh actor. The lock order is the project row, the named column lock, then the moved task and the column's task rows in `id` order.
  - Viewers get `404` on a reorder and `403` on the column route. A neighbour that the actor cannot read gets the same answer as a missing one.
  - No rank leaves the server. The cursor holds no rank and no sort value, and it is encrypted and authenticated.
  - The cursor construction (`pm/common/sealing.py`): HMAC-SHA256 in counter mode for the key stream, then an HMAC-SHA256 tag checked with `hmac.compare_digest()` before any decryption.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make e2e-dev` (packet 015 smoke test against the new board), then `make e2e-clean`
- [x] `.github/scripts/validate_pr.py` on this draft

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- David's decision 2026-12-07: the column change check covers the loaded cards and the column total only. A later docs packet records this as a KX-04 clarification.
- A board request that never answers keeps the board busy, so Refresh and the card controls stay disabled. The browser ends such a request with a network error after its own timeout. A reload of the page also ends it.
- The cursor encryption is hand-written from standard library primitives (DEC-11: no new dependency). The construction is standard encrypt-then-MAC, and the tests flip every bit. A later packet can move to an AEAD library under its own DEC.
- The cursor key is random for each process. That is correct for one API process (DEC-28.6). A second process or replica needs a shared key setting first.
- The title sort uses the ICU collation `und-x-icu` (ARCHITECTURE.md 5.3, P). The central PostgreSQL 17 must have ICU support. The test image has it.
- The reorder locks every task row of the named column. A very long column makes this lock set large. The column lock already serialises the rank writers, so only writes without the column lock wait.
- A drag to another column with a drop position is not built. Move to keeps the bottom rule.
