# perf(live): stream examination reads and fix the burst tool (packet 059)

## Summary
- This packet closes the open live follow-ups of packets 055 and 056, except one. David chose it on 2026-12-17.
- Streamed bulk reads (Codex R3 finding 1 of packet 056): the notification, membership and drain reads of the set-based examination stream their rows.
  - Before, the async psycopg cursor of SQLAlchemy fetched and decoded every row inside `execute()`.
  - Now `AsyncConnection.stream()` with `yield_per` 500 uses a server-side cursor in the same REPEATABLE READ snapshot. The event loop gets a turn between fetches.
  - The equivalence tests and the query count test of packet 056 pass unchanged.
- The AC5 test of spec 055 now waits until each timer read ends with a value, before it cancels the timers (Codex F2 of `e84d109`).
- The exhausted-pool test of spec 055 now triggers the queue screen on the live connection pool (Codex finding 3 of `dee3e4b`).
- The burst tool counts each failed reload once (Codex finding 2 of `dee3e4b`, finding 3 of `49940e6`, F3 of `bbac238`):
  - A late HTTP 500 counts once, under `500`.
  - The child process labels a refused or reset reload `oserror`, and an HTTP failure with its status. The label `status` is gone.
  - The cleanup counts each column reload that a load task still owes.
- Item 2 of the brief (Codex F1 of `e84d109`, the absolute expiry without a database read) stops at a question for David.
  - ARCHITECTURE.md 4.3, SES-01 (implementation) item 7, is C. It says that the hub re-reads the session deadlines before it closes a connection.
  - The finished code and its 6 tests wait on the local branch `hermes/packet-059-absolute-expiry-proposal` (commit `237c4ae`). It is not part of this PR.

## Spec
- Spec: `docs/specs/059-live-followups.md`
- Test plan: `docs/test-plans/059-live-followups.md`
- PR draft path: `.ai/pr-description/059-live-followups.md`
- Requirements covered:
  - AC-27 rules 17 to 20 and rule 18 (C, rule 18 value P): no rule changes
  - SES-01 (implementation) item 7 (C): not changed. Item 2 waits for a decision
  - R-038 (P): repeated burst
  - AT-130 (C): scoped rerun.

## Acceptance Criteria
- [x] AC1: The AC5 test of spec 055 waits until each of the five extra timers ends its session read with a value. Only then does it cancel them. The request pool stays held during the wait.
- [x] AC2: The notification, membership and drain reads of the examination stream their rows through a server-side cursor. Each fetch takes at most 500 rows. With more rows than one fetch, the event loop runs another task while only a part of the result is decoded. The test counts loop turns and decoded values, with no wall-clock limit.
- [x] AC3: The streamed reads keep the one REPEATABLE READ snapshot, the batch limits and the fail-closed bound. The equivalence tests and the query count test of packet 056 pass unchanged.
- [x] AC4: The child process of the burst tool labels a refused or reset reload `oserror` and an HTTP failure with its status. It does not use the label `status`.
- [x] AC5: A late HTTP 500 reload counts once, in both processes. At the cleanup, a load task with several owed column reloads counts each one.
- [x] AC6: The exhausted-pool test (AC2 of spec 055) triggers the queue screen. The screen runs on the live connection engine, with every request pool connection held, and the connection stays open.
- [x] AC7: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (three burst cases) and `make measure-at130`. The earlier numbers stay unchanged.
- [x] AC8: The Follow-ups of specs 055 and 056 mark each closed item as done in packet 059. Codex F1 of `e84d109` stays open and names the question of this spec. ARCHITECTURE.md 6.4 names the streamed reads and keeps its CRLF line endings.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The examination runs the same statements, with the same bound parameters, in the same snapshot. Only the fetch changes. `test_stream_stays_in_the_snapshot` shows that a streamed read does not see a later commit.
  - The fail-closed bound and the check before send do not change.
  - The deadline timer does not change on this branch. Item 2 waits for a decision on a C rule.
  - The burst tool is test code. It keeps its tokens on standard input.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- `make lint`: passed. mypy found no issue in 362 source files. Import-linter kept 4 of 4 contracts.
- `make test`: passed. pytest 3834 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- `make e2e-dev`: 46 passed in 3.6 minutes. `make e2e-clean` ran after it, with no other e2e stack on the host. Nothing remains.
- Negative checks:
  - With the old `access.py` and `affected.py`, the drain, membership and inbox stream tests failed.
  - With the old burst tool, the three new tool tests failed.
- `make measure-live` (start 12:39 UTC, load average about 4.7 on 4 CPUs): exit status 0, no problem. R-038 spread burst: Pass.
  - Every burst case reconnected 100 of 100 and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - Both stress cases kept 100 of 100 connections. No phase had a fail-closed moment. Examination p95 106.7 to 205.3 ms.
- `make measure-at130` (run `38027e9b7cbd`): Fail for the scoped rerun. Whole sample p95 1,135.7 ms, n 200, 0 misses. Save time p95 151.6 ms.
  - One move took 1,135.7 ms. Its live frame came 116 ms after the save answer, and the paint 1,020 ms after the frame.
  - The normal p95 was 697.3 ms. This packet changes nothing on the path from a save to its paint. Refer to "Questions for David".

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
- Item 2, the absolute expiry without a database read. Refer to "Questions for David" in the spec. Options:
  - A (recommended): a decision register entry that limits the re-read of SES-01 (implementation) item 7 to the idle deadline. Then a later round adds the code of `hermes/packet-059-absolute-expiry-proposal`.
  - B: keep the re-read and accept the `unavailable` close under a full live connection pool.
  - C: keep the re-read and make the live connection pool larger.
- AT-130 failed by one change in its one run. Options: A (recommended), one more run on a quieter host in a later round. B, record the Fail and measure the client paint time in a new packet.

## Open Risks
- One measurement run is one sample of the machine load. Other jobs ran on the host.
- The AT-130 rerun failed by one normal change of 1,135.7 ms.
- A streamed read makes one more round trip for each 500 rows. A very large result takes longer, but the loop stays responsive and the bound still fires.
- A named cursor uses the fast-start plan setting of PostgreSQL. The plans of the three reads can differ from the plans of `execute()`.
- Item 2 stays open. Under a full live connection pool, a connection at its absolute expiry still closes with `unavailable` after 1 second, as on `main`.

## Follow-ups
- Item 2 (Codex F1 of `e84d109`), after the answer of David.
- The out-of-scope items stay in the Follow-ups of specs 053, 055 and 056.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
