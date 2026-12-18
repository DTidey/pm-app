# Test Plan: ci-reliability

Path: `docs/test-plans/058-ci-reliability.md`

## What changed
- `fixture-scale` tries its `NOWAIT` table lock 5 times, in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. Without the lock, committed rows give "not empty". An empty database gives "busy".
  - Round 3: a `pg_locks` check runs before the reads. It refuses as busy when another session holds `ACCESS EXCLUSIVE` on a checked table, a partition or an index.
  - Round 3: the reads run with a 100-millisecond `lock_timeout`. Without the table lock, the revision row lock ends before them. The round 2 `ROW EXCLUSIVE` read lock is gone.
- Four new tests in `api/tests/test_scale_load.py` prove the cause and the new rules. Round 2 replaces the `ACCESS EXCLUSIVE` test and adds a `REINDEX` test. Both sample `pg_locks` for a waiting backend.
- The AC11 test of packet 056 counts the work units in each loop turn. It no longer measures the longest loop gap. Round 3: it takes the change positions from `RETURNING pos`.
- Round 3: a new deterministic AC11 test counts the inbox scan of `_refetches()` in each loop turn, without `Pacer.step`.
- Round 3: the two not-empty refusal tests check the whole message.
- `test_fixed_cadence` checks loop-clock order and run counts, not wall-clock gaps. Round 4: each deadline is the loop clock reading that computed it, plus exactly 1 second. Round 5: each query dispatch comes in the same loop turn as the end of its wait.
- Round 5: the read savepoint of `fixture-scale` is released on success, so the read locks stay until the commit. A name check after the table lock refuses a renamed table.
- Round 4: `fixture-scale` reads the list of checked tables after the revision row lock again. A new two-session test covers a table created during the wait.
- Round 4: a deterministic AC11 test counts the change scan of `_starts()` without `Pacer.step`.
- `test_stall_past_backstop_then_sign_out` checks the order of the sign-out and the stall, not a 2.8-second limit. Round 2: it also reads the 2-second backstop inside the hand-off transaction.
- The `TaskLive` debounce test uses fake timers, as the board debounce test does.
- The `AppLive` retry test has its own 20-second limit, as the other live tests with real waits have. This change only raises the time limit of the test. Its assertions do not change. Its 3-second `waitFor` still rejects a slower retry.

## Acceptance tests (06)
- No AT-nn of 06 tests the operator command directly. FIX-02 and FIX-03 are the fixture rules (06, section 4).
- AT-102 point 3 (C / P): `test_bound_fires_on_time_with_many_inboxes_and_changes` is mechanism evidence that a stalled examination fails closed on time. Round 8: this test, not the hand-off test, gets the credit. The hand-off test uses a deadline that the test controls.
- AT-63.1 to AT-63.3 and RT-01: the `TaskLive` debounce test is mechanism evidence of the live task reload.

| AT or rule | Part | Level | Test |
|---|---|---|---|
| FIX-03 | A database with rows is refused, also while autovacuum holds a lock | API, PostgreSQL 17 | `test_autovacuum_lock_refuses_as_not_empty`, `test_command_refuses_non_empty` |
| FIX-02 | The load goes on after a short lock | API, PostgreSQL 17 | `test_lock_released_within_retries_loads` |
| AT-102 point 3 | The real 1 s bound ends a long examination and fails closed within 1.5 s | API, examination | `test_bound_fires_on_time_with_many_inboxes_and_changes` |
| DEC-45.8 | The reconciliation cadence does not drift by the query time | API, WebSocket | `test_fixed_cadence` |
| RT-01 | The debounce window starts at the first frame | Web unit (Vitest) | "the debounce window starts at the first frame and does not restart" |

