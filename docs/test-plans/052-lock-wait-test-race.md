# Test Plan: lock-wait-test-race

Path: `docs/test-plans/052-lock-wait-test-race.md`

## What changed
- `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move` starts the retirement only after the move holds its locks.
- The test then waits until a backend waits for a lock of the move backend, not for any lock wait.
- The test reuses `_hold_after_with_pid()` and `_wait_until_blocked_by()` of `api/tests/test_lock_order_assignees.py`.
- No application code changes. The spec lists the audit of the other lock-wait tests.

## Acceptance tests (06)
- AT-106 (C, 03-access-control): part, the mechanism. A write runs against a concurrent change with a controlled pause.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-106 | A retirement waits for a move out of Done (DEC-43, AC-28, DEC-29.4) | API | `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move` |

## Acceptance criteria coverage
- AC1: `test_retirement_after_concurrent_move` awaits `hold.arrived` with a timeout of `HOLD_SECONDS` before it starts the retirement.
- AC2: the same test calls `_wait_until_blocked_by(world.engine, hold.pid)`.
- AC3: the same test checks 200 `todo` for the move, `409 team_has_outstanding_work` for the retirement, and `retired = false`.
- AC4: the audit table of the spec.
- AC5: `git diff --stat main` lists one test file and documents only. The stress runs below pass.

## Reproduction
- A temporary test (not committed) patched `run_protected_write()` of the task service to sleep 1 second first. Then it ran the test.
- Before the fix: it failed with "AssertionError: the write never waited for a lock", the message of CI. The audit log showed `team.retired`.
- After the fix: it passes.

## Stress runs
- 20 separate pytest runs, each with a new test container. Each run holds the changed test and the delayed reproduction.
- pytest-repeat is not installed, so a shell loop runs them. No new dependency.
- Result: 20 of 20 runs passed. That is 40 test passes and 0 failures.

## Edge cases
- From spec:
  - A move that never reaches `_apply_move()` fails the test at the `arrived` timeout.
  - A lock wait of another backend does not satisfy the wait.
  - A retry of the move records the PID of the retry.
- Additional adversarial cases:
  - The move is delayed by 1 second before its transaction. The test still orders the two writes and passes.
  - The retirement must still be running when the wait ends (`assert not retiring.done()`). A retirement that commits first fails the test.
  - The final team state is read from the database. A retirement that commits despite the outstanding task fails the test.

## Notes
- Flaky risks: low. The order comes from an event and the wait checks `pg_blocking_pids()`. The poll interval of 50 milliseconds is not an ordering sleep.
