## Summary
- Packet 058 removes random CI failures that cost extra rounds in packets 055 and 056. David chose it on 2026-12-17.
- `fixture-scale` refused a loaded database as busy on GitHub CI on `main` `8c734e0` (run 49917601659). The cause is proven:
  - A probe over 80 load cycles found only `autovacuum worker` processes as other lock holders. They held `ShareUpdateExclusiveLock` on `activity`, `project`, `task` and other freshly loaded tables.
  - `EXCLUSIVE` conflicts with that mode, and `NOWAIT` tries do not interrupt autovacuum.
  - The new test `test_autovacuum_lock_refuses_as_not_empty` forces this case. With `load.py` of `main` it gets "busy", as in CI.
- The fix in `api/src/pm/operator/scale/load.py`:
  - The `NOWAIT` table lock is tried 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds.
  - Without the lock, committed rows give "not empty". An empty database gives "busy".
  - Round 2: these reads first take `ROW EXCLUSIVE` on the checked tables with `NOWAIT`. A refused read lock gives "busy". So the command never waits for a table lock.
  - The command loads only after it holds the lock. The guarantee of packet 046 and the refusal messages stay.
- The AC11 test of packet 056 counts the `Pacer` units of each loop turn, not the longest loop gap. It proves that the bound ended the examination: one pending hand-off after paced work, no unit after it, and a cancelled task.
- A stack sampler put the longest AC11 gap (0.32 seconds) in unpaced code: `permitted_many()` and `topic_check()` over all 50,000 subscriptions in `api/src/pm/live/access.py`. Packet 059 owns that code. Refer to "Questions for David".
- Spec 056: AC11, one decision-log line and the 0.13-second line (now the measured 0.21 to 0.29 seconds). Spec 046: two notes on the refusal rule.
- A survey of the wall-clock checks in `api/tests` and `web/src` found four more under 2 times. Each now checks counts, loop-clock order, fake timers or a limit far above its time:
  - `test_fixed_cadence`
  - `test_stall_past_backstop_then_sign_out`
  - the task debounce test in `TaskLive.test.tsx`
  - the retry test in `AppLive.test.tsx`.
- The test plan lists every checked threshold with its margin.
- Round 2 (Codex review of `375d74b`):
  - Finding 1: the fallback reads no longer wait with a 200 ms `lock_timeout`. They take a `NOWAIT` read lock first. Codex proposed `ACCESS SHARE`. A `REINDEX` holder test showed that the planner then waits for the index lock (about 53 s), so the mode is `ROW EXCLUSIVE`.
  - Finding 2: the AC11 test proves that the cancel arrived inside a `Pacer` step, and that paced units ran in at least 2 turns.
  - Finding 3: the AC11 test pins the 20,000-unit budget of spec 056.
  - Finding 4: the backstop test reads `idle_in_transaction_session_timeout` (2 s) inside the hand-off transaction, and checks the order of the sign-out and the resume.
  - Finding 5: the survey lists the 5-, 10- and 20-second limits of the two long-outage retry tests. They have 4 times or more of margin, so they do not change.
  - Finding 6: the `AppLive` change only raises the test time limit. The test plan names the mutation (a slower retry) and the unchanged assertion that rejects it.
  - Finding 7: the AC1 test runs on `load.py` of `main` with no other change.
  - Generalising check: the test plan lists each removed or replaced wall-clock check, its regression, one mutation and the assertion that rejects it.

## Spec
- Spec: `docs/specs/058-ci-reliability.md`
- Test plan: `docs/test-plans/058-ci-reliability.md`
- PR draft path: `.ai/pr-description/058-ci-reliability.md`
- Requirements covered:
  - FIX-02 and FIX-03: tested, not changed
  - DEC-29.4: kept
  - AC-27 rule 18, DEC-45.8 and RT-01: tested, not changed.

