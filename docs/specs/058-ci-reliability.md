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
- Source 2: AC11 of spec 056 checks that the event loop never waits 0.5 seconds. Under CPU contention the longest wait reached 0.44 seconds.
- Source 3: other tests can have wall-clock limits with the same small margin. This packet checks them.
- Spec 056 also states "about 0.13 seconds for 250 branches". The measured value in the CI fix round was 0.21 to 0.29 seconds.
- Goal: the tests give the same result on a fast machine and on a slow, loaded runner. The refusal rules of packet 046 stay.
- Expected outcome: the scale load refuses with the correct message, also when autovacuum runs. The changed tests check counts and order, not machine speed.

## Cause
### The busy refusal
- The command of `main` locks every checked table with one `LOCK TABLE ... IN EXCLUSIVE MODE NOWAIT`. A refused lock gives the busy refusal at once.
- The CI log does not name the lock holder. The most likely holder is autovacuum or autoanalyze. This packet reproduces that case by force. Nobody observed it in the CI run.
- A probe test sampled `pg_locks` and `pg_stat_activity` every 5 milliseconds during 80 load cycles. It recorded only backends that are not client backends.
  - It found `autovacuum worker` backends with `ShareUpdateExclusiveLock` on `activity`, `project`, `task`, `task_assignment`, `team_membership`, `outbox` and `disclosure_revision`.
  - One worker held `AccessExclusiveLock` on `task_assignment`. Vacuum takes this lock to truncate empty pages at the end of a table.
  - The 80 cycles had no busy refusal.
- PostgreSQL 17, "Table-Level Locks": `EXCLUSIVE` conflicts with `SHARE UPDATE EXCLUSIVE`. So the `NOWAIT` lock fails while autovacuum or autoanalyze works on a table.
- PostgreSQL 17, "The Autovacuum Daemon": a conflicting lock request interrupts autovacuum. The page does not say when. An autovacuum to prevent transaction ID wraparound is not interrupted.
- The new test shows a worker that keeps its lock through 5 `NOWAIT` tries. So `NOWAIT` tries do not interrupt it.
- `test_autovacuum_lock_refuses_as_not_empty` forces a slow autovacuum. With `load.py` of `main`, it gets the busy refusal of the CI run.

### The AC11 loop check
- `test_bound_fires_on_time_with_many_inboxes_and_changes` measured the longest gap between two turns of a sampler task.
- A stack sampler found the longest gap (0.32 seconds on pvectaidev) in a turn with no paced work.
- That gap is in `_Decision.examine()` (`api/src/pm/live/access.py`), in `permitted_many()` and `topic_check()` for all 50,000 subscriptions. These loops have no pacing.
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
- `api/src/pm/operator/scale/load.py`: the retry of the table lock, the check of other locks and the refusal without the table lock.
- `api/tests/test_scale_load.py`: new tests for these rules.
- `api/tests/test_live_set_batches.py`: only the AC11 tests.
- Spec 056: AC11, one decision-log line and the 0.13-second line.
- Spec 046: notes on the refusal rule.
- The thresholds under 2 times that the survey found:
  - `test_live_reconcile.py::test_fixed_cadence`
  - `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out`
  - one test in `web/src/TaskLive.test.tsx`
  - one test in `web/src/AppLive.test.tsx`.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- `api/src/pm/live/` and `api/tests/measure/`. Packet 059 changes them.
- The examination code, `docs/requirements/`, ADRs, DECs, migrations, dependencies and `.github/`.
- Other specs than 046 and 056, and the other parts of spec 056.
- The AC10 test and the other tests in `api/tests/test_live_set_batches.py`.
- Any connection to `pm_app_dev`.

## Assumptions
- The margin of a wall-clock check is its slack divided by the part of the time that depends on the machine speed.
- The slack is the limit minus the fixed timers on the path. A check is under 2 times when the slack is less than twice that part on a slow runner.
- A limit that a requirement states stays. An example is the 5 seconds of a fail-closed closure.

## Proposed behavior / API
### Public interface
- `pm.operator.scale.load`:
  - New constant `LOCK_RETRY_DELAYS = (0.1, 0.2, 0.4, 0.8)`.
  - New constants `_READ_WAIT` (`lock_timeout` 100 milliseconds), `_HELD_BY_OTHERS` (a `pg_locks` query) and `BUSY`.
  - New functions `_try_lock()`, `_lock_with_retries()`, `_checked_tables()`, `_rows_or_busy()` and `_tables_with_rows()`.
  - `_non_empty_tables()` is gone. `prepare_load()` keeps its signature.
