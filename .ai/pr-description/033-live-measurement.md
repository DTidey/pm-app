## Summary
- Implements spec 025, "Build plan", section 033: the last live packet (DEC-47.14). It adds test-only measurement tools, runs each once and records the numbers in `docs/reviews/live-acceptance-measurement.md`.
- `make measure-at130`: AT-130 in two browsers on a throwaway e2e stack with the FIX-02 data (packet 046) and the AT-32 workload.
  - A and B are two workload Contributors on the largest board (5,000 tasks). The other 28 workload accounts run the workload from the host.
  - Each interval runs from the saved acknowledgement in A to the paint in B. A paint before the acknowledgement is 0 ms. No paint within 10 seconds is a miss. The p95 threshold applies once to the whole sample.
  - The sample: 70 moves and 30 reorders on the board, 100 title edits on the task page. 10 changes happen while B reconnects, 6 have a delayed request and 4 a delayed response.
- `make measure-live`: the live workload test (R-038) on a PostgreSQL 17.12 test container with TLS and FIX-02, or on a given throwaway database.
  - Phases: steady (120 s), slow clients (60 s), reconnect burst of 100 connections (30 s), and the incoming message limits.
  - Probes in the tool process time every outbox lock wait (DEC-37.10) and every `disclosure_revision` lock of an access change (DEC-37.15). An administrator changes memberships every 5 seconds.
- The record also has the manual section for David: AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29. Each item has steps, the expected result and empty result fields. None is run.
- No production code change: no file under `api/src/`, `web/src/` or `deploy/` changes. No new dependency, no migration.

## Results

| Measurement | Environment | n | p50 | p95 | Maximum | Threshold | Result |
|---|---|---|---|---|---|---|---|
| AT-130 live interval, whole sample | e2e stack, FIX-02, AT-32 workload | 200 | 510.6 ms | 664.8 ms | 1,287.2 ms | p95 at most 1,000 ms | Pass |
| AT-130 save time | the same | 200 | 42.8 ms | 141.8 ms | 857.7 ms | p95 at most 1,000 ms | Pass |
| Outbox lock wait, steady | API tool, test container | 133 | 0.4 ms | 3.3 ms | 7.7 ms | review above 50 ms (P) | Not reached |
| Outbox lock wait, slow clients | the same | 77 | 0.5 ms | 4.4 ms | 10.0 ms | the same | Not reached |
| Outbox lock wait, reconnect burst | the same | 38 | 0.5 ms | 8.8 ms | 10.4 ms | the same | Not reached |
| Access-change lock wait, steady | the same | 24 | 0.6 ms | 5.7 ms | 6.7 ms | none decided (DEC-37.15) | Recorded |
| Access-change lock wait, slow clients | the same | 12 | 0.6 ms | 8.1 ms | 8.1 ms | none decided | Recorded |
| Access-change lock wait, reconnect burst | the same | 6 | 0.6 ms | 26.5 ms | 26.5 ms | none decided | Recorded |
| Reconnect burst, time to `subscribed` | the same | 100 | 1,114.3 ms | 1,364.9 ms | 1,378.9 ms | every connection reconnects | Pass (100 of 100) |

- AT-130: 0 misses, 200 of 200 saved changes in the sample, 4 changes at 0 ms (the delayed responses). Every reconnect change took more than one second (1,101.7 to 1,287.2 ms), because the client waits at least 1 second before it reconnects (P). The p95 without them is 629.9 ms.
- R-038: the write response p95 stayed at most 396.7 ms in every phase. No write got `503`. Every access change succeeded. The 10 slow clients closed as `disconnected` (probably the Uvicorn keepalive), not as `slow_client`. The oversized and rate-limit clients closed.
- Central PostgreSQL 17 instance: not run yet. The record gives the command.
- Exports do not exist yet (DEC-47.5). No run had an export running.

## Spec
- `docs/specs/033-live-measurement.md`
- Test plan: `docs/test-plans/033-live-measurement.md`
- Record: `docs/reviews/live-acceptance-measurement.md`

## Acceptance Criteria
- [x] AC1: The AT-130 tool measures two browsers, A and B, on the throwaway e2e stack with the FIX-02 data, while the AT-32 workload runs. A and B are two workload Contributors on the largest board (AT-130.1 setup).
- [x] AC2: The sample holds project board changes (moves and reorders) and task detail changes (title edits) (AT-130.2, AT-130.3).
- [x] AC3: Each interval runs from the saved acknowledgement in A to the paint in B (AT-130.9).
- [x] AC4: A change that B does not paint within 10 seconds counts as a miss over one second (AT-130.4).
- [x] AC5: A paint before the acknowledgement counts as 0 ms (AT-130.5). The run holds changes with a delayed response, so this case occurs.
- [x] AC6: A delayed save does not shorten the interval. The run holds changes with a delayed request. The interval never starts before the acknowledgement (AT-130.10).
- [x] AC7: The sample holds changes made while B reconnects (AT-130.7).
- [x] AC8: Every change that A saved is in the sample, as a paint or a miss (AT-130.8).
- [x] AC9: The record shows the save time of each change against the write response target, apart from the live interval (AT-130.14).
- [x] AC10: The record shows component timings as diagnostics only (AT-130.6).
- [x] AC11: The tool applies the p95 threshold of one second once to the whole sample (AT-130.1). The record states that exports do not exist yet (DEC-47.5).
- [x] AC12: The API tool measures the outbox lock wait at the FIX-02 workload and reports its p95 against the 50 ms review trigger (DEC-37.10).
- [x] AC13: The API tool runs the live workload test with slow clients and a reconnect burst (R-038). It measures the access-change wait in each phase (DEC-37.15).
- [x] AC14: Every measurement runs on a throwaway database. The tools take the database URL as a parameter. They refuse `pm_app_dev`. The record states the environment of each number and marks the central instance as not run yet.
- [x] AC15: The record `docs/reviews/live-acceptance-measurement.md` holds the method, the environment, every number with its pass or fail, and the map of the 20 catalogue cases. It lists AT-130.11 to AT-130.13 as open (Q3).
- [x] AC16: The record has a manual section for AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29. Each item has steps, the expected result and empty "Result", "Evidence" and "Date" fields. No item is marked as run.
- [x] AC17: The measurement code is test-only. `make test` and `make e2e-dev` do not run the measurements. `make test` runs the fast unit tests of the rules. No file under `api/src/`, `web/src/` or `deploy/` changes.

