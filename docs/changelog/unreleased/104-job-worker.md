### Added
- The job worker of ADR-0008 (packet `104-job-worker`):
  - the Compose service `worker` in the `prod` and `dev` profiles, with one Procrastinate worker process on the `default` queue, as the runtime role
  - the `worker` command of the application image
  - the outbox relay with the jobs consumer: its cursor, the `(event_id, job_kind)` guard and job creation in one transaction. No job kind is registered yet
  - a periodic stalled-job task that retries a stalled job within its attempt budget and fails it at the budget
- Migration `0014`: the frozen Procrastinate 3.12.0 schema, the tables `outbox_relay_progress` and `outbox_job_effect`, and their runtime grants (packet `104-job-worker`).

### Changed
- `procrastinate==3.12.0` moves from the `spike` dependency group to the runtime dependencies (DEC-52.2). The `spike` group is removed (packet `104-job-worker`).
- The outbox purge keeps the rows after the cursor of the jobs consumer. Before the worker creates its cursor, the 24-hour rule alone applies (packet `104-job-worker`).
