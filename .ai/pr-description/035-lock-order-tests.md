## Summary
- Gives the N-002 gate its Increment 2 evidence. Tests on real PostgreSQL 17 prove the DEC-29.4 lock order for the column and task row locks of packet 017.
- A new test recorder reads the row locks of each statement from PostgreSQL (`pgrowlocks`), with their modes. It also reads the column and outbox advisory keys. So it sees the implicit locks of an UPDATE or a foreign key check, and it can report a lock upgrade.
- Each write path that locks a board column or a task row has an exact lock list in the spec and a test. The paths are create, move, move out of Done, reorder, text edit, team change, assignee add and assignee remove. The reorder includes a respace and a rank repair.
- The team change of spec 025, section d3, rolls back its shared attempt after `FOR SHARE` alone. Then it takes `disclosure_revision` `FOR UPDATE` first, and then the project, the four new team columns and the task row.
- Concurrency tests run opposing writes in both request orders on the same column and task, with barriers or holds and no sleeps. No deadlock reaches the silent retry of the write helper, and each result is a serial result.
- An inventory test lists every statement in `api/src/pm` that locks a column or a task row, from the syntax tree. It is best effort.
- No application code changes. The assignee add has a known step 5 gap. AC9 holds it and moves to a fix packet (David, PM-40 A and PM-43 A, 2026-12-10).

## Round 3
- Codex reviewed `0509e32` and requested changes. David decided PM-43 A on 2026-12-10.
- AC2/AC9 split: AC2 covers every listed path except the assignee add, and is checked. AC9 holds the assignee add and moves to the fix packet. `validate_pr.py` has no form for a deferred criterion (see "Questions for David").
- Finding 2: `test_reorder_operational_on_project_board` records the revision `FOR SHARE` and the task row `FOR NO KEY UPDATE`, then the `409` and the rollback. The spec and the inventory list the path.
- Finding 4: every per-path test compares the full lock records, with the first mode of every lock.
- Finding 6: AC7 names only the call forms that the scan detects. The two documented limits stay outside AC7.
- Findings 3 and 5 are open risks, with a follow-up for finding 5.

