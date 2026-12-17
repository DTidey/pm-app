# Test Plan: ci-reliability

Path: `docs/test-plans/058-ci-reliability.md`

## What changed
- `fixture-scale` tries its `NOWAIT` table lock 5 times, in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. Without the lock, committed rows give "not empty". An empty database gives "busy". The reads without the lock have a 200-millisecond lock timeout.
- Four new tests in `api/tests/test_scale_load.py` prove the cause and the new rules.
- The AC11 test of packet 056 counts the work units in each loop turn. It no longer measures the longest loop gap.
- `test_fixed_cadence` checks loop-clock order and run counts, not wall-clock gaps.
- `test_stall_past_backstop_then_sign_out` checks the order of the sign-out and the stall, not a 2.8-second limit.
- The `TaskLive` debounce test uses fake timers, as the board debounce test does.
- The `AppLive` retry test has its own 20-second limit, as the other live tests with real waits have.

## Acceptance tests (06)
- No AT-nn of 06 tests the operator command directly. FIX-02 and FIX-03 are the fixture rules (06, section 4).
- AT-102 point 3 (C / P): the AC11 test is mechanism evidence that the bound of the examination fails closed on time.
- AT-63.1 to AT-63.3 and RT-01: the `TaskLive` debounce test is mechanism evidence of the live task reload.

| AT or rule | Part | Level | Test |
|---|---|---|---|
| FIX-03 | A database with rows is refused, also while autovacuum holds a lock | API, PostgreSQL 17 | `test_autovacuum_lock_refuses_as_not_empty`, `test_command_refuses_non_empty` |
| FIX-02 | The load goes on after a short lock | API, PostgreSQL 17 | `test_lock_released_within_retries_loads` |
| AT-102 point 3 | The bound ends the examination during paced work | API, examination | `test_bound_fires_on_time_with_many_inboxes_and_changes` |
| DEC-45.8 | The reconciliation cadence does not drift by the query time | API, WebSocket | `test_fixed_cadence` |
| RT-01 | The debounce window starts at the first frame | Web unit (Vitest) | "the debounce window starts at the first frame and does not restart" |

## Acceptance criteria coverage
- AC1: `test_autovacuum_lock_refuses_as_not_empty`. A fresh database at head, the fixture `fast_autovacuum` (`autovacuum_naptime` 1 second) and a slow vacuum on `activity` (cost limit 1, cost delay 100 milliseconds). The test waits for the `ShareUpdateExclusiveLock` of an `autovacuum worker` on `activity`. A raw `NOWAIT` lock fails. The second run refuses as "not empty" after 5 refused tries. The worker still holds its lock.
- AC2: `test_lock_released_within_retries_loads`. Another session holds `SHARE UPDATE EXCLUSIVE` on `activity`. It ends after the first refused try. The load succeeds with at most 5 tries.
- AC3:
  - `test_lock_held_on_non_empty_refuses_as_not_empty`: the same lock, held until the command ends, on a loaded database. "not empty" after 5 refused tries.
  - `test_access_exclusive_holder_refuses_as_busy_quickly`: an `ACCESS EXCLUSIVE` holder on `team` of an empty database. "busy" in about 2 seconds, while the holder still holds.
  - `test_command_refuses_busy_database`: unchanged. A real writer on "user" still gives "busy".
- AC4: `test_command_refuses_non_empty`, 30 separate runs.
- AC5: `test_bound_fires_on_time_with_many_inboxes_and_changes` with the helper class `PacedRun`.
  - `PacedRun` wraps `Pacer.step` and `Cleanup.adopt`. It counts the units of each ticker turn, and records each hand-off with its pending state and the units done.
  - The test expects one pending hand-off after more than 0 units, the same unit count at the end, and a cancelled task.
  - Each turn holds at most `2 * YIELD_UNITS` units plus the largest step.
- AC6: review of "Open risks" in spec 056.
- AC7: the four changed tests and the survey below.
- AC8: the repeat and mutation runs in the PR draft.

## Survey of wall-clock checks
The margin is the slack divided by the part of the time that depends on the machine speed. The slack is the limit minus the fixed timers on the path. "Under 2x" means that the slack is less than twice that part on a slow runner. The values come from the code and from the runs of this packet.

### Changed
| Test | Check | Fixed timers | Slack | Change |
|---|---|---|---|---|
| `test_live_set_batches.py`, AC11 test | longest loop gap under 0.5 s | none | gap 0.22 to 0.32 s, 0.44 s under contention | count of units in each turn |
| `test_live_reconcile.py::test_fixed_cadence` | each start gap under 1.15 s | 1.0 s cadence | 0.15 s | the deadline of run k + 1 is set before the query of run k starts, on the loop clock |
| `test_live_reconcile.py::test_fixed_cadence` | closure under 1.7 s after the sign-out | 1.0 s cadence and 0.4 s query | 0.3 s | the close request comes from run 3, the next run |
| `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out` | sign-out under 2.8 s after the stall starts | 2.3 s sleep | 0.5 s less the logout request | `gather()` ends the stall only after the sign-out, so one sign-out is enough |
| `TaskLive.test.tsx`, debounce window | second frame inside the 300 ms window | 200 ms wait | 100 ms | fake timers: nothing at 299 ms, one reload at 300 ms |
| `AppLive.test.tsx`, "no socket opens until /me answers" | whole test under the 5 s Vitest default | 1.3 s, 0.1 s and the 1 s retry | about 2 s | own limit of 20 s |

