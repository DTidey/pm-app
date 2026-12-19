# Test Plan: live-examine-pacing

Path: `docs/test-plans/062-live-examine-pacing.md`

## What changed
- `api/src/pm/live/access.py`: `_Decision.examine()` makes one `Pacer`. The loop that pairs each subscription with its actor and its check takes one step for each subscription. The loop that sorts the results into closures and inboxes does too. It passes the `Pacer` to `permitted_many()`. Round 2: the sort loop also builds the drain input. `_frame_rows()` and `_refetches()` take the `Pacer` of `examine()` and step in each loop over the closures or the inboxes.
- `api/src/pm/live/set_checks.py`: `permitted_many()` takes an optional `pacer`. Its grouping loop and its result loop take one step for each pair. `_readable_old_scopes()` takes one step for each pair and for each scope result. Round 2: it also takes one step for each actor of its map and for each argument of `scopes_readable()`.
- `api/tests/test_live_examine_pacing.py` (new): the pacing tests.
- `api/tests/test_live_handoff.py::test_guard_between_frames`: round 2. A controlled `Deadlines` keeps the guard of the database. The second wait for the socket moves that guard to the loop clock. Round 3: the test also records the bound of each wait for the socket.

## Acceptance tests (06)
- AT-102 point 3 (C / P): the fail-closed bound of the examination fires on time. The examination now yields to the event loop in every loop over the subscriptions. The unchanged AC10 and AC11 tests of `test_live_set_batches.py` cover the bound itself.
- AT-88 (C / P): the equivalence cases of packet 056 pass unchanged (`test_live_set_examination.py`).
- AT-89 (C): the delivery guard stops every frame at the absolute deadline. `test_live_deadlines.py::test_absolute_deadline` shows this stop. Round 5: `test_guard_between_frames` shows only that the guard stops the batch after its first frame.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-102 point 3 | The examination yields to the event loop, so the bound fires on time | API, examination | `test_examine_yields_every_budget`, `test_examine_yields_every_budget_when_all_close`, `test_old_scopes_are_paced`, the unchanged AC10 and AC11 tests |
| AT-88 | Closures after an access change, with the same results | API, examination | `test_set_examination_matches_per_user` (unchanged), `test_examine_yields_every_budget` |
| AT-89 | The guard stops the frames at the absolute deadline | API, WebSocket | `test_live_deadlines.py::test_absolute_deadline` (unchanged) |
| AT-89 | The guard stops the batch after its first frame | API, hand-off | `test_guard_between_frames` |

## Acceptance criteria coverage
- AC1: `api/tests/test_live_examine_pacing.py::test_examine_yields_every_budget`.
  - 50,000 subscriptions of two users: 40,000 readable inboxes, 5,000 boards that close and 5,000 boards that stay open.
  - The test wraps the entry lists, the pairs and the results in lists that count each item that a loop takes. A ticker task numbers the turns.
  - Round 2: the test also wraps the drain input of `_frame_rows()` and the inboxes of `_refetches()`.
  - Round 3: a role change of the contributor after the inbox cutoff affects all 40,000 inboxes. The results of `inboxes_affected()` count each index read, so the refetch loop counts one item for each inbox.
  - The test asserts at most 20,000 items in each turn, and at least as many turns as the items divided by 20,000.
- AC2: the same test asserts the closures, in order. They are the 5,000 boards of the contributor. It also asserts their drain keys, 40,000 inbox positions and no ended user. Round 3: it asserts that all 40,000 inboxes refetch, in the order of the entries. The unchanged files `test_live_set_examination.py`, `test_live_set_checks.py`, `test_live_set_batches.py`, `test_live_set_stream.py`, `test_live_access_watch.py` and `test_live_watch_order.py` pass.
- AC3: `api/tests/test_live_examine_pacing.py::test_cancel_in_a_new_pacer_step_leaves_nothing_open`, 9 cases. A pacer stops for ever in one step of each paced loop. Round 2 adds the drain input and the two loops over the inboxes. Round 3 adds the refetch list, after the role change.
  - The test checks the name of the function that took the step. Round 3: it also checks whether `inboxes_affected()` ran before that step.
  - Round 3: the test cancels and awaits the examination in a `finally` block, so a failed assertion cannot leave the snapshot open.
  - After the cancel, the test asserts these results:
    - The engine of one pooled connection has no connection checked out.
    - Round 2: before the next checkout, another connection finds the examined backend `idle`, not in a transaction.
    - The next checkout runs on that same backend, within 10 seconds.
    - `pg_stat_activity` shows no session idle in a transaction.
