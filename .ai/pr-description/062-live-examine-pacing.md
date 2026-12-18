# perf(live): pace the subscription loops of the examination (packet 062)

## Summary
- David chose this packet on 2026-12-18 (decision PM-157). Packet 061 is reserved for the Increment 2 acceptance decisions (DEC-50).
- Pacing of `_Decision.examine()`:
  - Packet 058 measured a gap of 0.32 seconds in `examine()` with 50,000 subscriptions. Five loops over the subscriptions had no await.
  - `examine()` now makes one `Pacer` and passes it to `permitted_many()`. The pair, group, old-scope, result and sort loops each take one step for each subscription.
  - The loops share one counter, so one loop turn holds at most `YIELD_UNITS` (20,000) units of these loops.
  - The snapshot, the results, the batch bind limit and the fail-closed bound do not change.
- `test_guard_between_frames` no longer depends on the host speed:
  - The deadline is set 2 seconds ahead at the session step, after the checkout and the locks.
  - An event holds the second frame until the guard ends its wait. The test asserts exactly one sent frame.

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
- `make lint`: passed. mypy found no issue in 364 source files. Import-linter kept 4 of 4 contracts.
- `make test`: passed. pytest 3873 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- Pacing turn counts (`test_examine_yields_every_budget`, 50,000 subscriptions):
  - before the change: 300,000 items in 3 turns, at most 150,000 in one turn. The test failed.
  - with only the new `pacer.step()` lines removed: at most 150,000 in one turn. The three AC1 and AC4 tests failed.
  - after the change: 250,000 items in 13 turns, at most 20,000 in one turn.
- With the guard removed from the wait bound of the sender, `test_guard_between_frames` failed with `Result(Outcome.FAILED, 0)`.
- `test_guard_between_frames` and `test_live_examine_pacing.py`: 20 of 20 separate runs passed. 10 of 10 runs passed pinned to CPU 0 next to a busy loop.
- The tests of packet 056, 058 and 059 for the examination passed unchanged.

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
- `test_guard_between_frames` still has one real window: 2 seconds from the session step to the first frame. Only a stall of 2 seconds in one query and one loop turn fails it.
- The sort of the task and board IDs of one actor is one call with no loop. With 50,000 distinct IDs for one actor it takes about 0.055 seconds.

## Follow-ups
- Event loop work outside `_Decision.examine()` and `permitted_many()` that still grows with the subscriptions and has no pacing:
  - `AccessWatcher._entries()` and the `by_user` loop of `AccessWatcher._examine()`
  - `AccessWatcher._apply()`, which closes, drains and refetches every result in one loop turn
  - the sort of the IDs of one actor in `readable_tasks()` and `_readable_boards()`.
