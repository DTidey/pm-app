# ADR-0008: Background job queue

| | |
|---|---|
| **Status** | Accepted (DEC-52.1, 2026-12-20). It replaces the arq choice in ARCHITECTURE.md v0.1 (revised 2026-12-20, DEC-52.1) Superseded by DEC-52.1: "Proposed (replaces the arq choice in ARCHITECTURE.md v0.1)" |
| **Date** | 2026-12-02 (revised for architecture v0.6, the re-check of the independent review and DEC-29. Revised for architecture v0.7 and DEC-30. Revised for architecture v0.8 and DEC-31.5. Revised for DEC-34 on 2026-12-05. Accepted on 2026-12-20, DEC-52.1) |
| **Related** | ARCHITECTURE.md v0.8 sections 4.5 (lock order), 5.3 (manual card order and rank repair), 6 (real-time and outbox, especially 6.2 ordering and relay), 7 (background work and JOB-01–JOB-05), 12 (deployment), 16.1 (engineering items). Specification contracts JOB-01–JOB-05, decisions DEC-08, DEC-29, DEC-30, DEC-31 and DEC-34 (07-decision-register). Spike results: `docs/reviews/adr-0008-spike.md`. ADR-0009 (live updates, Accepted) takes over the live consumer (DEC-45.3) (revised 2026-12-08, DEC-45) DEC-52 (07-decision-register) accepts this ADR (revised 2026-12-20, DEC-52) |

## Context

The application needs background work for:

- **PDF and CSV exports** (JOB-01–JOB-05). These can take minutes, must survive crashes and must respect resource limits.
- Custom field maintenance: option removal and safe type conversions, each in one transaction (01-work-management, CF-10).
- Scheduled jobs: (revised 2026-12-02, DEC-29)
  - export file expiry every few minutes (a `DELETE` of expired rows, DEC-29.2)
  - the hourly display-ID high-water mark for the off-host security log (DEC-29.6)
  - outbox and session purges. C (DEC-45.17): Until the worker exists, the API process runs these purges at start-up and every hour, with the 90-day notification purge. (revised 2026-12-08, DEC-45) P (spec 065, DEC-52.16): These purges stay in the API process after the worker exists. (added 2026-12-20, DEC-52.16)
  - stalled-job retry
  - the periodic check of running exports (DEC-34.1) (added 2026-12-05, DEC-34)
  - nightly job-table clean-up. P (spec 065, DEC-52.16): The 90-day notification purge runs in the API process, with the outbox and session purges. (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "nightly retention and job-table clean-up."
- Nightly rank repair for manual card order. It rewrites long fractional-index keys for each board column, only if the benchmark shows a need (DEC-23, ARCHITECTURE.md section 5.3).
- Not adopted (DEC-31.3): an hourly Okta user-status check (OPS-02 automation option). DEC-31.3 closed open item OI-04. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Later, if approved: an hourly Okta user-status check (OPS-02 automation option, open item OI-04)."
- Later, after the first release: webhook delivery with retries (DEC-19).

In-app notifications are not jobs. The application writes them in the same transaction as the business event (01-work-management, NT-02).

The load is small: 20–30 active users, with at most a few hundred jobs a day.

Version 0.1 chose **arq** (async, Redis-backed), with Celery as the fallback. Since then, three things changed:

1. **arq changed to maintenance-only mode in October 2025** (python-arq/arq issue #510). Its maintainers fix only critical security issues. It is a poor choice to start a new multi-year project on it.
2. **The architecture uses a transactional outbox** (section 6). Every change writes an event row in the same transaction as the data. The jobs that react to a change must match the committed changes. There must be no job for a rolled-back change, and no lost job for a committed change.
3. **Specification v1.11 sets the export contract.** JOB-01 requires a durable PostgreSQL job, a separate same-image worker, leases with crash recovery and no additional broker. JOB-02 requires bounded retries and terminal failures. The queue now runs these export jobs as well as maintenance work.

## Decision drivers

- **Correctness:** jobs must line up with committed data.
- **Specification fit:** durable PostgreSQL jobs and no broker (JOB-01).
- **Simple operations** (quality goal 5): fewer stateful services to run, monitor and back up.
- **Async-native,** to be compatible with FastAPI and SQLAlchemy async code.
- **Periodic tasks built in,** that run exactly once per period, also when there are several workers.
- **Inspectable:** operators can see waiting, failed and stuck jobs without special tools.
- **Actively maintained.**

## Options considered

| Option | Storage | Assessment |
|---|---|---|
| **arq** | Redis | Async and simple, but maintenance-only. Jobs live in Redis, so Redis will need persistence and backups. Redis will also act as a broker, which is against JOB-01. **Rejected.** |
| **Celery** | Redis or RabbitMQ broker | Mature and widely used, but sync-first, heavier than we need, and needs a broker (against JOB-01). To keep jobs consistent with the database it needs `on_commit` handling. **Rejected.** |
| **Dramatiq, Taskiq, SAQ** | Mostly Redis or RabbitMQ | Reasonable libraries, but they keep a second system as the job store. Not evaluated further because a PostgreSQL-backed queue fits the drivers better. |
| **Procrastinate** | PostgreSQL | Jobs are rows in our database. Async (psycopg 3). Workers claim jobs with `SELECT ... FOR UPDATE SKIP LOCKED` and are woken by `LISTEN/NOTIFY`. Has periodic tasks, retries, queues and locks. **Chosen.** |
| Write our own on PostgreSQL | PostgreSQL | Possible with `SKIP LOCKED`, but we must then write our own retries, periodic tasks and administration view. **Rejected.** |

## Decision

Use **Procrastinate** with the **psycopg 3** async connector. Use psycopg 3 as the SQLAlchemy driver too (`postgresql+psycopg`), so the whole application uses one driver.

### How Procrastinate satisfies the specification's job contracts

C (DEC-08, selected by DEC-31.1): the contracts JOB-01–JOB-05 in the first column. P (DEC-08, DEC-31.2): the renderer library of JOB-05 (WeasyPrint). C (DEC-52.1, DEC-52.2): the choice of Procrastinate, which is the decision of this ADR, pinned exactly as `procrastinate==3.12.0`. This ADR is Accepted. (added 2026-12-04, DEC-31) Superseded by DEC-31: the table rows had no marker and were proposed with this ADR. (revised 2026-12-20, DEC-52.1) Superseded by DEC-52.1: "P (DEC-08, DEC-31.2): the renderer library of JOB-05 (WeasyPrint) and the choice of Procrastinate, which is the decision of this ADR. This ADR stays Proposed."

| Contract | Procrastinate provides | The application adds |
|---|---|---|
| JOB-01 durable PostgreSQL job, no broker | Jobs are rows in PostgreSQL. No broker. Live updates use PostgreSQL `LISTEN/NOTIFY` (DEC-30.2) (revised 2026-12-02, DEC-30) | `export_job` table with actor, report, mode, filters, state, attempts and safe error |
| JOB-01 separate same-image worker, one render at a time | Workers select queues and concurrency | `export-worker` Compose service on the same image, `exports` queue only, concurrency 1 |
| JOB-01 leases and crash recovery | Worker heartbeats and stalled-job detection. Procrastinate is the only retry owner: its worker heartbeat is the lease | Attempt number on `export_job`, claimed monotonically. Publication in one transaction that inserts the file and marks the job done, with the attempt number checked, so an obsolete attempt never publishes. No second lease or expiry check in the application (revised 2026-12-02, N-008, DEC-29) |
| JOB-02 bounded retries and terminal failures | Retry strategy with a maximum attempt count and backoff | Exception types for validation, permission and disclosure-revision failures that are never retried. One export per user and 20 queued overall, enforced in `export_job` |
| JOB-03 consistent snapshot and private files | — | Bounded read-only snapshot. Files stored in the unlogged `export_file` table in PostgreSQL. Authenticated download. Expiry is a `DELETE` by a periodic job on the `default` queue. No volume (revised 2026-12-02, N-007, DEC-29) |
| JOB-04 disclosure revision | — | Revision captured at request and with the data. Checked at snapshot, at publication (under the revision row lock, in the lock order of ARCHITECTURE.md section 4.5) and on download |
| JOB-05 safe rendering | — | C (DEC-34.2): a separate render container with `network_mode: none` and no secrets, input over a pipe or socket. P: WeasyPrint fetcher restrictions and resource limits, the image of the render container and the transport details (revised 2026-12-05, DEC-34) Superseded by DEC-34: "Render subprocess with no database credentials and no network, input over a pipe." |

### How it is used

1. **Request handlers do not create jobs directly.** They write data, `activity` and `outbox` rows in one transaction (section 6). This applies to user-started jobs too: an export request writes the `export_job` row and its outbox event together.
2. **Event order.** Each event-writing transaction allocates the outbox position `pos` as its last step, under a short transaction-level advisory lock, and then commits (ARCHITECTURE.md section 6.2). A lower `pos` is therefore always committed or rolled back before a higher one exists. The relay reads `pos > cursor` in order and skips permanent gaps. There is no "oldest open transaction" gate, so a long read-only export snapshot or an unrelated open transaction cannot hold back events, job creation or access-change signals. Trade-off: the advisory lock serialises the final step of every event-writing transaction. At this scale it takes a few milliseconds, and the lock wait is monitored. (revised 2026-12-02, R-010)
3. The **outbox relay** runs in the worker process. Only one relay is active at a time, enforced by a PostgreSQL advisory lock. It has one consumer with a persisted cursor in `outbox_relay_progress`: (revised 2026-12-02, R-017) C (DEC-45.3): The live consumer moves to ADR-0009. The relay keeps the jobs consumer only. (revised 2026-12-08, DEC-45) Superseded by DEC-45: "It has two consumers with persisted cursors in `outbox_relay_progress`:"
   - the **jobs consumer** creates the jobs that react to a batch of events (exports, custom field maintenance, and webhook deliveries if they are added later) and advances its cursor in **one transaction** on its own connection. A unique `(event_id, job_kind)` row is written in the same transaction. An event therefore produces each job exactly once.
   - the **live consumer**: C (DEC-45.3): none. The live hub in the API process reads the outbox directly (ADR-0009). (revised 2026-12-02, DEC-30) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "the **live consumer** sends each event to the API's live hub through PostgreSQL `LISTEN/NOTIFY` (DEC-30.2), with `pos` and `prev_pos`. Then it advances its cursor. A crash between the two sends the event again, and the live hub drops a `pos` it has already processed."

   C (DEC-45.3): The live path does not use the relay. A relay failure therefore stops no live events. (revised 2026-12-02, DEC-30) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "The consumers are independent. A failure of the live consumer stops only live events. Jobs, including export admission, are still created."

   Procrastinate can still start a job again after a stalled worker, so every job stays **idempotent**. For example, an export job first claims its work with a conditional `UPDATE export_job ... WHERE state IN ('queued', 'running') AND attempt < :attempt` that records the attempt number. A late claim by an older attempt changes nothing. (revised 2026-12-02, N-008)

   An obsolete attempt can still return normally and complete the shared Procrastinate job while the newer attempt renders (validation 8). If the newer attempt then dies, the periodic check of item 6 recovers the export (C, DEC-34.1). (added 2026-12-05, DEC-34)
4. **Periodic tasks** use `@app.periodic(cron=...)`. Procrastinate makes sure each period runs once, however many workers there are. Cron expressions are in UTC. Procrastinate schedules a missed period only within a bounded delay. The workers therefore run overdue clean-up once at start-up. (revised 2026-12-02, R-040) P (spec 065, DEC-52.16): The API process runs the catch-up of the outbox, notification and session purges at its own start-up. (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "The workers therefore run overdue clean-up and purges once at start-up."
5. **Queues:** (revised 2026-12-02, R-018) (revised 2026-12-02, N-018, DEC-29)
   - `default`: custom field maintenance, rank repair, stalled-job retry, export file expiry, the display-ID high-water mark and other periodic tasks. P: the periodic check of running exports (DEC-34.1) also runs on this queue. (added 2026-12-05, DEC-34) C (DEC-45.17): Until the worker exists, the API process runs the outbox and session purges (refer to "Context"). (revised 2026-12-08, DEC-45) P (spec 065, DEC-52.16): The API process runs the outbox, notification and session purges, also after the worker exists. When the ADR-0008 jobs consumer exists, the purge also keeps the rows after its persisted cursor. `purge_outbox()` then reads that cursor. (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "the display-ID high-water mark, outbox and session purges and other periodic tasks."
   - `exports`: PDF and CSV exports, served only by the export worker, one at a time.
   - `webhooks`: only if webhooks are added after the first release (DEC-19).

   A long export never delays `default`, because separate containers serve the queues. We removed the `export-files` queue: export files are in PostgreSQL (DEC-29.2), so no container needs a volume mount. The export worker runs one worker process (ARCHITECTURE.md section 12.1).
6. **Retries (revised 2026-12-02, R-019):** Procrastinate is the **only** retry owner. Its worker heartbeat is the lease. A slow attempt keeps its lease while its worker sends heartbeats. A periodic stalled-job retry re-queues a job when its worker heartbeat stops, within the JOB-02 attempt budget. The application has no second lease or expiry check. An attempt claims the job only with a higher attempt number than the stored one. Publication inserts the file into `export_file` and marks the job done in one transaction, with a compare-and-set on the attempt number. An attempt that Procrastinate replaced therefore cannot publish, and it leaves no stored file. Its temporary files are in the export worker's private `tmpfs`, which the next attempt empties. (revised 2026-12-02, N-007, N-008, DEC-29)

   C (DEC-34.1): a periodic check finds each `running` export whose Procrastinate job is not `doing`, and recovers it. No export stays `running` without a live job. P: the check runs on the `default` queue. P: the recovery action is a re-queue within the JOB-02 attempt budget, and a terminal failure at the budget. P: the period and the detection query. P: how the check treats an export whose newer attempt still renders (a concurrent attempt), as part of the detection query and the recovery action. (added 2026-12-05, DEC-34)

   P: the stalled-job retry checks the JOB-02 budget itself and fails the job at the budget. The reason is that Procrastinate's `retry_job()` does not apply the retry strategy (spike record, section 3.1, item 2). (added 2026-12-05, DEC-34)
7. **Locks:** use `queueing_lock` (allows at most one *waiting* copy) for periodic and maintenance tasks. The relay's `(event_id, job_kind)` row deduplicates event-driven job creation, not `queueing_lock`. Avoid `lock` (one *running* copy at a time) unless it is really necessary. If a worker is killed during a job, that job stays marked as running. It then blocks every later job with the same lock until someone takes action on it.
8. **Clean-up:** a nightly task deletes finished jobs older than 14 days. Failed jobs are kept for 30 days for investigation. For export files, the JOB-03 rule (60 minutes) applies, not this rule. P (spec 065, DEC-52.16): The clean-up keeps every job row that an active `field_change` names. (revised 2026-12-20, DEC-52.16)

### Why not create jobs in the same transaction?

Since April 2026, Procrastinate can create a job on a database connection that you manage yourself (PR #1508). Thus jobs can commit atomically with application data. With a SQLAlchemy `AsyncSession`, you pass the session's underlying psycopg connection to `configure(connection=...)`. Request handlers do **not** use this.

The outbox already guarantees consistency, and creating every job from the relay keeps one path for all jobs. The relay's jobs consumer **does** use it on its own connection, so that job creation and the consumer's cursor commit together (revised 2026-12-02, R-017). If the validation spike shows that the feature is not compatible with our setup, the consumer keeps the unique `(event_id, job_kind)` row. Then jobs examine the state before they act. Creation is then at least once, and the effect is still once.

## Consequences

### Positive

- **Fewer stateful systems.** Jobs are backed up, restored and replicated with the database. The confirmed RPO of 24 hours covers them. The central database service provides backups, point-in-time recovery and restore (DEC-31.5). Evidence that it meets the RPO is open item OI-11. Live events also use PostgreSQL `LISTEN/NOTIFY`, so no other stateful service runs (DEC-30.2). Export files are also in PostgreSQL, in an unlogged table. Thus there is no export volume to mount or clean, and backups hold no file data (DEC-29.2). (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31)
- **Meets JOB-01 directly:** durable PostgreSQL jobs and no broker.
- **Consistency:** jobs always match committed data, through the outbox.
- **Visibility:** operators can query waiting, failed and stuck jobs with SQL and show them on a Grafana dashboard. Procrastinate also has a command-line tool that examines and retries jobs.
- **One image for all workers.** The worker runs jobs, periodic tasks and the relay. The export worker runs the same image with different queue settings. There is no separate scheduler container.

### Negative and risks

- **Extra database load:** job polling, row updates and `LISTEN` connections. This is negligible at our volume, but job tables need regular clean-up (vacuum, deletion of old jobs).
- **Connection pooling:** `LISTEN/NOTIFY` does not operate through PgBouncer in transaction mode. If a pooler is added later, workers and the relay must connect directly or through session-mode pooling. The central PostgreSQL instance must allow this and give enough connections (open item OI-13, DEC-31.5). (revised 2026-12-02, DEC-31)
- **Smaller community than Celery,** and fewer ready-made integrations. Mitigation: we wrap the job code in our own thin `worker/` module. Thus a later switch will affect only that module.
- **No built-in workflows** (chains, chords). We do not need them.
- **psycopg 3 instead of asyncpg:** asyncpg is slightly faster in benchmarks, but that does not matter at this scale.
- **Stuck jobs:** if a worker is killed during a job, the job stays marked as running. Configure Procrastinate's stalled-job detection and the periodic stalled-job retry, and alert on jobs that run longer than expected. Procrastinate is the only retry owner. The application keeps no second lease. (revised 2026-12-02, R-019) The stalled-job retry sees only `doing` jobs. The periodic check of running exports also recovers an export whose job an obsolete attempt completed (C, DEC-34.1, item 6). The stalled-job retry checks the attempt budget itself (P). (added 2026-12-05, DEC-34)
- **Render isolation and resource limits** are outside Procrastinate. The export worker needs container CPU and memory limits. C (DEC-34.2): the renderer runs in a separate render container with `network_mode: none` and no secrets, fed over a pipe or socket (JOB-05, ARCHITECTURE.md section 7.6). The namespace sandbox in the export worker does not run under the Docker default profiles (validation 10). (revised 2026-12-02, R-015) (revised 2026-12-05, DEC-34) Superseded by DEC-34: "The export worker needs container CPU and memory limits and a sandboxed render subprocess with no database credentials and no network, fed over a pipe (JOB-05, ARCHITECTURE.md section 7.6)."
- **Outbox commit lock:** every event-writing transaction takes one advisory lock just before commit (item 2). Lock wait is monitored. Per-stream ordering is the fallback if the wait becomes significant. (added 2026-12-02, R-010)
- **Export files in the database:** database size grows by the active exports only (60-minute retention). The JOB-02 output-size limit bounds each file. PostgreSQL empties an unlogged table after a database crash. If the file of a completed job is lost, the application refuses the download and invites the user to regenerate the file. (added 2026-12-02, DEC-29) The migration (owner) role creates `export_file` and any other unlogged table. The runtime role gets only the data permissions that it needs. These roles and the permission to create unlogged tables on the central instance are open item OI-12 (DEC-31.5). (revised 2026-12-02, DEC-31)

## Validation (spike before GATE-I2, about 2–3 days)

1. Run FastAPI, SQLAlchemy async and Procrastinate with psycopg 3 against PostgreSQL 17 in testcontainers. Version 17 is the version of the central instance (DEC-31.5). (revised 2026-12-02, DEC-31)
2. Write outbox rows → relay → jobs. Kill the relay and the worker at random points. Include points after a live `NOTIFY` and inside the job-creation transaction. Make sure that every committed event produces exactly one job and exactly one effect. Make sure that the live consumer resumes from its persisted cursor. (revised 2026-12-02, R-017) (revised 2026-12-02, DEC-30) Note (C, DEC-45.3): the live part of this point no longer applies. The live consumer moved to ADR-0009, whose "Validation" section covers the live path. (revised 2026-12-08, DEC-45)
3. Run two workers. Make sure that periodic tasks are created once per period.
4. Measure the delay from commit to the hub through PostgreSQL `LISTEN/NOTIFY` under a simulated burst. The target is p95 under 100 ms, to meet the 1-second goal of RT-01. (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) Note (C, DEC-45.3): the hub now reads the outbox directly in the API process. AT-130 measures the live latency (ADR-0009, validation point 10). (revised 2026-12-08, DEC-45)
5. **Exports:** kill the export worker during a render. Make sure that the job is recovered, retried within the attempt budget and published once. Make sure that a terminal failure (permission or disclosure revision) is not retried. Make sure that a repeatedly crashing render stops at the budget and becomes a visible failed job (JOB-02).
6. **External connection (required for the relay):** create jobs on the relay's own connection. Make sure that they roll back with the transaction and commit with the cursor update. (revised 2026-12-02, R-017)
7. **Open transaction (added 2026-12-02, R-010):** hold an open write transaction that has a transaction ID, and a long `REPEATABLE READ` export snapshot. While both are open, make sure that:
   - an unrelated task move reaches another browser within the RT-01 target
   - an access change closes a subscription within 5 seconds
   - a new export request is admitted.

   Measure the outbox lock wait under a write burst.
8. **Slow attempt overlapping a retry (added 2026-12-02, R-019) (revised 2026-12-02, N-007, N-008, DEC-29):** stop an attempt's worker heartbeat while the attempt continues to render, so that Procrastinate retries the job. Make sure that:
   - only one attempt publishes
   - the obsolete attempt stores no file
   - a late claim by the obsolete attempt does not overwrite the newer attempt number
   - expiry deletes the file 60 minutes after publication
   - physical and logical backups hold no `export_file` data.
9. **Start-up catch-up (added 2026-12-02, R-040) (revised 2026-12-02, DEC-30):** stop all workers past a clean-up period. Make sure that the start-up catch-up runs. DEC-30.2 removes the separate live-event service, so the steps for its loss and restart no longer apply.
10. **Render sandbox (added 2026-12-02, R-015):** in the deployed container runtime, make sure that the render subprocess cannot:
    - open a network connection
    - read secret files
    - use an inherited file descriptor.

    If the sandbox cannot run there, choose the separate render container (ARCHITECTURE.md section 7.6).

C (DEC-52.1): This ADR is Accepted. Increment 3 builds the `worker` service with Procrastinate and the relay jobs consumer. P (spec 065, DEC-52.16): CF-10 is the first job, and the export fixes come in Increment 6. The re-open gate applies to each job kind. The CF-10 job needs points 1, 2, 3, 4, 6, 7 and 9, and they pass. Points 5, 8 and 10 gate the export jobs in Increment 6, with the DEC-34 fixes. If a point that a job kind needs fails, re-open this ADR for that job kind. (revised 2026-12-20, DEC-52.1) Superseded by DEC-52.1: "If the spike fails on points 2–9, re-open this ADR." A Redis-backed fallback (Taskiq or SAQ) will conflict with JOB-01's "no additional broker". It will also need a recorded decision change. The outbox design stays the same in either case.

## Validation result

(added 2026-12-05, DEC-34)

The spike ran on 2026-12-05 (packet 010, PR #32). `docs/reviews/adr-0008-spike.md` records the result of each point:

- Pass: points 1, 2, 3, 4, 6, 7 and 9.
- Partial: point 5. The four export cases pass. The recovery fails when an obsolete attempt completed the job before the newer attempt died.
- Fail: point 8, in the obsolete completion case. The other checks of point 8 hold. The logical-backup check holds only with `pg_dump --no-unlogged-table-data` (open item OI-11).
- Fail: point 10. The namespace sandbox does not start under the Docker default profiles.

DEC-34 answers points 8 and 10:

- DEC-34.1 selects a periodic check of running exports ("How it is used", item 6).
- DEC-34.2 selects the separate render container (ARCHITECTURE.md section 7.6).

The fixes are not built yet. P (spec 065, DEC-52.16): Point 8 gates the export jobs in Increment 6, not the CF-10 job. C (DEC-52.1): The approver decided the status of this ADR on 2026-12-20. It is Accepted. (revised 2026-12-20, DEC-52.1) Superseded by DEC-52.1: "Point 8 is in the range 2–9 of the rule above." and "The approver decides the status of this ADR (spike record, follow-up 1). This ADR stays Proposed."

P (spec 065, DEC-52.16): The first job is the CF-10 option mapping and type conversion (01-work-management, CF-10), in Increment 3. The CF-10 job needs points 1, 2, 3, 4, 6, 7 and 9, and they pass. Points 5, 8 and 10 are export cases for Increment 6, with the DEC-34 fixes. They do not block CF-10, because the CF-10 job renders nothing and stores no file. (added 2026-12-20, DEC-52.1)

## Change history

| Date | Change |
|---|---|
| 2026-12-02 | First draft, for architecture v0.2 |
| 2026-12-02 | Revised for architecture v0.3: the queue now also runs export jobs. Added the mapping to specification JOB-01–JOB-05, the `exports` queue and export worker, and export validation cases. Removed notifications, automations, attachments and imports as jobs. Webhooks marked as later (DEC-19). Recovery wording aligned with the confirmed RPO |
| 2026-12-02 | Revised for architecture v0.4: added the nightly rank rebalancing job for manual card order (DEC-23) to the job list and the `default` queue |
| 2026-12-02 | Revised for architecture v0.5 and the independent review. R-010: the outbox position is allocated just before commit under a short advisory lock, and the "oldest open transaction" gate is removed. R-017: two relay consumers with persisted cursors, and atomic job creation on the relay's connection. R-018: export file clean-up moved to the `export-files` queue in the export-worker container. R-019: Procrastinate is the only retry owner, with per-attempt paths. R-015: sandboxed render subprocess. R-040: start-up catch-up. R-025: rank rebalancing reduced to measured repair. R-027: custom field conversion in one transaction. Validation points 6–10 added or revised |
| 2026-12-02 | Revised for architecture v0.6, the re-check of the independent review and DEC-29. DEC-29.2: export files stored in the unlogged `export_file` table and published in one transaction with the attempt check. Export volume, per-attempt volume paths, orphan clean-up and the `export-files` queue removed. Expiry is a `DELETE` on the `default` queue. N-008: monotonic attempt claim. DEC-29.6: hourly display-ID high-water mark job. N-018: the export worker runs one worker process. OI-10: validation 4 and 9 note the PostgreSQL fan-out proposal. Validation 8 revised. Related sections updated to v0.6 |
| 2026-12-02 | Revised for architecture v0.7 and DEC-30. DEC-30.2 drops Redis. PostgreSQL `LISTEN/NOTIFY` is the live-event fan-out. JOB-01 row: "Redis is used only for live-update pub/sub, never for jobs" replaced. The live consumer sends events through `LISTEN/NOTIFY`. Fewer stateful systems: the Redis sentence replaced. Validation 2: "after a Redis publish" is now "after a live `NOTIFY`". Validation 4: measures commit to the hub through `LISTEN/NOTIFY`. The commit-to-Redis-publish measurement is removed. Validation 9: the Redis loss and restart steps are removed. They were: `/readyz` stays ready, jobs still created, live updates shown as paused, outbox read when Redis returns. The start-up catch-up test stays. Related sections updated to v0.7 |
| 2026-12-02 | Revised for architecture v0.8 and DEC-31.5: the shared central PostgreSQL 17 instance. Validation 1: PostgreSQL 18 is now PostgreSQL 17. Fewer stateful systems: "the proposed pgBackRest design exceeds it" replaced by the central database service and OI-11. Connection pooling: OI-13 added. Export files in the database: migration role and least-privilege runtime role (OI-12). Status stays Proposed. Related sections updated to v0.8 |
| 2026-12-04 | DEC-31 marker part 7: the contracts JOB-01–JOB-05 are C (DEC-08). Procrastinate and WeasyPrint stay P. The Okta user-status check is not adopted (DEC-31.3, OI-04 closed). Status stays Proposed |
| 2026-12-05 | DEC-34, the answers to follow-ups 2 and 7 of the validation spike. JOB-05 row and the risk "Render isolation": the separate render container with `network_mode: none`, no secrets and input over a pipe or socket (C, DEC-34.2). Context, How it is used items 3, 5 and 6, and the risk "Stuck jobs": the periodic check of running exports (C, DEC-34.1). Its queue (`default`), action, period and detection query stay P. The stalled-job retry checks the attempt budget (P). New "Validation result" section: points 1–4, 6, 7 and 9 Pass, point 5 Partial, points 8 and 10 Fail. Related row names DEC-34 and the spike record. Status stays Proposed. Old text is in "Superseded by DEC-34" notes |
| 2026-12-08 | DEC-45, the live updates design (ADR-0009, Accepted). "Context" and item 5: the API process runs the outbox and session purges until the worker exists (C, DEC-45.17). "How it is used" item 3: the live consumer moves to ADR-0009, and the relay keeps the jobs consumer only (C, DEC-45.3). "Validation" points 2 and 4: notes that their live parts no longer apply. The Related row names ADR-0009. Status stays Proposed (DEC-45.4). Old text is in "Superseded by DEC-45" notes |
| 2026-12-20 | DEC-52.1 and DEC-52.2, the Increment 3 design answers (spec 065). Status Accepted. The Date and Related rows name DEC-52. The marker paragraph of the contract table: the choice of Procrastinate is C, pinned as `procrastinate==3.12.0`. "Validation result": the approver decided the status, and CF-10 is the first job. The re-open gate of "Validation" applies to each job kind (P, spec 065). "Context", items 4 and 5: the outbox, notification and session purges stay in the API process (P, spec 065). Item 8: the clean-up keeps the job rows of active `field_change` rows (P). "Validation result": point 8 gates the export jobs, not CF-10 (P). CF-10 as the first job and the export timing are P. The cursor condition of the outbox purge applies only when the jobs consumer exists (P). Old text is in "Superseded by DEC-52.1" and "Superseded by DEC-52.16" notes |

### STE-based (advisory) language pass, 2026-12-02

This pass is STE-based (advisory). It is not STE-compliant (ASD-STE100 Issue 9).

- **Level and mode:** advisory level, `descriptive` mode (25 words at most). The "Validation" steps were judged by hand as `procedural` (20 words at most).
- **Checker counts** (`ste_check.py`, without this section): before, 28 errors and 51 review findings. After, 0 errors and 20 review findings.
- **Remaining review findings:** most are descriptive passives where the actor is not stated (for example "the lock wait is monitored"). The other findings are "see" in its approved meaning and the change history rows. These rows are records and are unchanged.
- **Kept TN/TV words:** the shared project list, plus `SQLAlchemy, psycopg, arq, Celery, Dramatiq, Taskiq, SAQ, RabbitMQ, PgBouncer, pgBackRest, Grafana, testcontainers, tmpfs, cron, heartbeat, lease, spike, snapshot, transaction, advisory lock, cursor, consumer, broker, hub, pub/sub, container, subprocess, pipe, start-up catch-up`.
- **Deliberate deviations:**
  - British spelling (serialised) is kept.
  - The "Validation" checks now use "make sure that", because "check" is a noun only in STE.
  - Item 7 under "How it is used" keeps its imperatives ("use", "Avoid") and "Stuck jobs" keeps "Configure", because they state the decision.
  - Long enumerations in "Context" and "Validation" are now vertical lists.
- **Changed statements that come from confirmed (C) requirements:** none. The JOB-01–JOB-05 contract text and the confirmed RPO are unchanged.
- **Modals and meanings that the requester must examine:**
  - "would" for the rejected options (arq, a Redis-backed fallback) and for a later switch of the `worker/` module is now "will".
  - Own PostgreSQL queue: "would be reinvented" is now "we must then write our own retries, periodic tasks and administration view".
  - Validation 9: "Not needed if OI-10 removes Redis" is now "The Redis part is not necessary …". We think that the start-up catch-up test is still necessary.
  - Validation 9: "the hub catches up from the outbox" is now "the hub reads the missed events from the outbox", because "catch up" is a phrasal verb.
