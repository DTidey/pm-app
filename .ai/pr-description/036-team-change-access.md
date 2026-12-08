## Summary
- Implements David's decision 2026-12-08 (Decision 16 A in the packet 025 spec, PR #60).
- A change of a task's responsible team is an access change (AC-25 rule 20). The fix ships now, before the live build packets.
- `PATCH /api/v1/tasks/{task_id}` always starts in the shared mode:
  - A body without `team_id`, or with the current team, runs in one transaction with `disclosure_revision` `FOR SHARE`. It never increments the revision and never blocks other protected writes.
  - A body with another team rolls back that shared attempt after the first read, before any other lock. It wrote nothing.
  - The update then restarts once with `access_change=True`. The DEC-29.4 order is:
    1. `disclosure_revision` `FOR UPDATE`
    2. the project row `FOR SHARE`
    3. the four column locks of the new team board
    4. the task row `FOR NO KEY UPDATE`.
  - There is no lock upgrade.
  - The restart runs every check again, including `If-Match`. When the team still differs, it writes and calls `bump_disclosure_revision()` once. When a concurrent change already made the team equal, it takes the same-team path and bumps nothing.
- Round 2 fixes two review findings:
  - Finding 1: a same-team body took the exclusive lock in round 1. It now keeps the `FOR SHARE` path, as the brief requires.
  - Finding 2: the round 1 audit missed the `dev-seed` grant inserts and membership restores. The audit now lists every operator write.
- Effect (AC-17, AC-28): a write by an old-team member that starts during a team change waits. Then the server checks it under the new team. For an operational task, that member gets the missing-task `404`.
- No answer changes. `If-Match`, `409`, `428`, `422 invalid_reference`, `403` and `404` keep their packet 019 behavior. The update has no `412` answer on `main`. A stale `If-Match` gives `409`.
- No web change, no migration, no dependency change. No change to `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## AC-25 rule 20 audit
- API writes that already run as access changes and increment the revision:
  - `add_member` and `remove_member` (`modules/memberships/service.py`)
  - `retire_team` (`modules/teams/service.py`)
  - `change_role`, `suspend` and `reactivate` (`modules/users/service.py`).
- Fixed in this packet: `update_task` (`modules/tasks/edit.py`), the responsible-team change.
- Operator writes with no `disclosure_revision` lock and no increment. This packet does not change them:
  - `admin-bootstrap`: `auth/bootstrap.py`, `bootstrap_administrator`, a role promotion
  - `dev-seed`: `operator/dev_seed.py`, `seed_roles`, role changes
  - `dev-seed`: `operator/access_fixture.py`, `_seed_grants`, project grant inserts
  - `dev-seed`: `operator/demo_fixture.py`, `_seed_projects`, project grant inserts
  - `dev-seed`: `operator/access_fixture.py`, `_seed_teams`, membership restores on existing teams.
- Not built on `main`: project link, grant removal, visibility, owner change, archive and restore, custom fields, published text.
- Other callers with `access_change=True`: `modules/users/service.py`, `_write`, takes the exclusive lock also for a request that changes nothing. Examples are the same role, a second suspension and a reactivation of an enabled user. It bumps nothing. Membership and retirement requests that change nothing end in `404` or `409`. This packet changes only the task update.

## Spec
- Spec: `docs/specs/036-team-change-access.md`
- Test plan: `docs/test-plans/036-team-change-access.md`
- PR draft path: `.ai/pr-description/036-team-change-access.md`
- Requirements covered:
  - AC-25 rule 20 and AC-17 (C)
  - AC-28 rules 1 to 5 (C)
  - DEC-29.3 and DEC-29.4 (C)
  - JOB-04 (C)
  - Decision 16 A (C, David's decision 2026-12-08, to be recorded by the packet 025 DEC docs packet)
  - KX-07, D-05 and CON-01 (C, unchanged).

## Acceptance Criteria
- [x] AC1: A team change increments the disclosure revision by exactly one, in its transaction. A failure after the write rolls back both. A race before the restart gives one increment in total.
- [x] AC2: No `team_id`, the current team and a refused team change do not increment the revision.
- [x] AC3: A body without `team_id`, or with the current team, takes `FOR SHARE` only and does not block. Another team restarts once with `FOR UPDATE` first, then the DEC-29.4 order.
- [x] AC4: A team change waits for a running protected write. A later protected write waits for the team change, and the server checks it under the new team. No deadlock.
- [x] AC5: An old-team member loses read access to an operational task. A write by that member during or after the change gets the missing-task `404`.
- [x] AC6: Every packet 019 answer stays the same. The restart checks `If-Match` again. The packet 019 tests pass without change.
- [x] AC7: The spec lists the AC-25 rule 20 audit of every API and operator write. `CHANGELOG.md`, the log entry, the test plan and this PR draft describe the change.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - The change closes an AC-28 ordering gap. A write by an old-team member can no longer commit under the old team while a team change runs.
  - No new access. No answer changes. The revision value is not in any answer.
  - A real team change holds the revision row exclusively for the length of the restart. ARCHITECTURE.md 4.5 accepts this wait for access changes (DEC-37.15). A same-team body takes the shared lock only.

## Validation
- Round 2 runs, on the round 2 code:
  - `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
  - `make test`: pytest 2558 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers.
  - `make test`, Vitest: 1 failure of 477 in `src/adminAccess.test.tsx`, a known timing flake. This packet changes no web file. Three reruns of `npm --prefix web test` passed 24 files and 477 tests. The web build and `check:no-eval` passed.
  - `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, npm audit found 0 vulnerabilities in `web/` and `e2e/`.
  - `make precommit` passed (ruff and ruff-format).
- The packet adds 23 API cases in `api/tests/test_task_team_access.py`. The packet 019 tests did not change and pass.
- Test first: round 1, 8 of 17 cases failed before the fix. Round 2, 4 cases failed against the round 1 `edit.py`. The test plan lists them.
- `make e2e-dev` did not run. The brief excluded it, and the packet changes no web code.
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `6620392` as the base.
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
- A real team change now runs two short transactions. The first one takes only the shared lock and one read.
- `bump_disclosure_revision()` does not yet write `access.changed` or issue `NOTIFY` (packet 026). The team change gets both when packet 026 changes the helper.
- The spec cites Decision 16 A of the packet 025 spec, which is not on `main`. The packet 025 DEC docs packet records it in 07.

## Questions for David
1. The operator commands write access state with no increment and without the exclusive lock. They are `admin-bootstrap` (role promotion) and `dev-seed` (role changes, project grant inserts in both fixtures, membership restores). AC-25 rule 20 lists every role, grant and membership change. Do you want a small packet that makes these writes access changes? The alternative is a decision that operator writes are outside rule 20.