## Acceptance criteria coverage
- AC1: `test_autovacuum_lock_refuses_as_not_empty`. A fresh database at head, the fixture `fast_autovacuum` (`autovacuum_naptime` 1 second) and a slow vacuum on `activity` (cost limit 1, cost delay 100 milliseconds). The test waits for the `ShareUpdateExclusiveLock` of an `autovacuum worker` on `activity`. A raw `NOWAIT` lock fails. The second run refuses as "not empty" after 5 refused tries. The worker still holds its lock.
- AC2: `test_lock_released_within_retries_loads`. Another session holds `SHARE UPDATE EXCLUSIVE` on `activity`. It ends after the first refused try. The load succeeds with at most 5 tries.
- AC3:
  - `test_lock_held_on_non_empty_refuses_as_not_empty`: the same lock, held until the command ends, on a loaded database. "not empty" after 5 refused tries.
  - `test_access_exclusive_holder_refuses_as_busy_without_waiting` (round 2): an `ACCESS EXCLUSIVE` holder on `team` of an empty database. "busy" after 5 refused tries. A sampler reads `pg_locks` every 10 milliseconds and finds no backend that waits for a lock. The holder ends only after the command.
  - `test_reindex_holder_refuses_as_busy_without_waiting` (round 2): `REINDEX TABLE activity` in an open transaction. The same checks.
  - `test_command_refuses_busy_database`: unchanged. A real writer on "user" still gives "busy".
  - `test_late_index_lock_waits_without_the_revision_lock` (round 3): refer to AC9.
- AC4: `test_command_refuses_non_empty`, 30 separate runs.
- AC5: the helper class `PacedRun` wraps `Pacer.step` and `Cleanup.adopt`. It counts the units of each ticker turn and records each hand-off. Round 7: it also records the timeout of each `asyncio.wait()` of the access module.
  - Shared setup (round 3): the test inserts the 4,000 changes with `RETURNING pos`. Each inbox starts just before one returned position. The setup checks 4,000 distinct first changes.
  - `test_bound_fires_on_time_with_many_inboxes_and_changes` (the real 1 s bound, no phase check):
    - `result is None`.
    - Round 6: exactly one pending examination handed to the cleanup, and cancelled there.
    - Round 7: the wait of `_bounded()` gets exactly 1.0 seconds.
    - The 1.5 s limit of AC11.
  - `test_bound_hands_off_inside_a_pacer_step` (round 5, a deadline that the test controls): `asyncio.wait` of the access module ends after 200,000 paced units, not at a timer.
    - One pending hand-off after at least 200,000 units, the same unit count at the end, and a cancelled task.
    - The hand-off finds the task suspended inside a `Pacer` step. The `CancelledError` arrives inside that step, exactly once. Paced units ran in at least 2 loop turns.
    - `SPEC_YIELD_UNITS = 20_000` pins the AC11 budget. The test checks `YIELD_UNITS == SPEC_YIELD_UNITS`. Each turn holds at most `2 * SPEC_YIELD_UNITS` units plus the largest step.
    - Round 7: the wait of `_bounded()` gets exactly 1.0 seconds.
    - Round 8 (B1): the release task, not the 30 s watchdog, ends the one wait: `endings == ['released']`.
  - `test_change_scan_yields_every_budget` (round 4) runs `_starts()` over 5 cases of 20,000 changes with a connection that never yields. A `dict` subclass counts each `get()` on a change in each ticker turn. No turn reads more than 20,000 changes.
  - `test_inbox_scan_yields_every_budget` (round 3) runs `_refetches()` over 50,000 inboxes with a connection that never yields. A proxy of `bisect` counts one call for each inbox in each ticker turn. No turn holds more than 20,000 inboxes.
