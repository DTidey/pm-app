# Test Plan: cross-column-drag

Path: `docs/test-plans/044-cross-column-drag.md`

Spec: `docs/specs/044-cross-column-drag.md`

## What changed
- `POST /api/v1/tasks/{task_id}/move` takes an optional `drop` object: the board, and the neighbours or a column edge.
- With `drop`, the card goes to the drop position on that board (KX-04). On the other board, it goes to the bottom of the destination column (DEC-27 clause 6).
- Without `drop`, the move is unchanged: the bottom on both boards. A sorted drop sends no `drop` (KX-04, KX-11).
- The neighbour helpers of packet 017 moved from `reorder.py` to `placement.py`. The reorder behaviour does not change.
- A drop locks the moved task and every task row of the destination column on the drop board, in ID order. This comes before the task row lock of the move (DEC-29.4 step 4).
- Round 2 (Codex finding 1): `rank_plan.py` plans the respace and the repair in memory. The move and the reorder write each row once.
- Round 2 (Codex findings 2 to 4): the web drag keeps the card, column and revisions of the drag start. It cancels a stale drop with a notice. It ignores drops from outside the board, and it ends cleanly while busy. A moved card that the reloaded board hides gets the KX-08 saved message and a task link.
- Round 2 (Codex finding 5): the concurrency test proves that the second writer waits for the column lock.
- Round 3 (Codex round 2):
  - Finding 1: a background load waits while a drag runs, then runs once. A denied read applies at once and ends the drag.
  - Finding 2: a denied board read clears the saved notice and the task link.
  - Finding 3: a saved move stays pending until a load of the current view decides the saved message.
  - Finding 4: a reorder counts the old key of the moved card for the repair trigger.
  - Findings 6 to 8: the concurrency test matches PIDs and the lock key. The busy drag-end test proves the cleanup. The move route documents both `422` formats.
- The project board takes a drop on a card of another column and on the area of another column (`web/src/boardDrag.ts`). Cards stay draggable while sorted, for the drag to another column.

## Review round 5
- Codex round 4, finding 1: the move notice is "The move is saved." with no task ID (AC20). It names the task when the board shows the card or the task read answers `200`.
- Finding 2: the task read uses the abort signal of the view reads. A view change aborts it and frees the queue. A late `401` still ends the session (AC19, AC20).
- Finding 3: `test_stale_revision_with_drop` fails two checks at once: a stale revision and a neighbour that does not exist. The answer is `revision_conflict`, which AC6 gives first.
- Finding 4: this plan now says that the concurrency test polls `pg_locks`.
- Two packet 013 tests in `web/src/Board.test.tsx` now expect "The move is saved." before the reload.
- The five new web tests fail on the round 4 code.

## Review round 4
- Codex round 3, finding 1: the saved link needs a task read that answers `200` in the board queue (AC20).
- Finding 2: a sort change and a Done scope change start a new view generation, as a filter change does (AC21).
- Finding 3: the move route keeps the generated `HTTPValidationError` schema (AC22).
- Finding 4: the PR draft risk text describes the deferred focus reload.
- Generalising check: the reorder notice names no task when the column no longer shows the card.
- The web tests stub the task read as `GET /api/v1/tasks/<id>`. The queue test holds that read and shows that a focus load waits for it.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). Each test gets a fresh access fixture from packet 008.
- Every API request runs as the runtime role through the application.
- Fixture facts that the tests use:
  - `owner` owns Intranet refresh (organisation) and Private budget (restricted, no grant).
  - `owner` and `contributor` are Platform members. `contributor` is not a Data member.
  - `admin` owns Finance review. The owner cannot read its tasks.
- `_setup()` in `test_task_drop_api.py` creates a new organisation project. A is in To Do. X, Y and Z are in In Progress, in that order on both boards.
- `board_order()` reads a whole column on the owner role in `(rank, id)` order, also archived and unreadable cards.
- `test_lock_order_board.py` records the row locks that `pgrowlocks` reports and the advisory locks. It compares them with the exact DEC-29.4 list of the spec.
- `test_lock_order_concurrency.py::test_drop_against_reorder_in_destination` holds the first write after `lock_task_rows()`, with the column lock and the rows. It waits until the second write waits for an advisory lock, and checks `pg_blocking_pids()`. Then it releases the first write. A spy on the retry check of the write helper records every deadlock or lock timeout.
- `test_rank_plan.py` tests the pure planner with no database.
- Round 3: the concurrency test records the backend PID of the first writer in its hold. It finds the waiting backend by the advisory lock key of the destination column in `pg_locks`. Then it checks that `pg_blocking_pids()` returns exactly that PID. A `finally` block cancels and joins both writers.
- Round 3: the web tests use `sequence()` for board answers with their own status (`403`, `404`).
- The web tests run in Vitest with jsdom. `stubApi()` fails a test on any request without a handler. The tests fire the HTML drag events (`dragStart`, `dragOver`, `drop`, `dragEnd`).

