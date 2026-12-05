# ADR-0008 validation spike: results

| | |
|---|---|
| **Document** | `docs/reviews/adr-0008-spike.md` |
| **Date** | 2026-12-05 |
| **Packet** | `docs/specs/010-job-queue-spike.md` |
| **Status** | Evidence for the approver. Not an approval. ADR-0008 stays Proposed |
| **Approver** | To record |

## 1. Purpose and scope

ADR-0008, section "Validation (spike before GATE-I2)", lists 10 validation points. This record gives the result of each point. It is evidence for GATE-I2 (`docs/reviews/gate-i2-evidence.md`, sections 3 and 8, item 5).

The spike proves or disproves the design. It is not the production job system. The code is in `spikes/adr-0008/`. The `pm` package does not import it.

This record changes no requirement, marker, decision, ADR or finding status. The approver records these items.

### 1.1 Result values

| Result | Meaning in this record |
|---|---|
| Pass | The test ran the point as the ADR states it, and every check of the point held |
| Partial | The test ran the point. Some checks held. At least one check held only under a condition that the record names |
| Fail | The test ran the point, and a check did not hold |
| Not run | The test did not run the point |

## 2. Environment

| Item | Value |
|---|---|
| Host | pvectaidev: Ubuntu 26.04.1 LTS, kernel 7.0.14-19-pve, 4 vCPU, 8 GB RAM. Another job can run on this host |
| Docker | Engine 29.10.0, containerd v2.4.2, runc 1.5.3. Security options: AppArmor profile `default`, seccomp profile `builtin`, cgroup namespaces |
| PostgreSQL | 17.12 (`postgres:17.12` pinned by digest) in testcontainers, with TLS (`sslmode=require`), `max_connections=300` |
| Python | 3.14.10 |
| Procrastinate | 3.12.0 (dependency group `spike`) |
| psycopg | 3.3.9, psycopg-pool 3.3.3 |
| SQLAlchemy and FastAPI | 2.1.9 and 0.165.1 |
| Commit | `70b04b4` (`70b04b48af45600d81040000255961b2cdd11a41`): the spike code and the defaults of the run |
| Run | `make spike-0008` on 2026-12-05, 10:14-10:18 UTC. 19 tests passed in 239 seconds. Default repetition counts |
| Repetition counts | Validation 2: 1000 events. Validation 3: 30 seconds. Validation 4: a burst of 1000 events from 20 writers, and 200 paced events. Validation 7: 20 moves and a burst of 300 events from 10 writers |

### 2.1 Spike intervals

The spike uses seconds where production uses minutes. The results depend on these values.

| Setting | Spike | Production proposal (ARCHITECTURE.md) |
|---|---|---|
| Worker heartbeat interval | 0.5 seconds | Not set. It must be shorter than the stall time |
| Stall time (no heartbeat) | 3 seconds (2 seconds in validation 2) | 60 seconds (7.3, P) |
| Stalled-job retry | Every second | Every minute (7.2) |
| Export file expiry | Every 5 seconds (2 seconds in validation 8) | Every 5 minutes (7.2, C) |
| Export attempt budget | 3 attempts | Not approved yet (JOB-02) |
| Procrastinate `max_delay` | 600 seconds (3 seconds in validation 9) | 10 minutes (the Procrastinate default) |

## 3. Results