- AC6: review of "Open risks" in spec 056.
- AC7: the four changed tests and the survey below.
- AC8: the mutation tables below and the repeat runs in the PR draft.
- AC9 (round 3): the tests sample `pg_locks` every 10 milliseconds while another session holds its locks until the command ends.
  - Round 6: `test_index_holder_refuses_as_busy_without_waiting` failed 2 of 10 contention runs. All 5 tries failed, and the refusal was still busy with no wait. A probe showed an autovacuum worker on `activity` that held `SHARE UPDATE EXCLUSIVE` and waited for the index lock of the holder. The two tests that expect the path with the table lock now turn autovacuum off on `activity`, for that test only.
  - Round 4: the sampler counts client backends only. In 3 of 30 runs, `test_fallback_index_holder_refuses_as_busy_without_waiting` counted an `autovacuum worker`. A probe with a 1-second naptime showed it waiting for `AccessShareLock` on `ix_activity_task`, the index of the holder. The mutation without the lock check still fails all five holder tests.
  - `test_access_exclusive_holder_refuses_as_busy_without_waiting`: `ACCESS EXCLUSIVE` on `team`. "busy", no waiting sample.
  - `test_reindex_holder_refuses_as_busy_without_waiting`: `REINDEX TABLE activity` in an open transaction. The same checks.
  - `test_index_holder_refuses_as_busy_without_waiting`: `ALTER INDEX ix_activity_task SET TABLESPACE pg_default`. It holds `ACCESS EXCLUSIVE` on the index only, so the table lock succeeds. "busy", no waiting sample.
  - `test_fallback_index_holder_refuses_as_busy_without_waiting`: the same index lock and `SHARE UPDATE EXCLUSIVE` on `team`. The path without the table lock gives "busy", no waiting sample.
  - `test_partition_index_holder_refuses_as_busy_without_waiting`: the index lock on a partition of a partitioned table in another schema. "busy", no waiting sample.
  - `test_late_index_lock_waits_without_the_revision_lock`: the check sees nothing, as for a lock that arrives after it. The read waits, then "busy". No waiting sample holds `disclosure_revision`.
  - `test_table_created_while_load_waits_is_checked` (round 4): another session takes the revision row lock, creates `public.p058_late`, inserts one row and commits while the load waits. The load refuses with "not empty: public.p058_late". No fixture row is written.
  - `test_swapped_table_after_a_try_refuses_as_busy` (rounds 5 to 7), three cases. After the first refused try, another session renames `public.p058_swap` (one row). Nothing, an empty table or a sequence takes its old name. Each case gives the busy message and no fixture row. The old table keeps its row.
  - Round 7 (NB3): after a refused try the load waits for an event. The holder sets it when it has swapped the table and ended its lock. The 100 ms wait between two tries does not order the steps.
  - `test_read_locks_stay_until_the_commit` (round 5): after `prepare_load()` returns, a second session finds a granted lock of the load session on every index of the loaded tables. `SHOW lock_timeout` gives `7s`, the value from before the check.
  - Round 5: both `test_late_index_lock_*` tests read the `lock_timeout` and the revision row lock of the session when each read starts. They also read the SQLSTATE that ends the read. They expect `100ms` and `55P03`.
  - `test_swapped_table_before_the_reads_refuses_as_busy` (rounds 6 and 7), two cases. The holder keeps its lock, all 5 tries fail, and the swap comes just before the reads. Nothing or a sequence takes the old name. Both give the busy message.
  - `test_late_index_lock_with_the_table_lock_waits_briefly`: the same, with the table lock. The waiting samples are at most 30, that is about 3 times the 100-millisecond wait.

## Survey of wall-clock checks
The margin is the slack divided by the part of the time that depends on the machine speed. The slack is the limit minus the fixed timers on the path. "Under 2x" means that the slack is less than twice that part on a slow runner. The values come from the code and from the runs of this packet.

### Changed
| Test | Check | Fixed timers | Slack | Change |
|---|---|---|---|---|
| `test_live_set_batches.py`, AC11 test | longest loop gap under 0.5 s | none | gap 0.22 to 0.32 s, 0.44 s under contention | count of units in each turn |
| `test_live_reconcile.py::test_fixed_cadence` | each start gap under 1.15 s | 1.0 s cadence | 0.15 s | the deadline of run k + 1 is set before the query of run k starts, on the loop clock. Round 4: each deadline equals its clock reading plus 1 s, to within 1 microsecond |
| `test_live_reconcile.py::test_fixed_cadence` | closure under 1.7 s after the sign-out | 1.0 s cadence and 0.4 s query | 0.3 s | the close request comes from run 3, the next run |
| `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out` | sign-out under 2.8 s after the stall starts | 2.3 s sleep | 0.5 s less the logout request | round 2: the trace "backstop 2s", "signed out", "resumed", with the backstop read inside the hand-off transaction |
| `TaskLive.test.tsx`, debounce window | second frame inside the 300 ms window | 200 ms wait | 100 ms | fake timers: nothing at 299 ms, one reload at 300 ms |
| `AppLive.test.tsx`, "no socket opens until /me answers" | whole test under the 5 s Vitest default | 1.3 s, 0.1 s and the 1 s retry | about 2 s | own limit of 20 s |

