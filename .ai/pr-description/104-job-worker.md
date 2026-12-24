## Summary

- Spec: `docs/specs/104-job-worker.md`
- Test plan: `docs/test-plans/104-job-worker.md`
- PR draft: `.ai/pr-description/104-job-worker.md`
- Build plan row I3-18 of spec 065 (David, PM-302 A and PM-305 A): the job worker foundation of ADR-0008 (DEC-52.1, DEC-52.2).
- A new `worker` service runs one Procrastinate worker process on the `default` queue, as the runtime role, with the outbox relay jobs consumer.
- Migration `0014` adds the frozen Procrastinate 3.12.0 schema, the relay tables and the runtime grants.
- The outbox purge keeps the rows after the jobs consumer cursor. A periodic stalled-job task checks the attempt budget.
- No job kind is registered. The relay passes over every event type. I3-19 adds the CF-10 job.

## Changes

- `pyproject.toml`, `uv.lock`: `procrastinate==3.12.0` moves from the `spike` group to the runtime dependencies. The `spike` group is removed.
- `api/src/pm/db/migrations/versions/0014_job_worker.py` and `0014_procrastinate_3_12_0_schema.sql` (new): the migration and the frozen schema file.
- `api/src/pm/db/tables.py`, `api/src/pm/db/migrations/env.py`: the relay tables join the metadata. The `include_name` hook leaves the `procrastinate_` tables out of autogenerate.
- `api/src/pm/worker/` (new):
  - `app.py`: the Procrastinate app and its pool from `RuntimeSettings`
  - `models.py`: `outbox_relay_progress` and `outbox_job_effect`
  - `relay.py`: the jobs consumer, one active relay through an advisory lock, `LISTEN outbox` and a 1-second poll. Any failure is logged by class name and retried after 1 second
  - `stalled.py`: the periodic stalled-job task with the budget check
  - `runner.py` and `__main__.py`: the process. `run()` stops the worker and raises `RelayStopped` when the relay task ends, so the process exits non-zero
- `api/src/pm/live/purge.py`: `purge_outbox()` keeps the rows after the `jobs` cursor.
- `deploy/compose/compose.yaml`: the `worker` service in `prod` and `dev`.
- `deploy/app/entrypoint.sh`: the `worker` command. It refuses the migration URL.
- `Makefile`, `README.md`, `spikes/adr-0008/README.md`: the spike targets run without `--group spike`.
- `README.md`: the manual runtime grants of `0014`, as the grant test of packet 008 asks.

## Tests

- `api/tests/test_worker_migration.py` (new): exact grants on tables, sequences and functions. The frozen file, the head, upgrade, downgrade and upgrade. The injected failure and the runtime role limits.
- `api/tests/test_worker_relay.py` (new): one job per event, no job kind, the three crash points and the replayed event. Concurrent relays, a gap, the batch limit, an unknown task and the cursor start.
  - `test_relay_loop_retries_a_failing_batch` (3 cases): a missing task, bad arguments and a `ConnectorException` each log, keep the cursor and retry the batch.
  - `test_single_active_relay`: the second relay waits on the advisory lock, creates no job, and takes over when the first stops.
- `api/tests/test_worker_stalled.py` (new): the budget of runs 1, 2 and 3, and a job that always stalls. A live worker, an unbounded or unknown task and another queue.
- `api/tests/test_worker_startup.py` (new): the worker against a test container database, the libpq URL, the TLS check, no API dependency on the worker.
  - `test_relay_end_stops_the_worker` (2 cases) and `test_entry_point_exits_non_zero`: a relay end stops the worker and the process.
- `api/tests/test_outbox_purge_cursor.py` (new): the cursor rule, the rule without a cursor, another consumer name.
- `api/tests/worker_support.py` (new): the test job with a budget of 3 runs, and helpers.
- Changed: `test_migration_metadata.py`, `test_database.py`, `test_assignee_replaced_migration.py`, `tests/test_spike_isolation.py`, `test_repo_config.py`, `test_compose_config.py` and `test_entrypoint.py`.
- Inventories: `api/tests/test_lock_inventory.py` lists the two relay lock sites as "other table". `tests/test_e2e_runner.py` and `tests/test_container_image.py` know the `worker` service and command.

## Acceptance criteria

- [x] AC1: `pyproject.toml` lists `procrastinate==3.12.0` in the runtime dependencies and has no `spike` group. `uv.lock` agrees. The spike targets run without a dependency group.
- [x] AC2: Migration `0014` runs the frozen 3.12.0 `schema.sql` in the migration transaction and creates the two relay tables. The runtime role gets exactly the grants of the spec 065 `0014` row. The downgrade removes every `procrastinate_` object and the relay tables. A failure after the schema statements and before the revision update rolls back the whole migration, no `procrastinate_` object remains, and a second run succeeds.
- [x] AC3: The worker connects as the runtime role with the API settings and no new secret. Against a test container database, it registers one worker on the `default` queue, runs the periodic stalled-job task and unregisters at stop. If the relay task ends, the worker stops and the process exits with a non-zero status.
- [x] AC4: The relay creates each job of an event and advances its cursor in one transaction, with the guard row. A crash before the job insert, after it, or before the cursor update leaves no job and the old cursor. The next batch then creates exactly one job for each event. A replayed event creates no second job. With no registered job kind, the relay passes over every event type. The relay logs the error class of any failed batch and retries the batch after 1 second. One relay is active at a time.
- [x] AC5: The stalled-job task retries a stalled `default` job below its budget and fails it at the budget. A job that stalls on every run ends `failed` after its budget.
- [x] AC6: `purge_outbox()` keeps every row after the jobs consumer cursor. Without the cursor row, the 24-hour rule alone applies. The purges stay in the API process.
- [x] AC7: The API does not depend on the worker. No API module imports the worker package, except the migration table registry and the outbox purge. No Compose service depends on the worker.
- [x] AC8: Compose has one `worker` service on the application image in `prod` and `dev`, with the runtime URL only. The image entry point runs `python -m pm.worker` for `worker` and refuses the migration URL. `make e2e-dev` starts the service.

