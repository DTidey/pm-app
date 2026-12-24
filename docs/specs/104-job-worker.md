# Add the Procrastinate job worker foundation

**Spec file:** `docs/specs/104-job-worker.md`  
**Spec slug:** job-worker  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-24

## Problem statement

- Build plan row I3-18 of spec 065 is the job worker foundation. David approved it as PM-302 A and PM-305 A on 2026-12-24.
- The CF-10 job of I3-19 needs a durable background job (AT-58). DEC-52.1 accepts ADR-0008 and Procrastinate. DEC-52.2 pins `procrastinate==3.12.0`.
- Main has no worker. Procrastinate is in the `spike` dependency group only. No outbox event creates a job.
- Goal: the worker process, its schema, the outbox relay jobs consumer, the purge cursor rule and the stalled-job budget check. No job kind is registered yet.
- Affected area: `pyproject.toml`, `uv.lock`, a new migration `0014`, a new package `api/src/pm/worker/`, `api/src/pm/live/purge.py`, the migration environment, the Compose file and the image entry point.
- Expected outcome: the `worker` service starts on the same image, creates its relay cursor and follows the outbox. I3-19 then adds the `field_change` job.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-52.1 | C | `docs/requirements/07-decision-register.md` | The `worker` service with Procrastinate and the relay jobs consumer |
| DEC-52.2 | C | `docs/requirements/07-decision-register.md` | `procrastinate==3.12.0`, pinned exactly, moves from the `spike` group to the runtime dependencies |
| DEC-45.3 | C | `docs/requirements/07-decision-register.md` | The relay has the jobs consumer only. There is no live consumer |
| DEC-45.4 | C | `docs/requirements/07-decision-register.md` | ADR-0008 stays out of the live path. The live hub does not change |
| DEC-45.10, DEC-45.17 | C | `docs/requirements/07-decision-register.md` | The API process keeps the outbox, notification and session purges. Rows newer than 24 hours stay |
| DEC-34 | C | `docs/requirements/07-decision-register.md` | No change. The export fixes stay for Increment 6. The stalled-job task serves the `default` queue only |
| JOB-01 | C / P | `docs/ARCHITECTURE.md` 7.3 | Durable PostgreSQL jobs, no broker, a same-image worker. Procrastinate is the only retry owner |
| JOB-02 | C | `docs/ARCHITECTURE.md` 7.4 | Bounded retries: the stalled-job task checks the attempt budget and fails the job at the budget |
| ARCHITECTURE.md 5.5, 6.2, 7.1, 7.2, 7.3, 12.1 | P | `docs/ARCHITECTURE.md` | The purge cursor rule, the relay steps, job creation, the stalled-job retry, the budget check and the `worker` row |
| ADR-0008 items 3, 4, 5, 6 and 7 | C / P | `docs/adr/0008-job-queue.md` | One active relay, the guard row, `configure(connection=...)`, periodic tasks, the `default` queue and `queueing_lock` |
| Spec 065 section g (option A list) and section i (the `0014` row, the I3-18 test, the rollback limits) | P (DEC-52.16) | `docs/specs/065-increment-3-design.md` | This packet implements these statements |
| AT-132 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | P part only: one `worker` container with one Procrastinate worker process and the outbox relay |
| OI-12 | O | `docs/requirements/07-decision-register.md` | The migration role creates the Procrastinate schema. The worker uses the runtime role. No new role |

The statements marked "New (P)" are new P statements of this packet. DEC-52.16 allows a build packet to set P statements in its own spec.

## Scope

In scope:

1. The dependency move of DEC-52.2, with `uv lock` only.
2. Migration `0014`: the frozen Procrastinate 3.12.0 `schema.sql`, the tables `outbox_relay_progress` and `outbox_job_effect`, the runtime grants and the downgrade.
3. The package `api/src/pm/worker/`: the Procrastinate app on the `default` queue, with the runtime role and the API settings.
4. The outbox relay with the jobs consumer only. No job kind is registered.
5. `purge_outbox()` keeps the rows after the jobs consumer cursor.
6. The periodic stalled-job task with the attempt budget check, as a generic part with a test job.
7. A Compose service `worker` and the `worker` command of the image entry point.
8. The tests of the acceptance criteria below.

Out of scope:

- I3-19: the `field_change` table, migration `0015`, the CF-10 routes and job, and their live events.
- Exports, the `exports` queue and the `export-worker` service (Increment 6).
- A move of the purges to the worker. They stay in the API process (DEC-45.17, DEC-52.16).
- The nightly Procrastinate clean-up of ADR-0008 item 8, the start-up catch-up of the worker and operator alerts. No job and no periodic task of this packet needs them yet.
- Any other new dependency.
- Any change to the requirements, ARCHITECTURE.md, the ADRs or `.github/`. "Follow-ups" lists the document changes.
- The demo stack.

