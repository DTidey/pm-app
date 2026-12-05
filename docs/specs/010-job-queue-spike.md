# Run the ADR-0008 job queue validation spike

**Spec file:** `docs/specs/010-job-queue-spike.md`  
**Spec slug:** job-queue-spike  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-05

## Problem statement
- Problem: ADR-0008 chooses Procrastinate with psycopg 3 for background jobs. Its section "Validation (spike before GATE-I2)" lists 10 validation points. Main holds no result for them.
- Five High findings of GATE-I2 wait for this evidence: TS-02, R-010, R-015, N-007 and N-008 (`docs/reviews/gate-i2-evidence.md`, sections 3 and 8, item 5). The engineering items R-017, R-019 and R-040 and the follow-up item N-009 (ARCHITECTURE.md 16.1) also cite the spike.
- Goal: run each validation point as the ADR states it, on PostgreSQL 17, and record the measured results for the approver.
- Affected area:
  - a new top-level folder `spikes/adr-0008/` with the spike code and the spike tests
  - `pyproject.toml` and `uv.lock`: a new dependency group `spike`, an import-linter contract and the Ruff source paths
  - `Makefile`: the target `spike-0008`, and the `security` target audits every dependency group
  - `api/tests/test_import_boundary.py`, `tests/test_repo_config.py` and a new default test `tests/test_spike_isolation.py`
  - the results record `docs/reviews/adr-0008-spike.md`, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-05.md`.
- Expected outcome:
  - `make spike-0008` runs one test module for each validation point. Each module writes its measurements to a results folder.
  - `docs/reviews/adr-0008-spike.md` gives one result for each point: "Pass", "Fail", "Partial" or "Not run", with the numbers, the test and the limits of the evidence.
  - `make test`, CI and the production image do not run or install the spike.
- This is a spike. It proves or disproves the design. It is not the production job system. Increment 2 and later build that.

## Requirements covered

The packet gives evidence for these IDs. It implements no production behaviour.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| JOB-01 | C / P | ARCHITECTURE.md 7.3 | Evidence: durable PostgreSQL jobs with no broker, a separate export worker with concurrency 1, crash recovery through the Procrastinate heartbeat. Procrastinate itself is P (DEC-31.2) |
| JOB-02 | C | ARCHITECTURE.md 7.4 | Evidence: a bounded attempt budget, terminal failures that are not retried, and a repeatedly crashing render that becomes a visible failed job. No numeric budget is proposed |
| JOB-03 | C | ARCHITECTURE.md 7.5 | Evidence: files in an unlogged `export_file` table, expiry 60 minutes after publication, and no file data in a physical or a logical backup |
| JOB-04 | C / P | ARCHITECTURE.md 7.5 | Evidence: the disclosure revision check at snapshot and at publication, under the revision row lock |
| JOB-05 | C / P | ARCHITECTURE.md 7.6 | Evidence: the render subprocess in Docker. No network, no secret files, no inherited file descriptor. The renderer library (WeasyPrint) stays P and out of scope |
| DEC-08 | C | 07-decision-register.md | Evidence for export milestone 1: "Before Increment 2 (GATE-I2), show that the export design is feasible" (JOB-02) |
| DEC-29.2 | C | 07-decision-register.md | Evidence: publication in one transaction with the attempt check, files in PostgreSQL, expiry as a `DELETE` |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | The spike takes locks in the single lock order: `disclosure_revision`, then `export_job`, then the outbox lock last |
| DEC-29.6 | C | 07-decision-register.md | Not tested. The display-ID high-water mark job is a periodic job like the jobs of validation 3 |
| DEC-30.2 | C | 07-decision-register.md | Evidence: the live consumer and the live hub use PostgreSQL `LISTEN/NOTIFY` (validation 2, 4 and 7) |
| DEC-31.5 | C | 07-decision-register.md | The spike runs on PostgreSQL 17 in testcontainers, with TLS |
| DEC-11 | C | 07-decision-register.md | Procrastinate is pinned exactly in the `spike` group |
| RT-01 | C | 01-work-management.md | Validation 4 and 7 measure commit-to-hub delay against the ADR target (p95 under 100 ms) and the RT-01 goal (about 1 second) |
| AC-27 | C / P | 03-access-control.md | Part: validation 7 measures how long an access change takes to close a stand-in subscription. The 5-second value is P |
| ARCHITECTURE.md 6.2 "Ordering without a global gate" | P | ARCHITECTURE.md 6.2 | Evidence for R-010: no event, job or access signal waits for an unrelated open transaction. The outbox lock wait is measured |

Findings that the results serve, with no status change: TS-02, R-010, R-015, R-017, R-019, R-040, N-007, N-008 and N-009.

This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/` or `docs/reviews/gate-i2-evidence.md`. ADR-0008 stays Proposed.

