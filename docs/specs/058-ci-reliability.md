# CI reliability: the scale load lock and the timing checks

**Spec file:** `docs/specs/058-ci-reliability.md`  
**Spec slug:** ci-reliability  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-17

## Problem statement
- Random CI failures cost extra review rounds in packets 055 and 056. David chose this packet on 2026-12-17.
- Source 1: `api/tests/test_scale_load.py::test_command_refuses_non_empty` failed on GitHub CI on `main` `8c734e0` (run 49917601659).
  - The second `fixture-scale` run refused with "the database is busy: another transaction writes to it".
  - The test expects "the database is not empty: public.activity, public.project".
- Source 2: AC11 of spec 056 checks that the event loop never waits 0.5 seconds. Under CPU contention the longest wait reached 0.44 seconds. The margin depends on the machine speed.
- Source 3: other tests can have wall-clock limits with the same small margin. This packet checks them.
- Spec 056 also states "about 0.13 seconds for 250 branches". The measured value in the CI fix round was 0.21 to 0.29 seconds.
- Goal: the tests give the same result on a fast machine and on a slow, loaded runner. The refusal rules of packet 046 stay.
- Expected outcome: the scale load refuses with the correct message, also when autovacuum runs. The changed tests check counts and order, not machine speed.

## Cause
### The busy refusal
- `_non_empty_tables()` in `api/src/pm/operator/scale/load.py` locks every checked table with one `LOCK TABLE ... IN EXCLUSIVE MODE NOWAIT`. A refused lock gave the busy refusal at once.
- A probe test sampled `pg_locks` and `pg_stat_activity` every 5 milliseconds during 80 load cycles. It found only one kind of other lock holder: `autovacuum worker`.
  - The workers held `ShareUpdateExclusiveLock` on `activity`, `project`, `task`, `task_assignment`, `team_membership`, `outbox` and `disclosure_revision`.
  - One worker held `AccessExclusiveLock` on `task_assignment`. Vacuum takes this lock to truncate empty pages at the end of a table.
- PostgreSQL 17, "Table-Level Locks": `EXCLUSIVE` conflicts with `SHARE UPDATE EXCLUSIVE`. So the `NOWAIT` lock fails while autovacuum or autoanalyze works on a freshly loaded table.
- PostgreSQL 17, "The Autovacuum Daemon": a conflicting lock request interrupts autovacuum. The page does not say when. It also says that an autovacuum to prevent transaction ID wraparound is not interrupted.
- The new test shows a worker that keeps its lock through 5 `NOWAIT` tries. So `NOWAIT` tries do not interrupt it.
- The launcher visits a database once in each `autovacuum_naptime` (1 minute by default). So the race is rare, and it depends on the time.
- `test_autovacuum_lock_refuses_as_not_empty` reproduces the CI failure with the old command: the refusal is "busy".

### The AC11 loop check
- `test_bound_fires_on_time_with_many_inboxes_and_changes` measured the longest gap between two turns of a sampler task.
- A stack sampler showed the longest gap (0.32 seconds on pvectaidev) in a turn with no paced work. It is in `_Decision.examine()` (`api/src/pm/live/access.py`), in `permitted_many()` and `topic_check()` for all 50,000 subscriptions. These loops have no pacing.
- So the gap measures the machine speed, not the pacing of the inbox decision. Packet 059 owns `api/src/pm/live/`. Refer to "Questions for David".

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| FIX-03 | C | 06-delivery-and-acceptance.md, section 4 | Tested, not changed: the command refuses a target that is not empty, with no write |
| FIX-02 | C / P | 06-delivery-and-acceptance.md, section 4 | Tested, not changed: the scale profile loads into an empty database |
| DEC-29.4 | C | ARCHITECTURE.md 4.5 | Kept: the load takes `disclosure_revision` `FOR UPDATE` first. The table lock stays `NOWAIT`, so no lock wait in name order |
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | Tested, not changed: the bound of the examination fires on time and fails closed. The 5-second value stays P |
| DEC-45.8 | C | 07-decision-register.md, ARCHITECTURE.md 6.4 | Tested, not changed: the reconciliation cadence and the closure of an ended session |
| RT-01 | C | 01-work-management.md (DEC-31.4) | Tested, not changed: the debounce window of a live reload starts at the first frame |

