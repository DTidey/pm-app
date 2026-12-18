# Pacing of the examination loops and the hand-off guard test

**Spec file:** `docs/specs/062-live-examine-pacing.md`  
**Spec slug:** live-examine-pacing  
**Status:** Done (round 5)  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-18

## Problem statement
- David chose this packet on 2026-12-18 (decision PM-157). David reserved packet 061 for the Increment 2 acceptance decisions (DEC-50).
- Packet 058 found an event loop gap of 0.32 seconds with 50,000 subscriptions on pvectaidev. Refer to spec 058, "Cause" and "Questions for David".
  - The gap is in `_Decision.examine()` (`api/src/pm/live/access.py`).
  - The synchronous work of `examine()` has no pacing. These loops run over every subscription with no await:
    - the `checked` comprehension and the `topic_check()` call for each subscription
    - the grouping loop of `permitted_many()`, the old-scope comprehension of `_readable_old_scopes()` and the result comprehension of `permitted_many()`
    - the `closing` and `inboxes` comprehensions.
  - A slower runner can stretch this gap and make the bounds fire late. The fail-closed bound (AC-27 rule 18) then fires late too.
  - Round 4: in production, the watcher gives the examination at most 2 seconds (`EXAMINE_BOUND_SECONDS`) and the revision read 1 second (`READ_BOUND_SECONDS`). The deadline of the fail-closed bound can make each bound shorter.
  - The AC10 and AC11 tests of `test_live_set_batches.py` call `_bounded()` with 1 second (`BOUND_SECONDS`).
- `api/tests/test_live_handoff.py::test_guard_between_frames` failed once in a full local `make test` on a loaded host, with `sent=0`.
  - The test set the absolute deadline to 0.5 seconds before `hand_off()` started.
  - The connection checkout, the backstop and the revision lock ran inside that window. On a slow host they used up the window before the first frame.
- Goal: every loop of `examine()` whose cost grows with the subscriptions yields to the event loop at least every `YIELD_UNITS` units. The hand-off test does not depend on the host speed.
- Round 2 (Codex review of `87eebae`):
  - Finding 1: `examine()` built the drain input of `_frame_rows()` in one more unpaced pass over the closing subscriptions.
  - Finding 2: `_readable_old_scopes()` built every argument of `scopes_readable()` in one unpaced pass.
  - Finding 3: the hand-off test still had a real window of 2 seconds before the first frame. Its guard also ended within milliseconds of the 2-second idle backstop of the hand-off transaction.

- Round 3 (Codex review of `fe02e4a`). The code of round 2 stays. These findings are about the tests:
  - Finding 1: the counts of AC7 start after `examine()` builds the drain input. An unpaced pass that builds it does not show.
  - Finding 2: no fixture has an access change after the inbox cutoff. So the refetch loop of `_refetches()` never runs in a test.
  - Finding 3: two more sources of event loop delay on the examination path have no Follow-up.
  - Finding 4: the second wait for the socket returns at once. A wait that ignores the guard deadline still passes the hand-off test.

- Round 4 (Codex review of `bbe9d94`). The code and the round 3 tests stay:
  - Finding 1 (blocker): the hand-off test asserts more than 50 seconds left in the session. A setup of 10 seconds fails it, also when the guard works.
  - Finding 2: the test also passes when the sender awaits `ready()` outside the timeout of the guard.
  - Finding 3: a test can show the step of the actor map in `_readable_old_scopes()`.
  - Finding 4: the spec called 1 second the bound of the examination. Production gives it 2 seconds.
- Round 5 (Codex review of `2ed68bb`). The code and the tests of round 4 stay:
  - Finding 1 (blocker): the hand-off test runs under the production backstop of 2 seconds. A host that pauses the test for 2 seconds ends the transaction, also when the guard works.
  - Finding 2: the test plan credits `test_guard_between_frames` with the stop at the absolute deadline. `test_live_deadlines.py::test_absolute_deadline` shows that stop.
  - Decision PM-161 A: host-speed independence of `test_guard_between_frames` is best-effort beyond the clock margins and the idle backstop.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | No change of the rule. The bound of the examination fires on time, because the examination yields to the event loop. The 5-second value stays P |