## Assumptions

- Main's head is `0013_assignee_replaced`. No `0014` exists at the base `242af88`, so this migration is `0014`.
- The `outbox` table, its `pos` order and `pg_notify('outbox', '')` stay as packet 026 built them.
- The runtime role of the API is the role of the worker. The migration role owns the Procrastinate objects.
- Procrastinate 3.12.0 has no automatic retry of a stalled job. `retry_job()` does not apply the retry strategy (spike observation 2).

## Design

### Dependency (DEC-52.2)

- `procrastinate==3.12.0` is in `[project] dependencies`. The `spike` dependency group is removed, because it held only this package.
- `uv lock` changes only the `pm-app` entry of `uv.lock`. No package version changes. Procrastinate and its dependencies were already in the lock for the spike.
- `make spike-0008` and `make spike-0008-v11` now run `uv run pytest ...`, without `--group spike`.
- New (P): the runtime pin test allows the 3.12 line only. A later release line can change the schema and needs its own Alembic migration.

### Migration `0014` (spec 065 section i)

- `0014_procrastinate_3_12_0_schema.sql` is the `schema.sql` of the 3.12.0 package, byte for byte. A test compares it with the installed package.
- `upgrade()` reads the file and runs it with `op.execute()` on the Alembic migration connection. The statements run in the migration transaction.
- It creates `outbox_relay_progress` (`consumer` text primary key, `last_pos` bigint) and `outbox_job_effect` (`event_id` uuid, `job_kind` text, primary key on both).
- Grants to the runtime role, when `PM_RUNTIME_DATABASE_ROLE` is set:
  - `SELECT, INSERT, UPDATE, DELETE` on `procrastinate_workers`, `procrastinate_jobs`, `procrastinate_periodic_defers` and `procrastinate_events`
  - `USAGE` on the four sequences of their `id` columns
  - `EXECUTE` on the 18 `procrastinate_` functions
  - `SELECT, INSERT, UPDATE` on `outbox_relay_progress`
  - `SELECT, INSERT` on `outbox_job_effect`.
- `downgrade()` drops the two relay tables, then the 7 triggers, the 18 functions, the 4 tables and the 4 types. It uses no `CASCADE`.
- New (P): the migration environment passes an `include_name` hook to Alembic. Autogenerate then leaves out the `procrastinate_` tables, which the library owns.
- Rollback limits (spec 065 section i): a downgrade of `0014` deletes the queued jobs and the relay cursor. Once the tables hold data, the runbook allows an image rollback, not a schema downgrade.

### The worker package

- `pm.worker.app`: the module-level Procrastinate `App`. `connector()` builds its pool from `RuntimeSettings`:
  - the libpq form of `PM_DATABASE_URL`, with the same role, password, host and TLS keys
  - the API connect arguments (`connect_timeout`, `gssencmode=disable`).
- No new setting and no new secret. The worker reads the same `PM_` variables as the API, with the same checks.
- `pm.worker.runner.run()`: opens the app, starts the relay as an asyncio task, and runs one Procrastinate worker:
  - queue `default`, concurrency 1
  - heartbeat every 10 seconds, stalled-worker limit 60 seconds.
- `run()` watches the relay task and the worker task. If the relay task ends first, `run()` stops the worker and raises `RelayStopped`.
- A failed Procrastinate side task (deferrer, heartbeat, listener) logs an error and stops the worker. Then `run()` returns.
- Compose restarts the process in both cases (`restart: unless-stopped`).
- `python -m pm.worker` is the process entry point. The image entry point runs it for the command `worker`.

### The relay jobs consumer (ADR-0008 item 3, ARCHITECTURE.md 6.2)

- One relay is active. It holds the session-level advisory lock `2602_0002` on its own listener connection. The outbox order uses the transaction-level key `2602_0001`.
- `LISTEN outbox` wakes it. A 1-second poll covers a missed notification.
- At start-up, it creates the cursor row `('jobs', 0)` when it is missing. New (P): the first start reads every event that the purge kept.
- Each batch is one transaction on one connection from the runtime engine:
  1. `SELECT last_pos ... FOR UPDATE` on the cursor row. A second relay waits here.
  2. It reads at most 100 events with `pos > last_pos ORDER BY pos`. A missing `pos` is a permanent gap (DEC-37.10).
  3. For each job kind of the event type, it inserts the guard row `(event_id, job_kind)` with `ON CONFLICT DO NOTHING`. Only a new guard row creates the job, with `configure(connection=...)` on the psycopg connection of the transaction.
  4. It sets `last_pos` to the last event of the batch.
  5. It commits. All of the batch commits, or none of it.
