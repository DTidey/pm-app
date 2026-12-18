# Packet 056, round 3

## Why a binary search and an index key
- The changes come in position order, and each position is unique. So the index of the first change after an inbox position gives exactly the old list of positions.
- A binary search costs about 12 steps for 4,000 changes. The old scan cost 4,000 steps for each inbox.

## Why a shared work budget
- A yield after each item adds one loop turn for each of 50,000 inboxes. A budget of 20,000 units yields every few milliseconds instead.
- Each loop counts its real work: one unit for each inbox or row, and one for each change, team or row that a case copies.

## Generalising check: loops whose cost grows with two sizes
| Place | Cost | Result |
|---|---|---|
| `access.py`, `_Decision._refetches` | inboxes times changes | Binary search and index key. Paced |
| `access.py`, `_Decision._frame_rows` | closures times drain rows | Paced for each row and each sort |
| `access.py`, `_Decision.examine` | subscriptions | Linear. No yield needed |
| `affected.py`, `_notified` | users times notifications | Paced for each row |
| `affected.py`, `_starts` | cases times teams and changes | Paced for each membership row and each case |
| `affected.py`, `inboxes_affected` | cases times changes and notifications | Paced for each case, with the undo and the compare |
| `set_checks.py`, `readable_tasks` and `_readable_boards` | rows of every branch | Paced for each row |
| `set_checks.py`, `batched` | branches times team IDs | Yields before each part, which holds at most 30,000 parameters |
| `set_checks.py`, `permitted_many` and `_readable_old_scopes` | pairs | Linear. No yield needed |
| `access.py`, `_apply` | closures and drain rows | Synchronous on purpose (rule R1). The per-user path had the same step |

## Why the one large branch stays
- An actor in many thousands of teams makes one branch over the parameter limit. The per-user path and `permitted()` send the same statement.
- Array parameters fix it, but they change the shared selectors of every REST read. A separate packet must review their query plans.

# Packet 056, round 4

## Why an index, not a copy
- The cases of one examination all read the same change list, from their own first change. An index gives each case its changes without a copy.
- The undo loop then runs over the shared list, newest first, and yields inside through the Pacer.

## Why the undo test counts and does not time
- A sleep of 10 microseconds in the undo took much longer on the loaded host. A time limit then failed for the wrong reason.
- The test now counts the undo steps that another task sees part done. A loop that yields only before the case shows none.

## Why the pacing is best-effort
- A yield shortens each wait of the event loop. It cannot give a fixed wait time, because one step can still be slow.
- The controls stay the check before send and the fail-closed timer. Streamed bulk reads are a Follow-up (Codex R3 finding 1).

# Packet 056, CI timing fix (PM-143)

## Why the closure test counts loop turns
- CI on `0fe4e85` failed `test_bound_fires_on_time_during_a_large_closure_set`. One loop gap was 0.512 seconds against a 0.5-second limit.
- Locally the longest gap is 0.21 to 0.29 seconds. The build, the bind count and the compile of one part of 250 branches all hold the loop. So the margin was under 2 times, and a slow shared runner can pass it.
- A ticker task now counts its loop turns. The test records the turn of each branch build. One turn builds at most 251 branches, that is one part and the branch that closes it. The machine speed does not change this count.
- With every branch built in a list first, the test fails. All 20,000 branches are then built in one turn.

## Why the 1.5-second limits stay
- AC10 and AC11 of spec 056 state "within 1.5 seconds". The test checks these words, so the limit stays.
- The bound fires at most one blocked stretch late. Locally the run takes 1.06 to 1.17 seconds, also under contention. The margin past the bound is about 3 to 8 times.

