# Add manual card order, board Sort by and Load more to the project board

**Spec file:** `docs/specs/017-board-order.md`  
**Spec slug:** board-order  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-06

## Problem statement
- Problem: packets 012 (API) and 013 (web) built the demo slice. Both left three gaps on the project board:
  - manual reorder (KX-10), with drag and the four non-drag actions
  - Load more for each column and the paging guarantees (KX-04)
  - board Sort by (KX-11).
- ARCHITECTURE.md 5.3 says: "The reorder endpoint, drag drop positions and Load more for each column (KX-04) also come in Increment 2."
- Decision: David's decision 2026-12-06 (packet 017 scope, Increment 2, GATE-I2 passed per DEC-37).
- Goal:
  - A Contributor can put a card in a new place in its column on the project board. The Contributor can drag the card, or use Move up, Move down, Move to top and Move to bottom by keyboard or by tap.
  - Each column loads 50 cards and offers Load more. Paging never repeats or misses a card when the data does not change. When the column changes, the server tells the client, and the client reloads the column.
  - A user can sort the board by task ID, title, time entered the current column or last updated, in either direction. The sort is in the page address only.
- Affected area:
  - `pm.modules.tasks`: the reorder route, the reorder service and the rank helpers
  - `pm.modules.boards`: the sort options, the column cursor and the column route
  - `pm.common.sealing`: the sealed (encrypted and authenticated) cursor
  - `pm.policy.actions`: the action `task.reorder`
  - `web/src`: the board, its columns, the Sort by control, Load more and the reorder controls
  - the tests, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-06.md`.
- Expected outcome: on the project board, a Contributor reorders cards with the mouse or with the keyboard. A reload keeps the order. Load more shows every card once. Sort by changes the order, and the address keeps it.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| David's decision 2026-12-06 (packet 017 scope, Increment 2, GATE-I2 passed per DEC-37) | To record | This spec | Build manual order, Load more and Sort by on standard fields for the project board |
| KX-04 | C (DEC-23) | 01-work-management.md, section 9.1 | "Load 50 cards per column initially, with Load more and the total matching count." Each board has its own manual order. New tasks and Move to keep their packet 012 rules. Reorder writes change no other board. Refer to "Follow-ups" for drag drop positions across columns |
| KX-04 paging guarantees | C (DEC-04) | 01-work-management.md, section 9.1 | "A page request is bound to the board, the column, the filters and the sort that the user sees." Unchanged data gives each card once. A changed column gives a signal, and the client reloads the loaded range. There are no filters yet, so the filter binding has nothing to bind |
| KX-10 | C (DEC-23) | 01-work-management.md, section 9.3 | Drag within a column. Move up, Move down, Move to top and Move to bottom by keyboard and by tap. AC-08 authority. A narrow operation that names the intended board and column. The neighbour rules. Last write wins. No task activity. Top and bottom act on the whole column. "Other viewers see the new order live (RT-01)" waits. Filtered neighbours wait, because there are no filters |
| KX-11 | C (DEC-24) | 01-work-management.md, section 9.3 | Manual order (default), task ID, title, time entered the current column and last updated. Ascending or descending. Empty values last. The sort is in the page address only. Reorder controls and drag are off while a sort is active, with the notice "Sorted by <field> — drag to reorder is off". Move to stays available. Custom fields wait |
| Reorder card row | C (DEC-31.4) | 01-work-management.md, section 8 table | The request names the board, the intended column and the neighbours, or Move to top or bottom. No workflow or detail revision check |
| LIF-03 reorder cells | C (LIF-03, DEC-37.3) | 01-work-management.md, section 11.1 | Manual reorder is denied for a Closed project, an archived project and an archived task |
| ARCHITECTURE.md 5.3 | C (DEC-31.4) / P | docs/ARCHITECTURE.md | C: the reorder endpoint, the intended column, the narrow operation, last write wins and the lock order. C: the neighbour rules, the equal-key respace, top and bottom on the whole column and server-only ranks. C: the sort parameters, empty values last, ties on `id`, the per-column keyset pagination and the encrypted and authenticated cursor. P: the 64-character repair length and the ICU root collation. The repair runs inline, not as a nightly job (refer to "Decision log") |
| ARCHITECTURE.md 4.5, lock order | C (DEC-29.4) | docs/ARCHITECTURE.md | `disclosure_revision`, the project row, the board column lock, then the task row. Retry 3 times, then `503` |
| POL-01, POL-02 | C | ARCHITECTURE.md 4.5 | Every new read uses `visible_projects()` and `visible_tasks()`. The reorder runs in `run_protected_write()` and calls `authorize()` with the fresh actor. Deny by default |
| CON-01 | C | ARCHITECTURE.md 5.4 | The reorder does not check or change `detail_revision`, `workflow_revision` or `scope_revision` |
| ACT-01 | C | 01-work-management.md, section 10.1 | A reorder writes no activity event (KX-10) |
| AC-08 | C | 03-access-control.md, section 2 | A reorder needs the move authority: a Contributor or administrator who can view the task |
| AC-08 notes 9, 10, 11, 13, 15 | C | 03-access-control.md, section 2.6 | A reorder is a card move for authority. AC-17 for operational tasks, AC-18 on team boards. Viewers cannot reorder. No response shows hidden cards or ranks. Sort by needs only board read access |
| AC-08 note 12 | P | 03-access-control.md, section 2.6 | A neighbour that the actor cannot read counts as a neighbour that left the column. The answer is the same as for a missing card |
| AC-02 | C | 03-access-control.md, section 2 | A Portfolio viewer gets `404` on a reorder and `403` on the column route |
| AT-95 | C | 06-delivery-and-acceptance.md, section 5.13 | Project-board parts that exist now: per-board order, new task at the bottom, Move to at the bottom, the order stays after a reload. Refer to "Follow-ups" |
| AT-96 | C | 06-delivery-and-acceptance.md, section 5.13 | Every bullet except live propagation and the filter bullet |
| AT-97 | C | 06-delivery-and-acceptance.md, section 5.13 | The standard-field bullets. Custom-field bullets wait for Increment 3 |
| AT-139 | C | 06-delivery-and-acceptance.md, section 5.14 | Project-board part: reorder actions off while sorted, Move to goes to the bottom on both boards, clearing the sort shows the manual order |
| DEC-29.5 | C | 07-decision-register.md | `Cache-Control: no-store` on every new response. The page address holds only IDs and sort keys |
| DEC-11 | C | 07-decision-register.md | No new dependency |

This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## Scope
In scope:
- `POST /api/v1/tasks/{task_id}/reorder` (ARCHITECTURE.md 5.3, "Reorder endpoint").
- The inline rank repair of a column with keys longer than 64 characters.
- `sort` and `dir` on `GET /api/v1/projects/{project_id}/board`, and `next_cursor` on each column.
- `GET /api/v1/projects/{project_id}/board/columns/{status}`: one column page, the next page with a cursor, or a reload of the loaded range.
- The sealed cursor in `pm.common.sealing`, with Python standard library primitives only.
- The action `task.reorder` in `pm.policy.actions`.
- Web, project board only:
  - drag within a column
  - Move up, Move down, Move to top and Move to bottom
  - Sort by in the page address, with the sort notice
  - Load more.
- Tests for each role and relation, concurrency, the neighbour rules, the repair, paging and the cursor binding. Web tests for both the drag path and the keyboard path.
- README, CHANGELOG and the log.

Out of scope / non-goals. "Follow-ups" names the C rules that each item touches.
- Live updates: RT-01, RT-02, RT-07, the outbox, SSE, WebSocket, PostgreSQL `LISTEN/NOTIFY` and the live hub. This includes the live bullets of AT-96 and AT-97. ADR-0008 is still Proposed. The reorder writes no outbox event, because no outbox and no consumer exist.
- Board filters (KX-03), search, My tasks, task detail and its edit screen, assignees, comments, notifications, risks and issues, progress updates and RAG.
- Custom fields, including CF-15 and every custom-field Sort by option.
- Team boards and a team board route. The reorder endpoint accepts `board: team`, because ARCHITECTURE.md 5.3 defines that body. No route reads a team board.
- Drag to another column with a drop position. The move route has no position. Move to keeps the bottom rule.
- A rank-repair job, a scheduler, a Procrastinate job or a worker process.
- Administration screens (parallel packet 018), task and project edit, archive, restore, grant and owner management, and Okta.
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.
- Any new runtime or development dependency. This includes `dnd-kit` (refer to "Decision log").
- Changes to `.github/`, to `e2e/` configuration files and to `.github/dependabot.yml`.
- A database migration. The rank columns, their `COLLATE "C"` and the board indexes exist since revision `0004`.

## Assumptions
- `before_id` names the card that comes directly before the moved card after the reorder. `after_id` names the card that comes directly after it. "Before" means higher up in the column.
- A neighbour is "in the column" when all of these are true:
  - the fresh actor can read it
  - it is not archived
  - it is on the same board scope
  - it has the named workflow state.
- Any other neighbour has "left the column". This includes a neighbour that the actor cannot read (AC-08 note 12, P).
- When both named neighbours are in the column but `before_id` does not come before `after_id`, the view of the client is stale. The server then places the card directly after `before_id`. KX-10 asks that both concurrent reorders succeed, so this case is not a `409`.
- A reorder is not a task edit. It does not change `updated_at` or `updated_by`. "Last updated" (KX-11) therefore does not change after a reorder.
- With the current task table, no standard sort option can give an empty value. `display_number`, `title`, `state_entered_at` and `updated_at` are `NOT NULL`. The project rank is `NOT NULL` for every project task. The ordering still puts empty values last, so a later nullable sort key obeys KX-11.
- "Case-insensitive" for the title sort means `lower(title)` compared with the ICU root collation `und-x-icu` (ARCHITECTURE.md 5.3, P). Titles that differ only in letter case are equal and break the tie on `id`.
- The first release has one API replica with one Uvicorn worker process (DEC-28.6, C). The cursor key is random for each process. A restart makes old cursors invalid, and the client reloads the column (the `400` path).
- `dir` applies to the sort options other than manual order. Manual order has one direction. `sort=manual&dir=desc` gives `422`.
- While a sort is active, the server still accepts a reorder. KX-11 is a rule for the client. The server keeps the rank columns correct at all times, so it needs no "sort active" flag.

## Proposed behavior / API
### Public interface
- `pm.modules.tasks`:
  - `enums.py`: `Board` (`project`, `team`) moves here from `ranks.py`, so the schemas can use it. `ranks.Board` stays the same object.
  - `schemas.py`: `TaskReorder` and `ReorderEdge` (`top`, `bottom`).
  - `ranks.py`: `RANK_REPAIR_LENGTH`, `rank_of()`, `edge_rank()`, `next_rank()`, `previous_rank()`, `respace_run()`, `needs_repair()` and `repair_column()`, next to `Column`, `lock_columns()` and `bottom_rank()`.
  - `reorder.py`: `reorder_task()`, the service of the reorder.
  - `errors.py`: `ReorderConflictError`.
  - `router.py`: `POST /api/v1/tasks/{task_id}/reorder`.
- `pm.modules.boards`:
  - `schemas.py`: `BoardSort`, `SortDirection`, `BoardOrder`, `ColumnPage`. `BoardColumn` gains `next_cursor`.
  - `sorting.py`: the sort key of each option and the keyset predicate.
  - `paging.py`: the cursor content, its binding and the fingerprint of the loaded range.
  - `service.py`: the board with `sort` and `dir`, and `column_page()`.
  - `errors.py`: `ColumnChangedError`.
  - `router.py`: the new parameters and `GET /api/v1/projects/{project_id}/board/columns/{status}`.
- `pm.common.sealing`: `CursorSealer` with `seal()` and `open()`.
- `pm.common.problems`: `REORDER_CONFLICT` (409) and `COLUMN_CHANGED` (409).
- `pm.policy.actions`: `Action.TASK_REORDER`.
- `pm.main`: the exception handlers and `app.state.cursor_sealer`.
- `web/src`: `Board.tsx`, `BoardColumn.tsx`, `boardApi.ts`, `route.ts`, and the new `ReorderControls.tsx`, `SortControl.tsx`, `boardSort.ts`, `placement.ts`, `columnRange.ts` and `useBoard.ts`. `TaskForm.tsx` takes the guarded board queue. Review round 6 moved the queue of `serialQueue.ts` into `useBoard.ts`, where it is private. Review round 3 removed `useMoveTask.ts`, which `useBoard.ts` replaces.

### Policy (POL-01, POL-02)
- `task.reorder` has its own action name. Its rule is the `task.move` rule:
  - an enabled Contributor or administrator
  - a task without its own archive flag
  - an open project (LIF-01, LIF-02, LIF-03), or for an operational task, membership of the team or the administrator role (AC-17).
- Reason for a separate name: AC-08 note 9 makes a reorder a card move "for authority purposes". The rules are the same today. A separate name keeps each write traceable and lets a later rule change touch one action.
- For `board: team`, the reorder also needs `team.board.read` on the responsible team (AC-08 note 10, AC-18).

### Reorder endpoint
`POST /api/v1/tasks/{task_id}/reorder`. The CSRF middleware checks it. The route is interactive.

Body (`TaskReorder`, extra fields refused), one of two forms:
- `{"board": "project"|"team", "column": "<state>", "before_id"?: "<uuid>", "after_id"?: "<uuid>"}` with at least one neighbour
- `{"board": "project"|"team", "column": "<state>", "to": "top"|"bottom"}`.

The body gives `422` when:
- it has no neighbour and no `to`
- it has `to` together with a neighbour
- `before_id` equals `after_id`
- a field is unknown or a value is not valid.

A neighbour that is the task itself gives `422 invalid_reference`.

The service runs in `run_protected_write()`. In order, it:
1. reads the task with the fresh actor, without a lock. A missing or unreadable task gives `404` (also every task for a Portfolio viewer)
2. locks the project row `FOR SHARE` with `lock_projects()`, for a project task
3. takes the advisory lock of the named column with `lock_columns()`. The project board column scope is the task's project. The team board column scope is the task's team. A reorder touches one column of one board, so it takes one column lock
4. locks the task rows `FOR NO KEY UPDATE` with `lock_task_rows()`, in one statement ordered by `id`. The rows are the moved task and every task of the named column, also archived tasks and tasks that the actor cannot read. Then it reads the task again with the fresh actor. An unreadable task gives `404`. A changed project or team since step 1 gives `409`
5. calls `authorize(fresh, "task.reorder", record)`. A denial gives `403`. For `board: team`, it also checks `team.board.read`
6. checks the intended column: the task must be on the named board and in the named column. If not, the answer is `409 reorder_conflict` with the current card
7. computes the new rank and writes it to the named board's rank column only.

New rank:
- `to: top`: a key before the first key of the whole column. `to: bottom`: a key after the last key of the whole column. The whole column includes archived tasks and tasks that the actor cannot read.
- With neighbours: the server keeps only the named neighbours that are in the column.
  - None is left: `409 reorder_conflict` with the current card. The client reloads the column.
  - Before the computation, the server respaces each run of equal keys at a neighbour's key. The first task of the run, in `id` order, keeps the key. The other tasks get new keys between that key and the next larger key of the column.
  - Both in order: a key between the two keys.
  - `before_id` only, or both but out of order: a key between `before_id` and the next key of the whole column.
  - `after_id` only: a key between the previous key of the whole column and `after_id`.
- Rank repair: the new key or the longest key of the column can have more than `RANK_REPAIR_LENGTH` (64) characters. Then the server rewrites every key of the column in the current `(rank, id)` order, with the moved card at its new place. The keys come from `generate_n_keys_between(None, None, n)`. The visible order does not change.
- The respace and the repair update other rows of the column. Step 4 locked each of these rows first, in `id` order (DEC-29.4 step 4). No row is written before it is locked.
- Review round 2: the reorder locks the whole column, not only the rows that it writes. Which rows the respace and the repair write depends on keys. Every rank writer of the column (create, move, reorder) takes the column lock. So the row locks wait only for writes without that column lock. Each row is locked once, in the mode of the later `UPDATE`, so no lock is upgraded.

The reorder:
- does not check or change `detail_revision`, `workflow_revision`, `scope_revision`, `updated_at` or `updated_by` (CON-01)
- changes only the rank column of the named board. The other board keeps its order (KX-04)
- writes no activity event (ACT-01, KX-10) and no outbox event.

Answers:
- `200` with the `TaskCard` of the task (exactly the packet 012 card keys).
- `401` without a session, `403 csrf_rejected` without the CSRF token.
- `403 forbidden` when `task.reorder` or `team.board.read` denies.
- `404 not_found` for a missing or unreadable task. The status, body and headers are the same.
- `409 reorder_conflict`: `{"type": "reorder_conflict", "title": "The card moved. Reload the column and try again.", "status": 409, "current": <TaskCard>}`. `current` is the card as the actor sees it now. Its `status` is the current column.
- `422` for a body that is not valid, and `422 invalid_reference` for a card that names itself.
- `503 write_conflict_retry` after 3 retries of a deadlock or a lock timeout.

### Board Sort by and paging
`GET /api/v1/projects/{project_id}/board?done=recent|all&limit=&sort=&dir=`:
- `sort`: `manual` (default), `task_id`, `title`, `state_entered_at` or `updated_at`. Any other value gives `422`.
- `dir`: `asc` (default) or `desc`. `manual` with `desc` gives `422`.
- Each column has `status`, `items`, `total` and `next_cursor`. `next_cursor` is `null` when the column has no more cards.

Column order (ARCHITECTURE.md 5.3):

| `sort` | Sort key | Ties |
|---|---|---|
| `manual` | `project_board_rank` (`COLLATE "C"`) | `id` |
| `task_id` | `display_number` | `id` |
| `title` | `lower(title)` with `COLLATE "und-x-icu"` | `id` |
| `state_entered_at` | `state_entered_at` | `id` |
| `updated_at` | `updated_at` | `id` |

- `desc` reverses the sort key. Ties always break on `id` ascending.
- Empty values come last in both directions (`NULLS LAST`).

`GET /api/v1/projects/{project_id}/board/columns/{status}?done=&sort=&dir=&limit=&cursor=`:
- Without `cursor`: the first `limit` cards of the column. The client uses it to reload the loaded range of one column.
- With `cursor`: the next `limit` cards after the cursor.
- `200` with `ColumnPage`: `status`, `items`, `total`, `next_cursor` and `done_window`. `done_window` has the packet 012 shape for the Done column and is `null` for the other columns.
- `limit`: 1 to 200, default 50.
- `403` for a viewer, `404` for a missing or invisible project, `422` for a bad parameter.
- `400 invalid_cursor` when the cursor does not open, or when it belongs to another project, column, sort, direction, Done scope or actor. The client reloads the column.
- `409 column_changed`: `{"type": "column_changed", "title": "The column changed. Reload it.", "status": 409}` when the loaded range or the total of the column changed. The client reloads the column.

Cursor content (sealed, never readable by the client):
- the board (`project`), the project ID, the column, the sort, the direction, the Done scope and the Done cutoff
- the actor ID
- the ID of the last card that the client got (the keyset anchor)
- the number of cards that the client got
- a fingerprint: SHA-256 over the column total and the IDs of the loaded cards, in order.

The cursor holds no rank and no sort value. For the next page, the server reads the sort key of the anchor card in the same snapshot. The keyset predicate is then `(sort key, id)` after the anchor. Before that, the server reads the first `n` card IDs of the column and the total, and compares the fingerprint. The same fingerprint means that the loaded range and the total did not change, so every card appears once. Another fingerprint gives `409 column_changed` (KX-04 paging guarantees).

A Done column with `done=recent` keeps the cutoff of its first page in the cursor. So the window does not move between pages.

### Sealed cursor (`pm.common.sealing`)
- Primitives: the Python standard library only (`hmac`, `hashlib`, `secrets`, `base64`). No new dependency.
- Construction: encrypt-then-MAC.
  - A 32-byte key from `secrets.token_bytes()` when the application starts.
  - Two sub-keys: HMAC-SHA256 of the key with the labels `pm.cursor.enc` and `pm.cursor.mac`.
  - Encryption: a 16-byte random nonce. The key stream is HMAC-SHA256 (encryption sub-key, nonce and a 4-byte block counter). The cipher text is the JSON payload XOR the key stream.
  - Authentication: HMAC-SHA256 (MAC sub-key) over the version byte, the nonce and the cipher text. `hmac.compare_digest()` checks it.
  - Token: base64url without padding of version, nonce, cipher text and tag.
- `open()` refuses a token that is empty, longer than 1,024 characters, not base64url, too short, of another version or with a bad tag. It gives `InvalidCursorError` (`400`). It never decrypts before the tag check.

### Web (project board)
- Page address: `/projects/<project_id>?sort=<option>&dir=<asc|desc>`. Manual order adds no parameter. A reload reads the parameters. An unknown sort or an unknown direction gives manual order. A sort without a direction is ascending. `history.replaceState()` writes the address, so Back still leaves the board.
- Sort by: a labelled select with the five options and a labelled direction select (disabled for manual order). A change reloads the board with `sort` and `dir`.
- One rule covers every board request (review round 3): the board runs at most one request at a time. A queue in `useBoard.ts` runs the requests one after the other, in the order they start. The queue is private to that module (review round 6). A request starts at once when the queue is idle. These requests use the queue:
  - every board load: the first load, Refresh, a window focus, a sort change and a Done scope change
  - the board load after a move or a create
  - Load more, and every column reload
  - Move to, and the reload after it
  - a reorder by drag or by button, and the column reload after it
  - Create task.
- The chosen approach is the queue. Also, while the queue is busy, these controls are disabled: Refresh, Move to, Load more, drag and the four reorder actions. So a user never acts on cards that a pending request replaces. Sort by, the Done scope buttons and a window focus stay available and queue a load.
- A write and the reload after it are one unit of the queue. The reload reads the board answer that is current when it runs.
- A column answer changes the board answer only when that board answer is still shown. This check is a second line of defence, behind the queue.
- Each board answer keeps the sort, the direction and the Done scope of its request.
- Reordering is on only when the chosen order is manual and the shown answer was loaded in manual order. So, after Sort by is cleared, drag and the four actions stay off until the manual-order answer arrives.
- Load more and every column reload send the sort, the direction and the Done scope of the shown answer. The cursor is bound to them. A board load uses the sort and the Done scope that are chosen when it runs.
- While a sort is active: no drag, no Move up, Move down, Move to top or Move to bottom. The board shows "Sorted by <option> — drag to reorder is off." near the Sort by control. Move to stays.
- Reorder controls on each card, for a writer and manual order only: a group "Reorder <display ID>" with four buttons. Their names are "Move T-12 up", "Move T-12 down", "Move T-12 to top" and "Move T-12 to bottom". Move up is disabled on the first card. Move down is disabled on the last loaded card. Move to top is disabled on the first card. Move to bottom is disabled on the last card of a fully loaded column.
- Drag: each card of a writer in manual order is `draggable`. A drop on another card of the same column places the card at that card's place. A drop in another column does nothing.
- Every reorder sends `{board: "project", column, before_id?, after_id?}` or `{board: "project", column, to}` with the CSRF token. The queue runs one request at a time.
- After the answer, the client reloads the loaded range of that column. Nothing moves on screen before the answer (packet 013 rule).
- A reload asks for the first page with `limit` = the number of loaded cards, at least 50 and at most 200. Then it follows `next_cursor` until all loaded cards are back or the column ends. The server limit stays 200 for each request.
- A `409` between two pages of one reload starts the reload again from the first page, once.
- Messages: success "T-12 moved up." (or "down", "to the top", "to the bottom", "to a new place"). The failure reasons are:
  - `409`: "This card moved."
  - `403`: "You cannot reorder this task."
  - `404`: "This task is no longer available."
  - others: "The reorder failed."
- After a successful reload, the reason gets "The column is reloaded.". After a failed reload, it gets the reload message instead. A successful reorder with a failed reload shows the reload message as an alert.
- Reload messages:
  - `403`: "You no longer have access to this board. Reload the page."
  - `404`: "This project was not found. Reload the page."
  - every other failure: "The column did not reload. Reload the page."
- The Done column keeps the `done_window` of its newest column answer. The Done window note shows it, or the window of the board answer before that (KX-05).
- Move to follows the same rule: "The board is reloaded." follows a reason only after the board reload succeeded. A failed board reload shows the board's own load message.
- Load more: a button "Load more" with the name "Load more in <column>" under each column with `next_cursor`. It appends the next page and updates "N of M shown".
- A `409` on Load more gives the reason "This column changed". Every other failure, also a `400`, gives "More cards did not load". Both reload the loaded range of that column. The reload result follows the reason, as for a reorder.
- A Portfolio viewer gets no board (packet 013). In tests, a viewer sees no drag and no reorder controls.

### Examples
```text
POST /api/v1/tasks/<T-3>/reorder {"board": "project", "column": "todo", "before_id": "<T-1>", "after_id": "<T-2>"}  -> 200 {card of T-3}
POST /api/v1/tasks/<T-3>/reorder {"board": "project", "column": "todo", "to": "top"}                                -> 200 {card of T-3}
POST /api/v1/tasks/<T-3>/reorder {"board": "project", "column": "done", "to": "top"}  (T-3 is in To Do)             -> 409 {"type": "reorder_conflict", ..., "current": {"status": "todo", ...}}
GET  /api/v1/projects/<P>/board?sort=title&dir=desc&limit=3                                                        -> 200 columns[0].next_cursor = "AQ..."
GET  /api/v1/projects/<P>/board/columns/todo?sort=title&dir=desc&limit=3&cursor=AQ...                              -> 200 {"status": "todo", "items": [...], "total": 7, "next_cursor": "AQ...", "done_window": null}
GET  /api/v1/projects/<P>/board/columns/todo?sort=manual&cursor=AQ... (title cursor)                               -> 400 {"type": "invalid_cursor", ...}
```

## Acceptance criteria
- AC1: `POST /api/v1/tasks/{task_id}/reorder` places the card between two neighbours, after `before_id` only or before `after_id` only. It also places the card at the top or the bottom of the whole column. Top and bottom also pass cards that the actor cannot read and archived cards. The answer is `200` with exactly the card keys.
- AC2: A reorder changes only the named board's rank. The other board keeps its order. `detail_revision`, `workflow_revision`, `scope_revision`, `updated_at` and `updated_by` stay. No activity event is written. The order stays after a reload.
- AC3: An administrator, the project owner and a Contributor who can view the task reorder it. A Contributor without move authority gets `403` (Closed project, archived project, archived task) or `404` (operational task of another team, invisible project). A Portfolio viewer gets the same `404` as a missing task. Without a session the answer is `401`, and without the CSRF token `403`. On the team board, a Contributor who is not a member of the team gets `403`.
- AC4: A reorder that names a column or a board without the task gives `409 reorder_conflict` with the current card. Nothing changes. One named neighbour that left the column places the card next to the other. A neighbour that the actor cannot read counts as left. All named neighbours left gives `409`. Neighbours out of order place the card after `before_id`.
- AC5: Two reorders in the same column at the same moment both succeed, and the last write sets the final position. A reorder that races a move out of the named column gives `409`, and the move stays. The reorder takes the named column lock after the project row. Then it locks the moved task and the column's task rows in `id` order, before any write. Two reorders on different boards that respace the same tasks both succeed without a deadlock retry.
- AC6: Equal neighbour keys are respaced in the same transaction, and the card lands at the asked place. A column with a key longer than 64 characters is rewritten in the same order with every key at most 64 characters.
- AC7: The board and the column route sort each column by `manual`, `task_id`, `title` (case-insensitive), `state_entered_at` and `updated_at`. Each sort works ascending and descending, with ties on `id`. An unknown `sort` or `dir`, and `manual` with `desc`, give `422`.
- AC8: Each column has `next_cursor`. The column route returns the next page. With unchanged data, paging under every sort and both Done scopes returns each card exactly once, in order. The last page has `next_cursor` `null`.
- AC9: A cursor used with another project, column, sort, direction, Done scope or actor gives `400 invalid_cursor`. A cursor that is changed, cut, empty or too long also gives `400`. A changed loaded range or total gives `409 column_changed`. A first page without a cursor reloads the loaded range.
- AC10: No answer, cursor or error body holds a rank key or a rank value. The tests check the exact key sets of the card, the column, the column page and the problem bodies. The cursor opens only with the key of the process. Its bytes do not show the payload.
- AC11: Both new routes are in OpenAPI under `/api/v1` with their answers. They are interactive and in the route inventory. A viewer gets `403` on the column route of a visible project and `404` on an invisible or missing one.
- AC12: Web: a drag onto another card of the same column sends the reorder with the right neighbours and the CSRF token. A drop in another column sends nothing. A viewer gets no draggable card and no reorder controls.
- AC13: Web: Move up, Move down, Move to top and Move to bottom are labelled buttons that work by keyboard and by click. Each sends the right body. The first and last cards disable the buttons that cannot act. Success announces the reorder in the status line.
- AC14: Web: after a reorder, a `409` or another failure, the client reloads every loaded card of that column, also past 200 cards. It shows the message. The board runs one request at a time, and Refresh, Move to, Load more, drag and the reorder actions are disabled while a request runs.
- AC15: Web: Sort by changes the page address, reloads the board with `sort` and `dir`, and survives a page reload. An unknown address value gives manual order. While sorted, drag and the four reorder actions are off, the notice shows, and Move to stays.
- AC16: Web: Load more appends the next page and updates "N of M shown". The button goes away on the last page. A `400` or `409` reloads the loaded range of the column with the message.
- AC18: Web: at most one board request is in flight at a time, for every request type. A Refresh and a reorder never overtake each other, and the screen ends with the moved order. A failed column reload shows an alert, and no message claims a reload that failed. The Done window note shows the Done window of the newest Done column answer.
- AC19: Web: drag and the four reorder actions are on only for cards that were loaded in manual order. Load more and column reloads send the sort and the Done scope of the shown answer. An unknown sort or direction in the address gives manual order.
- AC17: `README.md` lists the new routes. `CHANGELOG.md` and `log/changelog-2026-12-06.md` record the packet. The browser smoke test (`make e2e-dev`) passes.

## Security considerations
- Auth/authz impact:
  - The reorder is a protected write. It runs in `run_protected_write()` and checks `task.reorder` with the fresh actor in the transaction (POL-02, AC-28).
  - `authorize()` still denies by default. `task.reorder` gets its own rule entry.
  - A viewer gets `404` on a reorder, the same as a missing task (AC-02). The column route gives a viewer `403`, the same as the board.
  - A neighbour that the actor cannot read gets the same treatment as a missing neighbour (AC-08 note 12).
  - The team board path also checks `team.board.read` (AC-18).
- Input handling or injection risk:
  - The reorder body refuses extra fields. A caller cannot send a rank or a revision.
  - `sort`, `dir`, `done` and `status` are enums. `limit` is bounded. The cursor is length-checked before it is decoded. All SQL uses bound parameters. The collation name is a constant.
  - The cursor fields are checked after the tag check. A forged cursor cannot pass the tag check.
- Secrets or credential handling:
  - The cursor key is random for each process and lives only in memory. It is never logged or returned.
  - No new environment variable.
- Data exposure or privacy impact:
  - Ranks never leave the server. The cursor holds no rank and no sort value, and it is encrypted.
  - The cursor binds the actor, so a shared cursor gives another user `400`.
  - A `409` holds only the card of the task that the actor can read.
  - Top and bottom use the whole column, so the result does not show the number of hidden cards.
  - The fingerprint uses only cards that the actor can read.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new Python or npm package. The drag uses the browser's HTML drag-and-drop events.
- Security notes for reviewers/testers:
  - Check that the reorder takes its locks in the DEC-29.4 order and writes only one rank column.
  - Check that the cursor construction checks the tag before it decrypts, and uses `hmac.compare_digest()`.
  - The construction is hand-written from standard primitives (HMAC-SHA256 as a pseudorandom function in counter mode, then HMAC-SHA256). Refer to "Open risks" in the PR draft.

## Edge cases
- A column with only the moved card: top and bottom give a valid key.
- A neighbour that is archived, in another column, on another project or unreadable.
- `before_id` and `after_id` in the wrong order.
- Neighbours with the same key, and a run of three equal keys.
- A column with keys longer than 64 characters.
- An operational task with `board: project`: `409`, because it is not on a project board.
- Move down on the last loaded card of a column with more cards.
- A Done column with `done=recent` across pages.
- `limit=1` paging.
- A cursor from a restarted process.
- An address with `?sort=evil` or `?sort=manual&dir=desc`.

## Test guidance
- AC1 -> `api/tests/test_task_reorder_api.py` (`test_between_neighbours`, `test_before_only`, `test_after_only`, `test_top_and_bottom_whole_column`)
- AC2 -> `api/tests/test_task_reorder_api.py` (`test_other_board_keeps_order`, `test_narrow_operation`, `test_order_survives_reload`)
- AC3 -> `api/tests/test_task_reorder_api.py` (`test_who_reorders`, `test_reorder_denied`, `test_operational_and_invisible`, `test_viewer_reorder_is_not_found`, `test_team_board_needs_membership`), `api/tests/test_task_authorize.py`, `api/tests/test_demo_slice.py`
- AC4 -> `api/tests/test_task_reorder_api.py` (`test_intended_column`, `test_one_neighbour_left`, `test_both_neighbours_left`, `test_unreadable_neighbour_counts_as_left`, `test_neighbours_out_of_order`)
- AC5 -> `api/tests/test_task_reorder_api.py` (`test_concurrent_reorders_both_succeed`, `test_reorder_races_move`, `test_lock_order`, `test_lock_statement_orders_by_id`, `test_cross_board_respace_does_not_deadlock`)
- AC6 -> `api/tests/test_task_reorder_api.py` (`test_equal_keys_respaced`, `test_long_keys_repaired`)
- AC7 -> `api/tests/test_board_sort_api.py`
- AC8 -> `api/tests/test_board_paging_api.py`
- AC9 -> `api/tests/test_board_paging_api.py`, `api/tests/test_sealed_cursor.py`
- AC10 -> `api/tests/test_demo_slice.py::test_no_rank_in_any_response`, `api/tests/test_sealed_cursor.py`, the key-set tests
- AC11 -> `api/tests/test_demo_slice.py`, `api/tests/test_viewer_team_exposure.py`, `api/tests/test_route_protection.py`, `api/tests/test_board_paging_api.py`
- AC12 -> `web/src/BoardOrder.test.tsx` (drag tests)
- AC13 -> `web/src/BoardOrder.test.tsx` (keyboard and click tests)
- AC14 -> `web/src/BoardOrder.test.tsx` (409 and failure tests)
- AC15 -> `web/src/BoardOrder.test.tsx` (Sort by tests), `web/src/boardSort.test.ts`
- AC16 -> `web/src/BoardOrder.test.tsx` (Load more tests)
- AC17 -> `tests/test_workflow_docs.py::test_readme_demo_slice`, `make e2e-dev`
- AC18 -> `web/src/BoardOrder.test.tsx` (review rounds 1 and 2), `web/src/Board.test.tsx` (the failed move with a failed reload), `web/src/useApiData.test.tsx`
- AC19 -> `web/src/BoardOrder.test.tsx` (the round 2 tests on the cleared sort, the sort and the Done scope of Load more)

## Follow-ups
C rules that this packet touches but does not complete:
- KX-10 and RT-01 (C): "Other viewers see the new order live". AT-96 live bullet and AT-97 live events while sorted. The outbox event of ARCHITECTURE.md 5.3 and `column.changed`. This waits for the live-update work behind ADR-0008 (Proposed).
- KX-04 paging guarantee 4 (C): a live change removes or adds a card in the loaded range. Then the client receives the new range from the server. It needs live events (ADR-0008).
- KX-10 and KX-03 (C): filtered neighbours and the filter binding of the cursor. They come with board filters.
- KX-04 and DEC-27 (C): a drag to another column with a drop position. The move route needs a position for that. AT-95 bullet 3 and AT-139 bullet 2 (drag part) wait for it. Move to already goes to the bottom on both boards.
- KX-11 and CF-15 (C): Sort by custom fields, with the explicit empty-value keyset predicate (Increment 3). AT-97 custom-field bullets.
- Team boards (C, KX-04, KX-10, KX-11, AC-18): the team board route, its paging, its Sort by and its web screen. AT-95 and AT-139 team-board parts (Increment 3).
- AT-95 bullets 5 and 6 (C): comments, edits, assignee changes and a return to a board. These operations do not exist yet.
- KX-07 (C): the return-to-board state of the sort. There is no task detail page yet.
- Rank repair job (ARCHITECTURE.md 5.3): this packet repairs inline. ARCHITECTURE.md 5.3 says that a benchmark with the FIX-02 board decides whether the nightly job is needed. A job needs the worker (JOB-01 to JOB-05, ADR-0008 Proposed).
- Adopt `dnd-kit` (or another library) for drag interactions. ARCHITECTURE.md 3.3 lists `dnd-kit` without a C marker, and no DEC selects it. A future packet needs its own DEC before it can add it.
- A shared cursor key setting: a second API process or replica needs one key for all processes. DEC-28.6 (C) gives one process now.

Document changes for a separate docs packet. This packet must not edit these documents:
- 07-decision-register: record David's decision 2026-12-06 (packet 017 scope).
- ARCHITECTURE.md 4.5, action names: add "`task.reorder` (added 2026-12-06, packet 017). P: It has the `task.move` rule (AC-08 note 9). On a team board it also needs `team.board.read` (AC-18)."
- ARCHITECTURE.md 5.3, "Built in the demo slice": add "P: Packet 017 built the reorder endpoint and the inline respace and repair. It also built Sort by on standard fields and Load more for the project board. The repair runs inside the reorder write, under the column lock, when a key has more than 64 characters. No nightly job exists."
- ARCHITECTURE.md 5.3, "Pagination": add "P: The cursor holds the ID of the last card and the number of loaded cards. It also holds a SHA-256 fingerprint of the loaded IDs and the total. It holds no rank and no sort value. The server reads the sort key of the last card in the same snapshot. A changed fingerprint gives `409 column_changed`. The cursor is sealed with HMAC-SHA256 encrypt-then-MAC and a key for each process."
- ARCHITECTURE.md 10.2: record the problem types `reorder_conflict` (409) and `column_changed` (409), the column route, the reorder body and the `sort` and `dir` parameters.

## Decision log
- 2026-12-07 (review round 6, David's decision 2026-12-07): Create task goes through the same guard as every other board request. A create that waits in the queue sends nothing when the board closed first. A create answer that arrives after the close changes nothing on the form. The raw queue is private to `useBoard.ts`.
- 2026-12-07 (review round 6): a `401` that arrives after the board closed still reaches the app shell. It ends the session, as in packet 013. The app shell checks that the `401` belongs to the current session.
- 2026-12-07 (review round 5): David's decision 2026-12-07: the column change check covers the loaded cards and the column total only. A later docs packet records this as a KX-04 clarification.
- 2026-12-07 (review round 5): Create task reads the CSRF token when its request starts. It can wait in the board queue while a focus check rotates the token.
- 2026-12-07 (review round 5): every board request goes through one check. A request does not start, and its answer changes nothing, when the board is closed. The unit then stops, so a closed board sends no follow-up reload (packet 013 rule).
- 2026-12-07 (review round 3, David's decision 2026-12-07): one serial queue for every board request replaces the per-case guards of rounds 1 and 2. Every round found another answer that arrived out of order. One rule is simple to check. The request generations of round 1 and the board-identity rules of round 2 are gone. The identity check stays as a second line of defence.
- 2026-12-07 (review round 3): the controls that act on cards and Refresh are disabled while the queue is busy. Sort by, the Done scope and a window focus queue a load, because they replace the whole board answer.
- 2026-12-07 (review round 3): `useApiData` is the packet 013 version again. The board has its own loads in `useBoard`, so the round 1 change is not used.
- 2026-12-06: the cursor holds the anchor card ID, not its sort key. The server reads the key of the anchor in the same snapshot. With the fingerprint check, this gives each card once, also when the anchor got a new key in the same place. The cursor then holds no rank and no hidden sort value.
- 2026-12-06: the fingerprint covers the loaded IDs and the total. A change after the loaded range that keeps the total does not change the loaded range, so the next page is still correct.
- 2026-12-06: the cursor uses standard library primitives, not `cryptography`. `cryptography` is only a transitive dependency of `joserfc` and Authlib. A direct import needs a new direct dependency (DEC-11).
- 2026-12-06: the cursor key is random for each process. DEC-28.6 (C) gives one API replica with one worker process. A new environment variable needs changes to the Compose and e2e configuration, which this packet must not touch.
- 2026-12-06: the rank repair runs inline in the reorder write. The reorder already holds the column lock, so it needs no job, scheduler or worker. Only the reorder makes keys longer: create and move add a key after the last key.
- 2026-12-06: `task.reorder` is a separate action with the `task.move` rule. Refer to "Policy".
- 2026-12-06: no drag library. DEC-11 asks to avoid new dependencies, and no DEC selects `dnd-kit`. HTML drag-and-drop events and the four buttons cover KX-10 and WCAG 2.5.7.
- 2026-12-06: the client reloads the column after a reorder, with no optimistic move. Packet 013 moves nothing before the server answers. A reorder in the loaded range also makes the column cursor invalid, so a reload gets a fresh cursor.
- 2026-12-07 (review round 1): each column has a request generation, because a late Load more answer wrote an old order over a newer reload. Superseded by review round 3.
- 2026-12-07 (review round 1): a reload follows the cursors past 200 cards. The server limit stays 200, and a reload of 250 loaded cards gave only 200.
- 2026-12-07 (review round 2): the reorder locks the moved task and every task row of the named column in `id` order before any write. The respace wrote rows after the moved task, so two reorders on different boards were able to deadlock.
- 2026-12-07 (review round 2): each board answer keeps its order and Done scope. Clearing Sort by turned reordering on for sorted cards, and a cursor went out with another sort.
- 2026-12-07 (review round 2): column requests belong to one board answer. A late answer of an older board answer replaced the column changes of the newer one. Superseded by review round 3: the queue is the rule, and the identity check is the second line of defence.
- 2026-12-07 (review round 1): `useApiData().reload()` resolves with the kind of the newest answer. Then the move and reorder messages claim a reload only after it worked. Superseded by review round 3: the board units read the result of their own load.
- 2026-12-06: the reorder answer is the card only. AC-08 note 13 allows readable neighbour IDs, but the client reloads the column anyway.
- 2026-12-06: the reorder does not change `updated_at`. A reorder is not a task edit, and it is not in task activity (KX-10).
- 2026-12-06: the sort notice is a plain paragraph, not a second `role="status"`. The board keeps one status line for the announcements.
