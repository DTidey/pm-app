## Summary
- Packet 027 is the second build packet of the live updates design (spec 025, "Build plan" 027). DEC-45 ("all A", David Tidey, 2026-12-08) and ADR-0009 (Accepted) approve the design.
- New runtime dependency `websockets==17.4` (DEC-45.2). The `uv.lock` change adds only the `websockets` 17.4 package, with no dependencies of its own. No other lock entry changes.
- The endpoint `/api/v1/live` (`pm.live.router`):
  1. Process limit: 1,000 open or waiting connections. A full process answers `503` with `Retry-After: 1`, before any session check.
  2. `Origin`: exactly one header, equal to the service origin (`pm.auth.csrf.origin_allowed()`).
  3. Subprotocol `pm.live.v1`.
  4. Session cookie through `check_session()`.
  - Steps 2 to 4 have one refused form: `403` with an empty body.
  - After the upgrade, the first message must be `{"type": "hello", "csrf_token": ...}` within 5 seconds. Else the connection closes with 1008 `protocol`.
- The connection (`pm.live.connection`):
  - One writer task is the only sender: the heartbeat every 25 seconds, the test frames and the close frame.
  - The outbound queue holds 500 frames or 1 MiB. Incoming messages: 16 KiB and 20 per second. Ten connections per session, and the oldest closes with 4003.
  - `connection.closed {reason}` is the WebSocket close frame: 4001 `session_ended`, 4002 `unavailable`, 4003 `connection_limit`, 1008 and 1009. A slow client is aborted without a close frame.
- The hand-off (`pm.live.handoff.hand_off()`), one READ COMMITTED transaction:
  1. `SET LOCAL idle_in_transaction_session_timeout = '2s'` (database backstop).
  2. `disclosure_revision` `FOR SHARE`.
  3. `lock_session()`: the session row with the `_valid()` conditions, `FOR SHARE OF session`. It returns the time left until the earlier deadline (`clock_timestamp()`).
  4. Send at most 50 frames or 256 KiB within a 1-second send deadline and the delivery guard.
  5. Commit. A failed commit closes with `unavailable` (DEC-37.14).
  - A passed send deadline rolls back, then aborts the transport as `slow_client`.
- The session rules:
  - A deadline timer for each connection re-reads `session_time_left()` and closes at the idle deadline (with the 30-second tolerance) or the absolute deadline (no tolerance).
  - `session_ended` closes the connections of that session. `disclosure_changed` and each `LISTEN` connect start the reconciliation at once. The reconciliation also runs every 5 seconds.
- `purge_ended_sessions()` in `pm.auth.sessions` deletes revoked sessions, sessions of suspended users and sessions past either deadline. `run_purges()` calls it once each hour, after the outbox purge.
- A summary log line every 60 seconds: connections, hand-offs, frames, closures, the hub state, the outbox lag, the outbox lock wait and the last periodic runs.
- `pm.auth.dependencies`: WebSocket routes under `/api/v1` must declare `background`. `/api/v1/live` is in the inventory.
- `deploy/app/entrypoint.sh`: Uvicorn starts with `--ws-max-size 16384`.
- No migration. `FOR SHARE` uses the existing UPDATE grants.

## Spec
- Spec: `docs/specs/027-live-websocket.md`
- Test plan: `docs/test-plans/027-live-websocket.md`
- PR draft path: `.ai/pr-description/027-live-websocket.md`
- Requirements covered:
  - DEC-45.1, DEC-45.2, DEC-45.5, DEC-45.8, DEC-45.12, DEC-45.13 and DEC-45.17 (C)
  - DEC-37.14, DEC-37.15 and DEC-28.6 (C)
  - RT-05, SES-01 items 4, 7 and 10, AC-27 rules 1 and 21 to 24, OPS-04 (C)
  - AT-89, AT-66 (server part), AT-35 (live part), AT-134 (live part), AT-129 (live log part), AT-133 (session part)
  - OI-13 (O), unchanged.