| Point | What ran | Measured numbers | Result | Test | Limits of the evidence |
|---|---|---|---|---|---|
| 1. Stack | FastAPI `POST /exports` writes `export_job` and its outbox event in one SQLAlchemy async transaction. The relay creates the job. The export worker publishes the file | PostgreSQL 17.12 with TLS. Request to published file in 0.754 seconds. The request created no job directly. One job came from the outbox event | Pass | `spikes/adr-0008/tests/test_v01_stack.py::test_request_to_published_file` | The FastAPI application is a stand-in with two routes. There is no authentication |
| 2. Kills | 4 writers appended 1000 events, and 10% of the transactions rolled back. Two event jobs for each event. The test sent `SIGKILL` to a random process (relay or one of two workers) every 1-3 seconds. Named crash points sent `SIGKILL` inside the job-creation transaction, before and after its commit, after a live `NOTIFY`, and before and after an effect. A second test killed the relay at exact points | 904 events committed, 96 rolled back. 1808 jobs and 1808 effects: exactly one of each for each event and job kind. 0 jobs for rolled-back events. 1840 effect executions: 32 retried executions found the effect and did nothing. 93 `SIGKILL`s: 8 random, 85 at named points (16 inside the job-creation transaction, 7 after a live `NOTIFY`). 96 process starts. The hub received all 904 events, dropped 47 duplicates and needed 0 gap reads. Converged in 44.7 seconds. Exact points: after the second live `NOTIFY` batch, the cursor stayed at 3, and the next relay sent events 4-6 again and no others. After a kill at the third job creation, 0 jobs of the batch survived and the cursor stayed at 10. The next relay created each job once | Pass | `spikes/adr-0008/tests/test_v02_crash_kill.py::test_random_kills_exactly_one_job_and_effect`, `test_named_crash_points_resume_from_cursor` | Stand-in `task.changed` events and an idempotent stand-in effect. One host. Seed 1796465646 repeats the random run |
| 3. Periodic tasks | Two worker processes, started in the same second, ran a periodic task every 2 seconds for 30 seconds | 16 periods. Exactly one job and one run in each period. worker-a deferred 14 periods and worker-b deferred 2 | Pass | `spikes/adr-0008/tests/test_v03_periodic.py::test_two_workers_one_job_per_period` | Both workers use one host clock. Procrastinate keeps only the newest defer row of a periodic task. Thus a worker with a clock far behind can possibly defer an old period again. This run did not test clock skew |
| 4. Commit to hub | Writer commit, `NOTIFY outbox`, relay live consumer, `NOTIFY live`, hub. The delay starts just before `COMMIT` | Burst of 1000 events from 20 writers in 5.56 seconds (180 events per second). Delay: p50 26.45 ms, p95 42.64 ms, p99 57.09 ms, maximum 62.98 ms. Paced run of 200 events: p50 10.31 ms, p95 29.58 ms, p99 95.65 ms. Outbox lock wait in the burst: p50 199.9 ms, p95 251.05 ms, p99 265.84 ms. Lock hold in the burst: p50 9.32 ms, p95 17.7 ms. Lock wait in the paced run: p95 2.26 ms | Pass (target p95 under 100 ms) | `spikes/adr-0008/tests/test_v04_latency.py::test_commit_to_hub_delay_under_burst` | The hub runs in the test process with no WebSocket and no check before send. The database is a local container, not the central instance. The burst writers have no pause between transactions |
| 5. Export recovery | One export worker with concurrency 1, killed with `SIGKILL` during a render and restarted. Terminal failures: a disclosure revision change before the snapshot and during the render, and a suspended user during the render. A render that crashes on every attempt. A worker killed on every attempt | Killed during the render: no renderer survived, attempt 2 published once, recovered 3.83 seconds after the kill. All three terminal failures: 1 attempt, `export_job` failed with the reason, Procrastinate job failed, no file. Crashing render: attempts 1 and 2 retried, attempt 3 failed with `render_failed`. Worker killed every time: the stalled-job retry failed the job at attempt 3 with `attempt_budget`. No fourth attempt | Pass | `spikes/adr-0008/tests/test_v05_export_recovery.py` (4 tests) | The renderer is a stand-in. Budget 3 and the 3-second stall time are spike values. The export worker restart is done by the test, not by Compose |
| 6. External connection | The jobs consumer ran in the test process: a SQLAlchemy `AsyncSession`, and `configure(connection=...)` on the session's psycopg connection | Before commit, another connection saw 0 jobs. After an injected failure before commit: 0 jobs, 0 unique rows, cursor 0. After the commit: 6 jobs, 6 unique rows and the cursor row have one transaction ID (10756). Non-atomic fallback with one crash: 7 jobs, 6 unique rows, 6 effects | Pass | `spikes/adr-0008/tests/test_v06_external_connection.py::test_jobs_roll_back_and_commit_with_cursor`, `test_fallback_creates_at_least_once_effect_once` | The injected failure is an exception, not a process kill. Validation 2 covers the process kills |
| 7. Open transaction | An open write transaction with a transaction ID and an open `REPEATABLE READ READ ONLY` snapshot stayed open during the whole test. Meanwhile, the test ran 20 unrelated stand-in moves and one access change (grant removal, revision bump, `access.changed`). It also sent one export request through FastAPI and a write burst of 300 events from 10 writers | New transactions saw `xmin` = 10822, the transaction ID of the open write transaction. Thus the removed "oldest open transaction" gate holds every new event in this scenario. Moves to a second subscriber: p50 11.47 ms, p95 75.14 ms, maximum 378.05 ms (RT-01 target about 1 second). Access change closed the subscription in 0.011 seconds (limit 5 seconds). Export admitted (job created) in 0.074 seconds and published in 0.414 seconds. Write burst: outbox lock wait p50 171.12 ms, p95 258.04 ms, maximum 294.47 ms. Lock hold p50 18.35 ms, p95 28.1 ms. Commit to hub p95 60.08 ms. Both transactions were still open at the end | Pass | `spikes/adr-0008/tests/test_v07_open_transaction.py::test_open_transactions_hold_back_nothing` | Stand-ins: `task.changed` on `project-board:1` for a task move, in-process subscriptions for browsers, a grant removal for an access change. The hub re-check is the relay path only. The `disclosure_changed` signal of ARCHITECTURE.md 6.4 is not built |
| 8. Slow attempt | The test sent `SIGSTOP` to the export worker during attempt 1. Its renderer continued. A second export worker ran attempt 2. `SIGCONT` resumed attempt 1 while attempt 2 rendered. A second test stopped a worker before its claim. Expiry with a controllable clock. `pg_dump` with and without `--no-unlogged-table-data`, and `pg_basebackup -Ft -X fetch`, each with a logged control marker | Attempt 1 reached publication first and stored nothing (`obsolete_publish`). Attempt 2 published. One file, from attempt 2. The obsolete attempt left no temporary file. Late claim by attempt 1 after attempt 2: no change, attempt number stayed 2. Expiry: files at 59 and 0 minutes stayed, the file at 61 minutes was deleted. Physical backup: no `export_file` data, only the `_init` fork of the table, control marker present. Logical backup with `--no-unlogged-table-data`: no `export_file` data, control marker present. Logical backup with default options: `export_file` data present | Partial | `spikes/adr-0008/tests/test_v08_slow_attempt.py` (4 tests) | The logical-backup check holds only with `--no-unlogged-table-data`. The central database service runs the backups (DEC-31.5, OI-11), so its options are not known. Two export workers run here. Production runs one. `SIGSTOP` stands in for a stalled event loop |
| 9. Start-up catch-up | Clean-up every 15 seconds and `max_delay` 3 seconds. The test stopped all workers past a period. It added a file 61 minutes after publication and old outbox rows. It started a worker 4 seconds after the missed period. A control run used no catch-up | With catch-up: the file was deleted 0.32 seconds after the start, 11 seconds before the next period. The purge removed the 3 rows that both consumers passed and kept the 2 rows beyond the live cursor. Procrastinate deferred no job for the missed period. Without catch-up: the file stayed until the next period, 11.55 seconds after the start | Pass | `spikes/adr-0008/tests/test_v09_catch_up.py::test_start_up_catch_up_runs`, `test_without_catch_up_overdue_work_waits` | Short periods. Only the export expiry and the outbox purge run in the catch-up. The session purge and the other jobs do not exist yet |
| 10. Render sandbox | The probe ran in the application image (Dockerfile target `app`) with the limits `--user 10001:10001 --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 512m --cpus 1 --pids-limit 128`. The renderer started as a new process with `close_fds=True` and an empty environment plus an allowlist. The probe tried a user, mount and network namespace before exec (the bubblewrap method) | Default Docker profiles: `unshare` failed with `EPERM`, so the sandbox did not start. The renderer opened a TCP connection to PostgreSQL and read the secret file. It had no inherited descriptor and no `PM_` variable. It read the parent's environment through `/proc/<parent>/environ` and the parent's secret file through `/proc/<parent>/fd`. With `PR_SET_DUMPABLE` 0 in the parent, both `/proc` paths were denied. Only seccomp relaxed: the network namespace worked, but AppArmor denied the mount, so the secret file stayed readable. Seccomp and AppArmor relaxed: all checks denied. Fallback mechanism (`--network none`, no secret mounted): network unreachable, no secret file | Fail | `spikes/adr-0008/tests/test_v10_sandbox.py::test_render_subprocess_sandbox` | The in-container sandbox cannot run under the default Docker profiles. Relaxing seccomp and AppArmor for the export worker weakens the container. The fallback check is a mechanism check, not a render container. Rootless Docker and a custom seccomp profile were not tried |

