## Summary
- Packet 058 removes random CI failures that cost extra rounds in packets 055 and 056. David chose it on 2026-12-17.
- `fixture-scale` refused a loaded database as busy on GitHub CI on `main` `8c734e0` (run 49917601659).
  - The CI log does not name the lock holder. The most likely holder is autovacuum or autoanalyze.
  - `test_autovacuum_lock_refuses_as_not_empty` reproduces that case by force. Nobody observed it in the CI run.
  - A probe over 80 load cycles saw only autovacuum workers among the backends that are not client backends. It saw no busy refusal.
- The fix in `api/src/pm/operator/scale/load.py`:
  - The `NOWAIT` table lock is tried 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds.
  - Without the table lock, a rollback to a savepoint ends the revision row lock before any read.
  - A `pg_locks` check refuses as busy when another session holds `ACCESS EXCLUSIVE` on a checked table, a partition or an index.
  - The reads run with a 100 ms `lock_timeout`, for a lock that arrives after the check.
  - Committed rows give "not empty". An empty database without the table lock gives "busy". The messages do not change.
  - The command loads only with both locks, as in packet 046.
- The AC11 tests of packet 056 count work, not loop gaps:
  - The integration test counts `Pacer` units in each loop turn and proves that the bound fired inside a `Pacer` step.
  - A deterministic test counts the inbox scan without `Pacer.step`.
- A stack sampler put the longest AC11 gap (0.32 seconds) in unpaced code of `api/src/pm/live/access.py`. Refer to "Questions for David".
- Spec 056: AC11, one decision-log line and the 0.13-second line. Spec 046: notes on the refusal rule.
- The survey of wall-clock checks found four more under 2 times: `test_fixed_cadence`, `test_stall_past_backstop_then_sign_out`, the task debounce test and the `AppLive` retry test.
- Round 2 (Codex review of `375d74b`) changed these points:
  - no lock timeout under the revision row lock
  - the step of the hand-off and the pinned budget of AC11
  - the backstop value, the survey and the old-code run.
- Round 3 (Codex review of `5fd9d9b`):
  - Finding 1: the planner of a read locks every index, and `LOCK TABLE` cannot lock an index. `ALTER INDEX ... SET TABLESPACE` locks the index only. The fix combines options (b) and (c) of the review. Spec 058 explains why option (a) is not possible.
  - Finding 2: `test_inbox_scan_yields_every_budget` counts the inbox scan through `bisect_right`. Without the step call in the scan it fails, and the integration test still passes.
  - Finding 3: the integration test takes the change positions from `RETURNING pos` and checks 4,000 distinct first changes.
  - Finding 4: the survey adds the `AppLive` 3 s wait, the `BoardOrder` 20 s limit and the 500 ms bound of `api/tests/test_measure_live_tool.py:197`. It names the overrun of the bound apart from the duration of one part.
  - Finding 5: the not-empty tests check the whole message.
  - Findings 6 and 7: the historical claim is qualified, long sentences are split, and the perfect tense is gone.

## Spec
- Spec: `docs/specs/058-ci-reliability.md`
- Test plan: `docs/test-plans/058-ci-reliability.md`
- PR draft path: `.ai/pr-description/058-ci-reliability.md`
- Requirements covered:
  - FIX-02 and FIX-03: tested, not changed
  - DEC-29.4: kept
  - AC-27 rule 18, DEC-45.8 and RT-01: tested, not changed.

## Acceptance Criteria
- [x] AC1: A test proves the forced case on PostgreSQL 17.
  - An autovacuum worker holds `SHARE UPDATE EXCLUSIVE` on the freshly loaded `activity` table, by `pg_locks` and `pg_stat_activity`.
  - A single `LOCK TABLE activity IN EXCLUSIVE MODE NOWAIT` then fails.
  - The command refuses with the whole "not empty" message after 5 refused tries. The worker still holds its lock afterwards.
  - With the `main` version of `load.py`, and no other change, the same test gets the busy refusal.
- [x] AC2: The command tries the `NOWAIT` lock 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. A lock that another session releases inside this window does not refuse the load.
- [x] AC3: The refusal without the table lock.
  - Committed rows give the "not empty" refusal with every table name. An empty database gives the "busy" refusal.
  - The refusal messages do not change. `test_command_refuses_busy_database` passes unchanged.
  - Round 3: the reads without the table lock run after the end of the revision row lock.
- [x] AC4: `test_command_refuses_non_empty` gives the same result with and without autovacuum. It passes 30 separate runs in a row.
- [x] AC5: The AC11 tests.
  - The integration test counts the units of every `Pacer` step in each loop turn of a ticker task. A turn holds at most two budgets of 20,000 units and one step.
  - It proves that the bound ended the examination. `_bounded()` hands the pending examination to the cleanup exactly once.
  - At the hand-off, the task is suspended inside a `Pacer` step, and the cancel arrives there. Paced units ran in at least 2 loop turns before it.
  - No unit runs after the hand-off. The 1.5-second check of AC11 stays.
  - The test pins the budget of spec 056 AC11 (20,000 units). It does not take the limit from `pm.live`.
  - Round 3: the test takes the change positions from `INSERT ... RETURNING pos`. It checks that the inboxes start at 4,000 distinct changes.
  - Round 3: a deterministic test counts the inbox scan of `_refetches()` without `Pacer.step`. No loop turn scans more than 20,000 inboxes.
  - AC11 and the decision log of spec 056 record the change.
