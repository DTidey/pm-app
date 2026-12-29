# Packet 144: inbox query-plan test independent of table statistics

## 2026-12-29: the cause of the failure in CI run 52414600213

- The CI log needs a sign-in, so the plan text came from the brief. The check-run annotations hold only the exit code.
- A fresh container never gave the bad plan. The tables `task` and `project` then have no column statistics. The planner uses its defaults, and the index plan wins.
- The fixture `clean_identity` runs `TRUNCATE ... CASCADE`. In PostgreSQL 17 this resets `reltuples` to -1 and `relpages` to 0. It keeps the rows of `pg_statistic`.
- So the column statistics of `task` at the start of the plan test come from the last `ANALYZE` of `task`. In a full run, that is an autovacuum pass during an earlier test, at a random time.
- The page filter of `visible_tasks()` lets the planner pull out a condition on `task` alone: `project_id IS NOT NULL OR team_id = <Platform>`.
- Statistics from a state with many project-less tasks of another team make that condition look rare. The planner estimates 1 row of `task`, with a `BitmapOr` scan.
- For the join, the planner uses `n_distinct = -1` of `task.id`.
- For a table with `reltuples = -1`, the planner guesses a size of about 300 rows. So the join selectivity is about 1/300. Then 19,901 rows of `notification` become about 60 to 66 rows.
- With so few rows, a sort is cheaper than the backward index scan, and a sequential scan of `notification` feeds the hash join.

## 2026-12-29: how the reproduction was found

- These states all gave the good plan:
  - a fresh container
  - `ANALYZE` or `VACUUM` of `task` or `project` alone after the seed
  - `ANALYZE` of small tables before a `TRUNCATE`
  - the 20,000-task seed of `test_search_plans.py` before the test.
- The state that failed: 500 tasks with no project in the Data team, `ANALYZE task`, then a `TRUNCATE` or a `DELETE`. The plan matched the CI plan line for line:
  - `Bitmap Heap Scan on task (rows=1)`
  - `Seq Scan on project (rows=370)`
  - `Seq Scan on notification (rows=19901)` with the `read_at IS NULL` filter
  - a `Sort`.

## 2026-12-29: the fix

- One `ANALYZE` of every table of the page statement, after the seed. The statement lists the tables in `PLANNED_TABLES`.
- Options:
  - A plain `ANALYZE` of the whole database. It works, but it hides which tables matter, and it analyzes many unrelated tables. Rejected.
  - `ANALYZE task` only. It fixes the known case, but `project` and the grant tables keep stale statistics. Rejected.
  - The listed tables, with a check that the plan scans no other table. Chosen. A later join in the page statement then fails the test at once.
- The adversarial test uses a `DELETE` of the 500 tasks, not a `TRUNCATE` and a new access fixture. It is shorter and gives the same failing plan with the old setup.
- No planner setting changes. The brief forbids it. Also, such a test checks a plan that production never uses.

## 2026-12-29: the other plan tests

- A search for `EXPLAIN` and `_plan(` in `api/tests/` finds two files: `test_inbox_migration.py` and `test_search_plans.py`.
- The search plans read `project`, `task`, `project_access_grant` and `team`. The setup analyzed only `project` and `task`. This is the same gap, so the setup now analyzes all four.
- The search assertions depend on unique-index lookups and on the `LIKE` branches. Stale statistics of the two small tables are unlikely to change them. The change is a guard only. No failure of these tests is known.