- No change to the CLI arguments, the exit codes or the refusal messages.

### Inputs / outputs
- Inputs: no change.
- Outputs, in this order:
  1. The checks of the name, the revision and the relations, as in packet 046.
  2. A savepoint, then `disclosure_revision` `FOR UPDATE` (DEC-29.4 step 1).
  3. The list of checked tables, from the catalogue, after the revision row lock. Round 4: round 3 read it before that lock. Refer to "Catalogue reads".
  4. Up to 5 tries of `LOCK TABLE ... IN EXCLUSIVE MODE NOWAIT`, each in a savepoint. The waits between them are 0.1, 0.2, 0.4 and 0.8 seconds.
  5. Without the table lock: a rollback to the savepoint of step 2. This ends the revision row lock before any read.
  6. The check of other locks: `ACCESS EXCLUSIVE`, held by another session, on a checked table, a partition of it or an index of either. Any such lock gives the busy refusal.
  7. The reads, in a savepoint with `lock_timeout` 100 milliseconds. A timeout gives the busy refusal. The rollback of this savepoint ends the setting.
- The refusals:
  - Tables with committed rows give "the database is not empty: <tables>".
  - Without the table lock and with no rows: "the database is busy: another transaction writes to it".
- The command loads only after it holds the revision row lock and the table lock.
- Error handling: no change. `Refused` gives exit status 1.

### Why these steps
- `ACCESS EXCLUSIVE` is the only mode that conflicts with the `ACCESS SHARE` lock of a read (PostgreSQL 17, "Table-Level Locks").
- The planner of a read takes `ACCESS SHARE` on every index of the table. `LOCK TABLE` cannot lock an index. PostgreSQL 17 refuses it with "cannot lock relation".
- `ALTER INDEX ... SET TABLESPACE` holds `ACCESS EXCLUSIVE` on one index only. A probe showed no lock on its table. So a table lock alone cannot keep a read from waiting.
- Option (a) of the review is therefore not possible. This packet combines option (b) and option (c).
  - Option (c): the reads without the table lock run after the end of the revision row lock.
  - Option (b): the check of other locks, and a bound of 100 milliseconds for a lock that arrives after the check.

### Lock waits of each step
| Step | Lock | Can it wait | Why not while the command holds the revision row lock |
|---|---|---|---|
| 1. Schema checks | `ACCESS SHARE` on `alembic_version` and on catalogues | yes, behind `ACCESS EXCLUSIVE` on them | it runs before the revision row lock |
| 2. `FOR UPDATE` | the revision row | yes: the first lock of packet 046 (DEC-29.4) | it is that lock |
| 3. List of checked tables | catalogue reads | only behind `ACCESS EXCLUSIVE` on a catalogue | round 4: it runs after the revision row lock, as in packet 046. Refer to "Open risks" |
| 4. Table lock | `EXCLUSIVE` with `NOWAIT` | no | `NOWAIT`. The waits between the tries are timers |
| 5. Rollback | none | no | it ends the revision row lock |
| 6. Check of other locks | `pg_index`, `pg_inherits` and `pg_locks` | only behind `ACCESS EXCLUSIVE` on a catalogue | refer to "Open risks" |
| 7. Reads | `ACCESS SHARE` on the table and its indexes | at most 100 ms, for a lock taken after step 6 | without the table lock, the revision row lock ends at step 5. With it, the wait is at most 100 ms |
| 8. Name check (round 5) | catalogue reads of `pg_class` and `pg_namespace` | only behind `ACCESS EXCLUSIVE` on a catalogue | it runs after step 4. Refer to "Open risks" |

### Catalogue reads
- Step 1 reads `current_database()`, `to_regclass()` of the required relations and `alembic_version`. It runs before the revision row lock.
- Step 3 reads `pg_class` and `pg_namespace` for the list of checked tables. It runs after the revision row lock.
- Step 6 reads `pg_index` and `pg_inherits`. It runs after the table lock, or after the end of the revision row lock.
- Why no table passes unchecked between them:
  - The list of step 3 comes after the wait for the revision row. A table that a holder of that row creates and fills before its commit is in the list.
  - Step 4 locks every table of the list. With the `EXCLUSIVE` lock, no session can create an index on these tables. So the index list of step 6 is complete.
  - A table created after step 3 is not in the list. This is the rule of packet 046, and this packet does not change it.

