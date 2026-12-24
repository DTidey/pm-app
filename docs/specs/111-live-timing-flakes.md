# Live timing flakes

**Spec file:** `docs/specs/111-live-timing-flakes.md`  
**Spec slug:** live-timing-flakes  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- Two live API tests fail now and then with no code change (David, PM-320 A):
  1. `api/tests/test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set`. It failed in GitHub CI on PR #165 (head `8b15296`, a web-only change) at 1.55 seconds. The limit was the bound plus 0.5 seconds. The job rerun passed.
  2. `api/tests/test_live_i2_gap_deadlines.py::test_at89_2_idle_deadline_closes_while_event_frames_flow`. In two full local `make test` runs of packet 108, it got `(4002, 'unavailable')` instead of `(4001, 'session_ended')`. Alone, it passed 5 of 5.
- Goal: find the cause of each failure with evidence. Remove the race. Keep what each test proves.
- Expected outcome: the result of each test depends on the behaviour of the application, not on the speed of the host.

## Cause
### Test 1: one part of slow builds holds the loop
- The test gives each closure branch a slow build: `time.sleep(0.0005)` blocks the event loop. One part has 250 branches and the branch that closes it.
- The examination yields to the event loop between two parts (packet 056). So the timer of the 1-second bound runs only at the next loop turn. The time past the bound is the rest of the part that runs when the timer is due.
- So the old limit of 0.5 seconds past the bound held only when one part took less than 0.5 seconds. That time depends on the host:
  - Under load, each `time.sleep(0.0005)` took 0.69 to 1.26 milliseconds on average, and up to 20.0 milliseconds once.
  - The real statement build and the compile of the `UNION ALL` add to it.
- Evidence: an uncommitted probe recorded the loop gaps, the sleeps and the builds. Refer to the test plan, "Test 1 evidence".
  - Under 8 busy CPU loops, one part held the loop for more than 0.5 seconds in 7 of 20 runs. The longest gap was 0.80 seconds.
  - The old check failed 1 of 20 runs, at 1.528 seconds. The CI failure was at 1.55 seconds.
- The application behaves as packet 056 requires: the bound fires at the first loop turn after the due time. No defect in the application.

### Test 2: an access step across the idle deadline closes with `unavailable`
- An event frame leaves through one hand-off transaction (`hand_off()` in `api/src/pm/live/handoff.py`). Its access step runs until the earlier of two ends:
  - the send budget (1 second from the session step)
  - the delivery guard, that is the session deadline that the session step read.
- When the step did not finish before that end, `hand_off()` returned `Outcome.FAILED`. The connection then closed with `4002 unavailable`, also when the session deadline was the end.
- At the idle deadline, the deadline timer re-reads the session first and then closes with `session_ended`. That read takes some time. So a hand-off whose access step still ran at the deadline can close the connection first, with `unavailable`.
- Event frames flow every 0.2 seconds in this test. So an access step can run at the deadline. A slow database under a busy full run makes each step longer, so this happens more often.
- The absolute deadline test does not show it. At the absolute deadline, the timer closes the connection with no database read (packet 059).
- This is an application defect. AT-89.2 requires the close at the deadline with `session_ended`. The delivery guard already gives `Outcome.GUARD` (`session_ended`) when the deadline passes in the send phase.
- Evidence:
  - An uncommitted probe recorded each close request with its call stack, and each access step. In 20 runs under 8 busy CPU loops, all closes came from the timer. The access steps took up to 35 milliseconds. The nearest step started 29 milliseconds before the deadline, so no run hit the window.
  - A second probe made each access step in the last second before the deadline run until 0.1 seconds after the deadline. It failed 5 of 5 with the exact message of packet 108: `assert (4002, 'unavailable') == (4001, 'session_ended')`.
- The database bound of the access step (`statement_timeout`, set to the same budget) can also end the step first. Its error then gave `Outcome.FAILED` too. The fix treats it as the end of the same budget.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-89 | C | 03-access-control.md | Fixed: an access step that runs at the idle deadline no longer closes the connection with `unavailable`. The close is `session_ended`. No frame leaves after the deadline |
| AC-27 | C / P | 03-access-control.md | Rule 21: the close at the session deadline. Rule 18: the fail-closed bound of the access check, tested, not changed |
| DEC-45.8 | C | 07-decision-register.md, ARCHITECTURE.md 6.3 | The delivery guard stops delivery at the session deadline. The hand-off now reports the guard also when the deadline ends the access step |
| AT-102 | C / P | 06-delivery-and-acceptance.md | Point 3, not changed: the AC11 test of packet 058 keeps the credit. Test 1 is the AC10 test of packet 056 |

## Scope
In scope:
- `api/src/pm/live/handoff.py`: the outcome of an access step that does not finish within its budget.
- `api/tests/test_live_handoff_bound.py`: new tests of that outcome.
- `api/tests/test_live_i2_gap_deadlines.py`: a new AT-89.2 test with a slow access step at the idle deadline.
- `api/tests/test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set`.

Out of scope / non-goals:
- Any other test, requirement, decision, migration or dependency.
- The specs of other packets. Spec 056 AC10 keeps its text. Refer to "Items for the approver".

## Assumptions
- `asyncio` runs a due timer at the start of a loop turn, after the callbacks that are already queued. The task that the timer wakes runs in the next turn. CPython `BaseEventLoop._run_once()` shows this order.
- The test loop is the default `asyncio` loop. No `uvloop`.
- `psycopg.errors.QueryCanceled` (SQLSTATE `57014`) in the access step comes from its `statement_timeout`. The hand-off sets no other cancel inside the step. A task cancel raises `CancelledError`, not this error.

