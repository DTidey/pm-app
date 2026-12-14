# Packet 049, review round 3

## Why AT-05 adds a third person while both assignees are assigned
- In round 2, each actor added a person only after it removed the other assignee. The actor was then the only current assignee.
- A rule for "only the first current assignee adds people" passed. Now each actor adds Admin while both assignees are assigned.

## Why AT-96 compares the whole column
- The round 2 check looked only at the moved card and at the order of the hidden cards. A hidden card that moved ahead of a visible neighbour passed.
- Now the whole column without the moved card must equal the column before, without the moved card.

## Why AT-98 checks the task ID of the search hit
- The exact ID search now returns the task ID too, so a hit of another task with the same label fails.
- Round 3 also required the next task to get the next number. Round 4 removes that check.

## Why the status check waits for the final text
- The status region can exist before it holds the final message. The test now waits until the text is "T-1 moved to Blocked.".

## Why the spec cites packets 043 and 044
- Round 2 said "no packet" for AT-95 bullet 3, the drag part of AT-139 bullet 2 and the AT-98 project-link part. Packets 043 and 044 test all three on `main`.

# Packet 049, review round 4 (final, PM-111 A)

## Why the AT-98 test checks no number of another task
- ARCHITECTURE.md, display numbers: "Sequence gaps (for example after a rolled-back transaction) are allowed."
- So a valid build can give the next task a higher number than plus one. The test keeps the stored number of the moved task and its display ID.

## Why AT-05 checks the stored team
- The test asks for team Data. If the task lands on Platform, the membership of Contributor can hide a lead rule. The test now reads the stored team first.

## Why AT-95 checks the orders right before the first removal
- An order change during the adds then looks like an effect of the first removal. The test now reads both orders after the adds.
# Packet 050, review round 3 (Codex review of de511dd)

## Why a test that asserts something else is a gap
- 06, 03 and 07 decide each expected outcome. A case that follows a test hides a gap. So AT-106.7 keeps the rejection of 03 AT-106, and `test_at106_grant_removal` contradicts it.
- A test that proves only a part stays in the evidence cell as "Gap. Partial:". The acceptance run then sees what exists and what is missing.

## Why four parallel reviews
- Rounds 1 to 3 found the same two classes: evidence that does not match, and parent parts with no case. One systematic pass over all 45 parents closes both classes.
- Each review read the tests of one parent group and walked each C sentence of 06 and 03. The catalogue check then verified every cited name at `dfc61a1`.

## Why the gap count rose to 65
- 38 cited tests did not fully prove their case. 22 of these cases became gaps. Many new parts have no test on main. The catalogue now shows these as gaps, not as evidence.

## Why the checker compares the derived tables
- A deleted coverage row or a wrong packet count passed the round 2 check. The check now compares the coverage, packet and evidence tables with the case rows.

# Packet 050, review round 4 (final, Codex review of a954475)

## Why the purge before render has its own cases
- AC-29 asks the client to clear cached pages and stored query data before it renders. A frame check cannot see data that stays stored but unshown.
- The sign-out test shows that tab two keeps its session storage until its focus. So the sign-out purge cases are gaps with contradicting evidence.

## Why AT-111.8 stays a case
- 03 AT-111 (P) asks for an audit of the downgrade. DEC-41.2 refuses the downgrade. Only a decision can remove the part, so the case waits for Q5.

## Why new findings become open items
- David made round 4 the final round (PM-110 B). The Codex review of the catalogue completeness is best-effort. The Increment 2 acceptance run is the real control. Findings of the same kind after round 4 become catalogue open items.

# Packet 052, lock wait test race

## Why the retirement test failed once in CI
- The move takes the `disclosure_revision` row FOR SHARE only in `protected_write()`. The test started the retirement before the move got there.
- On a slow runner the retirement committed first. The task was still in Done, so no outstanding work stopped it. No lock wait happened.
- A local run with the move delayed by 1 second gave the CI message and a `team.retired` audit line. So the cause is the test order, not the application.

## Why the packet reuses the packet 044 helpers
- `_hold_after_with_pid()` gives the order and the PID of the holder. `_wait_until_blocked_by()` checks the blocked backend with `pg_blocking_pids()`.
- Code that already exists solves both weaknesses, so a new helper or a copy is not necessary.

## Why the other lock-wait tests stay unchanged
- Each one holds its lock synchronously or waits for an event before the second party starts. The holder is idle, so only the second party can wait.
- `_wait_for_any_lock_wait()` stays. Its weakness is an open risk in the spec, not a failure.

# Packet 052, review round 2 (Codex review of 0226e3a)

## Why the hand-off holds ended early
- `hand_off()` sets a 2-second `idle_in_transaction_session_timeout`, and its access step runs under the 1-second send deadline. A test pause hits one of them.
- So a held hand-off released its locks after 1 or 2 seconds. A late sign-out or removal then did not wait, and the test failed or passed for the wrong reason.

## Why the tests raise the deadlines and not the application
- The deadlines are the designed behaviour of spec 025, section d2. The packet must not change `api/src/`.
- `keep_held_hand_off_open()` patches both values for one test only. 30 seconds is longer than every wait of the tests, so a slow poll fails with a clear message first.

## Why the audit has a third question
- An order and a backend check are not enough when application code ends the hold. The deadline question covers the send deadline, the statement, lock and idle timeouts, and the session deadline.
- The spec names the grep that finds the tests, so a reviewer can check that the audit is complete.

## Why test_live_cancel stays unchanged
- The end of its lock wait at the 1.5-second session deadline is the behaviour under test. A later deadline only moves the limit. The spec records it as an open risk.

# Packet 052, review round 3 (Codex review of 24c8215)

## Why the blocked-by wait has a time bound
- Each poll iteration opens a connection and runs a query. On a slow runner 200 iterations take much longer than 10 seconds, and a 30-second hold can end first.
- One `asyncio.timeout(10)` covers the whole poll. The wait moves to `lock_wait_support.py`, because six test modules use it.

## Why the live cancel test changed after all
- Round 2 kept it because the deadline is the behaviour under test. But the test can set the deadline after the lock wait and still prove the same behaviour.
- The deadline timer sleeps until the deadline that it read first. So the test makes it re-read every 0.1 seconds. `test_live_close_first.py` patches the same function.

## Why the scale load test hung
- `with A, B` exits B first. The pool was B, so it joined the load while the holder still held the lock that the load waited for.

## Why the other count-bounded polls stay
- No application deadline ends their holds. Each iteration sleeps 50 milliseconds, so the bound can only make a failure later, never earlier.

## Why the deadline tests with no lock wait stay
- The sweep finds short session deadlines that start before the setup. These tests have no lock wait, so they are outside this packet. The spec lists them as follow-ups.
