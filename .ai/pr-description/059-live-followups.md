# perf(live): close live follow-ups of packets 055 and 056 (packet 059)

## Summary
- This packet closes the open live follow-ups of packets 055 and 056. David chose it on 2026-12-17.
- Absolute expiry without a database read (Codex F1 of `e84d109`, DEC-49):
  - DEC-49 (2026-12-17) limits the session-deadline re-read of SES-01 (implementation) item 7 to the idle deadline.
  - The admission read gives the window of the absolute deadline. A loop timer closes the connection with `session_ended` at its end, with no read of the live connection pool.
  - The close is never early. It is late by at most the admission query time. The delivery guard of each hand-off still stops every frame at the real deadline.
  - The timer still reads the session at an idle deadline, with its 1-second bound and its fail-closed `unavailable` close.
- Streamed bulk reads (Codex R3 finding 1 of packet 056): the notification, membership and drain reads of the examination use `AsyncConnection.stream()` with `yield_per` 500.
  - A server-side cursor fetches the rows in the same REPEATABLE READ snapshot. The event loop gets a turn between fetches.
  - The equivalence tests and the query count test of packet 056 pass unchanged.
- The AC5 test of spec 055 now waits until each timer read ends with a value, before it cancels the timers (Codex F2 of `e84d109`).
- The exhausted-pool test of spec 055 now triggers the queue screen on the live connection pool (Codex finding 3 of `dee3e4b`).
- The burst tool counts each failed reload once:
  - A late HTTP 500 counts once, under `500`.
  - The child process labels a refused or reset reload `oserror`, and an HTTP failure with its status.
  - The cleanup counts each column reload that a load task still owes.
  - Round 2: a reload that the cleanup cancels counts only as `unfinished`.
- Round 3: each streamed read closes its generator in the consuming task (`contextlib.aclosing()`). A cancel in the middle of a stream no longer leaves the close to the finalizer of the async generator.
- Round 4: `streamed()` also closes its `AsyncResult` in a `finally` block. `stream()` skips that close on `GeneratorExit`, so before this round PostgreSQL kept the cursor until the rollback.

## Spec
- Spec: `docs/specs/059-live-followups.md`
- Test plan: `docs/test-plans/059-live-followups.md`
- PR draft path: `.ai/pr-description/059-live-followups.md`
- Requirements covered:
  - SES-01 (implementation) item 7 (C): revised by DEC-49 (C, new)
  - AC-27 rules 17 to 21 (C, rule 18 value P): no rule changes
  - DEC-45.8 (C): not changed
  - R-038 (P): repeated burst
  - AT-89 and AT-130 (C): the close is not early, and AT-130 ran twice.

