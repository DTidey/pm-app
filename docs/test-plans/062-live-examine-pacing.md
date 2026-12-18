# Test Plan: live-examine-pacing

Path: `docs/test-plans/062-live-examine-pacing.md`

## What changed
- `api/src/pm/live/access.py`: `_Decision.examine()` makes one `Pacer`. The loop that pairs each subscription with its actor and its check takes one step for each subscription. The loop that sorts the results into closures and inboxes does too. It passes the `Pacer` to `permitted_many()`.
- `api/src/pm/live/set_checks.py`: `permitted_many()` takes an optional `pacer`. Its grouping loop and its result loop take one step for each pair. `_readable_old_scopes()` takes one step for each pair and for each scope result.
- `api/tests/test_live_examine_pacing.py` (new): the pacing tests.
- `api/tests/test_live_handoff.py::test_guard_between_frames`: the deadline is set at the session step, and an event holds the second frame.

## Acceptance tests (06)
- AT-102 point 3 (C / P): the fail-closed bound of the examination fires on time. The examination now yields to the event loop in every loop over the subscriptions. The unchanged AC10 and AC11 tests of `test_live_set_batches.py` cover the bound itself.
- AT-88 (C / P): the equivalence cases of packet 056 pass unchanged (`test_live_set_examination.py`).
- AT-89 (C): the delivery guard stops every frame at the absolute deadline. `test_guard_between_frames` shows it between two frames of one batch.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-102 point 3 | The examination yields to the event loop, so the bound fires on time | API, examination | `test_examine_yields_every_budget`, the unchanged AC10 and AC11 tests |
| AT-88 | Closures after an access change, with the same results | API, examination | `test_set_examination_matches_per_user` (unchanged), `test_examine_yields_every_budget` |
| AT-89 | The guard stops the frames at the absolute deadline | API, hand-off | `test_guard_between_frames` |

## Acceptance criteria coverage
- AC1: `api/tests/test_live_examine_pacing.py::test_examine_yields_every_budget`.
  - 50,000 subscriptions of two users: 40,000 readable inboxes, 5,000 boards that close and 5,000 boards that stay open.
  - The entry lists, the pairs and the results are counting lists. Each item that a loop takes counts in the loop turn of the take. A ticker task numbers the turns.
  - The test asserts at most 20,000 items in each turn, and at least as many turns as the items divided by 20,000.
- AC2: the same test asserts the closures (the 5,000 boards of the contributor, in order), no refetch, 40,000 inbox positions and no ended user. The unchanged files `test_live_set_examination.py`, `test_live_set_checks.py`, `test_live_set_batches.py`, `test_live_set_stream.py`, `test_live_access_watch.py` and `test_live_watch_order.py` pass.
- AC3: `api/tests/test_live_examine_pacing.py::test_cancel_in_a_new_pacer_step_leaves_nothing_open`, 5 cases. A pacer stops for ever in one step of each paced loop. The test checks the name of the function that took the step. It cancels the examination there, then asserts three results:
  - The engine of one pooled connection has no connection checked out.
  - That connection runs the next query within 10 seconds.
  - `pg_stat_activity` shows no session idle in a transaction.
- AC4: `api/tests/test_live_examine_pacing.py`:
  - `test_permitted_many_uses_the_caller_pacer`: a `Pacer` one unit short of its budget yields during the only pair. No statement runs, so only that `Pacer` can give the turn.
  - `test_skipped_pairs_are_paced`: 60,000 pairs with no actor or a disabled actor, and no `Pacer` of the caller. Each turn holds at most 20,000 pairs.
- AC5: `api/tests/test_live_handoff.py::test_guard_between_frames`. The result is `Result(Outcome.GUARD, 1)`. Exactly the first frame is sent. The second frame waited for the socket, and the guard ended the wait. The database measured a window of at most 2 seconds. Repeat runs: refer to "Runs".
- AC6: review of spec 058 ("Questions for David") and of spec 062 ("Follow-ups closed in packet 062").

## Edge cases
- From spec:
  - A user that is missing or suspended in the snapshot takes no step. The equivalence cases of packet 056 cover the suspended user.
  - Pairs with no actor, a disabled actor or no check take their steps (`test_skipped_pairs_are_paced`).
  - Fewer than 20,000 units give no new yield. The small equivalence cases of packet 056 run as before.
- Additional adversarial cases:
  - Without the new steps, `test_examine_yields_every_budget` fails. One turn holds 150,000 items. Refer to "Runs".
  - Without the `Pacer` of the caller, `test_permitted_many_uses_the_caller_pacer` fails: no turn comes during the call.
  - Without the steps of `permitted_many()`, `test_skipped_pairs_are_paced` fails. One turn holds 180,000 items.
  - A cancel in each of the five paced loops leaves no open transaction and no checked-out connection.
  - Without the guard in the wait bound of the sender, `test_guard_between_frames` fails with `Result(Outcome.FAILED, 0)`.

## Runs
- Scratch run before the change (not committed): `test_examine_yields_every_budget` failed. 300,000 items in 3 turns, at most 150,000 in one turn.
- Scratch mutation with only the new `pacer.step()` lines removed:
  - `test_examine_yields_every_budget` failed with at most 150,000 items in one turn.
  - `test_permitted_many_uses_the_caller_pacer` failed: no turn came during the call.
  - `test_skipped_pairs_are_paced` failed with 180,000 items in one turn.
- After the change: 250,000 items in 13 turns, at most 20,000 in one turn.
- Scratch mutation of the sender (the guard removed from the wait bound): `test_guard_between_frames` failed with `Result(Outcome.FAILED, 0)`.
- Repeats of `test_guard_between_frames` and all of `test_live_examine_pacing.py`, each run a separate pytest process:
  - 20 of 20 runs passed.
  - 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.

## Notes
- Flaky risks: `test_guard_between_frames` needs the first frame within 2 seconds of the session step. Only one query and one loop turn run in that window.
- Determinism considerations: the pacing tests count items and loop turns, not time. A slow host gives more turns, not fewer.