### 3.1 Observations

These observations come from the runs. They are not results of a validation point.

1. **Procrastinate job status after an overlap.** In validation 8, obsolete attempt 1 returned normally after its failed compare-and-set. Procrastinate then marked the job `succeeded` while attempt 2 still rendered. When attempt 2 finished, Procrastinate logged an error: the job was "not in doing or todo status". `export_job` stayed correct, because the attempt check decides it. Operators who read the Procrastinate table can see a wrong status for a short time.
2. **The stalled-job retry does not apply the retry strategy.** `get_stalled_jobs()` and `retry_job()` do not check `max_attempts`. `retry_job()` always adds one attempt. The spike's stalled-job task checks the budget itself. At the budget, it fails the Procrastinate job and marks `export_job` failed. Without this check, a worker that dies on every attempt retries forever.
3. **A blocking render stops the heartbeat.** The worker heartbeat runs on the worker's event loop. A render started with a blocking call (`subprocess.run()`) stops the heartbeat, and Procrastinate retries a healthy attempt. The spike awaits the render with `asyncio.create_subprocess_exec()`.
4. **The `(event_id, job_kind)` unique row.** Adversarial check A6 (section 4) ignored the unique row. No test failed. The cursor row lock (`FOR UPDATE`) and the single-relay advisory lock already prevent a second job in the atomic design. The row still maps each event to its job for operators.
5. **Outbox lock wait under a burst.** With 10 or 20 writers and no pause, the lock wait p95 was 251-258 ms. The lock hold p95 was 18-28 ms in the test container, through Docker port mapping and TLS. The wait is the queue of writers behind the hold. ARCHITECTURE.md 6.2 proposes a review of per-stream ordering if the wait exceeds 50 ms at p95 (P). The paced run gave a p95 of 2.26 ms. No `lock_timeout` (2 seconds) occurred.
6. **Commit to hub under a write burst.** In validation 7, commit to hub had a p95 of 60.08 ms in this run. In an earlier run of the same code, it was 311.87 ms, while the workers and the export worker also ran. Validation 4 does not include the workers. The 100 ms target holds for validation 4 in both runs.

