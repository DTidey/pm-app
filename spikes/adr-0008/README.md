# ADR-0008 validation spike (packet 010)

This folder holds the validation spike of `docs/adr/0008-job-queue.md`. The spike proves or disproves the job queue design. It is not the production job system. The results are in `docs/reviews/adr-0008-spike.md`. The spec is `docs/specs/010-job-queue-spike.md`.

The folder also holds point 11 (packet 014). It is not an ADR-0008 validation point. It tests the "check before send" of `docs/ARCHITECTURE.md` 6.3 (C, DEC-29.3). Its results are in `docs/reviews/check-before-send-spike.md`. Its spec is `docs/specs/014-check-before-send-spike.md`.

The `pm` package never imports this code. An import-linter contract in `pyproject.toml` enforces this rule. One spike module, `spike0008/entitlement.py`, imports the read-side `pm` policy code for point 11. `tests/test_spike_isolation.py` allows only this module.

Point 11 database grant: beyond the `pm` migrations, the test role has `SELECT` on the spike `outbox` table. Only the packet 010 hub gap read uses it, in case g. The check before send does not read the outbox.

## Run

```bash
make spike-0008
```

The target runs `uv run --group spike pytest spikes/adr-0008/tests`. It includes point 11. To run point 11 alone:

```bash
make spike-0008-v11
```

 The `spike` dependency group adds `procrastinate==3.12.0`. The default `uv sync`, the production image and `make test` do not install or run it.

The tests need Docker. They start one PostgreSQL 17 container (with TLS) and build the application image for validation 10. Each test uses its own database. The tests remove every container and image tag that they start. If a test stalls on disk I/O, add `PYTEST_ADDOPTS=--basetemp=/dev/shm/<folder>` and delete the folder afterwards.

Each test module writes its measurements to `SPIKE_RESULTS_DIR` as one JSON file, and prints a line that starts with `SPIKE RESULT`.

## Layout

| Path | Purpose |
|---|---|
| `spike0008/schema.sql` | The spike tables. The tests create them in a test database. This is not an Alembic migration |
| `spike0008/outbox.py` | The outbox writer: the advisory lock and `pos` as the last step before commit |
| `spike0008/relay.py` | The relay process: one active relay, the jobs consumer and the live consumer |
| `spike0008/hub.py` | The minimal live hub. It runs in the test process |
| `spike0008/jobs.py` | The Procrastinate application: tasks, periodic tasks, stalled-job retry and start-up catch-up |
| `spike0008/exports.py` | One export attempt: claim, snapshot, render and publication |
| `spike0008/render.py` | The stand-in renderer. It proves the process boundary, not a renderer library |
| `spike0008/sandbox_probe.py` | The validation 10 probe. It runs inside a container |
| `spike0008/worker.py` | The worker process: start-up catch-up, then a Procrastinate worker |
| `spike0008/api.py` | The minimal FastAPI application |
| `spike0008/crash.py` | Named crash points (`SIGKILL` to the own process) and pause points |
| `spike0008/sendcheck.py` | Point 11: the per-connection writer with the check before send, and `CheckedHub`, which extends the hub |
| `spike0008/entitlement.py` | Point 11: the real `pm` board read check, called read-only |
| `tests/test_v01_stack.py` ... `tests/test_v10_sandbox.py` | One test module for each validation point |
| `tests/test_v11_check_before_send.py` and `tests/v11_support.py` | Point 11: cases a-g and the adversarial cases. The database holds the `pm` schema at Alembic head |

## Environment variables

The tests read these variables. The defaults give a run of under 15 minutes on pvectaidev. Point 11 alone takes under 5 minutes.