| AC-27 rules 17 to 20 | C | 03-access-control.md, section 2.5 | No change. One snapshot and the same results |
| DEC-45.8 | C | 07-decision-register.md, ARCHITECTURE.md 6.3 | Tested, not changed: the delivery guard stops the frames of a hand-off at the session deadline |
| SES-01 (implementation) item 7 | C | ARCHITECTURE.md, section 4.3 | Tested, not changed: the delivery guard uses the deadline that the database measures in the session step |

Requirement text that this packet applies (quoted):
- AC-27 rule 18: "If the server cannot confirm current access within the deadline, it must close the connection."

This packet changes no requirement, no ADR and no DEC.

## Scope
In scope:
- `api/src/pm/live/access.py`: `_Decision.examine()` paces its loops with one `Pacer`. It passes the same `Pacer` to `permitted_many()`, `_frame_rows()` and `_refetches()` (round 2).
- `api/src/pm/live/set_checks.py`: `permitted_many()` and `_readable_old_scopes()` pace their loops with the `Pacer` of the caller. A caller without a `Pacer` gets a new one.
- `api/tests/test_live_examine_pacing.py` (new): the pacing tests.
- `api/tests/test_live_handoff.py::test_guard_between_frames`: a controlled `Deadlines` moves the guard when the second wait for the socket begins (round 2).
- Spec 058: the "Questions for David" line on the gap of `examine()`, marked as done in packet 062.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- Other event loop stalls outside `_Decision.examine()` and `permitted_many()`. Refer to "Follow-ups".
- A new pacing mechanism, or a new value of `YIELD_UNITS`.
- The AC11 tests of `api/tests/test_live_set_batches.py`. They do not change.
- `docs/requirements/`, the ADRs, the DECs, other specs than 056, 058, 059 and 062, migrations, dependencies, `.github/`, `api/src/pm/operator/` and `api/tests/measure/`.
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- One API process serves every live connection (DEC-28.6). It holds at most 1,000 connections with 50 subscriptions each (ARCHITECTURE.md 6.8). So one examination checks at most 50,000 subscriptions.
- `Pacer` and `YIELD_UNITS` (20,000 units) of packet 056 stay the pacing mechanism. One unit is one small step, for example one subscription of one loop.

## Proposed behavior / API
### Public interface
- `_Decision.examine()` makes one `Pacer`. Each loop below takes one `Pacer` step for each subscription:
  - the loop that pairs each subscription with the actor of its user and its `topic_check()`
  - the loop that sorts each result into a closure or an inbox. Round 2: this loop also builds the drain input of `_frame_rows()`.
- `permitted_many(connection, pairs, pacer=None)`: a new optional argument. Each loop below takes one step of that `Pacer` for each item:
  - the loop that groups the task and board IDs of each actor
  - the loops of `_readable_old_scopes()`: the old scopes of each pair, the map of the actors, the arguments of `scopes_readable()` (round 2) and the scope results
  - the loop that builds the result of each pair.
- Round 2: `_frame_rows(subscriptions, pacer=None)` and `_refetches(inboxes, result, pacer=None)` take the `Pacer` of `examine()`. Each loop below takes one step for each item:
  - `_frame_rows()`: the drain map and the list of the subscriptions with frame events, in one loop. The drain rows and their sort keep their steps.
  - `_refetches()`: the lowest examined position, the first change of each inbox and the refetch list.
- The examination shares one `Pacer` across these loops. So the units of two loops in a row count together, and one loop turn holds at most `YIELD_UNITS` units of these loops.
- A direct caller of `_frame_rows()` or `_refetches()` without a `Pacer` gets a new one, as before. `readable_tasks()` and `_readable_boards()` keep their own `Pacer`, as in packets 056 and 059.