- [x] AC6: Spec 056 states the measured duration of one part, 0.21 to 0.29 seconds on pvectaidev, and that it depends on the machine speed.
- [x] AC7: The test plan lists each wall-clock check in `api/tests` and `web/src` with its margin. Each check under 2 times changes to counts, loop-clock order, fake timers or a limit far above the typical time:
  - `test_fixed_cadence`
  - `test_stall_past_backstop_then_sign_out`. It also reads the backstop of the hand-off transaction (2 seconds) and checks the order "backstop", "signed out", "resumed".
  - "the debounce window starts at the first frame and does not restart"
  - "after a close before the first valid frame, no socket opens until /me answers".
- [x] AC8: A named mutation makes each changed check fail. The test plan lists each mutation and the assertion that rejects it.
  - Each changed test passes 20 separate runs. Each changed scale load test passes 30.
  - Each changed test passes 10 separate runs pinned to CPU 0 next to a busy loop on CPU 0.
  - The `AppLive` change only raises the test time limit. Its unchanged 3-second `waitFor` rejects a slower retry.
- [x] AC9 (round 3): While the command holds the revision row lock, it waits for no lock. The exceptions are in "Lock waits of each step".
  - Another session with `ACCESS EXCLUSIVE` on a table, an index, a partition index or a `REINDEX` gives "busy" at once. No backend waits, by `pg_locks`.
  - A lock that arrives after the check makes a read wait at most 100 milliseconds. Then the command refuses as busy.
  - Without the table lock, no sample finds a waiting backend of the command that holds a lock on `disclosure_revision`.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `load.py` writes only after it holds the revision row lock and the `EXCLUSIVE` lock on every checked table. Without the table lock it always refuses.
  - Spec 058, "Lock waits of each step", lists every lock of both paths. "Why no deadlock" gives the argument for the 100 ms bound.
  - The table names come from the catalogue through `psycopg.sql.Identifier`. The oids are a bound array parameter.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results (round 3):
  - `make lint`: ruff, ruff format (655 files), mypy (361 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3837 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - Repeat runs, each in a new process. Contention: the test process runs pinned to CPU 0, next to a busy loop on CPU 0. The script stops the loop by its own PID.
    - The 12 changed scale load tests: 30 of 30 without load, 10 of 10 under contention.
    - The AC11 integration test, the inbox scan test, the cadence test and the backstop test: 20 of 20 without load, 10 of 10 under contention.
    - The web tests did not change in round 3. In round 2 they passed 20 of 20 and 10 of 10.
  - AC11 margins, measured in an uncommitted copy with one print, in its own process:
    - Without load: the first paced unit at 0.23 to 0.33 s, and the bound end at 1.06 to 1.10 s. Paced units ran in 25 to 33 turns, at most 20,000 in a turn.
    - Under contention: the first paced unit at 0.47 to 0.50 s, and the bound end at 1.12 to 1.17 s. Paced units ran in 13 to 14 turns.
  - `BoardOrder` 300-card test: 2.1 to 2.2 s without load and 5.2 to 5.4 s under contention, against 20 s.
  - Mutations, not committed: the test plan lists each one with the assertion that rejects it. Round 3 adds the inbox scan, the change scan, the undo loop, the branch build and four `load.py` mutations.
  - With `load.py` of `main` and no other change, the AC1 test gets "the database is busy: another transaction writes to it".
  - `.github/scripts/validate_pr.py` passes on this draft.

## Questions for David
- The unpaced loops of `_Decision.examine()` held the event loop for 0.32 seconds with 50,000 subscriptions on pvectaidev.
  - A slower runner can stretch this past 0.5 seconds. AC11 no longer checks it.
  - Do you want a Follow-up in packet 059, which owns `api/src/pm/live/`?
- The 500 ms bound of `api/tests/test_measure_live_tool.py:197` has a margin of about 50 times. It is not under 2 times, so there is no question about it.

## Open risks
- The AC11 integration test needs the paced work to start before the 1-second bound. Under contention it started at 0.50 s at the latest, a margin of about 2 times. A slower runner fails the test at its unit count.
- A lock taken after the `pg_locks` check can make a read wait at most 100 ms. With the table lock, the command holds the revision row lock during that wait.
- A session with `ACCESS EXCLUSIVE` on a system catalogue makes every statement wait, also the catalogue reads of the command.
- The AC10 test keeps its 1.5-second limit. Its measured overrun is 0.06 to 0.17 s.
- The live fail-closed and closure limits stay. Their slack is 1 second or more against a variable part of milliseconds.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