## Items for the approver
- Spec 056 AC10 says "a 1-second bound ends the examination within 1.5 seconds". On a slow or busy host, one part of slow builds takes longer than 0.5 seconds. Then no correct examination meets 1.5 seconds.
  - Test 1 now proves "on time" in loop turns: the hand-off comes at most two loop turns after the due time of the timer. With at most 251 branches in one turn, the time past the bound is at most one part.
  - We recommend an amendment of spec 056 AC10, as packet 058 did for AC11. Proposed text: "the bound ends the examination within two loop turns of its due time". This packet does not change spec 056.
- The other fail-closed paths can still close a live connection with `unavailable` under a database stall. Examples are the timer read bound and the reconciliation query bound, each 1 second. These are by design (rule R3). The evidence of this packet does not show which path closed the connection in the two runs of packet 108. Their logs did not record it.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `pm.live.handoff.hand_off()`: when the access step ends at the session deadline, the result is `Outcome.GUARD`, not `Outcome.FAILED`.
  - `pm.live.handoff._access_step()`: a `QueryCanceled` error of its `statement_timeout` ends the step as the loop bound does. It returns `None`.
- CLI entry points (if any): none.

### Inputs / outputs
- Inputs: the two deadlines of the hand-off, `send` and `guard`, on the loop clock.
- Outputs:
  - The step does not finish, and `guard <= send`: `Outcome.GUARD`. The connection closes with `4001 session_ended`.
  - The step does not finish, and `send < guard`: `Outcome.FAILED`, as before. The connection closes with `4002 unavailable`.
  - Another database error of the step: `Outcome.FAILED`, as before.
- Error handling: the transaction rolls back in each case. Both locks go. No frame leaves.

### Examples
```python
# The session deadline comes 0.2 s after the session step. The access step stalls.
result = await hand_off(engine, session_id, limits, frames, send, stopping, screen=stalled)
assert result.outcome is Outcome.GUARD  # session_ended, not unavailable
```

## Acceptance criteria
- AC1: The session deadline can come before the end of the send budget. When the access step of a hand-off does not finish before that deadline, the hand-off returns `Outcome.GUARD` with nothing sent. This holds for the loop bound and for the database bound.
- AC2: When the send budget ends first, or the step fails with another database error, the hand-off still returns `Outcome.FAILED` with nothing sent. Both locks go in each case.
- AC3: A test keeps every access step of the last second before the idle deadline running at the deadline. The live connection then closes with `4001 session_ended`, and no frame leaves after the deadline (AT-89.2). The new test fails on the code before this packet.
- AC4: `test_bound_fires_on_time_during_a_large_closure_set` keeps the real 1-second bound and every check of packets 056 and 058. Its wall-clock limit is replaced by a count: the hand-off comes at most two ticker turns after the first ticker turn at or after the due time of the timer. The part size is pinned to the spec value of 250 branches.
- AC5: Each of the two tests of the brief passes at least 20 times in a row under 8 busy CPU loops. The new tests pass in the same runs.

## Security considerations
- Auth/authz impact: the close reason of a live connection at the session deadline changes from `unavailable` to `session_ended` in one race. The connection still closes, and no frame leaves after the deadline. A client that gets `session_ended` signs in again, as at any session end. A client that gets `unavailable` reconnects and is then refused. So the change only gives the client the true reason.
- When the send budget ends first, the close stays `unavailable`. The fail-closed rule R3 does not change.
- Input handling or injection risk: none. The test SQL uses fixed text.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The access step still ends before any frame leaves.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. `psycopg` is already a dependency.
- Security notes for reviewers/testers: `QueryCanceled` maps to the end of the budget only inside the access step.

## Edge cases
- The session deadline and the end of the send budget are equal: the session deadline wins, as in `Deadlines.passed()`.
- The budget has already ended when the step starts (`left_ms <= 0`): the same rule decides the outcome.
- The database bound ends the step before the loop bound: the same rule decides the outcome.
- The bound of test 1 is due while the loop runs a part: the hand-off comes in the next turns, after that part. No branch is built after the hand-off.

## Test guidance
- AC1 -> `api/tests/test_live_handoff_bound.py::test_access_step_past_the_session_deadline_ends_the_session` (`loop` and `database`)
- AC2 -> `api/tests/test_live_handoff_bound.py::test_access_step_past_the_send_budget_still_fails` (`loop` and `database`) and `::test_failed_access_step_before_the_session_deadline_still_fails`
- AC3 -> `api/tests/test_live_i2_gap_deadlines.py::test_at89_2_access_step_across_the_idle_deadline_ends_the_session`
- AC4 -> `api/tests/test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set`
- AC5 -> repeat runs in the test plan

## Decision log
- 2026-12-24: test 2 is fixed in the application, not in the test. The test expects the right close code, and the defect is small and inside `pm.live`.
- 2026-12-24: the outcome comes from the order of the two deadlines, not from the clock after the step. A clock read after the rollback can pass the session deadline after a send-budget failure.
- 2026-12-24: test 1 counts loop turns. A longer wall-clock limit only makes the race less likely. Packet 058 made the same change for AC11.
- 2026-12-24: test 1 reads the due time from the timer handle of `asyncio`. A clock read before `_bounded()` can come before the real due time and give a false failure.
