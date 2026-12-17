# Test Plan: set-access-examination

Path: `docs/test-plans/056-set-access-examination.md`

## What changed
- `api/src/pm/policy/actor.py`: `load_actors()` reads the actors of many users in one statement. `load_actor()` uses the same statement.
- `api/src/pm/policy/snapshot.py`: `actors_snapshot()` reads the actors of many users as the first statement of one REPEATABLE READ snapshot.
- `api/src/pm/live/set_checks.py` (new): `permitted_many()`, `readable_tasks()`, `scopes_readable()` and `union_rows()`. Each query is a `UNION ALL` of the policy selector of each actor.
- `api/src/pm/live/affected.py`: `inboxes_affected()` replaces `inbox_affected()`.
- `api/src/pm/live/access.py`: `_examine()` uses one snapshot. `_Decision` decides every user. One `UNION ALL` reads the closure drains.
- `api/tests/examination_reference.py` (new): a frozen copy of the per-user examination at `8c734e0`, the reference of the equivalence test.
- `api/tests/measure/watch_probe.py` and `api/tests/test_live_round4.py`: they hook `actors_snapshot` in place of `actor_snapshot`.
- Docs: ARCHITECTURE.md 6.4, specs 028, 039, 053 and 055, the measurement record.
- Round 2 (Codex review of `bd4d1f3`): `set_checks.py` builds each part lazily, yields before each part and closes a part at 250 branches or 30,000 bind parameters. `affected.py` splits its ID lists into parts of 500.
- Round 4 (Codex review of `1138993`): `affected.py` shares one change list by index across the inbox cases, and the undo loop yields inside. Two new tests in `test_live_set_batches.py`.
- Round 3 (Codex review of `bdcf588`): `access.py` finds the first change of each inbox with a binary search. A shared `Pacer` yields to the event loop in the inbox, drain and row loops.
- Round 2: `api/tests/test_live_set_batches.py` (new), a many-teams test in `test_live_set_checks.py` and a new stale-allow test in `test_live_set_examination.py`.

## Acceptance tests (06)
- AT-88 (C): the equivalence cases repeat the AT-88 changes (membership removal, downgrade, suspension, team change). The AT-88 tests of packet 028 in `test_live_access_change.py` still pass.
- AT-102 point 3 (C / P): the fail-closed tests of the watcher still pass (`test_live_access_watch.py`, `test_live_watch_order.py`, `test_live_access_engine.py`).
- AT-130 (C, 06-delivery-and-acceptance, section 5.14): `make measure-at130` runs the scoped rerun again.
- R-038 has no AT ID. `make measure-live` runs the live workload test of ARCHITECTURE.md 6.8.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-88 | Closure after membership removal, downgrade, suspension and team change | API, examination | `test_set_examination_matches_per_user` |
| AT-102 point 3 | Fail closed after a failed or stalled examination | API, WebSocket | `test_examination_failure_fails_closed`, `test_stalled_examination_closes_within_deadline` |
| AT-130.1 | The p95 of the whole sample | E2E, two browsers | `make measure-at130` |
| R-038 | Reconnect burst with the spread delay (verdict) and the two stress cases | API, WebSocket | `make measure-live` |

