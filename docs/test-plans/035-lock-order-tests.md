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
- Round 2 (Codex review of `75164d9`, David's PM-40 A of 2026-12-10):
  - `lock_support.py`: a multi-row lock counts as ordered only with a top-level `ORDER BY <table>.id`, optionally `ASC`, right before its `FOR` clause (finding 2).
  - `test_lock_order_board.py`: `test_recorder_requires_ascending_id_sort` replaces `test_recorder_fails_on_unordered_statement` (finding 2). `test_reorder_respace` and `test_reorder_repair` are new (finding 4). The assignee add splits into a strict xfail and a known-gap test (finding 1).
  - `test_lock_order_concurrency.py`: `_Overlap` records which write arrives at the barrier. The second write starts only after the first one waits there (finding 5).
  - `test_lock_inventory.py`: the paths "reorder respace" and "reorder repair", and the known-gap test of the assignee add.
- Round 3 (Codex review of `0509e32`, David's PM-43 A of 2026-12-10):
  - AC2 leaves out the assignee add. Round 3 added AC9 for it. Round 4 removed AC9 again.
  - `lock_support.py`: `Transaction.records()` gives each lock with its first mode. `Transaction.mode()` is gone.
  - `test_lock_order_board.py`: every per-path test compares the full lock records, with the mode of every lock (finding 4). `test_reorder_operational_on_project_board` is new (finding 2).
  - `test_lock_inventory.py`: the path "reorder, operational task on the project board".
- Round 4 (Codex review of `b8e2aad`, David's PM-44 A of 2026-12-10):
  - AC9 leaves the acceptance criteria. "Assignee add order" below names it for the fix packet.
  - `test_lock_order_board.py`: `test_reorder_stale_column` is new (finding 2). The request names To Do after the target card moved to In Progress.
  - `test_lock_inventory.py`: the path "reorder, stale column".

## How the tests run
- The tests run on PostgreSQL 17 in testcontainers (`make test`), in the identity database of the packet 007 tests.
- The path tests call the services directly on the runtime role: `create_task()`, `move_task()`, `reorder_task()`, `update_task()`, `add_assignee()` and `remove_assignee()`. The actor comes from the access fixture (`world`).
- The `pgrowlocks` fixture creates the contrib extension with the container superuser and drops it after the test.
- The `recorder` fixture watches the runtime engine. `recorder.writes()` gives the transactions whose first lock is step 1, that is, the protected writes.
- Each path test compares the recorded locks with the exact list of the spec. Then `assert_dec_29_4()` checks the steps, the ID or key order inside each step and table, the upgrades and the statements with no fixed order.
- The concurrency tests spy on `pm.policy.write._retryable`. Every database error of a write reaches it, also a deadlock that the helper retries silently.
- A barrier (`asyncio.Barrier(2)`) holds both writes just before their column locks. A retry after both passed does not wait again. So a deadlock shows as `40P01` in the spy, not as a timeout.
- Round 2: `_in_order()` starts the first write of the request order, then waits until that write waits at the barrier. Only then does it start the second write. It asserts the arrival order `[first, second]` of the two asyncio tasks.
- The respace and repair cases insert rows directly on the owner role (`insert_task()`), with chosen keys. The last row is in Finance review, which `owner` cannot read, and it is in the Platform team column.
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
| AC2 | `test_lock_order_board.py`: `test_create_project_task`, `test_create_operational_task`, `test_move`, `test_move_out_of_done`, `test_reorder` (project board, team board), `test_reorder_operational_on_project_board`, `test_reorder_stale_column`, `test_reorder_respace`, `test_reorder_repair`, `test_text_edit`, `test_assignee_remove`. Each test compares the full lock records: step, table, key and first mode |
| AC3 | `test_lock_order_board.py::test_team_change` (project task, operational task) |
| AC4 | `test_lock_order_board.py`: `test_recorder_fails_on_project_after_task`, `test_recorder_fails_on_key_order`, `test_recorder_fails_on_upgrade` (`disclosure_revision`, `task`), `test_recorder_requires_ascending_id_sort` (no sort, `DESC`, another leading key, subquery sort, and the good ascending form) |
| AC5 | `test_lock_order_concurrency.py`, with the arrival order asserted: `test_opposite_moves_across_two_columns` (2 orders), `test_reorder_against_move_on_one_column` (2 orders), `test_adversarial_opposite_column_order_deadlocks` |
| AC6 | `test_lock_order_concurrency.py::test_move_against_team_change` (move first, team change first) |
| AC7 | `test_lock_inventory.py`: `test_every_lock_site_is_listed`, `test_every_path_has_tests`, `test_adversarial_new_sites_found`. Only the call forms that the scan detects. A second call in a listed function and row locks in SQL text are outside AC7 |
| AC8 | Review of the diff, `CHANGELOG.md`, `log/changelog-2026-12-09.md`, `log/changelog-2026-12-10.md` and the PR draft |

## Assignee add order
- Not an acceptance criterion of packet 035 (David, PM-44 A, 2026-12-10).
- The fix packet for the assignee add (PM-40 A) owns this criterion. The assignee add locks the actor and assignee `user` rows in ascending ID order.
- Packet 035 keeps two tests:
  - `test_assignee_add`, the full check, as `xfail(strict=True)`
  - `test_assignee_add_known_gap`, which states the current behaviour.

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
4. Round 2: `lock_task_rows()` left out the rows of Finance review, as a query that skips unreadable rows does.
   - `test_reorder_respace` and `test_reorder_repair` failed. The respace or repair UPDATE then took the first lock on the unreadable card, with mode `No Key Update` instead of `For No Key Update`.
   - `test_reorder` passed, as expected. It has no unreadable card.

## Round 2: new tests on the old recorder
- `test_recorder_requires_ascending_id_sort` ran against the round 1 recorder of `75164d9`. The `desc` and `subquery-sort` cases failed: the old check accepted both forms and then sorted the keys itself.
- The `no-sort`, `other-key-first` and `ascending-id` cases passed on both recorders.
- With the round 2 recorder, all 5 cases pass.

## Edge cases
- From spec:
  - A lock again in the same or a weaker mode is not a new lock. The team change increment is this case: `test_team_change` checks that it adds no lock.
  - A row that the transaction inserted is not visible to the recorder. `test_create_project_task` expects no task row lock.
  - The operational team change has no project lock: `test_team_change[None]`.
  - The reorder locks every task row of the named column: `test_reorder` creates three tasks. `test_reorder_respace` and `test_reorder_repair` add an unreadable card that the rank write changes.
- Additional adversarial cases:
  1. `test_recorder_fails_on_upgrade`: `FOR SHARE` and then an UPDATE of the same row is reported as an upgrade on `disclosure_revision` and on `task`. The order check alone passes there.
  2. `test_recorder_requires_ascending_id_sort`: two task rows in one statement are reported without a top-level ascending ID sort. `DESC` and a sort in a subquery are reported too.
  3. `test_recorder_fails_on_key_order`: task rows in falling ID order, and a column lock after a task row, fail.
  4. `test_adversarial_opposite_column_order_deadlocks`: the same barrier with two column locks in opposite order gives `DeadlockDetected`. So the overlap of the concurrency tests is real.
  5. `test_adversarial_new_sites_found`: a new FOR clause, advisory lock in SQL text, task delete and task child insert are each found. A docstring that names the lock function is not.
  6. `test_move_against_team_change`: the second write must wait for a lock before the first one commits.
  7. `test_assignee_add_known_gap`: the test accepts exactly one statement with no fixed order, the `task_assignment` insert. Any other fails it. It claims no order for the two `user` rows.
  8. `test_assignee_add`: `xfail(strict=True)`. A fix of the gap makes it pass, and the strict mark then fails the run until the mark comes off.
  9. `test_reorder_repair`: the moved card goes to the bottom, so the visible order changes and the outbox lock is in the list. A Move to top of the card at the top changes nothing and publishes nothing.

## Notes
- Flaky risks:
  - The barrier has a 10-second timeout, so a stuck test fails and does not hang.
  - `_wait_for_any_lock_wait()` polls `pg_stat_activity` every 50 milliseconds for at most 10 seconds. It waits for a condition. It does not set the interleaving.
  - The concurrency tests ran 5 times in a row with no failure (PR draft, "Validation").
  - Open risk (Codex finding 5, round 3): the barrier releases both writes before the first contested lock. So a run can pass without contention at the column lock. A follow-up adds a hold at the first contested lock.
- Determinism considerations:
  - Each concurrency test runs both request orders as separate cases. The barrier tests assert the arrival order of each case.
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