## Scope
In scope:
- Spike code in `spikes/adr-0008/spike0008/`, a Python package that the spike tests import:
  - its own schema in plain SQL, created in a test database (not an Alembic migration)
  - an outbox writer with the transaction-level advisory lock and `pos` allocated as the last step
  - a relay with a jobs consumer and a live consumer, cursors in `outbox_relay_progress`, and the unique `(event_id, job_kind)` row in `outbox_job_effect`
  - a minimal live hub that holds `LISTEN`, drops duplicate positions and reads gaps from the outbox
  - a Procrastinate application with an effect task, an export task, periodic tasks, a stalled-job retry task and a start-up catch-up
  - `export_job`, the unlogged `export_file`, the monotonic attempt claim and the one-transaction publication
  - a stand-in render subprocess and a sandbox probe
  - a minimal FastAPI application that writes an export request and its outbox event in one transaction.
- Spike tests in `spikes/adr-0008/tests/`, one module for each validation point, with pytest and PostgreSQL 17 in testcontainers.
- `make spike-0008`. The tests are not in the default `testpaths`.
- The `spike` dependency group with `procrastinate==3.12.0`.
- An import-linter contract: `pm` imports no spike code.
- The results record `docs/reviews/adr-0008-spike.md`.

Out of scope / non-goals:
- The production job system: no Alembic migration, no `pm.worker` module, no Compose service, no export endpoint and no outbox in `pm`.
- WeasyPrint or any other renderer library. Increment 6 chooses it (P).
- The separate render container of ARCHITECTURE.md 7.6. The results record recommends it if the in-container sandbox fails.
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/` or `docs/reviews/gate-i2-evidence.md`.
- A redesign of ADR-0008 or a change of library. A failed point is recorded with its evidence.
- Python, Node and TypeScript version changes.

## Assumptions
- Tasks, boards and browsers do not exist yet. Validation 2, 4 and 7 use stand-in events (`task.changed` and `access.changed`) and in-process hub subscribers.
- The test databases use the container superuser. The runtime role and its privileges (OI-12) are not tested.
- Production runs one export worker. Validation 5 and 8 start two export worker processes, so that a retried attempt can overlap an obsolete attempt in a short test.
- Production intervals are minutes (heartbeat 60 seconds, stalled-job retry every minute, expiry every 5 minutes). The spike uses seconds, so that the default run finishes in under 15 minutes. The results record states each interval.
- Validation 8 tests the 60-minute expiry with a controllable clock: the test sets `published_at` of a file to 59 and 61 minutes before now. The expiry job then runs with the production rule (`published_at < now() - 60 minutes`).
- "Procrastinate attempt number" is `job.attempts + 1`. Procrastinate counts finished attempts in `attempts`.
- The ADR names "the deployed container runtime" for validation 10. Production runs Docker Compose (ARCHITECTURE.md 12). The probe runs in the application image from the repository `Dockerfile`, with the limits of ARCHITECTURE.md 7.6 and 12.1.

## Proposed behavior / API
### Public interface
- `spikes/adr-0008/spike0008/`:
  - `schema.sql`: the spike tables. `outbox`, `outbox_pos`, `outbox_relay_progress`, `outbox_job_effect`, `event_effect`, `effect_attempt`, `disclosure_revision`, `spike_user`, `access_grant`, `export_job`, `export_file` (unlogged), `periodic_run` and `catchup_run`.
  - `db.py`: database set-up helpers.
  - `outbox.py`: `write_events()`, the unit of work that takes `pg_advisory_xact_lock` with `lock_timeout` 2 seconds and allocates `pos` last. It returns the lock wait.
  - `relay.py`: the relay process. One session-level advisory lock keeps one relay active. The jobs consumer creates jobs with `Task.configure(connection=...)` on the psycopg connection of a SQLAlchemy `AsyncSession`, in the transaction that advances its cursor. The live consumer sends `NOTIFY live` with `pos` and `prev_pos`, then advances its cursor.
  - `hub.py`: the live hub. It drops a `pos` that it processed before. It reads a gap from the outbox. It re-checks subscriptions on `access.changed`.
  - `jobs.py`: the Procrastinate application. Tasks: `apply_effect`, `export_report`, `retry_stalled_jobs`, `expire_export_files`, `purge_outbox`, `record_tick`. `startup_catch_up()` runs before a worker starts.
  - `exports.py`: the attempt claim, the snapshot, the render call and the publication.
  - `render.py`: the stand-in renderer. It reads the dataset on standard input and writes a document on standard output.
  - `sandbox_probe.py`: the validation 10 probe.
  - `worker.py`: the worker process entry point.
  - `api.py`: the FastAPI application with `POST /exports` and `GET /exports/{id}`.
  - `crash.py`: crash points. A process sends `SIGKILL` to itself at a named point, with a configured probability.
- `make spike-0008`: `uv run --group spike pytest spikes/adr-0008/tests -p no:cacheprovider`.

### Inputs / outputs
- Inputs: environment variables with defaults. `spikes/adr-0008/README.md` lists them. Examples are `SPIKE_V2_EVENTS` (1000), `SPIKE_V2_SECONDS` (180), `SPIKE_V4_BURST` (1000) and `SPIKE_V4_WRITERS` (20).
- Outputs: one JSON file for each validation point in `SPIKE_RESULTS_DIR` (default `/dev/shm/spike0008-results`), and a summary line on standard output.
- Error handling:
  - The export task raises `TerminalExportError` for a permission or disclosure-revision failure. The retry strategy does not retry it.
  - The export task raises `RetryableExportError` for a render crash. Procrastinate retries it within the attempt budget.
  - The stalled-job retry re-queues a job of a stalled worker within the budget. At the budget it marks the job failed, and the export job becomes a visible failed job.

### Examples
```bash
make spike-0008
SPIKE_V2_EVENTS=2000 SPIKE_V4_BURST=5000 make spike-0008
```

## Acceptance criteria
Each of AC1-AC10 is one ADR-0008 validation point. A criterion is met when these three conditions are true:
- Its test runs the point as the ADR states it.
- The test asserts the pass condition.
- The results record gives the measured result.

A recorded "Fail" or "Partial" with its evidence also meets the criterion.

- AC1: FastAPI, SQLAlchemy async and Procrastinate with psycopg 3 run against PostgreSQL 17 in testcontainers. An export request through FastAPI goes through the outbox, the relay and a worker to a published file.
- AC2: The test sends `SIGKILL` to the relay and the worker processes at random points. It also kills them at named points: inside the job-creation transaction and after a live `NOTIFY`. Every committed event produces exactly one job and exactly one effect for each job kind. A rolled-back event produces no job. The live consumer resumes from its persisted cursor.
- AC3: Two worker processes run the same periodic task. Each period gives exactly one job and one run.
- AC4: The test measures the delay from commit to the hub through `LISTEN/NOTIFY` under a burst. The results give p50, p95 and p99, the burst size and the outbox lock wait. The target is p95 under 100 ms.
- AC5: An export worker killed during a render: the job is recovered, retried within the attempt budget and published once. A permission failure and a disclosure-revision failure are not retried. A render that crashes on every attempt stops at the budget and becomes a visible failed job. A worker killed on every attempt also stops at the budget.
- AC6: Jobs created on the relay's own connection roll back with the transaction and commit with the cursor update, in the same transaction.
- AC7: An open write transaction with a transaction ID and an open `REPEATABLE READ` snapshot stay open. The test measures the outbox lock wait under a write burst. While both transactions are open, these results hold:
  - An unrelated event reaches a second hub subscriber within the RT-01 target.
  - An access-change event closes a subscription within 5 seconds.
  - A new export request is admitted.
- AC8: The test stops the heartbeat of an attempt's worker while the attempt renders, so that Procrastinate retries the job. Only one attempt publishes. The obsolete attempt stores no file. A late claim does not overwrite the newer attempt number. Expiry deletes the file 60 minutes after publication. A physical and a logical backup hold no `export_file` data.
- AC9: All workers stop past a clean-up period. The start-up catch-up runs at the next start, before the next period.
- AC10: The test runs in Docker, in the application image with the documented limits. It records whether the render subprocess can do these actions:
  - open a network connection
  - read a secret file
  - use an inherited file descriptor.
  The results record gives the Docker version and the mechanism. If the sandbox cannot run there, the results record recommends the separate render container.
- AC11: The spike is isolated:
  - `procrastinate==3.12.0` is in the `spike` group only. The default sync and the production image do not install it.
  - The default `testpaths` do not hold the spike tests. `make spike-0008` runs them.
  - An import-linter contract forbids `pm` to import spike code. No spike file imports `pm`.
- AC12: `docs/reviews/adr-0008-spike.md` records the environment and one row for each validation point. Each row gives what ran, the numbers, exactly one result ("Pass", "Fail", "Partial" or "Not run"), the test and the limits of the evidence. The record lists the findings that each result serves, with no status change, and the follow-ups.
- AC13: The test plan, the PR draft, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-05.md` record the packet.