## Acceptance tests (06)
- AT-95 bullet 3 (C), project-board drag: `test_drop_between_neighbours`, `test_drop_forms`, `test_drop_survives_reload` (API) and `a drop of %s sends the move with its drop position` (web). The team-board drag waits for the team board screen (Increment 3). `test_team_board_drop` covers the API part.
- AT-95 bullet 7 (C), "Every order must stay the same after a reload": `test_drop_survives_reload`.
- AT-139 bullet 2 (C), project-board drag part: `test_sorted_drop_goes_to_bottom` (API) and `a sorted drop in another column sends no drop position` (web).
- AT-139 bullet 3 (C), drag part: `test_sorted_drop_goes_to_bottom` checks the team board.
- AT-139 bullet 4 (C): `test_sorted_drop_goes_to_bottom` reads the board in manual order after the sorted read.
- AT-31 (C, Increment 2 part): Move to stays for every writer. `Sort by updates the address, reloads, and turns reordering off` checks the Move to group while sorted.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_task_drop_api.py`: `test_drop_between_neighbours`, `test_drop_forms` (5 cases), `test_drop_survives_reload` |
| AC2 | `test_task_drop_api.py`: `test_team_board_drop` |
| AC3 | `test_task_drop_api.py`: `test_sorted_drop_goes_to_bottom` |
| AC4 | `test_task_drop_api.py`: `test_drop_is_one_narrow_write` |
| AC5 | `test_task_drop_api.py`: `test_drop_events` |
| AC6 | `test_task_drop_api.py`: `test_one_neighbour_left` (2 cases), `test_every_neighbour_left`, `test_unreadable_neighbour_counts_as_left`, `test_neighbour_outside_destination_counts_as_left`, `test_stale_revision_with_drop` |
| AC7 | `test_task_drop_api.py` (round 3: the `422` content types): `test_denied_drop_is_not_found`, `test_drop_refused_by_lifecycle` (2 cases), `test_team_board_drop_needs_membership`, `test_operational_task_on_project_board`, `test_drop_in_current_column_and_self`, `test_adversarial_drop_bodies` (8 cases), `test_adversarial_same_neighbours`. `api/tests/test_task_move_retired.py`: `test_openapi_move_conflicts`, `test_openapi_move_validation_formats` |
| AC8 | `api/tests/test_task_reorder_api.py`: `test_one_long_key_starts_repair`, `test_drop_from_long_key_does_not_repair_destination`. `api/tests/test_lock_order_board.py`: `test_move_drop` (project and team board), `test_move_drop_respace`, `test_move_drop_repair`, `test_move_drop_respace_and_repair`, `test_reorder_respace_and_repair`. `api/tests/test_rank_plan.py` (7 tests). `api/tests/test_lock_inventory.py`: `test_every_lock_site_is_listed`, `test_every_path_has_tests` |
| AC9 | `api/tests/test_lock_order_concurrency.py`: `test_drop_against_reorder_in_destination` (2 orders) |
| AC10 | `web/src/BoardDrop.test.tsx`: `a drop of %s sends the move with its drop position` (3 cases), `a drop in an empty column sends the move without a drop position` |
| AC11 | `web/src/BoardDrop.test.tsx`: `a sorted drop in another column sends no drop position`. `web/src/BoardOrder.test.tsx`: `Sort by updates the address, reloads, and turns reordering off` |
| AC12 | `web/src/BoardDrop.test.tsx`: `a pending drop keeps the board still and blocks other drops`, `a drop without an ongoing drag sends nothing`, `a card that left the board during the drag is not moved`, `a Portfolio viewer cannot drag to another column`. `web/src/BoardOrder.test.tsx`: `a drop on the same card sends no reorder` |
| AC13 | `web/src/BoardDrop.test.tsx`: `a drop answered with %i %s restores the board` (6 cases) |
| AC14 | Review of `CHANGELOG.md`, `log/changelog-2026-12-12.md`, this plan and the PR draft |
| AC15 | `web/src/BoardDrop.test.tsx`: `a drop after a reload with a newer revision sends nothing`, `a drop after a scope change sends nothing` |
| AC16 | `web/src/BoardDrop.test.tsx`: `a drag cancelled during a reload leaves no drag behind`, `an external drop during an unfinished drag sends nothing` |
| AC17 | `web/src/BoardDrop.test.tsx`: `a drop outside the loaded page shows the saved message and a task link`, `Move to into a paged column shows the saved message and a task link`, `a moved card that the board shows gets no task link` |
| AC18 | `web/src/BoardDrop.test.tsx`: `a focus reload during a drag waits until the drag ends`, `a deferred focus reload runs once after the drag ends`, `a denial during a drag clears the board and the drag`, `the refresh after a create waits for the drag end` |
| AC19 | `web/src/BoardDrop.test.tsx`: `a denial after a hidden-card move clears the saved notice and link`, `a background denial clears the saved notice and link`, `a filter change during the follow-up read keeps the saved message`, `a filter change that still shows the moved card gives no link` |
| AC20 | `web/src/BoardDrop.test.tsx`: `the task ID stays hidden until the task read answers 200`, `the task ID never shows when the task read answers %i` (404, 403), `a view change cancels the task read and the queue moves on`, `a late 401 on the task read after a view change ends the session`, `the saved link follows a task read that answers 200`, `a task read answered with %i gives the notice without the ID` (404, 403), `a task read answered with 401 ends the session`, `the task read runs in the board queue`, `a moved card that the board shows gets no task link`, `a reorder whose card leaves the column names no task` |
| AC21 | `web/src/BoardDrop.test.tsx`: `a sort change during the follow-up read drops the old answer`, `a Done scope change during the follow-up read drops the old answer` |
| AC22 | `api/tests/test_task_move_retired.py`: `test_openapi_move_validation_formats` |

The packet 017 reorder tests (`api/tests/test_task_reorder_api.py`) and the move tests (`api/tests/test_task_move_api.py`, `api/tests/test_outbox_events.py`) run unchanged against the new planner. `test_task_reorder_api.py::test_lock_order` now checks the calls project, column, task rows, then one `write_ranks()`.

Round 4 proof: the seven new round 4 tests of `BoardDrop.test.tsx` fail on the round 3 `useBoard.ts`.

Round 3 proof: `test_one_long_key_starts_repair` fails on the round 2 code. The other card keeps the key `a5`.

Round 2 proof: `test_move_drop_respace_and_repair` and `test_reorder_respace_and_repair` fail on the round 1 code. The recorder shows the Finance project row and the team row locked after the task rows.

## Edge cases
- From spec:
  - A drop at a column edge: `test_drop_forms` (`to: top`, `to: bottom`, `before_id` of the last card).
  - A drop in an empty column: `a drop in an empty column sends the move without a drop position`.
  - Neighbours that left, that the actor cannot read, or that are archived: `test_one_neighbour_left`, `test_every_neighbour_left`, `test_unreadable_neighbour_counts_as_left`, `test_neighbour_outside_destination_counts_as_left`.
  - A drop while sorted: `test_sorted_drop_goes_to_bottom`, `a sorted drop in another column sends no drop position`.
- Additional adversarial cases:
  - A neighbour in the source column, not the destination column, counts as left: `test_neighbour_outside_destination_counts_as_left`.
  - A drop on a move to the current column gets `422`, so a client cannot use the move route for a reorder: `test_drop_in_current_column_and_self`.
  - The `409` body for an unreadable neighbour is byte for byte the body for a missing card, and does not name the hidden card: `test_unreadable_neighbour_counts_as_left`.
  - A refused drop writes no event: `test_drop_events`.
  - The respace and the repair write an unreadable card of the team column. Its row is in the one ordered lock statement: `test_move_drop_respace`, `test_move_drop_repair`.
  - The repair writes the moved row once. So no foreign key lock on the team or user rows follows the task rows: `test_move_drop_repair` (exact lock list).
  - A conflict body with the type `constructor` gets the general conflict reason, not an object property: `a drop answered with %i %s restores the board`.
  - A drop after `dragEnd`, and a drop with no `dragStart`, send nothing: `a drop without an ongoing drag sends nothing`.
  - Two focus events during a drag give one deferred load (round 3): `a focus reload during a drag waits until the drag ends`.
  - A create that finishes during a drag does not reload the board under the drag (round 3, generalising check): `the refresh after a create waits for the drag end`.
  - A reorder of the only card with an overlong key rekeys the other cards (round 3): `test_one_long_key_starts_repair`.
  - A drop of a card with an overlong key in its source column does not repair the destination column (round 3): `test_drop_from_long_key_does_not_repair_destination`.
  - A reload that keeps the card visible with a newer revision cancels the drop (round 2): `a drop after a reload with a newer revision sends nothing`.
  - A drop from outside the board during an unfinished drag sends nothing (round 2): `an external drop during an unfinished drag sends nothing`.
  - Two equal, overlong keys of two projects in a team column: each row is written once (round 2): `test_move_drop_respace_and_repair`, `test_reorder_respace_and_repair`.
  - A planned row that keeps its key is not written (round 2): `test_finish_lists_changed_rows_only`.

## Notes
- Flaky risks:
  - The concurrency test polls `pg_locks` every 50 milliseconds for at most 10 seconds. It looks for the advisory lock of the destination column that is not granted yet. The hold has a 10-second timeout, so the test cannot hang.
  - The web tests wait for the reload request and for the rendered columns with `waitFor()`.
- Determinism considerations:
  - The board order assertions read whole columns on the owner role in `(rank, id)` order.
  - Each API test creates its own project, so the project board columns hold only its cards. The Platform team columns hold only the cards of the test, because the fixture has no tasks.