## Tests
- `api/tests/test_measure_stats.py` (new, 15 cases): the interval rules, the percentile, misses, the 5% boundary, the completeness check.
- `api/tests/test_measure_workload.py` (new, 8 cases):
  - the request mix and the headers of the driver
  - a viewer never writes, and a refused session stops
  - the refusal of `pm_app_dev`, and the workload list.
- `tests/test_e2e_measure.py` (new, 12 cases):
  - the session hash against `pm.auth.tokens`, the SQL and its subject check
  - the output parsing, the summary and the stack log lines
  - no measurement in the daily make targets or the workflows
  - the rules of the measure spec.
- `tests/test_live_measurement_record.py` (new, 6 cases): the catalogue map, the open Q3 cases, the manual items and their empty fields, the export and central-instance statements.
- Mutation check: a manual result row with "Passed" fails `test_manual_items_not_run`.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [x] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - Test-only code. No route, policy, session rule or production file changes.
  - The tools write session rows for synthetic FIX-02 accounts in throwaway databases only, with the token rules of `pm.auth.tokens`. The tokens are new for each run. They stay in process memory and in the run folder (mode 700, removed at cleanup). The SQL holds only token hashes. The result files hold no token, cookie or password.
  - The e2e SQL checks each account subject against a fixed pattern before it builds a statement. The server never logs the failed statement (`log_min_error_statement = panic`), as for the runtime role.
  - The tools refuse `pm_app_dev` by name before any connection. The e2e run keeps every isolation rule of `make e2e-dev`. The certificate check stays on: Chromium trusts the throwaway CA through its NSS database, and Node through `NODE_EXTRA_CA_CERTS`.
  - `make security` runs Bandit on `.github/scripts` and `api/src` only, so it does not scan these files. Their `nosec` markers state a reason: B311 for the seeded workload mix, B404 and B603 for the fixed `docker run` list, B101 for two asserts. No new dependency.

## Validation
- `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: pass.
- `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pass. pytest 3,651 passed. Vitest 953 passed in 41 files. The web build and the no-eval check passed.
- `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: pass. Bandit no issue, pip-audit no known vulnerability, npm audit 0 in `web/` and `e2e/`.
- `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: pass (ruff, ruff-format).
- `make e2e-dev`: PASSED, 46 Playwright tests passed in 3.4 minutes, cleanup clean. Then `make e2e-clean`: nothing remained.
- `make measure-at130`: run `fff716a24157`, PASSED, cleanup clean.
- `make measure-live`: run of 2026-12-15 21:13 UTC, exit status 0.
- `.github/scripts/validate_pr.py` on this draft, with a local event for `main...HEAD`: "PR validation passed."
- `git diff --stat main -- api/src web/src deploy`: empty.

## GitHub Checks
- `test` (workflow `CI`)
- `analyze (python)`, `analyze (javascript-typescript)`, `analyze (actions)` (workflow `CodeQL`)
- `Validate PR title` (workflow `PR Title Check`)

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- One host ran every part of each measurement, while other jobs ran. The numbers are for this host, not for production.
- The API tool runs the clients and the server in one event loop. The burst numbers are an upper bound for the server.
- The AT-130 pass depends on the reconnect share of 5%. More than 5% fails while the first reconnect waits at least 1 second.
- The active-user rate is an assumption of this packet (P in 00-overview).

## Questions for David
1. Share of reconnect changes in the AT-130 sample: A. confirm 5% (recommended), or B. name another share. A share above 5% needs a shorter first reconnect delay, in a fix packet.
2. Active user for the workload: A. accept one request every 5 seconds for each of the 30 accounts (recommended), or B. name another rate.

## Follow-ups
1. Run `make measure-live` on a throwaway database on the central PostgreSQL 17 instance (DEC-37.10), when OI-13 permits it.
2. If the hand-off bounds need a measurement at a real stall, a later packet can add a stress phase with large frames. Packet 027 already proves the bound.
3. The catalogue state of the automated AT-130 cases changes at the Increment 2 acceptance run (TEST-01).
4. Run AT-130 again with an export running in Increment 6 (DEC-47.5). AT-130.11 to AT-130.13 after the answer to Q3.
5. The docs packet: the Increment 2 acceptance record (`docs/reviews/increment-2-acceptance.md`) can point at this record.