## Scope
In scope:
- `api/src/pm/operator/scale/load.py`: the retry of the table lock and the refusal without the lock.
- `api/tests/test_scale_load.py`: 4 new tests.
- `api/tests/test_live_set_batches.py`: only the AC11 test `test_bound_fires_on_time_with_many_inboxes_and_changes`.
- Spec 056: AC11, one decision-log line and the 0.13-second line.
- Spec 046: two notes on the refusal rule.
- The thresholds under 2 times that the survey found: `test_live_reconcile.py::test_fixed_cadence`, `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out`, one test in `web/src/TaskLive.test.tsx` and one test in `web/src/AppLive.test.tsx`.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- `api/src/pm/live/` and `api/tests/measure/`. Packet 059 changes them.
- The examination code, `docs/requirements/`, ADRs, DECs, migrations, dependencies and `.github/`.
- Other specs than 046 and 056, and the other parts of spec 056.
- The AC10 test and the other tests in `api/tests/test_live_set_batches.py`.
- Any connection to `pm_app_dev`.

## Assumptions
- The margin of a wall-clock check is its slack divided by the part of the time that depends on the machine speed. The slack is the limit minus the fixed timers on the path. A check is under 2 times when the slack is less than twice that part on a slow runner.
- A limit that a requirement states stays. An example is the 5 seconds of a fail-closed closure. The packet changes the check only when the slack is under 2 times.

## Proposed behavior / API
### Public interface
- `pm.operator.scale.load`:
  - New constant `LOCK_RETRY_DELAYS = (0.1, 0.2, 0.4, 0.8)`.
  - New functions `_try_lock()`, `_lock_with_retries()` and `_tables_with_rows()`.
  - Round 2: new constant `_READ_LOCK_MODE = "ROW EXCLUSIVE"`. The constant `_READ_WAIT` is gone.
  - `_non_empty_tables()` keeps its signature and its messages.
- No change to the CLI arguments, the exit codes or the refusal messages.

### Inputs / outputs
- Inputs: no change.
- Outputs:
  - The command tries the `NOWAIT` table lock up to 5 times. It waits 0.1, 0.2, 0.4 and 0.8 seconds between the tries. Each try runs in a savepoint, so a refused try leaves the transaction usable.
  - With the lock, the command checks the tables as before.
  - Without the lock after the fifth try, the command takes `LOCK TABLE ... IN ROW EXCLUSIVE MODE NOWAIT` on the checked tables in a savepoint. Then it reads each table:
    - Tables with committed rows give "the database is not empty: <tables>".
    - No table with rows gives "the database is busy: another transaction writes to it".
    - A refused read lock also gives the busy refusal.
  - Round 2 (Codex finding 1): round 1 read with `lock_timeout` 200 milliseconds. That read waited, and a holder of an `ACCESS EXCLUSIVE` lock that then waits for `disclosure_revision` closes a deadlock cycle. Its own deadlock check can find the cycle first.
  - The command loads only after it holds the lock.
- Error handling: no change. `Refused` gives exit status 1.

### Examples
```bash
uv run --no-sync pytest api/tests/test_scale_load.py -k "autovacuum or retries or non_empty or busy or access_exclusive" -q
```

## Acceptance criteria
- AC1: A test proves the cause on PostgreSQL 17. An autovacuum worker holds `SHARE UPDATE EXCLUSIVE` on the freshly loaded `activity` table, by `pg_locks` and `pg_stat_activity`. A single `LOCK TABLE activity IN EXCLUSIVE MODE NOWAIT` then fails. The command refuses with "the database is not empty: public.activity, public.project", after 5 refused tries. The worker still holds its lock afterwards. With the `main` version of `load.py`, the same test gets the busy refusal. Round 2: the test runs on `load.py` of `main` with no other change.
- AC2: The command tries the `NOWAIT` lock 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. A lock that another session releases inside this window does not refuse the load. Each try stays `NOWAIT`, so the command never waits for a lock in name order.
- AC3: When the lock stays unavailable, committed rows give the "not empty" refusal with the table names. An empty database gives the "busy" refusal. The refusal messages do not change. `test_command_refuses_busy_database` passes unchanged. Round 2:
  - The reads without the `EXCLUSIVE` lock first take `ROW EXCLUSIVE` on the checked tables with `NOWAIT`. When that read lock is not available, the command gives the busy refusal.
  - With another session that holds `ACCESS EXCLUSIVE` on a checked table, the command refuses as busy. No backend of the database waits for a lock during the run, by `pg_locks`.
  - The same holds for a `REINDEX` in an open transaction. It holds `SHARE` on the table and `ACCESS EXCLUSIVE` on its indexes.
