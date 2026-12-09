## Summary
- Gives the N-002 gate its Increment 2 evidence. Tests on real PostgreSQL 17 prove the DEC-29.4 lock order for the column and task row locks of packet 017.
- A new test recorder reads the row locks of each statement from PostgreSQL (`pgrowlocks`), with their modes. It also reads the column and outbox advisory keys. So it sees the implicit locks of an UPDATE or a foreign key check, and it can report a lock upgrade.
- Each write path that locks a board column or a task row has an exact lock list in the spec and a test. The paths are create, move, move out of Done, reorder, text edit, team change, assignee add and assignee remove.
- The team change of spec 025, section d3, rolls back its shared attempt after `FOR SHARE` alone. Then it takes `disclosure_revision` `FOR UPDATE` first, and then the project, the four new team columns and the task row.
- Concurrency tests run opposing writes in both request orders on the same column and task, with barriers or holds and no sleeps. No deadlock reaches the silent retry of the write helper, and each result is a serial result.
- An inventory test lists every statement in `api/src/pm` that locks a column or a task row, from the syntax tree.
- No application code changes. One step 5 gap is under "Questions for David".

## Spec
- Spec: `docs/specs/035-lock-order-tests.md`
- Test plan: `docs/test-plans/035-lock-order-tests.md`
- PR draft path: `.ai/pr-description/035-lock-order-tests.md`
- Requirements covered:
  - N-002 (C, DEC-30.1): the Increment 2 evidence
  - DEC-29.4 (C): the lock order and no lock upgrades
  - DEC-37.13 (C, revised by DEC-45): the replacement gate "the lock-order tests for column and task rows"
  - DEC-45.15 (C): the AT-106 scenarios stay with their features
  - AC-28 (C) and AC-25 rule 20 (C): the team change ordering, tested and not changed.

## Write paths
| Path | Locks in DEC-29.4 order | Tests |
|---|---|---|
| Create | revision `FOR SHARE`, project `FOR SHARE`, To Do column of both boards, team and actor `FOR KEY SHARE`, outbox | `test_create_project_task`, `test_create_operational_task` |
| Move | revision, project, old and new column on both boards, task `FOR NO KEY UPDATE`, actor, outbox | `test_move`, `test_opposite_moves_across_two_columns`, `test_move_against_team_change` |
| Move out of Done | as Move, with the team row `FOR SHARE` at step 5 | `test_move_out_of_done` |
| Reorder | revision, project, one column, every task row of the column in one `ORDER BY id` statement, outbox | `test_reorder` (2 boards), `test_reorder_against_move_on_one_column` |
| Text edit | revision, project, task, actor, outbox | `test_text_edit` |
| Team change | shared attempt: revision `FOR SHARE`, rollback. Second attempt: revision `FOR UPDATE`, project, 4 new team columns, task, new team and actor, outbox | `test_team_change` (2 cases), `test_move_against_team_change` |
| Assignee add | revision, project, task, actor and assignee `user` rows, outbox | `test_assignee_add` |
| Assignee remove | revision, project, task, `task_assignment` row, actor, outbox | `test_assignee_remove` |
| `dev-seed` | spec 038 | packet 038 `test_operator_lock_order`, `test_dev_seed_restore_lock_order` |

Left out: team retirement, project, team, membership and user writes, the reads and the purges. None of them locks a column or a task row. The spec gives the reason for each.

## AT-106
- This packet is lock-order evidence only. The AT-106 scenarios stay with their features, by Decision 15 of spec 025 (DEC-45.15):
  - the project-link move: no increment yet
  - the bulk team change (BK-01): Increment 3
  - the owner-only RAG change: Increment 4.

