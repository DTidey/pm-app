## Summary

- Spec: `docs/specs/144-inbox-plan-stats.md`
- Test plan: `docs/test-plans/144-inbox-plan-stats.md`
- PR draft: `.ai/pr-description/144-inbox-plan-stats.md`
- The test `test_inbox_migration.py::test_page_uses_the_recipient_index` failed once for `[unread]` and `[all]` in `CI` run 52414600213, attempt 1 (PR #207). The rerun passed.
- Cause: the setup analyzed only `notification` and `activity`. The page also reads `task`, `project`, `project_access_grant`, `team` and `"user"`.
  - The fixture `TRUNCATE` keeps the column statistics of earlier tests. Autovacuum analyzes `task` at random times.
  - Stale statistics with many project-less tasks of another team make the task filter look like 1 row. The join estimate then falls to about 60 rows, and a sort looks cheaper than the index.
- Fixed: one `ANALYZE` of every table of the page statement after the seed. The plan test also fails when a plan scans a table outside that list.
- The hypothesis of the brief is confirmed. The failure is in the test setup, not in the product or the index.

## Changes

- File `api/tests/test_inbox_migration.py`:
  - `_seed()` analyzes every table in the new tuple `PLANNED_TABLES`.
  - The checks move to `_check_page_plans()`, which also checks the scanned tables with `_planned_tables()`.
  - New test `test_page_plan_ignores_stale_task_statistics` (2 cases): it plants the stale `task` statistics of the CI failure first.
  - New test `test_planned_tables_reads_every_scan_shape`.
- File `api/tests/test_search_plans.py`: the setup analyzes `project`, `task`, `project_access_grant` and `team`. This is the same gap, and no failure of it is known.
- Packet documents: spec, test plan, this draft, `log/144-inbox-plan-stats.md` and the changelog fragment.

## Tests

- Reproduction with a temporary test file, not committed:
  - A fresh container, `ANALYZE` or `VACUUM` of single tables and the search seed first all gave the good plan.
  - Stale state: 500 tasks with no project in the Data team, `ANALYZE task`, then `TRUNCATE` or `DELETE`.
  - In that state, the old setup failed 4 of 4 plans with the CI plan. The new setup passed 4 of 4.
- A run of the committed file with the old two `ANALYZE` lines: both cases of the new adversarial test failed. Their plans had `Bitmap Heap Scan on task (rows=1)` and a `Sort`. With the new setup, all 13 tests of the file passed.
- Repeat run of both changed files: refer to "Checks".

## Acceptance criteria

- [x] AC1: The setup of the inbox plan test runs `ANALYZE` on every table that the page statement reads. These are `notification`, `activity`, `task`, `project`, `project_access_grant`, `team` and `"user"`.
- [x] AC2: The inbox plan test fails when a plan scans a table that is not in that list.
- [x] AC3: A new adversarial test plants stale column statistics on `task` before the seed and makes the same checks. It fails with the old setup and passes with the new setup.
- [x] AC4: The inbox plan tests keep every assertion of AC7 of spec 031. These are the backward index scan on `ix_notification_recipient`, no `Sort`, no sequential scan of `notification` and the cursor seek in the index condition.
- [x] AC5: The setup of the search plan test runs `ANALYZE` on every table that its plans read. These are `project`, `task`, `project_access_grant` and `team`. Its assertions do not change.
- [x] AC6: No product code, migration, index, planner setting or retry changes.
- [x] AC7: The two changed test files pass 30 times in a row.

## Security review

- No meaningful security impact. Only test code and documents change.
- The `ANALYZE` statement joins fixed table names from the test module. No input reaches it.

## Items for the approver

- The CI log needs a sign-in, so the plan text came from the brief. The reproduced plan matches it:
  - the bitmap scan of `task` with 1 row and `project` with 370 rows
  - the sequential scan of `notification` with 19,901 rows
  - a hash join estimate of about 60 rows, against 66 in CI.
- The exact earlier test that left the stale `task` statistics in CI is not known. Any test that leaves many project-less tasks of another team before an autovacuum pass can do it. The fix does not depend on which test it was.
- The new plan check fails loudly when a later packet adds a join to the inbox page. That packet then adds the table to `PLANNED_TABLES`.

## Not in this PR (Follow-ups)

- No other plan test in `api/tests/` has this gap. The search for `EXPLAIN` and `_plan(` finds only the two changed files.
- The packet 033 and packet 112 measurement scripts are outside `api/tests/` and outside this packet.

## Checks

- Repeat run, `test_inbox_migration.py` and `test_search_plans.py` in a shell loop: passed 30 of 30 in a row, each run on a new PostgreSQL container
- Lint, `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- Tests, `make test`: passed. pytest 5477 tests in 1,513 seconds, Vitest 1584 tests in 81 files, the build and the no-eval check
- Security, `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- Changelog, `make changelog-check`: passed
- PR validator, `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