- AC4: `test_command_refuses_non_empty` gives the same result with and without autovacuum. It passes 30 separate runs in a row.
- AC5: The AC11 test counts the work units of every `Pacer` step in each loop turn of a ticker task. Each turn holds at most two budgets of 20,000 units and one step. The test proves that the bound ended the examination:
  - `_bounded()` hands the pending examination to the cleanup exactly once.
  - The paced work started before the hand-off, and no unit runs after it.
  - The cancel ends the handed task.
  - The 1.5-second check of AC11 stays. AC11 and the decision log of spec 056 record the change.
  - Round 2 (Codex finding 2): the handed task was suspended inside a `Pacer` step at the hand-off, and its cancel arrived there. Paced units ran in at least 2 loop turns before the hand-off.
  - Round 2 (Codex finding 3): the test pins the budget of spec 056 AC11 (20,000 units). It does not take the limit from `pm.live`.
- AC6: Spec 056 states the measured time of one part, 0.21 to 0.29 seconds on pvectaidev, and that it depends on the machine speed.
- AC7: The test plan lists each wall-clock check in `api/tests` and `web/src` with its margin. `api/tests/measure/` is out of scope. Each check under 2 times changes to counts, loop-clock order, fake timers or a limit far above the typical time:
  - `test_fixed_cadence`
  - `test_stall_past_backstop_then_sign_out`
  - "the debounce window starts at the first frame and does not restart"
  - "after a close before the first valid frame, no socket opens until /me answers".
  - Round 2 (Codex finding 4): `test_stall_past_backstop_then_sign_out` reads the backstop of the hand-off transaction (`idle_in_transaction_session_timeout`, 2 seconds). It checks the order "backstop", "signed out", "resumed".
  - Round 2 (Codex finding 5): the survey also lists the 5-, 10- and 20-second limits of the two long-outage retry tests in `BoardLive.test.tsx` and `TaskLive.test.tsx`.
- AC8: A named mutation makes each changed check fail. Each changed test passes 20 separate runs. Each changed test passes 10 separate runs pinned to CPU 0 next to a busy loop on CPU 0. Round 2: for each removed or replaced wall-clock check, the test plan names the regression that it caught and one mutation of that regression. The new test rejects each mutation. The `AppLive` change only raises the test time limit. Its unchanged 3-second `waitFor` rejects a slower retry.

## Security considerations
- Auth/authz impact: none. The tests check the session and access rules. They do not change them.
- Input handling or injection risk: none. The table names still come from the catalogue and go through `psycopg.sql.Identifier`. The read lock mode is a constant.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The refusal messages do not change.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers:
  - The load still writes only after it holds the `EXCLUSIVE` lock on every checked table. So the guarantee of packet 046 stays: no row of another transaction arrives between the check and the commit.
  - The retry holds the `disclosure_revision` row lock for at most about 1.5 seconds longer. Access-change writers wait for that time at most. No new deadlock is possible, because the command waits for no lock.
  - The test fixture `fast_autovacuum` changes `autovacuum_naptime` of the throwaway test container for one test, and resets it.

## Edge cases
- A real writer holds a lock on a checked table of an empty database: "busy" after about 1.5 seconds, no write.
- A writer holds a lock, and another table has committed rows: "not empty". This refusal is also correct, and the command writes nothing.
- An `ACCESS EXCLUSIVE` holder: the `ROW EXCLUSIVE NOWAIT` read lock is refused, so "busy" with no wait.
- A `REINDEX` in an open transaction: the read lock conflicts with its `SHARE` lock, so "busy". An `ACCESS SHARE` read lock does not conflict with it. The planner of a read then waits for the `ACCESS EXCLUSIVE` lock on the indexes.
- A lock that ends between two tries: the next try gets the lock, and the load continues.
- The bound of AC11 fires before the paced work starts: the AC11 test fails. Its check of the pacing then has no data.

