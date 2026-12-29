# Test Plan: inbox-plan-stats

Path: `docs/test-plans/144-inbox-plan-stats.md`

## What changed
- File `api/tests/test_inbox_migration.py`:
  - The setup `_seed()` runs one `ANALYZE` of every table in `PLANNED_TABLES`. Before, it analyzed only `notification` and `activity`.
  - The checks of `test_page_uses_the_recipient_index` move to the helper `_check_page_plans()`. The helper also checks that each plan scans only tables in `PLANNED_TABLES`.
  - The new test `test_page_plan_ignores_stale_task_statistics` plants stale statistics on `task` first.
  - The new test `test_planned_tables_reads_every_scan_shape` checks the helper `_planned_tables()`.
- File `api/tests/test_search_plans.py`: the setup analyzes `project`, `task`, `project_access_grant` and `team` in one statement.
- No product code, no planner setting, no retry and no weaker assertion.

## Acceptance tests (06)
The document 06 names no acceptance test for the query plans. Spec 031 maps AC7 to NT-01 to NT-03 directly, and spec 037 maps the search plans to FND-01. This packet maps no new AT.

| Requirement | Part | Level | Test |
|---|---|---|---|
| NT-03 (C) | Newest first, served by `ix_notification_recipient` (AC7 of spec 031) | pytest, PostgreSQL 17 | `test_inbox_migration.py::test_page_uses_the_recipient_index` (2 cases), `::test_page_plan_ignores_stale_task_statistics` (2 cases) |
| FND-01 (C) | Indexed display-ID search (AC8 of spec 037) | pytest, PostgreSQL 17 | `test_search_plans.py`, all tests |

## Acceptance criteria coverage
- AC1: `_seed()` runs `ANALYZE` of `PLANNED_TABLES`. Both cases of `test_page_uses_the_recipient_index` pass.
- AC2: `_check_page_plans()` asserts `_planned_tables(plan) <= set(PLANNED_TABLES)` for each plan. `test_planned_tables_reads_every_scan_shape` checks the helper on each scan shape of the page plans.
- AC3: `test_page_plan_ignores_stale_task_statistics` (2 cases). The run with the old setup is below.
- AC4: `_check_page_plans()` keeps the four checks of AC7 of spec 031 without change.
- AC5: `test_search_plans.py` passes. Its assertions do not change.
- AC6: the diff changes only the two test files and the packet documents.
- AC7: the repeat run below.

## Adversarial cases
- Stale column statistics on `task` from 500 tasks with no project in another team (the new test). This is the state of the CI failure.
- A plan that scans a table outside `PLANNED_TABLES`, for example after a new join in the page statement. The plan check fails with the plan in the message.
- A `Bitmap Index Scan on <index>` line. The helper `_planned_tables()` must not read the index name as a table (the helper test).
- A table named `"user"`, with quotes in the plan. The helper keeps the quotes, as `PLANNED_TABLES` does (the helper test).

## Reproduction of the CI failure
The reproduction used a temporary test file in `api/tests/`. It was not committed.
- Without stale statistics, all states passed. These were a fresh container, `ANALYZE` or `VACUUM` of `task` or `project` alone, and the search seed before the test.
- Stale statistics on `task`: 500 tasks with no project in the Data team, `ANALYZE task`, then `TRUNCATE` and a new access fixture. With the old setup, all 4 plans failed. The plan matched the CI log:
  - `Bitmap Heap Scan on task (rows=1)` with a `BitmapOr` of `project_id IS NOT NULL` and `team_id = <Platform>`
  - `Seq Scan on project (rows=370)`
  - `Hash Join (notification.task_id = task.id)` with an estimate of 60 rows
  - `Sort` and `Seq Scan on notification (rows=19901)`.
- The same state with the new `ANALYZE` after the seed: all 4 plans passed.
- A `DELETE` of the 500 tasks, not a `TRUNCATE`, leaves the same stale statistics. The old setup failed 4 of 4, and the new setup passed 4 of 4.

## Old setup against the new test
- The committed test file was run with the old two `ANALYZE` lines in `_seed()`. Both cases of `test_page_plan_ignores_stale_task_statistics` failed with `Bitmap Heap Scan on task (rows=1)` and a `Sort`. The other 11 tests passed.
- With the new setup, all 13 tests of the file passed.

## Repeat run
- A shell loop ran `uv run --no-sync pytest api/tests/test_inbox_migration.py api/tests/test_search_plans.py` 30 times in a row. Each run started a new PostgreSQL container.
- Result: 30 of 30 runs passed.
