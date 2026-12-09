## Summary
- Implements David's answer PM-15 A of 2026-12-09: every operator write that changes access is an access change under AC-25 rule 20.
- Packet 036 (PR #62) found the gap. `admin-bootstrap` and `dev-seed` wrote roles, memberships and grants with no `disclosure_revision` lock and no increment.
- Each of the two commands now runs one transaction in this order:
  1. `disclosure_revision` `FOR UPDATE`, the first statement (DEC-29.4 step 1)
  2. `dev-seed` only: every demo board column lock, in key order (step 3)
  3. the writes, as on `main`, with the `user` row locks (step 5)
  4. one call of `bump_disclosure_revision(connection, events, change)`, only when the run changed access
  5. `publish()` of packet 026: the outbox lock (step 6) and the `access.changed` row.
- The locks of both commands only go forward through the DEC-29.4 steps. The spec lists every lock with its step.
- `admin-bootstrap`: `created` and `promoted` increment the revision once and write one `access.changed` row. The payload is `{kind: admin_bootstrap, user_id, from_role, to_role}`, like an API role change. `from_role` is `null` for a new profile. `unchanged` and `refused_suspended` take the lock and do neither.
- `dev-seed`: one increment and one `access.changed {kind: dev_seed}` in total when a role changed, or a membership or a grant is new. The event names no ID, because one run can change many rows. ARCHITECTURE.md 6.4 calls this an organisation-wide change. A rerun that changes nothing does neither.
- `sessions-purge` does not change. AC-25 rule 20 does not list sessions. The spec lists every operator write and its rule.
- The step 1 statement of `protected_write()` moved into `lock_disclosure_revision()`. `protected_write()` and the operator commands both call it. There is no second mechanism.
- No output line, exit status, audit row, route, web file or migration changes.
- Round 2:
  - merges `main` with packet 026 (PR #67) and uses its new `bump_disclosure_revision()` signature and `publish()`
  - fixes the `dev-seed` lock order (review blocker): the demo column locks now come before the `user` row locks
  - adds an administrator-only restore case and outbox checks to the tests
  - maps the tests to the DEC-45.15 gates.
- Round 3:
  - `dev-seed` locks the 4 synthetic `user` rows in one `SELECT ... ORDER BY id FOR UPDATE`, after it inserts the missing profiles. Before, it locked them in fixture order (review blocker).
  - `ensure_profile()` splits into `insert_profile()` and `lock_profiles()`. `promote_administrator()` holds the bootstrap rules for a locked profile. `admin-bootstrap` keeps its behaviour.
  - The lock test checks the order inside each step. The seed tests assert the literal `{"kind": "dev_seed"}`.
  - The spec lists the implicit `FOR KEY SHARE` locks of the foreign keys.
  - The spec and test plan commit now comes before the code commit of round 2.

## Lock list
`admin-bootstrap` (DEC-29.4 step, then the order inside the step):
1. `disclosure_revision` `FOR UPDATE` (step 1, one row)
2. the `user` row: inserted when missing, then `FOR UPDATE` (step 5, one row). The role update and the audit row take no new lock on a held row.
3. the outbox advisory lock in `publish()`, only with an event (step 6, one key).

`dev-seed`:
1. `disclosure_revision` `FOR UPDATE` (step 1, one row)
2. the 14 demo board column locks (step 3, key order)
3. the 4 synthetic `user` rows in one `SELECT ... ORDER BY id FOR UPDATE`, after the inserts of missing profiles (step 5, ID order)
4. new fixture rows only, and implicit `FOR KEY SHARE` locks of the foreign keys (refer to the spec)
5. the outbox advisory lock in `publish()`, only with an event (step 6, one key).

## Spec
- Spec: `docs/specs/038-operator-access-bump.md`
- Test plan: `docs/test-plans/038-operator-access-bump.md`
- PR draft path: `.ai/pr-description/038-operator-access-bump.md`
- Requirements covered:
  - AC-25 rule 20 (C)
  - AC-28 rules 1 to 5 (C)
  - DEC-29.4 (C)
  - JOB-04 (C)
  - ARCHITECTURE.md 6.4, `access.changed` (P, and C for AC-27 rule 14)
  - AC-16 section 2.7 and LOCAL-01 (C, behavior unchanged)
  - PM-15 A (C, David's answer 2026-12-09, to be recorded in 07).

## Operator write inventory
- Access changes, now with the lock and one increment:
  - `admin-bootstrap`: `bootstrap_administrator`, outcomes `created` and `promoted` (role)
  - `dev-seed`: `seed_roles`, the role changes and the `admin` bootstrap
  - `dev-seed`: `access_fixture.py`, membership inserts in `_seed_teams` and grant inserts in `_seed_grants`
  - `dev-seed`: `demo_fixture.py`, grant inserts in `_seed_projects`.
- Not access changes, under the same lock, no increment of their own:
  - `admin-bootstrap` outcomes `unchanged` and `refused_suspended`, and the audit rows
  - a new profile with the default role, a new team, a new project and a new task with its history.
- Outside: `sessions-purge`. No lock and no increment.

## Acceptance Criteria
- [x] AC1: `admin-bootstrap` increments the revision once and writes one `access.changed` row for `created` and `promoted`. It does neither for `unchanged`, `refused_suspended` or a refused issuer.
- [x] AC2: `dev-seed` increments the revision once and writes one `access.changed` row when it changes a role or inserts a membership or a grant. This includes a change of only the administrator role. A rerun does neither. A restored task alone does neither.
- [x] AC3: Both commands take `disclosure_revision` `FOR UPDATE` as the first statement, with no `FOR SHARE` before it. Their locks only go forward through the DEC-29.4 steps, with the outbox lock last. `protected_write()` keeps its lock statements.
- [x] AC4: A failure after the increment rolls back the write, the increment and the `access.changed` row together.
- [x] AC5: Each command waits for a protected write that holds the row `FOR SHARE`. A protected write that starts during a command waits for its commit. No deadlock.
- [x] AC6: The output, exit status, audit rows and data of the three commands do not change. `sessions-purge` takes no revision lock and does not increment.
- [x] AC7: The spec lists every operator write and its rule. `CHANGELOG.md`, the log entry, the test plan and this PR draft describe the change.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - The change closes an AC-28 ordering gap. A protected write can no longer commit under the old role, membership or grant while an operator command commits a change.
  - No new access. No answer or output changes. The revision value is not in any answer.
  - The `access.changed` payloads hold IDs, roles and the `kind` only. The event stays inside the server (AC-27 rule 14).
  - An operator command holds the revision row exclusively for its whole transaction. `admin-bootstrap` is short. `dev-seed` runs only in development. ARCHITECTURE.md 4.5 accepts this wait for access changes (DEC-37.15).

## Validation
- Round 3, on the merged branch:
  - `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
  - `make test`: pytest 2790 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers.
  - `make test`, web: Vitest passed 25 files and 496 tests. The web build and `check:no-eval` passed.
  - `make security` passed. Bandit is clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
  - `make precommit` passed (ruff and ruff-format).
- The packet adds 29 cases in `api/tests/test_operator_access.py`. `api/tests/test_demo_fixture.py::test_seed_is_idempotent` checks the new grant count and takes the column locks first. The packet 007 operator tests did not change and pass.
- Test first: on `68e1719`, 16 of the first 24 new cases failed. In round 2, `test_operator_lock_order` failed for `dev-seed` with the old lock order. In round 3, `test_dev_seed_user_locks_in_id_order` failed on `71a9e68`. The test plan lists them.
- `make e2e-dev` did not run. The brief excluded it, and the packet changes no web code.
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `03b68ce` (`main` after packet 026) as the base.
- The tests ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`, and a worktree `web/node_modules`. The shared `.venv` did not change.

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
- `write_audit()` (`api/src/pm/auth/bootstrap.py:70`) sends the off-host audit entry before the commit. A failure later, for example in `publish()`, can leave an entry for a change that rolled back. Operator and API writes share this pattern.
- An operator command waits without a limit for a long protected write. The operator engine sets no lock timeout, as on `main`.
- `publish()` sets a 2-second `lock_timeout` for the outbox lock. The operator commands do not retry. On a timeout, the command rolls back as a whole and fails, and the operator runs it again.
- `access.changed {kind: dev_seed}` names no ID. Packet 028 (hub) must treat it as an organisation-wide change.
- `dev-seed` takes the column locks of all 10 demo tasks on every run, also on a rerun that inserts no task. It holds `disclosure_revision` exclusively anyway, so no other writer waits longer.

## Follow-ups
- 07-decision-register: record David's answer PM-15 A of 2026-12-09.
- ARCHITECTURE.md 4.5: record that the operator commands take `disclosure_revision` `FOR UPDATE` first, and that `dev-seed` takes the demo column locks before the `user` rows.
- ARCHITECTURE.md 6.4 and spec 026, "Publishing writes": add the operator rows and the `dev_seed` payload.
- Packet 028: handle `access.changed {kind: dev_seed}` with no ID as an organisation-wide change.
- Send the off-host audit entry after the commit, for every caller of `write_audit()`.

## Review
- `29d09c8` (Codex): changes requested. The `dev-seed` lock order and the acceptance mapping. Fixed in round 2.
- `71a9e68` (Codex): changes requested. The `user` lock ID order, the literal payload, the lock inventory and the commit order. Fixed in round 3. Codex judged the audit entry before the commit a follow-up for all of `main`.
- ARCHITECTURE.md 7.5: the "roles", "membership" and "grants" triggers now have an operator implementation.
