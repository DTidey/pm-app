# Test Plan: reconnect-spread

Path: `docs/test-plans/053-reconnect-spread.md`

## What changed
- `web/src/live.ts`: `retryDelay()` uses full jitter. The wait before attempt `n` is a uniform random time from 1 second to min(30 seconds, 5 seconds x 2^n). Before, the first retry waited exactly 1 second.
- `web/src/live.test.ts`: new tests for the first window, the ceilings and the drawn wait. The existing backoff tests use the new values.
- `api/tests/measure/`: the burst phase has three cases. The spread case gives the verdict. Two all-at-once cases are labelled stress cases: one with the clients in the server process, one with the clients in a separate process.
- `api/tests/measure/backoff.py`: the Python copy of the rule. A test checks it against `web/src/live.ts`.
- `web/src/NotificationLive.test.tsx` and one test of `web/src/AppLive.test.tsx` build the client of the app with `Math.random`. They stepped the clock by the old fixed 1-second first retry. They now set `Math.random` to 0, so the first retry is 1 second again. Before this, `make test` failed 5 tests of `NotificationLive.test.tsx`, and the `AppLive` test failed 2 of 3 runs.

## Acceptance tests (06)
- AT-130 (C, 06-delivery-and-acceptance, section 5.14): the reconnect changes (AT-130.7) and the p95 (AT-130.1). `make measure-at130` runs them again.
- AT-132 (C / P): no test in this packet. The deploy case benefits from the spread. Increment 7 runs AT-132.
- R-038 has no AT ID. The live workload test of ARCHITECTURE.md 6.8 is the evidence. `make measure-live` runs it.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-130.1 | The p95 of the whole sample with the new delay | E2E, two browsers | `make measure-at130` |
| AT-130.7 | Changes inside the longer reconnect window | E2E, two browsers | `make measure-at130` |
| R-038 | Reconnect burst with the spread delay (verdict) | API, WebSocket | `make measure-live`, phase `burst` |
| R-038 | Reconnect burst all at once (stress) | API, WebSocket | `make measure-live`, phases `burst_all_at_once` and `burst_all_at_once_process` |

## Acceptance criteria coverage
- AC1: `web/src/live.test.ts`: "the first retry delay covers the whole window from 1 to 5 seconds".
- AC2: `web/src/live.test.ts`: "retryDelay stays from 1 second to the doubled ceiling, at most 30 seconds".
- AC3: `web/src/live.test.ts`: "the backoff ceiling doubles from 5 to 30 seconds, and the first valid frame resets it", "after a close the client reconnects with backoff, and subscribes again with new sub IDs", "the first reconnect waits the drawn delay, not 1 second" and the five "counts for nothing" cases.
- AC4: `web/src/live.test.ts`: "a 4003 close reconnects only at the next visibility change, not on a timer" and "a 4001 close drops the queued work first, then reports the session end, and never reconnects". Both are unchanged.
- AC5: `web/src/live.test.ts`: "a visibility change to visible and an online event end a reconnect wait at once" (unchanged, with `random` at its top, so the timer wait is 5 seconds).
- AC6: `api/tests/test_measure_live_tool.py`: `test_backoff_matches_the_web_client` and `test_retry_delay_window`.
- AC7: `api/tests/test_measure_live_tool.py`: `test_spread_delays_are_seeded`, `test_reload_paths` and `test_child_job_round_trip`. The `make measure-live` run shows the three cases.
- AC8: `api/tests/test_measure_live_tool.py`: `test_stress_case_does_not_fail_the_run`, `test_spread_case_failure_fails_the_run` and `test_unavailable_in_stress_does_not_fail_the_run`.
- AC9: `docs/reviews/live-acceptance-measurement.md`, section 11.
- AC10: the spec section "Effect on AT-130" and section 11 of the record.

## Edge cases
- From spec:
  - `random` gives 0: 1,000 ms.
  - `random` close to 1: close to the ceiling.
  - A very large attempt number: at most 30,000 ms.
  - A close before the first valid frame: the `/me` check first, then the new delay ("online and visibilitychange during the /me check open no socket", unchanged).
  - A wake event during the delay: at once (AC5).
  - A child process that fails: its case reports `child_failed`.
- Additional adversarial cases:
  - The old rule fails the new tests. A run of `web/src/live.test.ts` against the old `retryDelay()` failed 9 tests, including the first-window test.
  - Attempt 5000 with `random` 0.999 stays at most 30,000 ms, and with `random` 0 gives 1,000 ms. No `Infinity` and no `NaN`.
  - Eleven different draws of `random` give eleven different first delays. The old rule gave one value.
  - A changed constant in `web/src/live.ts`, for example a first ceiling of 4,000 ms, fails `test_backoff_matches_the_web_client`.
  - An `unavailable` closure in a stress case does not fail the run. The same closure in the spread case does.

## Notes
- Flaky risks: the measurement runs depend on the machine load. Other jobs can run on the same host. The record states the host load where it is known.
- Determinism considerations: each test that builds the client of the app sets `Math.random` to 0, or injects `random`. The full web suite passed 4 runs in a row after this change.
- Measurement determinism: the web tests use fake timers and an injected `random`. The burst tool draws its delays from `random.Random(--burst-seed)`, so a run with the same seed uses the same delays.