## Security considerations
- Auth/authz impact: none in `pm`. The spike has no users or sessions. The export task checks a stand-in actor and the disclosure revision at publication, as JOB-04 states.
- Input handling or injection risk: the spike code uses bound SQL parameters. The test data is synthetic.
- Secrets or credential handling:
  - The spike uses only throwaway testcontainers credentials. It never connects to the shared development database.
  - The sandbox probe uses a fake secret value and a fake secret file. It checks that the renderer cannot read them.
  - The renderer starts with an empty environment plus a fixed allowlist.
- Data exposure or privacy impact: validation 8 checks that backups hold no export file data. A finding about the logical backup option goes to the follow-ups.
- File system access impact: the tests write temporary files under a pytest base folder and the results folder. The worker deletes each attempt's files.
- Network or external service impact: the tests pull the pinned PostgreSQL image and build the application image. The spike makes no other network call.
- Dependency or supply-chain impact: one new pinned dependency, `procrastinate==3.12.0`, with its pinned transitive dependencies, in the `spike` group only. The production image does not install it. `make security` now audits every dependency group, so pip-audit also checks the spike group.
- Process safety: the tests send signals only to processes that they started, and to their descendants. They stop and remove every container and image tag that they start.
- Security notes for reviewers/testers:
  - Check that `pm` cannot import `spike0008` (import-linter) and that no spike file imports `pm`.
  - Check that the production image build (`uv sync --locked --no-dev`) does not install Procrastinate.
  - Check the validation 10 result and its mechanism before the approver closes R-015.

