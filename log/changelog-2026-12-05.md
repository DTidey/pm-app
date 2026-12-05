# Changelog 2026-12-05: packet 010, the ADR-0008 validation spike

Packet: `docs/specs/010-job-queue-spike.md`
Results: `docs/reviews/adr-0008-spike.md`

## Why a separate folder and a separate dependency group

- The spike proves a design. It must not become application code by accident. `spikes/adr-0008/` is outside `api/src`, and an import-linter contract forbids `pm` to import `spike0008` or `spikes`.
- Procrastinate is P (DEC-31.2). The `spike` group keeps it out of `uv sync`, the production image (`uv sync --no-dev`) and CI. `make spike-0008` selects the group with `uv run --group spike`.
- The folder name `adr-0008` has a hyphen, so it cannot be a Python package. The package inside is `spike0008`. The tests put the folder on `sys.path` in their `conftest.py`.
- `make security` now exports every group (`uv export --all-groups`). Without this option, pip-audit never checks a dependency that only the spike installs.
- The spike tests are not under mypy. `make lint` runs without the `spike` group, so mypy cannot resolve Procrastinate there. Ruff checks the spike code.

## Real processes and real signals

- The relay and the workers run as separate processes. Kills are `SIGKILL`, so no `finally` block and no clean-up runs, as with an out-of-memory kill.
- Two kill sources: the test kills a random process every 1-3 seconds, and a process kills itself at a named crash point. Random kills alone do not make sure that the kill happens inside the job-creation transaction or after a live `NOTIFY`. Named points do.
- The test sends signals only to PIDs that it started and to their descendants, from `/proc`. It never uses `pkill` or `killall`, because another job can run on the same host.
- The stand-in renderer sets `PR_SET_PDEATHSIG`, so it dies with its export worker. Validation 5 kills only the worker PID and checks that no renderer survives.

## Procrastinate details that cost time

- `with_connector()` makes a second App. Periodic tasks and `Task.configure()` still use the App that owns the tasks, so the spike points that App at the test database (`jobs.use_dsn()`) instead.
- An externally set pool stays in the connector after `close_async()`. A fresh connector for each database avoids a closed pool in the next test.
- A cron expression with six fields has the seconds field last (croniter). `*/2 * * * * *` means "every second of every even minute".
- `procrastinate_periodic_defers` keeps only the newest row of each periodic task. Validation 3 counts jobs and runs, not defer rows.
- `get_stalled_jobs()` and `retry_job()` do not apply the retry strategy. `retry_job()` always adds one attempt. The stalled-job task therefore checks the budget itself and fails the job at the budget. For an export it also marks `export_job` failed, so the failure is visible.
- An export render must not block the event loop. With `subprocess.run()` the worker's heartbeat stops during a long render, and Procrastinate retries a healthy attempt. The spike uses `asyncio.create_subprocess_exec()`.

## Choices inside the spike

- Publication runs the compare-and-set on `export_job` before it inserts the `export_file` row. Both happen in one transaction, so the result is the same as in ARCHITECTURE.md 7.3. The order takes the `export_job` row lock first, so the file insert does not take a weaker lock and then a stronger one (DEC-29.4, no lock upgrades).
- The live consumer sends one batch of `NOTIFY` messages in one transaction, then updates its cursor in a second transaction. This is the at-least-once design of ADR-0008. A crash between the two sends the batch again.
- The hub runs in the test process with in-process subscribers. Tasks, boards and WebSockets do not exist yet. The results record says so for each number.
- Expiry uses a controllable clock: the test sets `published_at` to 59, 61 and 0 minutes before now. The expiry job uses the production rule.
- Validation 10 runs in the application image from the repository `Dockerfile`. The probe also runs two relaxed configurations to find the control that blocks the sandbox. It also runs one `--network none` container to check the fallback mechanism. That check is not a render container.

## Test fixes during the work

- The validation 2 convergence check first waited for the highest allocated position. When the last transaction rolled back, no cursor reached it, and the test timed out. The check now waits for the highest committed position. The design was not at fault.