- Round 5: after the table lock, step 8 checks that each listed schema and name still resolves to its listed oid. A table renamed between two tries, with a new table under its old name, gives the busy refusal.

### Errors when a listed table changes (rounds 6 and 7)
| Statement | Renamed, nothing under the old name | Dropped schema | An empty table under the old name | A sequence or another object under the old name | Refusal |
|---|---|---|---|---|---|
| `LOCK TABLE ... NOWAIT` (step 4) | `UndefinedTable` | `InvalidSchemaName` | locks the new table. Step 8 finds another oid | `WrongObjectType` | busy |
| Reads with the table lock (step 7) | not possible: the lock and step 8 keep every name | not possible | not possible | not possible | none |
| Reads without the table lock (step 7) | `UndefinedTable` | `InvalidSchemaName` | reads the new table. The identity check finds another oid | reads the sequence. The identity check finds another oid | busy |
| Check of other locks (step 6) | none: it uses oids | none | none | none | not applicable |
| Name check (step 8) | none: it gives false | none: it gives false | none: it gives false | none: it gives false | busy |

- Round 7: `_try_lock()` and `_rows_or_busy()` catch `UndefinedTable`, `InvalidSchemaName`, `UndefinedObject` and `WrongObjectType`. They then run the identity check of step 8.
- A changed identity gives the busy refusal. When every listed name still names its listed oid, the error is not a change of a listed table, and the command raises it.
- Round 7: without the table lock, the identity check also runs before a "not empty" refusal. A sequence under the old name has a row, so it read as a table with rows.
- Round 8: so these four error classes on a listed table give the busy refusal when the identity check finds a changed table. Otherwise the command raises the error. Other rename or replace cases are best-effort. Refer to "Open risks". Both refusals write no row.

### Savepoints and the locks that stay
| Savepoint | On success | Locks that stay until the commit | On failure |
|---|---|---|---|
| `held`, before the revision row lock | released | the revision row lock, the `EXCLUSIVE` table locks and the read locks taken inside it | rolled back without the table lock: the revision row lock ends, and the command refuses |
| each try of `_try_lock()` | released | the `EXCLUSIVE` lock on every checked table | rolled back: the refused try took no lock |
| the reads of `_rows_or_busy()` | released (round 5) | the `ACCESS SHARE` locks of the reads on the tables and their indexes. `set_config()` restores the earlier `lock_timeout` | rolled back on the busy path only, and the command refuses |

- On the success path no lock that the reads or the table lock take ends before the commit. This is the rule of packet 046.
- Round 3 and round 4 rolled the read savepoint back also on success. That ended the index locks of the reads before `COPY`.

### Why no deadlock
- A cycle needs a session that waits for a lock of the command and holds a lock that a read of the command waits for.
- Step 6 refuses when another session already holds such a lock. So that session takes its lock after step 6.
- So its wait for the command also starts after step 6. The command ends steps 6 and 7 within the reads plus 100 milliseconds.
- The default `deadlock_timeout` is 1 second. So no deadlock check runs while the cycle exists. The command never runs its own check, because its wait is shorter.

### Examples
```bash
uv run --no-sync pytest api/tests/test_scale_load.py -k "autovacuum or retries or non_empty or busy or holder or late_index" -q
```

## Acceptance criteria
- AC1: A test proves the forced case on PostgreSQL 17.
  - An autovacuum worker holds `SHARE UPDATE EXCLUSIVE` on the freshly loaded `activity` table, by `pg_locks` and `pg_stat_activity`.
  - A single `LOCK TABLE activity IN EXCLUSIVE MODE NOWAIT` then fails.
  - The command refuses with the whole "not empty" message after 5 refused tries. The worker still holds its lock afterwards.
  - With the `main` version of `load.py`, and no other change, the same test gets the busy refusal.
- AC2: The command tries the `NOWAIT` lock 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. A lock that another session releases inside this window does not refuse the load.
- AC3: The refusal without the table lock.
  - Committed rows give the "not empty" refusal with every table name. An empty database gives the "busy" refusal.
  - The refusal messages do not change. `test_command_refuses_busy_database` passes unchanged.
  - Round 3: the reads without the table lock run after the end of the revision row lock.
  - Round 4: the list of checked tables comes after the revision row lock. A table that a holder of that lock creates and fills gives the "not empty" refusal.
  - Round 5: a listed table renamed between two tries, with an empty table under its old name, gives the busy refusal. No fixture row is written.
  - Round 6: a listed table renamed with no new table under its old name gives the busy refusal. This holds after a refused try and before the reads.
  - Round 7: a sequence under the old name of a renamed listed table gives the busy refusal, after a refused try and before the reads.
  - Round 5: after `prepare_load()` returns, the load session holds a lock on every index of the loaded tables. Its `lock_timeout` is the value from before the check.