## Acceptance Criteria
- [x] AC1: A test proves the cause on PostgreSQL 17. An autovacuum worker holds `SHARE UPDATE EXCLUSIVE` on the freshly loaded `activity` table, by `pg_locks` and `pg_stat_activity`. A single `LOCK TABLE activity IN EXCLUSIVE MODE NOWAIT` then fails. The command refuses with "the database is not empty: public.activity, public.project", after 5 refused tries. The worker still holds its lock afterwards. With the `main` version of `load.py`, the same test gets the busy refusal. Round 2: the test runs on `load.py` of `main` with no other change.
- [x] AC2: The command tries the `NOWAIT` lock 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. A lock that another session releases inside this window does not refuse the load. Each try stays `NOWAIT`, so the command never waits for a lock in name order.
- [x] AC3: When the lock stays unavailable, committed rows give the "not empty" refusal with the table names. An empty database gives the "busy" refusal. The refusal messages do not change. `test_command_refuses_busy_database` passes unchanged. Round 2:
  - The reads without the `EXCLUSIVE` lock first take `ROW EXCLUSIVE` on the checked tables with `NOWAIT`. When that read lock is not available, the command gives the busy refusal.
  - With another session that holds `ACCESS EXCLUSIVE` on a checked table, the command refuses as busy. No backend of the database waits for a lock during the run, by `pg_locks`.
  - The same holds for a `REINDEX` in an open transaction. It holds `SHARE` on the table and `ACCESS EXCLUSIVE` on its indexes.
- [x] AC4: `test_command_refuses_non_empty` gives the same result with and without autovacuum. It passes 30 separate runs in a row.
- [x] AC5: The AC11 test counts the work units of every `Pacer` step in each loop turn of a ticker task. Each turn holds at most two budgets of 20,000 units and one step. The test proves that the bound ended the examination:
  - `_bounded()` hands the pending examination to the cleanup exactly once.
  - The paced work started before the hand-off, and no unit runs after it.
  - The cancel ends the handed task.
  - The 1.5-second check of AC11 stays. AC11 and the decision log of spec 056 record the change.
  - Round 2 (Codex finding 2): the handed task was suspended inside a `Pacer` step at the hand-off, and its cancel arrived there. Paced units ran in at least 2 loop turns before the hand-off.
  - Round 2 (Codex finding 3): the test pins the budget of spec 056 AC11 (20,000 units). It does not take the limit from `pm.live`.
- [x] AC6: Spec 056 states the measured time of one part, 0.21 to 0.29 seconds on pvectaidev, and that it depends on the machine speed.
- [x] AC7: The test plan lists each wall-clock check in `api/tests` and `web/src` with its margin. `api/tests/measure/` is out of scope. Each check under 2 times changes to counts, loop-clock order, fake timers or a limit far above the typical time:
  - `test_fixed_cadence`
  - `test_stall_past_backstop_then_sign_out`
  - "the debounce window starts at the first frame and does not restart"
  - "after a close before the first valid frame, no socket opens until /me answers".
  - Round 2 (Codex finding 4): `test_stall_past_backstop_then_sign_out` reads the backstop of the hand-off transaction (`idle_in_transaction_session_timeout`, 2 seconds). It checks the order "backstop", "signed out", "resumed".
  - Round 2 (Codex finding 5): the survey also lists the 5-, 10- and 20-second limits of the two long-outage retry tests in `BoardLive.test.tsx` and `TaskLive.test.tsx`.
