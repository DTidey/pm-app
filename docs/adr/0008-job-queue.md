# ADR-0008: Background job queue

| | |
|---|---|
| **Status** | Proposed (replaces the arq choice in ARCHITECTURE.md v0.1) |
| **Date** | 2026-12-02 (revised for architecture v0.4) |
| **Related** | ARCHITECTURE.md v0.4 sections 5.3 (manual card order and rank rebalancing), 6 (real-time and outbox), 7 (background work and JOB-01–JOB-05), 12 (deployment). Specification contracts JOB-01–JOB-05, decision DEC-08 (07-decision-register) |

## Context

The application needs background work for:

- **PDF and CSV exports** (JOB-01–JOB-05). These can take minutes, must survive crashes and must respect resource limits;
- custom field maintenance: option removal and safe type conversions, in batches (01-work-management, CF-10);
- scheduled jobs: export file clean-up every few minutes, outbox and session purges, nightly retention and job-table clean-up;
- nightly rank rebalancing for manual card order: rewrite duplicate and long fractional-index keys per board column (DEC-23, ARCHITECTURE.md section 5.3);
- later, if approved: an hourly Okta user-status check (OPS-02 automation option, open item OI-04);
- later, after the first release: webhook delivery with retries (DEC-19).

In-app notifications are not jobs. They are written in the same transaction as the business event (01-work-management, NT-02).

The load is small: 20–30 active users, with at most a few hundred jobs a day.

Version 0.1 chose **arq** (async, Redis-backed), with Celery as the fallback. Three things have changed:

