# Test Plan: lock-order-tests

Path: `docs/test-plans/035-lock-order-tests.md`

Spec: `docs/specs/035-lock-order-tests.md`

## What changed
- `api/tests/lock_support.py` (new): the lock recorder. It reports the locks of each transaction in order, with their modes, from PostgreSQL itself (`pgrowlocks`). It also holds `assert_lock_order()`, moved from `test_operator_access.py`, and `assert_dec_29_4()`.
- `api/tests/test_lock_order_board.py` (new): one test for each write path that locks a board column or a task row, and the recorder adversarial tests.
- `api/tests/test_lock_order_concurrency.py` (new): opposing writes on the same column and task, with barriers and holds.
- `api/tests/test_lock_inventory.py` (new): the inventory of lock statements in `api/src/pm`, from the syntax tree.
- `api/tests/test_operator_access.py`: imports `Lock` and `assert_lock_order()` from `lock_support.py`. No test changes.
- No application code, migration or web change.

## How the tests run
- The tests run on PostgreSQL 17 in testcontainers (`make test`), in the identity database of the packet 007 tests.
- The path tests call the services directly on the runtime role: `create_task()`, `move_task()`, `reorder_task()`, `update_task()`, `add_assignee()` and `remove_assignee()`. The actor comes from the access fixture (`world`).
- The `pgrowlocks` fixture creates the contrib extension with the container superuser and drops it after the test.
- The `recorder` fixture watches the runtime engine. `recorder.writes()` gives the transactions whose first lock is step 1, that is, the protected writes.
- Each path test compares the recorded locks with the exact list of the spec. Then `assert_dec_29_4()` checks the steps, the ID or key order inside each step and table, the upgrades and the statements with no fixed order.
- The concurrency tests spy on `pm.policy.write._retryable`. Every database error of a write reaches it, also a deadlock that the helper retries silently.
- A barrier (`asyncio.Barrier(2)`) holds both writes just before their column locks. A retry after both passed does not wait again. So a deadlock shows as `40P01` in the spy, not as a timeout.
- The move and team change test uses the packet 036 hold helper `_hold_after()` on `_lock_task`. Each module binds `_lock_task` itself, so the patch holds only the chosen write. `_wait_for_any_lock_wait()` proves that the second write waits.

## Acceptance tests (06)
- Acceptance tests: AT-106 (C, AC-28), lock-order evidence only.
- N-002 (DEC-30.1, DEC-37.13 revised by DEC-45): these tests are the Increment 2 evidence "the lock-order tests for column and task rows".
- The AT-106 scenarios stay with their features (DEC-45.15):
  - the project-link move: no increment yet
  - the bulk team change (BK-01): Increment 3 acceptance
  - the owner-only RAG change: Increment 4 acceptance.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | Review of "Write paths" in the spec. `test_lock_inventory.py::test_every_path_has_tests` |
| AC2 | `test_lock_order_board.py`: `test_create_project_task`, `test_create_operational_task`, `test_move`, `test_move_out_of_done`, `test_reorder` (project board, team board), `test_text_edit`, `test_assignee_add`, `test_assignee_remove` |
| AC3 | `test_lock_order_board.py::test_team_change` (project task, operational task) |
| AC4 | `test_lock_order_board.py`: `test_recorder_fails_on_project_after_task`, `test_recorder_fails_on_key_order`, `test_recorder_fails_on_upgrade` (`disclosure_revision`, `task`), `test_recorder_fails_on_unordered_statement` |
| AC5 | `test_lock_order_concurrency.py`: `test_opposite_moves_across_two_columns` (2 orders), `test_reorder_against_move_on_one_column` (2 orders), `test_adversarial_opposite_column_order_deadlocks` |
| AC6 | `test_lock_order_concurrency.py::test_move_against_team_change` (move first, team change first) |
| AC7 | `test_lock_inventory.py`: `test_every_lock_site_is_listed`, `test_every_path_has_tests`, `test_adversarial_new_sites_found` |
| AC8 | Review of the diff, `CHANGELOG.md`, `log/changelog-2026-12-09.md` and the PR draft |

## Mutation evidence
The tests describe behaviour that is already on `main`, so they pass on it. To prove that they detect a break, each mutation below changed the application for one run only. The code was then restored, and `git diff api/src` was empty.
1. `move_task()` locked the task row before the column locks.
   - `test_move` and `test_move_out_of_done` failed on the step order.
   - Both orders of `test_reorder_against_move_on_one_column` failed with `['40P01'] == []`. PostgreSQL found a real deadlock, and the write helper retried it silently.
2. `lock_columns()` took the keys in falling order.
   - `test_create_project_task`, `test_move`, `test_move_out_of_done` and both cases of `test_team_change` failed.
   - The concurrency tests passed, as expected. A falling order is still one total order.
3. `_lock_task()` took the task row `FOR SHARE`, so the later UPDATE upgraded it.
   - The 7 path tests that use `_lock_task()` failed: move, move out of Done, text edit, both team changes, assignee add and assignee remove.

## Edge cases
- From spec:
  - A lock again in the same or a weaker mode is not a new lock. The team change increment is this case: `test_team_change` checks that it adds no lock.
  - A row that the transaction inserted is not visible to the recorder. `test_create_project_task` expects no task row lock.
  - The operational team change has no project lock: `test_team_change[None]`.
  - The reorder locks every task row of the named column: `test_reorder` creates three tasks.
- Additional adversarial cases:
  1. `test_recorder_fails_on_upgrade`: `FOR SHARE` and then an UPDATE of the same row is reported as an upgrade on `disclosure_revision` and on `task`. The order check alone passes there.
  2. `test_recorder_fails_on_unordered_statement`: two task rows in one statement without `ORDER BY id` are reported.
  3. `test_recorder_fails_on_key_order`: task rows in falling ID order, and a column lock after a task row, fail.
  4. `test_adversarial_opposite_column_order_deadlocks`: the same barrier with two column locks in opposite order gives `DeadlockDetected`. So the overlap of the concurrency tests is real.
  5. `test_adversarial_new_sites_found`: a new FOR clause, advisory lock in SQL text, task delete and task child insert are each found. A docstring that names the lock function is not.
  6. `test_move_against_team_change`: the second write must wait for a lock before the first one commits.
  7. `test_assignee_add`: the test accepts exactly one statement with no fixed order, the `task_assignment` insert. Any other fails it.

## Notes
- Flaky risks:
  - The barrier has a 10-second timeout, so a stuck test fails and does not hang.
  - `_wait_for_any_lock_wait()` polls `pg_stat_activity` every 50 milliseconds for at most 10 seconds. It waits for a condition. It does not set the interleaving.
  - The concurrency tests ran 5 times in a row with no failure (PR draft, "Validation").
- Determinism considerations:
  - Each concurrency test runs both request orders as separate cases.
  - Both serial orders of the two move tests give the same board columns. So the check does not depend on the winner of the lock.
  - The move and team change test fixes the order with the hold, so each case has one expected result.
  - Task IDs are UUIDv7, so the reorder test knows the ID order of the rows that it creates.

## Commands
```bash
uv run pytest api/tests/test_lock_order_board.py api/tests/test_lock_order_concurrency.py api/tests/test_lock_inventory.py api/tests/test_operator_access.py -q
make lint
make test
make security
make precommit
```
