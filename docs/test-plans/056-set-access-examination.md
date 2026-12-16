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
- AC1: `api/tests/test_live_set_examination.py::test_set_examination_matches_per_user`, with the cases `membership_removed`, `role_change`, `project_moved`, `deactivated`, `inbox_affected`, `inbox_not_affected`, `shared_topic` and `no_remaining`. Each case also checks that its result is not empty, for example that the expected closure is there.
- AC2: `api/tests/test_live_set_examination.py::test_query_count_is_fixed`. 2 users and 100 users each give 11 statements and 1 connection. Every query kind runs: closures, drains and inbox decisions.
- AC3: `api/tests/test_live_set_examination.py::test_write_after_actor_read_is_not_seen` and `api/tests/test_actor_snapshot.py::test_actors_query_is_traced_first`.
- AC4: `api/tests/test_live_set_checks.py`: `test_same_result_as_permitted`, `test_actors_do_not_mix`, `test_batches_keep_the_result` and `test_nothing_to_check_makes_no_query`.
- AC5: the unchanged tests `test_live_access_watch.py`, `test_live_watch_order.py` and `test_live_access_engine.py`. They patch `_Decision.examine`, which keeps its name.
- AC6: `test_set_examination_matches_per_user[deactivated]` and `api/tests/test_actor_snapshot.py::test_actors_snapshot_leaves_out_ended_users`.
- AC7: `api/tests/test_measure_live_tool.py::test_watch_probe_times_the_snapshot` and section 15 of `docs/reviews/live-acceptance-measurement.md`.
- AC8: review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators.

## Edge cases
- From spec:
  - No enabled user in the snapshot: `test_only_ended_users`. The user ends, no topic query runs, and the read revision is the examined revision, as in the reference.
  - Several inboxes with different positions: the `seen` list of each case compares the position of every inbox.
  - More than 500 IDs and more than 250 actors: `test_batches_keep_the_result`. Each gives 2 statements and the same results.
- Additional adversarial cases:
  - Two actors with the same check in one statement get different answers (`test_actors_do_not_mix`).
  - With a mutation that sends every board row to the first actor, 7 of the 8 equivalence cases and the query count test fail.
  - With `MAX_QUERIES` 0, the count test reports `(11, 11)`: the same count for 2 and for 100 users.
  - A write that commits after the actor read is in no read of the examination. The reported revision is the older one, so the watcher examines again (`test_write_after_actor_read_is_not_seen`).
  - The trace of `actors_snapshot()` shows the actors query as the first statement, before a later membership read in the same snapshot.

## Notes
- Flaky risks: the measurement runs depend on the machine load. Other jobs can run on the same host. The record states the load.
- The equivalence test runs both paths on the same data, one after the other. No write runs between them.
