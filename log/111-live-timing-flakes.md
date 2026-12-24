# Packet 111: live timing flakes

## 2026-12-24: test 2, why the fix is in the application

- The close code `4002 unavailable` has seven sources in `pm.live`. An uncommitted probe wrapped `LiveConnection.request_close()` and recorded the call stack of each close request. It also recorded each access step of the hand-off and each timer read.
- 20 probe runs under 8 busy CPU loops (`python3 -I -c 'while True: pass'`, load 6.5 to 12.3 on 6 cores): 20 of 20 passed. Every close came from `_watch_deadline()` with `session_ended`. The access steps took up to 35 milliseconds. The nearest step started 29 milliseconds before the deadline.
- So the race window is the time of one access step at the deadline. Event frames come every 0.2 seconds, so the chance in one run is about the step time divided by 0.2 seconds. A slow database in a busy full run makes the step longer.
- The `_access_step()` bound is `min(send, guard)`. When it ends, `hand_off()` returned `Outcome.FAILED` for both ends. The send phase already returns `Outcome.GUARD` when the guard passes (`Deadlines.passed()`, and the `TimeoutError` path of `_Sender.run()`). So the access step was the one place that reported a session end as a failure.
- A second probe forced the window: each step in the last second before the deadline waited until 0.1 seconds after it. 5 of 5 runs failed with the packet 108 message, `(4002, 'unavailable')`.
- Options:
  - Change the test, for example a larger gap between the changes. That hides an application defect. Rejected.
  - Return `Outcome.GUARD` when the guard was the end of the step. Chosen. Three lines, inside `pm.live`.
- The outcome uses `deadlines.guard <= deadlines.send`, not a clock read. After a send-budget failure and the rollback, a clock read can already be past the guard, and it then hides the failure.
- The database bound: `statement_timeout` is the same budget, set in milliseconds before the step. Its `QueryCanceled` error used to go to the outer `except SQLAlchemyError` and give `Outcome.FAILED`. The loop bound usually fires first, because the database clock of the statement starts later. When the loop is busy, the error can come first. So `_access_step()` maps `QueryCanceled` to `None`, the same result as the loop bound. Other database errors still raise and give `Outcome.FAILED`.
- Spec 028 says "When the budget ends first, ... the connection closes with `unavailable`". That is the send budget, and it does not change.

## 2026-12-24: test 1, why the check counts loop turns

- An uncommitted probe copied the test. It recorded the loop time of each ticker turn, the length of each `time.sleep(0.0005)`, each real build and the hand-off time.
- Two runs at load 12: the gap that held the due time was 0.24 to 0.29 seconds. Each sleep took 0.7 to 0.8 milliseconds on average. The overrun past the bound was 0.12 to 0.13 seconds.
- 20 runs under 8 busy CPU loops (load about 15 to 17): refer to the test plan. The old check failed once, at 1.528 seconds, with a gap of 0.80 seconds. The CI failure was at 1.55 seconds.
- So the old limit tested the speed of the host. The application did what packet 056 requires.
- Options:
  - A longer limit, for example 2 seconds. It only makes the race less likely. The CI host already reached 0.55 seconds.
  - Fewer or shorter slow builds. That changes the test of spec 056 AC10 ("a slow statement build") and still depends on the host.
  - Count loop turns from the due time of the timer to the hand-off. Chosen. It is the same kind of change as packet 058 made for AC11.
- The due time comes from `TimerHandle.when()` of the timer that `asyncio.wait()` makes. The wrapper of `wait()` replaces `loop.call_later` for one call only. A clock read before `_bounded()` can come before the real due time. Then a ticker turn between the two clock values counts as late, and the check can fail for no reason.
- Why two turns: in CPython `_run_once()`, a due timer moves to the ready queue after the I/O poll and runs after the callbacks already queued. Its callback wakes `_bounded()`, which runs in the next turn. A ticker turn can also start after the poll of its own turn and still see a time past the due time. Then the timer runs one turn later.
- The part size is pinned: `BRANCH_BATCH == SPEC_BRANCH_BATCH` (250). Without the pin, a larger part in `pm.live` holds the loop longer and still passes the count. The old wall-clock limit caught that on a fast host.
- Mutations, not committed. Each one changed `_bounded()` after its wait:
  - five `asyncio.sleep(0)` before the hand-off: the new check failed (`7562 <= 7556 + 2`). The old 1.5-second check passes this mutation.
  - `asyncio.sleep(0.6)` before the hand-off: the new check failed (`21534 <= 11182 + 2`).
- Spec 056 AC10 keeps "within 1.5 seconds". This packet must not change another spec. The spec of this packet asks the approver for an amendment.

## 2026-12-24: repeat runs and load

- `pytest-repeat` is not installed, so a shell loop ran separate pytest sessions. Each session starts its own PostgreSQL 17 container.
- The test 2 batch after the fix ran the whole `test_live_i2_gap_deadlines.py`. Two uncommitted mutations of `access.py` (test 1) were in place for about 2 minutes during that batch. A clean batch ran again after them. Refer to the test plan.
