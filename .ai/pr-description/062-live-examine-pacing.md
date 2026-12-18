# perf(live): pace the subscription loops of the examination (packet 062)

## Summary
- David chose this packet on 2026-12-18 (decision PM-157). David reserved packet 061 for the Increment 2 acceptance decisions (DEC-50).
- Pacing of `_Decision.examine()`:
  - Packet 058 measured a gap of 0.32 seconds in `examine()` with 50,000 subscriptions. Five loops over the subscriptions had no await.
  - `examine()` now makes one `Pacer` and passes it to `permitted_many()`. The pair, group, old-scope, result and sort loops each take one step for each subscription.
  - The loops share one counter, so one loop turn holds at most `YIELD_UNITS` (20,000) units of these loops.
  - The snapshot, the results, the batch bind limit and the fail-closed bound do not change.
- `test_guard_between_frames` no longer depends on the host speed:
  - Round 2: the session has 60 seconds left, so no real time window remains.
  - A controlled `Deadlines` keeps the guard of the database. The second wait for the socket moves that guard to the loop clock.
  - The check after the wait stops the batch. The test asserts `GUARD` with exactly one sent frame.
- Round 2 (Codex review of `87eebae`):
  - Finding 1: `examine()` builds the drain input in its paced sort loop. `_frame_rows()` and `_refetches()` take the `Pacer` of `examine()` and step in each loop over the closures or the inboxes.
  - Finding 2: `_readable_old_scopes()` builds the map of the actors and the arguments of `scopes_readable()` with `Pacer` steps.
  - Finding 3: the hand-off test design above. The transaction is idle for microseconds only, far under its 2-second backstop.
  - The generalising check lists every remaining one-pass build in spec 062. Each one takes steps or is a single call with its cost at 50,000 items.
- Round 3 (Codex review of `fe02e4a`). The code of round 2 stays. The tests change:
  - Finding 1: the all-close test uses entries that count each read of their subscription. A separate pass that builds the drain input now fails the test.
  - Finding 2: a role change after the inbox cutoff affects all 40,000 inboxes, so the refetch loop runs at scale. The results of `inboxes_affected()` count each read. A ninth cancel case stops in the refetch loop. Every cancel test cancels in a `finally` block.
  - Finding 3: spec 062 states which work packet 062 covers. It adds two Follow-ups: the case lists of `inboxes_affected()` and the row buffer of `union_rows()`.
  - Finding 4: the hand-off test records the bound of each wait for the socket. With the guard before the send deadline, both waits must use the guard.
  - Spec 062 names, for each `Pacer` step of this packet, the test that fails without it.
- Round 4 (Codex review of `bbe9d94`). The code and the round 3 tests stay:
  - Finding 1: `test_guard_between_frames` asserts no margin on a real clock. The session has 3,600 seconds left, and the test asserts only `0 < left <= 3,600`. `test_live_deadlines.py::test_absolute_deadline` covers the database deadline.
  - Finding 2: each call of `ready` asserts that it runs inside one open `timeout_at()` context, with the database guard as its bound.
  - Finding 3: `test_actor_map_step_yields` covers the step of the actor map in `_readable_old_scopes()`.
  - Finding 4: spec 062 names the production bound of the examination (2 seconds) and the bound of the AC10 and AC11 tests (1 second) separately.
- Round 5 (Codex review of `2ed68bb`). The code and the round 4 tests stay:
  - Finding 1: `test_guard_between_frames` turns the idle backstop off for its own hand-off transaction. A paused host cannot end it now. The other assertions do not change.
  - `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out` and `test_statement_order` cover the production backstop of 2 seconds.
  - Finding 2: the test plan maps the stop at the absolute deadline to `test_live_deadlines.py::test_absolute_deadline`.

