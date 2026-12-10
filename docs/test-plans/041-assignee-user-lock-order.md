# Test Plan: assignee-user-lock-order

Path: `docs/test-plans/041-assignee-user-lock-order.md`

Spec: `docs/specs/041-assignee-user-lock-order.md`

## What changed
- `api/src/pm/modules/tasks/assignees.py`: the new helper `_lock_users()` locks the actor and the assignee `user` rows `FOR KEY SHARE` in one statement with `ORDER BY id`. `_insert()` calls it before the `task_assignment` insert.
- `api/tests/test_lock_order_board.py`:
  - `test_assignee_add` loses its `xfail(strict=True)` mark and has 3 cases.
  - `test_assignee_add_known_gap` is removed. It stated the old behaviour, which is gone.
  - New: `test_assignee_add_without_insert_locks_no_user`, `test_dev_seed_seed_lock_modes` and `test_dev_seed_restore_lock_modes`.
  - Round 2 (Codex finding 1): the adversarial tests `test_assignee_add_operational_task`, `test_assignee_add_forbidden_actor_locks_no_user` and `test_assignee_add_failure_after_insert_releases_user_locks`.
- `api/tests/test_lock_order_assignees.py` (new): the concurrency tests.
  - Round 2 (Codex finding 2): the hold records the backend PID of the first write. The test waits for a backend that this PID blocks.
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
- What the recorder proves for AC1 (round 3, Codex nit 2):
  - It proves the recorded `user` locks, their modes, their place at step 5 and their ascending ID order.
  - It does not prove that one statement takes both locks. Two separate statements in ascending ID order also pass. The spec lists this as an open risk.
  - A new lock of a row that the transaction holds in the same mode or stronger leaves the record unchanged.
- The `dev-seed` tests call `dev_seed()` in one transaction of the owner async engine. `main()` creates its own engine, which the recorder cannot attach to. The packet 038 tests already cover `main()`.
- The restore test applies the damage of the packet 038 restore test. It also sets `admin` to Contributor and `owner` to Portfolio viewer, so the run writes two roles on rows that it holds `FOR UPDATE`.
- Concurrency:
  - `_barrier_before_insert()` patches `assignees._insert` with the `_Overlap` barrier of packet 035. Each add then holds the revision, the project and its task row, and has no `user` lock yet. The test starts the second add only after the first one waits at the barrier, and asserts the arrival order.
  - `test_assignee_add_against_bootstrap` uses `_hold_after_with_pid()`. It holds the add after `_insert()`, or the bootstrap after `lock_profiles()`. It records the backend PID of the holding transaction.
  - Then the test starts the other write. `_wait_until_blocked_by()` waits until a backend lists that PID in `pg_blocking_pids()`. Then the test releases the hold.
  - Round 2 (Codex finding 2): before, the test accepted any backend that waited for any lock.
  - `_spy_on_retries()` (packet 035) records the SQLSTATE of every database error that reaches the retry check of `run_protected_write()`. Each test asserts an empty list.
- No test uses a sleep to order the writes. The lock wait check polls `pg_stat_activity`, as in packet 035.
- `test_assignee_add_failure_after_insert_releases_user_locks` patches `record_task_activity` in `assignees.py` to raise. That step runs after the insert. A second transaction of the owner role then takes both `user` rows `FOR UPDATE NOWAIT`. A lock that stayed gives an error at once.
- `test_assignee_add_forbidden_actor_locks_no_user` archives the task with SQL first. A Portfolio viewer reads no task record (AC-02), so a viewer gets `404` before the task lock. The archived task gives `403` after it.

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
- AT-106 (C, AC-28, 03-access-control.md, section 5.5, listed in the 06 index): `test_opposite_assignee_adds` and `test_assignee_add_against_bootstrap` are mechanism evidence only. By DEC-45.15, each AT-106 scenario is a gate of the increment that delivers its feature. No AT-106 scenario uses the assignee add.
- N-002 (DEC-30.1, GATE-I2): `test_assignee_add` closes the one gap of the packet 035 lock-order evidence.
- AT-05 (C, one responsible team, equal assignees): `test_add_assignee` and `test_cards_show_assignees` in `api/tests/test_task_assignees_api.py` (packet 019) pass without change. The add keeps its rules and answers. Packet 019 maps the same tests to AT-05.
- Round 2 (Codex finding 2 of the docs review): round 1 cited AT-42, the report counting test. No test of this packet exercises reports.

