# Test Plan: fix02-generator

Path: `docs/test-plans/046-fix02-generator.md`

Spec: `docs/specs/046-fix02-generator.md`

## What changed
- `api/src/pm/operator/scale/` (new): the generator of the FIX-02 scale profile, the loader and the command code.
- `api/src/pm/operator/__main__.py`: the new command `fixture-scale`.
- `deploy/app/entrypoint.sh`: the image entry point dispatches `fixture-scale`.
- `tests/test_entrypoint.py`: one more case of `test_operator_commands`, `fixture-scale` with arguments.
- `api/tests/test_scale_profile.py` (new): tests of the generated rows in memory. No database.
- `api/tests/test_scale_load.py` (new): tests of the command and the loaded rows on PostgreSQL 17 in testcontainers.
- No route, API answer, live code, web code or migration changes.

## How the tests run
- `test_scale_profile.py` calls `generate()` directly. It runs without Docker.
- `test_scale_load.py` runs `python -m pm.operator fixture-scale` in-process, through `main()`. It uses the identity database of the packet 007 tests, at the Alembic head, with the migration (owner) role.
  - The fixture `scale_env` uses `clean_identity`, so the tables are empty first. It empties them again afterwards.
  - The tests use divisor 10 and the reference time `2026-12-12T00:00:00+00:00`.
  - Async tests call `main()` in a thread, because `main()` runs its own event loop.
- `test_full_size_run` loads the full profile. It takes about 11 seconds, so it is part of the default run.
- `test_expected_counts_match_selectors` compares the counts that the generator computes in plain Python (`access.py`) with the production selectors `visible_projects()` and `visible_tasks()`. The generator never calls the selectors (FIX-03).
- `test_assignees_are_eligible` checks the creator and the assignees of every 10th task with the production selector `eligible_assignees()`.
- `test_database_digest_repeats` compares an MD5 value of the text of every row of each table, in sorted order, after two loads of the same seed.
- Round 2: the seed-range tests call `generate_people()`, `generate_projects()` and `plan_tasks()` directly, for seeds 0-49. They skip the text and the rows, so they stay fast.
- Round 2: `test_load_blocks_concurrent_insert` holds an open load transaction after `prepare_load()`. A second connection sets `lock_timeout` to 500 ms and inserts. The insert fails with a lock timeout, so it waits for the load. After the rollback, the same insert succeeds.
- Round 2: `test_failure_after_copy_rolls_back` replaces `publish` in `load.py` with a function that raises `OSError`. That step runs after `COPY`, the sequence restart and `ANALYZE`.
- Round 2: `HISTORY_MISMATCHES` in `test_scale_load.py` counts two kinds of task:
  - a task without exactly one creation event
  - a task whose creation event has another actor or other details than the task row. The test deletes one creation event and expects one mismatch.