## Acceptance criteria coverage
- AC1: `api/tests/test_live_set_examination.py::test_set_examination_matches_per_user`, with the cases `membership_removed`, `role_change`, `project_moved`, `deactivated`, `inbox_affected`, `inbox_not_affected`, `shared_topic`, `no_remaining` and `two_inboxes`. Each case also checks that its result is not empty, for example that the expected closure is there.
- AC2: `api/tests/test_live_set_examination.py::test_query_count_is_fixed`. 2 users and 100 users each give 11 statements and 1 connection. Every query kind runs: closures, drains and inbox decisions. Round 4: the test compares the exact entries of the 100-user examination with the per-user path, not only the counts. The entries are the closures, refetches, inbox positions, ended users and target.
- AC3: `api/tests/test_live_set_examination.py::test_grant_revoked_after_actor_read_is_not_seen` and `api/tests/test_actor_snapshot.py::test_actors_query_is_traced_first`.
- AC4: `api/tests/test_live_set_checks.py`: `test_same_result_as_permitted`, `test_actors_do_not_mix`, `test_batches_keep_the_result` and `test_nothing_to_check_makes_no_query`.
- AC5: the unchanged tests `test_live_access_watch.py`, `test_live_watch_order.py` and `test_live_access_engine.py`. They patch `_Decision.examine`, which keeps its name.
- AC6: `test_set_examination_matches_per_user[deactivated]` and `api/tests/test_actor_snapshot.py::test_actors_snapshot_leaves_out_ended_users`.
- AC7: `api/tests/test_measure_live_tool.py::test_watch_probe_times_the_snapshot` and section 15 of `docs/reviews/live-acceptance-measurement.md`.
- AC8: review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators.
- AC9: `api/tests/test_live_set_checks.py::test_many_teams_stay_under_the_parameter_limit`. 250 actors with 300 teams and 50 restored teams each. Every traced statement has at most 30,000 parameters. Round 4: `test_one_branch_over_the_limit_runs_alone` gives one branch over 30,000 parameters. It runs alone, between two parts of small branches.
- AC10: `api/tests/test_live_set_batches.py`: `test_union_rows_yields_between_parts` (no database) and `test_bound_fires_on_time_during_a_large_closure_set` (20,000 closures, 0.5 ms for each build). The bound ends it within 1.5 seconds.
  - CI fix (2026-12-17, PM-143): the test counts loop turns, not loop gaps. One turn of a ticker task builds at most 251 branches, that is one part and the branch that closes it. The bound stops the build before all 20,000 branches.
  - CI fix round 2 (PM-145): the test proves that the bound expired. `_bounded()` hands the examination to `Cleanup.adopt()` exactly once, while the examination is still pending. No branch is built after the hand-off. The cancel ends the task.
  - The old check "every loop gap is under 0.5 seconds" failed once in CI, at 0.512 seconds. Locally the longest gap is about 0.2 to 0.3 seconds, so its margin was under 2 times.
- AC11: `api/tests/test_live_set_batches.py::test_bound_fires_on_time_with_many_inboxes_and_changes`. 50,000 inbox subscriptions at 4,000 positions and 4,000 changes on the real database. Round 4: `test_one_inbox_case_yields_inside_its_undo` gives one case 100,000 changes. Another task sees the undo part done at least 3 times.

## Edge cases
- From spec:
  - No enabled user in the snapshot: `test_only_ended_users`. The user ends, no topic query runs, and the read revision is the examined revision, as in the reference.
  - Several inboxes with different positions: the `two_inboxes` case (round 3). The two inboxes of the contributor start at different positions. Only the inbox whose own changes affect it refetches, and both positions advance to the target.
  - More than 500 IDs and more than 250 actors: `test_batches_keep_the_result`. The 511 IDs fit in 1 statement of 2 branches. The 251 actors give 2 statements. The results stay the same.
- Additional adversarial cases:
  - Two actors with the same check in one statement get different answers (`test_actors_do_not_mix`).
  - With a mutation that sends every board row to the first actor, 7 of the 8 equivalence cases and the query count test fail.
  - With `MAX_QUERIES` 0, the count test reports `(11, 11)`: the same count for 2 and for 100 users.
  - A project grant revoked after the actor read is in no read of the examination. The first tick closes nothing. The next tick closes only the contributor's Research board (`test_grant_revoked_after_actor_read_is_not_seen`).
  - The trace of `actors_snapshot()` shows the actors query as the first statement, before a later membership read in the same snapshot.

  - Round 2: with every branch built before the first part, `test_bound_fires_on_time_during_a_large_closure_set` failed.
  - Round 2: with no parameter limit, `test_many_teams_stay_under_the_parameter_limit` failed.
  - Round 2: with the snapshot at READ COMMITTED, `test_grant_revoked_after_actor_read_is_not_seen` failed. The first tick saw the revoked grant.
  - Round 3: with the round 2 `access.py`, the many-inboxes test took 12.4 seconds against its 1.5-second limit.
  - Round 3: with the user alone as the case key, the `two_inboxes` case failed. The second inbox refetched too.
  - Round 4: with one pacing step before each case, `test_one_inbox_case_yields_inside_its_undo` failed.
  - Round 4: with no parameter limit in `batched()`, `test_one_branch_over_the_limit_runs_alone` failed.
  - CI fix: with every closure branch built in a list before the first part, `test_bound_fires_on_time_during_a_large_closure_set` failed. All 20,000 branches were built in one loop turn.
  - CI fix round 2: with the first drain query failing after 251 builds, the test failed. The examination ended before the bound, so `Cleanup.adopt()` got no task. The other checks of the test passed.

## Notes
- Round 4: the event-loop pacing is best-effort. The tests count yields where a time limit is not reliable on a loaded host.
- Flaky risks: the measurement runs depend on the machine load. Other jobs can run on the same host. The record states the load.
- The equivalence test runs both paths on the same data, one after the other. No write runs between them.
