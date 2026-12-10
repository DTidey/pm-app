## Summary
- Implements the answers PM-40 A and PM-44 A of David (2026-12-10). A small fix packet closes the assignee add gap that packet 035 (PR #72) found.
- The gap: the `INSERT INTO task_assignment` checks two foreign keys to `user`, `user_id` (the assignee) and `created_by` (the actor). Each check takes `FOR KEY SHARE` in constraint trigger order, not in ID order. ARCHITECTURE.md 4.5 (C, DEC-29.4), step 5, asks for ID order.
- The fix (`api/src/pm/modules/tasks/assignees.py`): the new helper `_lock_users()` runs one `SELECT "user".id ... ORDER BY "user".id FOR KEY SHARE`. `_insert()` calls it with the actor and the assignee, right before the insert. The foreign key checks then find both rows held and take no new lock.
- An actor who assigns themself locks one row. An add that inserts nothing takes no `user` lock, as before.
- No answer, status code, event, notification, migration, route or web change.
- The packet 035 follow-up of Codex finding 3, round 4: `dev-seed` now runs through `LockRecorder`, with exact modes and the upgrade check. It found no app problem, so no `dev-seed` code changes.
- The assignee remove inserts no `task_assignment` row. Its DELETE locks no `user` row. Its only `user` lock is the actor row, from the `task` update and the activity insert. One row has no order to fix.

## Lock records of the assignee add
| | Before (`bc9727c`) | After |
|---|---|---|
| 1 | `disclosure_revision` `For Share` | the same |
| 2 | the project `For Share` | the same |
| 4 | the task `For No Key Update` | the same |
| 5 | the actor and the assignee `user` rows `For Key Share`, from the `INSERT INTO task_assignment`, in constraint order. The recorder reports `2 user rows: INSERT INTO task_assignment ...` as a statement with no fixed order | the two `user` rows `For Key Share`, from `SELECT ... ORDER BY "user".id FOR KEY SHARE`, in ascending ID order. The insert takes no new lock |
| 6 | the outbox lock | the same |

## Spec
- Spec: `docs/specs/041-assignee-user-lock-order.md`
- Test plan: `docs/test-plans/041-assignee-user-lock-order.md`
- PR draft path: `.ai/pr-description/041-assignee-user-lock-order.md`
- Requirements covered:
  - DEC-29.4 (C), ARCHITECTURE.md 4.5, step 5
  - N-002 (C, DEC-30.1), GATE-I2: closes the one gap of the packet 035 evidence
  - AC-28 (C, DEC-37.3): mechanism evidence only
  - TK-03 and TK-03.P (C): no change
  - PM-40 A and PM-44 A (David, 2026-12-10).

## Acceptance Criteria
- [x] AC1: The assignee add locks the actor and assignee `user` rows in ascending ID order. The recorder shows them at step 5, `FOR KEY SHARE`, after the task row and before the outbox lock. This holds when the actor has the lower ID and when the actor has the higher ID. An actor who assigns themself locks one `user` row. The full DEC-29.4 check passes: the exact lock records, no upgrade and no statement with no fixed order.
- [x] AC2: An assignee add that inserts no row takes no `user` lock. The cases are an ineligible person, an unknown user ID and a person who is an assignee already. The answers do not change: `422` and a rollback, or no change.
- [x] AC3: Concurrency tests with barriers and holds, not sleeps, in both request orders:
  - Two assignee adds with opposite actor and assignee IDs meet at a barrier before their `user` locks. Both succeed. No database error reaches the retry check. Each task has its one new assignee.
  - An assignee add and `admin-bootstrap` of the assignee, which takes the assignee row `FOR UPDATE`. The second write waits for a lock, then runs. No database error reaches the retry check. The assignee is an assignee and an administrator, and the revision went up by one.
- [x] AC4: `dev-seed` runs through `LockRecorder`, for the first seed and for a restore run. Each test compares the exact lock records with their first modes, as in "`dev-seed`". The full DEC-29.4 check passes, so no row lock is upgraded.
- [x] AC5: The API answer, the events and the notification of the assignee add do not change. The existing assignee tests pass without change. No migration, route or web file changes.
- [x] AC6: The packet 035 spec and PR draft say that packet 041 closes the gap. The lock inventory lists the new lock site. `CHANGELOG.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft describe the packet. The PR draft lists the docs sync under "Follow-ups".

## Tests
- `api/tests/test_lock_order_board.py`:
  - `test_assignee_add`: the `xfail(strict=True)` mark is gone. 3 cases: actor with the lower ID, actor with the higher ID, self. Each compares the exact lock records with modes.
  - `test_assignee_add_known_gap` is removed. It stated the old behaviour.
  - `test_assignee_add_without_insert_locks_no_user`: ineligible, unknown and existing. No `user` lock.
  - `test_dev_seed_seed_lock_modes` and `test_dev_seed_restore_lock_modes`: the exact records of `dev-seed` with modes.
  - Round 2 adversarial tests (Codex finding 1):
    - `test_assignee_add_operational_task`: no project lock, and the `user` rows at step 5 in ID order.
    - `test_assignee_add_forbidden_actor_locks_no_user`: an archived task gives `403` before any `user` lock.
    - `test_assignee_add_failure_after_insert_releases_user_locks`: a failure after the insert rolls back, and both `user` rows are free for `FOR UPDATE NOWAIT`.
- `api/tests/test_lock_order_assignees.py` (new):
  - `test_opposite_assignee_adds` (2 orders): a barrier before the `user` locks.
  - `test_assignee_add_against_bootstrap` (2 orders): a hold, then a wait for a backend that the first write blocks (`pg_blocking_pids()`, round 2, Codex finding 2).
- `api/tests/test_lock_inventory.py`: the new site `_lock_users` and the new test names.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - One more `SELECT ... FOR KEY SHARE` with bound parameters, after the authorization and eligibility checks. It returns only IDs.
  - No grant changes. The runtime role has `UPDATE` on `"user"` since migration 0002, which PostgreSQL needs for the `FOR` clause.
  - The fix makes the add follow the DEC-29.4 order that protects AC-28 authority.

## Validation
Round 3:
- The checks ran on the merged tip, with `main` at `62180cc`.
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test`, pytest: 2957 passed, 0 skipped and 0 xfailed. So every Docker test ran on PostgreSQL 17 in testcontainers.
- `make test`, web: Vitest passed 25 files and 506 tests, with the packet 040 tests from `main`. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- The concurrency file passed 5 runs in a row (4 cases each) with the task group helpers.
- `.github/scripts/validate_pr.py` passed on this draft, with `bc9727c` as the base.

Round 2:
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test`, pytest: 2957 passed, 0 skipped and 0 xfailed. So every Docker test ran on PostgreSQL 17 in testcontainers. Round 2 adds 3 cases.
- `make test`, web: Vitest passed 25 files and 503 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- Test first: on the `bc9727c` app code with the round 2 tests, `test_assignee_add_operational_task` and `test_assignee_add_failure_after_insert_releases_user_locks` failed. `test_assignee_add_forbidden_actor_locks_no_user` passed. It guards the place of the lock.
- The concurrency file passed 5 runs in a row (4 cases each) with the new lock wait check.
- `.github/scripts/validate_pr.py` passed on this draft, with `bc9727c` as the base.

Round 1:
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test`, pytest: 2954 passed, 0 skipped and 0 xfailed. So every Docker test ran on PostgreSQL 17 in testcontainers. The packet 035 strict xfail is gone.
- `make test`, web: Vitest passed 25 files and 503 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- Test first: on `bc9727c` with the new tests only (`5bf7509`), the three lock test files gave 3 failed and 35 passed. The failures were `test_assignee_add` (2 cross-user cases) and `test_every_lock_site_is_listed`. With the fix (`6936896`), all 38 pass. The test plan lists the cases that passed before and after, and why.
- The concurrency file passed 5 runs in a row (4 cases each).
- `.github/scripts/validate_pr.py` passed on this draft, with `bc9727c` as the base.
- `make e2e-dev` did not run. The brief excluded it.
- The tests ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`, and worktree `node_modules` in `web/` and `e2e/`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The concurrency tests prove the absence of a deadlock for their interleavings only. The per-path order test is the general argument.
- The concurrency tests also pass on `bc9727c`. Two `FOR KEY SHARE` locks do not conflict, so the old code had no deadlock there. The recorder test is the evidence that fails before the fix.
- The recorder does not attribute each lock to a statement (Codex finding 1, round 2). So the test does not prove that one statement takes both `user` locks.
  - The `actor-higher-id` case catches a fix that locks only the actor.
  - The lock recorder is best effort. A further recorder pattern is not a blocker (David).
- These packet 035 open risks stay open:
  - the recorder suffix check
  - the concurrency hold
  - the static inventory limits
  - round 4 findings 1, 3, 4 and 5.

## Follow-ups
- Next docs sync:
  - ARCHITECTURE.md 4.5: record that the assignee add takes its step 5 `user` locks in ID order (packet 041). Possibly name the foreign key checks as step 5 locks.
  - 07-decision-register.md: record PM-40 A, PM-43 A and PM-44 A, and that packet 041 closes the gap.
  - 06-delivery-and-acceptance.md and `docs/reviews/gate-i2-evidence.md`: the N-002 Increment 2 evidence has no open gap.

## Questions for David
- None. The `dev-seed` recorder tests found no app problem.

## Review
- `3f9b11b` (Codex): changes requested. Round 2 fixes:
  - Finding 1 (docs): the test plan listed no adversarial case beyond the spec. Round 2 adds three tests on PostgreSQL through the lock recorder. Round 1 cases moved to the AC table.
  - Finding 2 (docs): the test plan cited AT-42, the report counting test. It now cites AT-05 with the packet 019 assignee tests.
  - Codex finding 1 (code, the recorder has no lock attribution): not a fix. David: the recorder is best effort. It is an open risk.
  - Codex finding 2 (code, any lock wait counted): fixed in the test file. The wait checks `pg_blocking_pids()` against the PID of the first write.
- `aeac427` (Codex): approved with nits. David chose PM-48 A: merge `main`, fix the nits and rerun the checks. Round 3:
  - Merge of `main` at `62180cc` (packet 040). `CHANGELOG.md` and `log/changelog-2026-12-10.md` had conflicts. Main's entries come first.
  - Nit 1: the concurrency helpers use an `asyncio.TaskGroup`, so a failure cancels and joins every started write.
  - Nit 2: the test plan says only what the recorder proves for AC1 and for the self case.
  - Nit 3: the spec names the request body field `AssigneeAdd.user_id` as the source of the assignee ID.
