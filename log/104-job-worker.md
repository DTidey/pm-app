# Packet 104: the job worker foundation (I3-18)

## 2026-12-24: dependency and migration

- The `spike` group held only Procrastinate. An empty group is legal for uv, but it has no purpose. The group is removed, and the spike targets run `uv run pytest` without `--group spike`. `uv lock` changed only the `pm-app` entry: the package moved from `spike` to the runtime list. No version changed.
- The runtime pin test allows the 3.12 line. A Dependabot patch bump passes. A minor bump fails the test, because a Procrastinate minor release can change the schema, and then it needs its own Alembic migration.
- `op.execute(str)` wraps the schema in `text()`. The schema holds `%` in `RAISE` texts and `::` casts. SQLAlchemy doubles `%` for the psycopg paramstyle and leaves `::` alone, so the statements reach PostgreSQL unchanged. The migration tests prove that the schema runs on the migration connection.
- The downgrade cannot drop the tables first: some functions return the `procrastinate_jobs` row type. It cannot drop the functions first: the triggers use them. So it drops the 7 triggers, then the functions, the tables and the types. No `CASCADE`, so a foreign object that depends on them stops the downgrade instead of disappearing.
- `EXECUTE` on functions is also granted to PUBLIC by default. The grant test therefore reads `aclexplode(proacl)` for an explicit entry of the runtime role, not `has_function_privilege()`. The migration does not revoke the PUBLIC grant. The spec row does not ask for it, and the functions run with the privileges of the caller.
- The injected failure replaces `HeadMaintainer.update_to_step` for the `0014` step. That method writes the revision. It runs after `upgrade()` of `0014`, in the same transaction, so this is exactly "after the schema statements and before the revision update". The test also counts the objects inside the open transaction. This shows that the schema statements ran.
- Autogenerate saw the four Procrastinate tables as tables to drop. The `include_name` hook in `pm.db.tables` leaves out every table with the `procrastinate_` prefix. An adversarial test shows that without the hook the difference is exactly those tables and their indexes.

## 2026-12-24: relay, purge and stalled jobs

- Cursor row: the spec 065 row lists tables, not data. The relay creates `('jobs', 0)` at start-up with `ON CONFLICT DO NOTHING`. This uses the `INSERT` grant of the row. Start at 0, not at the highest `pos`: the first start then reads every event that the purge kept. With no job kind, this only moves the cursor.
- Purge without the cursor row: ARCHITECTURE.md 5.5 applies the cursor rule "when the jobs consumer exists". A missing row means that no worker started yet. The purge then uses the 24-hour rule alone, so a stack without the worker does not keep every row forever. With no job kind in I3-18, the purge cannot delete an event that a job needs. I3-19 can seed the cursor in `0015` if it wants the stricter rule from the migration on. This is a follow-up.
- The relay tables are in `pm.worker.models`, not `pm.live.models`. Packet 100 edits `api/src/pm/live/`, so the new tables stay out of that package. `pm.live.purge` imports them.
- Crash points: the tests raise inside the batch transaction at the three points. A raised exception and a process death both end with a rollback of the open transaction. The ADR-0008 spike already showed the real kill case with this design (validation 2 and 6).
- `outbox_job_effect` has no job ID column, unlike the spike. The spec row lists `(event_id, job_kind)` only, and the runtime role has no `UPDATE` on it.
- Stalled-job budget: `attempts` counts the ended runs. The stalled run is run `attempts + 1`. `retry_job()` adds 1 to `attempts`, and `finish_job(failed)` of a `doing` job does too. So a budget of 3 ends with `attempts = 3`.
- A task without `max_attempts` has an unlimited Procrastinate retry. The stalled-job task treats it as a budget of 1 run. Spec 065 says "when the remaining budget cannot be established, the row becomes failed". The same rule keeps JOB-02 bounded here.
- The stalled-job task reads the `default` queue only. The export worker of Increment 6 owns the `exports` queue and its DEC-34.1 check.
- The worker heartbeat interval stays at the Procrastinate default of 10 seconds. The stalled-worker prune limit is 60 seconds, the same as the stall limit of ARCHITECTURE.md 7.3. Otherwise a pruned worker leaves `worker_id` null, and its jobs show as stalled before 60 seconds.

## 2026-12-24: Compose and entry point

- One `worker` service in both `prod` and `dev`. It forwards `PM_DATABASE_URL` only. `PM_ENVIRONMENT` gates only the test TLS switch, which the worker does not need.
- The image `HEALTHCHECK` probes port 8000. The worker serves no HTTP, so the service turns the check off. `up --wait` then waits for the running state. A worker health check is a follow-up for the monitoring of ARCHITECTURE.md 13.
- The `dev` profile has no hot reload for the worker. A developer rebuilds the image after a change under `api/src`.

## 2026-12-24: inventory gates of the full run

- The first full `make test` found five review gates, all expected for a new service and new grants:
  - the README grant block must equal the `RUNTIME_GRANTS` of every revision. The sequence grants of `0014` moved into `RUNTIME_GRANTS`, so the README can list them as lines. The function grants stay a separate statement. PostgreSQL gives `EXECUTE` to PUBLIC by default, so the README names them in prose.
  - the lock inventory lists the cursor `FOR UPDATE` and the relay advisory lock as "other table". Earlier packets added such sites without a change to spec 035.
  - the e2e runner model and the image test knew `worker` as an unknown command or no service.
- `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello` failed once in the full run (HTTP 403 at the hello) and passed alone. It is a timing test under host load, and this packet does not touch the live path.

## 2026-12-24: review fixes

- Relay failures: the loop caught only driver, SQLAlchemy and OS errors. A missing task (`KeyError`), bad job arguments and Procrastinate's `ConnectorException` ended the relay task in silence. The installed 3.12.0 source wraps every `psycopg.Error` of a connector call in `ConnectorException`. The loop now catches `Exception`, logs the class name and retries after 1 second.
- Relay watch: `run()` now waits for the first of the relay task and the worker task. A relay end stops the worker and raises `RelayStopped`. The process exits non-zero, and Compose restarts it.
- Check of every background task of the worker:
  - relay loop: retries every `Exception` with a log line.
  - relay task: `run()` watches it and stops the process when it ends.
  - stalled-job task: a Procrastinate job. A failure logs at ERROR and marks the job `failed`. The deferrer defers it again in the next minute.
  - Procrastinate side tasks (deferrer, heartbeat, listener): a failure logs at ERROR and stops the worker. Then `run()` returns, and Compose restarts the process.
  - `__main__`: a settings error or an error of `run()` ends `asyncio.run()` with an exception, so the exit status is non-zero.
- Single relay: a new test shows that a second relay waits on the advisory lock and creates no job. It takes over when the first stops. The test reads `pg_locks` for the holder and the waiter.
- Start-up test: the stalled-job task runs once a minute. Its wait now has a deadline of 150 seconds.
- Purge cursor: I3-19 must seed the `jobs` cursor in `0015` before the first job kind. The PR draft and the spec state this as a requirement.
- Final checks: the first `make test` lost its pytest base temp folder during the run (517 setup errors, no failed assertion). A rerun with a new folder passed 5190 tests. The full e2e run failed `at108-first-frame.spec.ts:272` once, a timing failure that packets 095 and 096 also saw. The `at108` project alone passed.
