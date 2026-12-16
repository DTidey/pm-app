## Summary
- Implements spec 025, "Build plan", section 033: the last live packet (DEC-47.14). It adds test-only measurement tools, runs each once and records the numbers in `docs/reviews/live-acceptance-measurement.md`.
- `make measure-at130`: AT-130 in two browsers on a throwaway e2e stack with the FIX-02 data (packet 046) and the AT-32 workload.
  - A and B are two workload Contributors on the largest board (5,000 tasks). The other 28 workload accounts run the workload from the host. A changes only 120 reserved cards that the workload never writes.
  - Each interval runs from the saved acknowledgement in A to the paint in B. A paint before the acknowledgement is 0 ms. No paint within 10 seconds is a miss. The p95 threshold applies once to the whole sample.
  - The sample: 70 moves and 30 reorders on the board, 100 title edits on the task page. 10 changes happen while B reconnects, 6 have a delayed request and 4 a delayed response.
- `make measure-live`: the live workload test (R-038) on a PostgreSQL 17.12 test container with TLS and FIX-02, or on a given throwaway database.
  - Phases: steady (120 s), slow clients (60 s), a controlled stall of one client, and a reconnect burst of 100 connections (30 s).
  - The burst phase also checks the incoming message limits.
  - The controlled stall shows the hand-off bounds. The clients reload like the web client.
  - Probes in the tool process time every outbox lock wait (DEC-37.10) and every `disclosure_revision` lock of an access change (DEC-37.15). An administrator changes memberships every 5 seconds.
- The record also has the manual section for David: AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29. Each item has steps, the expected result and empty result fields. None is run.
- No production code change: no file under `api/src/`, `web/src/` or `deploy/` changes. No new dependency, no migration.

## Results

Round 4 record runs on 2026-12-16. Environment: one host, throwaway PostgreSQL 17.12 test containers with TLS (decision PM-129 A).

| Measurement | Environment | n | p50 | p95 | Maximum | Threshold | Result |
|---|---|---|---|---|---|---|---|
| AT-130 live interval, whole sample | e2e stack, FIX-02, AT-32 workload, run `e301154a975c` | 200 | 385.7 ms | 633.5 ms | 1,168.0 ms | p95 at most 1,000 ms | Pass |
| AT-130 save time | the same | 200 | 42.6 ms | 131.6 ms | 807.4 ms | p95 at most 1,000 ms | Pass |
| Outbox lock wait, steady | API tool, test container | 125 | 0.6 ms | 2.1 ms | 7.1 ms | review above 50 ms (P) | Not reached |
| Outbox lock wait, slow clients | the same | 83 | 0.6 ms | 1.7 ms | 5.6 ms | the same | Not reached |
| Outbox lock wait, controlled stall | the same | 5 | 0.6 ms | 0.7 ms | 0.7 ms | the same | Not reached |
| Outbox lock wait, reconnect burst | the same | 33 | 0.9 ms | 7.9 ms | 8.7 ms | the same | Not reached |
| Access-change lock wait, steady / slow / stall / burst | the same | 24 / 12 / 3 / 5 | 0.6 / 0.6 / 177.3 / 0.6 ms | 8.7 / 4.2 / 690.1 / 13.2 ms | 18.9 / 4.2 / 690.1 / 13.2 ms | none decided (DEC-37.15) | Recorded |
| Hand-off bounds at a controlled stall, stalled connection only | the same | 1 stall | - | - | - | 50 frames, 256 KiB, one large frame alone, 1-second deadline | Applied: batches 50 and 11, at most 229,625 bytes, 307,235 bytes alone, stalled hand-off 1.004 s, close `slow_client` after 1.063 s |
| Incoming limits | the same | 4 | - | - | - | close code 1009 (oversized), 1008 (rate) | Pass: 2 of 2 and 2 of 2 |
| Reconnect burst, time from the start of each new connection to its last `subscribed` | the same | 89 of 90 with a topic | 1,282.3 ms | 2,305.4 ms | 2,978.6 ms | every connection reconnects, none closes as `unavailable` | Fail |

- AT-130: 0 misses, and 200 of 200 saved changes matched one to one. 4 changes were at 0 ms (the delayed responses). 10 of 10 reconnect changes were inside their window. The p95 without the reconnect changes is 585.2 ms. Every workload account took part.
- R-038: no write got `503`, and every access change succeeded. The write response p95 was 79.9 ms (steady) and 136.7 ms (slow clients). In the burst it was 1,136.0 ms, over the target, as a part of the burst failure.
- The access change of the stall phase started during the stall, inside the stalled hand-off of the stalled connection. It took 715.4 ms.
- The reconnect burst failed again: 89 of 90 reconnected, and 3 connections closed as `unavailable` (100 in rounds 2 and 3). It stays a recorded Fail.
- The fix is a separate packet after 033 (decision PM-131 B). It spreads the reconnects of the web client over a longer random delay (R-038, AC-27 rule 18). Then it repeats the burst.
- Central PostgreSQL 17 instance: not run yet (decision PM-129 A). Exports do not exist yet (DEC-47.5).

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
- [x] AC18: The API tool runs a controlled stall. The record states whether each hand-off bound applied, with the close reason and the time. The bounds are 50 frames, 256 KiB and the 1-second send deadline (DEC-45.12), and one larger frame alone (DEC-47.12).
- [x] AC19: The AT-130 runner refuses a verdict for an empty, skipped or incomplete sample. Its result keeps one row for each change with no credential. A copy of the rows of the recorded run is next to the record.

