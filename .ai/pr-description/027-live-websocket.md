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
  - `session_ended` closes the connections of that session. `disclosure_changed` and each `LISTEN` connect start the reconciliation at once. The reconciliation also runs every 3 seconds, and its query has 1 second.
- `purge_ended_sessions()` in `pm.auth.sessions` deletes revoked sessions, sessions of suspended users and sessions past either deadline. `run_purges()` calls it once each hour, after the outbox purge and the notification purge.
- A summary log line every 60 seconds. It holds connections, hand-offs, frames and closures, the hub state, the outbox lag, the outbox lock wait and the last periodic runs.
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
- [x] AC4: One READ COMMITTED hand-off sets the backstop and locks `disclosure_revision`, then the session row. It sends at most 50 frames or 256 KiB within the send deadline. After a stall past either deadline, no frame reaches the transport. A failed session step closes with `session_ended`. A failed commit closes with `unavailable`.
- [x] AC5: With a real Uvicorn server and a client that stops reading, `logout()` and `bump_disclosure_revision()` each commit within 2 seconds. The connection aborts as `slow_client`. `pg_locks` then shows no lock of the writer.
- [x] AC6: A concurrent sign-out and hand-off are ordered in both orders, and the connection closes with `session_ended`.
- [x] AC7: No frame, also no heartbeat, leaves after the idle or the absolute deadline. The connection closes at the deadline. Activity in another tab re-arms the timer.
- [x] AC8: Sign-out and suspension close the connections. A lost `session_ended` closes through the reconciliation within 5 seconds. A `LISTEN` reconnect starts the reconciliation at once.
- [x] AC9: Live traffic never changes `last_user_activity_at`, also with the marker on the handshake. The inventory registers `/api/v1/live` as `background` and finds a WebSocket route without that class.
- [x] AC10: `purge_ended_sessions()` deletes ended sessions and keeps valid ones, as the runtime role. `run_purges()` runs it at start-up and every hour. A failed run does not stop the timer.
- [x] AC11: The live log lines hold no cookie, session token or CSRF token. The summary line has its fields. `CHANGELOG.md`, the log entry, the test plan and this PR draft describe the change.