## Thresholds checked
| Test | Check | Typical | Limit | Change |
|---|---|---|---|---|
| `test_bound_fires_on_time_during_a_large_closure_set` | longest loop gap | 0.21 to 0.29 s | 0.5 s | Replaced by a turn count |
| `test_bound_fires_on_time_during_a_large_closure_set` | elapsed | 1.06 to 1.17 s | 1.5 s | None. AC10 states it |
| `test_bound_fires_on_time_with_many_inboxes_and_changes` | longest loop gap | 0.22 to 0.24 s, 0.42 to 0.44 s under contention | 0.5 s | None. The margin is 2.1 times without load. AC11 states the limit |
| `test_bound_fires_on_time_with_many_inboxes_and_changes` | elapsed | 1.05 to 1.13 s | 1.5 s | None. AC11 states it |
| `test_one_inbox_case_yields_inside_its_undo` | none. It counts undo steps | not applicable | not applicable | None |
| `test_union_rows_yields_between_parts` | none. It counts ticks | not applicable | not applicable | None |

## Stability runs
- 20 runs of both bound tests: 20 passed. The closure test built at most 251 branches in one turn. Its longest gap was 0.24 seconds.
- 10 runs with the tests and a busy loop on CPU 0 (`taskset -c 0`): 10 passed. The closure test built at most 251 branches in one turn.
- Under contention the longest gap of the many-inboxes test was 0.44 seconds. Its inbox work uses the CPU, so a slow runner stretches it. AC11 states "never waits 0.5 seconds", so this change keeps the check. A change needs a spec update. This is a question for David.

# Packet 056, CI timing fix round 2 (PM-145)

## Why the test checks the hand-off to the cleanup
- Codex finding: `result is None` and the branch count also pass when the first drain query fails. `_bounded()` then returns None too.
- `_bounded()` gives a task to `Cleanup.adopt()` only when the bound expired and the task is still pending. A failed query ends the task first, so no hand-off occurs.
- The test records each hand-off: the task, whether it was pending, and the branches built at that moment. It expects one pending task, no build after it, and a cancelled end. No wall-clock limit is added.
- A scratch run with the first drain query failing after 251 builds failed only at this check.
- Repeat runs: 20 of 20 passed. With the tests and a busy loop on CPU 0, 10 of 10 passed.

# Packet 058, CI reliability

## How the lock holder was found
- A temporary probe test (not committed) ran 80 load cycles. Each cycle loaded the scale fixture at divisor 10, ran the second load and truncated the tables.
- A second connection read `pg_locks` with `pg_stat_activity` every 5 milliseconds. It recorded every lock on a `public` table held by a process that is not a client backend.
- Only `autovacuum worker` processes appeared:
  - `ShareUpdateExclusiveLock` on `activity`, `project`, `task`, `task_assignment`, `team_membership`, `outbox` and `disclosure_revision`.
  - `AccessExclusiveLock` on `task_assignment` once. Vacuum takes it to truncate empty pages at the end of a table.
- The 80 cycles had no busy refusal. With `autovacuum_naptime` at 1 minute, the race is rare. This matches one CI failure in many runs.
- The committed test makes the race certain. It sets `autovacuum_naptime` to 1 second for one test, and a cost limit of 1 on `activity` keeps the vacuum running for seconds. With `load.py` of `main` the test gets "busy". This is the CI failure.

## Why a retry and a refusal by rows
- A retry alone fails when one vacuum lasts longer than the retry window. A wraparound vacuum is never interrupted (PostgreSQL 17, "The Autovacuum Daemon").
- A refusal by rows alone still refuses an empty database as busy during a short autovacuum.
- Both together give the correct message in each case. The load runs only with the lock, so the guarantee of packet 046 stays.
- Each try is `NOWAIT` in a savepoint. A plain wait in name order can deadlock with a sign-in, as packet 046 round 3 found.
- The reads without the lock run in a savepoint with `lock_timeout` 200 milliseconds. An `ACCESS EXCLUSIVE` holder blocks reads too. The mutation without this timeout waited 60 seconds, the full time of the test holder.

## Why the non-empty test keeps autovacuum on
- The command now gives "not empty" with and without the lock. So autovacuum cannot change the result of the test.
- A test with autovacuum off does not check the case that failed in CI. The forced-autovacuum test checks it on purpose.

