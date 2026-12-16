# Test Plan: reconnect-spread

Path: `docs/test-plans/053-reconnect-spread.md`

## What changed
- `web/src/live.ts`: `retryDelay()` uses full jitter. The wait before attempt `n` is a uniform random time from 1 second to min(30 seconds, 5 seconds x 2^n).
- Before, the first retry waited exactly 1 second.
- `web/src/live.test.ts`: new tests for the first window, the ceilings and the drawn wait. The existing backoff tests use the new values.
- `web/src/NotificationLive.test.tsx` and one test of `web/src/AppLive.test.tsx` build the client of the app with `Math.random`. They set `Math.random` to 0, so the first retry is 1 second again.
  - Before this, `make test` failed 5 tests of `NotificationLive.test.tsx`. The `AppLive` test failed 2 of 3 runs.
- Round 2: `api/src/pm/db/engine.py`, `main.py`, `live/access.py` and `live/registry.py`. The access check and the session reconciliation read through their own pool. Round 4 raises the pool from 2 to 3 connections, one for each caller.
- Round 2: `api/tests/test_live_access_engine.py` (new) tests the live check pool. The `app` fixture also disposes the live check engine.
- `api/tests/measure/`: the burst phase has three cases. The spread case gives the verdict. Two all-at-once cases are labelled stress cases.
- `api/tests/measure/backoff.py`: the Python copy of the rule. A test checks it against `web/src/live.ts`.
- Round 2: `api/tests/measure/watch_probe.py` times the access check. Codex round 1 findings 1 to 4 are fixed in the tool.
- Round 3: the burst tool counts all 100 clients for `reconnected`, and the 90 clients with a topic for `subscribed`. A case starts only after a drain. An undrained spread case is Inconclusive.
- Round 3: the test of a lost connection observes a successful query of each check before the test opens any connection itself.

## Acceptance tests (06)
- AT-130 (C, 06-delivery-and-acceptance, section 5.14): the reconnect changes (AT-130.7) and the p95 (AT-130.1). `make measure-at130` runs them again.
- AT-132 (C / P): no test in this packet. The deploy case benefits from both changes. Increment 7 runs AT-132.
- R-038 has no AT ID. The live workload test of ARCHITECTURE.md 6.8 is the evidence. `make measure-live` runs it.
- AT-102 point 3 (C / P): the access change in the pool test comes through the independent 1-second revision read.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-130.1 | The p95 of the whole sample with the new delay | E2E, two browsers | `make measure-at130` |
| AT-130.7 | Changes inside the longer reconnect window | E2E, two browsers | `make measure-at130` |
| R-038 | Reconnect burst with the spread delay (verdict) | API, WebSocket | `make measure-live`, phase `burst` |
| R-038 | Reconnect burst all at once (stress) | API, WebSocket | `make measure-live`, phases `burst_all_at_once` and `burst_all_at_once_process` |
| AT-102 point 3 | The revision read and the examination under a full request pool | API, WebSocket | `test_check_runs_when_request_pool_is_exhausted` |

## Acceptance criteria coverage
- AC1: `web/src/live.test.ts`: "the first retry delay covers the whole window from 1 to 5 seconds".
- AC2: `web/src/live.test.ts`: "retryDelay stays from 1 second to the doubled ceiling, at most 30 seconds".
- AC3: `web/src/live.test.ts`:
  - "the backoff ceiling doubles from 5 to 30 seconds, and the first valid frame resets it"
  - "after a close the client reconnects with backoff, and subscribes again with new sub IDs"
  - "the first reconnect waits the drawn delay, not 1 second"
  - the five "counts for nothing" cases.
- AC4: `web/src/live.test.ts`, both unchanged:
  - "a 4003 close reconnects only at the next visibility change, not on a timer"
  - "a 4001 close drops the queued work first, then reports the session end, and never reconnects".
- AC5: `web/src/live.test.ts`: "a visibility change to visible and an online event end a reconnect wait at once". The test is unchanged. Its `random` is at its top, so the timer wait is 5 seconds.
- AC6: `api/tests/test_measure_live_tool.py`: `test_backoff_matches_the_web_client` and `test_retry_delay_window`.
- AC7: `api/tests/test_measure_live_tool.py`: `test_spread_delays_are_seeded`, `test_reload_paths` and `test_child_job_round_trip`. The `make measure-live` run shows the three cases.
- AC8: `api/tests/test_measure_live_tool.py`: `test_stress_case_does_not_fail_the_run`, `test_spread_case_failure_fails_the_run` and `test_unavailable_in_stress_does_not_fail_the_run`.
  - Round 3: `test_refused_handshake_is_not_open` (a real server answers the handshake with `503`) and `test_refused_viewer_fails_the_spread_case`.