## Acceptance Criteria
- [x] AC1: The AC5 test of spec 055 waits until each of the five extra timers ends its session read with a value. Only then does it cancel them. The request pool stays held during the wait.
- [x] AC2: The notification, membership and drain reads of the examination stream their rows through a server-side cursor. Each fetch takes at most 500 rows. With more rows than one fetch, the event loop runs another task while only a part of the result is decoded. The test counts loop turns and decoded values, with no wall-clock limit.
- [x] AC3: The streamed reads keep the one REPEATABLE READ snapshot, the batch limits and the fail-closed bound. The equivalence tests and the query count test of packet 056 pass unchanged.
- [x] AC4: The child process of the burst tool labels a refused or reset reload `oserror` and an HTTP failure with its status. It does not use the label `status`.
- [x] AC5: A late HTTP 500 reload counts once, in both processes. At the cleanup, a load task with several owed column reloads counts each one.
- [x] AC6: The exhausted-pool test (AC2 of spec 055) triggers the queue screen. The screen runs on the live connection engine, with every request pool connection held, and the connection stays open.
- [x] AC7: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (three burst cases) and `make measure-at130`. The earlier numbers stay unchanged.
- [x] AC8: The Follow-ups of specs 055 and 056 mark each closed item as done in packet 059. ARCHITECTURE.md 6.4 names the streamed reads and promises no fixed number of round trips. It keeps its CRLF line endings.
- [x] AC9: A connection whose absolute deadline comes before its idle deadline closes with `session_ended` at the absolute deadline that the admission gave. The timer makes no session read for it. The close is never early, and it is late by at most the admission query time.
- [x] AC10: With all 15 connections of the live connection pool held, a connection still closes with `session_ended` at its absolute deadline, within 0.5 seconds. No read of the live connection pool takes place.
- [x] AC11: The timer still reads the session at an idle deadline that comes before the absolute deadline. A valid session re-arms the timer, and the later absolute deadline closes the connection without a read. A failed read or a read past its 1-second bound still closes with `unavailable`. A read that waits for the pool at the absolute deadline ends with `session_ended` at that deadline. The tests of packet 055 for its AC6, AC15, AC16, AC19 and AC20 still pass.
- [x] AC12: The register records DEC-49 in the format of DEC-48: record fields, the rule, the reason, the superseded rule text and the ledger rows. ARCHITECTURE.md 4.3 item 7 and the pool row of 6.8 follow DEC-49. Each keeps the old text in a "Superseded by DEC-49" note (round 4 for the pool row). Both files keep CRLF. The Follow-up of spec 055 marks Codex F1 as done.
- [x] AC13: The cleanup counts a hung reload once, as `unfinished`. An `OSError` that its cancel raises does not count again, in either process.
- [x] AC14: The record has a second `make measure-at130` run of round 2, with its p95, its verdict and the host load, beside the first run. The 1,000 ms limit does not change.
- [x] AC15: A cancel of the examination during the drain read, in the pacer step between two fetches, closes the stream in the examination task. The stream closes before the snapshot ends. Round 4: before the rollback, `pg_cursors` on the same connection shows no open cursor. The next checkout of a pool of one connection runs a query, and the event loop reports no error of an async generator.
- [x] AC16: Spec 025 states the idle-only re-read of DEC-49 in three places. They are the SES-01 item 7 bullet, the SES-01 summary row and the live connection pool row (round 4). The timer row of spec 055 states it too. Each keeps the old text in a "Superseded by DEC-49" note.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - DEC-49: at the absolute deadline the hub closes the connection without a read. The close is never early and late by at most the admission query time. `test_absolute_deadline` (AT-89) still finds no early close.
  - The delivery guard locks the session row and checks both deadlines before each send, so no frame leaves after the real deadline.
  - The idle deadline keeps its read, its 1-second bound and its fail-closed close (`test_idle_read_still_fails_closed`).
  - The examination runs the same statements, with the same bound parameters, in the same snapshot. Only the fetch changes (`test_stream_stays_in_the_snapshot`).
  - The burst tool is test code. It keeps its tokens on standard input.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- Round 4 `make lint`: passed. mypy found no issue in 363 source files. Import-linter kept 4 of 4 contracts.
