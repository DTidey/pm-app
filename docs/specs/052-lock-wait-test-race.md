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
- Round 2 (Codex review of `0226e3a`): the audit missed hand-off holds that an application deadline ends early, and two ADR-0008 spike tests. Round 2 fixes the hand-off tests and completes the audit.
- Round 3 (Codex review of `24c8215`): the blocked-by poll had an iteration bound, not a time bound. Four more tests had a fixed sleep, an early deadline or a wrong exit order. Round 3 fixes them and adds a sweep with grep commands.

## Cause
### The retirement test (round 1)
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

### The held hand-offs (round 2)
`hand_off()` in `api/src/pm/live/handoff.py` bounds its own transaction:
- `SET_BACKSTOP` sets `idle_in_transaction_session_timeout` to 2 seconds. A test pause leaves the backend idle in its transaction, so the server ends the session after 2 seconds.
- `SEND_DEADLINE_SECONDS` is 1 second. `_access_step()` runs under `asyncio.timeout_at()` with this deadline. A pause inside the access check ends after about 1 second, and the hand-off rolls back.

So a test pause in a hand-off holds the locks for 1 or 2 seconds only. The tests below then depend on the speed of the runner:
- `gate_after_check()` pauses inside the access check. `test_hand_off_first_sign_out_waits` and `test_point1_hand_off_first` use it.
- `gate_before_locks()` pauses after `SET_BACKSTOP`. `test_point1_revocation_first`, `test_point2_queued_events` and `test_sign_out_first_stops_frame` use it.
- `test_hand_off_holds_lock_first` pauses before the send. It raised the send deadline to 10 seconds, but not the backstop.

Evidence: a temporary test (not committed) started the second party late. The delay was 1.5 seconds for a send deadline hold and 2.5 seconds for a backstop hold.
- Before the fix, 5 of the 6 delayed variants failed. Examples are a close with `4002 unavailable` and a timeout.
- `test_point1_hand_off_first` passed with the delay, for the wrong reason. It opened the gate after a fixed 0.5 seconds, so the late removal never waited for the hand-off.
- After the fix, all 6 delayed variants pass.

### The round 3 findings
- `_wait_until_blocked_by()` ran 200 iterations. Each iteration opens a connection and runs a query, so a slow runner can stretch the poll past the 30-second hold.
- `test_live_round4.py::test_closure_deadline_fails_closed` slept 0.5 seconds and assumed that the hand-off then waits on the session row.
- `test_notification_purge.py::test_purge_waits_for_an_access_change` slept 0.5 seconds and then checked that the purge is not done. A purge that does not start within 0.5 seconds also passes this check.
- `test_live_cancel.py::test_close_cancels_a_lock_wait` set a 1.5-second session deadline before it started the server and the client. A slow setup ends the session before the hand-off waits for the lock.
- `test_scale_load.py::test_revision_row_deleted_while_load_waits` entered the holder before the thread pool. So a failed wait joined the load, which waits for the lock of the holder, and the test hung.

Evidence: temporary tests (not committed) ran each old test with a delay or a forced failure.
- The live cancel test with a 2-second slower setup failed with `TimeoutError`.
- The scale load test with a forced failure of `_wait_for()` hung until a 240-second outer timeout killed it.
- The closure deadline test with the event hand-off 1 second late passed, but the closure started before the hand-off waited on the row.
- The purge test with the purge 1 second late passed, but the purge did not reach the lock before the check.
- After the fix, all four variants pass. The scale load variant now fails at once with the forced error, as expected.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-41.1 | C | 07-decision-register.md | Tested, not changed: the retirement of a team with outstanding work gives `409 team_has_outstanding_work` |
| DEC-43 | C | 07-decision-register.md | Tested, not changed: the move out of Done of a team that is not retired succeeds |
| AT-13 | C | 06-delivery-and-acceptance.md | Part: an authorised user reopens Done. The concurrent move to To Do gives 200 |
| AC-28 | C | 03-access-control.md | Tested, not changed: the authority check runs in the write transaction, after the locks |
| DEC-29.4 | C | 07-decision-register.md | Tested, not changed: one lock order. The second party waits for the lock of the first |
| AT-106 | C | 03-access-control.md | Part, the mechanism: a write runs against a concurrent change with a controlled pause |
| AC-27 | C / P | 03-access-control.md | Tested, not changed: the check before hand-off (rules 5 and 24). The 5-second value stays P |
| AT-102 | C / P | 03-access-control.md | Part: point 1, hand-off first, and the concurrent sign-out with the hand-off first |
| AT-89 | C | 03-access-control.md | Part: the hand-off holds the session lock first, and the sign-out waits |

