# fix(live): give each live connection its own pool (packet 055)

## Summary
- The checks of each live connection read through their own pool, the live connection pool.
  - The checks are the deadline timer, the subscribe check, the hand-off with the check before send and the queue screen.
- The pool has 15 connections, no overflow and pre-ping (P). One connection for each caller is not possible: up to 3 callers for each of up to 1,000 connections.
- 15 keeps the share that these callers had in the request pool, now for them alone. Each API process needs up to 34 database connections: 15 + 15 + 3 + 1.
- Round 2 (David, option A): the handshake admission read gives the deadline timer its first deadline. The timer reads nothing when a connection opens. It reads the session only at each deadline.
- The fail-closed rules and deadlines of AC-27 rules 18 and 21 do not change. The admission keeps the request pool and its conditions.
- Docs sync: ARCHITECTURE.md 6.8 (CRLF kept) and spec 025 name the reconnect rule of packet 053 and the pools. Spec 053 names 3 live check connections.
- Burst tool (Codex findings of packet 053): failed and hung reloads count, and every `InvalidHandshake` is a refused client.
  - The drain waits for handshakes in progress. Each case records its reload path and the source of each `unavailable` close.
  - Round 2 (Codex finding 2): the 10-second reload grace starts when the socket closes.
- Round 3 (Codex finding 1 of `dee3e4b`): the admission and the timer read at each deadline take the loop clock after the pool checkout. A checkout wait no longer makes the timer early.
- Round 4 (Codex review of `bbac238`): AC15 allows an early deadline read by at most the admission query time, followed by a re-arm. The burst tool counts cancelled reloads.
- Result, round 2: the spread burst passes. The all-at-once stress cases lost no connection. In round 1 they lost 18 and 27 of 100 through the timer read at connect time.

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
- [x] AC4: The database ends every connection of the live connection pool. Then the deadline timer, the subscribe check and the hand-off each run a successful query. Each query runs on a new backend of that pool. The connection stays open.
- [x] AC5: Five live connections run their deadline timer, a subscribe check and a hand-off at the same time. All 15 callers hold a connection of the live connection pool at once, with the request pool held. No connection closes.
- [x] AC6: The fail-closed rules and deadlines do not change. The access check has 4 seconds. A timer read and a reconciliation query have 1 second each. A closure delivery has 2 seconds, and a send has 1 second. The live check pool keeps 3 connections.
- [x] AC7: The loss test of packet 053 tags each checkout of the live check pool with the check that made it. After the loss, the access check and the reconciliation each check out a new backend of that pool.
- [x] AC8: In the burst tool, a view reload that raises an exception counts as a failed reload. A reload that has not ended 10 seconds after the close also counts. This holds in both processes.
- [x] AC9: An `InvalidMessage` in the handshake counts as a refused client, and the tool goes on.
- [x] AC10: The drain check of a burst case also waits for the handshakes that the server is still accepting.
- [x] AC11: Each burst case records its reload path and the source of each `unavailable` close request.
- [x] AC12: The spec 053 security notes, its AC14, the `engine.py` docstring and the live pool tests name the real pool sizes. ARCHITECTURE.md 6.8 and spec 025 name the delay rule, the three pools and 34 connections for each API process. ARCHITECTURE.md keeps its CRLF line endings.
- [x] AC13: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (three burst cases) and `make measure-at130`. The earlier numbers stay unchanged.
- [x] AC14: The deadline timer starts from the seconds left that the admission read gave. While a connection opens, the timer makes no read, and nothing checks out a connection of the live connection pool.
- [x] AC15: The deadline timer closes the connection with `session_ended` at the deadline that the admission gave. Its read at the deadline can run early by at most the time of the admission query. An early read that finds the session still valid re-arms the timer. The read at the deadline has a bound of 1 second. If the read fails or passes this bound, the timer closes the connection with `unavailable`. A connection can therefore stay open for at most 1 second past its deadline. Main has the same bound.
- [x] AC16: A session that ends earlier than the admission deadline still closes within the reconciliation limit of 5 seconds.
- [x] AC17: The 10-second reload grace starts when the socket closes. A reload that ends after the grace counts as failed, also when it ends before the cleanup of the tool.
- [x] AC18: The record has the round 2 numbers beside the round 1 numbers. It names the function that asked for each `unavailable` close, and it states only what the probes confirm.
- [x] AC19: When the admission waits 1.5 seconds for a request pool connection, the timer does not read or close before the real deadline. It closes with `session_ended` at that deadline.
- [x] AC20: A timer read at a deadline waits about 0.7 seconds for a connection of the live connection pool. The timer then makes no early read before the real deadline.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Authorisation: the moved checks run the same queries with the same runtime role. Only their database connections change. They keep their fail-closed results and deadlines.
  - Round 2: the admission query keeps its conditions and adds one column, the seconds left. A failed or late admission read still fails the handshake.
  - The timer still reads the session at each deadline with database time. A session that ends early still closes through `session_ended` and the reconciliation (AC16).
  - `test_moved_checks_fail_closed_when_database_unreachable` shows that the new pool does not hide a database loss.
  - The hand-off takes the same locks in the same order (DEC-29.4). `test_statement_order` now reads the statements of the hand-off connection only.
  - Network: each API process opens up to 15 more connections to PostgreSQL, 34 in total. They use the same URL, TLS arguments and `hide_parameters`.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- Round 4 `make measure-live` (start 20:23 UTC): exit status 0, no problem. R-038 burst: Pass.
  - Spread case: 100 of 100 reconnected, 90 of 90 subscribed, no `unavailable` closure, no failed reload.
  - All at once, server process (stress): 100 of 100 reconnected, 100 `disconnected`.
  - All at once, separate process (stress): 0 of 100 open at the end, 100 `unavailable`, all from `_fail_closed`.