## Tests
- `api/tests/test_measure_stats.py` (17 cases): the interval rules, the percentile, misses, the 5% boundary, the completeness check. Round 2: the raw p95 at 50.04 ms and an empty phase.
- `api/tests/test_measure_workload.py` (19 cases):
  - the request mix and the headers of the driver
  - a viewer never writes, and a refused session stops
  - the refusal of `pm_app_dev`, and the workload list
  - round 2: the workload never writes a reserved card and never reorders the measured board.
- `api/tests/test_measure_live_tool.py` (new in round 2, 20 cases):
  - the reload rule and a timed-out lock attempt
  - an unmeasured phase, a subscription error, a lost reconnect and a fail-closed close
  - the verdict of each hand-off bound.
- `tests/test_e2e_measure.py` (32 cases):
  - the session hash against `pm.auth.tokens`, the SQL and its subject check
  - the output parsing, the summary and the stack log lines
  - no measurement in the daily make targets or the workflows, and no trace in the `at130` project
  - round 2: the validation of an incomplete sample, the reconnect window, the rows with no credential, the committed rows, and the paint checks in Node.
- `tests/test_live_measurement_record.py` (10 cases):
  - the catalogue map, the open Q3 cases, the manual items and their empty fields
  - one M5 row for each state, and the simple tense
  - the export, decision PM-129 A and the central-instance statements.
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
  - Round 2: the `at130` project keeps no trace and no screenshot, because a trace holds the session cookie. No project records a video. The committed rows hold no credential (tested).
  - The tools refuse `pm_app_dev` by name before any connection. The e2e run keeps every isolation rule of `make e2e-dev`. The certificate check stays on: Chromium trusts the throwaway CA through its NSS database, and Node through `NODE_EXTRA_CA_CERTS`.
  - `make security` runs Bandit on `.github/scripts` and `api/src` only, so it does not scan these files. Their `nosec` markers state a reason: B311 for the seeded workload mix, B404 and B603 for the fixed `docker run` list, B101 for two asserts. No new dependency.

## Validation
Round 4, on the tip of this branch:
- `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: pass.
- `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pass. pytest 3,727 passed. Vitest 953 passed in 41 files. The web build and the no-eval check passed.
- `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: pass. Bandit no issue, pip-audit no known vulnerability, npm audit 0 in `web/` and `e2e/`.
- `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: pass (ruff, ruff-format).
- `make e2e-dev`: PASSED, 46 Playwright tests passed in 3.4 minutes, cleanup clean. Then `make e2e-clean`: nothing remained.
- `make measure-at130`: run `e301154a975c`, PASSED, the runner found no problem, every workload account took part, cleanup clean, no trace kept.
- `make measure-live`: run of 2026-12-16 07:04 UTC, exit status 1. The tool reports the failed reconnect burst. Every other check passed.
- `PGPASSWORD` with a URL without a password: one connection test of the same SQLAlchemy and psycopg path on a throwaway container.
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
- The reconnect burst failed: the hub closed 3 connections as `unavailable` in round 4 (100 in rounds 2 and 3). In production, a deploy with many open boards can close every connection a second time. The packet of decision PM-131 B fixes it.
- The AT-130 pass depends on the reconnect share of 5%. David confirmed the value on 2026-12-16. More than 5% can fail while the first reconnect waits at least 1 second.
- The active-user rate is one request every 5 seconds for each of 30 accounts. David confirmed the value on 2026-12-16 (P in 00-overview).

## Questions for David
No question stays open. David confirmed the two workload values on 2026-12-16:
1. The share of reconnect changes in the AT-130 sample is 5%.
2. An active user sends one request every 5 seconds, for each of the 30 accounts.

Decided on 2026-12-16 (PM-131 B): a separate packet after 033 spreads the reconnects of the web client over a longer random delay. The basis is R-038 and AC-27 rule 18. It then repeats the burst. Packet 033 keeps the burst as a recorded Fail.

## Follow-ups
1. Run `make measure-live` on a throwaway database on the central PostgreSQL 17 instance (DEC-37.10), when that instance exists (decision PM-129 A, OI-12, OI-13).
2. The separate packet after 033 (PM-131 B) spreads the reconnects of the web client over a longer random delay (R-038, AC-27 rule 18). Then it repeats the burst with `make measure-live`.
3. The catalogue state of the automated AT-130 cases changes at the Increment 2 acceptance run (TEST-01).
4. Run AT-130 again with an export running in Increment 6 (DEC-47.5). AT-130.11 to AT-130.13 after the answer to Q3.
5. The docs packet: the Increment 2 acceptance record (`docs/reviews/increment-2-acceptance.md`) can point at this record.
6. Finding 5 of round 4: the result keeps failed lock waits only as counts and one maximum for each phase, not per attempt.
7. Finding 8 of round 4: the rate probe accepts any 1008 close, not only the `rate_limit` reason.
8. Finding 9 of round 4: the record overstated that every reconnect change takes over 1 second, and round 4 corrected that wording.
9. Further accuracy points of the measurement tools that do not change a reported verdict are Follow-ups.
10. Further cases of the external `--database-url` path are Follow-ups.