## Where the AC11 loop gap came from
- A stack sampler thread read the stack of the event loop thread during each gap over 50 milliseconds.
- The longest gap (0.32 seconds) was in a turn with no `Pacer` unit. Its samples were in `permitted_many()` and `topic_check()`, from `_Decision.examine()` in `api/src/pm/live/access.py`. These loops run once for each of the 50,000 subscriptions and have no pacing.
- So the gap check measured unpaced code and the machine speed. The new check counts the units of the paced inbox work, which AC11 is about.
- Packet 059 owns `api/src/pm/live/`. Spec 058 asks David whether the unpaced loops need a Follow-up.

## Why the AC11 bound is two budgets
- `_starts()` and `inboxes_affected()` each have their own `Pacer`. The first can end with up to 19,999 units, and the second starts with no await between.
- So one turn can hold two budgets and one step. The runs found at most 20,000 units in a turn. The mutation without pacing found 8,010,002.

## The other wall-clock checks
- The test plan defines the margin: the slack past the fixed timers, divided by the part that depends on the machine speed.
- Four checks were under 2 times. Each now checks counts, loop-clock order, fake timers or a limit far above its time:
  - `test_fixed_cadence`: slack 0.15 and 0.3 seconds. The test now records each deadline of `asyncio.timeout_at()` in the registry module and the run of each close request.
  - `test_stall_past_backstop_then_sign_out`: slack under 0.5 seconds. `gather()` already ends the stall after the sign-out, so the time check proved nothing more.
  - The task debounce test: slack 100 milliseconds. It now uses fake timers, as the board debounce test does.
  - The `AppLive` retry test: about 3 seconds of real waits against the 5-second default. It now has 20 seconds, as other live tests with real waits have.
- The fail-closed and closure limits of 4 and 5 seconds have at least 1 second of slack. Their variable part is a close frame of a few milliseconds. They stay.

## Repeat runs
- Each set ran in a new `pytest` or Vitest process for each run. The contention runs pinned the process to CPU 0, next to a busy loop on CPU 0.
- Without load: the 6 scale load tests passed 30 of 30. The AC11, cadence and backstop tests passed 20 of 20. The two web tests passed 20 of 20.
- Under contention: each set passed 10 of 10. The 11 flagged live test files passed 5 of 5 under contention before and after the change.
- AC11, measured in a copy of the test with one print (not committed):
  - Without load: the first paced unit at 0.24 to 0.42 s and the bound end at 1.06 to 1.19 s. A turn held at most 20,000 units.
  - Under contention: the first paced unit at 0.48 to 0.51 s and the bound end at 1.12 to 1.16 s. A turn held at most 20,000 units.
- A first measuring run put the copy in the same session as the real test. The copy then failed every time: the outbox sequence had moved past the deleted changes, so every inbox had the same first change. The real test passed in each of those runs. The copy then ran in its own process.

# Packet 058, round 2 (Codex review of 375d74b)

## Why the fallback reads take ROW EXCLUSIVE with NOWAIT
- Round 1 read with `lock_timeout` 200 ms. That read waits for a table lock while the transaction holds the `disclosure_revision` row.
- A session that holds `ACCESS EXCLUSIVE` on a checked table and then waits for that row closes a cycle. Its deadlock check starts at its own wait, so it can find the cycle first and get the error.
- Codex proposed `ACCESS SHARE NOWAIT`. A test with `REINDEX TABLE activity` in an open transaction showed a gap. The `ACCESS SHARE` table lock succeeds, and the planner of the read then waits for the index lock. The sampler counted 5,291 waiting samples, about 53 seconds.
- `ROW EXCLUSIVE` conflicts with `SHARE` and stronger modes, so the `REINDEX` refuses it at once. It allows `SHARE UPDATE EXCLUSIVE` (autovacuum) and `ROW EXCLUSIVE` (plain writers). The autovacuum test still gets "not empty".
- Not covered: `REINDEX CONCURRENTLY` and `CREATE INDEX CONCURRENTLY` hold `SHARE UPDATE EXCLUSIVE`. Spec 058 lists this under "Open risks".

