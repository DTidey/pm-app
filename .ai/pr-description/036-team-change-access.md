## Summary
- Implements David's decision 2026-12-08 (Decision 16 A in the packet 025 spec, PR #60).
- A change of a task's responsible team is an access change (AC-25 rule 20). The fix ships now, before the live build packets.
- `PATCH /api/v1/tasks/{task_id}` with `team_id` in the body runs `run_protected_write()` with `access_change=True`:
  - `disclosure_revision` `FOR UPDATE` is the first lock of the transaction. No `FOR SHARE` lock on that row comes first, so there is no lock upgrade.
  - Then the project row `FOR SHARE`, the four column locks of the new team board and the task row `FOR NO KEY UPDATE` follow, in the DEC-29.4 order.
  - When the team really changes and every check passes, the transaction calls `bump_disclosure_revision()` after the task write.
- A body without `team_id` keeps the `FOR SHARE` path. It never increments the revision.
- A body that names the current team takes the exclusive lock but changes nothing and increments nothing. Refer to "Questions for David".
- Effect (AC-17, AC-28): a write by an old-team member that starts during a team change waits. Then the server checks it under the new team. For an operational task, that member gets the missing-task `404`.
- No answer changes. `If-Match`, `409`, `428`, `422 invalid_reference`, `403` and `404` keep their packet 019 behavior.
- No web change, no migration, no dependency change. No change to `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## AC-25 rule 20 audit
- Already an access change with an increment: membership add and remove, team retirement, role change, suspension and reactivation (API routes).
- Fixed in this packet: the responsible-team change.
- Gaps, not fixed (Follow-ups): the operator commands `admin-bootstrap` (outcome `promoted`) and `dev-seed` change roles with no increment.
- Not built on `main`: project link, grants, visibility, owner change, archive and restore, custom fields, published text.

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
- [x] AC1: A team change increments the disclosure revision by exactly one, in its transaction. A failure after the write rolls back both.
- [x] AC2: No `team_id`, the current team and a refused team change do not increment the revision.
- [x] AC3: A body with `team_id` takes `disclosure_revision` `FOR UPDATE` first, then the other locks in the DEC-29.4 order. A body without `team_id` keeps `FOR SHARE`.
- [x] AC4: A team change waits for a running protected write. A later protected write waits for the team change, and the server checks it under the new team. No deadlock.
- [x] AC5: An old-team member loses read access to an operational task. A write by that member during or after the change gets the missing-task `404`.
- [x] AC6: Every packet 019 answer stays the same. The packet 019 tests pass without change.
- [x] AC7: The spec lists the AC-25 rule 20 audit. `CHANGELOG.md`, the log entry, the test plan and this PR draft describe the change.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - The change closes an AC-28 ordering gap. A write by an old-team member can no longer commit under the old team while a team change runs.
  - No new access. No answer changes. The revision value is not in any answer.
  - A body with `team_id` holds the revision row exclusively for the length of one update. ARCHITECTURE.md 4.5 accepts this wait for access changes (DEC-37.15).

## Validation
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test` passed:
  - pytest: 2552 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers.
  - The packet adds 17 API cases in `api/tests/test_task_team_access.py`. The packet 019 tests did not change and pass.
  - Vitest: 24 files and 477 tests passed.
  - The web build and `check:no-eval` passed.
- `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `make e2e-dev` did not run. The brief excluded it, and the packet changes no web code.
- Test first: before the change in `edit.py`, 8 of the 17 new cases failed. The test plan lists them.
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
- A body that names the current team takes the exclusive lock. The web form never sends such a body, but a stale or scripted client can. The cost is a short wait for other protected writes.
- `bump_disclosure_revision()` does not yet write `access.changed` or issue `NOTIFY` (packet 026). The team change gets both when packet 026 changes the helper.
- The spec cites Decision 16 A of the packet 025 spec, which is not on `main`. The packet 025 DEC docs packet records it in 07.

## Questions for David
1. The brief says that a body with the current team "keeps the current FOR SHARE path". The quoted packet 025 design takes `FOR UPDATE` whenever the body sets `team_id`. The server knows the current team only after the first lock, and DEC-29.4 forbids a lock upgrade. This packet follows the design text. Do you accept this? The alternative is a read before the transaction and a retry with the exclusive lock, which adds a transaction.
2. The operator command `admin-bootstrap` promotes a user to administrator with no increment and without the exclusive lock. `dev-seed` changes roles the same way. AC-25 rule 20 lists every role change. Do you want a small packet that makes both commands access changes?