- AC4: `api/tests/test_live_examine_pacing.py`:
  - `test_permitted_many_uses_the_caller_pacer`: a `Pacer` one unit short of its budget yields during the only pair. No statement runs, so only that `Pacer` can give the turn.
  - `test_skipped_pairs_are_paced`: 60,000 pairs with no actor or a disabled actor, and no `Pacer` of the caller. Each turn holds at most 20,000 pairs.
- AC5: `api/tests/test_live_handoff.py::test_guard_between_frames`. Round 2 design:
  - The session has 60 seconds left. The database measures it in the real session step. Round 4: 3,600 seconds.
  - The test replaces `Deadlines` of the hand-off module with `MovableGuard`, which keeps the guard of the database.
  - When the second wait for the socket begins, `ready` moves the guard to the loop clock and returns.
  - The test asserts `Result(Outcome.GUARD, 1)`, exactly the first frame sent and two waits. A backstop end gives `FAILED`, not `GUARD`.
  - Round 2 asserted that the send deadline did not pass and that the database measured between 50 and 60 seconds. Round 4 removes both clock margins.
  - Round 4: the test asserts only `0 < left <= 3,600` for the database time left. A slow setup makes `left` smaller, but never 0.
  - `test_live_deadlines.py::test_absolute_deadline` (AT-89) covers the real guard: no send after the absolute deadline.
  - Round 5: the test turns the idle backstop off for its own hand-off transaction (`SET_BACKSTOP`). `test_live_send_deadline.py::test_stall_past_backstop_then_sign_out` and `test_statement_order` cover the production backstop.
  - Round 3: the send deadline is 120 seconds, after the guard. The test records the deadline of each `asyncio.timeout_at()` in the hand-off module. Both waits for the socket use the guard of the database. Round 4: 7,200 seconds.
  - Round 4: each call of `ready` asserts that it runs inside exactly one open `timeout_at()` context, with the database guard as its bound.
  - Repeat runs: refer to "Runs".
- AC6: review of spec 058 ("Questions for David") and of spec 062 ("Follow-ups closed in packet 062").
- AC7: `api/tests/test_live_examine_pacing.py::test_examine_yields_every_budget_when_all_close`. 50,000 board subscriptions close. The test asserts every closure in order, an empty drain for each, and at most 20,000 items in each turn.
  - Round 3: the entries count each read of their subscription in a second counter. The test asserts 100,000 reads, at most 20,000 in each turn. A separate pass that builds the drain input breaks this limit.
- AC8: `api/tests/test_live_examine_pacing.py::test_old_scopes_are_paced`. 25,000 tasks that do not exist, each with a distinct old scope: Intranet refresh, Private budget or no project, with a new team. The test asserts these results:
  - The results equal `permitted()` for the actor, and only the Intranet refresh scopes pass.
  - `scopes_readable()` gets the scopes in the sorted order of the old code.
  - Its parts hold 100 conditions each, and no part has more than `PARAM_BATCH` bind parameters.
  - Each turn holds at most 20,000 items of the pairs and of the sorted old scopes.
- AC9: review of "The generalising check (round 2)" in spec 062.
- AC10: the table "Tests of each Pacer step (round 3)" in spec 062. It names the test that fails when each step is missing, from scratch runs.
  - Round 4: `api/tests/test_live_examine_pacing.py::test_actor_map_step_yields` covers the step of the actor map. The `Pacer` starts two units short of its budget, and one pair with no old scope takes one unit. So only the actor map step can yield. No statement runs.

## Edge cases
- From spec:
  - A user that is missing or suspended in the snapshot takes no step. The equivalence cases of packet 056 cover the suspended user.
  - Pairs with no actor, a disabled actor or no check take their steps (`test_skipped_pairs_are_paced`).
  - Fewer than 20,000 units give no new yield. The small equivalence cases of packet 056 run as before.