- `JOB_KINDS` maps an event type to its job kinds. It is empty in this packet. Like the spike's `JOB_KINDS.get(event_type, ())`, the relay passes over every event type and only moves the cursor. I3-19 adds `field.change_requested`.
- Any `Exception` restarts the relay after 1 second. The log names the error class only, never a payload value. `CancelledError` still ends it.
- Procrastinate wraps a driver error of `defer_async` in `ConnectorException`. This class is not a `psycopg.Error`, so the relay catches `Exception`.

### The purge cursor rule (spec 025 section c, ARCHITECTURE.md 5.5)

- `purge_outbox()` deletes a row only when it is older than 24 hours and `pos <= last_pos` of the `jobs` cursor.
- New (P): before the worker creates its cursor row, the jobs consumer does not exist. Then the 24-hour rule alone applies, as before this packet.
- The outbox, notification and session purges stay in the API process (DEC-45.17, DEC-52.16).

### The stalled-job task (ARCHITECTURE.md 7.2 and 7.3)

- `retry_stalled_jobs` is a periodic task on the `default` queue, every minute, with `queueing_lock`.
- It reads the `doing` jobs of the `default` queue whose worker sent no heartbeat for 60 seconds.
- `attempts` counts the ended runs, so the stalled run is run `attempts + 1`.
- Below the budget, it calls `retry_job()`. At the budget, it calls `finish_job(failed)`, and the job row stays visible.
- New (P): the budget of a task is `max_attempts + 1` of its `RetryStrategy`. A task with no bounded strategy, and a task that the worker does not know, have a budget of 1 run. JOB-02 asks for bounded retries, so every job of the worker sets `max_attempts`.
- The tests use a test job with a budget of 3 runs. The CF-10 rules of `field_change` are I3-19.

### Compose and the entry point (ARCHITECTURE.md 12.1)

- Service `worker` in the `prod` and `dev` profiles: the `app` image, `command: ["worker"]`, `PM_DATABASE_URL` only, the database CA mount, user `10001:10001`, `restart: unless-stopped`.
- It publishes no port. The image health check probes the API port, so the service turns it off.
- No service depends on the worker. `/readyz` of the API checks PostgreSQL only.
- New (P): in the `dev` profile, the worker runs the code of the image. A change under `api/src` needs a rebuild of the worker.
- The entry point refuses `worker` when `PM_MIGRATION_DATABASE_URL` is set, as for the API (OI-12).

## Acceptance criteria

- AC1: `pyproject.toml` lists `procrastinate==3.12.0` in the runtime dependencies and has no `spike` group. `uv.lock` agrees. The spike targets run without a dependency group.
- AC2: Migration `0014` runs the frozen 3.12.0 `schema.sql` in the migration transaction and creates the two relay tables. The runtime role gets exactly the grants of the spec 065 `0014` row. The downgrade removes every `procrastinate_` object and the relay tables. A failure after the schema statements and before the revision update rolls back the whole migration, no `procrastinate_` object remains, and a second run succeeds.
- AC3: The worker connects as the runtime role with the API settings and no new secret. Against a test container database, it registers one worker on the `default` queue, runs the periodic stalled-job task and unregisters at stop. If the relay task ends, the worker stops and the process exits with a non-zero status.
- AC4: The relay creates each job of an event and advances its cursor in one transaction, with the guard row. A crash before the job insert, after it, or before the cursor update leaves no job and the old cursor. The next batch then creates exactly one job for each event. A replayed event creates no second job. With no registered job kind, the relay passes over every event type. The relay logs the error class of any failed batch and retries the batch after 1 second. One relay is active at a time.
- AC5: The stalled-job task retries a stalled `default` job below its budget and fails it at the budget. A job that stalls on every run ends `failed` after its budget.
- AC6: `purge_outbox()` keeps every row after the jobs consumer cursor. Without the cursor row, the 24-hour rule alone applies. The purges stay in the API process.
- AC7: The API does not depend on the worker. No API module imports the worker package, except the migration table registry and the outbox purge. No Compose service depends on the worker.
- AC8: Compose has one `worker` service on the application image in `prod` and `dev`, with the runtime URL only. The image entry point runs `python -m pm.worker` for `worker` and refuses the migration URL. `make e2e-dev` starts the service.

## Security considerations