## Test guidance
- AC1 -> `api/tests/test_scale_load.py::test_autovacuum_lock_refuses_as_not_empty`
- AC2 -> `api/tests/test_scale_load.py::test_lock_released_within_retries_loads`
- AC3 -> `api/tests/test_scale_load.py::test_lock_held_on_non_empty_refuses_as_not_empty`, `test_access_exclusive_holder_refuses_as_busy_without_waiting`, `test_reindex_holder_refuses_as_busy_without_waiting`, `test_command_refuses_busy_database`
- AC4 -> `api/tests/test_scale_load.py::test_command_refuses_non_empty`, 30 runs
- AC5 -> `api/tests/test_live_set_batches.py::test_bound_fires_on_time_with_many_inboxes_and_changes`
- AC6 -> review of spec 056, "Open risks"
- AC7 -> `api/tests/test_live_reconcile.py::test_fixed_cadence`, `api/tests/test_live_send_deadline.py::test_stall_past_backstop_then_sign_out`, `web/src/TaskLive.test.tsx` and `web/src/AppLive.test.tsx`, the survey table in the test plan
- AC8 -> the repeat and mutation runs in the PR draft

## Questions for David
- The unpaced loops of `_Decision.examine()` over all subscriptions held the event loop for 0.32 seconds with 50,000 subscriptions on pvectaidev. A slower runner can stretch this past 0.5 seconds. AC11 no longer checks it. Packet 059 owns `api/src/pm/live/`. Do you want a Follow-up there that paces these loops?

## Open risks
- The AC11 test needs the paced work to start before the 1-second bound. Without load, the first paced unit ran at 0.24 to 0.42 seconds. Under contention on CPU 0, it ran at 0.48 to 0.51 seconds. A runner more than 2 times slower than that fails the test at its unit count. It does not pass with an empty check.
- The AC11 test runs its 4,000 changes once in each test session. In a second run in the same session, the outbox sequence has moved past the deleted changes. Every inbox then has the same first change, and the examination ends before the bound. The test fails in that case. `make test` runs it once.
- Round 2: a read without the `EXCLUSIVE` lock takes `ROW EXCLUSIVE` with `NOWAIT`. `REINDEX CONCURRENTLY` and `CREATE INDEX CONCURRENTLY` hold `SHARE UPDATE EXCLUSIVE` on the table, which this mode allows. If one of them holds a stronger lock on an index at that moment, the planner of the read can wait. The tests do not cover this case. The locked path is not affected, because `EXCLUSIVE` conflicts with `SHARE UPDATE EXCLUSIVE`.

## Decision log
- 2026-12-17: retry plus a refusal without the lock, not only one of them. Reason: the retry covers a short autovacuum on an empty database. The rows decide a non-empty database, also when a long vacuum or a wraparound vacuum holds its lock.
- 2026-12-17: the test keeps autovacuum on. Reason: the command now gives the same result with and without the lock, so the test needs no change. `test_autovacuum_lock_refuses_as_not_empty` forces the autovacuum case on purpose.
- 2026-12-17: the reads without the lock have a 200-millisecond lock timeout. Reason: an `ACCESS EXCLUSIVE` holder also blocks reads. A plain wait there can last as long as that holder. Superseded in round 2.
- 2026-12-17, round 2: the reads take `ROW EXCLUSIVE` with `NOWAIT` first, not a lock timeout. Reason: a read that waits can close a deadlock cycle with a holder that then waits for `disclosure_revision`.
- 2026-12-17, round 2: `ROW EXCLUSIVE`, not the `ACCESS SHARE` of the Codex proposal. Reason: `ACCESS SHARE` allows a `REINDEX` in an open transaction. A test then found the planner of a read waiting for about 53 seconds. `ROW EXCLUSIVE` still allows autovacuum and plain writers.
- 2026-12-17, round 2: the backstop test reads `idle_in_transaction_session_timeout` inside the hand-off transaction. Reason: a longer backstop passes the order check alone, because `gather()` keeps the stall open until the sign-out ends.
- 2026-12-17: the AC11 test keeps its 1.5-second limit. Reason: the bound fires during paced work, so it is late by one turn of about 0.1 seconds. The slack of 0.5 seconds is more than 2 times that.
- 2026-12-17: the fail-closed and closure limits of the live tests stay. Reason: a requirement states them, and their slack is at least 2 times the part that depends on the machine speed.