- AC4: `test_command_refuses_non_empty` gives the same result with and without autovacuum. It passes 30 separate runs in a row.
- AC5: The AC11 tests.
  - Round 5: the integration test checks only the fail-closed result and the 1.5-second limit of AC11. It makes no assertion on the phase in which the real timer expires.
  - Round 6: the integration test also checks that the cleanup gets exactly one pending examination and cancels it. A database error at once gives no hand-off.
  - Round 7: both bound tests check that `_bounded()` passes exactly 1.0 seconds to `asyncio.wait()`.
  - Round 5: a hand-off test ends the bound by a deadline that it controls, after 200,000 real paced units. No real timer decides the phase.
  - The hand-off test counts the units of every `Pacer` step in each loop turn of a ticker task. A turn holds at most two budgets of 20,000 units plus one step.
  - It proves that the bound ended the examination. `_bounded()` hands the pending examination to the cleanup exactly once.
  - At the hand-off, the task is suspended inside a `Pacer` step, and the cancel arrives there. Paced units ran in at least 2 loop turns before it. No unit runs after the hand-off.
  - The test pins the budget of spec 056 AC11 (20,000 units). It does not take the limit from `pm.live`.
  - Round 3: the test takes the change positions from `INSERT ... RETURNING pos`. It checks that the inboxes start at 4,000 distinct changes.
  - Round 3: a deterministic test counts the inbox scan of `_refetches()` without `Pacer.step`. No loop turn scans more than 20,000 inboxes.
  - Round 4: a deterministic test counts the change scan of `_starts()` without `Pacer.step`. No loop turn reads more than 20,000 changes.
  - AC11 and the decision log of spec 056 record the change.
- AC6: Spec 056 states the measured duration of one part, 0.21 to 0.29 seconds on pvectaidev, and that it depends on the machine speed.
- AC7: The test plan lists each wall-clock check in `api/tests` and `web/src` with its margin. Each check under 2 times changes to counts, loop-clock order, fake timers or a limit far above the typical time:
  - `test_fixed_cadence`
  - `test_stall_past_backstop_then_sign_out`. It also reads the backstop of the hand-off transaction (2 seconds). Round 6: an event holds the writer. A separate connection sees PostgreSQL end the hand-off backend, then the sign-out succeeds, then the writer resumes.
  - "the debounce window starts at the first frame and does not restart"
  - "after a close before the first valid frame, no socket opens until /me answers".
- AC8: A named mutation makes each changed check fail. The test plan lists each mutation and the assertion that rejects it.
  - Each changed test passes 20 separate runs. Each changed scale load test passes 30.
  - Each changed test passes 10 separate runs pinned to CPU 0 next to a busy loop on CPU 0.
  - The `AppLive` change only raises the test time limit. Its unchanged 3-second `waitFor` rejects a slower retry.
- AC9: Round 3. While the command holds the revision row lock, it waits for no lock. The exceptions are in "Lock waits of each step".
  - Another session with `ACCESS EXCLUSIVE` on a table, an index, a partition index or a `REINDEX` gives "busy" at once. No client backend waits, by `pg_locks`. Round 4: an autovacuum worker can wait for the index lock of the holder, and the sampler ignores it.
  - A lock that arrives after the check makes a read wait at most 100 milliseconds. Then the command refuses as busy.
  - Round 5: the tests read the `lock_timeout` of each read (100 milliseconds) and its SQLSTATE (55P03) inside the load session. They do not depend on sampler timing.
  - Without the table lock, no sample finds a waiting backend of the command that holds a lock on `disclosure_revision`.

## Security considerations
- Auth/authz impact: none. The tests check the session and access rules. They do not change them.
- Input handling or injection risk: none. The table names and the oids come from the catalogue. The names go through `psycopg.sql.Identifier`. The oids are a bound array parameter.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The refusal messages do not change.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers:
  - The load still writes only after it holds the `EXCLUSIVE` lock on every checked table. So the guarantee of packet 046 stays: no row of another transaction arrives between the check and the commit.
  - The retry holds the `disclosure_revision` row lock for at most about 1.5 seconds longer. Access-change writers wait for that time at most.
  - The test fixture `fast_autovacuum` changes `autovacuum_naptime` of the throwaway test container for one test, and resets it.