- Additional adversarial cases:
  - Round 3: with the unpaced pass for the drain input back in `examine()`, `test_examine_yields_every_budget_when_all_close` fails. One turn holds 50,000 subscription reads.
  - Round 3: without the step of the refetch list, `test_examine_yields_every_budget` fails with 40,000 items in one turn. The refetch-list cancel case also fails.
  - Round 3: with only the send deadline as the bound of the socket wait, `test_guard_between_frames` fails. The recorded bound is 60 seconds after the guard.
  - Round 4: with `ready()` awaited before the timeout in `handoff.py`, `test_guard_between_frames` fails. `ready()` finds no open timeout.
  - Round 4: without the step of the actor map, `test_actor_map_step_yields` fails. No turn comes during the call.
  - Without the new steps, `test_examine_yields_every_budget` fails. One turn holds 150,000 items. Refer to "Runs".
  - Without the `Pacer` of the caller, `test_permitted_many_uses_the_caller_pacer` fails: no turn comes during the call.
  - Without the steps of `permitted_many()`, `test_skipped_pairs_are_paced` fails. One turn holds 180,000 items.
  - A cancel in each of the five paced loops leaves no open transaction and no checked-out connection.
  - Without the guard in the wait bound of the sender, the round 1 form of `test_guard_between_frames` failed with `Result(Outcome.FAILED, 0)`.
  - Round 2: without the check after the wait in the sender, `test_guard_between_frames` fails with `Result(Outcome.GUARD, 2)`.
  - Round 2: a cancel in the drain input and in the two loops over the inboxes leaves nothing open.

## Runs
- Scratch run before the change (not committed): `test_examine_yields_every_budget` failed. 300,000 items in 3 turns, at most 150,000 in one turn.
- Scratch mutation with only the new `pacer.step()` lines removed:
  - `test_examine_yields_every_budget` failed with at most 150,000 items in one turn.
  - `test_permitted_many_uses_the_caller_pacer` failed: no turn came during the call.
  - `test_skipped_pairs_are_paced` failed with 180,000 items in one turn.
- After the change: 250,000 items in 13 turns, at most 20,000 in one turn.
- Scratch mutation of the sender (the guard removed from the wait bound): `test_guard_between_frames` failed with `Result(Outcome.FAILED, 0)`.
- Round 1 repeats of `test_guard_between_frames` and all of `test_live_examine_pacing.py`, each run a separate pytest process:
  - 20 of 20 runs passed.
  - 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 2, on the code of `87eebae` with the round 2 tests (scratch run): all three scale tests failed.
  - `test_examine_yields_every_budget`: at most 40,000 items in one turn.
  - `test_examine_yields_every_budget_when_all_close`: at most 60,251 items in one turn.
  - `test_old_scopes_are_paced`: at most 35,000 items in one turn.
- Round 2, scratch run with only the round 2 steps removed: the same tests failed. One turn held up to 40,000, 60,000 and 35,000 items.
- Round 2, after the change: 335,000 items in 19 turns, 300,000 in 16 turns and 125,000 in 9 turns. Each turn holds at most 20,000 items.
- Round 3: refer to the table "Tests of each Pacer step (round 3)" in spec 062 for one scratch run for each step. After the change, with the round 3 tests: `test_examine_yields_every_budget` takes 375,000 items in 22 turns. The all-close test takes 300,000 items in 16 turns and 100,000 subscription reads. `test_old_scopes_are_paced` takes 125,000 items in 9 turns. Each turn holds at most 20,000 items and at most 20,000 reads.
- Round 3 repeats of `test_guard_between_frames`, each run a separate pytest process: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 5 repeats of `test_guard_between_frames` with the backstop off, each run a separate pytest process: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 4 repeats of `test_guard_between_frames`, each run a separate pytest process: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.
- Round 2 repeats of `test_guard_between_frames`, each run a separate pytest process: 20 of 20 runs passed. 10 of 10 runs passed pinned to CPU 0, next to a busy loop on CPU 0.

## Notes
- Flaky risks: round 2 removes the time window of `test_guard_between_frames`. Round 4 removes its clock margins. The session has 3,600 seconds left, and the test moves the guard itself.
- Round 4 review of real clocks in `test_live_handoff.py` and `test_live_examine_pacing.py`:
  - `test_guard_between_frames`: no margin is left. `0 < left <= 3,600` and `database_guard < send` are orders that a slow host cannot break.
  - `test_batch_budget` sleeps 0.2 seconds, then expects no extra hand-off. A slow host gives fewer extra hand-offs, not more, so it cannot fail that check.
  - `test_sign_out_commits_first` and `test_hand_off_holds_lock_first` have 10-second waits, and the cancel tests have 60-second and 10-second waits. Each one only ends a hung test. A pass does not depend on them.
  - `test_ended_session_sends_nothing` sets the absolute deadline 1 second in the past. A slow host only makes it later in the past.
- Determinism considerations: the pacing tests count items and loop turns, not time. A slow host gives more turns, not fewer.