### Checked, not changed
| Test | Check | Fixed timers | Slack | Margin |
|---|---|---|---|---|
| `test_live_set_batches.py`, AC10 test | elapsed under 1.5 s | 1.0 s bound | 0.5 s | the measured overrun past the bound is 0.06 to 0.17 s: 3 to 8 times. The duration of one part (0.21 to 0.29 s, spec 056) is a separate measurement. Outside the scope of this packet |
| `test_live_set_batches.py`, AC11 integration test | elapsed under 1.5 s | 1.0 s bound | 0.5 s | the measured overrun is 0.06 to 0.17 s (one paced turn): about 3 to 8 times |
| `test_live_access_watch.py:67`, `:87`, `test_live_watch_order.py:124`, `:145`, `test_live_access_engine.py:102` | closure under 5 s | 4 s fail-closed bound and up to 1 s tick phase | 1 s or more | close frame and loop delay in milliseconds: more than 10 times |
| `test_live_access_engine.py:84` (round 7) | the access check examines the new revision within 5 s, with the request pool exhausted | the 1 s read interval | 4 s or more | measured 0.85 to 0.91 s, also under contention: about 5.5 times. Not changed |
| `test_live_watch_order.py:104`, `test_registration_during_tick` (round 8) | the closure frame within 5 s of the commit of the revoke | none: the test opens the gate of the revision read at the commit | about 5 s | measured 0.009 s, and 0.018 to 0.020 s under contention: more than 200 times. Not changed |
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
| `test_measure_live_tool.py:197` (round 3) | a failed lock attempt timed from 5 ms to under 500 ms | a fake statement that sleeps 10 ms | 490 ms | about 50 times on the whole time. Packet 059 owns the tool. Not changed |
| `AppLive.test.tsx`, "no socket opens until /me answers": the `waitFor` of 3 s (round 3) | the second socket after the `/me` answer | the 1 s retry | about 2 s | the whole test took 2.6 to 2.7 s, also under contention. The part after the answer is about 1.2 s: more than 2 times |
| `BoardOrder.test.tsx:478` (round 3) | 20 s limit of the 300-card reload test | none: 300 cards render | about 15 s | measured 2.1 to 2.2 s without load and 5.2 to 5.4 s under contention: 3.7 times or more |
| `test_scale_load.py::test_command_refuses_busy_database` | under 30 s | 1.5 s of retries | 28 s | more than 10 times |
| `test_scale_load.py`, the holder tests of rounds 2 and 3 | under 30 s | 1.5 s of retries | 28 s | more than 10 times. A plain wait lasts the 60 s of the holder, and the `pg_locks` sampler finds it first |
| `test_late_index_lock_with_the_table_lock_waits_briefly` (round 3) | at most 30 waiting samples | the 100 ms `lock_timeout` | about 200 ms | a sample takes 10 ms or more, so a slow sampler gives fewer samples: 3 times or more |
| `BoardLive.test.tsx:368`, `TaskLive.test.tsx:489` (round 2): each refused retry | `waitFor` under 5 s | one retry of 1 s (`random` is 0) | 4 s | more than 10 times |
| the same tests: the fifth socket | `waitFor` under 10 s | one retry of 1 s | 9 s | more than 10 times |
| the same tests: the whole test | 20 s limit | 4 retries of 1 s | about 15.7 s | measured 4.2 to 4.3 s without load. Refer to the PR draft for contention |
| `TaskLive.test.tsx`, `BoardLive.test.tsx`, `TaskLost.test.tsx`: fixed waits of 400, 450 and 1,100 ms | real waits past a 300 ms debounce or a 1 s retry | the timer | 100 ms | Node runs expired timers in expiry order, so a slow runner cannot reorder them |
| `waitFor` with 3,000 ms in `TaskLive`, `TaskLost` and `NotificationLive` | wait for a 1 s retry | 1 s | 2 s | more than 10 times |

### Lower bounds and "early by at least" checks (round 4)
Each check is on its own row. The measured values come from 5 runs without load and 5 runs under contention, with an uncommitted printing copy.

