# Test Plan: live-followups

Path: `docs/test-plans/059-live-followups.md`

## What changed
- `api/src/pm/live/set_checks.py`: `STREAM_ROWS`, `streamed()` and `union_stream()`.
- `api/src/pm/live/affected.py` and `api/src/pm/live/access.py`: the notification, membership and drain reads stream through a server-side cursor.
- `api/tests/measure/clients.py`, `burst_child.py` and `phases.py`: a reload counts once, an `OSError` has its own label, and each owed reload counts at the cleanup.
- New test file: `api/tests/test_live_set_stream.py`.
- Changed tests: the AC2 and AC5 tests of `api/tests/test_live_connection_engine.py`, and the tool tests of `api/tests/test_measure_live_tool.py`.
- Item 2 (the absolute expiry without a read) is not on this branch. Refer to "Questions for David" in the spec. Its 6 tests wait on the local branch `hermes/packet-059-absolute-expiry-proposal`.

## Acceptance tests (06)
- AT-102 point 3 (C / P): the fail-closed tests of the watcher still pass (`test_live_access_watch.py`, `test_live_watch_order.py`, `test_live_access_engine.py`).
- AT-88 (C): the equivalence cases of packet 056 still pass unchanged (`test_live_set_examination.py`).
- AT-130 (C, 06-delivery-and-acceptance, section 5.14): `make measure-at130` runs the scoped rerun again.
- R-038 has no AT ID. `make measure-live` runs the live workload test of ARCHITECTURE.md 6.8.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-88 | Closure after membership removal, downgrade, suspension and team change | API, examination | `test_set_examination_matches_per_user` (unchanged) |
| AT-102 point 3 | Fail closed after a failed or stalled examination | API, WebSocket | the unchanged watcher tests |
| AT-130.1 | The p95 of the whole sample | E2E, two browsers | `make measure-at130` |
| R-038 | Reconnect burst with the spread delay (verdict) and the two stress cases | API, WebSocket | `make measure-live` |

## Acceptance criteria coverage
- AC1: `api/tests/test_live_connection_engine.py::test_all_callers_at_once_close_nothing`. The test records each timer read that ends with a value. It waits for five of them, one for each connection, before it cancels the timers. The request pool is still held.
- AC2: `api/tests/test_live_set_stream.py`: `test_streamed_decodes_one_part_at_a_time`, `test_drains_stream_before_the_result_is_decoded`, `test_memberships_stream_before_the_result_is_decoded` and `test_inbox_reads_stream`. A counting psycopg loader counts the decoded values on one connection. Another task samples the count at each loop turn.
- AC3: the unchanged tests `test_live_set_examination.py`, `test_live_set_checks.py`, `test_live_set_batches.py`, `test_actor_snapshot.py`, `test_live_access_watch.py`, `test_live_watch_order.py`, `test_live_access_engine.py`, `test_live_access_change.py` and `test_live_round4.py`. `test_live_set_stream.py::test_stream_stays_in_the_snapshot` shows that a streamed read does not see a row committed after its snapshot started.
- AC4: `api/tests/test_measure_live_tool.py::test_child_labels_oserror_apart_from_status`.
- AC5: `api/tests/test_measure_live_tool.py`: `test_late_failed_reload_counts_once` and `test_owed_column_reloads_count_each`.
- AC6: `api/tests/test_live_connection_engine.py::test_moved_checks_run_when_request_pool_is_exhausted`. It queues 501 event frames of tasks that do not exist. The screen runs once, on the live connection engine, and drops all 501.
- AC7: section 16 of `docs/reviews/live-acceptance-measurement.md`.
- AC8: review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators.

## Edge cases
- From spec:
  - A streamed read with no row: `test_stream_stays_in_the_snapshot` gets no part.
  - A load task still in its window at the cleanup owes one reload: `test_unfinished_reload_is_counted` (packet 055, unchanged) counts one for a task with no owed count.
- Additional adversarial cases:
  - With the old `access.py` and `affected.py`, the drain test, the membership test and the inbox test failed.
  - The membership test first passed on the old code, because a later read decoded one more value. It now counts the membership values alone, and it fails on the old code.
  - With the old burst tool, the three new tool tests failed: the label was `status`, a late 500 counted twice, and three owed reloads counted once.
  - A late reload that answered 200 still counts as `unfinished` (`test_late_failed_reload_counts_once`).
  - A load task that ends in `CancelledError` after one of three column reloads counts two `cancelled` reloads (`test_owed_column_reloads_count_each`).
  - A failed GET and a 200 in the same child counts only the failure (`test_child_labels_oserror_apart_from_status`).

## Notes
- SQLAlchemy ignores `yield_per` for a `text()` statement. The helper test therefore uses a Core `select()`, as the examination does.
- The stream tests use an engine without a pool (`NullPool`). The counting loaders then end with their connection and reach no other test.
- Flaky risks: the stream tests count values and turns, with no wall-clock limit. The AC5 wait has a bound of 2 seconds for five reads on an idle pool.
