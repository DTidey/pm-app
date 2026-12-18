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
- Event loop work outside `_Decision.examine()` and `permitted_many()` that still grows with the subscriptions and has no pacing:
  - `AccessWatcher._entries()` and the `by_user` loop of `AccessWatcher._examine()`
  - `AccessWatcher._apply()`, which closes, drains and refetches every result in one loop turn
  - the sort of the IDs of one actor in `readable_tasks()` and `_readable_boards()`, and the sort of the old scopes.
- The `positions` and `payloads` lists of `_refetches()` grow with the access changes, not with the subscriptions.