- AC9: `docs/reviews/live-acceptance-measurement.md`, sections 11, 12 and 13.
- AC10: the spec section "Effect on AT-130" and sections 11.3 and 12.4 of the record.
- AC11: `api/tests/test_live_access_engine.py::test_checks_have_their_own_pool`.
- AC12: `api/tests/test_live_access_engine.py::test_check_runs_when_request_pool_is_exhausted`.
- AC13: `api/tests/test_live_access_engine.py::test_fails_closed_when_database_unreachable`.
- AC14: `api/tests/test_live_access_engine.py::test_connections_reopen_after_loss`.
- AC15: `api/tests/test_measure_live_tool.py::test_watch_probe_report`. Sections 12.2 and 12.3 of the record.
- AC16: `api/tests/test_measure_live_tool.py`: `test_stress_errors_do_not_count`, `test_close_during_hello_is_a_failed_open` and `test_case_counts_only_its_closures`.
- AC17: `api/tests/test_measure_live_tool.py`: `test_spread_drain_timeout_is_inconclusive`, `test_drain_timeout_before_spread_is_inconclusive` and `test_stress_drain_timeout_stops_the_next_case`.
- AC18: `api/tests/test_live_access_engine.py::test_three_callers_at_once_close_nothing`. The hook reconciliation, the periodic reconciliation and the watcher each hold a connection at once.

## Edge cases
- From spec:
  - `random` gives 0: 1,000 ms.
  - `random` close to 1: close to the ceiling.
  - A very large attempt number: at most 30,000 ms.
  - A close before the first valid frame: the `/me` check first, then the new delay. The test "online and visibilitychange during the /me check open no socket" is unchanged.
  - A wake event during the delay: at once (AC5).
  - Both live check connections are lost: new connections at the next checks (AC14).
  - A child process that fails: its case reports `child_failed`.
- Additional adversarial cases:
  - The old rule fails the new tests. A run of `web/src/live.test.ts` against the old `retryDelay()` failed 9 tests, including the first-window test.
  - Attempt 5000 with `random` 0.999 stays at most 30,000 ms, and with `random` 0 gives 1,000 ms. No `Infinity` and no `NaN`.
  - Eleven different draws of `random` give eleven different first delays. The old rule gave one value.
  - A changed constant in `web/src/live.ts`, for example a first ceiling of 4,000 ms, fails `test_backoff_matches_the_web_client`.
  - An `unavailable` closure in a stress case does not fail the run. The same closure in the spread case does.
  - Round 2: with both checks wired back to the request pool, `test_check_runs_when_request_pool_is_exhausted` fails. Both checks then fail closed.
  - Round 2: an unreachable database for the live check pool still fails closed (AC13). The own pool does not hide a database loss.
  - Round 2: a sample outside the phase window does not count in the probe report.
  - Round 2: the closures of an earlier case do not count in the next case.
  - Round 3: one viewer refused with `503` fails the spread case, although all clients with a topic subscribed.
  - Round 3: a drain timeout before the spread case runs no case and makes the burst Inconclusive.
  - Round 3: in the loss test, every connection that a check takes after the loss has a new backend PID. The pool events show it, and the test opens no connection itself.
  - Round 3: the loss test passed 4 runs in a row.
  - Round 4: with the pool of 2 connections, the three-caller test failed. The three callers never held a connection at once.
  - Round 4: with 3 connections, the three-caller test passed 4 runs in a row. A context variable keeps the background loops out of its gate.

## Notes
- Flaky risks: the measurement runs depend on the machine load. Other jobs can run on the same host. The record states the host load where it is known.
- The pool test holds all 15 connections of the request pool for 6 seconds. The heartbeat comes every 25 seconds, so no frame needs the request pool during the hold.
- The pool test closes no subscription. A closure frame leaves through a hand-off on the request pool, which the test holds.
- Determinism considerations: each test that builds the client of the app sets `Math.random` to 0, or injects `random`. The full web suite passed 4 runs in a row after this change.
- Measurement determinism: the web tests use fake timers and an injected `random`. The burst tool draws its delays from `random.Random(--burst-seed)`, so a run with the same seed uses the same delays.
