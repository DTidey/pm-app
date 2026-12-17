# Test Plan: live-followups

Path: `docs/test-plans/059-live-followups.md`

## What changed
- `docs/requirements/07-decision-register.md`: DEC-49 limits the session-deadline re-read of SES-01 (implementation) item 7 to the idle deadline.
- `docs/ARCHITECTURE.md`: section 4.3 item 7 and the pool row of section 6.8 follow DEC-49. Section 6.4 names the streamed reads.
- `api/src/pm/auth/sessions.py`: `check_session_time_left()` also reads the seconds left until the absolute deadline.
- `api/src/pm/live/router.py`: the admission takes the loop clock before and after its query. It gives the connection the window of the absolute deadline.
- `api/src/pm/live/connection.py`: a loop timer closes the connection with `session_ended` at the end of that window, with no read. The deadline timer reads only for an earlier idle deadline.
- `api/src/pm/live/set_checks.py`: `STREAM_ROWS`, `streamed()` and `union_stream()`.
- `api/src/pm/live/affected.py` and `api/src/pm/live/access.py`: the notification, membership and drain reads stream through a server-side cursor.
- `api/tests/measure/clients.py`, `burst_child.py` and `phases.py`: a reload counts once, an `OSError` has its own label, and each owed reload counts at the cleanup. Round 2: an error raised by the cancel of a reload does not count again.
- New test files: `api/tests/test_live_absolute_expiry.py`, `api/tests/test_live_set_stream.py` and `tests/test_absolute_expiry_docs.py`.
- Changed tests: the AC2 and AC5 tests of `api/tests/test_live_connection_engine.py`, and the tool tests of `api/tests/test_measure_live_tool.py`.
- Changed tests for the new read rule: `test_live_timer_admission.py`, `test_live_close_first.py` and `test_live_cancel.py`. Tests of the read path now use an idle deadline, because the absolute deadline closes without a read.
- Round 3: every consumer of `streamed()` and `union_stream()`, and the `notifies()` loop of the hub, closes the generator with `contextlib.aclosing()`. Specs 025 and 055 mark the either-deadline re-read as superseded by DEC-49.
- Round 4: `streamed()` closes its `AsyncResult` in a `finally` block, so psycopg sends `CLOSE` for the cursor. The pool row of ARCHITECTURE.md 6.8 and two rows of spec 025 get "Superseded by DEC-49" notes.
- Changed document tests: `tests/test_live_pool_docs.py` (the idle deadline in the pool row) and `tests/test_session_bound_docs.py` (a later DEC range).

## Acceptance tests (06)
- AT-89 (C, 03-access-control.md): the server closes the connection at the deadline. `test_live_deadlines.py::test_absolute_deadline` still asserts that the close is not before the deadline.
- AT-134 (C): another tab extends the idle deadline. `test_live_deadlines.py::test_other_tab_extends` and `test_idle_read_rearms_then_expiry_closes_without_a_read`.
- AT-102 point 3 (C / P): the fail-closed tests of the watcher still pass (`test_live_access_watch.py`, `test_live_watch_order.py`, `test_live_access_engine.py`).
- AT-88 (C): the equivalence cases of packet 056 still pass unchanged (`test_live_set_examination.py`).
- AT-130 (C, 06-delivery-and-acceptance, section 5.14): `make measure-at130` runs the scoped rerun, twice in this packet.
- R-038 has no AT ID. `make measure-live` runs the live workload test of ARCHITECTURE.md 6.8.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-89 | Close at the absolute deadline, not early | API, WebSocket | `test_absolute_deadline`, `test_absolute_expiry_closes_without_a_read` |
| AT-134 | Another tab extends the idle deadline | API, WebSocket | `test_other_tab_extends`, `test_idle_read_rearms_then_expiry_closes_without_a_read` |
| AT-88 | Closure after membership removal, downgrade, suspension and team change | API, examination | `test_set_examination_matches_per_user` (unchanged) |
| AT-102 point 3 | Fail closed after a failed or stalled check | API, WebSocket | `test_idle_read_still_fails_closed`, the unchanged watcher tests |
| AT-130.1 | The p95 of the whole sample | E2E, two browsers | `make measure-at130` |
| R-038 | Reconnect burst with the spread delay (verdict) and the two stress cases | API, WebSocket | `make measure-live` |