## Why the AC11 test checks the suspended step
- `done > 0` and one pending hand-off also pass when paced work ends and a later query stalls. A scratch mutation did exactly this: 3 paced turns, then 5 seconds of waiting. The round 1 test passed it.
- The wrapper of `Pacer.step` sets a flag while the real step is suspended and counts a `CancelledError` raised inside it. The hand-off records the flag. The mutation now fails at the hand-off record.

## Why the backstop test reads the setting
- `gather()` keeps the stall open until the sign-out ends. So a 4-second backstop still gives the order "signed out", then "resumed". The round 1 test passed that mutation.
- The test now reads `idle_in_transaction_session_timeout` inside the hand-off transaction, right after the session step. The trace must start with "backstop 2s".

## The old-code run of AC1
- In round 1, `load.py` of `main` needed a stub `_try_lock` for the `tries` fixture. Round 2 makes the fixture record nothing without `_try_lock`. The test then runs on `load.py` of `main` with no other change and fails with the busy refusal.

## Round 2 runs
- The 7 scale load tests passed 30 of 30 without load and 10 of 10 under contention.
- The AC11, cadence and backstop tests passed 20 of 20 without load and 10 of 10 under contention.
- The 4 web tests passed 20 of 20 without load and 10 of 10 under contention.
- AC11 under contention: the first paced unit at 0.49 to 0.51 s, paced units in 13 to 14 turns.

# Packet 058, round 3 (Codex review of 5fd9d9b)

## Why the fallback cannot avoid every lock wait
- The planner of a read takes `ACCESS SHARE` on every index of the table. `LOCK TABLE` on an index fails with "cannot lock relation". So option (a) of the review is not possible.
- A probe showed that `ALTER INDEX ... SET TABLESPACE` holds `ACCESS EXCLUSIVE` on the index only, with no lock on the table. Such a holder also passed the `EXCLUSIVE` table lock of the normal path.
- The fix combines options (b) and (c):
  - A `pg_locks` check before the reads refuses as busy when another session holds `ACCESS EXCLUSIVE` on a checked table, a partition or an index.
  - The reads run with a `lock_timeout` of 100 ms, for a lock that arrives after the check.
  - Without the table lock, a rollback to a savepoint ends the revision row lock before the reads.
- No deadlock: a holder that the check did not see takes its lock after the check. Its wait for the command starts later too, and the command ends within about 100 ms. The default `deadlock_timeout` is 1 s.
- The first draft used `pg_partition_tree()`. It returns no row for a plain table, so the check found nothing. The tests showed it, and the query now walks `pg_inherits`.

## Why the inbox scan has its own test
- The integration test counts only `Pacer.step` calls. Without the step call in the inbox scan of `_refetches()`, the scan was invisible, and the test still passed.
- The new test counts the `bisect_right` calls of the scan, one for each inbox. It needs no database and no timer.

## Why the positions come from RETURNING
- The test took the inbox positions from `max(pos)`. The changes use `nextval()`, so a sequence gap shifts every change. A gap of 4,000 merges all inboxes into one change case.
- The test now starts each inbox just before a position that PostgreSQL returned, and checks 4,000 distinct first changes.

## Round 3 runs
- The 12 changed scale load tests passed 30 of 30 without load and 10 of 10 under contention.
- The AC11 integration test, the inbox scan test, the cadence test and the backstop test passed 20 of 20 and 10 of 10.
- AC11 under contention: the first paced unit at 0.47 to 0.50 s, and the bound end at 1.12 to 1.17 s.

# Packet 058, round 4 (Codex review of 2a59634)

