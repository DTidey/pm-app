# Test Plan: live-pool-followups

Path: `docs/test-plans/055-live-pool-followups.md`

## What changed
- `api/src/pm/db/engine.py`: the new live connection pool, `create_live_connection_engine()` with `LIVE_CONNECTION_POOL_SIZE` 15. The docstring of `create_live_check_engine()` names 3 connections.
- `api/src/pm/main.py`, `live/registry.py` and `live/router.py`: each live connection gets the live connection engine. Its deadline timer, subscribe check, hand-off and queue screen use it.
- `api/tests/test_live_connection_engine.py` (new) and `api/tests/live_pool_support.py` (new, shared helpers).
- `api/tests/test_live_access_engine.py`: the loss test tags each checkout with its check. The helpers moved to `live_pool_support.py`.
- `api/tests/measure/`: the reload failures, the handshake failures and the drain check.
  - Also the reload path label, the close sources and the pool wait of the live connection pool.
- `tests/test_live_pool_docs.py` (new): the pool sizes and the delay rule in the documents.
- Docs: spec 053, spec 025 and `docs/ARCHITECTURE.md` 6.8.
- Round 2 (option A): `pm.auth.sessions.check_session_time_left()` reads the time left in the admission query. The deadline timer starts from it and makes no read when a connection opens.
- Round 2: `api/tests/test_live_timer_admission.py` (new). `test_live_cancel.py` also caps the admission value. `test_live_close_first.py` stalls the first timer read, which is now the read at the deadline.
- Round 2: the reload grace of the burst tool starts when the socket closes (Codex finding 2).
- Round 3: the admission and the timer read at each deadline take the loop clock after the pool checkout. Two new tests in `test_live_timer_admission.py` delay the checkout.

## Acceptance tests (06)
- AT-130 (C, 06-delivery-and-acceptance, section 5.14): `make measure-at130` runs the scoped rerun again.
- AT-102 point 3 (C / P): the access change in `test_moved_checks_run_when_request_pool_is_exhausted` comes through the independent 1-second revision read.
- R-038 has no AT ID. The live workload test of ARCHITECTURE.md 6.8 is the evidence. `make measure-live` runs it.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-130.1 | The p95 of the whole sample | E2E, two browsers | `make measure-at130` |
| R-038 | Reconnect burst with the spread delay (verdict) | API, WebSocket | `make measure-live`, phase `burst` |
| R-038 | Reconnect burst all at once (stress) | API, WebSocket | `make measure-live`, phases `burst_all_at_once` and `burst_all_at_once_process` |
| AT-102 point 3 | The closure of a subscription under a full request pool | API, WebSocket | `test_moved_checks_run_when_request_pool_is_exhausted` |

## Acceptance criteria coverage
- AC1: `api/tests/test_live_connection_engine.py::test_connection_checks_have_their_own_pool`.
- AC2: `api/tests/test_live_connection_engine.py::test_moved_checks_run_when_request_pool_is_exhausted`.
- AC3: `api/tests/test_live_connection_engine.py::test_moved_checks_fail_closed_when_database_unreachable`, with the cases `timer`, `subscribe` and `hand-off`.
- AC4: `api/tests/test_live_connection_engine.py::test_moved_checks_reopen_after_loss`.
- AC5: `api/tests/test_live_connection_engine.py::test_all_callers_at_once_close_nothing`.
- AC6: `api/tests/test_live_connection_engine.py::test_deadlines_do_not_change`.
- AC7: `api/tests/test_live_access_engine.py::test_connections_reopen_after_loss`.
- AC8: `api/tests/test_measure_live_tool.py`: `test_reload_exception_is_counted`, `test_unfinished_reload_is_counted` and `test_child_counts_reload_exceptions`.
- AC9: `api/tests/test_measure_live_tool.py::test_invalid_message_is_a_refused_client`. A real server closes the TCP connection without an HTTP answer.
- AC10: `api/tests/test_measure_live_tool.py::test_drain_waits_for_handshakes`.
- AC11: `api/tests/test_measure_live_tool.py`: `test_close_sources_are_recorded` and `test_burst_case_names_its_reload_path`.
- AC12: `tests/test_live_pool_docs.py`: `test_architecture_names_the_rule_and_the_pools`, `test_spec_025_names_the_rule_and_the_pools` and `test_live_check_pool_size_is_named_correctly`. `tests/test_repo_config.py::test_requirement_documents_keep_crlf` still passes.
- AC13: `docs/reviews/live-acceptance-measurement.md`, section 14.
- AC14: `api/tests/test_live_timer_admission.py::test_timer_starts_from_admission_without_pool_checkout`.
- AC15: `api/tests/test_live_timer_admission.py`: `test_timer_closes_at_the_admission_deadline` and `test_slow_admission_query_rearms_and_closes_at_the_deadline`. The second test delays the admission query by 0.5 seconds. The early read re-arms the timer. No test fills the live pool for the 1-second bound of the deadline read (Follow-up).
- AC16: `api/tests/test_live_timer_admission.py::test_early_expiry_still_closes_on_time`.
- AC17: `api/tests/test_measure_live_tool.py`: `test_reload_grace_starts_at_socket_close` and `test_late_reload_counts`.
- AC8 (round 4, Codex F2): `api/tests/test_measure_live_tool.py::test_cancelled_reload_is_counted`.
- AC18: `docs/reviews/live-acceptance-measurement.md`, sections 14.2, 14.3 and 14.6.
- AC19: `api/tests/test_live_timer_admission.py::test_admission_checkout_wait_does_not_make_the_timer_early`. The test holds every request pool connection for 1.5 seconds.
- AC20: `api/tests/test_live_timer_admission.py::test_timer_checkout_wait_does_not_make_the_next_read_early`. The test holds every live connection pool connection for 0.7 seconds.

