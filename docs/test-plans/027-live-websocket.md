# Test Plan: live-websocket

Path: `docs/test-plans/027-live-websocket.md`

Spec: `docs/specs/027-live-websocket.md`

## What changed
- The runtime dependency `websockets==17.4`. The lock adds only this package.
- New modules in `pm.live`: `protocol`, `handoff`, `connection`, `registry`, `stats` and `router`.
- `pm.auth.sessions`: `lock_session()`, `session_time_left()`, `valid_session_ids()` and `purge_ended_sessions()`.
- `pm.auth.csrf.origin_allowed()`. `pm.auth.dependencies`: the inventory covers WebSocket routes.
- `pm.live.hub`: `add_listen_hook()` and `lag_seconds()`. `pm.live.outbox.publish()` records the outbox lock wait.
- `pm.live.purge.run_purges()` also purges ended sessions. `pm.live.runtime` starts the reconciliation and the summary line.
- `deploy/app/entrypoint.sh`: Uvicorn starts with `--ws-max-size 16384`.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers. They use the access fixture of packet 008. The application runs as the runtime role.
- `live_support.py` (round 3): `serve()` uses the deployed `--ws-max-size 16384` unless a test names another limit.
- `test_live_deployed_logs.py` starts the real `uvicorn` command line in a child process, with the deployed arguments and default logging. Only the summary interval is shorter. The test reads the stderr of the process and stops it at the end.
- `live_support.py`:
  - `serve()` runs the application in a real Uvicorn server in the test event loop, on a free local port. Uvicorn selects the `websockets` sans-I/O protocol.
  - `dial()` and `live_client()` connect with a real `websockets` client. The session cookie travels in the `Cookie` header.
  - `set_idle_deadline()` and `set_absolute_deadline()` move the session clocks on the owner role. `deadline_epoch()` reads the earlier deadline from the database.
  - `spy_sends()` records the wall time of every frame just before the socket, in the server.