## Edge cases
- A rolled-back event transaction leaves a permanent gap in `pos`. The relay skips it.
- A relay killed after a live `NOTIFY` and before its cursor update sends the event again. The hub drops it.
- A relay killed inside the job-creation transaction creates no job. The next relay creates the job once.
- A worker killed after an effect commits and before Procrastinate marks the job done. The retried job finds the effect and does nothing.
- Two workers start in the same second and both defer the same periodic task.
- An obsolete attempt reaches publication while the newer attempt still renders.
- An obsolete attempt claims after the newer attempt claimed.
- An export request arrives while a long snapshot and an unrelated write transaction stay open.
- A worker restarts more than one clean-up period after all workers stopped.

## Test guidance
- AC1 -> `spikes/adr-0008/tests/test_v01_stack.py`
- AC2 -> `spikes/adr-0008/tests/test_v02_crash_kill.py`
- AC3 -> `spikes/adr-0008/tests/test_v03_periodic.py`
- AC4 -> `spikes/adr-0008/tests/test_v04_latency.py`
- AC5 -> `spikes/adr-0008/tests/test_v05_export_recovery.py`
- AC6 -> `spikes/adr-0008/tests/test_v06_external_connection.py`
- AC7 -> `spikes/adr-0008/tests/test_v07_open_transaction.py`
- AC8 -> `spikes/adr-0008/tests/test_v08_slow_attempt.py`
- AC9 -> `spikes/adr-0008/tests/test_v09_catch_up.py`
- AC10 -> `spikes/adr-0008/tests/test_v10_sandbox.py`
- AC11 -> `tests/test_spike_isolation.py`, `api/tests/test_import_boundary.py`, `tests/test_repo_config.py::test_makefile_targets`
- AC12 -> `docs/reviews/adr-0008-spike.md`, reviewed by hand
- AC13 -> `.github/scripts/validate_pr.py` on the PR draft, reviewed by hand

## Decision log
- 2026-12-05: the spike package is `spike0008` inside `spikes/adr-0008/`. A folder name with a hyphen cannot be a Python package name.
- 2026-12-05: kills come from two sources. A process sends `SIGKILL` to itself at a named crash point. The test sends `SIGKILL` at random times. A named point makes sure that every crash point of the ADR occurs in each run.
- 2026-12-05: the spike tests are not under mypy. Procrastinate is only in the `spike` group, so `make lint` cannot type-check them. Ruff checks them.
- 2026-12-05: `make security` exports every dependency group to pip-audit, so a spike dependency with a known vulnerability fails the target.
- 2026-12-05 (review round 2): the recovery gap of validation 8 is a strict expected failure. The spike code does not change. The record reports the gap and the follow-up.