- Round 4 `make test`: passed. pytest 3845 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- Round 4 `make security` and `make precommit`: passed. pip-audit and both npm audits found no vulnerability.
- Round 4 `make e2e-dev`: 46 passed in 3.3 minutes. `make e2e-clean` ran after it, with no other e2e stack on the host. Nothing remains.
- Round 4 negative check: on `eb0d6b5` the strengthened cancel test failed. `pg_cursors` showed 1 open cursor before the rollback. After the explicit close it shows 0.
- Round 4: the tests of packet 056 passed unchanged.
- Round 4 `make measure-live` (start 23:04 UTC, load average about 4.5): exit status 0, no problem. R-038 spread burst: Pass. Every burst case kept 100 of 100 connections, with no `unavailable` closure and no failed reload.
- Round 3 `make lint`: passed. mypy found no issue in 363 source files. Import-linter kept 4 of 4 contracts.
- Round 3 `make test`: passed. pytest 3844 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- Round 3 `make security` and `make precommit`: passed. pip-audit and both npm audits found no vulnerability.
- Round 3 `make e2e-dev`: 46 passed in 3.5 minutes. `make e2e-clean` ran after it, with no other e2e stack on the host. Nothing remains.
- Round 3 negative check: before the fix, `test_cancel_mid_stream_closes_the_cursor_in_the_snapshot` failed. The finalizer task `async_generator_athrow` closed the stream, not the examination task.
- Round 3: the tests of packet 056 passed unchanged.
- Round 3 `make measure-live` (start 22:07 UTC, load average about 4.8): exit status 0, no problem. R-038 spread burst: Pass. Every burst case kept 100 of 100 connections, with no `unavailable` closure and no failed reload.
- Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- Round 2 `make lint`: passed. mypy found no issue in 363 source files. Import-linter kept 4 of 4 contracts.
- Round 2 `make test`: passed. pytest 3843 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- Round 2 `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- Round 2 `make precommit`: passed.
- Round 2 `make e2e-dev`: 46 passed in 3.4 minutes. `make e2e-clean` ran after it, with no other e2e stack on the host. Nothing remains.
- Round 2 negative check: before the fix, `test_cancelled_reload_counts_once` failed. The child counted the cancelled reload as `oserror` too.
- Round 2 `make measure-live` (start 20:06 UTC, load average 3.7 to 4.2): exit status 0, no problem. R-038 spread burst: Pass.
  - Every burst case reconnected 100 of 100 and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - Both stress cases kept 100 of 100 connections. No fail-closed moment. Examination p95 22.3 to 228.8 ms.
- Round 2 `make measure-at130` (run `8e311c0e269f`, start at a load of 1.02): Pass. Whole sample p95 772.5 ms, n 200, 0 misses. Save time p95 134.5 ms.
- Round 1 `make measure-at130` (run `38027e9b7cbd`, load about 4.7): Fail. Whole sample p95 1,135.7 ms. One move took 1,135.7 ms.
- Round 1 `make measure-live` (start 12:39 UTC): exit status 0, no problem, R-038 Pass, both stress cases 100 of 100.
- Round 1: `make lint`, `make test` (pytest 3834, Vitest 956), `make security`, `make precommit` and `make e2e-dev` (46 passed) passed.
- Round 1 negative checks: with the old `access.py` and `affected.py`, the drain, membership and inbox stream tests failed. With the old burst tool, the three tool tests of round 1 failed.
- Before the expiry timer, 4 of the 5 first tests of `test_live_absolute_expiry.py` failed. With the pool full, the old timer closed with `unavailable`.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Codex review of `f30d1a1`
- Finding 4: the cleanup counted a cancelled reload as `unfinished` and then as `oserror`. Fixed: an error during a cancel request is the cancel. `test_cancelled_reload_counts_once` covers both processes.
- Finding 5: the stream tests state the cap as the literal 500.
- Finding 6: ARCHITECTURE.md 6.4 names a fixed number of statements, and states that a larger result needs more round trips.
- Finding 7: the footer of this draft has no emoji.
- Finding 8: the perfect tense of the spec and the 26-word sentence of the test plan are rewritten.

## Codex review of `71cb518`
- Finding 1 (`access.py:374`): fixed with `contextlib.aclosing()` at every consumer of `streamed()` and `union_stream()`, inside `union_stream()` and in the `notifies()` loop of the hub. `test_cancel_mid_stream_closes_the_cursor_in_the_snapshot` covers it.
- Finding 2: spec 025 and the timer row of spec 055 follow DEC-49, with the old text in "Superseded by DEC-49" notes.
- Not changed: the two lateness findings stay inside the accepted AC9 bound. The spec Follow-ups state the bound for the idle case.

## Codex review of `eb0d6b5`
- Finding 1 (`set_checks.py:133`): `streamed()` closes its result in `finally`. psycopg then sends `CLOSE` inside the snapshot. The cancel test asserts an empty `pg_cursors` before the rollback. `api/src` has no other `stream()`, `stream_scalars()` or kept `AsyncResult`.
- Finding 2: the pool row of ARCHITECTURE.md 6.8 and the SES-01 summary row and pool row of spec 025 have "Superseded by DEC-49" notes. `tests/test_absolute_expiry_docs.py` checks them.
- Finding 3: the 26-word sentence of the spec is split.
- Not changed: Codex F1 and F2 (timer lateness, inside the AC9 bound). Codex F4 (the counting unit of a task reload) is a spec Follow-up.

## Questions for David
- None. David answered both round 1 questions on 2026-12-17: DEC-49 (option A) and one more AT-130 run (option A).

## Open Risks
- One measurement run is one sample of the machine load. Other jobs ran on the host.
- A streamed read makes one more round trip for each 500 rows. A very large result takes longer, but the loop stays responsive and the bound still fires.
- A named cursor uses the fast-start plan setting of PostgreSQL. The plans of the three reads can differ from the plans of `execute()`.
- The close at the absolute deadline is late by the admission query time. Under burst load that query can take some hundred milliseconds.

## Follow-ups
- The out-of-scope items stay in the Follow-ups of specs 053, 055 and 056.

Generated with [Claude Code](https://claude.com/claude-code)