| Test | Check | What a slow runner does | Measured | Margin |
|---|---|---|---|---|
| `test_live_deadlines.py:77` | idle close at or after the deadline | closes later, so the check still holds | not measured | not speed-dependent |
| `test_live_deadlines.py:78` | the last heartbeat less than 0.5 s before the deadline | a loop stall can delay the last heartbeat | 0.009 to 0.096 s before, 0.063 to 0.076 s under contention | 5 times or more |
| `test_live_deadlines.py:91` | absolute close at or after the deadline | closes later | not measured | not speed-dependent |
| `test_live_deadlines.py:105` | the new deadline more than 60 s after the old one | none: two database values | not measured | not a time limit |
| `test_live_timer_admission.py:112` | close at most 0.1 s before the deadline | closes later | 0.013 to 0.027 s after the deadline | not speed-dependent |
| `test_live_timer_admission.py:113`, `:177`, `:204`, `:231` | every timer read at most 0.1 s before the deadline | a slow session query makes a re-armed read earlier | at most 0.006 s early, 0.008 s under contention | 12 times or more |
| `test_live_timer_admission.py:178`, `:205`, `:232` | close at most 0.1 s before the deadline | closes later | 0.001 to 0.027 s after the deadline | not speed-dependent |
| `test_live_timer_admission.py:230`, lower side | the early read at most 0.6 s before the deadline | makes the read later | not measured | not speed-dependent |
| `test_live_timer_admission.py:230`, upper side | the early read at least 0.2 s before the deadline | a loop stall delays the read | 0.50 s before, also under contention | slack 0.3 s against a few ms of lag: more than 10 times |
| `test_outbox_publish.py:168` | at least 3.9 s for two lock waits of 2 s | the server timer cannot fire early | not measured | not speed-dependent |
| `test_measure_live_tool.py:76`, `:197` | at least 15 ms and 5 ms | the sleeps of the fake cannot end early | not measured | not speed-dependent. Packet 059 owns the tool |
| `test_live_send_deadline.py:122` | the write after the second session step | none: an order of events | not measured | not a time limit |
| `test_live_timer_admission.py:96` (round 5) | the admission time left and a later reading differ by less than 5 s | the gap grows by the loop delay | 0.505 s, and 0.509 to 0.510 s under contention. The fixed part is the 0.5 s `OPEN_WAIT_SECONDS` | slack 4.5 s against about 10 ms: more than 10 times |
| `NotificationLive.test.tsx:469` | polls at least 60 s apart | none: fake timers, also for `Date` | not measured | not a wall-clock check |
| `live.test.ts:227`, `:239` | retry delays of at least 1 s and above 4,990 ms | none: arithmetic of `retryDelay()` | not measured | not a wall-clock check |

No lower bound is under 2 times, so none changes. The row of `test_live_timer_admission.py:96` is a two-sided check. Round 5 adds it here.

### Frame-receive windows, one group (round 6)
| Helpers | Windows | Smallest window that requires a frame | Measured delivery on pvectaidev | Margin |
|---|---|---|---|---|
| `frames_for(client, t)` and `next_frame(client, t)` in `subscription_support.py`, `asyncio.wait_for()` on `recv()`, `frames_until_close()` and `close_of()` in `live_support.py` | 0.2 s to 10 s. About 160 sites | 0.5 s, `test_live_queue_rules.py:147` | under 0.1 ms after the frame before it, also under contention (5 runs each) | more than 1,000 times. No change |

- The windows of 0.2 s and 0.3 s expect no frame (`== []`). A slow runner can only make them pass.
- The survey covers elapsed-time checks site by site and frame-receive windows as one group. Beyond that it is best-effort (PM-155 A).

Not thresholds: the poll deadlines (`test_dex_sign_in.py:82`, `test_live_access_engine.py:164`, `test_scale_load.py` `_wait_for` and `_wait_for_autovacuum`) and every `lock_timeout` that a test expects to fire.

## Edge cases
- A lock that ends between two tries: `test_lock_released_within_retries_loads`.
- An `ACCESS EXCLUSIVE` holder that blocks reads: `test_access_exclusive_holder_refuses_as_busy_without_waiting`.
- A `REINDEX` that holds index locks: `test_reindex_holder_refuses_as_busy_without_waiting`.
- An index lock with no table lock: `test_index_holder_refuses_as_busy_without_waiting`.
- An index lock on a partition: `test_partition_index_holder_refuses_as_busy_without_waiting`.
- A sequence gap between the changes: the AC11 integration test takes the real positions.
- The bound fires before the paced work: the AC11 test fails at its unit count.
- A second frame exactly at the end of the window: the fake-timer test checks 299 ms and 300 ms.

## Adversarial cases
- A holder with the lock mode of autovacuum on a loaded database: `test_lock_held_on_non_empty_refuses_as_not_empty`.
- A holder that blocks plain reads: `test_access_exclusive_holder_refuses_as_busy_without_waiting`.
- A holder that the table lock of `ACCESS SHARE` allows, but whose index lock blocks the planner: `test_reindex_holder_refuses_as_busy_without_waiting`.
- A run counter that the test checks at the close request: another run that closes the session fails `test_fixed_cadence`.
- Mutations, not committed:
  - `load.py` of `main`: `test_autovacuum_lock_refuses_as_not_empty` gets "busy", and the other new tests fail.
  - Round 1 reads with `lock_timeout` 200 ms instead of the read lock: both holder tests fail. The sampler finds 18 and 19 waiting samples.
  - The read lock in `ACCESS SHARE` mode: the `REINDEX` test fails with 5,291 waiting samples, about 53 seconds.
  - `YIELD_UNITS` set to 10 to the power 9: the AC11 test finds 8,010,002 units in one turn.
  - The reconciliation sets its next deadline after the query: `test_fixed_cadence` fails at the deadline order.
  - The task debounce window restarts on each frame: the debounce test finds 2 task reads at 300 ms.
  - Round 3: refer to the tables below.