## Spec
- Spec: `docs/specs/062-live-examine-pacing.md`
- Test plan: `docs/test-plans/062-live-examine-pacing.md`
- PR draft path: `.ai/pr-description/062-live-examine-pacing.md`
- Requirements covered:
  - AC-27 rule 18 (C / P): no rule change. The fail-closed bound fires on time
  - AC-27 rules 17 to 20 (C): no change
  - DEC-45.8 and SES-01 (implementation) item 7 (C): tested, not changed.

## Acceptance Criteria
- [x] AC1: With 50,000 subscriptions, `_Decision.examine()` yields to the event loop at least every `YIELD_UNITS` units of its paced loops. The test counts the units of each loop turn, with no wall-clock limit. Without the new pacing, the test fails.
- [x] AC2: The examination keeps the one REPEATABLE READ snapshot, the results, the batch bind limit and the fail-closed bound (AC-27 rule 18). The equivalence tests of packet 056 and the AC11 tests of `test_live_set_batches.py` pass unchanged.
- [x] AC3: A cancel of the examination during a new `Pacer` step leaves nothing open. The snapshot ends, and the one pooled connection runs the next query.
- [x] AC4: `permitted_many()` paces its loops with the `Pacer` of the caller. A `Pacer` that is one unit short of its budget yields during the first pair.
- [x] AC5: `test_guard_between_frames` does not depend on the host speed. The guard stops the batch between two frames, after exactly one frame is sent. The test passes 20 separate runs and 10 runs under CPU contention.
- [x] AC6: Spec 058 marks the question on the gap of `examine()` as done in packet 062. This spec records the hand-off test in "Follow-ups closed in packet 062".
- [x] AC7: Round 2. When all 50,000 subscriptions close, `examine()` still yields at least every `YIELD_UNITS` units. The drain input and the drain map come from paced loops. The test counts turns, with no wall-clock limit.
- [x] AC8: Round 2. With 25,000 distinct old scopes of one actor, `_readable_old_scopes()` yields at least every `YIELD_UNITS` units. The results equal `permitted()` for that actor. The scope reads keep their order, their parts of 100 and their bind limit.
- [x] AC9: Round 2. Every remaining one-pass build in `examine()`, `permitted_many()` and their helpers in scope either takes `Pacer` steps or is a single call. "Open risks" names each single call with its cost at 50,000 items.
- [x] AC10: Round 3. Each `Pacer` step that packet 062 adds has a test that fails when that one step is missing. Else this spec says why no test can show it.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The access rules, the snapshot and the results do not change. The pacing makes the fail-closed bound (AC-27 rule 18) fire on time on a slow host.
  - A cancel in a `Pacer` step ends the examination as any other cancel does. No partial result applies.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- Round 5 `make lint`: passed. mypy found no issue in 364 source files. Import-linter kept 4 of 4 contracts.
- Round 5 `make test`: passed. pytest 3880 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- Round 5 `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- Round 5 `make precommit`: passed.
- Round 5 repeats of `test_guard_between_frames` with the backstop off: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 4 `make lint`: passed. mypy found no issue in 364 source files. Import-linter kept 4 of 4 contracts.
- Round 4 `make test`: passed. pytest 3880 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- Round 4 `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- Round 4 `make precommit`: passed.
- Round 4 scratch runs (not committed):
  - Without the step of the actor map, `test_actor_map_step_yields` failed: no turn came during the call.
  - With `ready()` awaited before the timeout in `handoff.py`, `test_guard_between_frames` failed: `ready()` found no open timeout.
