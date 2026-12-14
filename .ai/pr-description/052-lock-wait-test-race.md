## Summary
- Packet 052 makes `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move` deterministic. It failed once in the required check `test` on PR #87 (commit `6c45526`, 1 failed, 3512 passed).
- Cause: the test started the retirement before the move held its `disclosure_revision` lock. On a slow runner the retirement committed first, so no lock wait happened. A local run with the move delayed by 1 second reproduced the CI message.
- Fix: the test waits until the move has run `_apply_move()` and holds its locks. Then it starts the retirement and waits until a backend waits for a lock of the move backend (`pg_blocking_pids()`).
- The test reuses `_hold_after_with_pid()` and `_wait_until_blocked_by()` of packet 044. No new helper and no copy.
- The spec audits 20 rows of lock-wait tests. Only this test had the race. The others are already safe.
- No application code, migration, dependency or workflow changes.

## Spec
- Spec: `docs/specs/052-lock-wait-test-race.md`
- Test plan: `docs/test-plans/052-lock-wait-test-race.md`
- PR draft path: `.ai/pr-description/052-lock-wait-test-race.md`
- Requirements covered:
  - DEC-43, AC-28 and DEC-29.4 (C): tested, not changed
  - AT-106 (C): part, the mechanism.

## Acceptance Criteria
- [x] AC1: `test_retirement_after_concurrent_move` starts the retirement only after the move has run `_apply_move()` and holds its locks. The test waits for this with a timeout of `HOLD_SECONDS`.
- [x] AC2: The test then waits until a backend waits for a lock that the backend of the move holds (`pg_blocking_pids()`). A lock wait of another backend does not satisfy the wait.
- [x] AC3: The test keeps its expected results: the move gives 200 with status `todo`, the retirement gives `409 team_has_outstanding_work`, and the team stays active.
- [x] AC4: The spec lists every audited test with "fixed" or "already safe" and the reason.
- [x] AC5: The packet changes no application code and adds no dependency. 20 separate runs of the changed test pass. 20 runs with the move delayed by 1 second also pass.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The diff holds one test file and documents only.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results:
  - `make lint`: ruff, ruff format (577 files), mypy (326 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3524 passed, 0 skipped. Vitest 677 passed in 31 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - Stress: 20 of 20 separate runs passed. Each run held the changed test and the 1-second delayed reproduction.
  - `.github/scripts/validate_pr.py` passes on this draft.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Other tests keep `_wait_for_any_lock_wait()`. The audit shows that only the second party can wait in each of them. A later test that runs a background database task during the wait can make this helper pass for the wrong reason.
- Packet 051 runs beside this packet. The packet that merges second merges `main` and keeps both changelog entries, with `main` first.

## Follow-ups
- None required. A later packet can move the "already safe" tests to the PID-based wait, if the open risk becomes real.
