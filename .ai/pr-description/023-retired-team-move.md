## Summary
- Implements David's decision 2026-12-07 (DEC-43, recorded by the docs packet docs-019-sync): a task of a retired team cannot leave Done.
- `POST /api/v1/tasks/{task_id}/move` gives `409` with the existing fixed body `team_retired` when all of these are true:
  - the task is in Done
  - the target is To Do, In Progress or Blocked
  - the responsible team is retired.
- The task row, its revisions, its ranks and the activity do not change.
- A reorder inside Done still works. A move from Done to Done gives `200` and changes nothing.
- Check order of the move:
  1. `404` for a missing or invisible task
  2. `409 revision_conflict` for stale revisions
  3. `403` for a denied move
  4. new: `409 team_retired`.
- The check reads the team row FOR SHARE after the task row lock (DEC-29.4 step 5), in the transaction of the move. A retirement holds `disclosure_revision` exclusively, so the two writes never overlap.
- Entry points reviewed:
  - move: changed
  - reorder: no change, because it never changes the column
  - general update: no change, because it keeps the column
  - create: no change, because new tasks start in To Do
  - assignee routes: no change
  - bulk actions: not built.
- The board shows "The team of this task is retired, so the task stays in Done. The board is reloaded." The board reloads through the packet 017 board queue, and the card stays in Done.
- No migration. No dependency change. No change to `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## Spec
- Spec: `docs/specs/023-retired-team-move.md`
- Test plan: `docs/test-plans/023-retired-team-move.md`
- PR draft path: `.ai/pr-description/023-retired-team-move.md`
- Requirements covered:
  - DEC-43 (C, David's decision 2026-12-07, recorded by docs-019-sync)
  - 01-work-management section 5.1 (P part: retirement blocks new assignments, C: DEC-41.1)
  - DEC-32.1, DEC-33 (C, unchanged)
  - section 3.1 and DEC-04 (C, narrowed by DEC-43 for a retired team)
  - KX-08, KX-10, CON-01, D-05, AC-28, DEC-29.4 and POL-01 (C, unchanged).

## Acceptance Criteria
- [x] AC1: A move out of Done of a task of a retired team gives `409 team_retired`, for project and operational tasks. Nothing changes. OpenAPI lists the answer.
- [x] AC2: A reorder inside Done succeeds. A move from Done to Done gives `200` and changes nothing.
- [x] AC3: A Done task of an active team still moves to every other state.
- [x] AC4: A user who cannot see the task gets the same `404` as for a missing task.
- [x] AC5: The check order is `404`, `revision_conflict`, `403`, then `team_retired`.
- [x] AC6: The check runs under the locks of the move. The tests cover both orders of a concurrent move and retirement.
- [x] AC7: The board shows the plain message, reloads through the queue and keeps the card in Done.
- [x] AC8: No other write changes the column of a task. The spec lists each entry point.
- [x] AC9: README, `CHANGELOG.md`, the log entry, the test plan and this PR draft describe the change.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - A new refusal after the existing checks. It gives no new access.
  - The `404` and `403` answers come first. The `409` therefore tells the team state only to a user who can already move the task and read its team on the card.
  - The `team_retired` body is fixed and does not name the team.
  - The check runs inside `run_protected_write()`, so the write inventory test still covers the route.

## Validation
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test` passed:
  - pytest: 2456 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers.
  - The packet adds 17 API cases in `api/tests/test_task_move_retired.py`.
  - Vitest: 21 files and 422 tests passed. The packet adds 2 tests in `web/src/Board.test.tsx`.
  - The web build and `check:no-eval` passed.
- `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `make e2e-dev` (`PM_E2E_HTTPS_PORT=28423`) passed: Playwright 10 passed. The walk-through moves a card of an active team, so it shows that the normal move still works. The cleanup left nothing. `make e2e-clean` then found nothing to remove.
- Test first: without the new check, 8 API cases failed. Without the web message, the 2 new Vitest tests failed.
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `5eaf76b` as the base.
- The tests ran in a private virtual environment under `/dev/shm` and a worktree `web/node_modules`. The shared `.venv` did not change.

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
- Merge order: the spec cites DEC-43, which docs-019-sync records in 07. We recommend to merge docs-019-sync first, or together with this PR.
- 01 section 3.1 (C, DEC-04) and AT-13 (C) still say "reopening Done" without the DEC-43 exception. The spec "Follow-ups" lists the document changes.
- A future task restore (Increment 4) can make an archived outstanding task of a retired team active again. The restore packet must decide this case.
- The board does not know that a team is retired, so "Move to" stays enabled on such a card. The server refuses the move, and the board shows the message.
