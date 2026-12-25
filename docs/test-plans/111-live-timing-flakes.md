# Test Plan: live-timing-flakes

Path: `docs/test-plans/111-live-timing-flakes.md`

## What changed
- `api/src/pm/live/handoff.py`:
  - `hand_off()` returns `Outcome.GUARD` when the access step did not finish and the session deadline was its end. It returns `Outcome.FAILED` when the send budget was its end, as before.
  - `_access_step()` returns `None` for a `QueryCanceled` error of its `statement_timeout`, as for the loop bound.
- `api/tests/test_live_handoff_bound.py`: five new test cases with a controlled session deadline.
- `api/tests/test_live_i2_gap_deadlines.py`: the new test `test_at89_2_access_step_across_the_idle_deadline_ends_the_session`. The flaky test `test_at89_2_idle_deadline_closes_while_event_frames_flow` does not change.
- `api/tests/test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set`:
  - The new helper class `DueWait` records the due time of the timer of the bound, from `TimerHandle.when()`.
  - The ticker records the loop time of each turn. The hand-off records its ticker turn.
  - The wall-clock limit `elapsed < 1.5` is replaced by `hand-off turn <= first late turn + 2`.
  - `BRANCH_BATCH == SPEC_BRANCH_BATCH` (250) pins the part size.
  - The other checks of packets 056 and 058 stay.
- No retry, `skip`, `xfail` or longer timeout is added.

## Acceptance tests (06)
- AT-89 (C, 03-access-control): part. AT-89.2, the close at the idle deadline while event frames flow.
- AT-102 (C / P): not changed. The AC11 test of packet 058 keeps the credit for point 3. Test 1 is mechanism evidence of AC-27 rule 18 (spec 056 AC10).

| AT | Part | Level | Test |
|---|---|---|---|
| AT-89 | AT-89.2: event frames flow, and the server closes at the idle deadline with `session_ended`. No frame leaves after it | API, WebSocket | `test_live_i2_gap_deadlines.py::test_at89_2_idle_deadline_closes_while_event_frames_flow` (not changed) |
| AT-89 | AT-89.2 with every access step in the last second still running at the deadline | API, WebSocket | `test_live_i2_gap_deadlines.py::test_at89_2_access_step_across_the_idle_deadline_ends_the_session` |
| AT-89 | The session deadline ends the access step of a hand-off: `GUARD`, nothing sent, both locks released | API, hand-off | `test_live_handoff_bound.py::test_access_step_past_the_session_deadline_ends_the_session` |
| none | The fail-closed bound ends a large closure set at the first loop turns after its due time (AC-27 rule 18, spec 056 AC10) | API, examination | `test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set` |

## Acceptance criteria coverage
- AC1: `test_access_step_past_the_session_deadline_ends_the_session`, two cases:
  - `loop`: the access query sleeps 10 seconds. The session step reports 0.2 seconds left. The loop bound or `statement_timeout` ends the step.
  - `database`: the access query sets `statement_timeout` to 1 millisecond and sleeps. `QueryCanceled` ends the step at once.
  - Both expect `(Outcome.GUARD, 0, [])`. The helper checks that no lock of the writer stays.
  - The session step locks the real session row and reports a fixed time left. So the test, not the speed of the host, decides which deadline comes first.
- AC2:
  - `test_access_step_past_the_send_budget_still_fails`, `loop` and `database`: 5 seconds left, so the send budget ends first. Both expect `(Outcome.FAILED, 0, [])`.
  - `test_failed_access_step_before_the_session_deadline_still_fails`: `SELECT 1 / 0` with 0.5 seconds left. Expects `(Outcome.FAILED, 0, [])`.
- AC3: `test_at89_2_access_step_across_the_idle_deadline_ends_the_session`. Each access step that starts when the session deadline comes before the end of the send budget waits until 0.1 seconds after the deadline. Then the real query runs. The test asserts `4001 session_ended`, at least 5 event frames, no send at or after the deadline, and a close within 1 second after the deadline.
- AC4: `test_bound_fires_on_time_during_a_large_closure_set`. Mutation results are below.
- AC5: repeat runs below.