### Inputs / outputs
- No change. `permitted_many()` gives the same list of results, in the same order. The examination gives the same closures, refetches, drains and inbox positions.
- Error handling: no change. A cancel during a `Pacer` step raises `CancelledError` in the examination task. These loops hold no cursor and no other resource. `actors_snapshot()` then ends the snapshot, as before.

### The hand-off guard test (round 2)
- The session has 60 seconds left. The real session step measures this time with the database. Round 4: 3,600 seconds.
- The test replaces `Deadlines` of the hand-off module with a class that keeps the guard of the database and lets the test move it.
- `ready` gives the first frame at once. When the second wait for the socket begins, it moves the guard to the loop clock and returns.
- The sender checks both deadlines after the wait. It finds the guard passed and stops the batch with one frame sent.
- No real time window remains. The transaction is idle for microseconds only.
- Round 5: the test sets `SET_BACKSTOP` of the hand-off module to `SET LOCAL idle_in_transaction_session_timeout = 0`. So a paused host cannot end the transaction. The other assertions do not change.
- The production backstop of 2 seconds stays covered by `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out` and `test_live_handoff.py::test_statement_order`.
- The send deadline stays 10 seconds, so the guard ends the batch, not the send deadline. Round 4: 7,200 seconds, after the guard.
- Round 2 asserted a database time left between 50 and 60 seconds. Round 4 removes this margin, because a slow setup failed it. The test asserts only `0 < left <= 3,600`.
- `test_live_deadlines.py::test_absolute_deadline` (AT-89) covers the guard from the database time: no send comes after the absolute deadline.
- Round 4: the stand-in for `asyncio` also keeps the deadline of each open `timeout_at()` context. Each call of `ready` asserts that it runs inside exactly one open timeout, with the database guard as its bound.
- Round 4: no assertion of the test compares a real clock with a margin.

### The tests of round 3
- The all-close test gives `examine()` entries that count each read of their subscription (`entry[1]`). A separate pass that builds the drain input then shows in the turn counts.
- The scale test and the cancel tests get a role change of the contributor after the inbox cutoff. Before the change, the contributor had no profile. Now the inbox reads a notification of an Intranet refresh task. So every one of the 40,000 inboxes refetches.
- The results of `inboxes_affected()` count each index read. The refetch loop reads one result for each pending inbox.
- A ninth cancel case stops in the refetch loop. Every cancel test cancels and awaits the examination in a `finally` block.
- The hand-off test sets the send deadline to 120 seconds, after the guard of 60 seconds. Round 4 uses 7,200 and 3,600 seconds. It records the deadline of each `asyncio.timeout_at()` in the hand-off. Both waits for the socket must use the guard of the database.

### Examples
```text
50,000 subscriptions, one examination (test count of the paced loop items in each loop turn)
before: 1 loop turn holds up to 150,000 items
after:  each loop turn holds at most 20,000 items of these loops
hand-off test: before, sent 0 to 2 frames, depending on the host. After, sent exactly 1 frame
```