- Round 3: `test_command_refuses_busy_database` holds an open transaction with an insert into `"user"`, so it holds ROW EXCLUSIVE on that table. The command then refuses as busy, at once.
- Round 3: `test_command_refuses_wrong_schema` creates a new database in the test container for each case and drops it afterwards. It migrates the database to the case revision with Alembic, then damages it with SQL.
- Round 3: the board order tests use three views. The default view hides archived tasks and Done tasks outside the KX-05 window. The expanded view hides archived tasks. The third view holds all tasks.
- Round 3: `test_largest_board_has_every_home_team` runs `_place()` with a stub `random.Random` whose `choice()` always returns the first candidate.
- Round 3, test first: the new order and home team tests failed on the round 2 generator. The failures were seed 46 at divisor 10 and the stub draw. They pass on the round 3 generator.
- Round 4: `test_load_runs_at_read_committed` migrates a fresh database and sets its `default_transaction_isolation` to `serializable`. It wraps `prepare_load` in `command.py` and reads `SHOW transaction_isolation` inside the load. The value is `read committed`.
- Round 4: `test_command_refuses_wrong_schema` has two more cases. One drops `outbox_pos`, and one deletes the `disclosure_revision` row. Both refuse, and `user` and `outbox` stay empty.
- Round 4: `test_digest_covers_the_workload_list` sets the round 3 workload list. The rows of seed 46 are the same, and the digest differs.
- Round 4, test first: the new workload, outbox and revision row tests and the isolation test failed on the round 3 tip. The revision row case exited with `0`. The outbox case gave `failed (ProgrammingError)`. The isolation inside the load was `serializable`.
- Round 5: `test_revision_row_deleted_while_load_waits` uses two connections. The first holds the `disclosure_revision` row `FOR UPDATE`. The command runs in a thread and waits for that lock, as `pg_stat_activity` shows. Then the first connection deletes the row and commits. The command refuses with exit status 1. No table, outbox row or revision changes. The test puts the row back afterwards.
- Round 5: `test_command_checks_names_with_colons` creates the table `"p046\:odd"` with one row and the empty table `"p046:odd"`. The setup uses `exec_driver_sql`, so `text()` does not change the names. The command refuses and names `public.p046\:odd`.
- Round 5: `test_command_loads_and_prints` checks all 30 workload lines in order, and the split of 20 Contributors and 10 Portfolio viewers.
- Round 5, test first: the two new tests failed on the round 4 tip. In both, the command exited with `0`.
- The pinned digest in `test_scale_profile.py` belongs to generator version 4. A change of the generated rows or of the workload list needs a new `GENERATOR_VERSION` and a new pinned value.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `test_scale_profile.py::test_full_profile_counts`, `test_scale_load.py::test_full_size_run` |
| AC2 | `test_scale_profile.py`: `test_scaled_profile_counts`, `test_class_shares_are_exact`, `test_structure_classes`, `test_divisor_100_keeps_classes`. `test_scale_load.py::test_command_loads_and_prints` |
| AC3 | `test_scale_profile.py`: `test_digest_is_deterministic` (pinned digest), `test_digest_changes` (5 cases), `test_digest_covers_the_workload_list`, `test_reference_time_zone_is_normalised`. `test_scale_load.py::test_database_digest_repeats` |
| AC4 | `test_scale_load.py::test_failure_after_copy_rolls_back`. `test_scale_profile.py`: `test_ids_are_uuid7_and_unique`, `test_times_before_reference`, `test_reference_time_needs_a_zone`. `test_scale_load.py`: `test_history_matches_rows`, `test_assignees_are_eligible`, `test_failed_load_writes_nothing` |
| AC5 | `test_scale_profile.py`: `test_largest_board_has_every_home_team`, `test_largest_board_in_memory`, `test_largest_board_at_every_seed` (2 divisors, seeds 0-49 and 8). `test_scale_load.py::test_largest_board` |
| AC6 | `test_scale_load.py::test_board_orders_differ` (three views), `test_scale_profile.py::test_board_orders_differ_at_every_seed` (three views, 2 divisors, seeds 0-49 and 46) |
| AC7 | `test_scale_profile.py`: `test_denied_paths_exist`, `test_workload_accounts`, `test_denied_paths_at_every_seed`, `test_workload_writers_on_largest_board_at_every_seed`. `test_scale_load.py`: `test_expected_counts_match_selectors`, `test_workload_writers_on_largest_board` (seed 48) |
| AC8 | `test_scale_load.py::test_command_loads_and_prints`. `tests/test_entrypoint.py`: `test_operator_commands[fixture-scale]`, `test_every_operator_command_is_dispatched` |
| AC9 | `test_scale_load.py`: `test_command_refuses_busy_database`, `test_command_refuses_wrong_schema` (no Alembic tables, revision 0002, a missing table, a missing sequence, another schema, no `outbox_pos`, no `disclosure_revision` row), `test_load_runs_at_read_committed`, `test_revision_row_deleted_while_load_waits`, `test_command_checks_names_with_colons`, `test_load_blocks_concurrent_insert`, `test_command_refuses_other_schema`, `test_command_refuses_non_empty`, `test_command_refuses_one_login_request`, `test_command_refuses_old_schema`, `test_command_refuses_production`, `test_command_refuses_dev_database` (2 cases), `test_command_rejects_invalid_input` (3 cases). `test_scale_profile.py`: `test_refuse_dev_database` (3 cases), `test_other_database_names_pass`, the argument tests |
| AC10 | Review of `README.md`, `CHANGELOG.md`, `log/changelog-2026-12-12.md` and the PR draft. `.github/scripts/validate_pr.py` |

## Adversarial cases
Beyond the edge cases of the spec:
- `test_command_refuses_one_login_request`: one sign-in request row is enough to refuse the load.
- `test_failed_load_writes_nothing`: a title of three spaces in the last task row breaks `ck_task_title`. The whole load rolls back, and the disclosure revision does not change.
- `test_refuse_dev_database`: `pm_app_dev` in upper case and in a `dbname` query parameter. `test_other_database_names_pass`: `pm_app_dev_scale` is a different name and passes.
- `test_seed_argument_rejects`: an Arabic-Indic digit, a negative value, a fraction and an empty value.
- `test_digest_changes`: one second more of reference time, another issuer and another divisor each change the digest. `test_reference_time_zone_is_normalised`: the same instant in another time zone gives the same rows.
- Round 2: `test_load_blocks_concurrent_insert` inserts into `login_request` and into `"user"` while the load is open. A plain read of `login_request` does not wait.
- Round 2: `test_command_refuses_other_schema`: one row in `p046_extra.notes`, outside the current schema, refuses the load.
- Round 2: `test_failure_after_copy_rolls_back`: a failure after `COPY` keeps the two display number sequences at their start values.
- Round 3: `test_command_refuses_wrong_schema` with a database whose search path names an empty schema. The tables exist, but not where the command looks.
- Round 3: `test_command_refuses_busy_database` checks that the command does not wait for the lock.
- Round 4: `test_load_runs_at_read_committed` with a server default of `serializable`. Only the explicit level of the command gives `read committed`.
- Round 4: `test_command_refuses_wrong_schema` without the `disclosure_revision` row. The table exists, so only the row check finds the gap.
- Round 4: `test_digest_covers_the_workload_list`: the same rows with another workload list give another digest.
- Round 5: `test_revision_row_deleted_while_load_waits`: the row goes away during the lock wait, after every earlier check passed.
- Round 5: `test_command_checks_names_with_colons`: two table names that `text()` makes equal.
- `test_command_refuses_dev_database`: the URL names a host that does not exist, so a connection attempt gives another message. The test proves that the command refuses before it connects.

## Mapping to the acceptance tests in 06
- AT-32 (C / P, representative workload): this packet supplies the dataset and the 30 workload accounts. It runs no workload. The execution state of AT-32 stays Not run (TEST-01).
- AT-130 (C, live-update metric): packet 033 measures it at the AT-32 workload on this dataset. Not run.
- AT-131 (C / P, performance mix): the dataset part for the tables on `main` only. Dashboards, reports and custom fields do not exist yet. Not run.
- No other AT applies. The tests of this packet are fixture checks (FIX-02, FIX-03), not acceptance cases.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_scale_profile.py api/tests/test_scale_load.py -q
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make precommit
```