- Round 4 repeats of `test_guard_between_frames`: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 3 `make lint`: passed. mypy found no issue in 364 source files. Import-linter kept 4 of 4 contracts.
- Round 3 `make test`: passed. pytest 3879 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- Round 3 `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- Round 3 `make precommit`: passed.
- Round 3 scratch runs (not committed), one for each removed step. Spec 062 has the full table.
  - The unpaced pass for the drain input, back in `examine()`: `test_examine_yields_every_budget_when_all_close` failed with 50,000 subscription reads in one turn.
  - No step in the refetch list: `test_examine_yields_every_budget` failed with 40,000 items in one turn. The refetch-list cancel case failed too.
  - The socket wait bound by the send deadline only: `test_guard_between_frames` failed. The recorded bound was 60 seconds after the guard.
  - Each other step of the packet has a failing test. Round 4 adds the test of the actor map step.
- Round 3, after the change: `test_examine_yields_every_budget` takes 375,000 items in 22 turns. The all-close test takes 300,000 items in 16 turns and 100,000 subscription reads. `test_old_scopes_are_paced` takes 125,000 items in 9 turns. Each turn holds at most 20,000 items and at most 20,000 reads.
- Round 3 repeats of `test_guard_between_frames`: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 2 `make lint`: passed. mypy found no issue in 364 source files. Import-linter kept 4 of 4 contracts.
- Round 2 `make test`: passed. pytest 3878 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- Round 2 `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- Round 2 `make precommit`: passed.
- Round 2 turn counts, on the code of `87eebae` with the round 2 tests (scratch run): all three scale tests failed.
  - `test_examine_yields_every_budget`: 340,000 items in 35 turns, at most 40,000 in one turn.
  - `test_examine_yields_every_budget_when_all_close`: 350,000 items in 212 turns, at most 60,251 in one turn.
  - `test_old_scopes_are_paced`: 125,000 items in 7 turns, at most 35,000 in one turn.
- Round 2, scratch run with only the round 2 steps removed: the same three tests failed. One turn held up to 40,000, 60,000 and 35,000 items.
- Round 2, after the change: 335,000 items in 19 turns, 300,000 in 16 turns and 125,000 in 9 turns. Each turn holds at most 20,000 items.
- Round 2: without the check after the wait in the sender, `test_guard_between_frames` failed with `Result(Outcome.GUARD, 2)`.
- Round 2 repeats of `test_guard_between_frames`: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 2: the tests of packets 056, 058 and 059 for the examination and the watcher passed unchanged (51 passed).
- Round 1 `make lint`, `make test` (pytest 3873, Vitest 956), `make security` and `make precommit` passed.
- Round 1 turn counts: before the change, at most 150,000 items in one turn. After, 250,000 items in 13 turns, at most 20,000 in one turn.
- Round 1 repeats of `test_guard_between_frames` and `test_live_examine_pacing.py`: 20 of 20 runs, and 10 of 10 runs pinned to CPU 0 next to a busy loop.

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
- None.

## Open Risks
- Some single calls cannot be split by a `Pacer`. The costs at 50,000 items on this host are:
  - the sort of the task and board IDs of one actor: about 0.051 seconds
  - the sort of the old scopes, with its key function: about 0.078 seconds.
- `test_guard_between_frames` moves a controlled guard. `test_live_deadlines.py::test_absolute_deadline` covers the loop timer of the real guard.

## Follow-ups
- Packet 062 covers only `_Decision.examine()`, `permitted_many()`, `_readable_old_scopes()`, and the closure and inbox loops of `_frame_rows()` and `_refetches()`.
- Packet 062 does not cover any other work on the examination path. Round 3 adds two sources of event loop delay there:
  - `inboxes_affected()` builds its user set, its list of live cases and the argument of `_starts()` with no yield. Distinct inbox cutoffs can give many cases for one user.
  - `union_rows()` decodes and keeps all rows of one SQL statement at once. One statement of `readable_tasks()` can match more than 20,000 rows.
- Event loop work outside `_Decision.examine()` and `permitted_many()` that still grows with the subscriptions and has no pacing:
  - `AccessWatcher._entries()` and the `by_user` loop of `AccessWatcher._examine()`
  - `AccessWatcher._apply()`, which closes, drains and refetches every result in one loop turn
  - the sort of the IDs of one actor in `readable_tasks()` and `_readable_boards()`, and the sort of the old scopes.
- The `positions` and `payloads` lists of `_refetches()` grow with the access changes, not with the subscriptions.