## Acceptance criteria
- AC1: With 50,000 subscriptions, `_Decision.examine()` yields to the event loop at least every `YIELD_UNITS` units of its paced loops. The test counts the units of each loop turn, with no wall-clock limit. Without the new pacing, the test fails.
- AC2: The examination keeps the one REPEATABLE READ snapshot, the results, the batch bind limit and the fail-closed bound (AC-27 rule 18). The equivalence tests of packet 056 and the AC11 tests of `test_live_set_batches.py` pass unchanged.
- AC3: A cancel of the examination during a new `Pacer` step leaves nothing open. The snapshot ends, and the one pooled connection runs the next query.
- AC4: `permitted_many()` paces its loops with the `Pacer` of the caller. A `Pacer` that is one unit short of its budget yields during the first pair.
- AC5: `test_guard_between_frames` does not depend on the host speed. The guard stops the batch between two frames, after exactly one frame is sent. The test passes 20 separate runs and 10 runs under CPU contention.
- AC6: Spec 058 marks the question on the gap of `examine()` as done in packet 062. This spec records the hand-off test in "Follow-ups closed in packet 062".
- AC7: Round 2. When all 50,000 subscriptions close, `examine()` still yields at least every `YIELD_UNITS` units. The drain input and the drain map come from paced loops. The test counts turns, with no wall-clock limit.
- AC8: Round 2. With 25,000 distinct old scopes of one actor, `_readable_old_scopes()` yields at least every `YIELD_UNITS` units. The results equal `permitted()` for that actor. The scope reads keep their order, their parts of 100 and their bind limit.
- AC9: Round 2. Every remaining one-pass build in `examine()`, `permitted_many()` and their helpers in scope either takes `Pacer` steps or is a single call. "Open risks" names each single call with its cost at 50,000 items.
- AC10: Round 3. Each `Pacer` step that packet 062 adds has a test that fails when that one step is missing. Else this spec says why no test can show it.

## Security considerations
- Auth/authz impact: none. The access rules, the snapshot and the results do not change. The pacing makes the fail-closed bound fire on time on a slow host (AC-27 rule 18).
- The check before send (AC-27 rule 5) stays the primary control.
- A cancel in a `Pacer` step ends the examination as any other cancel does. The snapshot rolls back. No partial result applies, because the result applies only after the examination ends.
- Input handling or injection risk: none. No new SQL.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. No new frame and no new field.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency and no migration.
- Security notes for reviewers/testers: the delivery guard test now covers the check after the wait for the socket. That check stops a frame when the guard passes during the wait.

## Edge cases
- No subscription: the loops take no step, and `examine()` returns as before.
- A user of an entry is missing or suspended in the snapshot: the loop skips the user, as before. It takes no step for the entries of that user.
- A pair with no actor, a disabled actor or no check: the grouping loop takes its step before it skips the pair.
- An examination with fewer than 20,000 units: no new yield.
- All subscriptions close: the drain input has 50,000 items, and it comes from the paced sort loop (AC7).
- An inbox list of one item: the loop of the lowest position takes one step.
- An access change affects every inbox: the refetch list has 40,000 items, and it comes from a paced loop (round 3).

## Test guidance
- AC1 -> `api/tests/test_live_examine_pacing.py::test_examine_yields_every_budget`
- AC2 -> `test_examine_yields_every_budget` (the results), `api/tests/test_live_set_examination.py`, `api/tests/test_live_set_checks.py`, `api/tests/test_live_set_batches.py`, `api/tests/test_live_set_stream.py` (unchanged)
- AC3 -> `api/tests/test_live_examine_pacing.py::test_cancel_in_a_new_pacer_step_leaves_nothing_open`
- AC4 -> `api/tests/test_live_examine_pacing.py`: `test_permitted_many_uses_the_caller_pacer`, `test_skipped_pairs_are_paced`
- AC5 -> `api/tests/test_live_handoff.py::test_guard_between_frames`, 20 runs and 10 runs under contention. The database deadline: `api/tests/test_live_deadlines.py::test_absolute_deadline`
- AC6 -> review of spec 058 and of this spec
- AC7 -> `api/tests/test_live_examine_pacing.py::test_examine_yields_every_budget_when_all_close`
- AC8 -> `api/tests/test_live_examine_pacing.py::test_old_scopes_are_paced`
- AC9 -> review of "The generalising check (round 2)" below
- AC10 -> "Tests of each Pacer step (round 3)" below, from scratch runs that are not committed. Round 4: `api/tests/test_live_examine_pacing.py::test_actor_map_step_yields`

## The generalising check (round 2)
Each one-pass build in `examine()`, `permitted_many()`, `_readable_old_scopes()`, `_frame_rows()` and `_refetches()`:

| Build | Grows with | Disposition |
|---|---|---|
| Pairs of each subscription, sort into closures and inboxes (`examine()`) | subscriptions | paced (round 1) |
| Drain input of `_frame_rows()` (`examine()`) | closures | paced in the sort loop (round 2, finding 1) |
| Grouping loop and result loop (`permitted_many()`) | subscriptions | paced (round 1) |
| Old scopes of each pair, scope results (`_readable_old_scopes()`) | subscriptions | paced (round 1) |
| Map of the actors, arguments of `scopes_readable()` (`_readable_old_scopes()`) | actors, old scopes | paced (round 2, finding 2) |
| Drain map and list of subscriptions with frame events (`_frame_rows()`) | closures | paced (round 2) |
| Lowest examined position, refetch list (`_refetches()`) | inboxes | paced (round 2) |
| `sorted()` of the old scopes (`_readable_old_scopes()`) | old scopes | single call: 0.078 s at 50,000. Refer to "Open risks" |
| `sorted(ids)` of one actor (`readable_tasks()`, `_readable_boards()`) | task and board IDs | single call: 0.051 s at 50,000. Refer to "Open risks" |
| `result.closures.extend()` and `result.drains.update()` (`examine()`) | closures | single calls: 0.0002 s and 0.001 s at 50,000 |
| `_batches()` slices of the IDs of one actor | task and board IDs | single comprehension of 100 slices: 0.0004 s at 50,000 IDs |
| Branch and condition generators | subscriptions | `batched()` yields before each part of 250 branches or 100 conditions |
| `found` maps of `readable_tasks()` and `_readable_boards()` | actors | one item for each actor, at most 1,000 connections |
| `positions` and `payloads` of `_refetches()` | access changes | not subscriptions. Refer to "Follow-ups" |

## Tests of each Pacer step (round 3)
Each scratch run removes one `Pacer` step that packet 062 adds, runs the tests and restores the file. The branch has none of these edits. "Most items" is the largest count of one loop turn. The limit is 20,000.

| Step | Test that fails | Scratch result |
|---|---|---|
| `examine()`, pair loop | `test_examine_yields_every_budget`, `test_examine_yields_every_budget_when_all_close`, 8 of 9 cancel cases | most items 70,000 in both scale tests |
| `examine()`, sort loop | both scale tests, 4 cancel cases | most items 55,002 and 70,000 |
| `examine()`, drain input in the sort loop (finding 1) | `test_examine_yields_every_budget_when_all_close` | with the unpaced pass back, most subscription reads 50,000 |
| `permitted_many()`, grouping loop | both scale tests, 7 cancel cases, `test_skipped_pairs_are_paced`, `test_old_scopes_are_paced` | most items 60,000 in the scale tests, 80,000 and 25,000 in the other two |
| `permitted_many()`, result loop | both scale tests, 5 cancel cases, `test_skipped_pairs_are_paced`, `test_old_scopes_are_paced` | most items 69,998 and 69,999 in the scale tests, 60,000 and 25,001 in the other two |
| `_readable_old_scopes()`, old scope of each pair | both scale tests, 6 cancel cases, `test_skipped_pairs_are_paced`, `test_old_scopes_are_paced` | most items 69,998 and 69,999 in the scale tests, 80,000 and 39,999 in the other two |
| `_readable_old_scopes()`, map of the actors | round 4: `test_actor_map_step_yields` | no turn comes during the call |
| `_readable_old_scopes()`, arguments of `scopes_readable()` | `test_old_scopes_are_paced` | most items 35,000 |
| `_readable_old_scopes()`, scope results | `test_old_scopes_are_paced` | most items 29,999 |
| `_frame_rows()`, drain map | `test_examine_yields_every_budget_when_all_close` | most items 60,001 |
| `_refetches()`, lowest examined position | `test_examine_yields_every_budget`, 2 cancel cases | most items 40,000 |
| `_refetches()`, refetch list (finding 2) | `test_examine_yields_every_budget`, the refetch-list cancel case | most items 40,000. The cancel case finds no step to stop in, and its wait ends after 60 seconds |
| Sender of the hand-off, the wait bound (finding 4) | `test_guard_between_frames` | with only the send deadline as the bound, the recorded bound is the send deadline, 60 seconds after the guard |
| Sender of the hand-off, `ready()` inside the timeout (round 4) | `test_guard_between_frames` | with `ready()` awaited before the timeout, `ready()` finds no open timeout |

