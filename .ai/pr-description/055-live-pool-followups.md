# fix(live): give each live connection its own pool (packet 055)

## Summary
- The checks of each live connection read through their own pool, the live connection pool: the deadline timer, the subscribe check, the hand-off with the check before send and the queue screen.
- The pool has 15 connections, no overflow and pre-ping (P). One connection for each caller is not possible: up to 3 callers for each of up to 1,000 connections.
- 15 keeps the share that these callers had in the request pool, now for them alone. Each API process needs up to 34 database connections: 15 + 15 + 3 + 1.
- The fail-closed rules and deadlines of AC-27 rules 18 and 21 do not change. The handshake admission keeps the request pool.
- Docs sync: ARCHITECTURE.md 6.8 (CRLF kept) and spec 025 name the reconnect rule of packet 053 and the pools. Spec 053 names 3 live check connections.
- Burst tool (Codex findings of packet 053): failed and hung reloads count, every `InvalidHandshake` is a refused client, the drain waits for handshakes, and each case records its reload path and the source of each `unavailable` close.
- Result: the spread burst passes. The all-at-once stress cases still lose connections, 18 and 27 of 100, all through the deadline timer. Refer to "Open Risks" and the question.

## Spec
- Spec: `docs/specs/055-live-pool-followups.md`
- Test plan: `docs/test-plans/055-live-pool-followups.md`
- PR draft path: `.ai/pr-description/055-live-pool-followups.md`
- Requirements covered:
  - AC-27 rules 2 to 5, 18 and 21 (C, C / P): no rule changes. The checks read through the live connection pool
  - DEC-45.12 (C), RT-07 (C): not changed
  - R-038 (P) and the client reconnect limit of ARCHITECTURE.md 6.8 (P): repeated burst, docs sync
  - AT-130 (C): scoped rerun.

## Acceptance Criteria
- [x] AC1: The deadline timer, the subscribe check, the hand-off and the queue screen of each live connection use the live connection engine. It has 15 connections, no overflow and pre-ping. The request engine and the live check engine are separate.
- [x] AC2: With every connection of the request pool held, an open live connection still runs each moved check. The deadline timer reads the session, a new subscription gets `subscribed`, and an access change delivers `subscription.closed` within 5 seconds. The connection stays open.
- [x] AC3: When the live connection pool cannot reach the database, each moved check still fails closed. The deadline timer, the subscribe check and the hand-off each close the connection with `unavailable` within 5 seconds.
- [x] AC4: The database ends every connection of the live connection pool. Then the deadline timer, the subscribe check and the hand-off each run a successful query on a new backend of that pool, and the connection stays open.
- [x] AC5: Five live connections run their deadline timer, a subscribe check and a hand-off at the same time. All 15 callers hold a connection of the live connection pool at once, with the request pool held. No connection closes.
- [x] AC6: The fail-closed rules and deadlines do not change: 4 seconds for the access check, 1 second for a timer read and a reconciliation query, 2 seconds for a closure delivery and 1 second for a send. The live check pool keeps 3 connections.
- [x] AC7: The loss test of packet 053 tags each checkout of the live check pool with the check that made it. After the loss, the access check and the reconciliation each check out a new backend of that pool.
- [x] AC8: In the burst tool, a view reload that raises an exception, or that has not ended 10 seconds after the close, counts as a failed reload. This holds in the server process and in the child process.
- [x] AC9: An `InvalidMessage` in the handshake counts as a refused client, and the tool goes on.
- [x] AC10: The drain check of a burst case also waits for the handshakes that the server is still accepting.
- [x] AC11: Each burst case records its reload path and the source of each `unavailable` close request.
- [x] AC12: The spec 053 security notes, its AC14, the `engine.py` docstring and the live pool tests name the real pool sizes. ARCHITECTURE.md 6.8 and spec 025 name the delay rule, the three pools and 34 connections for each API process. ARCHITECTURE.md keeps its CRLF line endings.
- [x] AC13: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (three burst cases) and `make measure-at130`. The earlier numbers stay unchanged.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Authorisation: the moved checks run the same queries with the same runtime role. Only their database connections change. They keep their fail-closed results and deadlines.
  - `test_moved_checks_fail_closed_when_database_unreachable` shows that the new pool does not hide a database loss, for the timer, the subscribe check and the hand-off.
  - The hand-off takes the same locks in the same order (DEC-29.4). `test_statement_order` now reads the statements of the hand-off connection only.
  - Network: each API process opens up to 15 more connections to PostgreSQL, 34 in total, with the same URL, TLS arguments and `hide_parameters`.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- The checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- `make lint`: passed. mypy found no issue in 355 source files. Import-linter kept 4 of 4 contracts.
- `make test`: passed. pytest 3792 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- `make e2e-dev`: 46 passed in 3.3 minutes. `make e2e-clean` ran after it, and nothing remains.
- `make measure-live` (start 16:37 UTC): exit status 0, no problem. R-038 burst: Pass.
  - Spread case: 100 of 100 reconnected, 90 of 90 subscribed, no `unavailable` closure, no failed reload. Time to the last `subscribed` p50 / p95 / max 263.4 / 1,174.2 / 1,464.4 ms.
  - All at once, server process (stress): 82 of 100 reconnected, 18 `unavailable`, all from `_watch_deadline`.
  - All at once, separate process (stress): 73 of 100 reconnected, 27 `unavailable`, all from `_watch_deadline`.
  - No fail-closed moment of the access check. The live check pool wait stayed at most 20.8 ms.
- `make measure-at130` (run `5be89558bb4f`): Pass for the scoped rerun. Whole sample p95 676.7 ms (n 200, 0 misses).
- With the router wired back to the request engine, 4 tests of `test_live_connection_engine.py` failed. With a pool of 14, the all-callers test failed.
- The live pool tests passed 3 runs in a row.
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

## Open Risks
- The all-at-once stress cases lost 18 and 27 of 100 connections, against 9 and 5 in packet 053 round 3. Every loss came from the deadline timer. Its session read at connect waited past its 1-second bound for the live connection pool.
- The spread case is close to the limits: a pool wait of 979.9 ms against the 1-second timer bound, and a write response p95 of 972.5 ms against 1,000 ms.
- The examination opens one snapshot for each user. Under burst load its p95 was 1.3 to 1.7 seconds for 20 users, against a 2-second bound.
- A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay (spec 025).
- The handshake admission still waits for the request pool. It does not fail closed.

## Questions for David
- The deadline timer in an all-at-once burst (record section 14.5):
  - A (recommended): the admission query also reads the time left, and the timer starts from it. A burst then makes 100 fewer reads in the pool.
  - B: a larger live connection pool, for example 30 (49 connections for each API process).
  - C: accept the stress result. The spread case passes.

## Follow-ups
- A set-based examination across users.
- Jitter on the immediate reconnect after `online`, if the site-wide risk shows in production.
- Packet 053 round 3: the steady count, the slow-client closures and the stall waits of the tool.

Generated with [Claude Code](https://claude.com/claude-code)