## Edge cases
- A real writer holds a lock on a checked table of an empty database: "busy" after about 1.5 seconds, no write.
- A writer holds a lock, and another table has committed rows: "not empty". This refusal is also correct, and the command writes nothing.
- An `ACCESS EXCLUSIVE` holder on a table, an index or a partition index: "busy" at the check of other locks, with no read.
- A `REINDEX` in an open transaction: `ACCESS EXCLUSIVE` on the indexes, so "busy" at the same check.
- A lock that ends between two tries: the next try gets the lock, and the load continues.
- The bound of AC11 fires before the paced work starts: the integration test still passes, because it has no phase check. The hand-off test ends the bound itself after 200,000 paced units.
- The examination ends at once with a database error: the integration test fails, because the cleanup gets no pending examination.

## Test guidance
- AC1 -> `api/tests/test_scale_load.py::test_autovacuum_lock_refuses_as_not_empty`
- AC2 -> `api/tests/test_scale_load.py::test_lock_released_within_retries_loads`
- AC3 -> `api/tests/test_scale_load.py::test_lock_held_on_non_empty_refuses_as_not_empty`, `test_swapped_table_after_a_try_refuses_as_busy` (3 cases), `test_swapped_table_before_the_reads_refuses_as_busy` (2 cases), `test_command_refuses_busy_database`, `test_late_index_lock_waits_without_the_revision_lock`, `test_table_created_while_load_waits_is_checked`, `test_read_locks_stay_until_the_commit`
- AC4 -> `api/tests/test_scale_load.py::test_command_refuses_non_empty`, 30 runs
- AC5 -> `api/tests/test_live_set_batches.py`: `test_bound_fires_on_time_with_many_inboxes_and_changes`, `test_bound_hands_off_inside_a_pacer_step`, `test_inbox_scan_yields_every_budget`, `test_change_scan_yields_every_budget`
- AC6 -> review of spec 056, "Open risks"
- AC7 -> `api/tests/test_live_reconcile.py::test_fixed_cadence`, `api/tests/test_live_send_deadline.py::test_stall_past_backstop_then_sign_out`, `web/src/TaskLive.test.tsx` and `web/src/AppLive.test.tsx`, the survey table in the test plan
- AC8 -> the repeat and mutation runs in the test plan and the PR draft
- AC9 -> `api/tests/test_scale_load.py`: the five `*_holder_refuses_as_busy_without_waiting` tests and the two `test_late_index_lock_*` tests

## Questions for David
- The unpaced loops of `_Decision.examine()` held the event loop for 0.32 seconds with 50,000 subscriptions on pvectaidev.
  - A slower runner can stretch this past 0.5 seconds. AC11 no longer checks it.
  - Packet 059 owns `api/src/pm/live/`. Do you want a Follow-up there that paces these loops?
  - Done in packet 062 (PM-157): the loops of `examine()` and `permitted_many()` take steps of one shared `Pacer`.

## Open risks
- The AC11 integration test needs the examination to be still pending when the 1-second bound expires. Round 6: it has no unit count and no phase check.
  - The examination runs about 8 million paced units. So a slower runner makes a pending examination more certain, not less.
- Steps 1, 3 and 6 read system catalogues. Steps 3 and 6 can run while the command holds the revision row lock. A session with `ACCESS EXCLUSIVE` on a catalogue, for example `VACUUM FULL pg_class`, makes every statement of every session wait. This packet does not cover that case.
- A lock taken after the check of other locks can make a read wait at most 100 milliseconds. With the table lock, the command holds the revision row lock during that wait.
- The bounded read wait relies on `deadlock_timeout` (default 1 second) being longer than the 100-millisecond read `lock_timeout`.
- Round 7: other rename or replace cases are best-effort. An example is an object that replaces a listed table between two tries and raises an error outside the four classes of "Errors when a listed table changes". The real controls are the identity check, the `NOWAIT` locks and the busy refusal.
- PM-155 A: the threshold survey is complete for elapsed-time checks only. The frame-receive windows are one grouped row in the test plan.
- PM-153 A: concurrent DDL on the checked tables or their indexes during a load is best-effort. The exceptions are the read locks kept to the commit and the error classes of "Errors when a listed table changes". These give busy when the identity check finds a changed table. The real control is that `fixture-scale` runs only on a new, empty, throwaway database and refuses `pm_app_dev`.