- `records_of()` attaches a handler to named loggers. Uvicorn's loggers do not propagate to pytest's handler, and Uvicorn removes earlier handlers when the server starts.
- `serve(app, log_level="info")` runs Uvicorn at the deployed log level, with its default logging configuration.
- Round 2: `record_writes()` in `test_live_send_deadline.py` records every write to the asyncio transport of the Uvicorn protocol. The client turns compression off, so the test marker stays readable in the bytes.
- The `app` fixture has no lifespan. A test that needs the hub, the purges or the reconciliation enters `app.router.lifespan_context(app)`.
- Some tests lower a timing constant with `monkeypatch`, for example the heartbeat interval or a limit. Each test names the constant.
- The back-pressure test uses a raw socket with a 4 KiB receive buffer. The `websockets` sans-I/O `ClientProtocol` does the handshake and `hello`. Then the socket never reads again.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_live_dependency.py`: `test_websockets_pinned_and_selected`, `test_lock_entry`. `tests/test_repo_config.py`: `test_pyproject_tooling` (the pin registry accepts the two-part pin on line 17), `test_adversarial_python_pin_drift_detected` (3 new `websockets` cases), `test_consistent_python_patch_bump_passes`. `make security` (pip-audit) |
| AC2 | `api/tests/test_live_handshake.py`: `test_valid_handshake`, `test_subprotocol_among_others`, `test_refused_handshake` (6 cases), `test_two_origin_headers_refused`, `test_refused_session` (5 cases), `test_process_limit`, `test_waiting_connection_counts`, `test_bad_hello` (7 cases), `test_hello_strict`, `test_hello_timeout`, `test_message_after_hello`, `test_nothing_left_after_refusals`. Round 2: `test_hostile_hello` (5 cases), `test_refused_handshake` (2 new origin cases). `api/tests/test_live_protocol.py`: `test_hello_token` (9 cases), `test_binary_message_refused`, `test_close_codes`. Round 2: `test_hello_token_deep_nesting`, `test_hello_token_alphabet` (6 cases) |
| AC3 | `api/tests/test_live_protocol.py`: `test_message_size_limit`, `test_message_rate_limit`, `test_frames`, `test_queue_frame_limit`, `test_queue_byte_limit`, `test_close_reason_precedence`, `test_session_limit`, `test_process_limit`. `api/tests/test_live_limits.py::test_oldest_connection_closes`. Round 2: `api/tests/test_live_hello_wait.py::test_session_limit_counts_waiting_sockets`. `api/tests/test_live_handshake.py::test_hello_too_big`, `test_valid_handshake` (heartbeats). `tests/test_access_log.py::test_entrypoint_limits_websocket_messages`, `tests/test_entrypoint.py` (`test_api_command` and `test_api_dev_command` expect the flag) |
| AC4 | Round 3: `api/tests/test_live_cancel.py` (lock wait, pool wait, socket wait). `api/tests/test_live_handoff.py`: `test_statement_order`, `test_batch_budget` (2 cases), `test_session_step_failure`, `test_failed_commit_closes`, `test_guard_between_frames`, `test_ended_session_sends_nothing`. `api/tests/test_live_protocol.py::test_batch_budget` (6 cases). `api/tests/test_lock_inventory.py::test_every_lock_site_is_listed` (the session row `FOR SHARE` is an "other table" site) |
| AC5 | `api/tests/test_live_backpressure.py::test_stalled_client`. Round 2: the test also waits for the Uvicorn protocol to lose its transport while the client reads nothing |
| AC6 | `api/tests/test_live_handoff.py`: `test_sign_out_commits_first`, `test_hand_off_holds_lock_first` |
| AC7 | `api/tests/test_live_deadlines.py`: `test_idle_deadline`, `test_absolute_deadline`, `test_other_tab_extends`, `test_deadline_passed_during_hello`. Round 2: `api/tests/test_live_send_deadline.py` (5 tests), `api/tests/test_live_hello_wait.py::test_deadline_during_hello_wait` |
| AC8 | Round 3: `api/tests/test_live_reconcile.py` (2 tests), `test_live_cancel.py::test_close_cancels_a_pool_wait`. `api/tests/test_live_session_end.py`: `test_sign_out_closes`, `test_sign_out_keeps_other_sessions`, `test_suspension_closes`, `test_lost_notify_reconciliation`, `test_lost_notify_listen_reconnect`, `test_valid_session_survives`. Round 2: `api/tests/test_live_hello_wait.py::test_sign_out_during_hello_wait` |
| AC9 | `api/tests/test_live_activity.py::test_live_traffic_is_not_activity`. `api/tests/test_route_protection.py`: `test_every_api_route_is_protected` (the `/api/v1/live` entry), `test_adversarial_websocket_route_detected`. `api/tests/test_viewer_team_exposure.py::test_route_inventory` (`WEBSOCKET_ROUTES`) |
| AC10 | `api/tests/test_session_purge.py`: `test_purge_ended_sessions`, `test_timer_runs_session_purge`, `test_failed_session_purge_keeps_timer`. `api/tests/test_outbox_purge.py` (the new `run_purges()` arguments) |
| AC11 | Round 3: `api/tests/test_live_deployed_logs.py`, `test_live_cancel.py::test_close_frame_timeout_is_slow_client`. `api/tests/test_live_logs.py`: `test_live_log_lines`, `test_summary_line`. Round 2: `test_handshake_records_hold_no_query_string`. Review of `CHANGELOG.md`, `log/changelog-2026-12-10.md`, this test plan and the PR draft |

## Round 4 tests (test first)
Before the fixes, the branch merged `origin/main` (packets 040 and 041). On the merged branch, before any fix, the full suite passed: 3,079 tests, 0 skipped.

Each test was written first and ran against the merged branch (`7983549`), where it failed. Then the code changed, and the test passed.

| Finding | Test | Before the fix | After the fix |
|---|---|---|---|
| 1 | `test_live_reconcile.py::test_lost_sign_out_closes_within_five_seconds` | Failed: closed 5.47 seconds after the sign-out | Passes: within 5 seconds |
| 1 | `test_live_reconcile.py::test_unanswered_session_query_fails_closed` | Failed: no close while the query did not answer | Passes: both connections close with 4002 within 2.5 seconds |
| 2 | `test_live_close_first.py::test_socket_closes_before_query_cancel` | Failed: closed 6.0 seconds after the deadline | Passes: within 1.5 seconds, while the cleanup still runs |
| 2 | `test_live_close_first.py::test_socket_closes_under_pool_contention` | Failed: closed 7.0 seconds after the deadline | Passes: 4002 within 2.5 seconds, while the cleanup still runs |
| 2 | `test_live_close_first.py::test_timer_bound_does_not_wait_for_cancel` | Failed: closed about 7 seconds after the deadline | Passes: 4002 within 2.5 seconds |
| 3 | `test_live_close_first.py::test_slot_held_until_transport_closes` | Failed: a second client got in while the first transport was open | Passes: `503` until the transport closes, then the place is free |

The tests make the server answer a query cancel only after 6 seconds (`psycopg.AsyncConnection._try_cancel`), so a wait for the cancel shows. `test_sign_out_keeps_other_sessions` now waits until the closed transport leaves the registry.

## Round 3 tests (test first)
Each test was written first and ran against the round 2 tip (`ee4e3ef`), where it failed. Then the code changed, and the test passed.

| Finding | Test | Before the fix | After the fix |
|---|---|---|---|
| 1 | `test_live_cancel.py::test_close_cancels_a_lock_wait` | Failed: the socket stayed open while the access change held `disclosure_revision` | Passes: close 4001 while the lock is held, no frame, no writer transaction |
| 1 | `test_live_cancel.py::test_close_cancels_a_pool_wait` | Failed: no close while the test held the only pool connection | Passes: close 4001 within 2 seconds of the sign-out |
| Generalising check | `test_live_cancel.py::test_timer_read_is_bounded` | Failed: the timer waited for the held pool | Passes: close 4002 within 3.5 seconds |
| 2 | `test_live_cancel.py::test_close_during_socket_wait` | Failed: outcome `sent`, one frame written | Passes: outcome `stopped`, nothing written |
| 5 | `test_live_cancel.py::test_close_frame_timeout_is_slow_client` | Failed: `session_ended` | Passes: `slow_client` in the result and the summary count |
| 6 | `test_live_cancel.py::test_token_dropped_after_hello` (2 cases) | Failed: the connection had no place that dropped the token | Passes: no reference stays after a valid or a refused `hello` |
| 4 | `test_live_reconcile.py::test_listen_hook_before_catch_up` | Failed: the hook ran after all 3,000 backlog events | Passes: the hook runs first |
| 4 | `test_live_reconcile.py::test_fixed_cadence` | Failed: runs started 1.4 seconds apart with a 1-second cadence | Passes: 1-second gaps, and the closure within the cadence plus one query. Round 4 replaces this bound with 5 seconds |
| 3 | `test_live_deployed_logs.py::test_live_records_reach_deployed_output` | Failed: no summary line on stderr | Passes: the summary and the connection records appear, with no token or marker |
| 7 | `test_live_handshake.py::test_hello_too_big` at the deployed limit | Failed: Uvicorn sent 1009 with `frame exceeds limit of 16384 bytes` | Passes after the test and the spec state that reason. Finding 7 changes no code |

Finding 7 also adds `test_message_at_the_limit` (exactly 16 KiB reaches the application) and `test_hello_too_big_app_check` (a higher server limit, `message_too_big`).

## Adversarial cases beyond the spec edge cases
- `test_two_origin_headers_refused`: a correct and a wrong `Origin` together.
- `test_hello_strict`: the right token with an extra key, and the CSRF token of another session.
- `test_refused_session` (`revoked`): a revoked session that is not past a deadline.
- `test_message_size_limit`: multi-byte characters count as bytes.
- `test_close_reason_precedence`: a slow client replaces an earlier reason. Other reasons do not.
- `test_session_step_failure` and `test_failed_commit_closes`: a database error in the session step, and a backend death after the hand-off (DEC-37.14).
- `test_deadline_passed_during_hello`: the deadline passes between the handshake and the first timer read.
- `test_valid_session_survives`: the reconciliation keeps a valid session.
- `test_purge_ended_sessions` (`near_deadline`): a session inside the 30-second idle tolerance stays.
- `test_adversarial_websocket_route_detected`: a WebSocket route without a class, and one with the interactive class.
- Round 2: `test_stall_past_backstop_then_sign_out`, a stall that outlasts the database backstop while a sign-out commits.
- Round 2: `test_refused_handshake` with a broken IPv6 literal and an invalid port in `Origin`.

## Mapping to the acceptance tests in 06
- AT-89 (C): `test_idle_deadline`, `test_absolute_deadline`, `test_sign_out_closes`, `test_suspension_closes`, and the concurrent sign-out cases `test_sign_out_commits_first` and `test_hand_off_holds_lock_first`. Events are heartbeats in this packet. The absolute case uses no tolerance.
- AT-66 (C), server part: `test_live_traffic_is_not_activity`, and `test_idle_deadline` (the session still reaches its idle deadline while heartbeats flow).
- AT-35 (C / P), live background traffic part: `test_live_traffic_is_not_activity`.
- AT-134 (C), live traffic part: `test_other_tab_extends`. `test_live_traffic_is_not_activity` sends the user-action marker on the handshake of a background route.
- AT-129 (C), live log part: `test_live_log_lines`.
- AT-133 (C / P), session-purge part: `test_timer_runs_session_purge` and `test_purge_ended_sessions`.

## Test-first evidence
- This packet wrote the code first and the tests after it, in the same session.
- Baseline check, round 1: the new test files ran against the code of `main` (`62180cc`), in a `git archive` copy. Ten files stopped at collection with `ImportError`, and three tests failed. This shows only that the tests need the new code. It does not show that each assertion finds its fault.
- Fault checks, round 2. Each fault went into the working tree, the named tests ran, and the file came back from a copy. `git status` showed a clean tree after each restore.

| Fault | Tests that failed |
|---|---|
| Finding 1: the send budget starts after the session step, and no check follows the wait on the socket (the round 1 code) | `test_stall_past_send_deadline`, `test_stall_past_backstop_then_sign_out` (2 of 5) |
| Finding 1: no deadline check before the write | the same two and `test_stall_past_session_deadline` (3 of 5) |
| Finding 2: the registry and the deadline timer start only after `hello` (the round 1 code) | all 3 tests of `test_live_hello_wait.py` |
| Finding 3: no handshake log filter | `test_handshake_records_hold_no_query_string` |
| Finding 4: the round 1 parser (`ValueError` only, no alphabet check) | `test_hostile_hello[unpaired surrogate]` (1 of 5, with "Exception in ASGI application" in the log), `test_hello_token_deep_nesting`, `test_hello_token_alphabet` (5 of 6, all but the valid token) |
| Finding 5: `abort_transport()` does nothing | `test_stalled_client` |

- Finding 4 note: on Python 3.14.10, nesting that fits in 16 KiB parses without a `RecursionError`. So the round 1 parser passes the deep nesting case of `test_hostile_hello`. `test_hello_token_deep_nesting` calls the parser directly, past the size limit.
- `test_unwritable_socket_is_stalled` and `test_writable_after_guard` pass against both finding 1 faults. They cover the bound of the wait on the socket, which round 1 already had.