| Variable | Default | Meaning |
|---|---|---|
| `SPIKE_RESULTS_DIR` | `/dev/shm/spike0008-results` | The folder for the JSON results |
| `SPIKE_V2_EVENTS` | `1000` | Validation 2: the number of events that the writers append |
| `SPIKE_V2_SECONDS` | `180` | Validation 2: the time limit for convergence after the writers finish |
| `SPIKE_V2_SEED` | the current time | Validation 2: the seed of the writers and of the random kills |
| `SPIKE_V3_SECONDS` | `30` | Validation 3: how long the two workers run the periodic task |
| `SPIKE_V4_BURST` | `1000` | Validation 4: the number of events in the burst |
| `SPIKE_V4_WRITERS` | `20` | Validation 4: the number of concurrent writers in the burst |
| `SPIKE_V4_PACED` | `200` | Validation 4: the number of events in the paced run |
| `SPIKE_V7_MOVES` | `20` | Validation 7: the number of unrelated stand-in task moves |
| `SPIKE_V7_BURST` | `300` | Validation 7: the number of events in the write burst |
| `SPIKE_SANDBOX_IMAGE` | not set | Validation 10: an existing image. If it is not set, the test builds the `app` target of the `Dockerfile` |
| `SPIKE_V11_CONNECTIONS` | `30` | Point 11: the number of connections in cases d, e and f |
| `SPIKE_V11_REPS` | `5` | Point 11, case d: the repetitions of the race loop |
| `SPIKE_V11_FRAMES` | `400` | Point 11, cases d and e: the frames in each repetition |
| `SPIKE_V11_REVOKES` | `10` | Point 11, cases d and e: the revocations in each repetition. It must be at least 1 and at most `SPIKE_V11_CONNECTIONS` - 1 |
| `SPIKE_V11_GAP_MS` | `5` | Point 11, cases d and e: the mean gap between two frames, in milliseconds |
| `SPIKE_V11_V05_REPS` | `5` | Point 11, case e: the maximum repetitions of the v0.5 race loop. The loop stops at the first violation |
| `SPIKE_V11_COST_FRAMES` | `100` | Point 11, case f: the frames of each cost run |
| `SPIKE_V11_BATCH` | `10` | Point 11, case f: the batch size of the batched cost run |
| `SPIKE_V11_PACED_FRAMES` | `50` | Point 11, case f: the frames of the paced revocation-wait run |
| `SPIKE_V11_PACED_GAP_MS` | `200` | Point 11, case f: the mean gap between two frames of the paced run |
| `SPIKE_V11_CLOSURES` | `5` | Point 11, case g: the number of revocations |
| `SPIKE_V11_POOL` | `30` | Point 11: the size of the writer connection pool |
| `SPIKE_V11_CHECK_TIMEOUT_MS` | `1000` | Point 11: the lock timeout of the check, in milliseconds |
| `SPIKE_V11_SEED` | the current time | Point 11, cases d, e and f: the seed of the random schedule |
| `SPIKE_V11_ACCESS_CONNECT_TIMEOUT_S` | `10` | Point 11: the connect bound of an access change, in seconds |
| `SPIKE_V11_ACCESS_TIMEOUT_MS` | `60000` | Point 11: the statement bound of an access change, in milliseconds |
| `SPIKE_V11_REP_TIMEOUT_S` | `300` | Point 11, cases d, e and f: the bound of one whole race repetition, in seconds. A breach is a Fail |

The tests set these variables for the relay and worker processes. Production uses minutes where the spike uses seconds.

| Variable | Default | Meaning |
|---|---|---|
| `SPIKE_DSN` | none | The database URL of the test database |
| `SPIKE_HEARTBEAT` | `0.5` | The Procrastinate worker heartbeat interval, in seconds (production proposal: shorter than 60 seconds) |
| `SPIKE_STALL_SECONDS` | `3` | A worker without a heartbeat for this time is stalled (production proposal: 60 seconds) |
| `SPIKE_EXPORT_BUDGET` | `3` | The total number of export attempts (JOB-02. The approved number is still open) |
| `SPIKE_EFFECT_BUDGET` | `20` | The total number of attempts of an event job. It is high, because validation 2 kills workers often |
| `SPIKE_STALL_CRON` | `* * * * * *` | The stalled-job retry: every second (production: every minute) |
| `SPIKE_TICK_CRON` | `* * * * * */2` | The validation 3 periodic task: every 2 seconds |
| `SPIKE_EXPIRE_CRON` | `* * * * * */5` | Export file expiry: every 5 seconds (production: every 5 minutes) |
| `SPIKE_PURGE_CRON` | `* * * * * */5` | Outbox purge: every 5 seconds (production: hourly) |
| `SPIKE_PERIODIC_MAX_DELAY` | `600` | The Procrastinate `max_delay` for periodic tasks, in seconds |
| `SPIKE_OUTBOX_RETENTION` | `24 hours` | The age after which the purge removes outbox rows that both consumers passed |
| `SPIKE_RELAY_BATCH` | `100` | The number of events in one relay batch |
| `SPIKE_RELAY_ATOMIC` | `1` | `0` selects the non-atomic fallback of ADR-0008 for the jobs consumer |
| `SPIKE_CRASH` | not set | Crash points, for example `live_after_notify:0.05` or `jobs_after_defer@3` |
| `SPIKE_PAUSE` | not set | Pause points, for example `export_before_claim:3` |
| `SPIKE_LOG_LEVEL` | `WARNING` | The log level of the relay and worker processes |

A cron expression with six fields has the seconds field last.
