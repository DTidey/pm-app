## Summary
- The web client spreads its live reconnects (PM-131 B). The wait before attempt `n` is a uniform random time from 1 second to min(30 seconds, 5 seconds x 2^n) (full jitter, P inside the 1 to 30 seconds of ARCHITECTURE.md 6.8). Before, the first reconnect waited exactly 1 second, so a herd came back together.
- The reconnect on `visibilitychange` and `online` stays immediate (spec 025). The 4001 and 4003 rules do not change.
- `make measure-live` runs the burst in three cases: the spread case with the delays of the web client (verdict), and the all-at-once burst of packet 033 as two labelled stress cases. One stress case runs the clients in a separate process.
- Result: AT-130 passes (p95 607.6 ms). The R-038 burst still fails. The access check of the hub failed closed once in each case, also with a diagnostic spread of 1 to 15 seconds. The packet stops there and asks David (below). No server change.

## Spec
- Spec: `docs/specs/053-reconnect-spread.md`
- Test plan: `docs/test-plans/053-reconnect-spread.md`
- PR draft path: `.ai/pr-description/053-reconnect-spread.md`
- Requirements covered:
  - R-038 (P) and the client reconnect limit of ARCHITECTURE.md 6.8 (P): the new delay rule inside the range, and the repeated burst
  - AC-27 rule 18 (C / P), RT-07 (C), RT-02 (C) and DEC-45.12 (C): not changed
  - AT-130 (C): run again. AT-132 (C / P): not run
  - PM-131 B (C, David, 2026-12-16).

## Acceptance Criteria
- [x] AC1: `retryDelay(0, random)` covers the whole first window. It gives 1,000 ms for `random` 0, 3,000 ms for 0.5 and 5,000 ms for 1. Each value of `random` gives a different delay.
- [x] AC2: For every attempt, the delay is from 1,000 ms to min(30,000 ms, 5,000 ms x 2^attempt). The ceiling doubles at each attempt and never passes 30,000 ms.
- [x] AC3: The live client waits the new delay before each scheduled reconnect, and the first valid frame resets the attempt to 0. Fake-timer tests show the waits.
- [x] AC4: The 4001 close and the 4003 close keep their rules. A 4001 close never reconnects. A 4003 close reconnects only on `visibilitychange` to visible or `online`, at once.
- [x] AC5: `visibilitychange` to visible and `online` still end a reconnect wait at once, with no delay.
- [x] AC6: `api/tests/measure/backoff.py` gives the same delays as `retryDelay()`. A tool test reads the constants of `web/src/live.ts` and fails when they differ.
- [x] AC7: The burst phase of `make measure-live` has three labelled cases: the spread case (verdict), the all-at-once stress case in the server process and the all-at-once stress case with the clients in a separate process. Each case records its reconnects, its timings and its closures by reason.
- [x] AC8: The tool fails the run for a problem of the spread case. It reports the stress cases and does not fail the run for them. Tool tests show both rules.
- [x] AC9: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (all three cases) and `make measure-at130`. The packet 033 numbers stay unchanged.
- [x] AC10: The spec states the effect of the new delay on the AT-130 p95 with the 5% share of reconnect changes, and the record holds the measured value.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The session rules of the live client do not change: 4001, the `/me` check after a refused handshake and the CSRF `hello` (DEC-48, packet 029).
  - The burst child gets the synthetic session tokens on standard input, never as arguments. Its output holds no token. It connects only to 127.0.0.1.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- `UV_NO_SYNC=1 make precommit`: passed.
- `make e2e-dev`: passed. `make e2e-clean` ran after it.
- `make measure-at130` (run `af04729b468d`): Pass. Whole sample p95 607.6 ms (n 200, 0 misses). Reconnect changes 1,867.7 to 4,911.9 ms. Save time p95 80.4 ms.
- `make measure-live`: exit status 1, "100 connections closed as unavailable (the access check failed)".
  - Spread case: 90 of 90 reconnected. Time to the last `subscribed` p50 / p95 / max 366.4 / 1,274.1 / 1,597.3 ms. 100 `unavailable` closures.
  - All at once, server process: 90 of 90. 1,291.0 / 2,219.5 / 2,981.8 ms. 100 `unavailable` closures.
  - All at once, separate process: 88 of 90. 1,215.8 / 2,422.2 / 3,226.9 ms. 100 `unavailable` closures.
  - Diagnostic with a tool window of 1 to 15 seconds (not committed): the spread case subscribed with a p95 of 556.8 ms and still had 100 `unavailable` closures.
- `web/src/live.test.ts` against the old `retryDelay()`: 9 of the new or changed tests failed, as expected.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Questions for David
- The fail-closed access check at 100 connections. The client spread does not fix the burst. Options (record, section 11.4):
  - A (recommended): a server packet gives the access check of the hub its own database connection or a reserved part of the pool, and measures the examination time at 100 connections.
  - B: a server packet measures first where the access check spends its time, then chooses the fix.
  - C: accept the Fail for Increment 2 and keep the fail-closed rule.

## Open Risks
- The R-038 burst stays a Fail until the server question has an answer.
- A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay (spec 025).
- A single dropped tab now waits 1 to 5 seconds before its first reconnect, not 1 second. The board shows Reconnecting during the wait.
- Follow-up: the docs sync of the new P value in ARCHITECTURE.md 6.8 and spec 025.
