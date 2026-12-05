## Summary
- Runs the ADR-0008 validation spike and records the results for GATE-I2 in `docs/reviews/adr-0008-spike.md`. TS-02, R-010, R-015, N-007 and N-008 wait for this evidence.
- The spike is in `spikes/adr-0008/`. It is not the production job system. It holds:
  - an outbox writer, and a relay with the jobs and live consumers
  - a minimal live hub and the Procrastinate tasks
  - export attempts with the monotonic claim and the one-transaction publication
  - a stand-in renderer and a sandbox probe.
- One test module for each validation point, on PostgreSQL 17 in testcontainers, with real `SIGKILL`, `SIGSTOP` and `SIGCONT` of the relay and worker processes.
- Results:
  - Pass: points 1-4, 6, 7 and 9.
  - Partial: point 5. Its 4 cases pass, but point 8 shows a killed export that is not recovered.
  - Fail: point 8. An obsolete attempt completes the Procrastinate job. Then a killed newer attempt is never retried, and the export stays `running`. Also, a default `pg_dump` includes `export_file` data.
  - Fail: point 10. Docker's default seccomp and AppArmor profiles block the namespace sandbox. The record recommends the separate render container of ARCHITECTURE.md 7.6.
- `make spike-0008` runs the spike with the new `spike` dependency group (`procrastinate==3.12.0`). `make test`, CI and the production image do not install or run it. An import-linter contract forbids `pm` to import spike code.

## Spec
- Spec: `docs/specs/010-job-queue-spike.md`
- Test plan: `docs/test-plans/010-job-queue-spike.md`
- PR draft path: `.ai/pr-description/010-job-queue-spike.md`
- Results record: `docs/reviews/adr-0008-spike.md`
- Requirements covered (evidence only):
  - JOB-01 (C / P), JOB-02 (C), JOB-03 (C), JOB-04 (C / P), JOB-05 (C / P)
  - DEC-08 (C), DEC-11 (C), DEC-29.2 (C), DEC-29.4 (C), DEC-30.2 (C), DEC-31.5 (C)
  - RT-01 (C), AC-27 (C / P, part)
  - ARCHITECTURE.md 6.2 "Ordering without a global gate" (P).

## Acceptance Criteria
- [x] AC1: FastAPI, SQLAlchemy async and Procrastinate with psycopg 3 run on PostgreSQL 17. An export request goes through the outbox, the relay and a worker to a published file. Pass.
- [x] AC2: Random and named `SIGKILL`s of the relay and two workers. Every committed event gave exactly one job and one effect for each job kind. The live consumer resumed from its persisted cursor. Pass.
- [x] AC3: Two workers gave exactly one job, one success and one run in each of 11 fully observed periods, with no gap. Pass.
- [x] AC4: Commit to hub under a burst of 1000 events: p50 26.45 ms, p95 42.64 ms, p99 57.09 ms. Pass.
- [x] AC5: The export recovers after a kill during a render. Terminal failures are not retried. Both crash cases stop at the budget as visible failed jobs. Partial, because of the recovery gap of AC8.
- [x] AC6: Jobs on the relay's connection roll back with the transaction and commit with the cursor, in one transaction. Pass.
- [x] AC7: An open write transaction and an open snapshot delay nothing. Moves stay within the RT-01 target. Closure takes 0.011 seconds. Admission takes 0.074 seconds. Lock wait measured. Pass.
- [x] AC8: Only one attempt publishes. The obsolete attempt stores no file. A late claim during the newer render changes nothing. Expiry at 60 minutes. Fail: the recovery gap, and a default logical backup holds file data.
- [x] AC9: The start-up catch-up ran 0.32 seconds after the start, before the next period. Pass.
- [x] AC10: The sandbox cannot run under the default Docker profiles. Docker version and mechanism recorded. The separate render container is recommended. Fail, recorded with evidence.
- [x] AC11: Procrastinate is in the `spike` group only. The default test paths exclude the spike. The import-linter contract and the source scan hold.
- [x] AC12: `docs/reviews/adr-0008-spike.md` gives the environment, one row for each point with one result, the findings and the follow-ups.
- [x] AC13: The test plan, this PR draft, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-05.md` record the packet.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `pyproject.toml`: `procrastinate==3.12.0` is in the `spike` group only. The production image runs `uv sync --locked --no-dev`, so it does not install it.
  - The import-linter contract "The pm package imports no spike code", and `tests/test_spike_isolation.py`.
  - `Makefile`: `make security` now runs pip-audit on every dependency group (`uv export --all-groups`).
  - `spikes/adr-0008/tests/spike_support.py`: the tests signal only PIDs that they started and their descendants. They remove their containers and image tags.
  - The validation 10 result. R-015 stays open until the approver selects the render boundary.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make precommit`
- [x] `make spike-0008`
- Results:
  - `make spike-0008`, run 1: 19 tests passed in 239 seconds at commit `70b04b4`, with the default counts (validation 2: 1000 events).
  - `make spike-0008`, run 2 (review round 2): 19 passed and 1 strict xfail in 283 seconds at commit `734dc93`.
  - Eight adversarial changes (section 4 of the results record). Seven made a spike test fail. A6 (the unique row ignored) made no test fail, and the record explains why.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - The tests ran in a private virtual environment. The worktree has its own `web/node_modules`.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Validation 8 shows a recovery gap: an obsolete attempt that returns normally completes the Procrastinate job. A killed newer attempt then leaves the export `running`, and the user cannot request a new export.
- Validation 10 failed. R-015 needs a decision on the render boundary. The record recommends the separate render container.
- The backups case of validation 8 is Partial. The central database service must exclude unlogged table data from logical backups (OI-11).
- The outbox lock wait under a burst of 10-20 writers with no pause was 251-258 ms at p95. This is above the 50 ms review value of ARCHITECTURE.md 6.2. The paced run gave 2.26 ms. The test container is not the central instance.
- The spike uses seconds where production uses minutes, and stand-ins for tasks, browsers and the renderer. The results record names the limits of each row.
- The shared `.venv` was not changed. `uv.lock` has new packages in the `spike` group: procrastinate, psycopg-pool, croniter, attrs, python-dateutil and asgiref.
