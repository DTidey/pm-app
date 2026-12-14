# Lock wait test race

**Spec file:** `docs/specs/052-lock-wait-test-race.md`  
**Spec slug:** lock-wait-test-race  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-14

## Problem statement
- The required check `test` failed once on PR #87, commit `6c45526`, on 2026-12-14. The result was 1 failed and 3512 passed. A rerun passed.
- The failed test: `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move`, with "AssertionError: the write never waited for a lock".
- Goal: make this test deterministic. Find and fix the same race in other tests.
- Expected outcome: the test result depends only on the application behaviour, not on the speed of the CI runner. The application code does not change.

## Cause
The test checks that a team retirement waits for a concurrent move out of Done (AC6 adversarial of packet 023).

The test before this packet did these steps:
1. It patched `_apply_move()` to run, then wait for an event with its transaction open.
2. It started the move in a background task.
3. It started the retirement in a background task at once.
4. It waited until any backend of the database waited for a lock, at most 10 seconds.

The move takes the `disclosure_revision` row FOR SHARE only when it reaches `protected_write()`. Before that, the API checks the session and opens a connection. No step made the test wait for the move to reach its pause. So on a slow runner the retirement can start first:
- The retirement takes `disclosure_revision` FOR UPDATE.
- The task is still in Done, so the team has no outstanding work. The retirement commits.
- The move waits only for a short time, or not at all. Then it gets `409 team_retired`.
- No backend waits for a lock long enough for the poll to see it. After 10 seconds the poll fails with the message of CI.

Evidence:
- Code reading: `move_task()` in `api/src/pm/modules/tasks/service.py` and `run_protected_write()` in `api/src/pm/policy/write.py`.
- Reproduction: a local test (not committed) patched the move to start its transaction 1 second late. The old test then failed with the same message as CI. The audit log showed `team.retired`, so the retirement committed first. With the fix, the same delayed run passes.

A second weakness: the old wait counted any backend of the database that waits for a lock. It did not check that the move blocks the waiting backend.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-43 | C | 07-decision-register.md | Tested, not changed: a retirement that waits for a move out of Done sees the outstanding task |
| AC-28 | C | 03-access-control.md | Tested, not changed: the authority check runs in the write transaction, after the locks |
| DEC-29.4 | C | 07-decision-register.md | Tested, not changed: one lock order. The retirement waits for the `disclosure_revision` lock of the move |
| AT-106 | C | 03-access-control.md | Part, the mechanism: a write runs against a concurrent change with a controlled pause |

## Scope
In scope:
- `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move`.
- An audit of every test that starts a concurrent write and then waits for a lock wait. The audit table is below.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- A change under `api/src/` or `web/src/`.
- Migrations, dependencies, E2E, `docs/requirements/`, `docs/ARCHITECTURE.md`, ADRs and `.github/`.
- A change to tests that the audit marks "already safe".

## Assumptions
- The flake is a test race, not an application bug. The reproduction confirms this: both orders give the serial result of their order. The application behaviour does not change.

## Proposed behavior / API
### Public interface
- No change. The packet changes one test.
- The test reuses two existing helpers of `api/tests/test_lock_order_assignees.py` (packet 044):
  - `_hold_after_with_pid()`: it runs the patched function, records the backend PID of its transaction, sets `arrived`, then waits for `release`.
  - `_wait_until_blocked_by()`: it waits until a backend waits for a lock that the named PID holds (`pg_blocking_pids()`), at most 10 seconds.
- No new helper and no copy of a helper.

### Inputs / outputs
- Inputs: the existing move and retirement routes.
- Outputs: test results.
- Error handling: no change.

### Examples
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest \
  api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move -q