## Round 2 (Codex review of tip `25aaa21`)
1. Unique paint checks: 120 reserved cards that the workload never writes, and no workload reorder on the largest board. Pure checks in `predicates.mjs` have Node tests. A move goes to the top of In Progress and must show there. A reorder must make the card first. A title edit must match exactly.
2. Reconnect window: both closes are awaited. A reconnect change counts only between the close and the new `subscribed`. 10 of 10 counted.
3. No verdict for an incomplete sample: the plan, the counts for each type and mode, failed steps, skipped tests, early paints and one-to-one keys.
4. Per-change rows in the result, with no credential. `docs/reviews/live-acceptance-measurement/at130-sample.json` holds the 200 rows of the recorded run.
5. Only `subscribed` counts. The API clients reload like the web client (`useLiveBoard.ts`, `useLiveTask.ts`). `make measure-live` ran again under this load.
6. The slow-client phase is a record with no verdict. A controlled stall shows that each hand-off bound applied.
7. The review trigger reads the raw p95. An empty phase is "not measured" and fails the run. Failed lock attempts are kept.
8. The `at130` project keeps no trace and no screenshot. No project of the configuration records a video. Two trial folders with traces (`6598a60848ac`, `8a4123f7cffa`) were deleted from `e2e/test-results/`.
9. M5 has one row for each action and state. M1 to M4 have one row for each step, control or session part.
10. A working `MEASURE_ARGS` example, tested once on the refusal path. Decision PM-129 A is in the record and the spec.
11. STE: "Nobody ran them."

## Round 3 (Codex review of tip `fee117b`)
1. The reconnect step closes both ends of the socket with 1000, a close that the browser allows. The reconnect rows are a clean disconnect.
2. A missed paint counts as a miss over one second, and the run goes on. The miss deadline starts at the saved acknowledgement.
3. An invalid sample gets no `pass`. The runner exits with status 1 for an invalid sample and for a valid sample over a threshold.
4. The burst timings and the "N of 90" count leave out the 10 viewer connections, which have no topic.
5. The stall verdict uses the hand-off rows and the close reason of the stalled connection only. It checks the 1-second deadline.
6. Each incoming-limit close needs its code (1009, 1008). A wrong code fails the run.
7. A failed outbox attempt times only the lock statement, not the whole `publish()` call.
8. The URL must name its database, and the name must be `pm_measure` or `pm_measure_<suffix>`. The fixture check needs the full FIX-02 size.
9. The make recipes start with `@`. The output of both tools masks the password of a URL. Round 4 correction: the saved stack logs are not masked. A shell test with a password in the URL printed no command line and no password.
10. M4 states what the user sees during the drag (no change) and after the drop (the change shows).
11. The record labels the reconnect timings exactly.

## Round 4 (Codex review of tip `6f679a8`, decision PM-133 B)
1. Finding 1: A picks each move card from the server state, not from the view of B. A missed move counts as a miss, and the run goes on.
2. Finding 2: the reconnect time ends at the first `subscribed` of the board or task topic under test. The close time starts only after the page of B shows its socket as closed.
3. Finding 3: the access change of the stall phase starts from the hand-off rows of the stalled connection. Its label says "during the stall" only when it started inside that stalled hand-off. The fallback after the close has its own label.
4. Finding 4: a workload account whose `/me` fails, or that sends no request, is counted and reported. Then the run is invalid and gives no pass.
5. Finding 7: the AT-130 runner takes `--database-url` and `--database-ca`, with the same throwaway-database guard as `measure-live` (`api/tests/measure/target.py`).
6. Finding 6 (docs): the tool output masks the password, but the saved stack logs are not masked. `measure-live` takes the password from `PGPASSWORD`. A test of the same database path on a throwaway container confirmed it. The AT-130 runner needs the password in its URL argument, and the record states this limit.
7. Findings 5, 8 and 9 are in "Follow-ups". The record now says that a reconnect change takes about one second or more.

## Round 5 (Codex review of tip `7d84d58`)
1. Finding 1: the SQL client container runs with `--interactive`. A Docker test runs the same command with `cat` and shows that the SQL reaches the container.
2. Finding 2: the external path checks FIX-02 and writes the sessions before the API starts. A test checks the step order.
3. Finding 3: the shared guard refuses a URL with a line break or another control character. The runner also refuses such a CA path. The env file holds the checked value.
4. Finding 4: the spec and the test plan use the corrected masking statement.
5. Finding 5: this draft gives the round 4 count of `unavailable` closures (3). The record gives the saved `SELECT 1` values (p95 0.4 ms, maximum 0.8 ms).
6. The STE error of the record is fixed. David confirmed the two workload values on 2026-12-16.
7. The measurements did not run again, because no fix changes a tool path that gave a recorded number.