## Generalising check (round 2)
Each removed or replaced wall-clock check, the regression that it caught, and one mutation of that regression. None of the mutations is committed.

| Old check | Regression | Mutation | Assertion that rejects it |
|---|---|---|---|
| AC11: longest loop gap under 0.5 s | paced work that holds the loop | `YIELD_UNITS` set to 10 to the power 9 in `set_checks.py` | `YIELD_UNITS == SPEC_YIELD_UNITS`, and the per-turn bound (8,010,002 units in one turn) |
| AC11: longest loop gap under 0.5 s | a larger budget | `YIELD_UNITS` set to 40,000 | `YIELD_UNITS == SPEC_YIELD_UNITS` (40,000 against 20,000) |
| AC11: the bound in paced work (Codex finding 2) | the bound fires in a stalled query after paced work | the inbox decision runs 3 paced turns, then waits 5 s (scratch test) | `hand_offs == [(True, done, True)]`: the task was not in a step. The round 1 test passes this mutation |
| `test_fixed_cadence`: each start gap under 1.15 s | a cadence that drifts by the query time | the next deadline set after the query | the deadline order: the deadline minus 1 s is after the query start |
| `test_fixed_cadence`: each start gap under 1.15 s | a slower cadence | the next deadline at 2 times the cadence | the same deadline order |
| `test_fixed_cadence`: closure under 1.7 s | a closure one run late | the registry closes a session only when 2 runs in a row find it ended | `closed_in_run == [3]` (it was 4) |
| backstop test: sign-out under 2.8 s | a longer backstop | `idle_in_transaction_session_timeout` 4 s in `handoff.py` | the trace starts with "backstop 4s". The round 1 test passes this mutation |
| debounce test: second frame inside the real 300 ms window | a window that restarts on each frame | `clearTimeout` and a new timer on each frame | 2 task reads at 300 ms, 3 expected |
| debounce test: second frame inside the real 300 ms window | a longer window | `REFETCH_DEBOUNCE_MS` 400 | 2 task reads at 300 ms, 3 expected |
| `AppLive` retry test: the 5 s Vitest default | a slower retry | `MIN_RETRY_MS` 4,000 | the unchanged `waitFor` of 3 s: 1 socket, 2 expected |

## Mutations of round 3
None of the mutations is committed. Each one fails the named test. The other tests of the file pass.

| Counter or rule | Mutation | Test that rejects it | Assertion |
|---|---|---|---|
| AC11 inbox scan | no `pacer.step()` in the inbox scan of `_refetches()` (`access.py`) | `test_inbox_scan_yields_every_budget` | at most 20,000 inboxes in a turn. The 1.5 s integration test passes this mutation |
| AC11 change scan | no `pacer.step()` in the change loop of `_starts()` (`affected.py`) | `test_bound_fires_on_time_with_many_inboxes_and_changes` | the hand-off record: `(True, 58003, False)`, the task was not in a step. Round 4: on a slow runner this test can end before the change scan |
| AC11 undo loop | no `pacer.step()` in the undo loop of `inboxes_affected()` | `test_one_inbox_case_yields_inside_its_undo` | at least 3 samples with the undo part done |
| AC10 branch build | no loop turn before each part in `batched()` (`set_checks.py`) | `test_union_rows_yields_between_parts` | the three parts run in three different ticker turns |
| `load.py`: check of other locks | `_HELD_BY_OTHERS` never runs | the five `*_holder_refuses_as_busy_without_waiting` tests | `waits == 0` |
| `load.py`: release of the revision row lock | no rollback to the savepoint before the reads without the table lock | `test_late_index_lock_waits_without_the_revision_lock` | `revision_waits == [0]` |
| `load.py`: bound of the reads | no `lock_timeout` for the reads | both `test_late_index_lock_*` tests | the read waits until the holder ends after 60 s |
| `load.py`: the partition tree | `pg_partition_tree()` instead of `pg_inherits` (the first round 3 draft) | the four holder tests on plain tables | `waits == 0`. `pg_partition_tree()` returns no row for a plain table. The partition test passes this mutation |