- [x] AC8: A named mutation makes each changed check fail. Each changed test passes 20 separate runs. Each changed test passes 10 separate runs pinned to CPU 0 next to a busy loop on CPU 0. Round 2: for each removed or replaced wall-clock check, the test plan names the regression that it caught and one mutation of that regression. The new test rejects each mutation. The `AppLive` change only raises the test time limit. Its unchanged 3-second `waitFor` rejects a slower retry.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `load.py` writes only after it holds the `EXCLUSIVE` lock on every checked table. Without the lock it always refuses.
  - The retry holds the `disclosure_revision` row lock for at most about 1.5 seconds longer. After that row lock, the command takes every table lock with `NOWAIT`, so no new deadlock is possible.
  - Round 2: the `ROW EXCLUSIVE` read lock is taken only in a transaction that always refuses and rolls back.
  - The table names still come from the catalogue through `psycopg.sql.Identifier`.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results (round 2):
  - `make lint`: ruff, ruff format (655 files), mypy (361 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3831 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - Repeat runs, each in a new process. Contention: the test process runs pinned to CPU 0, next to a busy loop on CPU 0. The script stops the loop by its own PID.
    - The 7 scale load tests (5 new, `test_command_refuses_busy_database`, `test_command_refuses_non_empty`): 30 of 30 without load, 10 of 10 under contention.
    - The AC11, cadence and backstop tests: 20 of 20 without load, 10 of 10 under contention.
    - The 4 web tests (debounce, `AppLive` retry and the two long-outage retry tests): 20 of 20 without load, 10 of 10 under contention.
  - AC11 margins, measured in an uncommitted copy with one print, in its own process:
    - Without load: the first paced unit at 0.23 to 0.26 s and the bound end at 1.06 to 1.08 s. Paced units ran in 30 to 34 turns, at most 20,000 in a turn.
    - Under contention: the first paced unit at 0.49 to 0.51 s and the bound end at 1.11 to 1.17 s. Paced units ran in 13 to 14 turns, at most 20,000 in a turn.
  - Web margins: the long-outage retry tests took 4.1 to 4.4 s without load and 4.1 to 4.7 s under contention, against 20 s. The `AppLive` retry test took 2.6 to 2.7 s, against 20 s.
  - Round 1 (for reference): the same sets passed, and the 11 live test files that the survey flagged passed 5 of 5 under contention.
  - Mutations, not committed. The test plan lists each one with the assertion that rejects it:
    - `load.py` of `main`: the AC1 test gets "busy".
    - Round 1 reads with `lock_timeout` 200 ms: both holder tests find a waiting backend.
    - The read lock in `ACCESS SHARE` mode: the `REINDEX` test finds a waiting backend for about 53 s.
    - `YIELD_UNITS` at 10 to the power 9 or at 40,000: the AC11 test fails.
    - Paced work, then a 5 s stall: the AC11 test fails at the hand-off record. The round 1 test passed it.
    - A drifting or slower reconciliation cadence: the deadline order fails. A closure one run late: `closed_in_run` is `[4]`.
    - A 4 s backstop: the trace starts with "backstop 4s". The round 1 test passed it.
    - A debounce window that restarts, or a 400 ms window: 2 task reads at 300 ms.
    - A 4 s minimum retry: the `AppLive` test fails at its unchanged 3 s `waitFor`.
  - `.github/scripts/validate_pr.py` passes on this draft.

## Questions for David
- The unpaced loops of `_Decision.examine()` held the event loop for 0.32 seconds with 50,000 subscriptions on pvectaidev. A slower runner can stretch this past 0.5 seconds. AC11 no longer checks it. Do you want a Follow-up in packet 059, which owns `api/src/pm/live/`?

## Open risks
- The AC11 test needs the paced work to start before the 1-second bound. Under contention it started at 0.51 s at the latest, a margin of about 2 times. A slower runner fails the test at its unit count. It does not pass with an empty check.
- The AC10 test keeps its 1.5-second limit, with a margin of 3 to 8 times on the late part. This packet does not change the AC10 test.
- The live fail-closed and closure limits stay. Their slack is 1 second or more against a variable part of milliseconds.
- `REINDEX CONCURRENTLY` and `CREATE INDEX CONCURRENTLY` hold `SHARE UPDATE EXCLUSIVE`, which the `ROW EXCLUSIVE` read lock allows. The tests do not cover an index lock that they hold during a read without the `EXCLUSIVE` lock.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
