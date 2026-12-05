# Test Plan: job-queue-spike

Path: `docs/test-plans/010-job-queue-spike.md`

## What changed
- A new folder `spikes/adr-0008/` holds the ADR-0008 validation spike: the package `spike0008` and one test module for each validation point.
- `pyproject.toml` has a new dependency group `spike` with `procrastinate==3.12.0`, and a fourth import-linter contract: `pm` imports no spike code.
- `make spike-0008` runs the spike tests. `make test` and CI do not run them.
- `make security` audits every dependency group.
- The results record is `docs/reviews/adr-0008-spike.md`.

## How the tests run
- `make spike-0008` runs `uv run --group spike pytest spikes/adr-0008/tests -p no:cacheprovider -s`.
- One PostgreSQL 17.12 container serves the session. It uses TLS, as the central instance does (DEC-31.5). Each test creates its own database with the spike schema and the Procrastinate schema.
- The relay and the workers are separate operating system processes. The test sends real signals to them: `SIGKILL`, `SIGSTOP`, `SIGCONT` and `SIGTERM`. The test tracks every PID that it starts, with the descendants from `/proc`. It never signals another process.
- The live hub and the stand-in subscribers run in the test process. Tasks and browsers do not exist yet.
- Spike intervals are seconds where production uses minutes. `spikes/adr-0008/README.md` lists every interval and repetition count, with its environment variable.
- Each module writes one JSON file to `SPIKE_RESULTS_DIR` and prints a `SPIKE RESULT` line.
- A module with several cases (validation 5, 8 and 9) lists its expected cases. An absent or failed case makes the module result Fail, with the absent names in `missing`.
- Each run writes `summary.json`. It marks each expected point that the run did not write as "missing".

## Acceptance tests (06 and 03-access-control)
The spike gives component evidence. No acceptance test is complete, because tasks, boards, browsers and the export endpoint do not exist yet.
- AT-133 (C / P), part: `test_v09_catch_up.py::test_start_up_catch_up_runs`. The start-up catch-up runs after all workers stopped past a clean-up period. The full test comes with Increment 2.
- AT-88 (P), part: `test_v07_open_transaction.py::test_open_transactions_hold_back_nothing`. A stand-in subscription closes within 5 seconds after an access change commits, while two other transactions stay open. Only grant removal is tested, with a stand-in subscription.
- AT-130 (C / P) and AT-62 (C / P), component timing only: `test_v04_latency.py` and `test_v07_open_transaction.py` measure commit to hub. The live-update metric needs browsers (Increment 2).
- AT-78 (P), part: `test_v05_export_recovery.py::test_terminal_failures_are_not_retried`. A disclosure revision change at snapshot and at publication fails the export terminally. Downloads do not exist yet.
- AT-125 (C / P): not covered. Export limits come with Increment 6.

## Findings that the tests serve
The approver records any status change. This packet changes none.

| Finding | Validation point | Tests |
|---|---|---|
| TS-02 | 1, 5, 8, 10 | `test_v01_stack.py`, `test_v05_export_recovery.py`, `test_v08_slow_attempt.py`, `test_v10_sandbox.py` |
| R-010 | 4, 7 | `test_v04_latency.py`, `test_v07_open_transaction.py` |
| R-015 | 10 | `test_v10_sandbox.py` |
| R-017 | 2, 6 | `test_v02_crash_kill.py`, `test_v06_external_connection.py` (including the non-atomic fallback) |
| R-019 | 5, 8 | `test_v05_export_recovery.py`, `test_v08_slow_attempt.py::test_obsolete_attempt_never_publishes` |
| R-040 | 9 | `test_v09_catch_up.py` |
| N-007 | 8 | `test_v08_slow_attempt.py` (obsolete attempt stores no file, expiry, backups) |
| N-008 | 8 | `test_v08_slow_attempt.py::test_obsolete_attempt_never_publishes`, `test_v08_slow_attempt.py::test_late_claim_keeps_newer_attempt`, `test_v08_slow_attempt.py::test_obsolete_completion_then_newer_attempt_killed` |
| N-009 | 9 | `test_v09_catch_up.py` (the purge keeps rows that the live consumer did not pass) |