## Decision log
- 2026-12-17: retry plus a refusal without the lock, not only one of them. Reason: the retry covers a short autovacuum on an empty database. The rows decide a non-empty database, also during a long vacuum.
- 2026-12-17: the test keeps autovacuum on. Reason: the command gives the same result with and without the lock. `test_autovacuum_lock_refuses_as_not_empty` forces the autovacuum case on purpose.
- 2026-12-17: the reads without the lock have a 200-millisecond lock timeout. Superseded in round 2.
- 2026-12-17, round 2: the reads take `ROW EXCLUSIVE` with `NOWAIT` first. Reason: a read that waits while the command holds `disclosure_revision` can close a deadlock cycle. Superseded in round 3.
- 2026-12-17, round 2: `ROW EXCLUSIVE`, not `ACCESS SHARE`. Reason: with `ACCESS SHARE`, the planner of a read waited about 53 seconds behind a `REINDEX`.
- 2026-12-17, round 2: the backstop test reads `idle_in_transaction_session_timeout` inside the hand-off transaction. Reason: a longer backstop passes the order check alone.
- 2026-12-17, round 3: the check of other locks in `pg_locks` and the 100-millisecond bound. Without the table lock, the revision row lock ends before the reads. Reason: a table lock cannot cover the index locks of the planner.
- 2026-12-17, round 3: the round 2 `ROW EXCLUSIVE` read lock is gone. Reason: the check of other locks covers the table and its indexes.
- 2026-12-17, round 3: `pg_inherits`, not `pg_partition_tree()`. Reason: `pg_partition_tree()` returns no row for a table that is not partitioned. A test showed the missed lock.
- 2026-12-17, round 3: the inbox scan test counts `bisect_right` calls. Reason: `_refetches()` calls it once for each inbox, and the count does not depend on `Pacer.step`.
- 2026-12-17, round 4: the list of checked tables comes after the revision row lock again. Reason: round 3 read it before that lock, so a table created during the wait was not checked.
- 2026-12-17, round 4: a deterministic test for the change scan. Reason: on a slow runner the 1.5-second integration test can end before the change scan.
- 2026-12-17, round 4: `test_fixed_cadence` checks each deadline against the loop clock reading that computed it. Reason: the order check alone also passed a 0.5-second cadence.
- 2026-12-17, round 4: no separate connection for the lock check (PM-151 A). The deadlock risk with a short `deadlock_timeout` is an open risk.
- 2026-12-17, round 5: the read savepoint is released on success, and `set_config()` restores `lock_timeout`. Reason: the rollback of round 3 ended the index locks of the reads before `COPY`.
- 2026-12-17, round 5: a check of the listed names against their oids after the table lock. Reason: `LOCK TABLE` and the reads use names, and a rename between two tries changes what a name means.
- 2026-12-17, round 5: the AC11 hand-off test ends the bound itself, after 200,000 paced units. Reason: a real timer can expire before the second paced turn on a slow runner.
- 2026-12-17, round 5: `test_fixed_cadence` checks that each query dispatch is in the same loop turn as the end of its wait. Reason: the deadline checks alone passed a sleep after each wait.
- 2026-12-18, round 6: `UndefinedTable` and `InvalidSchemaName` end as the busy refusal. Reason: a renamed or dropped listed table must not end as "failed (UndefinedTable)".
- 2026-12-18, round 6: the backstop test holds the writer with an event and watches the hand-off backend end. Reason: the order of `gather()` came from the test setup.
- 2026-12-18, round 7 (PM-156 A): name errors lead to the identity check, and a changed identity gives the busy refusal. Reason: a sequence under the old name raised `WrongObjectType`, which round 6 did not catch.
- 2026-12-18, round 7: both AC11 bound tests record the timeout of `asyncio.wait()` in `_bounded()` and expect 1.0 seconds. Reason: with `timeout=0` both tests passed.
- 2026-12-17: the AC11 test keeps its 1.5-second limit. Reason: the bound fires during paced work, so it is late by one turn of about 0.1 seconds.
- 2026-12-17: the fail-closed and closure limits of the live tests stay. Reason: a requirement states them, and their slack is at least 2 times the part that depends on the machine speed.