## Acceptance Criteria
- [x] AC1: `websockets==17.4` is pinned as a runtime dependency. The lock adds only `websockets` 17.4. Uvicorn selects the sans-I/O protocol. `make security` passes.
- [x] AC2: Wrong or missing `Origin`, missing or other subprotocol, no or invalid cookie, expired session and suspended user get `403` with an empty body. A full process gets `503` with `Retry-After`. A valid handshake gets `101` with `pm.live.v1`. A bad, late or other first message closes with `protocol`.
- [x] AC3: Heartbeats every 25 seconds through the writer. The message limits, the queue limit, the per-session limit and the per-process limit apply.
- [x] AC4: One READ COMMITTED hand-off sets the backstop, locks `disclosure_revision` then the session row, and sends at most 50 frames or 256 KiB within 1 second. A failed session step closes with `session_ended`. A failed commit closes with `unavailable`.
- [x] AC5: With a real Uvicorn server and a client that stops reading, `logout()` and `bump_disclosure_revision()` each commit within 2 seconds. The connection aborts as `slow_client`. `pg_locks` then shows no lock of the writer.
- [x] AC6: A concurrent sign-out and hand-off are ordered in both orders, and the connection closes with `session_ended`.
- [x] AC7: No frame, also no heartbeat, leaves after the idle or the absolute deadline. The connection closes at the deadline. Activity in another tab re-arms the timer.
- [x] AC8: Sign-out and suspension close the connections. A lost `session_ended` closes through the reconciliation within 5 seconds, and at once through a `LISTEN` reconnect.
- [x] AC9: Live traffic never changes `last_user_activity_at`, also with the marker on the handshake. The inventory registers `/api/v1/live` as `background` and finds a WebSocket route without that class.
- [x] AC10: `purge_ended_sessions()` deletes ended sessions and keeps valid ones, as the runtime role. `run_purges()` runs it at start-up and every hour. A failed run does not stop the timer.
- [x] AC11: The live log lines hold no cookie, session token or CSRF token. The summary line has its fields. `CHANGELOG.md`, the log entry, the test plan and this PR draft describe the change.

## Validation
- All commands ran with a private environment: `UV_PROJECT_ENVIRONMENT=/dev/shm/p027/venv uv sync --locked`, then `uv run --no-sync` for every Python tool. The shared `.venv` did not change.
- `make lint` commands: ruff check, ruff format check, mypy (243 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
- `make test` commands:
  - pytest: 3,029 passed, 1 xfailed (the known packet 035 gap), 0 skipped. Docker ran every testcontainers test.
  - One failure in the last full run: `test_search_plans.py::test_prefixed_terms_use_the_unique_index[P-1000104-...-contributor]`. The PostgreSQL planner chose another plan once. This packet does not touch search. The file passed 3 runs alone, and the test passed in the earlier full run.
  - Vitest: 506 passed in 25 files. The web build and the no-eval check pass.
- `make security` commands: Bandit, pip-audit (no known vulnerabilities, with `websockets` 17.4), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
- `make precommit` commands: ruff and ruff-format hooks pass.
- `.github/scripts/validate_pr.py` passes on this PR draft.
- Test first: the new test files ran against the code of `main` (`62180cc`) in a `git archive` copy. Ten files stop at collection with `ImportError` (`pm.live.connection`, `pm.live.registry` and the other new modules). `test_live_dependency.py` (2 tests) and `test_entrypoint_limits_websocket_messages` fail. No new test passes on `main`.
- The back-pressure test passed three runs in a row.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - Auth: the handshake uses the API session (AC-27 rule 1), the `Origin` check and the `hello` CSRF token (DEC-45.5). One refused form for every auth reason.
  - Session end: the session row lock orders every send against a sign-out or a suspension. The timer, the guard, the signals and the reconciliation close the connection at every session end.
  - Input: 16 KiB and 20 messages per second, text only, one known message type.
  - Secrets: no token in the URL or in a log line. The expected CSRF token lives only until `hello`.
  - Data exposure: frames hold no data yet. Close reasons are fixed values.
  - Privileges: no new grant.
  - Dependency: one new pinned package with no dependencies. Dependabot (`uv`) and `pip-audit` cover it.
  - Availability: the bounded hand-off limits the lock time of one stalled client. The total writer wait under contention stays the packet 033 measurement (DEC-37.15).

## Open Risks
- The abort uses an internal attribute of the Uvicorn protocol to reach the transport. A Uvicorn update can break it. The back-pressure test finds this.
- `connection.closed` as a close frame is a New reading of spec 025. Packet 029 reads the close code.
- Uvicorn sends its own WebSocket pings every 20 seconds. They carry no data and do not pass through the writer.

## Follow-ups
- ARCHITECTURE.md 6.1, 6.4 and 6.8: the wording in spec 027, "Follow-ups".
- Packet 028: subscriptions, the check before send inside `hand_off()`, the subscription limit and the fail-closed rule.
- Packet 029: the client reads the close code and calls `GET /api/v1/me` after `403` or 4001.
- Packet 031 merges with this packet: both add a call to `run_purges()` and a route to the inventory.