## Scope
In scope:
- `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move`.
- The hand-off holds of `api/tests/test_live_at102.py` and `api/tests/test_live_handoff.py::test_hand_off_holds_lock_first`.
- The helper `keep_held_hand_off_open()` in `api/tests/live_support.py`.
- Round 3: the new test support module `api/tests/lock_wait_support.py`, and the tests of the round 3 findings.
- An audit of every test that starts a concurrent party and then waits for a lock wait. The audit table is below.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- A change under `api/src/` or `web/src/`. The 1-second send deadline and the 2-second backstop stay as they are in the application.
- Migrations, dependencies, E2E, `docs/requirements/`, `docs/ARCHITECTURE.md`, ADRs and `.github/`.
- A change to tests that the audit marks "already safe".

## Assumptions
- The failures are test races, not application bugs. The deadlines end a held hand-off by design (spec 025, section d2). Each test result in both orders is the serial result of its order.

## Proposed behavior / API
### Public interface
- No change to the application.
- The retirement test reuses two existing helpers of `api/tests/test_lock_order_assignees.py` (packet 044):
  - `_hold_after_with_pid()`: it runs the patched function, records the backend PID of its transaction, sets `arrived`, then waits for `release`.
  - `_ordered()`: it starts the first write, waits for `arrived`, starts the second write, waits for a backend that the first one blocks, then releases. Its task group cancels and joins both writes when a wait fails.
- Round 3: `wait_until_blocked_by()` moves from `api/tests/test_lock_order_assignees.py` to the new module `api/tests/lock_wait_support.py`. It waits until a backend waits for a lock that the named PID holds (`pg_blocking_pids()`). One `asyncio.timeout(10)` bounds the whole poll, database calls included.
- Round 3: `backend_pid()` in the same module gives the backend PID of a connection.
- New test helper `keep_held_hand_off_open(monkeypatch)` in `api/tests/live_support.py`. It raises `SEND_DEADLINE_SECONDS` and `SET_BACKSTOP` of the hand-off module to `HELD_HAND_OFF_SECONDS` (30 seconds) for one test.
- `gate_after_check()` records the backend PID of the held hand-off in `Gate.pid`. `test_hand_off_holds_lock_first` records it when the hand-off calls `lock_session()`.

### Inputs / outputs
- Inputs: the existing routes, the live endpoint and the hand-off.
- Outputs: test results.
- Error handling: no change.

### Examples
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest \
  api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move \
  api/tests/test_live_at102.py api/tests/test_live_handoff.py -q
