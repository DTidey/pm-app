# Pacing of the examination loops and the hand-off guard test

**Spec file:** `docs/specs/062-live-examine-pacing.md`  
**Spec slug:** live-examine-pacing  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-18

## Problem statement
- David chose this packet on 2026-12-18 (decision PM-157). Packet 061 is reserved for the Increment 2 acceptance decisions (DEC-50).
- Packet 058 found an event loop gap of 0.32 seconds with 50,000 subscriptions on pvectaidev. Refer to spec 058, "Cause" and "Questions for David".
  - The gap is in `_Decision.examine()` (`api/src/pm/live/access.py`).
  - The synchronous work of `examine()` has no pacing. These loops run over every subscription with no await:
    - the `checked` comprehension and the `topic_check()` call for each subscription
    - the grouping loop of `permitted_many()`, the old-scope comprehension of `_readable_old_scopes()` and the result comprehension of `permitted_many()`
    - the `closing` and `inboxes` comprehensions.
  - A slower runner can stretch this gap past the 1-second bound of the examination. The fail-closed bound (AC-27 rule 18) then fires late.
- `api/tests/test_live_handoff.py::test_guard_between_frames` failed once in a full local `make test` on a loaded host, with `sent=0`.
  - The test set the absolute deadline to 0.5 seconds before `hand_off()` started.
  - The connection checkout, the backstop and the revision lock ran inside that window. On a slow host they used up the window before the first frame.
- Goal: every loop of `examine()` whose cost grows with the subscriptions yields to the event loop at least every `YIELD_UNITS` units. The hand-off test does not depend on the host speed.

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
- `api/src/pm/live/access.py`: `_Decision.examine()` paces its loops with one `Pacer`. It passes the same `Pacer` to `permitted_many()`.
- `api/src/pm/live/set_checks.py`: `permitted_many()` and `_readable_old_scopes()` pace their loops with the `Pacer` of the caller. A caller without a `Pacer` gets a new one.
- `api/tests/test_live_examine_pacing.py` (new): the pacing tests.
- `api/tests/test_live_handoff.py::test_guard_between_frames`: the deadline starts at the session step, and an event holds the second frame.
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
  - the loop that sorts each result into a closure or an inbox.
- `permitted_many(connection, pairs, pacer=None)`: a new optional argument. Each loop below takes one step of that `Pacer` for each pair:
  - the loop that groups the task and board IDs of each actor
  - the loop of `_readable_old_scopes()` that collects the old scopes, and its loop over the scope results
  - the loop that builds the result of each pair.
- The examination shares one `Pacer` across these loops. So the units of two loops in a row count together, and one loop turn holds at most `YIELD_UNITS` units of these loops.
- `_refetches()`, `_frame_rows()`, `readable_tasks()` and `_readable_boards()` keep their own `Pacer`, as in packets 056 and 059.

### Inputs / outputs
- No change. `permitted_many()` gives the same list of results, in the same order. The examination gives the same closures, refetches, drains and inbox positions.
- Error handling: no change. A cancel during a `Pacer` step raises `CancelledError` in the examination task. These loops hold no cursor and no other resource. `actors_snapshot()` then ends the snapshot, as before.

### The hand-off guard test
- The test wraps `lock_session()` of the hand-off module. The wrapper sets the absolute deadline 2 seconds ahead, then runs the real session step. So the window starts at the session step, after the checkout, the backstop and the revision lock.
- `ready` gives the first frame at once. For the second frame it waits on an event that nobody sets. So the guard, not a sleep, ends the wait.
- The send deadline stays 10 seconds, so the guard ends the batch, not the send deadline.

### Examples
```text
50,000 subscriptions, one examination (test count of the paced loop units in each loop turn)
before: 1 loop turn holds the 250,000 units of the five loops
after:  each loop turn holds at most 20,000 units of these loops
hand-off test: before, sent 0 to 2 frames, depending on the host. After, sent exactly 1 frame
```

## Acceptance criteria
- AC1: With 50,000 subscriptions, `_Decision.examine()` yields to the event loop at least every `YIELD_UNITS` units of its paced loops. The test counts the units of each loop turn, with no wall-clock limit. Without the new pacing, the test fails.
- AC2: The examination keeps the one REPEATABLE READ snapshot, the results, the batch bind limit and the fail-closed bound (AC-27 rule 18). The equivalence tests of packet 056 and the AC11 tests of `test_live_set_batches.py` pass unchanged.
- AC3: A cancel of the examination during a new `Pacer` step leaves nothing open. The snapshot ends, and the one pooled connection runs the next query.
- AC4: `permitted_many()` paces its loops with the `Pacer` of the caller. A `Pacer` that is one unit short of its budget yields during the first pair.
- AC5: `test_guard_between_frames` does not depend on the host speed. The guard stops the batch between two frames, after exactly one frame is sent. The test passes 20 separate runs and 10 runs under CPU contention.
- AC6: Spec 058 marks the question on the gap of `examine()` as done in packet 062. This spec records the hand-off test in "Follow-ups closed in packet 062".

