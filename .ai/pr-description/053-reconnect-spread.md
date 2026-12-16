# fix(live): spread reconnects and isolate the access check (packet 053)

## Summary
- The packet now fixes two things:
  - the reconnect spread of the web client (round 1, PM-131 B)
  - the access check of the live hub (round 2, PM-135 A).
- Web client: the wait before reconnect attempt `n` is a random time from 1 second to min(30 seconds, 5 seconds x 2^n). This rule is full jitter, a P value inside the 1 to 30 seconds of ARCHITECTURE.md 6.8.
- Before, the first reconnect waited exactly 1 second, so a herd came back together. The reconnect on `visibilitychange` and `online` stays immediate.
- Server: the access check (AC-27 rule 18) and the session reconciliation (DEC-45.8) read through their own pool of 2 connections. The pool has pre-ping and no overflow.
- Cause, from the new probe: one examination makes one pool checkout for each user. In the burst, the board loads held the 15 request connections, and one checkout waited up to 684 ms.
- 20 such waits filled the 2-second examination bound, so the hub failed closed and closed every connection.
- The fail-closed rules and limits do not change. Each API process now needs up to 18 database connections: the request pool, `LISTEN` and the 2 live check connections.
- `make measure-live` runs the burst in three cases and times the access check. The spread case gives the verdict. The all-at-once burst of packet 033 stays as two labelled stress cases.
- Result: the R-038 burst passes. AT-130 passes.

## Spec
- Spec: `docs/specs/053-reconnect-spread.md`
- Test plan: `docs/test-plans/053-reconnect-spread.md`
- PR draft path: `.ai/pr-description/053-reconnect-spread.md`
- Requirements covered:
  - R-038 (P) and the client reconnect limit of ARCHITECTURE.md 6.8 (P): the new delay rule inside the range, and the repeated burst
  - AC-27 rule 18 (C / P) and DEC-45.8 (C): the rules and limits do not change. The checks read through their own pool
  - RT-07 (C), RT-02 (C) and DEC-45.12 (C): not changed
  - AT-130 (C): run again. AT-132 (C / P): not run
  - PM-131 B and PM-135 A (C, David, 2026-12-16).

## Acceptance Criteria
- [x] AC1: `retryDelay(0, random)` covers the whole first window. It gives 1,000 ms for `random` 0, 3,000 ms for 0.5 and 5,000 ms for 1. Each value of `random` gives a different delay.
- [x] AC2: For every attempt, the delay is from 1,000 ms to min(30,000 ms, 5,000 ms x 2^attempt). The ceiling doubles at each attempt and never passes 30,000 ms.
- [x] AC3: The live client waits the new delay before each scheduled reconnect, and the first valid frame resets the attempt to 0. Fake-timer tests show the waits.
- [x] AC4: The 4001 close and the 4003 close keep their rules. A 4001 close never reconnects. A 4003 close reconnects only on `visibilitychange` to visible or `online`, at once.
- [x] AC5: `visibilitychange` to visible and `online` still end a reconnect wait at once, with no delay.
- [x] AC6: `api/tests/measure/backoff.py` gives the same delays as `retryDelay()`. A tool test reads the constants of `web/src/live.ts` and fails when they differ.
- [x] AC7: The burst phase of `make measure-live` has three labelled cases. The spread case gives the verdict. The two all-at-once cases are stress cases, one with the clients in a separate process. Each case records its reconnects, timings and closures.
- [x] AC8: The tool fails the run for a problem of the spread case. It reports the stress cases and does not fail the run for them. Tool tests show both rules.
- [x] AC9: `docs/reviews/live-acceptance-measurement.md` has new round sections with the numbers of `make measure-live` and `make measure-at130`. The packet 033 numbers stay unchanged.
- [x] AC10: The spec states the effect of the new delay on the AT-130 p95 at a 5% share of reconnect changes. The record holds the measured value.
- [x] AC11: The access watcher and the session reconciliation read through their own engine of 2 connections with no overflow. The hand-off and the deadline timer keep the request engine.
- [x] AC12: With every connection of the request pool held, the access check still reads a new revision and examines every subscription. The reconciliation closes nothing, and the live connection stays open.
- [x] AC13: When the live check pool cannot reach the database, the access check still fails closed with `unavailable` within 5 seconds.
- [x] AC14: After the database ends both connections of the live check pool, the next checks open new connections. The connection stays open, and each connection goes back to the pool.
- [x] AC15: `make measure-live` times the access check in each phase. It records the pool wait, the queries, the time for each connection and the fail-closed moments. The record holds these numbers at 30 and at 100 connections.
- [x] AC16: In the burst tool, the errors of the stress cases do not decide the exit status. A close during `hello` or `subscribe` does not stop the tool. Each case counts only its own closures.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Authorisation: the access check and the session reconciliation run the same queries with the same runtime role. Only their database connections change. They keep their fail-closed rules and limits.
  - `test_fails_closed_when_database_unreachable` shows that the own pool does not hide a database loss.
  - Network: each API process opens up to 2 more connections to PostgreSQL, with the same URL, TLS arguments and `hide_parameters`.
  - The session rules of the live client do not change: 4001, the `/me` check after a refused handshake and the CSRF `hello` (DEC-48, packet 029).
  - The burst child gets the synthetic session tokens on standard input, never as arguments. Its output holds no token. It connects only to 127.0.0.1.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- All checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- `make lint`: passed. mypy found no issue in 353 source files. Import-linter kept 4 of 4 contracts.