## Adversarial cases
- The database bound ends the access step before the loop bound (`database` case of AC1). Before the fix, `QueryCanceled` gave `FAILED`.
- The database bound with the send budget first (`database` case of AC2): still `FAILED`.
- A database error that is not a cancel, before the session deadline (AC2): still `FAILED`.
- Test 1 with five extra loop turns before the hand-off: the new check fails. The old 1.5-second check passes this mutation.
- Test 1 with a part size larger than 250 in `pm.live`: the pin fails.

## Negative checks
- The code before this packet (`git show HEAD:api/src/pm/live/handoff.py`), with the new tests:
  - `test_access_step_past_the_session_deadline_ends_the_session[loop]` and `[database]` failed: `Outcome.FAILED` for `Outcome.GUARD`.
  - `test_at89_2_access_step_across_the_idle_deadline_ends_the_session` failed: `assert (4002, 'unavailable') == (4001, 'session_ended')`.
  - The three AC2 cases passed, as expected.
- Test 1 mutations of `_bounded()` in `access.py`, after its wait, not committed:
  - five `await asyncio.sleep(0)`: `assert 7562 <= (7556 + 2)`
  - `await asyncio.sleep(0.6)`: `assert 21534 <= (11182 + 2)`.

## Test 1 evidence
- An uncommitted probe copied the test with the old check. It recorded the loop time of each ticker turn, each `time.sleep(0.0005)`, each real build and the hand-off.
- Without extra load (host load about 12 from other jobs), 2 runs: overrun past the bound 0.12 and 0.13 seconds. The gap that held the due time was 0.24 to 0.29 seconds.
- 20 runs under 8 busy CPU loops (`python3 -I -c 'while True: pass'`, 6 cores, load 13.8 to 16.9). Each pytest session ran the probe and the new test:
  - The overrun of the probe was 0.022 to 0.528 seconds. The longest loop gap was 0.268 to 0.799 seconds. In 7 of 20 runs it was longer than 0.5 seconds.
  - Each sleep took 0.69 to 1.26 milliseconds on average, and up to 20.0 milliseconds once.
  - The old check failed 1 of 20 (run 9): elapsed 1.528 seconds, longest gap 0.799 seconds, 251 branches built. The CI failure was at 1.55 seconds.
  - The new test passed 20 of 20, also in run 9.
- So the overrun is at most one part. The length of a part depends on the host, and the bound itself fires on time.

## Test 2 evidence
- Probe 1 (not committed) recorded each close request with its call stack, each access step and each timer read. 20 runs under 8 busy CPU loops (load 6.5 to 12.3): 20 of 20 passed.
  - Every close came from `_watch_deadline()` (the timer read) with `session_ended`.
  - The access steps took up to 35 milliseconds. The nearest step started 29 milliseconds before the deadline.
- Probe 2 (not committed) made each access step of the last second wait until 0.1 seconds after the deadline. 5 of 5 failed with `assert (4002, 'unavailable') == (4001, 'session_ended')`, the message of packet 108.
- AC3 commits probe 2 as a test.

## Repeat runs
- `pytest-repeat` is not installed. A shell loop ran 20 separate pytest sessions, each under 8 busy CPU loops.
- Test 1 (`test_bound_fires_on_time_during_a_large_closure_set`): 20 of 20 passed. Load 13.8 to 16.9.
- Test 2, the whole `test_live_i2_gap_deadlines.py` file (the flaky test, the new AC3 test and the three other tests):
  - first batch: 20 of 20 passed, load 6.5 to 17.3. The test 1 mutations of `access.py` were in place for about 2 minutes of this batch.
  - clean batch, after the mutations: 20 of 20 passed, load 13.7 to 18.6.
- The AC1 and AC2 tests: they use a fixed time left, not the host clock. They passed in the full `make test` run (5229 passed).

## Timeouts
- No timeout, delay or limit was raised. Test 1 lost its wall-clock limit. The count of loop turns replaces it.