## 4. Adversarial checks

Each check is a temporary change to the spike code. We ran the named test, saw it fail, and restored the code. `git status` was clean after each check.

| Check | Change | Test | Outcome |
|---|---|---|---|
| A1 | The publication compare-and-set without `attempt = %(attempt)s` | `test_v08_slow_attempt.py::test_obsolete_attempt_never_publishes` | Failed: attempt 1 (obsolete) published, and the only file came from attempt 1 |
| A2 | Jobs created on the pool, not on the relay's transaction connection | `test_v06_external_connection.py::test_jobs_roll_back_and_commit_with_cursor` | Failed: another connection saw an uncommitted job |
| A3 | No outbox advisory lock | `test_v02_crash_kill.py::test_random_kills_exactly_one_job_and_effect` (400 events) | Failed: the hub missed committed events 51 and 54. The live consumer skipped them |
| A4 | No duplicate check in the hub | `test_v02_crash_kill.py::test_named_crash_points_resume_from_cursor` | Failed: the resent batch was not dropped (0 duplicates instead of 3) |
| A5 | No start-up catch-up in the worker | `test_v09_catch_up.py::test_start_up_catch_up_runs` | Failed: the overdue file stayed for more than 10 seconds |
| A6 | The `(event_id, job_kind)` conflict ignored | `test_v02_crash_kill.py` and `test_v06_external_connection.py` | No test failed. Refer to section 3.1, item 4 |

## 5. Findings that the results serve

This record changes no finding status. The approver records each status in `docs/reviews/gate-i2-evidence.md`.

