# Inbox query-plan test independent of table statistics

**Spec file:** `docs/specs/144-inbox-plan-stats.md`  
**Spec slug:** inbox-plan-stats  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-29

## Problem statement
- The test `api/tests/test_inbox_migration.py::test_page_uses_the_recipient_index` failed once for `[unread]` and `[all]`. This was in `CI` run 52414600213, attempt 1 (PR #207, head `5e9798d`). The rerun passed.
- PR #207 changed only E2E tests and documents. The test passed in 59 of the last 60 `CI` runs.
- The failing plan sorted the page and read `notification` in sequence. AC7 of spec 031 forbids both.
- Goal: make every estimate of the plan independent of the statistics that earlier tests and autovacuum leave behind. Keep every assertion of AC7 of spec 031.
- Expected outcome: the plan test gives the same result in every run.

## Cause
- The test setup `_seed()` ran `ANALYZE` only on `notification` and `activity`. The page statement also reads `task`, `project`, `project_access_grant`, `team` and `"user"`.
- The fixture `clean_identity` empties the tables with `TRUNCATE ... CASCADE` before each test. After a `TRUNCATE`, PostgreSQL 17 keeps the column statistics in `pg_statistic`. It resets only the table size estimate.
- Earlier tests insert many tasks. Autovacuum analyzes `task` at times that depend on the speed of the runner. So the column statistics of `task` at the start of the plan test are random.
- The page filter of `visible_tasks()` gives the planner a condition on `task` alone: `project_id IS NOT NULL OR team_id = <Platform>`. The planner estimates it from these column statistics.
- With statistics where most tasks have no project and belong to another team, the planner estimates 1 row of `task`. Then it estimates that the join with `notification` keeps about 1 row in 300.
- The planner then chose a hash join, a sort of about 60 rows and a sequential scan of `notification`. This is the plan of the CI failure.
- The hypothesis of the brief is confirmed. The missing `ANALYZE` of the other tables is the cause, and the stale statistics of `task` decide the plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| NT-03 | C | docs/requirements/01-work-management.md | Newest first: the plan test of the inbox page (AC7 of spec 031) keeps every check and no longer depends on table statistics. |
| FND-01 | C | docs/requirements/01-work-management.md | The search plan test of spec 037 analyzes every table that its plans read. Its checks do not change. |

This packet changes no requirement, no ADR, no decision and no review record. The document 06 names no acceptance test for the query plans. This packet maps no new AT.

## Scope
In scope:
- File `api/tests/test_inbox_migration.py`: the setup `_seed()`, the list `PLANNED_TABLES`, the helpers `_planned_tables()`, `_stale_task_statistics()` and `_check_page_plans()`, and the new tests.
- File `api/tests/test_search_plans.py`: the `ANALYZE` statement of its `_seed()`.
- The packet documents.

Out of scope / non-goals:
- Product code in `api/src/` and `web/`.
- Migrations and indexes.
- Planner settings in tests, for example `enable_seqscan` or cost settings.
- Weaker assertions and retries.
- Requirements, ADRs, decisions and review records.

## Assumptions
- An `ANALYZE` reads all rows of a table with 30,000 rows or fewer. The tables of the page statement are smaller than that, except `activity`. For `activity`, the sample holds the two actions of the seed in a stable ratio.
- A plain `ANALYZE` of a table replaces its old column statistics.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected: only the test modules above.
  - The tuple `PLANNED_TABLES` lists every table that the inbox page statement reads.
  - The setup `_seed()` runs one `ANALYZE` of all tables in `PLANNED_TABLES`.
  - The helper `_planned_tables(plan)` returns the tables that a plan scans.
  - The helper `_stale_task_statistics(world)` adds 500 tasks with no project in the Data team, analyzes `task` and deletes the 500 tasks.
  - The helper `_check_page_plans(world, state)` holds the checks of `test_page_uses_the_recipient_index`.
- CLI entry points (if any): none.

### Inputs / outputs
- The inbox plan tests seed the same rows as before. After the seed, the planner has statistics for every table of the page.
- The search plan test analyzes `project`, `task`, `project_access_grant` and `team` after its seed.

### Examples
```python
await run(world.engine, f"ANALYZE {', '.join(PLANNED_TABLES)}")
```

## Acceptance criteria
- AC1: The setup of the inbox plan test runs `ANALYZE` on every table that the page statement reads. These are `notification`, `activity`, `task`, `project`, `project_access_grant`, `team` and `"user"`.
- AC2: The inbox plan test fails when a plan scans a table that is not in that list.
- AC3: A new adversarial test plants stale column statistics on `task` before the seed and makes the same checks. It fails with the old setup and passes with the new setup.
- AC4: The inbox plan tests keep every assertion of AC7 of spec 031. These are the backward index scan on `ix_notification_recipient`, no `Sort`, no sequential scan of `notification` and the cursor seek in the index condition.
- AC5: The setup of the search plan test runs `ANALYZE` on every table that its plans read. These are `project`, `task`, `project_access_grant` and `team`. Its assertions do not change.
- AC6: No product code, migration, index, planner setting or retry changes.
- AC7: The two changed test files pass 30 times in a row.

## Security considerations
- Auth/authz impact: none. Only test code changes.
- Input handling or injection risk: none. The `ANALYZE` statement joins fixed table names from the test module.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The tests use a throwaway PostgreSQL container.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No package changes.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- A test before the plan test leaves column statistics on `task` or `project`: the `ANALYZE` after the seed replaces them.
- Autovacuum analyzes a table between the seed and the plan: it reads the same rows, so the statistics stay the same.
- A later packet adds a join to the page statement: the plan test fails at once with a table outside `PLANNED_TABLES`. It does not fail at random.
- A `Bitmap Index Scan on <index>` line names an index, not a table. The helper `_planned_tables()` skips it.

## Test guidance
- AC1 -> `test_page_uses_the_recipient_index` (the setup) and review of the diff.
- AC2 -> `_check_page_plans()` and `test_planned_tables_reads_every_scan_shape`.
- AC3 -> `test_page_plan_ignores_stale_task_statistics`, and the run with the old setup in the test plan.
- AC4 -> `test_page_uses_the_recipient_index` and `test_page_plan_ignores_stale_task_statistics`.
- AC5 -> `test_search_plans.py`, all tests.
- AC6 -> review of the diff.
- AC7 -> the repeat run in the test plan.

## Decision log
- 2026-12-29: one `ANALYZE` of the listed tables, not a plain `ANALYZE` of the database. The list shows which tables the plan reads, and the plan check keeps the list correct.
- 2026-12-29: the adversarial test uses `DELETE`, not `TRUNCATE` and a new access fixture. Both plant the same stale statistics, and both gave the failing plan with the old setup.
- 2026-12-29: the search plan test gets the same kind of change. No failure of it is known, so this is a guard only.