## Acceptance criteria coverage
- AC1: `spikes/adr-0008/tests/test_v01_stack.py::test_request_to_published_file`. FastAPI writes the export request and its outbox event in one SQLAlchemy async transaction. The relay creates the job. The export worker publishes the file. The test checks the PostgreSQL major version 17 and TLS.
- AC2: `spikes/adr-0008/tests/test_v02_crash_kill.py`:
  - `test_random_kills_exactly_one_job_and_effect`: 4 writers, 10% rolled-back transactions, `SIGKILL` from the test every 1-3 seconds, and crash points in the relay and in two workers. Exactly one job and one effect for each committed event and job kind. No job for a rolled-back event. The hub receives every committed event.
  - `test_named_crash_points_resume_from_cursor`: deterministic kills after the second live `NOTIFY` and at the third job creation inside the transaction. The next relay sends exactly the unpersisted batch again.
- AC3: `spikes/adr-0008/tests/test_v03_periodic.py::test_two_workers_one_job_per_period`. The fully observed periods are every tick T with start + 5 seconds < T < stop - 3 seconds. Each of them needs exactly one job, one succeeded job and one run. No gap is allowed.
- AC4: `spikes/adr-0008/tests/test_v04_latency.py::test_commit_to_hub_delay_under_burst`. The test fails if p95 is 100 ms or more.
- AC5: `spikes/adr-0008/tests/test_v05_export_recovery.py`:
  - `test_killed_during_render_is_recovered`
  - `test_terminal_failures_are_not_retried` (disclosure revision at snapshot and at publication, permission at publication)
  - `test_crashing_render_stops_at_budget`
  - `test_worker_killed_every_attempt_stops_at_budget`.
- AC6: `spikes/adr-0008/tests/test_v06_external_connection.py`:
  - `test_jobs_roll_back_and_commit_with_cursor`: no job is visible to another connection before commit. A rollback leaves no job, no unique row and no cursor change. After the commit, the jobs, the unique rows and the cursor row have one transaction ID.
  - `test_fallback_creates_at_least_once_effect_once`: the non-atomic fallback creates a duplicate job after a crash, and the effect stays once.
- AC7: `spikes/adr-0008/tests/test_v07_open_transaction.py::test_open_transactions_hold_back_nothing`. The test also checks that the open write transaction holds back `pg_snapshot_xmin`. The removed "oldest open transaction" gate therefore holds every new event in this scenario.
- AC8: `spikes/adr-0008/tests/test_v08_slow_attempt.py`:
  - `test_obsolete_attempt_never_publishes`
  - `test_late_claim_keeps_newer_attempt`: attempt 1 claims while attempt 2 renders. Only the attempt predicate rejects it.
  - `test_obsolete_completion_then_newer_attempt_killed`: a strict expected failure (xfail). It records the recovery gap of review round 2.
  - `test_expiry_sixty_minutes_after_publication`
  - `test_backups_hold_no_export_file_data` (`pg_dump` with and without `--no-unlogged-table-data`, and `pg_basebackup`, each with a logged control marker).
- AC9: `spikes/adr-0008/tests/test_v09_catch_up.py`:
  - `test_start_up_catch_up_runs`
  - `test_without_catch_up_overdue_work_waits` (the control case: Procrastinate alone skips the missed period).
