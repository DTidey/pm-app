# ADR-0008 validation spike (packet 010)

This folder holds the validation spike of `docs/adr/0008-job-queue.md`. The spike proves or disproves the job queue design. It is not the production job system. The results are in `docs/reviews/adr-0008-spike.md`. The spec is `docs/specs/010-job-queue-spike.md`.

The `pm` package never imports this code. An import-linter contract in `pyproject.toml` enforces this rule.

## Run

```bash
make spike-0008
```

The target runs `uv run --group spike pytest spikes/adr-0008/tests`. The `spike` dependency group adds `procrastinate==3.12.0`. The default `uv sync`, the production image and `make test` do not install or run it.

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
| `tests/test_v01_stack.py` ... `tests/test_v10_sandbox.py` | One test module for each validation point |

## Environment variables

The tests read these variables. The defaults give a run of under 15 minutes on pvectaidev.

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
