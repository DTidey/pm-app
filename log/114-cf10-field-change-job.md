# Packet 114: shorten the CF-10 job transaction

## 2026-12-25: the cause of each long step

- The lab: a new PostgreSQL 17.12 test container with TLS, at Alembic head `0015`, with FIX-02 at full size (seed 46). It used the loader of `api/tests/measure/database.py`. It never used `pm_app_dev` or `pm_app_demo`.
- The lab script replayed the job steps with the production functions on the owner role. Each scenario ran in a transaction that rolled back, after a `CHECKPOINT`. A `VACUUM (ANALYZE)` of `task` and `activity` followed each scenario.
- `auto_explain` logged each statement with `ANALYZE`, `BUFFERS`, `WAL`, timing and triggers. The test plan holds the key lines.
- The activity step was not "batches". psycopg `executemany` sent 50,000 single-row `INSERT` statements. The server log held 50,000 plans of `INSERT ... VALUES ($1, ..., $7)`. The packet 112 sampler confirms it: a new `INSERT` start every 21 to 46 ms.
- The value `UPDATE` is already one set-based statement over `unnest()`. The join takes 230 ms. The rest is the `Update` node: 673,000 WAL records (13.5 for each row) and 171 MB of WAL.
- `custom_values` is in a GIN index, so no update of it can be HOT. Each row version needs an entry in all five task indexes.

## 2026-12-25: why only the activity step changes

- The activity step was the largest step inside the limits of the brief. One `INSERT ... SELECT` over `unnest()` replaces 50,000 statements.
- The value `UPDATE` needs an index change to get shorter. GIN costs 1.1 s, and the three other btrees about 0.45 s. The brief forbids an index change, so the test plan gives it as a proposal.
- A mapping in SQL is not worth it. The Python mapping took 15 ms, and SQL adds a second form of each mapping rule. The brief named it as an example only.
- `SET LOCAL gin_pending_list_limit` is a setting, not an index change. It saved 0.7 s in the lab. It is still rejected:
  - Another session then finds a pending list above its own 4 MB limit and runs the clean-up. That session can be a user edit.
  - Every GIN search reads the whole pending list until the clean-up.
- `SET LOCAL work_mem` for the sort of the `unnest()` join saves at most about 20 ms. Not worth a new setting.
- A combined lock step and `UPDATE` in one statement keeps both row writes, and the lock order then depends on the plan. Rejected.

## 2026-12-25: the JSON of the details

- The former form bound each `details` dict through the SQLAlchemy JSONB type. The engine has no `json_serializer`, so the type used `json.dumps`.
- The new form sends `json.dumps` text and casts it to `jsonb`. `jsonb` stores a canonical value, so key order and spaces do not matter.
- `test_same_rows_as_the_former_form` compares the two forms row by row with unicode, quotes, a backslash, a JSON null, a fraction and a large integer.
- Against the `service.py` of main (`db2de8c`), only the statement-shape asserts failed. The row equality and the three job content tests passed on both. So the content did not change.

## 2026-12-25: the before measurement

- Packet 112 recorded its run at 09:27 UTC. The host load differs between days, so this packet measured main again on the same host, just before the after run.
- The before run used a copy of the `api/` tree of main (`db2de8c`, `git archive`) with the same venv. The after run used `make measure-fields` in the worktree.