- AC10: `spikes/adr-0008/tests/test_v10_sandbox.py::test_render_subprocess_sandbox`. The test passes when the sandbox works in the deployed configuration, or when the fallback mechanism holds. The JSON result records which one.
- AC11:
  - `tests/test_spike_isolation.py` (exact pin, non-default group, lock file, test paths, make target, one module for each point, contract, no spike file imports `pm`)
  - `tests/test_repo_config.py::test_makefile_targets` (the `spike-0008` recipe and the `--all-groups` audit)
  - `api/tests/test_import_boundary.py::test_contracts_kept` (4 contracts) and `test_adversarial_forbidden_import_fails[main-spike]`, `[service-spike]`.
- AC12: `docs/reviews/adr-0008-spike.md`, reviewed by hand against the JSON results of the full run.
- AC13: `.github/scripts/validate_pr.py` on the PR draft, and a review by hand.

## Edge cases
- From spec:
  - A rolled-back transaction leaves a permanent gap: `test_random_kills_exactly_one_job_and_effect` (10% rollbacks, also as the last transaction).
  - A relay killed after a live `NOTIFY`: `test_named_crash_points_resume_from_cursor`, phase 1.
  - A relay killed inside the job-creation transaction: `test_named_crash_points_resume_from_cursor`, phase 2.
  - A worker killed after the effect commits: crash point `effect_after_commit` in `test_random_kills_exactly_one_job_and_effect`.
  - Two workers start in the same second: `test_two_workers_one_job_per_period`.
  - An obsolete attempt reaches publication while the newer attempt renders: `test_obsolete_attempt_never_publishes`.
  - An obsolete attempt claims while the newer attempt renders: `test_late_claim_keeps_newer_attempt`.
  - An obsolete attempt completes the job, then the newer attempt's worker dies: `test_obsolete_completion_then_newer_attempt_killed`.
  - An export request during open transactions: `test_open_transactions_hold_back_nothing`.
  - A restart past a clean-up period: `test_start_up_catch_up_runs`.
- Additional adversarial cases. Each one is a temporary change to the spike code. The full spike test failed with each change, and we then restored the code. The results record gives the failure output.
  - Remove the attempt check from the publication compare-and-set (`COMPLETE` in `exports.py`). `test_obsolete_attempt_never_publishes` fails: the obsolete attempt publishes.
  - Create the jobs outside the cursor transaction (no `connection=` in `relay.py`). `test_jobs_roll_back_and_commit_with_cursor` fails: jobs survive the rollback.
  - Remove the outbox advisory lock from `outbox.py`. `test_random_kills_exactly_one_job_and_effect` fails: the relay skips committed events.
  - Remove the duplicate check of the hub. `test_named_crash_points_resume_from_cursor` fails: the hub delivers the resent batch twice.
  - Remove the start-up catch-up from `worker.py`. `test_start_up_catch_up_runs` fails.
  - Remove `attempt < %(attempt)s` from the claim in `exports.py`. `test_late_claim_keeps_newer_attempt` fails.
  - Make `record_tick` skip every period whose timestamp is a multiple of 6. `test_two_workers_one_job_per_period` fails with 4 gaps.
  - Ignore the `(event_id, job_kind)` conflict in `relay.py`. No test fails. The cursor row lock and the single-relay lock already prevent a second job. The results record reports this as an observation.
- Adversarial cases in the default suite: `tests/test_spike_isolation.py::test_adversarial_spike_import_of_pm_detected` (3 cases), `test_adversarial_relative_import_is_not_pm`, and the two import-linter cases above.

## Notes
- Flaky risks:
  - Validation 2 uses random kills. The seed is in the result. `SPIKE_V2_SEED` repeats the writer schedule and the kill choices, but not the exact run.
  - Validation 4 and 7 measure time on a shared host. Another job on the host can raise the delays.
  - Validation 9 waits for wall-clock periods of 15 seconds.
  - Validation 10 needs the Docker host gateway to reach the PostgreSQL port of the test container.
- Determinism considerations:
  - The named crash points (`point@n`) and the pause points give deterministic kill positions.
  - Expiry uses a controllable clock: the test sets `published_at` before now.
  - Each test uses its own database, so no state passes between tests.