### Checked, not changed
| Test | Check | Fixed timers | Slack | Margin |
|---|---|---|---|---|
| `test_live_set_batches.py`, AC10 test | elapsed under 1.5 s | 1.0 s bound | 0.5 s | late by one part (0.06 to 0.17 s): 3 to 8 times. Outside the scope of this packet |
| `test_live_set_batches.py`, AC11 test | elapsed under 1.5 s | 1.0 s bound | 0.5 s | late by one paced turn (about 0.1 s): about 4 times |
| `test_live_access_watch.py:67`, `:87`, `test_live_watch_order.py:124`, `:145`, `test_live_access_engine.py:102` | closure under 5 s | 4 s fail-closed bound and up to 1 s tick phase | 1 s or more | close frame and loop delay in milliseconds: more than 10 times |
| `test_live_reconcile.py:144` | closure under 5 s | 3 s cadence and 0.5 s query | 1.5 s | more than 10 times |
| `test_live_reconcile.py:176` | fail closed under 2.5 s | 1 s query bound | 1.5 s | more than 10 times |
| `test_live_session_end.py:106` | closure under 4 s | up to 3 s reconcile phase | 0.95 s or more | more than 10 times |
| `test_live_timer_admission.py:127` | closure under the deadline plus 5 s | up to 3 s reconcile phase | 1.95 s or more | more than 10 times |
| `test_live_at102.py:216` | closure under 5 s | up to 1 s read phase and 2 s hub wait | 1.9 s or more | more than 10 times |
| `test_live_handoff_bound.py:72` | under 2 s | 1 s send deadline | 0.95 s | rollback and checkout in milliseconds: more than 10 times |
| `test_live_round4.py:213`, `test_live_backpressure.py:139`, `test_live_cancel.py:130`, `:147`, `test_live_hello_wait.py:45`, `:67`, `:80`, `test_live_session_end.py:64`, `:94`, `:125`, `test_live_queue_rules.py:176` | closure or answer limits | 0 to 2 s | 0.47 s or more | 2.3 times or more on the whole time, more than 10 times on the variable part |
| `test_live_close_first.py`, `test_live_deadlines.py`, `test_live_timer_admission.py` (upper limits), `test_live_access_change.py`, `test_live_connection_engine.py`, `test_live_at102.py:189` | deadline plus 1 s and similar | the deadline | 1 s or more | more than 10 times |
| `test_live_timer_admission.py` (lower limits) | read at or after the deadline minus 0.1 s | the deadline | 80 ms | a query of 5 to 20 ms: 4 times or more |
| `test_live_hub.py:192` to `:220` | one stall log with the liveness timeout patched to 0.3 s | 0.3 s | a ping of milliseconds | more than 10 times |
| `test_measure_live_tool.py:628`, `:649`, `:668` | small limits of the tool test | 0.01 to 0.05 s | 90 ms or more | more than 10 times. Packet 059 owns the tool |
| `test_scale_load.py::test_command_refuses_busy_database` | under 30 s | 1.5 s of retries | 28 s | more than 10 times |
| `test_scale_load.py::test_access_exclusive_holder_refuses_as_busy_quickly` | under 30 s | 1.5 s of retries and 0.2 s of lock timeout | 28 s | more than 10 times. A plain wait lasts 60 s |
| `TaskLive.test.tsx`, `BoardLive.test.tsx`, `TaskLost.test.tsx`: fixed waits of 400, 450 and 1,100 ms | real waits past a 300 ms debounce or a 1 s retry | the timer | 100 ms | Node runs expired timers in expiry order, so a slow runner cannot reorder them |
| `waitFor` with 3,000 ms in `TaskLive`, `TaskLost` and `NotificationLive` | wait for a 1 s retry | 1 s | 2 s | more than 10 times |

Not thresholds: the poll deadlines (`test_dex_sign_in.py:82`, `test_live_access_engine.py:164`, `test_scale_load.py` `_wait_for` and `_wait_for_autovacuum`) and every `lock_timeout` that a test expects to fire.

## Edge cases
- A lock that ends between two tries: `test_lock_released_within_retries_loads`.
- An `ACCESS EXCLUSIVE` holder that blocks reads: `test_access_exclusive_holder_refuses_as_busy_quickly`.
- The bound fires before the paced work: the AC11 test fails at its unit count.
- A second frame exactly at the end of the window: the fake-timer test checks 299 ms and 300 ms.

## Adversarial cases
- A holder with the lock mode of autovacuum on a loaded database: `test_lock_held_on_non_empty_refuses_as_not_empty`.
- A holder that blocks plain reads: `test_access_exclusive_holder_refuses_as_busy_quickly`. Without the read lock timeout, it waits until the holder ends after 60 seconds.
- A run counter that the test checks at the close request: another run that closes the session fails `test_fixed_cadence`.
- Mutations, not committed:
  - `load.py` of `main`: `test_autovacuum_lock_refuses_as_not_empty` gets "busy", and the other new tests fail.
  - No `SET LOCAL lock_timeout` for the reads without the lock: `test_access_exclusive_holder_refuses_as_busy_quickly` waits 60 seconds and fails.
  - `YIELD_UNITS` set to 10 to the power 9: the AC11 test finds 8,010,002 units in one turn.
  - The reconciliation sets its next deadline after the query: `test_fixed_cadence` fails at the deadline order.
  - The task debounce window restarts on each frame: the debounce test finds 2 task reads at 300 ms.

## Notes
- The repeat runs use a separate `pytest` process for each run. The contention runs pin the test process to CPU 0, next to a busy loop on CPU 0. The script starts the busy loop and stops it by its own PID.
- The PR draft records the results.