## Acceptance criteria coverage
- AC1: `api/tests/test_live_connection_engine.py::test_all_callers_at_once_close_nothing`. The test records each timer read that ends with a value. It waits for five of them, one for each connection, before it cancels the timers. The request pool is still held.
- AC2: `api/tests/test_live_set_stream.py`: `test_streamed_decodes_one_part_at_a_time`, `test_drains_stream_before_the_result_is_decoded`, `test_memberships_stream_before_the_result_is_decoded` and `test_inbox_reads_stream`. A counting psycopg loader counts the decoded values on one connection. Another task samples the count at each loop turn. Round 2: the tests state the cap as the literal 500, not through `STREAM_ROWS`.
- AC3: the unchanged tests `test_live_set_examination.py`, `test_live_set_checks.py`, `test_live_set_batches.py`, `test_actor_snapshot.py`, `test_live_access_watch.py`, `test_live_watch_order.py`, `test_live_access_engine.py`, `test_live_access_change.py` and `test_live_round4.py`. `test_live_set_stream.py::test_stream_stays_in_the_snapshot` shows that a streamed read does not see a row committed after its snapshot started.
- AC4: `api/tests/test_measure_live_tool.py::test_child_labels_oserror_apart_from_status`.
- AC5: `api/tests/test_measure_live_tool.py`: `test_late_failed_reload_counts_once` and `test_owed_column_reloads_count_each`.
- AC6: `api/tests/test_live_connection_engine.py::test_moved_checks_run_when_request_pool_is_exhausted`. It queues 501 event frames of tasks that do not exist. The screen runs once, on the live connection engine, and drops all 501.
- AC7: section 16 of `docs/reviews/live-acceptance-measurement.md`.
- AC8: review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators.
- AC9: `api/tests/test_live_absolute_expiry.py`: `test_absolute_expiry_closes_without_a_read` and `test_slow_admission_query_does_not_make_the_expiry_early`. `test_live_deadlines.py::test_absolute_deadline` still finds no early close.
- AC10: `api/tests/test_live_absolute_expiry.py::test_absolute_expiry_closes_with_the_pool_full`. All 15 connections of the live connection pool are held. The close is `session_ended` within 0.5 seconds of the deadline, and no read starts.
- AC11: `api/tests/test_live_absolute_expiry.py`: `test_idle_read_rearms_then_expiry_closes_without_a_read`, `test_idle_read_still_fails_closed` and `test_expiry_wins_over_a_waiting_read`. The packet 055 tests of `test_live_timer_admission.py`, `test_live_close_first.py`, `test_live_cancel.py` and `test_deadlines_do_not_change` still pass.
- AC12: `tests/test_absolute_expiry_docs.py`: `test_register_records_dec49` and `test_architecture_limits_the_re_read_to_the_idle_deadline`. Both check CRLF.
- AC13: `api/tests/test_measure_live_tool.py::test_cancelled_reload_counts_once`, for the child and for the tool process.
- AC14: section 17 of `docs/reviews/live-acceptance-measurement.md`.
- AC15: `api/tests/test_live_set_stream.py::test_cancel_mid_stream_closes_the_cursor_in_the_snapshot`. A pacer waits for ever at row 600, between two fetches of the drain read. The test cancels the examination there. It asserts four results:
  - The examination task closes the stream, before its snapshot ends.
  - Round 4: before the rollback, `SELECT count(*) FROM pg_cursors` on the same connection gives 0.
  - The engine of one pooled connection then runs a query within 10 seconds.
  - The loop exception handler gets no error of an async generator.
- AC16: `tests/test_absolute_expiry_docs.py::test_spec_025_rows_follow_dec49` checks the SES-01 summary row and the live connection pool row of spec 025, and the LF line endings. Review covers the SES-01 item 7 bullet of spec 025 and the timer row of spec 055.

## Edge cases
- From spec:
  - The idle deadline and the absolute deadline within one query time: covered by the window rule. `test_expiry_wins_over_a_waiting_read` has them 0.4 seconds apart, with the read waiting for the pool.
  - A streamed read with no row: `test_stream_stays_in_the_snapshot` gets no part.
  - A load task still in its window at the cleanup owes one reload. `test_unfinished_reload_is_counted` (packet 055, unchanged) counts one for a task with no owed count.
- Additional adversarial cases:
  - Before the expiry timer, 4 of the 5 first tests of `test_live_absolute_expiry.py` failed. With the pool full, the old timer closed with `unavailable`.
  - `test_idle_read_still_fails_closed` passed before and after, so the read keeps its fail-closed close.
  - With the old `access.py` and `affected.py`, the drain test, the membership test and the inbox test failed.
  - The membership test first passed on the old code, because a later read decoded one more value. It now counts the membership values alone, and it fails on the old code.
  - With the old burst tool, the three new tool tests of round 1 failed. The label was `status`, a late 500 counted twice, and three owed reloads counted once.
  - Round 2: before the fix, `test_cancelled_reload_counts_once` failed. The child counted the cancelled reload as `oserror` too.
  - A late reload that answered 200 still counts as `unfinished` (`test_late_failed_reload_counts_once`).
  - A load task that ends in `CancelledError` after one of three column reloads counts two `cancelled` reloads (`test_owed_column_reloads_count_each`).
  - A slow admission query of 0.5 seconds does not make the close early (`test_slow_admission_query_does_not_make_the_expiry_early`).
  - Round 3: the first form of the cancel test checked only the order of the two events, and it passed before the fix. The finalizer task closed the stream during the rollback by chance. The test now checks that the examination task closes the stream, and it fails before the fix.
  - Round 4: on `eb0d6b5` the round 3 test passed, but `pg_cursors` still showed 1 open cursor before the rollback. With the new assertion the test fails there, and it passes after the explicit close.

## Notes
- SQLAlchemy ignores `yield_per` for a `text()` statement. The helper test therefore uses a Core `select()`, as the examination does.
- The stream tests use an engine without a pool (`NullPool`). The counting loaders then end with their connection and reach no other test.
- Flaky risks: the timing tests of the live connection keep margins of 0.5 to 1 second. The stream tests count values and turns, with no wall-clock limit.
