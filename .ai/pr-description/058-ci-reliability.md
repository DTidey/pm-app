## Summary
- Packet 058 removes random CI failures that cost extra rounds in packets 055 and 056. David chose it on 2026-12-17.
- `fixture-scale` refused a loaded database as busy on GitHub CI on `main` `8c734e0` (run 49917601659).
  - The CI log does not name the lock holder. The most likely holder is autovacuum or autoanalyze.
  - `test_autovacuum_lock_refuses_as_not_empty` reproduces that case by force. Nobody observed it in the CI run.
  - A probe over 80 load cycles saw only autovacuum workers among the backends that are not client backends. It saw no busy refusal.
- The fix in `api/src/pm/operator/scale/load.py`:
  - The `NOWAIT` table lock is tried 5 times in savepoints, with waits of 0.1, 0.2, 0.4 and 0.8 seconds.
  - The list of checked tables comes after the revision row lock, as in packet 046.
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

- Round 4 (Codex review of `2a59634`):
  - Finding 1: round 3 read the list of checked tables before the revision row lock. A table created and filled during the wait was not checked. The list comes after the lock again. A new two-session test covers it.
  - Finding 2: `test_change_scan_yields_every_budget` counts the change scan of `_starts()` without `Pacer.step` and with no timer.
  - Finding 3: the survey lists 14 lower-bound or "early by at least" checks, each with its measured margin. None is under 2 times.
  - Finding 4: `test_fixed_cadence` checks that each deadline is its loop clock reading plus exactly 1 second.
  - Spec 058 records that the bounded read wait relies on `deadlock_timeout` being longer than the 100 ms read `lock_timeout` (PM-151 A).
  - The repeat runs found a flaky sampler. In 3 of 30 runs it counted an autovacuum worker that waited for the index lock of the holder. The sampler now counts client backends only.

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
  - Round 4: the list of checked tables comes after the revision row lock. A table that a holder of that lock creates and fills gives the "not empty" refusal.
- [x] AC4: `test_command_refuses_non_empty` gives the same result with and without autovacuum. It passes 30 separate runs in a row.
- [x] AC5: The AC11 tests.
  - The integration test counts the units of every `Pacer` step in each loop turn of a ticker task. A turn holds at most two budgets of 20,000 units and one step.
  - It proves that the bound ended the examination. `_bounded()` hands the pending examination to the cleanup exactly once.
  - At the hand-off, the task is suspended inside a `Pacer` step, and the cancel arrives there. Paced units ran in at least 2 loop turns before it.
  - No unit runs after the hand-off. The 1.5-second check of AC11 stays.
  - The test pins the budget of spec 056 AC11 (20,000 units). It does not take the limit from `pm.live`.
  - Round 3: the test takes the change positions from `INSERT ... RETURNING pos`. It checks that the inboxes start at 4,000 distinct changes.
  - Round 3: a deterministic test counts the inbox scan of `_refetches()` without `Pacer.step`. No loop turn scans more than 20,000 inboxes.
  - Round 4: a deterministic test counts the change scan of `_starts()` without `Pacer.step`. No loop turn reads more than 20,000 changes.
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
- [x] AC9: Round 3. While the command holds the revision row lock, it waits for no lock. The exceptions are in "Lock waits of each step".
  - Another session with `ACCESS EXCLUSIVE` on a table, an index, a partition index or a `REINDEX` gives "busy" at once. No client backend waits, by `pg_locks`. Round 4: an autovacuum worker can wait for the index lock of the holder, and the sampler ignores it.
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
- Results (round 4):
  - `make lint`: ruff, ruff format (655 files), mypy (361 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3839 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - Repeat runs, each in a new process. Contention: the test process runs pinned to CPU 0, next to a busy loop on CPU 0. The script stops the loop by its own PID.
    - The 13 changed scale load tests: 30 of 30 without load, 10 of 10 under contention. A first set failed 3 of 30 runs because of the sampler. It ran again after the sampler fix.
    - The change scan, inbox scan, AC11 integration and cadence tests: 20 of 20 without load, 10 of 10 under contention.
  - Margins:
    - The new table test took 0.09 to 0.11 s, and 0.14 to 0.15 s under contention. It has no time limit.
    - The change scan test reads exactly 20,000 changes in a turn. It took 0.04 to 0.09 s.
    - The cadence offsets equal 1 s to within 1 microsecond. The test took 2.6 to 2.8 s.
    - Rounds 2 and 3 record the AC11 margins. The AC11 integration test did not change in round 4.
  - Mutations, not committed: the test plan lists each one with the assertion that rejects it. Round 4 adds the change scan, the round 3 list order and a 0.5-second cadence.
  - `.github/scripts/validate_pr.py` passes on this draft.

## Questions for David
- The unpaced loops of `_Decision.examine()` held the event loop for 0.32 seconds with 50,000 subscriptions on pvectaidev.
  - A slower runner can stretch this past 0.5 seconds. AC11 no longer checks it.
  - Do you want a Follow-up in packet 059, which owns `api/src/pm/live/`?
- The 500 ms bound of `api/tests/test_measure_live_tool.py:197` has a margin of about 50 times. It is not under 2 times, so there is no question about it.

## Open risks
- The AC11 integration test needs the paced work to start before the 1-second bound. Under contention it started at 0.50 s at the latest, a margin of about 2 times. A slower runner fails the test at its unit count.
- A lock taken after the `pg_locks` check can make a read wait at most 100 ms. With the table lock, the command holds the revision row lock during that wait.
- The bounded read wait relies on `deadlock_timeout` (default 1 s) being longer than the 100 ms read `lock_timeout`.
- The list of checked tables is a catalogue read under the revision row lock, as in packet 046.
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