## Mutations of round 4
None of the mutations is committed.

| Counter or rule | Mutation | Test that rejects it | Assertion |
|---|---|---|---|
| AC11 change scan | no `pacer.step()` in the change loop of `_starts()` | `test_change_scan_yields_every_budget` | 100,000 changes in one turn, at most 20,000 expected |
| `load.py`: the list of checked tables | the list before the revision row lock (the round 3 order) | `test_table_created_while_load_waits_is_checked` | the load succeeds (status 0), status 1 expected |
| reconciliation cadence | the next deadline at 0.5 times the cadence | `test_fixed_cadence` | offsets `[0.5, 0.5, 0.5]`, 1.0 expected |

## Deterministic test for each paced loop of AC11 and AC10
| Loop | Test with no timer | Counter |
|---|---|---|
| inbox scan of `_refetches()` | `test_inbox_scan_yields_every_budget` | `bisect_right` calls in each ticker turn |
| change scan of `_starts()` | `test_change_scan_yields_every_budget` | `get()` calls on the changes in each ticker turn |
| undo loop of `inboxes_affected()` | `test_one_inbox_case_yields_inside_its_undo` | undo calls seen by another task |
| branch build of `batched()` (AC10) | `test_union_rows_yields_between_parts` | the ticker turn of each statement |

## Mutations of round 5
None of the mutations is committed.

| Rule | Mutation | Test that rejects it | Assertion |
|---|---|---|---|
| read locks kept until the commit | roll the read savepoint back also on success (round 3 and 4) | `test_read_locks_stay_until_the_commit` | 22 indexes with no lock, 0 expected |
| `lock_timeout` restored | release the read savepoint without `set_config()` | `test_read_locks_stay_until_the_commit` | `lock_timeout` is `100ms`, `7s` expected |
| name check after the table lock | no check of the names against their oids | `test_swapped_table_after_a_try_refuses_as_busy[empty table]` | the load succeeds (status 0), status 1 expected |
| read `lock_timeout` of 100 ms | `lock_timeout` of 1 s for the reads | both `test_late_index_lock_*` tests | `('1s', ...)`, `('100ms', ...)` expected |
| AC11 hand-off inside a step | 3 paced turns, then a stalled query | `test_bound_hands_off_inside_a_pacer_step` | 110,000 units and `(True, 110000, False)` at the hand-off |
| query dispatch after each wait | `asyncio.sleep(0.4)` after each wait of the reconciliation | `test_fixed_cadence` | `('sleep', 92742)` before the dispatch, `('wait ended', 3)` expected |
| query dispatch after each wait | `asyncio.sleep(0)` after each wait | `test_fixed_cadence` | the dispatch in turn 4, the wait ended in turn 3 |

## Mutations of round 6
None of the mutations is committed.

| Rule | Mutation | Test that rejects it | Assertion |
|---|---|---|---|
| a gone name in `LOCK TABLE` | `load.py` of round 5 | `test_swapped_table_after_a_try_refuses_as_busy[nothing]` | "failed (UndefinedTable)", the busy message expected |
| a gone name in a read without the table lock | no `UndefinedTable` catch in `_rows_or_busy()` | `test_swapped_table_before_the_reads_refuses_as_busy[nothing]` | "failed (UndefinedTable)", the busy message expected |
| the bound hands off a pending examination | a database error at once in the inbox decision | `test_bound_fires_on_time_with_many_inboxes_and_changes` | no hand-off: `[] == [True]` |
| the backstop ends the paused hand-off | no `SET LOCAL idle_in_transaction_session_timeout` | `test_stall_past_backstop_then_sign_out` | `TimeoutError` at the 20 s limit after 20.3 s, no hang |
| the backstop is 2 s | a 4 s backstop | `test_stall_past_backstop_then_sign_out` | the trace starts with "backstop 4s" |

## Mutations of round 8
None of the mutations is committed.

| Rule | Mutation | Test that rejects it | Assertion |
|---|---|---|---|
| the release task ends the controlled wait | a release event that nobody sets, so the 30 s watchdog ends the wait | `test_bound_hands_off_inside_a_pacer_step` | `['watchdog'] == ['released']` after 30.3 s. Every other assertion of the test passes |

## Mutations of round 7
None of the mutations is committed.