## Round 2
- Codex reviewed `75164d9` and requested changes. David decided PM-40 A on 2026-12-10.
- Finding 1, the assignee add order: AC2 stayed open in round 2. `test_assignee_add` runs the full check and is `xfail(strict=True)`, reason "known gap, PM-40 A, separate fix packet". `test_assignee_add_known_gap` states the current behaviour and claims no order for the `user` rows.
- Finding 2: the recorder now accepts a multi-row lock only with a top-level ascending `ORDER BY` on the ID alone. `DESC`, another leading key and a sort inside a subquery are reported.
- Finding 3: the static inventory stays best effort. The two missed patterns are under "Open Risks".
- Finding 4: `test_reorder_respace` and `test_reorder_repair` run the rank writes of the reorder. Each has an unreadable card in the team column. The inventory maps both.
- Finding 5: the barrier tests start the second write only after the first one waits at the barrier. They assert the arrival order.
- The Markdown of the packet passes the STE sentence rules.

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
| Reorder | revision, project, one column, every task row of the column in one ascending `ORDER BY id` statement, outbox | `test_reorder` (2 boards), `test_reorder_against_move_on_one_column` |
| Reorder of an operational task on the project board | revision `FOR SHARE`, task `FOR NO KEY UPDATE`, then `409` and a rollback | `test_reorder_operational_on_project_board` |
| Reorder with a respace | as Reorder. The respace rewrites rows already held, also an unreadable card | `test_reorder_respace` |
| Reorder with a rank repair | as Reorder. The repair rewrites every key of the column, also of an unreadable card | `test_reorder_repair` |
| Text edit | revision, project, task, actor, outbox | `test_text_edit` |
| Team change | shared attempt: revision `FOR SHARE`, rollback. Second attempt: revision `FOR UPDATE`, project, 4 new team columns, task, new team and actor, outbox | `test_team_change` (2 cases), `test_move_against_team_change` |
| Assignee add (known gap, AC9) | revision, project, task, then the actor and assignee `user` rows in one statement with no fixed order, outbox | `test_assignee_add` (`xfail(strict=True)`), `test_assignee_add_known_gap` |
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
- [x] AC2: Every listed path except the assignee add records the locks of the spec on PostgreSQL 17, with the mode of every lock. They follow the DEC-29.4 steps and key order, with no upgrade (David, PM-43 A, 2026-12-10).
- [x] AC3: The team change rolls back its shared attempt after `FOR SHARE` alone. Its second attempt takes `FOR UPDATE` first, then the project, the four new team columns and the task. The increment takes no new lock.
- [x] AC4: The recorder fails a wrong step order, a falling key order and a column after a task. It also fails an upgrade, and a multi-row lock without a top-level ascending ID sort.
- [x] AC5: Barrier tests run two opposing moves across two columns and a reorder against a move, in both orders. The arrival order at the barrier is asserted. No database error reaches the retry, and the result is the serial result.
- [x] AC6: A move and a team change of the same task run in both orders. The second waits for a lock, no deadlock occurs, and each result is the serial result of its order.
- [x] AC7: The scan finds the call forms that the spec names, in `api/src/pm`. Each found site must be in its list with paths and tests. Its two documented limits stay outside AC7.
- [x] AC8: No application, migration or web change. `CHANGELOG.md`, the logs, the test plan and this draft describe the packet.
- [ ] AC9: The assignee add locks the actor and assignee `user` rows in ascending ID order. Not delivered by packet 035: it moves to the fix packet (David, PM-43 A, 2026-12-10).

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
- Round 3, on `71f1808` and the docs commit after it:
- [x] `make lint` passed: Ruff, `ruff format --check`, mypy strict (225 files), import-linter (4 contracts kept), `tsc` and ESLint.
- [x] `make test` passed: pytest 2880 passed, 1 xfailed and 0 skipped. Every Docker test ran on PostgreSQL 17 in testcontainers. The 1 xfail is `test_assignee_add` (AC9). Vitest passed 25 files and 496 tests. The web build and `check:no-eval` passed.
- [x] `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- [x] `make precommit` passed (ruff and ruff-format).
- The packet has 34 cases: 24 in `test_lock_order_board.py` (23 pass, 1 strict xfail), 7 in `test_lock_order_concurrency.py` and 3 in `test_lock_inventory.py`.
- `test_lock_order_concurrency.py` ran 5 times in a row: 7 passed each time, between 9.7 and 9.8 seconds.
- The full lock records with modes matched the spec for every path on the first run. No mode differed from the spec.
- `.github/scripts/validate_pr.py` fails on this draft, with the branch diff from `03fc40c` as the base. The two errors say that the PR body and the PR draft must check AC9. Every other check passes. See "Questions for David".
- Round 2 evidence still holds: the old recorder failed the `desc` and `subquery-sort` cases, and the skip-hidden-row mutation failed the respace and repair cases.
- `make e2e-dev` did not run. The brief excluded it, and the packet changes no web code.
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
1. `validate_pr.py` has no form for a criterion that a later packet delivers.
   - The validator reads every `- ACn:` line of the spec. It needs `- [x] ACn` in the PR body and in the draft. It accepts no "Deferred" or "Moved to" form.
   - So AC9 fails the validator. A checked AC9 claims work that this packet does not do, so the draft leaves it unchecked.
   - Options:
     - A: take the AC9 text out of this spec. The fix packet spec holds it as its own criterion, and this spec names it under "Follow-ups". The validator then passes.
     - B: a small CI packet teaches the validator one deferred form, for example `- [ ] AC9: Deferred to packet NNN`. CI files count as code, so this needs its own spec.
     - C: merge this PR with the validator check red.
   - We recommend A. It is one docs change, and the fix packet then owns its criterion.

## Open Risks
- Known gap (David, PM-40 A, 2026-12-10): the assignee add locks two `user` rows outside ID order, against ARCHITECTURE.md 4.5, step 5.
  - The `INSERT INTO task_assignment` checks the foreign keys `user_id` and `created_by` in constraint trigger order. Each check takes `FOR KEY SHARE` on its `user` row.
  - AC9 holds this path. It moves to the fix packet (David, PM-43 A, 2026-12-10).
  - The risk today is low. Only the operator commands take `user` rows `FOR UPDATE`, and they hold `disclosure_revision` `FOR UPDATE` first. The other `user` writes take `FOR NO KEY UPDATE`, which does not conflict.
- The static inventory is best effort (David, PM-40 A, 2026-12-10). It misses two patterns:
  - a second lock call of the same kind in a function that the list already holds
  - a row lock in SQL text, for example `text("SELECT ... FOR UPDATE")`.
- The recorder sees locks after each statement, not inside it. It reports a statement with no fixed order instead.
- The suffix check of the recorder is best effort (Codex finding 3, round 3). A trailing SQL comment with `ORDER BY <table>.id FOR ...` can fool it. No statement of `api/src/pm` has such a comment.
- The service concurrency tests release both writes at the barrier before the first contested lock (Codex finding 5, round 3). So a run can pass without real contention at the column lock. The per-path order tests and the adversarial deadlock test remain.
- The concurrency tests prove no deadlock for their interleavings only. The per-path order tests are the general proof.
- The inventory lists direct lock sites, not every caller of a helper. The per-path tests cover the callers.

## Follow-ups
- A separate small fix packet (David, PM-40 A, 2026-12-10). Before the `task_assignment` insert, it locks the actor and the assignee `user` rows `FOR KEY SHARE` in one statement with `ORDER BY id`. It removes the `xfail` mark of `test_assignee_add` and delivers AC9 (PM-43 A).
- Next docs sync: record the N-002 Increment 2 evidence in 06-delivery-and-acceptance (GATE-I2) and in 07-decision-register (DEC-37.13, N-002 row). Also update `docs/reviews/gate-i2-evidence.md`. Record PM-40 A in 07.
- The AT-106 scenarios:
  - the project-link move: when its packet lands
  - the bulk team change (BK-01): Increment 3
  - the owner-only RAG change: Increment 4.
- A hold at the first contested lock for the service concurrency tests (Codex finding 5). The first write then holds the column lock while the second write waits for it.
- ARCHITECTURE.md 4.5: possibly name the foreign key checks as step 5 locks.

## Review
- `75164d9` (Codex): changes requested. Findings 1 to 5. Round 2 fixes findings 2, 4 and 5. Findings 1 and 3 follow David's PM-40 A.
- `0509e32` (Codex): changes requested. Round 3 fixes findings 2, 4 and 6. Findings 3 and 5 are open risks. The AC2/AC9 split follows David's PM-43 A.