- Round 4 negative check: with the round 3 `clients.py`, `test_cancelled_reload_is_counted` failed.
- Round 4: `test_live_timer_admission.py` passed 3 runs in a row.
- Round 4 `make lint`: passed. mypy found no issue in 356 source files. Import-linter kept 4 of 4 contracts.
- Round 4 `make test`: passed. pytest 3801 passed. Vitest 955 passed in 41 files.
- Round 4 `make security` and `make precommit`: passed.
- Round 4 `make e2e-dev`: 46 passed in 3.4 minutes. `make e2e-clean` ran after it, and nothing remains.
- Round 3 checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- Round 3 `make lint`: passed. mypy found no issue in 356 source files. Import-linter kept 4 of 4 contracts.
- Round 3 `make test`: passed. pytest 3799 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- Round 3 `make security` and `make precommit`: passed.
- Round 3 `make e2e-dev`: 46 passed in 3.4 minutes. `make e2e-clean` ran after it, and nothing remains.
- Round 3 negative checks: with the round 2 `router.py`, AC19 failed. With the round 2 `connection.py`, AC20 failed. Each timer read early.
- Round 3: `test_live_timer_admission.py` passed 4 runs in a row.
- Round 3 moved the clock only, so no new measurement ran. The round 2 numbers below stay the result.
- Round 2 checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- `make lint`: passed. mypy found no issue in 356 source files. Import-linter kept 4 of 4 contracts.
- `make test`: passed. pytest 3797 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- `make e2e-dev`: 46 passed in 3.4 minutes. `make e2e-clean` ran after it, and nothing remains.
- `make measure-live`, round 2 (start 18:15 UTC): exit status 0, no problem. R-038 burst: Pass.
  - Spread case: 100 of 100 reconnected, 90 of 90 subscribed, no `unavailable` closure, no failed reload.
  - Spread margins: pool wait maximum 296.4 ms against the 1-second timer bound. Write response p95 473.7 ms against 1,000 ms.
  - All at once, server process (stress): 100 of 100 reconnected, 100 `disconnected`, no `unavailable`.
  - All at once, separate process (stress): 100 of 100 reconnected, 100 `disconnected`, no `unavailable`.
  - The close-source probe recorded no `unavailable` close request in any case.
- `make measure-live`, round 1 (start 16:37 UTC): exit status 0. The stress cases lost 18 and 27 connections, all asked for by `_watch_deadline`.
- `make measure-at130`, round 2 (run `2299ab20ce2c`): Pass for the scoped rerun. Whole sample p95 634.2 ms (n 200, 0 misses).
- Round 2 negative checks:
  - With the router giving no admission value, AC14 failed.
  - With the round 1 `clients.py`, both reload grace tests failed.
- Round 1 negative checks: with the router on the request engine, 4 pool tests failed. With a pool of 14, the all-callers test failed.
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

## Codex review of `49940e6`
- Finding 1 (the timer read at connect time): fixed with option A. The admission read gives the first deadline.
- Finding 2 (the reload grace): fixed. The grace starts when the socket closes.
- Finding 3 (the child gives an `OSError` reload the status 0): a Follow-up, as David decided.
- Finding 4 (the stalled checkouts): fixed. The record states only what the probes confirm.
- The STE errors: fixed in this draft, in specs 053 and 055 and in the test plan.

## Codex review of `dee3e4b`
- Finding 1 (the clock before the checkout): fixed in the admission. The generalising check found the same pattern in the timer read at each deadline and fixed it too.
- Finding 2 (reload counts): a Follow-up, as David decided.
- Finding 3 (the queue screen in the exhausted-pool test): a Follow-up, as David decided.
- Round 3 moved the clock only. The pool callers did not change, so no new `make measure-live` or `make measure-at130` run took place.

## Codex review of `bbac238`
- F1 (the early read): the timer design stays. AC15 is reworded, and a new test shows the early read re-arms and the connection closes at the deadline.
- F2 (a cancelled reload): fixed. It counts as a failed reload.
- F3 (the child `OSError` label): a Follow-up.
- The F2 fix changes how a burst case counts, so `make measure-live` ran once more (record section 14.8).

## Open Risks
- Round 4 rerun: the separate-process stress case lost all 100 connections. The access check failed closed, because two examinations passed their 2-second bound.
- Round 4 rerun: the spread case write response p95 was 1,944.7 ms, and its pool wait reached 1,559.2 ms.
- The stress pool wait still reached 1.3 to 1.6 seconds in round 2. A timer read at a deadline that waits more than 1 second still closes its connection.
- The stress cases slow the writes: a write response p95 of 1,888.7 ms in the server-process case. They give no verdict.
- The slowest examination of the access check took 2,003.7 ms in a stress case. It finished, but at its 2-second bound.
- A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay (spec 025).
- One measurement run is one sample of the machine load.

## Follow-ups
- Codex F1 of `e84d109`: enforce the absolute expiry without a database read, and test a live pool with all 15 connections taken.
- Codex F2 of `e84d109`: make the AC5 test wait for the timer reads before it cancels them.
- Codex F3 of `bbac238` (`burst_child.py:52`, first raised as finding 3 of `49940e6`): label the child `OSError` reload apart from a status code.
- Codex finding 2 of `dee3e4b`: count a late HTTP 500 reload once, and count each column reload of a pending task.
- Codex finding 3 of `dee3e4b`: make the exhausted-pool test also trigger the queue screen.
- A set-based examination across users.
- Jitter on the immediate reconnect after `online`, if the site-wide risk shows in production.
- Packet 053 round 3: the steady count, the slow-client closures and the stall waits of the tool.

Generated with [Claude Code](https://claude.com/claude-code)