## Validation
- All commands ran with a private environment: `UV_PROJECT_ENVIRONMENT=/dev/shm/p027/venv uv sync --locked`, then `uv run --no-sync` for every Python tool. The shared `.venv` did not change.
- Round 4 results, on the tip of this branch (after the merge of `origin/main`):
  - `make lint` commands: ruff check, ruff format check, mypy (253 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
  - pytest: 3,085 passed, 0 skipped, no xfail. Packet 041 closed the gap that was the xfail. Docker ran every testcontainers test.
  - Vitest: 506 passed in 25 files. The web build and the no-eval check pass.
  - `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
  - `make precommit` commands: the ruff and ruff-format hooks pass.
  - `.github/scripts/validate_pr.py` passes on this PR draft.
- Round 3 results:
  - `make lint` commands: ruff check, ruff format check, mypy (250 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
  - pytest: 3,065 passed, 1 xfailed (the known packet 035 gap), 0 skipped. Docker ran every testcontainers test.
  - Vitest: 506 passed in 25 files. The web build and the no-eval check pass.
  - `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
  - `make precommit` commands: the ruff and ruff-format hooks pass.
  - `.github/scripts/validate_pr.py` passes on this PR draft.
- Round 2 results: 3,053 passed, 1 xfailed, 0 skipped, and every other check passed.
- Round 1 note: one full run had a planner flake in `test_search_plans.py`. It did not come back in round 2.
- Baseline check (round 1, not a fault check): the new test files ran against the code of `main` (`62180cc`) in a `git archive` copy. Ten files stopped at collection with `ImportError`, and three tests failed. This shows only that the tests need the new code.
- Fault checks (round 2): each fault of findings 1 to 5 went into the working tree, and the matching tests failed. Then the file came back from a copy, and `git status` was clean. The test plan, "Test-first evidence", lists each fault and each failing test:
  - finding 1, the round 1 send budget: 2 of the 5 send-deadline tests fail. With no deadline check before the write: 3 of 5 fail
  - finding 2, registry and timer after `hello`: all 3 hello-wait tests fail
  - finding 3, no log filter: the handshake log test fails
  - finding 4, the round 1 parser: the surrogate case of `test_hostile_hello`, the direct deep-nesting test and 5 of 6 alphabet cases fail
  - finding 5, an abort that does nothing: `test_stalled_client` fails.
- The back-pressure test passed three runs in a row.

## Merge with main after #75
- Merge with main after #75: `chore: merge main into the live websocket branch (packet 027)` brings in packet 031, the notification inbox.
- Four files conflicted. Each resolution keeps both behaviours:
  - `api/src/pm/main.py`: the app includes the notifications router and the live router.
  - `api/tests/test_route_protection.py`: one test asserts the unread count and `/api/v1/live` as background. The adversarial WebSocket test stays a separate test.
  - `api/src/pm/live/purge.py`: the notification purge is one more `_run_purge` step, in its own transaction.
  - `log/changelog-2026-12-10.md`: main's entries come first, then the entries of packet 027, each once.
- The notification purge keeps main's rows, its 90-day retention and its INFO line with the deleted rows and the inbox events.
- `LiveStats` records the notification purge as `notification_purge`. The step runs after the outbox purge and before the ended-session purge.
- One main test changed: `test_timer_runs_with_the_outbox_purge` calls `run_purges()` with the packet 027 arguments. Its assertions did not change.
- Results on the merge, with `UV_NO_SYNC=1` and the shared `.venv` unchanged:
  - `make lint` commands: ruff check, ruff format check, mypy (265 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
  - pytest: 3,140 passed, 0 skipped, no xfail. Docker ran every testcontainers test.
  - Vitest: 546 passed in 26 files. The web build and the no-eval check pass.
  - `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
  - `make precommit` commands: the ruff and ruff-format hooks pass.
  - `.github/scripts/validate_pr.py` passes on this PR draft.

## Hand fix after round 4 (David PM-54 A)
- Codex review of `3e817c1`, finding 1: AC8 in the spec now says that a `LISTEN` reconnect starts the reconciliation. It no longer says that the closure comes before the catch-up read. This summary now gives the 3-second cadence. Only docs changed.

## Round 4 (Codex review of `ac338e0`, David PM-52 A, last round)
- Merge: `chore: merge origin/main into packet 027` brings in packets 040 and 041. The log of 2026-12-10 conflicted. It keeps main's entries first, then packet 027's, each once. No other file conflicted. Before the fixes, the full suite passed on the merged branch: 3,079 tests, 0 skipped.
- Finding 1 (`registry.py`, PM-52 A): the session check runs every 3 seconds, and its query has 1 second. With the 1-second close frame, a lost sign-out closes within 5 seconds (ADR-0009). A query that does not answer in time, or fails, closes every covered connection with `unavailable`.
- Finding 2 (`connection.py`, `cleanup.py`): the socket closes first. A cancelled hand-off or session read goes to a supervised cleanup, which ends the query and discards the database connection afterwards. The timer bound does not wait for the cancel.
- Finding 3 (`router.py`): the route keeps the connection in the registry until the Uvicorn transport closes, up to Uvicorn's 10-second wait for the acknowledgement.
- Codex finding 2 (the hook order, wording only): the spec no longer says that the session check runs first. A Follow-up asks packet 028 to order it.
- STE: the PR draft sentence of 36 words is split.
- Not changed, recorded under "Open Risks": Codex findings 4, 9 and 10, and the total closure timing under load. Finding 5 is not valid. Finding 6 stays a question for David.
- Test first (Codex finding 11): each round 4 test failed on the merged branch before its fix and passes after it:
  - finding 1: the lost sign-out closed after 5.47 seconds. The unanswered session query closed nothing.
  - finding 2: the socket closed 6.0, 7.0 and about 7 seconds after the deadline, because it waited for the query cancel.
  - finding 3: a second client got in while the first transport was still open.

## Round 3 (Codex review of `ee4e3ef`)
- Finding 1 (`connection.py`): a close request cancels a running hand-off, also in a wait for the pool or a row lock. Then psycopg cancels the query, and SQLAlchemy discards the connection. So no transaction or lock stays. The writer counts each frame when the socket takes it.
- Finding 2 (`handoff.py`): after the wait on the socket, the writer checks for a close request with the deadlines. The code from that check to the transport write is synchronous. The spec records this boundary, and Uvicorn is not patched.
- Finding 3 (`api/src/pm/common/app_logging.py`): `create_app()` sets the `pm` logger to INFO and adds one stderr handler when no handler exists. The summary line and the connection records now reach the output of the deployed command.
- Finding 4 (`hub.py`, `registry.py`): the listen hooks run before the catch-up read. The reconciliation runs every 5 seconds from the start of each run. The spec states the bound: the cadence plus one query. Round 4 replaces this bound with 5 seconds.
- Finding 5: a close frame that times out records `slow_client` in the log and the summary.
- Finding 6: only the connection keeps the expected CSRF token, and it hands the token to the `hello` check. No reference stays after the exchange.
- Finding 7: the socket tests run at the deployed `--ws-max-size 16384`. At that limit the client gets 1009 with `frame exceeds limit of 16384 bytes`. The spec close table and AC3 say so.
- Generalising check: the deadline timer read now has a 1-second bound, then `unavailable`. The spec lists every wait of a connection and how a close request ends it. Every live logger is under `pm`, so it reaches the deployed output at INFO.
- Not changed: one frame of more than 256 KiB still goes alone in one transaction. David decides this (Codex finding 5).
- Test first (finding 9): each round 3 test failed against `ee4e3ef` before its fix and passes after it:
  - finding 1: `test_close_cancels_a_lock_wait` and `test_close_cancels_a_pool_wait` failed (no close while the database waited)
  - generalising check: `test_timer_read_is_bounded` failed (no close while the pool was held)
  - finding 2: `test_close_during_socket_wait` failed (one frame written)
  - finding 3: `test_live_records_reach_deployed_output` failed (no summary line on stderr)
  - finding 4: `test_listen_hook_before_catch_up` failed (the hook ran after 3,000 events), `test_fixed_cadence` failed (gaps of 1.4 seconds)
  - finding 5: `test_close_frame_timeout_is_slow_client` failed (`session_ended`)
  - finding 6: `test_token_dropped_after_hello` (2 cases) failed
  - finding 7: `test_hello_too_big` failed at the deployed limit with the library reason. The test and the spec now state it, with no code change.

## Round 2 (Codex review of `e6c25f2`)
- Finding 1, the send budget (`api/src/pm/live/handoff.py`):
  - The send deadline now starts at the clock reading before the session step, the same reading as the guard.
  - For each frame: check both deadlines, wait for Uvicorn's `writable` event under both deadlines, check both again, then write.
  - Uvicorn's sans-I/O `send()` yields only at `writable.wait()`, before the write, and Starlette adds no yield. So no frame reaches the transport after a deadline.
  - A deadline that passes with no wait on the socket commits the frames that went out and retries the rest in a new transaction.
- Finding 2, the `hello` wait (`router.py`, `connection.py`): the registry holds the connection from the upgrade, and the deadline timer starts there. A close request ends the `hello` wait.
- Finding 3, handshake log records (`api/src/pm/live/handshake_log.py`): a filter on `uvicorn.error`, installed by `create_app()`, cuts the path argument at the first `?`.
- Finding 4, hostile `hello` input (`protocol.py`): `RecursionError` from the parser and a token outside the base64url alphabet are protocol errors.
- Finding 5: `test_stalled_client` also waits for the Uvicorn protocol to lose its transport while the client reads nothing.
- Finding 6: "Validation" now separates the baseline check from the fault checks.
- Generalising check: refer to the Hermes summary and the log entry of 2026-12-10.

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
- The abort and the wait on the socket use internal attributes of the Uvicorn protocol (`transport` and `writable`). A Uvicorn update can break them. The back-pressure and send-deadline tests find this.
- A session step that always takes more than 1 second gives one new transaction after another, with no frame sent. No frame leaves late. Packet 033 measures the waits.
- A pool that stays full for more than 1 second closes connections with `unavailable` at their next timer read. The client reconnects.
- One frame of more than 256 KiB goes alone in one transaction. David decides this rule (Codex round 3, finding 5).
- `connection.closed` as a close frame is a New reading of spec 025. Packet 029 reads the close code.
- Uvicorn sends its own WebSocket pings every 20 seconds. They carry no data and do not pass through the writer.
- Total closure timing under load is measured by packet 033. The 5 s session check, the deadline checks after the socket-ready wait and the fail-closed rule are the controls.
- Codex round 4, finding 4: no deadline check follows the step in which Uvicorn encodes the frame. This is best effort. The check after the socket-ready wait is the real control, and the encode step is synchronous.
- Codex round 4, finding 9: `api/tests/test_live_handoff.py:148` orders the hand-off first with a gate in `send()`. It does not wait for the lock of the session step itself.
- Codex round 4, finding 10: `api/src/pm/live/runtime.py:38`, the summary line waits for the outbox lag query. A slow query delays the line only.
- A failed or slow session query closes every covered connection with `unavailable`. Clients reconnect, and the handshake checks the session again.
- Codex round 4 review, finding 2: when the 15-second wait for the transport close runs out, the route releases the process slot. Uvicorn can still hold the socket for a short time.

## Follow-ups
- Codex round 4 review, finding 3: the suspension test can pass on the periodic check alone. A stronger test blocks the periodic check and proves that the suspension signal closes the connection.
- Packet 028: after a `LISTEN` reconnect, wait for the session query and the close requests before the backlog read. Test a real reconnect with an ended session and a backlog that waits.
- ARCHITECTURE.md 6.1, 6.4 and 6.8: the wording in spec 027, "Follow-ups".
- Packet 028: subscriptions, the check before send inside `hand_off()`, the subscription limit and the fail-closed rule.
- Packet 029: the client reads the close code and calls `GET /api/v1/me` after `403` or 4001.