| Finding | Results that serve it | What the results show |
|---|---|---|
| TS-02 export execution topology | 1, 5, 8, 10 | A durable PostgreSQL job, a separate export worker with concurrency 1, recovery through the heartbeat, bounded retries and terminal failures work. The render sandbox does not run in the deployed runtime (validation 10). Numeric limits are not part of this spike |
| R-010 oldest-transaction gate | 4, 7 | With an open transaction that holds back `xmin`, events, access changes and export admission were not delayed. The outbox lock wait under a burst is above the 50 ms review value of ARCHITECTURE.md 6.2 (section 3.1, item 5) |
| R-015 render subprocess isolation | 10 | The in-container sandbox fails under the default Docker profiles. The fallback mechanism of ARCHITECTURE.md 7.6 holds |
| R-017 relay crash points | 2, 6 | Both consumers survive kills at every named point. The non-atomic fallback is at least once for creation and once for the effect |
| R-019 one retry owner | 5, 8 | Procrastinate's heartbeat is the lease. An obsolete attempt does not publish. The stalled-job retry needs its own budget check (section 3.1, item 2) |
| R-040 start-up catch-up | 9 | The catch-up runs at start. Without it, Procrastinate skips a missed period |
| N-007 clean-up before publication | 8 | An obsolete attempt stores no file. Expiry deletes at 60 minutes. Backups hold no file data only with `--no-unlogged-table-data` for logical backups |
| N-008 superseded attempt publishes | 8 | The attempt check and the monotonic claim stop an obsolete attempt, also when it reaches publication first |
| N-009 outbox purge | 9 | The purge keeps the rows that the live consumer did not pass |

## 6. Follow-ups

These items need a decision or a later packet. This packet does not change the documents.

1. ADR-0008 status: the approver decides whether validation points 1-7 and 9 close the ADR's validation, and records the status.
2. Validation 10 (Fail): ARCHITECTURE.md 7.6 says "If the deployed runtime does not allow the sandbox, a separate render container is used". We recommend that the approver selects the separate render container: `network_mode: none`, no secrets, input over a pipe or socket. A later packet designs and builds it. ARCHITECTURE.md 7.6, 12.1 (`export-worker` row) and ADR-0008 (JOB-05 row, "Render isolation" risk) need this change.
3. Whatever the render boundary, the export worker sets `PR_SET_DUMPABLE` to 0 before it starts a child, or the child runs as another user. Otherwise a same-user child reads the worker's environment and descriptors through `/proc`. ARCHITECTURE.md 7.6 does not name this control.
4. Validation 8 (Partial): ARCHITECTURE.md 7.5 says "Logical backups exclude its data". A default `pg_dump` includes unlogged table data. The central database service must use `--no-unlogged-table-data` (or exclude `export_file` data) for logical backups. We recommend adding this to open item OI-11.
5. The stalled-job retry must check the JOB-02 budget and fail the job at the budget (section 3.1, item 2). ARCHITECTURE.md 7.3 and ADR-0008 item 6 can state this.
6. An export attempt must await the render without blocking the event loop, or the heartbeat stops (section 3.1, item 3). ARCHITECTURE.md 7.6 can state this.
7. The Procrastinate job status can show `succeeded` while a newer attempt runs (section 3.1, item 1). Operator dashboards must read `export_job` for the export state. The production `worker/` module can possibly abort the obsolete attempt instead of returning normally. This needs a design choice.
8. Outbox lock wait: the approver decides whether the burst numbers of section 3.1, item 5 need action. Options in the documents: keep the design (ARCHITECTURE.md 6.2, the wait is monitored), or review per-stream ordering. A measurement on the central PostgreSQL instance gives better numbers than the test container.
9. ADR-0008 item 3 and ARCHITECTURE.md 6.2 say that the unique row makes job creation happen exactly once. In the atomic design, the cursor lock already does this (section 3.1, item 4). The documents can describe the row as a guard and an operator mapping.
10. `docs/reviews/gate-i2-evidence.md`: the approver updates the rows TS-02, R-010, R-015, N-007 and N-008, and section 8, item 5, with this record.
11. The production values are open: heartbeat interval, stall time, attempt budget and backoff (JOB-02, DEC-08). The spike used short values only.
