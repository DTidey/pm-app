## Summary
- Packet 058 removes random CI failures that cost extra rounds in packets 055 and 056. David chose it on 2026-12-17.
- `fixture-scale` refused a loaded database as busy on GitHub CI on `main` `8c734e0` (run 49917601659). The cause is proven:
  - A probe over 80 load cycles found only `autovacuum worker` processes as other lock holders. They held `ShareUpdateExclusiveLock` on `activity`, `project`, `task` and other freshly loaded tables.
  - `EXCLUSIVE` conflicts with that mode, and `NOWAIT` tries do not interrupt autovacuum.
  - The new test `test_autovacuum_lock_refuses_as_not_empty` forces this case. With `load.py` of `main` it gets "busy", as in CI.
- The fix in `api/src/pm/operator/scale/load.py`:
  - The `NOWAIT` table lock is tried 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds.
  - Without the lock, committed rows give "not empty". An empty database gives "busy". These reads have a 200-millisecond lock timeout, so the command never waits for a lock.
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

## Spec
- Spec: `docs/specs/058-ci-reliability.md`
- Test plan: `docs/test-plans/058-ci-reliability.md`
- PR draft path: `.ai/pr-description/058-ci-reliability.md`
- Requirements covered:
  - FIX-02 and FIX-03: tested, not changed
  - DEC-29.4: kept
  - AC-27 rule 18, DEC-45.8 and RT-01: tested, not changed.

## Acceptance Criteria
- [x] AC1: A test proves the cause on PostgreSQL 17. An autovacuum worker holds `SHARE UPDATE EXCLUSIVE` on the freshly loaded `activity` table, by `pg_locks` and `pg_stat_activity`. A single `LOCK TABLE activity IN EXCLUSIVE MODE NOWAIT` then fails. The command refuses with "the database is not empty: public.activity, public.project", after 5 refused tries. The worker still holds its lock afterwards. With the `main` version of `load.py`, the same test gets the busy refusal.
- [x] AC2: The command tries the `NOWAIT` lock 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. A lock that another session releases inside this window does not refuse the load. Each try stays `NOWAIT`, so the command never waits for a lock in name order.
- [x] AC3: When the lock stays unavailable, committed rows give the "not empty" refusal with the table names. An empty database gives the "busy" refusal. Each read without the lock waits at most 200 milliseconds for a lock. An `ACCESS EXCLUSIVE` holder therefore gives "busy" while it still holds its lock. The refusal messages do not change. `test_command_refuses_busy_database` passes unchanged.
- [x] AC4: `test_command_refuses_non_empty` gives the same result with and without autovacuum. It passes 30 separate runs in a row.
- [x] AC5: The AC11 test counts the work units of every `Pacer` step in each loop turn of a ticker task. Each turn holds at most two budgets of 20,000 units and one step. The test proves that the bound ended the examination.
- [x] AC6: Spec 056 states the measured time of one part, 0.21 to 0.29 seconds on pvectaidev, and that it depends on the machine speed.
- [x] AC7: The test plan lists each wall-clock check in `api/tests` and `web/src` with its margin. Each check under 2 times changes to counts, loop-clock order, fake timers or a limit far above the typical time.
- [x] AC8: A named mutation makes each changed check fail. Each changed test passes 20 separate runs. Each changed test passes 10 separate runs pinned to CPU 0 next to a busy loop on CPU 0.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `load.py` writes only after it holds the `EXCLUSIVE` lock on every checked table. Without the lock it always refuses.
  - The retry holds the `disclosure_revision` row lock for at most about 1.5 seconds longer. The command waits for no lock, so no new deadlock is possible.
  - The table names still come from the catalogue through `psycopg.sql.Identifier`.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results:
  - `make lint`: ruff, ruff format (655 files), mypy (361 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3830 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - Repeat runs, each in a new process:
    - The 6 scale load tests (4 new, `test_command_refuses_busy_database`, `test_command_refuses_non_empty`): 30 of 30 without load, 10 of 10 under contention.
    - The AC11, cadence and backstop tests: 20 of 20 without load, 10 of 10 under contention.
    - The two web tests: 20 of 20 without load, 10 of 10 under contention.
    - The 11 live test files that the survey flagged: 5 of 5 under contention.
  - Contention: the test process runs pinned to CPU 0, next to a busy loop on CPU 0. The script stops the loop by its own PID.
  - AC11 margins, measured in an uncommitted copy with one print:
    - Without load: the first paced unit at 0.24 to 0.42 s, the bound end at 1.06 to 1.19 s. A turn held at most 20,000 units.
    - Under contention: the first paced unit at 0.48 to 0.51 s, the bound end at 1.12 to 1.16 s. A turn held at most 20,000 units.
  - Mutations, not committed. Each one fails its test:
    - `load.py` of `main`: the autovacuum test gets "busy".
    - No read lock timeout: the `ACCESS EXCLUSIVE` test waits 60 s.
    - `YIELD_UNITS` at 10 to the power 9: 8,010,002 units in one turn.
    - The next reconciliation deadline set after the query: the deadline order fails.
    - A task debounce window that restarts on each frame: 2 task reads at 300 ms.
  - `.github/scripts/validate_pr.py` passes on this draft.

## Questions for David
- The unpaced loops of `_Decision.examine()` held the event loop for 0.32 seconds with 50,000 subscriptions on pvectaidev. A slower runner can stretch this past 0.5 seconds. AC11 no longer checks it. Do you want a Follow-up in packet 059, which owns `api/src/pm/live/`?

## Open risks
- The AC11 test needs the paced work to start before the 1-second bound. Under contention it started at 0.51 s at the latest, a margin of about 2 times. A slower runner fails the test at its unit count. It does not pass with an empty check.
- The AC10 test keeps its 1.5-second limit, with a margin of 3 to 8 times on the late part. This packet does not change the AC10 test.
- The live fail-closed and closure limits stay. Their slack is 1 second or more against a variable part of milliseconds.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