## Acceptance Criteria
- [x] AC1: The spec lists every write path that locks a board column or a task row. It gives the locks in order and the tests. It names the paths that it leaves out, with the reason.
- [x] AC2: A test for each path records the locks on PostgreSQL 17. They equal the spec list, follow the DEC-29.4 steps and key order, and have no upgrade.
- [x] AC3: The team change rolls back its shared attempt after `FOR SHARE` alone. Its second attempt takes `FOR UPDATE` first, then the project, the four new team columns and the task. The increment takes no new lock.
- [x] AC4: The recorder fails a wrong step order, a falling key order and a column after a task. It also fails an upgrade on `disclosure_revision` and `task`, and an unordered statement.
- [x] AC5: Barrier tests run two opposing moves across two columns and a reorder against a move, in both orders. No database error reaches the retry, and the result is the serial result. An adversarial test gives a real deadlock with the opposite column order.
- [x] AC6: A move and a team change of the same task run in both orders. The second waits for a lock, no deadlock occurs, and each result is the serial result of its order.
- [x] AC7: The inventory lists every lock site in `api/src/pm` with its paths and tests. A new site fails it, and the adversarial test proves the scan finds new sites.
- [x] AC8: No application, migration or web change. `CHANGELOG.md`, the log, the test plan and this draft describe the packet.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Disposition:
  - Test-only change. The tests check the order that protects AC-28 authority.
  - The `pgrowlocks` extension needs superuser rights. Only the test container superuser creates it, and a fixture drops it after each test. The application never uses it.
  - No new package. `pgrowlocks` is a contrib extension of the pinned PostgreSQL test image.

## Validation
- [x] `make lint` passed: Ruff, `ruff format --check`, mypy strict (225 files), import-linter (4 contracts kept), `tsc` and ESLint.
- [x] `make test` passed: pytest 2873 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers. Vitest passed 25 files and 496 tests. The web build and `check:no-eval` passed.
- [x] `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- [x] `make precommit` passed (ruff and ruff-format).
- The packet adds 26 cases: 16 in `test_lock_order_board.py`, 7 in `test_lock_order_concurrency.py` and 3 in `test_lock_inventory.py`. The packet 038 operator tests pass with the moved helper.
- `test_lock_order_concurrency.py` ran 5 times in a row: 7 passed each time, about 10 seconds each.
- Mutation evidence (test plan): three temporary breaks of the application order each failed the new tests, and the code was restored. A task row lock before the column locks gave a real deadlock, `['40P01']`, that the write helper had retried silently.
- `make e2e-dev` did not run. The brief excluded it, and the packet changes no web code.
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `03fc40c` as the base.
- The checks ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`, and a worktree `web/node_modules`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Questions for David
1. Assignee add locks two `user` rows outside ID order (DEC-29.4, step 5).
   - Evidence: `test_assignee_add`. The `INSERT INTO task_assignment` checks the foreign keys `user_id` and `created_by`. PostgreSQL runs the checks in constraint trigger order, and each takes `FOR KEY SHARE` on its `user` row.
   - ARCHITECTURE.md 4.5 (C) says "in ID order within each table" for step 5.
   - Risk today: low. Only `lock_profiles()` takes `user` rows `FOR UPDATE`, and only the operator commands call it. They hold `disclosure_revision` `FOR UPDATE` first, so they never run beside an assignee add. The sign-in upsert, the role change and the suspension take `FOR NO KEY UPDATE`, which does not conflict.
   - Smallest fix: lock the actor and the assignee `FOR KEY SHARE` in one `ORDER BY id` statement before the insert, as `lock_existing_rows()` of packet 038 does.
   - Options: A, a small fix packet now. B, accept it and record a P note in ARCHITECTURE.md 4.5. We recommend A.
   - The test accepts exactly this one statement, so a fix packet makes it strict.

## Open Risks
- The recorder sees locks after each statement, not inside it. It reports a statement with no fixed order instead.
- The concurrency tests prove no deadlock for their interleavings only. The per-path order tests are the general proof.
- The inventory lists direct lock sites, not every caller of a helper. The per-path tests cover the callers.

## Follow-ups
- Next docs sync: record the N-002 Increment 2 evidence in 06-delivery-and-acceptance (GATE-I2) and in 07-decision-register (DEC-37.13, N-002 row). Also update `docs/reviews/gate-i2-evidence.md`.
- The AT-106 scenarios:
  - the project-link move: when its packet lands
  - the bulk team change (BK-01): Increment 3
  - the owner-only RAG change: Increment 4.
- Question 1: a fix packet for the assignee add, or a P note in ARCHITECTURE.md 4.5.
- ARCHITECTURE.md 4.5: possibly name the foreign key checks as step 5 locks.