## Round 3
- Merge of `main` at `62180cc` (packet 040). Only `CHANGELOG.md` and `log/changelog-2026-12-10.md` had conflicts. Main's entries come first. No code or test file had a conflict.
- Codex nit 1: `_ordered()` and `_in_order()` in `test_lock_order_assignees.py` run the writes in an `asyncio.TaskGroup` with write factories. A failed wait or assertion cancels and joins every started write.
  - A mutation check (not committed) made the lock wait fail. Both bootstrap cases failed with no teardown error and no hang.
  - The packet 041 tests in `test_lock_order_board.py` start no asyncio task.
- Codex nit 2: "How the tests run" and "Test-first evidence" now say only what the recorder proves for AC1 and for the self case.
- Codex nit 3: the spec names the request body field `AssigneeAdd.user_id`, not a path parameter.

## Test-first evidence
- The tests ran on `bc9727c` with the new tests only (`5bf7509`) and `PYTHONPATH` on the worktree `api/src`. Result: 3 failed and 35 passed in the three lock test files.
- The 3 failures:
  - `test_assignee_add[actor-lower-id]` and `test_assignee_add[actor-higher-id]`. The recorder reported `2 user rows: INSERT INTO task_assignment ...`, a statement with no fixed lock order.
  - `test_every_lock_site_is_listed`: the list holds the new site `_lock_users`, which did not exist yet.
- With the fix (`6936896`), all 38 cases pass.
- These cases passed before and after the fix:
  - `test_assignee_add[self]`: one `user` row has no order to fix. It checks the one recorded row lock and its mode.
    - Round 3 (Codex nit 2): it does not detect a second statement that locks the same row in the same mode. The record does not change then.
  - `test_assignee_add_without_insert_locks_no_user`: it guards the place of the new lock.
  - The concurrency tests: `FOR KEY SHARE` locks do not conflict with each other, so the old code had no deadlock in these interleavings. They guard the fix against a stronger mode.
  - The `dev-seed` tests: the packet 038 code already takes the modes of the spec and upgrades no lock. No `dev-seed` code changes.

## Adversarial cases
Beyond the edge cases and the acceptance criteria of the spec (round 2, Codex finding 1). Each test runs on PostgreSQL 17 through the lock recorder:
1. `test_assignee_add_operational_task`: an operational task has no project. The contributor, with the higher ID, assigns the owner. The exact records have no step 2. The two `user` rows come at step 5, in ascending ID order.
2. `test_assignee_add_forbidden_actor_locks_no_user`: the owner can read the archived task but has no assign right. The add answers `403` after the task row lock, takes no `user` lock and rolls back.
3. `test_assignee_add_failure_after_insert_releases_user_locks`: the step after the insert raises. The transaction rolls back after the ordered `user` locks. No assignment row stays. A second transaction takes both `user` rows `FOR UPDATE NOWAIT`.

Round 1 listed the cases of AC2, AC3 and AC4 here. The AC table holds them now.

Test-first for the round 2 cases, on the `bc9727c` app code with the round 2 tests:
- `test_assignee_add_operational_task` and `test_assignee_add_failure_after_insert_releases_user_locks` fail. The recorder reports the `task_assignment` insert as a statement with no fixed lock order.
- `test_assignee_add_forbidden_actor_locks_no_user` passes. It guards the place of the new lock.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run pytest api/tests/test_lock_order_board.py api/tests/test_lock_order_assignees.py api/tests/test_lock_inventory.py -q
for i in 1 2 3 4 5; do UV_NO_SYNC=1 PYTHONPATH=api/src uv run pytest api/tests/test_lock_order_assignees.py -q; done
make lint
make test
make security
make precommit
```
