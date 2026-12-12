# Test Plan: cross-column-drag

Path: `docs/test-plans/044-cross-column-drag.md`

Spec: `docs/specs/044-cross-column-drag.md`

## What changed
- `POST /api/v1/tasks/{task_id}/move` takes an optional `drop` object: the board, and the neighbours or a column edge.
- With `drop`, the card goes to the drop position on that board (KX-04). On the other board, it goes to the bottom of the destination column (DEC-27 clause 6).
- Without `drop`, the move is unchanged: the bottom on both boards. A sorted drop sends no `drop` (KX-04, KX-11).
- The neighbour helpers of packet 017 moved from `reorder.py` to `placement.py`. The reorder behaviour does not change.
- A drop locks the moved task and every task row of the destination column on the drop board, in ID order. This comes before the task row lock of the move (DEC-29.4 step 4).
- `repair_column()` returns the moved key and can skip its write, so the move updates the moved row once.
- The project board takes a drop on a card of another column and on the area of another column (`web/src/boardDrag.ts`). Cards stay draggable while sorted, for the drag to another column.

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
- `test_lock_order_concurrency.py` holds both writes at a barrier before their column locks, then lets them race. A spy on the retry check of the write helper records every deadlock or lock timeout.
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
| AC7 | `test_task_drop_api.py`: `test_denied_drop_is_not_found`, `test_drop_refused_by_lifecycle` (2 cases), `test_team_board_drop_needs_membership`, `test_operational_task_on_project_board`, `test_drop_in_current_column_and_self`, `test_adversarial_drop_bodies` (8 cases), `test_adversarial_same_neighbours`. `api/tests/test_task_move_retired.py`: `test_openapi_move_conflicts` |
| AC8 | `api/tests/test_lock_order_board.py`: `test_move_drop` (project and team board), `test_move_drop_respace`, `test_move_drop_repair`. `api/tests/test_lock_inventory.py`: `test_every_lock_site_is_listed`, `test_every_path_has_tests` |
| AC9 | `api/tests/test_lock_order_concurrency.py`: `test_drop_against_reorder_in_destination` (2 orders) |
| AC10 | `web/src/BoardDrop.test.tsx`: `a drop of %s sends the move with its drop position` (3 cases), `a drop in an empty column sends the move without a drop position` |
| AC11 | `web/src/BoardDrop.test.tsx`: `a sorted drop in another column sends no drop position`. `web/src/BoardOrder.test.tsx`: `Sort by updates the address, reloads, and turns reordering off` |
| AC12 | `web/src/BoardDrop.test.tsx`: `a pending drop keeps the board still and blocks other drops`, `a drop without an ongoing drag sends nothing`, `a card that left the board during the drag is not moved`, `a Portfolio viewer cannot drag to another column`. `web/src/BoardOrder.test.tsx`: `a drop on the same card sends no reorder` |
| AC13 | `web/src/BoardDrop.test.tsx`: `a drop answered with %i %s restores the board` (6 cases) |
| AC14 | Review of `CHANGELOG.md`, `log/changelog-2026-12-12.md`, this plan and the PR draft |

The packet 017 reorder tests (`api/tests/test_task_reorder_api.py`) and the move tests (`api/tests/test_task_move_api.py`, `api/tests/test_outbox_events.py`) run unchanged against the moved helpers. `test_task_reorder_api.py::test_lock_order` now spies on `respace_run` in `placement.py`.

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
  - A card that a focus reload removed during the drag is not sent: `a card that left the board during the drag is not moved`.

## Notes
- Flaky risks:
  - The concurrency test waits at a barrier with a 10-second timeout. It uses no sleeps. A retry after both writes passed the barrier does not wait again, so a deadlock shows in the retry spy, not as a timeout.
  - The web tests wait for the reload request and for the rendered columns with `waitFor()`.
- Determinism considerations:
  - The board order assertions read whole columns on the owner role in `(rank, id)` order.
  - Each API test creates its own project, so the project board columns hold only its cards. The Platform team columns hold only the cards of the test, because the fixture has no tasks.