- Auth/authz impact: none for users. The worker runs no route. It uses the runtime role, with new grants on the Procrastinate tables and the relay tables only. The runtime role cannot drop or empty a job table, change a guard row or delete the relay cursor.
- Input handling or injection risk: the migration runs a frozen file from the pinned package. The relay reads outbox rows that the application wrote. The job arguments come from the event ID and payload through code, never from user text. The role name in the grants is checked against `[a-z_][a-z0-9_]{0,62}` (OI-12).
- Secrets or credential handling: no new secret. The worker reads `PM_DATABASE_URL`, as the API does. The entry point refuses the migration URL. Log lines name the error class only, never the URL.
- Data exposure or privacy impact: a job row holds its arguments. The relay passes only internal IDs. `outbox_job_effect` holds event IDs and job kinds only.
- File system access impact: the migration reads one file next to it. The worker writes no file.
- Network or external service impact: the worker opens TLS connections to the central PostgreSQL instance. This adds to the connection count of OI-13. The connections are:
  - a Procrastinate pool of at most 4 connections
  - the runtime engine pool for the relay batches
  - one `LISTEN` connection for the relay.
- Dependency or supply-chain impact: one runtime dependency moves from a group to the runtime set. Its version and its own dependencies do not change. `make security` audits it with pip-audit. Dependabot covers it.
- Security notes for reviewers/testers: the frozen schema creates `plpgsql` only when it is missing. The functions are not `SECURITY DEFINER`, so each call runs with the privileges of the caller.

## Edge cases

- A deploy migrates first, then starts the API and the worker. Until the worker creates its cursor, the purge uses the 24-hour rule. With no registered job kind, the purge deletes no event that a job needs.
- A second worker waits on the relay advisory lock. If the lock connection drops, two relays can briefly run. The cursor row lock then serialises their batches.
- A job kind whose task is missing fails the batch. No guard row stays, and the cursor does not move. The relay retries the batch after 1 second.
- A stalled job of another queue, for example `exports`, stays untouched.
- The `dev` profile of a developer stack now starts the worker. The developer runs `migrate` first, as for every new revision.

## Test guidance

- AC1 -> `test_procrastinate_is_a_pinned_runtime_dependency`, `test_lock_holds_procrastinate_as_a_runtime_dependency`, `test_make_target_runs_the_spike_tests`, `test_pyproject_tooling`, `test_makefile_targets`
- AC2 -> `test_worker_migration.py`, `test_autogenerate_finds_no_difference`, `test_adversarial_hook_hides_only_procrastinate_tables`, `test_alembic_upgrade_and_downgrade`
- AC3 -> `test_worker_starts_and_relays`, `test_relay_end_stops_the_worker`, `test_entry_point_exits_non_zero`, `test_conninfo_from_runtime_url`, `test_adversarial_worker_refuses_url_without_tls`
- AC4 -> `test_worker_relay.py`, with `test_relay_loop_retries_a_failing_batch` and `test_single_active_relay`
- AC5 -> `test_worker_stalled.py`
- AC6 -> `test_outbox_purge_cursor.py`, `test_outbox_purge.py` (unchanged)
- AC7 -> `test_api_does_not_depend_on_the_worker`, `test_worker_service`
- AC8 -> `test_worker_service`, `test_adversarial_worker_with_migration_url_detected`, `test_worker_command`, `test_adversarial_worker_refused`, `make e2e-dev`

## Decision log

- 2026-12-24: the migration number is `0014`, as spec 065 section i lists. Main ends at `0013`.
- 2026-12-24: the `spike` group is removed, not left empty, because it held only Procrastinate. The spike targets keep working without it.
- 2026-12-24: the relay creates its cursor at start-up, not the migration. The spec 065 row lists no data row. The `INSERT` grant on `outbox_relay_progress` serves this step.
- 2026-12-24: the purge uses the 24-hour rule alone until the cursor exists. ARCHITECTURE.md 5.5 applies the cursor rule "when the jobs consumer exists".
- 2026-12-24 (review): I3-19 must seed the `('jobs', 0)` cursor row in `0015` before it registers the first job kind. Otherwise the purge can delete events that the jobs consumer did not read.
- 2026-12-24 (review): the relay retries every `Exception`, and `run()` stops the worker when the relay task ends. No background task of the worker ends without a log line.
- 2026-12-24: the stalled-job task treats an unbounded or unknown task as a budget of 1 run, so no stalled job retries forever (JOB-02).
- 2026-12-24: the crash points are injected as exceptions in the batch transaction. A process death has the same effect on the database: the open transaction rolls back.