Note on the map of the actors (round 4): the map has one item for each actor, so an item count cannot show its step. `test_actor_map_step_yields` starts the `Pacer` two units short of its budget. One pair with no old scope takes one unit, so only the step of the actor map can yield.

## Results (2026-12-18)
- Round 1. `test_examine_yields_every_budget` counted the loop items of each loop turn:
  - before the change: 300,000 items in 3 turns, at most 150,000 in one turn. The test failed.
  - with only the new `pacer.step()` lines removed: 250,000 items in 2 turns, at most 150,000 in one turn. The test failed.
  - after the change: 250,000 items in 13 turns, at most 20,000 in one turn.
- Round 1. The new tests and `test_guard_between_frames` passed 20 separate runs. They passed 10 more runs pinned to CPU 0 next to a busy loop on CPU 0.
- Round 2. The tests now count the drain input and the inboxes too. On the code of `87eebae`, all three scale tests failed:
  - `test_examine_yields_every_budget`: 340,000 items in 35 turns, at most 40,000 in one turn.
  - `test_examine_yields_every_budget_when_all_close`: 350,000 items in 212 turns, at most 60,251 in one turn.
  - `test_old_scopes_are_paced`: 125,000 items in 7 turns, at most 35,000 in one turn.
- Round 2. With only the round 2 steps removed, the same three tests failed with at most 40,000, 60,000 and 35,000 items in one turn.
- Round 2. After the change: 335,000 items in 19 turns, 300,000 in 16 turns and 125,000 in 9 turns. Each turn holds at most 20,000 items.
- Round 2. Without the check after the wait in the sender, `test_guard_between_frames` failed with `Result(Outcome.GUARD, 2)`: the second frame went out.
- Round 2. `test_guard_between_frames` repeats: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 3. Refer to "Tests of each Pacer step (round 3)" for the scratch runs. With the round 3 tests, after the change: `test_examine_yields_every_budget` takes 375,000 items in 22 turns. The all-close test takes 300,000 items in 16 turns and 100,000 subscription reads. `test_old_scopes_are_paced` takes 125,000 items in 9 turns. Each turn holds at most 20,000 items and at most 20,000 reads.
- Round 3. `test_guard_between_frames` repeats: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 4. Scratch run without the step of the actor map: `test_actor_map_step_yields` fails, because no turn comes during the call.
- Round 4. Scratch run with `ready()` awaited before the timeout in `handoff.py`: `test_guard_between_frames` fails. `ready()` finds no open timeout.
- Round 4. `test_guard_between_frames` repeats: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 5. `test_guard_between_frames` with the backstop off, repeats: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.

## Follow-ups closed in packet 062
- The gap of `_Decision.examine()` from spec 058 ("Questions for David"): done in packet 062.
- The AC7 timing survey of spec 058 gets one more changed row:

| Test | Check | Fixed timers | Slack | Change |
|---|---|---|---|---|
| `test_live_handoff.py::test_guard_between_frames` | `0 < sent < 10` with an absolute deadline 0.5 s after the test setup | 0.2 s sleep in each send | 0.5 s less the setup and the session step | round 2: no time window. The session has 60 s left. The second wait for the socket moves a controlled guard to the loop clock. The test asserts exactly one sent frame |

## Questions for David
- None.

## Open risks
- Some single calls in the examination cannot be split by a `Pacer`. The costs at 50,000 items on this host are:
  - the sort of the task and board IDs of one actor in `readable_tasks()` and `_readable_boards()`: about 0.051 seconds
  - the sort of the old scopes in `_readable_old_scopes()`, with its key function: about 0.078 seconds.
