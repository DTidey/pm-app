## Summary

- Spec: `docs/specs/114-cf10-field-change-job.md`
- Test plan: `docs/test-plans/114-cf10-field-change-job.md`
- PR draft: `.ai/pr-description/114-cf10-field-change-job.md`
- Follow-up of packet 112, approved by David. The CF-10 job over 50,000 tasks held the affected task rows for 7,958 ms. Edits waited for the whole window.
- Cause, from plans on a throwaway FIX-02 container:
  - Activity entries: psycopg `executemany` sent 50,000 single-row `INSERT` statements, not batches.
  - Value `UPDATE`: already one set-based statement. Its time is the write of 50,000 row versions and their entries in all five task indexes. `custom_values` is in a GIN index, so no update can be HOT. GIN costs about 1.1 s, the other btrees about 0.45 s.
- Change: the activity entries go in one `INSERT ... SELECT` over `unnest()`. The stored rows do not change.
- Result with `make measure-fields`: job time 7,964 ms before, 6,309 ms after (1,655 ms less). The activity step fell from 3.12 s to 1.27 s. Still a miss against 1,000 ms.

## Changes

- `api/src/pm/modules/activity/service.py`: `record_task_activities()` builds one `INSERT ... SELECT` with `unnest()` of the IDs, task IDs, project IDs and details. The actor, action and audience are bound once. UUIDv7 IDs from Python in entry order, `occurred_at` from `now()`, as before.
- `api/tests/test_field_change_activity.py`: 6 tests. They compare the new statement with the former `executemany` form row by row, and read the job's entries back field by field.
- Packet documents: spec, test plan with the plans and the measurement record, this draft, `log/114-cf10-field-change-job.md` and the changelog fragment.
- Not changed:
  - the claim, the fencing check, the budget, and the lock mode and order
  - the Python mapping and the value `UPDATE`
  - the outbox rows and the grouped event
  - `api/tests/measure/`.

## Tests

- The 6 new tests pass. Against the `service.py` of main (`db2de8c`), only the statement-shape asserts fail. The row equality and the three job content tests pass on both, so the content does not change.
- The row equality test is the AC1 evidence. The three `test_job_entries_*` tests are regression guards, because they pass on main and on this packet.
- No existing test changed. The tests of packets 110, 112 and 113 pass unchanged, and `test_lock_inventory.py` still finds the activity insert in `record_task_activities()`.
- Plans (`EXPLAIN (ANALYZE, BUFFERS, WAL)` through `auto_explain`) and timings with each candidate isolated are in the test plan.

| Step on the database clock (s) | Before | After |
|---|---|---|
| Lock step and mapping | 0.59 | 0.59 |
| Value `UPDATE` | 3.99 | 4.18 |
| Activity entries | 3.12 | 1.27 |
| Definition update, outbox rows | 0.19 | 0.20 |
| Job time, start to commit | 7.964 | 6.309 |

- Edit probe waits before: 7,338, 7,349, 6,989, 5,984, 3,353 and 6 ms. After: 5,715, 5,710, 5,355, 4,359, 1,533 and 17 ms.
- Result: miss. Every probe sent before the commit still waited more than 1,000 ms.

## Acceptance criteria

- [x] AC1: `record_task_activities()` writes every entry with one `INSERT ... SELECT` statement. For the same entries it stores the same rows as the former `executemany` form: actor, action, audience, task, project, details and `occurred_at`. The IDs are UUIDv7 and rise in entry order. No entry sends no statement.
- [x] AC2: The CF-10 job keeps its outcome and its protocol. The values and the activity content do not change. The outbox rows, the grouped event, the claim, the fencing check, the budget, the lock mode and the lock order do not change. The existing tests of packets 110, 112 and 113 pass unchanged.
- [x] AC3: The test plan records the cause of each long step. It gives plan lines and numbers from `EXPLAIN (ANALYZE, BUFFERS, WAL)` and timings of each isolated candidate. The source is a throwaway test container with FIX-02, never `pm_app_dev` or `pm_app_demo`.
- [x] AC4: The test plan records `make measure-fields` before and after on the same host: the job time, each step and the edit probe waits. It states pass or miss against 1,000 ms.
- [x] AC5: Each further step that needs an index change, a migration or a DEC is a proposal with its measured gain. This packet does not make it.

## Security review

- No route, permission, migration, setting, index or dependency changes.
- The statement has fixed text. All values are bound parameters.
- The activity rows keep the same safe identifiers (ACT-01, CF-12).
- The lab and the measurements used throwaway test containers only.

## Items for the approver

- The job still misses 1,000 ms for edits of affected tasks: 6.3 s at 50,000 tasks. Lab gains of the options that need a decision:
  - A change of the GIN index `ix_task_custom_values`: about 1.1 s less on the value `UPDATE`. It serves the field filters of packet 084, so a replacement needs a spec and a new board measurement.
  - A `gin_pending_list_limit` on that index: about 0.7 s less. We do not recommend it, because the clean-up moves to a later writer and GIN searches get slower.
  - The foreign keys of `activity`: about 0.5 s. We do not recommend a change.
  - Batching: needs a DEC for "all old or all new values". Not measured. We expect that only batching can reach 1,000 ms at 50,000 tasks.
  - Accept the window for a rare administrator action, and show "Applying the change" on the task page too.
- The packet 112 record calls the activity entries "batches of `INSERT INTO activity`". They were single-row statements. The packet 114 test plan states this. The packet 112 record stays unchanged.

## Not in this PR (Follow-ups)

- Any index, migration, lock or batching change from the list above.
- A study of why the value `UPDATE` takes about 4 s in the measurement and 2.8 s in the lab.
  - The measured value `UPDATE` (4.0 to 4.2 s) is 1.2 to 1.4 s slower than the lab replay (2.8 s). The cause of this gap is not isolated.
  - The gains of the proposals come from the lab and can be larger in the measured run.
- About 0.2 s of the lock step is not the server lock time and not the mapping. It is likely the row transfer and the `list(...)` in `_apply_values()`.
  - Isolate that time.
  - If needed, move the materialisation off the event loop of the worker.

## Checks

- Rounds 2 and 3 change only Markdown. `make lint`, `make changelog-check` and `validate_pr.py` ran again on the amended commit.
- `make test`, `make security` and `make e2e-dev` ran on `39dc829`. Rounds 2 and 3 change Markdown only, so the code has not changed since.
- `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- `make test`: pytest 5343 passed in 1,687 seconds. Vitest 1531 of 1533 passed under a load average of 7 to 11:
  - `scripts/eslint-config.test.mjs` timed out at 5 seconds. Rerun alone, it passed 6 of 6, three times.
  - `src/BoardLive.test.tsx` failed one focus assert. Rerun alone, it passed 72 of 72.
  - This packet changes no web file. The web build and the no-eval check, run after the stop, passed.
- `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- `make changelog-check`: passed (50 fragments)
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 142 of 142 in 13.1 minutes. The cleanup left no container, network, volume, image tag or folder
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