1. **arq has been in maintenance-only mode since October 2025** (python-arq/arq issue #510). Its maintainers fix only critical security issues. Starting a new multi-year project on it is a poor choice.
2. **The architecture uses a transactional outbox** (section 6). Every change writes an event row in the same transaction as the data. The jobs that react to a change must match what was committed: no job for a rolled-back change, and no lost job for a committed one.
3. **Specification v1.11 sets the export contract.** JOB-01 requires a durable PostgreSQL job, a separate same-image worker, leases with crash recovery and no additional broker. JOB-02 requires bounded retries and terminal failures. The queue now runs these export jobs as well as maintenance work.

## Decision drivers

- **Correctness:** jobs must line up with committed data.
- **Specification fit:** durable PostgreSQL jobs and no broker (JOB-01).
- **Simple operations** (quality goal 5): fewer stateful services to run, monitor and back up.
- **Async-native,** to fit FastAPI and SQLAlchemy async code.
- **Periodic tasks built in,** running exactly once per period even with several workers.
- **Inspectable:** operators can see waiting, failed and stuck jobs without special tools.
- **Actively maintained.**

## Options considered

| Option | Storage | Assessment |
|---|---|---|
| **arq** | Redis | Async and simple, but maintenance-only. Jobs live in Redis, so Redis would need persistence and backups, and it would act as a broker against JOB-01. **Rejected.** |
| **Celery** | Redis or RabbitMQ broker | Mature and widely used, but sync-first, heavier than we need, and needs a broker (against JOB-01). To keep jobs consistent with the database it needs `on_commit` handling. **Rejected.** |
| **Dramatiq, Taskiq, SAQ** | Mostly Redis or RabbitMQ | Reasonable libraries, but they keep a second system as the job store. Not evaluated further because a PostgreSQL-backed queue fits the drivers better. |
| **Procrastinate** | PostgreSQL | Jobs are rows in our database. Async (psycopg 3). Workers claim jobs with `SELECT ... FOR UPDATE SKIP LOCKED` and are woken by `LISTEN/NOTIFY`. Has periodic tasks, retries, queues and locks. **Chosen.** |
| Write our own on PostgreSQL | PostgreSQL | Possible with `SKIP LOCKED`, but retries, periodic tasks and an admin view would be reinvented. **Rejected.** |

## Decision

Use **Procrastinate** with the **psycopg 3** async connector. Use psycopg 3 as the SQLAlchemy driver too (`postgresql+psycopg`), so the whole application uses one driver.

### How Procrastinate satisfies the specification's job contracts

| Contract | Procrastinate provides | The application adds |
|---|---|---|
| JOB-01 durable PostgreSQL job, no broker | Jobs are rows in PostgreSQL. No broker. Redis is used only for live-update pub/sub, never for jobs | `export_job` table with actor, report, mode, filters, state, attempts and safe error |
| JOB-01 separate same-image worker, one render at a time | Workers select queues and concurrency | `export-worker` Compose service on the same image, `exports` queue only, concurrency 1 |
| JOB-01 leases and crash recovery | Worker heartbeats and stalled-job detection | `lease_expires_at` on `export_job`. Compare-and-set publication, so a duplicate attempt never publishes an obsolete or duplicate file |
| JOB-02 bounded retries and terminal failures | Retry strategy with a maximum attempt count and backoff | Exception types for validation, permission and disclosure-revision failures that are never retried. One export per user and 20 queued overall, enforced in `export_job` |
| JOB-03 consistent snapshot and private files | — | Snapshot transaction, private volume, authenticated download, clean-up job |
| JOB-04 disclosure revision | — | Revision captured with the data and checked before publication and on download |
| JOB-05 safe rendering | — | WeasyPrint fetcher restrictions and subprocess limits |

### How it is used

1. **Request handlers do not create jobs directly.** They write data, `activity` and `outbox` rows in one transaction (section 6). This applies to user-started jobs too: an export request writes the `export_job` row and its outbox event together.
2. The **outbox relay** runs in the worker process. Only one relay is active at a time, enforced by a PostgreSQL advisory lock. For each new outbox event it:
   - publishes the event to Redis for live UI updates;
   - creates the jobs that react to it (exports, custom field maintenance, and webhook deliveries if they are added later), each with a `queueing_lock` derived from the event ID so an event never produces duplicate jobs;
   - marks the event as relayed.

   If the relay crashes part-way, it starts again from the first unrelayed event. Jobs are therefore created **at least once**, and every job must be **idempotent**. For example, an export job first claims its work with a conditional `UPDATE export_job ... WHERE state = 'queued' RETURNING ...`.
3. **Periodic tasks** use `@app.periodic(cron=...)`. Procrastinate makes sure each period runs once, however many workers there are. Cron expressions are in UTC.
4. **Queues:**
   - `default`: custom field maintenance, rank rebalancing, clean-up and other periodic tasks;
   - `exports`: PDF and CSV exports, served only by the export worker, one at a time;
   - `webhooks`: only if webhooks are added after the first release (DEC-19).

   A long export never delays `default`, because separate workers serve the two queues.
5. **Locks:** use `queueing_lock` (allows at most one *waiting* copy) for periodic and maintenance tasks. Avoid `lock` (one *running* copy at a time) unless it is really needed: if a worker is killed during a job, that job stays marked as running and blocks every later job with the same lock until someone deals with it.
6. **Clean-up:** a nightly task deletes finished jobs older than 14 days. Failed jobs are kept for 30 days for investigation. Export files follow JOB-03 (60 minutes), not this rule.

### Why not create jobs in the same transaction?

Since April 2026, Procrastinate can create a job on a database connection that you manage yourself (PR #1508), which allows jobs to commit atomically with application data. With a SQLAlchemy `AsyncSession` this means passing the session's underlying psycopg connection to `configure(connection=...)`. We do **not** rely on this for now. The outbox already guarantees consistency, and creating every job from the relay keeps one path for all jobs. The validation spike checks whether the feature works with our setup, in case a later feature needs it.

## Consequences

### Positive

- **Fewer stateful systems.** Jobs are backed up, restored and replicated with the database. They are covered by the confirmed RPO of 24 hours, and the proposed pgBackRest design exceeds it. Redis holds no durable data, so it needs no persistence or backups.
- **Meets JOB-01 directly:** durable PostgreSQL jobs and no broker.
- **Consistency:** jobs always match committed data, through the outbox.
- **Visibility:** waiting, failed and stuck jobs can be queried with SQL and shown on a Grafana dashboard. Procrastinate also has a command-line tool for inspecting and retrying jobs.
- **One image for all workers.** The worker runs jobs, periodic tasks and the relay. The export worker runs the same image with different queue settings. There is no separate scheduler container.

### Negative and risks

- **Extra database load:** job polling, row updates and `LISTEN` connections. This is negligible at our volume, but job tables need regular clean-up (vacuum, deletion of old jobs).
- **Connection pooling:** `LISTEN/NOTIFY` does not work through PgBouncer in transaction mode. If a pooler is added later, workers and the relay must connect directly or through session-mode pooling.
- **Smaller community than Celery,** and fewer ready-made integrations. Mitigation: the job code is wrapped in our own thin `worker/` module, so a later switch would affect only that module.
- **No built-in workflows** (chains, chords). We do not need them.
- **psycopg 3 instead of asyncpg:** asyncpg is slightly faster in benchmarks, but that does not matter at this scale.
- **Stuck jobs:** if a worker is killed during a job, the job stays marked as running. Configure Procrastinate's stalled-job detection and retry, keep the export lease in `export_job`, and alert on jobs that run longer than expected.
- **Render resource limits** are outside Procrastinate. The export worker needs container CPU and memory limits and a limited render subprocess (JOB-05).

## Validation (spike before GATE-I2, about 2–3 days)

1. Run FastAPI, SQLAlchemy async and Procrastinate with psycopg 3 against PostgreSQL 18 in testcontainers.
2. Write outbox rows → relay → jobs. Kill the relay and the worker at random points and check that every committed event produces exactly one *effective* job (duplicate attempts allowed; side effects not duplicated).
3. Run two workers and check that periodic tasks are created once per period.
4. Measure the delay from commit to Redis publish under a simulated burst (target: p95 under 100 ms, to fit the 1-second goal of RT-01).
5. **Exports:** kill the export worker during a render and check that the job is recovered, retried within the attempt budget and published once. Check that a terminal failure (permission or disclosure revision) is not retried. Check that a repeatedly crashing render stops at the budget and becomes a visible failed job (JOB-02).
6. Optional: create a job on the `AsyncSession`'s connection (external-connection feature) and check that it is rolled back with the transaction.

If the spike fails on points 2–5, re-open this ADR. A Redis-backed fallback (Taskiq or SAQ) would conflict with JOB-01's "no additional broker" and would need a recorded decision change. The outbox design stays the same in either case.

## Change history

| Date | Change |
|---|---|
| 2026-12-02 | First draft, for architecture v0.2 |
| 2026-12-02 | Revised for architecture v0.3: the queue now also runs export jobs. Added the mapping to specification JOB-01–JOB-05, the `exports` queue and export worker, and export validation cases. Removed notifications, automations, attachments and imports as jobs. Webhooks marked as later (DEC-19). Recovery wording aligned with the confirmed RPO |
| 2026-12-02 | Revised for architecture v0.4: added the nightly rank rebalancing job for manual card order (DEC-23) to the job list and the `default` queue |