- The hand-off test moves a controlled guard. It does not show the loop timer of the real guard. `test_live_deadlines.py::test_absolute_deadline` covers the real deadline.

## Follow-ups
- Packet 062 covers only these loops:
  - `_Decision.examine()`
  - `permitted_many()` and `_readable_old_scopes()`
  - the closure and inbox loops of `_frame_rows()` and `_refetches()`.
- Packet 062 does not cover any other work on the examination path. Round 3 adds two sources of event loop delay there:
  - `inboxes_affected()` builds its user set, its list of live cases and the argument of `_starts()` with no yield. Distinct inbox cutoffs can give many cases for one user.
  - `union_rows()` decodes and keeps all rows of one SQL statement at once. One statement of `readable_tasks()` can match more than 20,000 rows.
- Event loop work outside `_Decision.examine()` and `permitted_many()` that still grows with the subscriptions and has no pacing:
  - `AccessWatcher._entries()` and the `by_user` loop of `AccessWatcher._examine()`
  - `AccessWatcher._apply()`, which closes, drains and refetches every result in one loop turn
  - the sort of the IDs of one actor in `readable_tasks()` and `_readable_boards()`, and the sort of the old scopes.
- The `positions` and `payloads` lists of `_refetches()` grow with the access changes after the lowest inbox position, not with the subscriptions.

## Decision log
- 2026-12-18: one shared `Pacer` for the loops of `examine()` and `permitted_many()`. Reason: with one `Pacer` for each loop, the units of short loops in a row add up in one loop turn. One shared counter gives the bound of AC1.
- 2026-12-18: `permitted_many()` takes the `Pacer` as an optional argument. Reason: the equivalence tests call it alone. A new argument is the smallest change.
- 2026-12-18: the test counts the items that the paced loops take from counting lists, not the `Pacer` steps. Reason: a count of `Pacer` steps cannot see a loop with no step. So the test fails when a loop has no step.
- 2026-12-18: the hand-off test sets the deadline at the session step, and an event holds the second frame. Superseded in round 2.
- 2026-12-18, round 2: the examination also passes its `Pacer` to `_frame_rows()` and `_refetches()`. Reason: their loops follow the sort loop with no await between. Two counters can add up to two budgets in one turn.
- 2026-12-18, round 2: `_frame_rows()` builds the drain map and the list of subscriptions with frame events in one paced loop. Reason: the branch generator then yields a branch for each item, so `batched()` yields every 250 branches.
- 2026-12-18, round 2: the hand-off test moves a controlled guard when the second wait begins. Reason: no real time window remains, and the idle time stays far under the 2-second backstop. A controlled loop clock also moves the timers of `asyncio`.
- 2026-12-18, round 3: the all-close test counts the reads of `entry[1]` in a second counter. Reason: the pair loop and the sort loop each take an item and read the subscription. One counter then holds two counts for each step.
- 2026-12-18, round 3: a role change from no profile makes every inbox refetch. Reason: the state before then reads nothing, and the inbox reads one notification now. No team or grant changes.
- 2026-12-18, round 3: the hand-off test records the bound of each `timeout_at()` in the hand-off module. Reason: the bound is a value, so the test needs no clock and no sleep.
- 2026-12-18, round 3: the step of the actor map stays, with no test of its own. Superseded in round 4: `test_actor_map_step_yields` shows the step.
- 2026-12-18, round 4: the hand-off test asserts no margin on a real clock. Reason: a slow setup used up the margin. The session has 3,600 seconds left, so no setup can end it.
- 2026-12-18, round 4: `ready` asserts the open timeout from inside the wait. Reason: the recorded bounds alone also pass when the sender awaits `ready()` before the timeout.
- 2026-12-18, round 5: the guard test turns the idle backstop off with the module constant. Reason: this is the smallest change for one test, and production code does not change.
- 2026-12-18, round 5 (PM-161 A): no further search for host-speed cases in the guard test. Another case found later goes to "Follow-ups".
