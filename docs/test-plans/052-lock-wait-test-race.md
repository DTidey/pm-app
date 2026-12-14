# Test Plan: lock-wait-test-race

Path: `docs/test-plans/052-lock-wait-test-race.md`

## What changed
- `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move` starts the retirement only after the move holds its locks.
- The test then waits until a backend waits for a lock of the move backend, not for any lock wait.
- Round 2: the test uses `_hold_after_with_pid()` and `_ordered()` of `api/tests/test_lock_order_assignees.py`. Both browsers exist before the move starts.
- Round 2: the new helper `keep_held_hand_off_open()` in `api/tests/live_support.py` raises the send deadline and the backstop of a held hand-off to 30 seconds.
- Round 2: `gate_before_locks()` and `gate_after_check()` in `api/tests/test_live_at102.py` call it. `gate_after_check()` records the PID of the held hand-off.
- Round 2: `test_hand_off_first_sign_out_waits`, `test_point1_hand_off_first` and `test_hand_off_holds_lock_first` wait for a backend that the held hand-off blocks.
- No application code changes. The spec lists the audit of the other lock-wait tests.

## Acceptance tests (06)
- AT-13 (C, 06-delivery-and-acceptance): part. An authorised user reopens Done.
- AT-106 (C, 03-access-control): part, the mechanism. A write runs against a concurrent change with a controlled pause.
- AT-102 (C / P, 03-access-control): part. Point 1 with the hand-off first, and the concurrent sign-out.
- AT-89 (C, 03-access-control): part. The hand-off holds the session lock first.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-13 | The move out of Done to To Do gives 200 (DEC-43, team not retired) | API | `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move` |
| AT-106 | A retirement waits for a move out of Done, then gets `409 team_has_outstanding_work` (DEC-41.1, AC-28, DEC-29.4) | API | `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move` |
| AT-102 | Point 1, hand-off first | API, WebSocket | `api/tests/test_live_at102.py::test_point1_hand_off_first` |
| AT-102 | Point 1, revocation first | API, WebSocket | `api/tests/test_live_at102.py::test_point1_revocation_first` |
| AT-102 | Point 2, queued events | API, WebSocket | `api/tests/test_live_at102.py::test_point2_queued_events` |
| AT-102 | Concurrent sign-out, sign-out first | API, WebSocket | `api/tests/test_live_at102.py::test_sign_out_first_stops_frame` |
| AT-102 | Concurrent sign-out, hand-off first | API, WebSocket | `api/tests/test_live_at102.py::test_hand_off_first_sign_out_waits` |
| AT-89 | The hand-off holds the session lock first | API, WebSocket | `api/tests/test_live_handoff.py::test_hand_off_holds_lock_first` |

## Acceptance criteria coverage
- AC1: `test_retirement_after_concurrent_move` calls `_ordered()`. It awaits `hold.arrived` with a timeout of `HOLD_SECONDS` before it starts the retirement.
- AC2: `_ordered()` calls `_wait_until_blocked_by(world.engine, hold.pid)`.
- AC3: the same test checks 200 `todo` for the move, `409 team_has_outstanding_work` for the retirement, and `retired = false`.
- AC4: the audit table of the spec, with the three questions and the grep command.
- AC5: `git diff --stat main` lists test files and documents only. The stress runs below pass.
- AC6: `gate_before_locks()`, `gate_after_check()` and `test_hand_off_holds_lock_first` call `keep_held_hand_off_open()`.
- AC7: the three hand-off-first tests call `_wait_until_blocked_by()` with the PID of the held hand-off.

## Reproduction
Temporary tests (not committed) start the second party late:
- The retirement test: `run_protected_write()` of the task service sleeps 1 second first.
- The tests with a send deadline hold: the sign-out or the removal starts 1.5 seconds late.
- The tests with a backstop hold: the sign-out or the removal starts 2.5 seconds late.

Results:
- Round 1, before the fix: the retirement test failed with "AssertionError: the write never waited for a lock", the message of CI. The audit log showed `team.retired`.
- Round 2, before the fix: 5 of the 6 hand-off variants failed. `test_point1_hand_off_first` passed, but the late removal did not wait for the hand-off.
- After the fix: every delayed variant passes.

## Stress runs
- 20 separate pytest runs, each with a new test container. pytest-repeat is not installed, so a shell loop runs them. No new dependency.
- Round 1: each run held the retirement test and its delayed variant. Result: 20 of 20 runs passed.
- Round 2: each run held the 7 changed tests and the 7 delayed variants, that is 14 tests. Result: 20 of 20 separate runs passed, with 280 test passes and 0 failures.

## Edge cases
- From spec:
  - A first party that never reaches its hold fails the test at the `arrived` or `entered` timeout.
  - A lock wait of another backend does not satisfy the wait.
  - A retry of the move records the PID of the retry.
  - `test_hand_off_holds_lock_first` uses the last PID before `entered`, because the connection runs one hand-off at a time.
- Additional adversarial cases:
  - The move is delayed by 1 second before its transaction. The test still orders the two writes and passes.
  - The retirement is not done when the wait ends (`assert not waiting.done()` in `_ordered()`). A retirement that commits first fails the test.
  - The final team state is read from the database. A retirement that commits despite the outstanding task fails the test.
  - The sign-out and the removal start 1.5 seconds late, after the old send deadline. The hand-off still holds, and the frame still arrives first.
  - The sign-out and the removal start 2.5 seconds late, after the old backstop. The held transaction stays open.

## Notes
- Flaky risks: low. The order comes from an event, the wait checks `pg_blocking_pids()`, and the hold lasts 30 seconds. The poll interval of 50 milliseconds is not an ordering sleep.