```

## Acceptance criteria
- AC1: `test_retirement_after_concurrent_move` starts the retirement only after the move has run `_apply_move()` and holds its locks. The test waits for this with a timeout of `HOLD_SECONDS`.
- AC2: The test then waits until a backend waits for a lock that the backend of the move holds (`pg_blocking_pids()`). A lock wait of another backend does not satisfy the wait.
- AC3: The test keeps its expected results: the move gives 200 with status `todo`, the retirement gives `409 team_has_outstanding_work`, and the team stays active.
- AC4: The spec lists every audited test with "fixed" or "already safe" and the reason.
- AC5: The packet changes no application code and adds no dependency. 20 separate runs of the changed test pass. 20 runs with the move delayed by 1 second also pass.

## Audit
Two questions for each test:
- Order: does the first party hold its lock before the second party starts?
- Backend: does the wait check the right backend?

A hold is "event-ordered" when the test awaits an event that the first party sets after it took its locks. A hold is "synchronous" when the test takes the lock on its own connection before it starts the second party.

| File | Test or helper | Result | Reason |
|---|---|---|---|
| `test_task_move_retired.py` | `test_retirement_after_concurrent_move` | Fixed | The retirement started before the move held its lock. Now event-ordered, and the wait checks the backend that the move blocks |
| `test_task_move_retired.py` | `test_move_after_concurrent_retirement` | Already safe | `_while_change_holds()` holds synchronously. Only the move can wait |
| `test_admin_concurrency.py` | `_while_change_holds()` and its three tests | Already safe | The change connection takes its locks synchronously before the write starts. The holder is idle in its transaction. Only the write can wait for a lock |
| `test_task_team_access.py` | `_ordered()` and its tests | Already safe | Event-ordered by `_hold_after()`. The holder is idle. Only the second write can wait |
| `test_outbox_access.py` | the test that uses `_ordered()` | Already safe | Same helper as `test_task_team_access.py` |
| `test_project_link_access.py` | `_revoke_first()` and `_ordered()` | Already safe | Event-ordered by `Hold` and `_hold_after()`. Only the second party can wait |
| `test_lock_order_concurrency.py` | `test_move_against_team_change` | Already safe | Event-ordered by `_hold_after()` on `_lock_task()`. Only the second write can wait |
| `test_lock_order_concurrency.py` | `test_drop_against_reorder_in_destination` | Already safe | Event-ordered by `_PidHold`. `_column_waiter()` matches the advisory lock key, and the test checks `pg_blocking_pids()` |
| `test_lock_order_assignees.py` | `_ordered()` and its tests | Already safe | Event-ordered with the PID of the holder. `_wait_until_blocked_by()` checks the blocked backend |
| `test_protected_write.py` | `test_waits_for_access_change`, `test_access_change_waits_for_write`, `test_opposite_order_does_not_deadlock`, `test_access_changes_are_ordered` | Already safe | Synchronous holds. `_wait_for_lock_wait()` checks the PID of the waiting connection |
| `test_operator_access.py` | `test_operator_waits_for_write` | Already safe | Synchronous hold (`protected_write()` on the holder). Only the operator command can wait |
| `test_operator_access.py` | `test_write_waits_for_operator`, `test_operators_never_overlap` | Already safe | Event-ordered by `_hold_first_bump()` (a thread event). Only the second party can wait |
| `test_outbox_publish.py` | `test_concurrent_publishers` | Already safe | Event-ordered by `_hold_publisher_a()`. The wait checks an advisory lock wait. Only publisher B takes that lock |
| `test_scale_load.py` | `test_revision_row_deleted_while_load_waits` | Already safe | Synchronous hold. `LOAD_WAITS` matches the statement of the load |
| `test_live_at102.py` | `test_hand_off_first_sign_out_waits` | Already safe | Event-ordered by `gate.entered`. The wait counts lock waits of the runtime role, and only the sign-out can wait |
| `test_live_cancel.py` | `test_close_cancels_a_lock_wait` | Already safe | Synchronous hold. Only the hand-off on the runtime role can wait |
| `test_live_handoff.py` | `test_sign_out_commits_first` | Already safe | Synchronous hold (the session delete). Only the hand-off can wait |
| `test_live_handoff.py` | `test_hand_off_holds_lock_first` | Already safe | Event-ordered by `entered`. Only the sign-out can wait |
| `test_notification_purge.py` | the purge under a held `disclosure_revision` | Already safe | Synchronous hold. The test checks only that the purge is not done. It does not wait for a lock wait, so it cannot fail at random |
| `test_task_edit_concurrency.py`, `test_task_activity.py` | the overlap tests | Already safe | They use the arrival barrier of `_overlap()` or `force_move_overlap()`, not a lock-wait poll |

## Security considerations
- Auth/authz impact: none. The test checks the AC-28 ordering. It does not change it.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The test uses the existing synthetic sessions.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none. The test uses a PostgreSQL 17 test container.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: no meaningful security impact. The diff holds one test file and documents only.

## Edge cases
- The move retries after a deadlock or a lock timeout. `_hold_after_with_pid()` then records the PID of the retry. A retry does not occur in this test, because the retirement waits for the move.
- The move never reaches `_apply_move()`, for example after a refusal. The test then fails at the `arrived` timeout, with a clear cause.
- The retirement waits for a lock of another backend. `_wait_until_blocked_by()` ignores it.

## Test guidance
- AC1 -> `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move`, the `arrived` wait
- AC2 -> the same test, `_wait_until_blocked_by(world.engine, hold.pid)`
- AC3 -> the same test, the result checks
- AC4 -> the audit table of this spec
- AC5 -> `git diff --stat main`. The stress runs in the test plan.

## Open risks
- Other tests keep `_wait_for_any_lock_wait()`. The audit shows that only the second party can wait in each of them. A later test that runs a background database task during the wait can make this helper pass for the wrong reason.

## Decision log
- 2026-12-14: reuse the PID hold and the blocked-by wait of packet 044. They already solve both weaknesses, so a new helper or a copy is not necessary.
- 2026-12-14: the tests marked "already safe" stay unchanged. The packet keeps the change to the test with the real race.