- `make test`: passed. pytest 3760 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- `make e2e-dev`: 46 passed in 3.4 minutes. `make e2e-clean` ran after it, and nothing remains.
- `make measure-live` after the fix (start 12:03 UTC): exit status 0, no problem.
  - Spread case: 90 of 90 reconnected. Time to the last `subscribed` p50 / p95 / max 238.0 / 846.3 / 1,190.9 ms. No `unavailable` closure. Write response p95 894.3 ms.
  - All at once, server process (stress): 88 of 90. 1,276.5 / 2,307.6 / 3,437.7 ms. 3 `unavailable` closures of single connections.
  - All at once, separate process (stress): 90 of 90. 1,236.6 / 2,654.9 / 3,218.3 ms. 2 `unavailable` closures of single connections.
  - No phase had a fail-closed moment. The access check pool wait stayed at most 100.1 ms.
- `make measure-live` before the fix (start 11:49 UTC, with the probe): exit status 1. The access check failed closed once in each burst case.
  - Its pool waits reached 611.4 ms, and cancelled waits reached 683.9 ms. A finished examination took about 80 to 90 ms at the p50.
- `make measure-at130` (run `75732a1e32c8`): Pass. Whole sample p95 698.6 ms (n 200, 0 misses). Reconnect changes 1,569.9 to 5,229.2 ms. Save time p95 90.5 ms.
- `test_check_runs_when_request_pool_is_exhausted` failed with the fix removed. Both checks then failed closed.
- `.github/scripts/validate_pr.py` on this draft: passed.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Codex round 1
- Findings 1 to 3 (the burst tool): fixed. The stress errors stay in their own record, a close during `hello` is a failed open, and each case counts only its own closures.
- Finding 4 (millisecond rounding): fixed. The tool rounds each delay to whole milliseconds, half up, as `Math.round` does.
- Finding 5 (the reload path of the separate process): a follow-up. The child reloads through HTTP. The same-process clients call the application directly.
- Finding 6 ("in the measured runs" wording): fixed in the spec section "Effect on AT-130".
- The STE errors: fixed in the spec, the test plan, this draft, the record and the CHANGELOG.

## Open Risks
- The hand-off, the deadline timer and the subscribe check still use the request pool. Under a full pool they can close single connections with `unavailable`, as in the stress cases.
- The examination opens one snapshot for each user. Under the burst load its p95 was 1.1 to 1.4 seconds for 20 users, against a 2-second bound.
- A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay (spec 025).
- A single dropped tab now waits 1 to 5 seconds before its first reconnect, not 1 second. The board shows Reconnecting during the wait.
- Follow-ups: the docs sync of ARCHITECTURE.md 6.8 and spec 025, a set-based examination across users and Codex finding 5.

Generated with [Claude Code](https://claude.com/claude-code)