## Why the list of checked tables moves back after the revision lock
- Round 3 moved the list before the revision row lock, so that no catalogue read ran under that lock.
- A holder of the revision row can create and fill a table and commit while the load waits. The list of round 3 did not contain that table, so the load neither locked nor checked it.
- A second read after the lock gives the same list as a read only after the lock. So the first read has no use, and the list now comes after the lock only.
- The catalogue read under the revision row lock can wait only behind `ACCESS EXCLUSIVE` on a catalogue. Spec 058 lists it under "Open risks".

## Why the change scan has its own test
- The 1.5-second integration test starts its bound before the database setup and the unpaced subscription checks. On a slow runner the bound can end the examination during the inbox scan.
- The new test runs `_starts()` with a connection that never yields. A `dict` subclass counts each `get()` on a change. No database and no timer.

## Why the cadence test reads the loop clock
- The order check ("the deadline minus 1 s is before the query start") also passed a 0.5-second cadence.
- `run_reconciliation()` is the only code of the registry module that reads the loop clock. The test wraps the loop that it gets and records each reading. Each later deadline must be its reading plus 1 s, to within 1 microsecond.

## Lower bounds
- A second search found 14 lower-bound or "early by at least" checks. None is under 2 times. The test plan lists each one with its measured margin.

## Why the lock sampler counts client backends only
- The first round 4 repeat runs failed the fallback index holder test in 3 of 30 runs, with 37 to 113 waiting samples.
- 12 probe runs with the default naptime found no waiter. 4 probe runs with a 1-second naptime found an `autovacuum worker` each time. It asked for `AccessShareLock` on `ix_activity_task`, the index that the holder locks.
- On the path without the table lock, the load holds no lock on `activity`, so autovacuum can start there. The load did not wait.
- The sampler now counts waiting client backends only. Without the lock check, all five holder tests still fail.

## Round 4 runs
- The 13 changed scale load tests passed 30 of 30 without load and 10 of 10 under contention, after the sampler fix.
- The change scan, inbox scan, AC11 integration and cadence tests passed 20 of 20 and 10 of 10.

# Packet 058, round 5 (Codex review of f4e2ffb)

## Why the read savepoint is released on success
- Round 3 rolled the read savepoint back in all cases, to end its `lock_timeout`. The rollback also ended the `ACCESS SHARE` locks of the reads on the indexes.
- Packet 046 kept those locks until the commit. Without them, another session can lock an index between the check and `COPY`, and `COPY` waits under the revision row lock.
- On success the savepoint is now released, and `set_config('lock_timeout', previous, true)` restores the earlier value. Only the busy path rolls back.

## Why the names are checked against their oids
- `LOCK TABLE` and the reads use names. Between two tries another session can rename a listed table with rows and create an empty table under its name.
- After the table lock, a join of the listed schemas, names and oids on `pg_class` must find every listed table. Otherwise the command refuses as busy. The table lock then keeps the names stable until the commit.

## Why the AC11 hand-off test controls its deadline
- The real 1-second timer can expire before the second paced turn or during a database await on a slow runner. A correct run then failed the phase checks.
- The hand-off test replaces `asyncio.wait` in the access module. The wait ends after 200,000 real paced units, deep in the change scan of about 8 million units. So the next yield is a `Pacer` step.
- The integration test keeps only the fail-closed result and the 1.5-second limit.

## Why the cadence test records the dispatch
- A query start comes after the database connect of `_valid()`. So a turn count up to the query start cannot tell a connect from a sleep. The first probe showed 1,397 turns.
- `reconcile()` dispatches the query with `asyncio.create_task()` before any await. The test records that call through the `asyncio` proxy. A correct run dispatches in the same loop turn as the end of the wait. Even `asyncio.sleep(0)` moves it to the next turn.

## Round 5 runs
- The 15 changed scale load tests passed 30 of 30 without load and 10 of 10 under contention.
- The two AC11 bound tests, the two scan tests and the cadence test passed 20 of 20 and 10 of 10.