## Security considerations
- Auth/authz impact: none. The access rules, the snapshot and the results do not change. The pacing makes the fail-closed bound fire on time on a slow host (AC-27 rule 18).
- The check before send (AC-27 rule 5) stays the primary control.
- A cancel in a `Pacer` step ends the examination as any other cancel does. The snapshot rolls back. No partial result is applied, because the result applies only after the examination ends.
- Input handling or injection risk: none. No new SQL.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. No new frame and no new field.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency and no migration.
- Security notes for reviewers/testers: the delivery guard test now proves that the guard stops a frame that waits for the socket after the session deadline.

## Edge cases
- No subscription: the loops take no step, and `examine()` returns as before.
- A user of an entry is missing or suspended in the snapshot: the loop skips the user, as before. It takes no step for the entries of that user.
- A pair with no actor, a disabled actor or no check: the grouping loop takes its step before it skips the pair.
- An examination with fewer than 20,000 units: no new yield.
- The guard window ends before the first frame on a host that stalls for 2 seconds after the session step: the test then fails with `sent=0`. Refer to "Open risks".

## Test guidance
- AC1 -> `api/tests/test_live_examine_pacing.py::test_examine_yields_every_budget`
- AC2 -> `test_examine_yields_every_budget` (the results), `api/tests/test_live_set_examination.py`, `api/tests/test_live_set_checks.py`, `api/tests/test_live_set_batches.py`, `api/tests/test_live_set_stream.py` (unchanged)
- AC3 -> `api/tests/test_live_examine_pacing.py::test_cancel_in_a_new_pacer_step_leaves_nothing_open`
- AC4 -> `api/tests/test_live_examine_pacing.py`: `test_permitted_many_uses_the_caller_pacer`, `test_skipped_pairs_are_paced`
- AC5 -> `api/tests/test_live_handoff.py::test_guard_between_frames`, 20 runs and 10 runs under contention
- AC6 -> review of spec 058 and of this spec

## Results (2026-12-18)
- `test_examine_yields_every_budget` counted the loop items of each loop turn:
  - before the change: 300,000 items in 3 turns, at most 150,000 in one turn. The test failed.
  - with only the new `pacer.step()` lines removed: 250,000 items in 2 turns, at most 150,000 in one turn. The test failed.
  - after the change: 250,000 items in 13 turns, at most 20,000 in one turn.
- The new tests and `test_guard_between_frames` passed 20 separate runs. They passed 10 more runs pinned to CPU 0 next to a busy loop on CPU 0.
- With the guard removed from the wait bound of the sender, `test_guard_between_frames` failed with `Result(Outcome.FAILED, 0)`.

## Follow-ups closed in packet 062
- The gap of `_Decision.examine()` from spec 058 ("Questions for David"): done in packet 062.
- The AC7 timing survey of spec 058 gets one more changed row:

| Test | Check | Fixed timers | Slack | Change |
|---|---|---|---|---|
| `test_live_handoff.py::test_guard_between_frames` | `0 < sent < 10` with an absolute deadline 0.5 s after the test setup | 0.2 s sleep in each send | 0.5 s less the setup and the session step | the deadline is set 2 s ahead at the session step. An event holds the second frame. The test asserts exactly one sent frame |

## Questions for David
- None.

## Open risks
- The hand-off test still has one real window: 2 seconds from the session step to the first frame. Only a stall of 2 seconds in one query and one loop turn fails it.
- The sort of the task and board IDs of one actor in `readable_tasks()` and `_readable_boards()` is one call with no loop. With 50,000 distinct IDs for one actor it takes about 0.055 seconds. A `Pacer` cannot split it.

## Follow-ups
- Event loop work outside `_Decision.examine()` and `permitted_many()` that still grows with the subscriptions and has no pacing:
  - `AccessWatcher._entries()` and the `by_user` loop of `AccessWatcher._examine()`
  - `AccessWatcher._apply()`, which closes, drains and refetches every result in one loop turn
  - the sort of the IDs of one actor in `readable_tasks()` and `_readable_boards()`.

## Decision log
- 2026-12-18: one shared `Pacer` for the loops of `examine()` and `permitted_many()`. Reason: with one `Pacer` for each loop, the units of short loops in a row add up in one loop turn. One shared counter gives the bound of AC1.
- 2026-12-18: `permitted_many()` takes the `Pacer` as an optional argument. Reason: the equivalence tests call it alone. A new argument is the smallest change.
- 2026-12-18: the test counts the items that the paced loops take from counting lists, not the `Pacer` steps. Reason: a count of `Pacer` steps cannot see a loop with no step. So the test fails when a step is removed.
- 2026-12-18: the hand-off test sets the deadline at the session step, and an event holds the second frame. Reason: the setup is then outside the window, and no sleep decides the result. A controlled loop clock also changes the timeouts of `asyncio`.