```

## Acceptance criteria
- AC1: `test_retirement_after_concurrent_move` starts the retirement only after the move runs `_apply_move()` and holds its locks. The test waits for this with a timeout of `HOLD_SECONDS`.
- AC2: The test then waits until a backend waits for a lock that the backend of the move holds (`pg_blocking_pids()`). A lock wait of another backend does not satisfy the wait.
- AC3: The test keeps its expected results: the move gives 200 with status `todo`, the retirement gives `409 team_has_outstanding_work`, and the team stays active.
- AC4: The spec lists every audited test with "fixed" or "already safe" and the reason. The audit asks three questions, and it names the grep that finds the tests.
- AC5: The packet changes no application code and adds no dependency. Each test that the packet changes passes 20 separate runs. A variant of each test with the delay that reproduces its original race also passes 20 runs, where such a delay is practical.
- AC6: Each test that holds a hand-off raises the send deadline and the backstop to 30 seconds with `keep_held_hand_off_open()`. The tests are the users of `gate_before_locks()` and `gate_after_check()`, and `test_hand_off_holds_lock_first`.
- AC7: `test_hand_off_first_sign_out_waits`, `test_point1_hand_off_first` and `test_hand_off_holds_lock_first` wait until a backend waits for a lock of the held hand-off backend. The wait ends after at most 10 seconds in total, database calls included, before the 30-second hold ends.
- AC8: `test_closure_deadline_fails_closed` and `test_purge_waits_for_an_access_change` wait for a backend that the holder blocks, not for a fixed time.
- AC9: `test_close_cancels_a_lock_wait` sets the session deadline only after the hand-off waits for the lock of the access change. It keeps its checks: no frame, `4001 session_ended`, and no writer transaction or lock wait at the end.
- AC10: `test_revision_row_deleted_while_load_waits` enters the thread pool before the holder. A failed wait releases the lock before the pool joins the load.
- AC11: The spec lists the grep commands of the round 3 sweep and the result for each hit.

## Audit
The audit is best-effort (David's decision 2026-12-14, round 4, option A). It covers the tests that this section lists. A lock-wait test that a reviewer finds later is a follow-up. It does not block this packet.

### How the audit finds the tests
The audit holds every test that a search of the repository finds with this command:

```bash
git grep -n -E "pg_locks|pg_blocking_pids|wait_event_type|WAITING_ON_LOCK|_wait_for_any_lock_wait|_lock_wait|LOCK_WAITERS|ADVISORY_WAIT|LOAD_WAITS|BLOCKED_BY|_waiting_on_lock|_wait_until_blocked_by|_column_waiter" -- ':!docs' ':!*.md' ':!history'
```

The search also finds these lines, which are not lock-wait polls:
- `api/src/pm/live/stats.py`: application code, the outbox lock wait counter.
- `api/tests/test_live_logs.py`: it checks the counter text of the summary line.
- `spikes/adr-0008/tests/spike_support.py`, `test_v04_latency.py` and `test_v07_open_transaction.py`: a diagnostic dump and measured percentiles.

### The three questions
- Order: does the first party hold its lock before the second party starts?
- Backend: does the wait check the right backend?
- Deadline: can an application deadline end the hold before the test sees the lock wait? The deadlines are the send deadline, `lock_timeout`, `statement_timeout`, `idle_in_transaction_session_timeout` and the session deadline.

A hold is "event-ordered" when the test awaits an event that the first party sets after it took its locks. A hold is "synchronous" when the test takes the lock on its own connection before it starts the second party. A synchronous holder runs no application code, so no application deadline applies to it. A protected write sets no timeout before `publish()`. Only `publish()` sets `lock_timeout = '2s'`, and the outbox row of the table covers it.

### Table

| File | Test or helper | Result | Order and backend | Deadline |
|---|---|---|---|---|
| `test_task_move_retired.py` | `test_retirement_after_concurrent_move` | Fixed (round 1) | Was not ordered. Now event-ordered by `_ordered()`, and the wait checks the backend that the move blocks | None: the hold is before `publish()` |
| `test_task_move_retired.py` | `test_move_after_concurrent_retirement` | Already safe | `_while_change_holds()` holds synchronously. Only the move can wait | None: synchronous |
| `test_admin_concurrency.py` | `_while_change_holds()` and its three tests | Already safe | Synchronous. The holder is idle in its transaction. Only the write can wait | None: synchronous |
| `test_task_team_access.py` | `_ordered()` and its tests | Already safe | Event-ordered by `_hold_after()`. Only the second write can wait | None: the holds are before `publish()` |
| `test_outbox_access.py` | the test that uses `_ordered()` | Already safe | Same helper as `test_task_team_access.py` | None: the hold is in `bump_disclosure_revision()` |
| `test_project_link_access.py` | `_revoke_first()` and `_ordered()` | Already safe | Event-ordered by `Hold` and `_hold_after()`. Only the second party can wait | None: `_revoke()` is test SQL, and the other holds are before `publish()` |
| `test_lock_order_concurrency.py` | `test_move_against_team_change` | Already safe | Event-ordered by `_hold_after()` on `_lock_task()`. Only the second write can wait | None: the hold is before `publish()` |
| `test_lock_order_concurrency.py` | `test_drop_against_reorder_in_destination` | Already safe | Event-ordered by `_PidHold`. `_column_waiter()` matches the lock key and checks `pg_blocking_pids()` | None: the hold is before `publish()` |
| `test_lock_order_assignees.py` | `_ordered()` and its tests | Already safe | Event-ordered with the PID of the holder. `wait_until_blocked_by()` checks the blocked backend. Round 3 bounds it by time | None: the holds are before `publish()`, or in the operator command |
| `test_protected_write.py` | `test_waits_for_access_change`, `test_access_change_waits_for_write`, `test_opposite_order_does_not_deadlock`, `test_access_changes_are_ordered` | Already safe | Synchronous. `_wait_for_lock_wait()` checks the PID of the waiting connection | None: synchronous |
| `test_operator_access.py` | `test_operator_waits_for_write` | Already safe | Synchronous (`protected_write()` on the holder). Only the operator command can wait | None: synchronous |
| `test_operator_access.py` | `test_write_waits_for_operator`, `test_operators_never_overlap` | Already safe | Event-ordered by `_hold_first_bump()`. Only the second party can wait | None: the operator transaction sets no timeout |
| `test_outbox_publish.py` | `test_concurrent_publishers` | Already safe | Event-ordered by `_hold_publisher_a()`. The wait checks an advisory lock wait, and only publisher B takes that lock | `lock_timeout = '2s'` ends the wait of B, not the hold of A. B then retries and waits again, up to 4 attempts. A holds until the test releases it |
| `test_scale_load.py` | `test_revision_row_deleted_while_load_waits` | Fixed (round 3) | Synchronous. `LOAD_WAITS` matches the statement of the load. Was: the pool joined the load before the holder closed, so a failed wait hung. Now the holder closes first | None: synchronous |
| `test_live_at102.py` | `test_hand_off_first_sign_out_waits` | Fixed (round 2) | Event-ordered by `gate.entered`. Now the wait checks the backend that the hand-off blocks | Was: the 1-second send deadline ended the hold. Now 30 seconds |
| `test_live_at102.py` | `test_point1_hand_off_first` | Fixed (round 2) | Was a fixed 0.5-second sleep. Now the wait checks the backend that the hand-off blocks | Was: the 1-second send deadline ended the hold. Now 30 seconds |
| `test_live_at102.py` | `test_point1_revocation_first`, `test_point2_queued_events`, `test_sign_out_first_stops_frame` | Fixed (round 2) | No lock wait. The hold of `gate_before_locks()` holds no row lock | Was: the 2-second backstop ended the held transaction. Now 30 seconds |
| `test_live_handoff.py` | `test_hand_off_holds_lock_first` | Fixed (round 2) | Event-ordered by `entered`. Now the wait checks the backend that the hand-off blocks | Was: the 2-second backstop ended the hold. Now 30 seconds |
| `test_live_handoff.py` | `test_sign_out_commits_first` | Already safe | Synchronous (the session delete). Only the hand-off can wait | None: synchronous. The backstop does not end an active lock wait |
| `test_live_handoff.py` | `test_guard_between_frames` | Already safe | No concurrent party. It checks that no hand-off waits for a lock after the guard | Not applicable |
| `test_live_cancel.py` | `test_close_cancels_a_lock_wait` | Fixed (round 3) | Synchronous. Now the wait checks the backend that the access change blocks | None for the hold. Was: the 1.5-second session deadline started before the setup. Now the test sets the deadline after the lock wait |
| `test_live_round4.py` | `test_closure_deadline_fails_closed` | Fixed (round 3) | Synchronous (the session row FOR UPDATE). Was a fixed 0.5-second sleep. Now the wait checks the backend that the holder blocks | None: synchronous. The backstop does not end an active lock wait |
| `test_live_handoff_bound.py` | the lock check (`LOCKS_OF_WRITER`) | Already safe | No concurrent party. It checks that the writer holds no lock | Not applicable |
| `test_live_backpressure.py` | `test_stalled_client` | Follow-up (round 4) | A concurrent sign-out and access change wait for the locks of the stalled hand-off. `WRITER_LOCKS` checks that no lock remains at the end | The stalled hand-off keeps its locks until the 1-second send deadline, and the test requires both waits to end within 2 seconds. So a slow runner can exceed the margin. Not changed |
| `spikes/adr-0008/tests/test_v11_check_before_send.py` | `test_case_b_held_row_delays_revocation` | Already safe | Event-ordered by `pause.reached` at `after_confirm`. A unique `application_name` finds the revocation, and the test checks that `pg_blocking_pids()` holds the writer PID | None: the writer pool sets `lock_timeout` and `statement_timeout`, which do not end an idle hold. The revocation has a 60-second statement timeout |
| `spikes/adr-0008/tests/test_v11_check_before_send.py` | `test_adversarial_batch_boundary` | Already safe | Event-ordered by `pause.reached` at `before_handoff`. A unique `application_name` finds the revocation. Only the writer holds the row | Same as case b |
| `test_notification_purge.py` | `test_purge_waits_for_an_access_change` | Fixed (round 3) | Synchronous. Was a fixed 0.5-second sleep, which a purge that starts late also passes. Now the wait checks the backend that the access change blocks | None: synchronous. The purge sets no timeout before its lock |
| `test_task_edit_concurrency.py`, `test_task_activity.py` | the overlap tests | Already safe | They use the arrival barrier of `_overlap()` or `force_move_overlap()`, not a lock-wait poll | Not applicable |

### Round 3 sweep
The round 3 sweep looks for four patterns in `api/tests`. The grep commands:

```bash
# (a) a fixed sleep that assumes a lock wait or a held lock
git grep -n -E "(asyncio|time)\.sleep\((0\.[1-9]|[1-9])" -- api/tests
# (b) a poll with an iteration bound
git grep -n -E "for _ in range\([0-9]+\):" -- api/tests
# (c) a short deadline that starts before the setup
git grep -n -E "set_absolute_deadline\(|stall_after_session_step\(" -- api/tests
# (d) a worker that waits for a lock and that a block joins before the holder ends
git grep -n -E "ThreadPoolExecutor|TaskGroup\(\)|to_thread\(" -- api/tests
```

Results:
- (a) Two hits assume a lock wait: `test_live_round4.py:206` and `test_notification_purge.py:211`. Both are fixed. The other hits wait for the hub, the deadline timer, the reconciliation, the writer or the socket. They do not assume a lock wait. A hold on the pool connection is not a lock wait.
- (b) Four hits are lock-wait polls:
  - `wait_until_blocked_by()`: fixed, it now has a time bound.
  - `_wait_for_any_lock_wait()` in `test_admin_concurrency.py`, and `_wait_for_lock_wait()` in `test_operator_access.py` and `test_protected_write.py`: already safe. No application deadline ends their holds. Each iteration sleeps 50 milliseconds, so the bound can only make a failure later, never earlier.
  - The other hits (`test_dex_sign_in.py`, `test_live_activity.py`, `test_live_handshake.py`, `test_session_activity.py`) do not poll a lock wait.
- (c) One hit has a lock wait: `test_live_cancel.py:67`. It is fixed. The other hits test a deadline with no lock wait. Refer to "Follow-ups".
- (d) One hit has the wrong order: `test_scale_load.py:709`. It is fixed.
  - `test_operator_access.py`: the holder block ends, or `finally` sets `release`, before the test awaits the operator thread.
  - `_ordered()` and `_in_order()` in `test_lock_order_assignees.py`: on a failure, the task group cancels the holding write, and its transaction rolls back.
  - The other `to_thread()` hits run a command with no concurrent holder.

## Security considerations
- Auth/authz impact: none. The tests check the AC-27 and AC-28 ordering. They do not change it.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use the existing synthetic sessions.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none. The tests use a PostgreSQL 17 test container.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: no meaningful security impact. The 30-second values apply only in the tests that call `keep_held_hand_off_open()`. The application keeps the 1-second send deadline and the 2-second backstop.

## Edge cases
- The move retries after a deadlock or a lock timeout. `_hold_after_with_pid()` then records the PID of the retry. A retry does not occur in this test, because the retirement waits for the move.
- The first party never reaches its hold, for example after a refusal. The test then fails at the `arrived` or `entered` timeout, with a clear cause.
- The second party waits for a lock of another backend. `_wait_until_blocked_by()` ignores it.
- The hand-off connection runs one hand-off at a time. So the last PID that `test_hand_off_holds_lock_first` records before `entered` is the PID of the held hand-off.

## Test guidance
- AC1 -> `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move`, the `arrived` wait in `_ordered()`
- AC2 -> the same test, `_wait_until_blocked_by()` in `_ordered()`
- AC3 -> the same test, the result checks
- AC4 -> the audit table of this spec
- AC5 -> `git diff --stat main`. The stress runs in the test plan.
- AC6 -> `api/tests/live_support.py::keep_held_hand_off_open`, called by `gate_before_locks()`, `gate_after_check()` and `test_hand_off_holds_lock_first`
- AC7 -> `api/tests/test_live_at102.py::test_hand_off_first_sign_out_waits`, `::test_point1_hand_off_first` and `api/tests/test_live_handoff.py::test_hand_off_holds_lock_first`, with `api/tests/lock_wait_support.py::wait_until_blocked_by`
- AC8 -> `api/tests/test_live_round4.py::test_closure_deadline_fails_closed` and `api/tests/test_notification_purge.py::test_purge_waits_for_an_access_change`
- AC9 -> `api/tests/test_live_cancel.py::test_close_cancels_a_lock_wait`
- AC10 -> `api/tests/test_scale_load.py::test_revision_row_deleted_while_load_waits`
- AC11 -> the "Round 3 sweep" section of this spec

## Open risks
- Other tests keep `_wait_for_any_lock_wait()`. The audit shows that only the second party can wait in each of them. A later test that runs a background database task during the wait can make this helper pass for the wrong reason.
- `_hold_after()` and `_hold_after_with_pid()` end their hold after `HOLD_SECONDS` (10 seconds). `wait_until_blocked_by()` also gives up after 10 seconds. When the lock wait never comes, the failure message can come from either one. A lock wait that comes does not depend on this.

## Follow-ups
- The round 3 sweep (c) finds deadline tests with no lock wait. Each one starts a short session deadline before or during its setup. A slow setup can change their result:
  - `test_live_deadlines.py::test_deadline_passed_during_hello` (0.3 seconds before the handshake)
  - `test_live_cancel.py::test_timer_read_is_bounded` (1.0 second, then a fixed 0.3-second sleep)
  - `test_live_close_first.py`: `_closes_first()` (2.0 seconds), `test_timer_bound_does_not_wait_for_cancel` (1.5 seconds) and `test_slot_held_until_transport_closes` (1.0 second)
  - `test_live_hello_wait.py::test_deadline_during_hello_wait` (0.8 seconds)
  - `test_live_send_deadline.py` and `test_live_handoff.py::test_guard_between_frames`: deadlines of 0.5 seconds or less around a direct hand-off.
- They are outside the lock-wait scope of this packet. We recommend a separate packet that applies the same method: set the deadline after the setup.
- Round 4: `test_live_backpressure.py::test_stalled_client`. Its 2-second limit for the sign-out and the access change leaves 1 second over the 1-second send deadline of the stalled hand-off.
- Round 4: a failed lock-wait poll can leave requests and open transactions active during the fixture teardown. Only `_ordered()` cancels and joins both parties. A later packet can apply the same cleanup to the other tests.

## Decision log
- 2026-12-14, round 4 (final, David's option A): the audit is best-effort. A lock-wait test found later is a follow-up.
- 2026-12-14: reuse the PID hold and the blocked-by wait of packet 044. They already solve both weaknesses, so a new helper or a copy is not necessary.
- 2026-12-14: the tests marked "already safe" stay unchanged. The packet keeps the change to the tests with a real race.
- 2026-12-14, round 2: a test raises the send deadline and the backstop with `keep_held_hand_off_open()`. The application values stay. `test_live_send_deadline.py` and `test_live_handoff.py` already raise `SEND_DEADLINE_SECONDS` in the same way.
- 2026-12-14, round 2: 30 seconds is longer than every wait of the tests (10 seconds). So a slow poll fails with a clear message before the hold ends.
- 2026-12-14, round 3: the blocked-by wait moves to `lock_wait_support.py`, because six test modules use it. One time bound covers the whole poll.
- 2026-12-14, round 3: the live cancel test makes the deadline timer re-read the session every 0.1 seconds. Without this, the timer sleeps until the old deadline and never sees the new one. `test_live_close_first.py` patches the same function.
- 2026-12-14, round 2: the retirement test uses `_ordered()` of packet 044. Both browsers exist before the move starts, and the task group cancels and joins both requests when a wait fails.
