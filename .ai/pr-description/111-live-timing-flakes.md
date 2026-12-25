## Summary

- Spec: `docs/specs/111-live-timing-flakes.md`
- Test plan: `docs/test-plans/111-live-timing-flakes.md`
- PR draft: `.ai/pr-description/111-live-timing-flakes.md`
- David, PM-320 A: two live API tests failed now and then with no code change.
- Test 1, `test_bound_fires_on_time_during_a_large_closure_set` (CI, PR #165, 1.55 seconds):
  - The timer of the 1-second bound runs at the next loop turn, after the part of slow builds that runs at the due time. So the time past the bound is up to one part.
  - Under load, one part took up to 0.80 seconds. A probe reproduced the failure at 1.528 seconds in 1 of 20 runs under 8 busy CPU loops.
  - The application is correct. The test now counts loop turns from the due time of the timer to the hand-off.
- Test 2, `test_at89_2_idle_deadline_closes_while_event_frames_flow` (full `make test`, `4002 unavailable`):
  - An application defect. The access step of a hand-off ends at the earlier of the send budget and the session deadline. When it did not finish, the hand-off returned `FAILED`, so the close was `unavailable`, also at the session deadline.
  - A probe that kept each access step running across the idle deadline failed 5 of 5 with the packet 108 message.
  - The hand-off now returns `GUARD` (`session_ended`) when the session deadline ended the step. A `statement_timeout` cancel of the step counts as the same budget end.

## Changes

- `api/src/pm/live/handoff.py`:
  - `hand_off()`: when the access step returns `None`, the result is `Outcome.GUARD` if `deadlines.guard <= deadlines.send`, else `Outcome.FAILED`.
  - `_access_step()`: a `psycopg.errors.QueryCanceled` error returns `None`, as the loop bound does. Other database errors still raise.
- `api/tests/test_live_handoff_bound.py`: the helper `_hand_off_with_left()` locks the real session row and reports a fixed time left. Five new test cases for the outcome of the access step.
- `api/tests/test_live_i2_gap_deadlines.py`: the new test `test_at89_2_access_step_across_the_idle_deadline_ends_the_session`. The flaky test is unchanged.
- `api/tests/test_live_set_batches.py`:
  - the new class `DueWait` records the due time of the bound from `TimerHandle.when()`
  - the AC10 test replaces `elapsed < 1.5` by "the hand-off comes at most two ticker turns after the first ticker turn at or after the due time"
  - `SPEC_BRANCH_BATCH = 250` pins the part size.
- Packet documents: spec, test plan, this draft, `log/111-live-timing-flakes.md` and the changelog fragment.

## Tests

- Test 1, 20 separate pytest sessions under 8 busy CPU loops (load 13.8 to 16.9):
  - the new test passed 20 of 20
  - the old check (an uncommitted probe in the same sessions) failed 1 of 20 at 1.528 seconds. One part held the loop longer than 0.5 seconds in 7 of 20 runs.
- Test 1 mutations of `_bounded()`: five extra loop turns and a 0.6-second sleep before the hand-off. Both fail the new check. The old check passes the first one.
- Test 2:
  - before the fix, the new AT-89.2 test and the two `session deadline` cases failed on the old `handoff.py`
  - the whole `test_live_i2_gap_deadlines.py`, 20 separate pytest sessions under 8 busy CPU loops: 20 of 20 passed (load 6.5 to 17.3). A clean second batch, after the test 1 mutations: 20 of 20 passed (load 13.7 to 18.6).
- AT-89 (C) stays covered. The test plan maps each test.

## Acceptance criteria

- [x] AC1: The session deadline can come before the end of the send budget. When the access step of a hand-off does not finish before that deadline, the hand-off returns `Outcome.GUARD` with nothing sent. This holds for the loop bound and for the database bound.
- [x] AC2: When the send budget ends first, or the step fails with another database error, the hand-off still returns `Outcome.FAILED` with nothing sent. Both locks go in each case.
- [x] AC3: A test keeps every access step of the last second before the idle deadline running at the deadline. The live connection then closes with `4001 session_ended`, and no frame leaves after the deadline (AT-89.2). The new test fails on the code before this packet.
- [x] AC4: `test_bound_fires_on_time_during_a_large_closure_set` keeps the real 1-second bound and every check of packets 056 and 058. Its wall-clock limit is replaced by a count: the hand-off comes at most two ticker turns after the first ticker turn at or after the due time of the timer. The part size is pinned to the spec value of 250 branches.
- [x] AC5: Each of the two tests of the brief passes at least 20 times in a row under 8 busy CPU loops. The new tests pass in the same runs.

## Security review

- One application change: the close reason in one race at the session deadline. The connection still closes at the deadline, and no frame leaves after it. The client gets `session_ended`, the true reason, not `unavailable`.
- When the send budget ends first, the close stays `unavailable`. The fail-closed rule R3 does not change.
- `QueryCanceled` maps to the end of the budget only inside the access step.
- No route, migration, setting or dependency changes. The test SQL is fixed text.

## Items for the approver

- Spec 056 AC10 says "a 1-second bound ends the examination within 1.5 seconds". On a slow or busy host, one part takes more than 0.5 seconds, so no correct examination meets it. We recommend an amendment, as packet 058 did for AC11: "the bound ends the examination within two loop turns of its due time". This packet does not change spec 056.
- Other fail-closed paths (the timer read and the reconciliation query, each with a 1-second bound) still close with `unavailable` under a database stall, by design. The logs of the two packet 108 runs do not show which path closed the connection there. The defect fixed here is the one path that a probe reproduced with the exact message.

## Not in this PR (Follow-ups)

- The amendment of spec 056 AC10, if the approver agrees.
- A log line for each fail-closed close in `pm.live`. With one, a full-run failure shows its path. This packet adds none, to stay in scope.

## Checks

- `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- `make test`: passed. pytest 5229 passed in 1,463 seconds. Vitest 1499 passed in 72 files. The web build and the no-eval check passed
- `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- `make changelog-check`: passed (45 fragments)
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 141 of 141 in 13.7 minutes. The cleanup left no container, network, volume, image tag or folder
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