| Rule | Mutation | Test that rejects it | Assertion |
|---|---|---|---|
| a sequence under the old name in `LOCK TABLE` | `load.py` of round 6 | `test_swapped_table_after_a_try_refuses_as_busy[sequence]` | "failed (WrongObjectType)", the busy message expected |
| a sequence under the old name before the reads | no identity check before "not empty" | `test_swapped_table_before_the_reads_refuses_as_busy[sequence]` | "not empty: public.p058_swap", the busy message expected |
| the identity check decides | an identity check that always finds the same tables | all five swap cases | "failed (UndefinedTable)", "failed (WrongObjectType)" or "not empty: public.p058_swap" |
| the bound of 1 second | `timeout=0` in `asyncio.wait()` of `_bounded()` | both AC11 bound tests | `[0] == [1.0]`. The round 6 versions of both tests pass this mutation |

## A fast unrelated failure cannot pass the AC5 and AC7 tests (round 6)
| Test | Fast failure | Assertion that rejects it |
|---|---|---|
| `test_bound_fires_on_time_with_many_inboxes_and_changes` | a database error or an early return of the examination | one pending hand-off, cancelled by the cleanup |
| `test_bound_hands_off_inside_a_pacer_step` | the same | at least 200,000 paced units and one hand-off inside a step |
| `test_inbox_scan_yields_every_budget` | an early return of the scan | exactly 50,000 counted inboxes |
| `test_change_scan_yields_every_budget` | an early return of the scan | exactly 100,000 counted changes |
| `test_fixed_cadence` | a reconciliation that stops | at least 3 dispatches and the close in run 3 |
| `test_stall_past_backstop_then_sign_out` | a hand-off that ends before the session step | the trace must start with the backstop read inside the session step |
| task debounce test | no reload at all | 3 task reads at 300 ms |
| `AppLive` retry test | no reconnect | 2 sockets within the 3 s wait |

## Real timers and the phase of their expiry (round 5)
No assertion of the AC11 and AC7 tests that this packet changed depends on the phase in which a real timer expires.

| Test | Real timer | Phase assertion | Mutation that it rejects |
|---|---|---|---|
| `test_bound_fires_on_time_with_many_inboxes_and_changes` | the 1 s bound | none: `result is None`, one pending hand-off that the cleanup cancels, and the 1.5 s limit | a bound that does not fail closed. Round 6: a database error at once |
| `test_bound_hands_off_inside_a_pacer_step` | none: the test ends the wait after 200,000 paced units | the hand-off inside a step | 3 paced turns, then a stalled query |
| `test_inbox_scan_yields_every_budget` | none | none | no `pacer.step()` in the inbox scan |
| `test_change_scan_yields_every_budget` | none | none | no `pacer.step()` in the change scan |
| `test_fixed_cadence` | the 1 s cadence | none: loop clock readings, event order and loop turns | a 0.5 s cadence, a drifting cadence, a sleep after each wait, a closure one run late |
| `test_stall_past_backstop_then_sign_out` | none: an event holds the writer. The 20 s `wait_for` limit only stops a broken run | none: the backstop value and the event order | a 4 s backstop, and no backstop (fails at the 20 s limit) |
| task debounce test | none: fake timers | none | a window that restarts, a 400 ms window |
| `AppLive` retry test | the 1 s retry | none: it waits up to 3 s for the second socket | a 4 s minimum retry |

## Lock waits in `load.py`
- Spec 058, "Lock waits of each step", lists each lock and catalogue access of both paths. It says whether each one can wait, and why it cannot wait while the command holds the revision row lock.
- Round 2 used a `ROW EXCLUSIVE` read lock. Round 3 removes it. A probe showed that `ALTER INDEX ... SET TABLESPACE` locks the index only, so no table lock can cover it.

## Old-code reproduction (AC1)
- Round 1: the `tries` fixture needed `load._try_lock`, which `main` does not have. For the round 1 run, Hermes added a stub `_try_lock` to the copy of `main`. The command never called it.
- Round 2 and round 3: the `tries` fixture records nothing when `_try_lock` is missing. Hermes copied `load.py` of `main` over the file with `git show main:api/src/pm/operator/scale/load.py` and made no other change. `test_autovacuum_lock_refuses_as_not_empty` then failed at its message check with "the database is busy: another transaction writes to it". Hermes restored the file after the run.

## Notes
- The repeat runs use a separate `pytest` process for each run. The contention runs pin the test process to CPU 0, next to a busy loop on CPU 0. The script starts the busy loop and stops it by its own PID.
- The PR draft records the results.