## Edge cases
- From spec:
  - More than 15 callers at the same time: `test_all_callers_at_once_close_nothing` runs exactly 15. The adversarial case below shows the wait with one connection too few.
  - A cancelled check returns its connection through the supervised cleanup. The existing cleanup tests of packet 027 cover it.
  - Every connection of the pool is lost: AC4.
  - A reload still inside its 300 ms window at the close: `test_unfinished_reload_is_counted` gives a short reload time to end, and it does not count.
- Additional adversarial cases:
  - With the router wired back to the request engine, four tests of `test_live_connection_engine.py` fail: AC1, AC2, AC4 and AC5.
  - With `LIVE_CONNECTION_POOL_SIZE` 14, `test_all_callers_at_once_close_nothing` fails. The 15 callers never hold a connection at once.
  - With the old `except InvalidStatus` in `clients.py`, `test_invalid_message_is_a_refused_client` fails. The `InvalidMessage` stopped the client.
  - With the old drain check (`len(registry)` only), `test_drain_waits_for_handshakes` fails.
  - A reset reload (`ConnectionResetError`) counts as `exception`. Before, the tool suppressed it with no count.
  - A later `unavailable` request on a closing connection, and a close for another reason, do not count as a source.
  - AC3 shows that the new pool does not hide a database loss. Each moved check fails closed on its own.
  - The live pool tests passed 3 runs in a row.
  - Round 2: with the router giving no admission value, AC14 fails. The timer then reads at once when the connection opens.
  - Round 2: with the round 1 `clients.py`, both reload grace tests fail. The cleanup started a new grace, and a late reload did not count.
  - Round 2: the close-source test now expects `_read_time_left`, the function that asks for the close after a failed timer read.
  - Round 3: with the round 2 `router.py`, AC19 failed. The timer read about 1.5 seconds before the deadline.
  - Round 3: with the round 2 `connection.py`, AC20 failed. The timer read about 0.5 seconds before the deadline.
  - Round 4: with the round 3 `clients.py`, `test_cancelled_reload_is_counted` failed. A reload that ended in `CancelledError` was not counted.

## Notes
- Flaky risks: the measurement runs depend on the machine load. Other jobs can run on the same host. The record states the load where it is known.
- The AC5 test holds a barrier at the first query of each check. The deadline timer read has a 1-second bound, so the test starts the timers last.
- The AC2 test changes access on the owner role, because the request pool is held. The watcher sees the change through its 1-second revision read.
- Round 3: the AC19 and AC20 tests start only when a holder task has every pool connection. A read a few milliseconds before the deadline can re-arm the timer. So the tests check for early reads, not for a read count.
- Determinism considerations: the barrier tests use a gate flag, so the background loops of the hub pass through. The tool tests use no database and no Docker, except an unreachable address for the deadline timer.
