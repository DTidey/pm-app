# Test Plan: assignee-user-lock-order

Path: `docs/test-plans/041-assignee-user-lock-order.md`

Spec: `docs/specs/041-assignee-user-lock-order.md`

## What changed
- `api/src/pm/modules/tasks/assignees.py`: the new helper `_lock_users()` locks the actor and the assignee `user` rows `FOR KEY SHARE` in one statement with `ORDER BY id`. `_insert()` calls it before the `task_assignment` insert.
- `api/tests/test_lock_order_board.py`:
  - `test_assignee_add` loses its `xfail(strict=True)` mark and has 3 cases.
  - `test_assignee_add_known_gap` is removed. It stated the old behaviour, which is gone.
  - New: `test_assignee_add_without_insert_locks_no_user`, `test_dev_seed_seed_lock_modes` and `test_dev_seed_restore_lock_modes`.
- `api/tests/test_lock_order_assignees.py` (new): the concurrency tests.
- `api/tests/test_lock_inventory.py`: the new lock site `_lock_users` and the new test names.
- No route, answer, event, notification, migration or web change.

## How the tests run
- The tests run on PostgreSQL 17 in testcontainers (`make test`), in the identity database of the packet 007 tests.
- The assignee tests call `add_assignee()` directly on the runtime role, as in packet 035.
- `LockRecorder` (packet 035) reads the row locks of each statement with `pgrowlocks`, with their modes. `_check()` runs `assert_dec_29_4()` and compares the exact lock records:
  - the steps only go forward, and inside one step and table the keys only go up
  - no row is locked again in a stronger mode
  - every statement that newly locks two rows of one table ends with `ORDER BY <table>.id FOR ...`
  - the list of (step, table, key, first mode) equals the expected list.
- `test_assignee_add` asserts that `owner` has a lower ID than `contributor`. So the case names "actor-lower-id" and "actor-higher-id" describe a real order.
- The `dev-seed` tests call `dev_seed()` in one transaction of the owner async engine. `main()` creates its own engine, which the recorder cannot attach to. The packet 038 tests already cover `main()`.
- The restore test applies the damage of the packet 038 restore test. It also sets `admin` to Contributor and `owner` to Portfolio viewer, so the run writes two roles on rows that it holds `FOR UPDATE`.
- Concurrency:
  - `_barrier_before_insert()` patches `assignees._insert` with the `_Overlap` barrier of packet 035. Each add then holds the revision, the project and its task row, and has no `user` lock yet. The test starts the second add only after the first one waits at the barrier, and asserts the arrival order.
  - `test_assignee_add_against_bootstrap` uses the `_hold_after()` hold of packet 036. It holds the add after `_insert()`, or the bootstrap after `lock_profiles()`. Then it starts the other write and waits until a backend waits for a lock (`pg_stat_activity`). Then it releases the hold.
  - `_spy_on_retries()` (packet 035) records the SQLSTATE of every database error that reaches the retry check of `run_protected_write()`. Each test asserts an empty list.
- No test uses a sleep to order the writes. The lock wait check polls `pg_stat_activity`, as in packet 035.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_lock_order_board.py::test_assignee_add` (`actor-lower-id`, `actor-higher-id`, `self`) |
| AC2 | `api/tests/test_lock_order_board.py::test_assignee_add_without_insert_locks_no_user` (`ineligible`, `unknown`, `existing`) |
| AC3 | `api/tests/test_lock_order_assignees.py`: `test_opposite_assignee_adds` (2 orders), `test_assignee_add_against_bootstrap` (`add` first, `bootstrap` first). 5 runs in a row |
| AC4 | `api/tests/test_lock_order_board.py`: `test_dev_seed_seed_lock_modes`, `test_dev_seed_restore_lock_modes` |
| AC5 | `api/tests/test_task_assignees_api.py` and the other existing tests, not changed. Review of the diff |
| AC6 | `api/tests/test_lock_inventory.py`: `test_every_lock_site_is_listed`, `test_every_path_has_tests`. Review of the documents |

## Mapping to the acceptance tests in 06
- AT-106 (C, AC-28): `test_opposite_assignee_adds` and `test_assignee_add_against_bootstrap` are mechanism evidence only. By DEC-45.15, each AT-106 scenario is a gate of the increment that delivers its feature. No AT-106 scenario uses the assignee add.
- N-002 (DEC-30.1, GATE-I2): `test_assignee_add` closes the one gap of the packet 035 lock-order evidence.
- AT-42 (C, TK-03): the existing assignee tests pass without change. The add keeps its rules and answers.

## Test-first evidence
- The tests ran on `bc9727c` with the new tests only (`5bf7509`) and `PYTHONPATH` on the worktree `api/src`. Result: 3 failed and 35 passed in the three lock test files.
- The 3 failures:
  - `test_assignee_add[actor-lower-id]` and `test_assignee_add[actor-higher-id]`. The recorder reported `2 user rows: INSERT INTO task_assignment ...`, a statement with no fixed lock order.
  - `test_every_lock_site_is_listed`: the list holds the new site `_lock_users`, which did not exist yet.
- With the fix (`6936896`), all 38 cases pass.
- These cases passed before and after the fix:
  - `test_assignee_add[self]`: one `user` row has no order to fix. It guards against a second lock statement.
  - `test_assignee_add_without_insert_locks_no_user`: it guards the place of the new lock.
  - The concurrency tests: `FOR KEY SHARE` locks do not conflict with each other, so the old code had no deadlock in these interleavings. They guard the fix against a stronger mode.
  - The `dev-seed` tests: the packet 038 code already takes the modes of the spec and upgrades no lock. No `dev-seed` code changes.

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_assignee_add_without_insert_locks_no_user[unknown]`: a random user ID that does not exist. The add answers `422` and locks no `user` row.
2. `test_assignee_add_without_insert_locks_no_user[ineligible]`: an existing Portfolio viewer. If the lock came before the eligibility check, it locks this row and the exact list fails.
3. `test_assignee_add_without_insert_locks_no_user[existing]`: a second add of the same person commits with no `user` lock and no outbox lock.
4. `test_assignee_add_against_bootstrap[bootstrap]`: the bootstrap holds the assignee row `FOR UPDATE`, a mode that conflicts with `FOR KEY SHARE`. The add waits at step 1 and never reaches the `user` row while the bootstrap holds it.
5. `test_dev_seed_restore_lock_modes`: two role writes on rows held `FOR UPDATE`. An upgrade or a missed lock fails the exact list.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run pytest api/tests/test_lock_order_board.py api/tests/test_lock_order_assignees.py api/tests/test_lock_inventory.py -q
for i in 1 2 3 4 5; do UV_NO_SYNC=1 PYTHONPATH=api/src uv run pytest api/tests/test_lock_order_assignees.py -q; done
make lint
make test
make security
make precommit
```