## Security review

- The worker uses the runtime role and `PM_DATABASE_URL`, with the API checks. No new role, setting or secret. The entry point refuses the migration URL (OI-12).
- New runtime grants cover the four Procrastinate tables, their sequences and functions, and the two relay tables. The runtime role cannot drop or empty a job table, change a guard row or delete the cursor.
- The migration runs a frozen file of the pinned package, compared byte for byte with the package. No function is `SECURITY DEFINER`.
- Job arguments come from internal event IDs, never from user text. Log lines name the error class only.
- One runtime dependency moves from a group. No version changes. pip-audit covers it.

## Items for the approver

- Migration number: `0014`, as spec 065 section i lists. Main ends at `0013_assignee_replaced`.
- `uv.lock` changes, all in the `pm-app` entry. No package version changes:
  - `dependencies` of the `pm-app` package: adds `{ name = "procrastinate" }`
  - `[package.dev-dependencies]`: removes `spike = [{ name = "procrastinate" }]`
  - `[package.metadata] requires-dist`: adds `{ name = "procrastinate", specifier = "==3.12.0" }`
  - `[package.metadata.requires-dev]`: removes `spike = [{ name = "procrastinate", specifier = "==3.12.0" }]`.
- Rollback (spec 065 section i):
  - Every migration adds objects. An older image ignores them, so an image rollback needs no downgrade.
  - A downgrade of `0014` drops the queued jobs and the relay cursor. Once these tables hold data, the runbook allows an image rollback, not a schema downgrade.
  - Floor: this packet adds no new floor. The I3-19 floor applies once a `field_change` exists. Until then, the floors of I3-06 and I3-12 apply when their data exists.
- The `spike` group is removed, not left empty. `make spike-0008` and `make spike-0008-v11` run `uv run pytest` without it.
- The relay creates the cursor `('jobs', 0)` at its first start. The migration seeds no row, because the spec row lists none.
- Until that row exists, the purge uses the 24-hour rule alone (ARCHITECTURE.md 5.5: the cursor rule applies "when the jobs consumer exists").
- A task with no bounded retry strategy, or a task that the worker does not know, has a stalled-job budget of 1 run. Every job of the worker must set `max_attempts`.
- The worker service turns off the image health check, because the check probes the API port. A worker health check is a follow-up.
- The `dev` profile now starts the worker. A developer stack needs `migrate` to `0014` before `up`. The demo stack was not touched.

## Not in this PR (Follow-ups)

- I3-19: `field_change`, migration `0015`, the CF-10 job and its `JOB_KINDS` entry for `field.change_requested`.
- I3-19 (required): seed the `('jobs', 0)` cursor row in `0015` before the first job kind is registered. Otherwise the purge can delete events that the jobs consumer did not read.
- The nightly Procrastinate clean-up (ADR-0008 item 8), the worker start-up catch-up and a worker health check for the monitoring of ARCHITECTURE.md 13.
- `outbox_job_effect` has no purge. It grows by one row for each created job.
- Document changes for a docs packet (proposed wording):
  - `docs/adr/0009-live-updates.md`, "Context": replace "Procrastinate is only in the `spike` dependency group." with "Packet 104 moves Procrastinate to the runtime dependencies (DEC-52.2). The worker serves no live path."
  - `docs/ARCHITECTURE.md` 3.2: add "Procrastinate 3.12.0, pinned exactly (DEC-52.2)" to the stack list.
  - `docs/ARCHITECTURE.md` 12.1: add the `worker` service to the list of services that mount the database root certificate.
  - `docs/ARCHITECTURE.md` 7.3: record the budget rule of packet 104: the budget is `max_attempts + 1`, and an unbounded or unknown task has 1 run.
  - `docs/ARCHITECTURE.md` 5.5: record that the cursor rule applies from the first start of the worker.
  - `CLAUDE.md` "What the repository holds now": add `api/src/pm/worker/` (packet 104).

## Checks

Every Python check ran in a private environment (`UV_PROJECT_ENVIRONMENT=/dev/shm/p104/venv`, `uv sync --locked`, `UV_NO_SYNC=1`). The shared `.venv` was not used. Base: `242af88`. These are the results of the final tree after the review fixes.

- `make lint`: passed.
- `make security`: passed. pip-audit lists `procrastinate==3.12.0` and found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and in `e2e/`.
- `make changelog-check`: passed.
- `make test`, first run: 4673 passed and 517 errors. Every error was `FileNotFoundError` for the pytest base temp folder. Something outside the tests removed that folder during the run. No test assertion failed.
- pytest, full rerun with a new base temp folder: 5190 passed, 0 failed (30 minutes).
- Vitest: 1408 passed, 4 expected fail and 1 failed. The failure was `web/scripts/eslint-config.test.mjs`, a known timing test under host load. Alone it passed twice (6 of 6). This packet changes no file under `web/`.
- Web build and the no-eval check: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 122 passed, 1 failed and 11 skipped. The failure was `at108-first-frame.spec.ts:272` (AT-108.39, a Cache Storage delete still running at the first render). Packets 095 and 096 recorded the same timing failure.
- The `at108` project alone, under the same lock: 51 passed, 0 failed. Both runs started the `worker` service. The cleanup left nothing.
- `.github/scripts/validate_pr.py` with a local event (base `origin/main`, head `HEAD`): passed.
- `origin/main` moved to `ef3058b` (packets 103 and 098, docs only). They touch no file of this packet. No rebase was done.
