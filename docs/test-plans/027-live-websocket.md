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
- `live_support.py`:
  - `serve()` runs the application in a real Uvicorn server in the test event loop, on a free local port. Uvicorn selects the `websockets` sans-I/O protocol.
  - `dial()` and `live_client()` connect with a real `websockets` client. The session cookie travels in the `Cookie` header.
  - `set_idle_deadline()` and `set_absolute_deadline()` move the session clocks on the owner role. `deadline_epoch()` reads the earlier deadline from the database.
  - `spy_sends()` records the wall time of every frame just before the socket, in the server.
- The `app` fixture has no lifespan. A test that needs the hub, the purges or the reconciliation enters `app.router.lifespan_context(app)`.
- Some tests lower a timing constant with `monkeypatch`, for example the heartbeat interval or a limit. Each test names the constant.
- The back-pressure test uses a raw socket with a 4 KiB receive buffer. The `websockets` sans-I/O `ClientProtocol` does the handshake and `hello`. Then the socket never reads again.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_live_dependency.py`: `test_websockets_pinned_and_selected`, `test_lock_entry`. `tests/test_repo_config.py`: `test_pyproject_tooling` (the pin registry accepts the two-part pin on line 17), `test_adversarial_python_pin_drift_detected` (3 new `websockets` cases), `test_consistent_python_patch_bump_passes`. `make security` (pip-audit) |
| AC2 | `api/tests/test_live_handshake.py`: `test_valid_handshake`, `test_subprotocol_among_others`, `test_refused_handshake` (6 cases), `test_two_origin_headers_refused`, `test_refused_session` (5 cases), `test_process_limit`, `test_waiting_connection_counts`, `test_bad_hello` (7 cases), `test_hello_strict`, `test_hello_timeout`, `test_message_after_hello`, `test_nothing_left_after_refusals`. `api/tests/test_live_protocol.py`: `test_hello_token` (9 cases), `test_binary_message_refused`, `test_close_codes` |
| AC3 | `api/tests/test_live_protocol.py`: `test_message_size_limit`, `test_message_rate_limit`, `test_frames`, `test_queue_frame_limit`, `test_queue_byte_limit`, `test_close_reason_precedence`, `test_session_limit`, `test_process_limit`. `api/tests/test_live_limits.py::test_oldest_connection_closes`. `api/tests/test_live_handshake.py::test_hello_too_big`, `test_valid_handshake` (heartbeats). `tests/test_access_log.py::test_entrypoint_limits_websocket_messages`, `tests/test_entrypoint.py` (`test_api_command` and `test_api_dev_command` expect the flag) |
| AC4 | `api/tests/test_live_handoff.py`: `test_statement_order`, `test_batch_budget` (2 cases), `test_session_step_failure`, `test_failed_commit_closes`, `test_guard_between_frames`, `test_ended_session_sends_nothing`. `api/tests/test_live_protocol.py::test_batch_budget` (6 cases). `api/tests/test_lock_inventory.py::test_every_lock_site_is_listed` (the session row `FOR SHARE` is an "other table" site) |
| AC5 | `api/tests/test_live_backpressure.py::test_stalled_client` |
| AC6 | `api/tests/test_live_handoff.py`: `test_sign_out_commits_first`, `test_hand_off_holds_lock_first` |
| AC7 | `api/tests/test_live_deadlines.py`: `test_idle_deadline`, `test_absolute_deadline`, `test_other_tab_extends`, `test_deadline_passed_during_hello` |
| AC8 | `api/tests/test_live_session_end.py`: `test_sign_out_closes`, `test_sign_out_keeps_other_sessions`, `test_suspension_closes`, `test_lost_notify_reconciliation`, `test_lost_notify_listen_reconnect`, `test_valid_session_survives` |
| AC9 | `api/tests/test_live_activity.py::test_live_traffic_is_not_activity`. `api/tests/test_route_protection.py`: `test_every_api_route_is_protected` (the `/api/v1/live` entry), `test_adversarial_websocket_route_detected`. `api/tests/test_viewer_team_exposure.py::test_route_inventory` (`WEBSOCKET_ROUTES`) |
| AC10 | `api/tests/test_session_purge.py`: `test_purge_ended_sessions`, `test_timer_runs_session_purge`, `test_failed_session_purge_keeps_timer`. `api/tests/test_outbox_purge.py` (the new `run_purges()` arguments) |
| AC11 | `api/tests/test_live_logs.py`: `test_live_log_lines`, `test_summary_line`. Review of `CHANGELOG.md`, `log/changelog-2026-12-10.md`, this test plan and the PR draft |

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

## Mapping to the acceptance tests in 06
- AT-89 (C): `test_idle_deadline`, `test_absolute_deadline`, `test_sign_out_closes`, `test_suspension_closes`, and the concurrent sign-out cases `test_sign_out_commits_first` and `test_hand_off_holds_lock_first`. Events are heartbeats in this packet. The absolute case uses no tolerance.
- AT-66 (C), server part: `test_live_traffic_is_not_activity`, and `test_idle_deadline` (the session still reaches its idle deadline while heartbeats flow).
- AT-35 (C / P), live background traffic part: `test_live_traffic_is_not_activity`.
- AT-134 (C), live traffic part: `test_other_tab_extends`. `test_live_traffic_is_not_activity` sends the user-action marker on the handshake of a background route.
- AT-129 (C), live log part: `test_live_log_lines`.
- AT-133 (C / P), session-purge part: `test_timer_runs_session_purge` and `test_purge_ended_sessions`.

## Test-first evidence
- This packet wrote the code first and the tests after it, in the same session.
- Run on 2026-12-10: the new test files ran against the code of `main` (`62180cc`), in a `git archive` copy. Refer to the PR draft, "Validation", for the result.
