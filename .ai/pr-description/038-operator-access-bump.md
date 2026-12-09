## Summary
- Implements David's answer PM-15 A of 2026-12-09: every operator write that changes access is an access change under AC-25 rule 20.
- Packet 036 (PR #62) found the gap. `admin-bootstrap` and `dev-seed` wrote roles, memberships and grants with no `disclosure_revision` lock and no increment.
- Each of the two commands now runs one transaction in this order:
  1. `disclosure_revision` `FOR UPDATE`, the first statement (DEC-29.4 step 1)
  2. the writes, as on `main`
  3. one call of `bump_disclosure_revision()`, only when the run changed access.
- `admin-bootstrap`: `created` and `promoted` increment the revision once. `unchanged` and `refused_suspended` take the lock and do not increment it.
- `dev-seed`: one increment in total when a role changed, or a membership or a grant is new. A rerun that changes nothing does not increment it.
- `sessions-purge` does not change. AC-25 rule 20 does not list sessions. The spec lists every operator write and its rule.
- The step 1 statement of `protected_write()` moved into `lock_disclosure_revision()`. `protected_write()` and the operator commands both call it. There is no second mechanism.
- No output line, exit status, audit row, route, web file or migration changes.

## Spec
- Spec: `docs/specs/038-operator-access-bump.md`
- Test plan: `docs/test-plans/038-operator-access-bump.md`
- PR draft path: `.ai/pr-description/038-operator-access-bump.md`
- Requirements covered:
  - AC-25 rule 20 (C)
  - AC-28 rules 1 to 5 (C)
  - DEC-29.4 (C)
  - JOB-04 (C)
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
- [x] AC1: `admin-bootstrap` increments the revision once for `created` and `promoted`. It does not increment it for `unchanged`, `refused_suspended` or a refused issuer.
- [x] AC2: `dev-seed` increments the revision once when it changes a role, or inserts a membership or a grant. A rerun does not. A restored task alone does not.
- [x] AC3: Both commands take `disclosure_revision` `FOR UPDATE` as the first statement, with no `FOR SHARE` before it. `protected_write()` keeps its lock statements.
- [x] AC4: A failure after the increment rolls back the write and the increment together.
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
  - An operator command holds the revision row exclusively for its whole transaction. `admin-bootstrap` is short. `dev-seed` runs only in development. ARCHITECTURE.md 4.5 accepts this wait for access changes (DEC-37.15).

## Validation
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test`: pytest 2690 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers.
- `make test`, web: Vitest passed 25 files and 496 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- The packet adds 25 cases in `api/tests/test_operator_access.py`. `api/tests/test_demo_fixture.py::test_seed_is_idempotent` checks the new grant count. The packet 007 operator tests did not change and pass.
- Test first: on `68e1719`, 16 of the first 24 new cases failed. The test plan lists them.
- `make e2e-dev` did not run. The brief excluded it, and the packet changes no web code.
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `68e1719` as the base.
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
- Packet 026 changes the signature of `bump_disclosure_revision()` and publishes `access.changed`. After it merges, the two operator calls in `api/src/pm/operator/access_change.py` need `access.changed` events. Each one is a one-line change. Hermes merges `main` and sends a short round for that.
- `dev-seed` locks `user` rows (step 5) before the demo fixture takes column locks (step 3). This order was on `main` before. It cannot deadlock, because `dev-seed` holds `disclosure_revision` `FOR UPDATE` for the whole transaction, and every writer that takes column locks needs that row first.
- An operator command waits without a limit for a long protected write. The operator engine sets no lock timeout, as on `main`.

## Follow-ups
- 07-decision-register: record David's answer PM-15 A of 2026-12-09.
- ARCHITECTURE.md 4.5: record that the operator commands take `disclosure_revision` `FOR UPDATE` first, and the `dev-seed` step order exception.
- ARCHITECTURE.md 7.5: the "roles", "membership" and "grants" triggers now have an operator implementation.
