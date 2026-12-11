# Build the WebSocket endpoint and the session rules

**Spec file:** `docs/specs/027-live-websocket.md`  
**Spec slug:** live-websocket  
**Status:** Draft  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-10

## Problem statement
- DEC-45 (07-decision-register, section 5.24) approves the live updates design of spec 025 ("all A", David Tidey, 2026-12-08). ADR-0009 (Accepted) records the transport and publishing choice.
- Packet 026 built the outbox, the signals and the hub core. The hub has no client transport yet.
- Packet 027 is the second build packet (spec 025, "Build plan", 027). It adds the client-facing transport and the session rules on top of the hub:
  - the WebSocket endpoint `/api/v1/live`, its handshake and its protocol frames
  - one writer task for each connection, with a bounded queue and a bounded hand-off
  - closure at the session deadlines, at sign-out and at suspension, also when a `NOTIFY` is lost
  - the hourly purge of ended sessions and the summary log line.
- Expected outcome:
  - A browser tab with a valid session opens one live connection. The connection gets a heartbeat every 25 seconds.
  - No frame leaves after the session ends. The connection closes at the end, without the next event.
  - A client that stops reading cannot hold the session or disclosure locks longer than the send deadline.
  - Live traffic never refreshes the idle clock.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-45.1 | C | 07-decision-register.md, section 5.24 | The WebSocket endpoint `/api/v1/live` in the API process |
| DEC-45.2 | C | 07-decision-register.md, section 5.24 | The pinned runtime dependency `websockets==17.4` |
| DEC-45.5 | C | 07-decision-register.md, ARCHITECTURE.md 6.1 | The `Origin` check and the CSRF token in the first `hello` message |
| DEC-45.8 | C | 07-decision-register.md, ARCHITECTURE.md 4.3 item 7, 6.3, 6.4 | Closure on `session_ended`, the 5-second reconciliation, the re-examination after a `LISTEN` reconnect, the deadline timer, the delivery guard and the session row lock |
| DEC-45.12 | C | 07-decision-register.md, ARCHITECTURE.md 6.8 | The P limits of 6.8 and the hand-off bounds of spec 025 section d2, as start values |
| DEC-45.13 | C | 07-decision-register.md | One summary log line every 60 seconds |
| DEC-45.17 | C | 07-decision-register.md | The API runs the purge of ended sessions at start-up and every hour |
| DEC-37.14 | C | 07-decision-register.md, ARCHITECTURE.md 6.3 | READ COMMITTED. The writer confirms its session immediately before the hand-off. A failed commit after a hand-off closes the connection |
| DEC-37.15 | C | 07-decision-register.md | The bounded hand-off covers one stalled send only. Packet 033 measures the total wait |
| DEC-28.6 | C | 07-decision-register.md, ARCHITECTURE.md 6.7, 12.1 | One API process holds every connection in memory |
| RT-05 | C | 01-work-management.md | Live traffic never refreshes the idle clock |
| SES-01 items 4, 7 and 10 | C | 04-non-functional-and-operations.md, ARCHITECTURE.md 4.3 | The endpoint is `background`. The hub closes at either deadline and re-reads the session first. No token in a log |
| AC-27 rules 1, 21, 22 and 23 | C | 03-access-control.md, section 2.5 | Refuse an invalid session. Close at the deadlines, at sign-out and at suspension. No live traffic is user activity |
| AC-27 rule 24 | C | 03-access-control.md, section 2.5 | A frame handed to the network before the end commits is the accepted boundary |
| OPS-04 | C | 04-non-functional-and-operations.md | The live log lines hold identifiers and reasons only |
| AT-133 (session part) | C / P | 06-delivery-and-acceptance.md | The purge of ended sessions runs at start-up and every hour |
| OI-13 | O | 07-decision-register.md | Stays open. No new database connection: the hand-off uses the existing pool |

AT mapping (spec 025, "Acceptance mapping"):
- AT-89 (C): closure at the idle deadline, the absolute deadline, sign-out and suspension, with a concurrent sign-out case.
- AT-66 (C), server part: live traffic does not refresh the idle clock, and the session still reaches its idle deadline.
- AT-35 (C / P), live background traffic part: a live connection does not keep an inactive session alive.
- AT-134 (C), live traffic part: activity in another tab extends the connection. The live endpoint never extends the session, also with the user-action marker.
- AT-129 (C), live log part: no live log line holds the cookie, the session token or the CSRF token.
- AT-133 (C / P), session-purge part: refer to the table above.

## Sources
- Spec 025, these sections:
  - section a (transport), section b (control frames)
  - section d2 (session end and the hand-off), section g (RT-05 and the session rules)
  - section h (limits and operations), section i (failure modes)
  - "Build plan" 026, 027 and 028, "Acceptance mapping", "Risks and open items" and "Security considerations".
- Spec 026, "Follow-ups" for packet 027.
- ARCHITECTURE.md 4.3 (items 4, 7 and 10), 6.1, 6.3, 6.4, 6.8 and 12.1, as DEC-45 revised them.

## Scope
In scope:
- The pinned dependency `websockets==17.4` in `pyproject.toml` and `uv.lock`.
- The endpoint `/api/v1/live`: the subprotocol, the `Origin` check, the session check, the `hello` token check and the refused-handshake form.
- The connection: the writer task, the bounded queue, the heartbeat, the incoming message limits and the connection limits.
- The bounded hand-off: the session row lock, the send deadline, the batch budget, the cancellation, the database backstop and the delivery guard.
- The deadline timer for each connection.
- Closure on `session_ended`, on `disclosure_changed`, after each `LISTEN` reconnect and by the 5-second reconciliation.
- The hourly purge of ended sessions.
- The activity-class inventory entry of the route and the summary log line.
- `--ws-max-size 16384` on the Uvicorn command in `deploy/app/entrypoint.sh`.
- Tests on PostgreSQL 17 in testcontainers, with a real Uvicorn server and a real WebSocket client.
- `CHANGELOG.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Packet 028: subscriptions and topics, the per-recipient access check, `view.refetch`, `subscription.closed` and the fail-closed rule of ARCHITECTURE.md 6.4.
- Packet 029: the web client. Packet 031: notifications and the notification purge. Packet 032: polling. Packet 033: the measurements.
- A migration. `FOR SHARE` on `session` uses the existing UPDATE grant.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/` and `.github/`. Refer to "Follow-ups".

## Assumptions
- The client sends JSON text messages. The server sends JSON text frames. Each message is an object with a `type` key.
- The hub gives `session_ended` and `disclosure_changed` to its receivers (packet 026). The registry is one receiver.
- Packet 031 runs in parallel. It adds a call to the hourly timer and one route to the inventory. The packet that merges second keeps both.

## Proposed behavior / API
### Public interface
- Route: `/api/v1/live`, a WebSocket route. Activity class `background` (SES-01 item 4).
- New modules in `pm.live`:
  - `protocol`: the subprotocol, the frames, the close reasons, the message limits and `MessageGate`.
  - `handoff`: `hand_off()`, the hand-off transaction.
  - `connection`: `LiveConnection`, the writer, the reader and the deadline timer of one connection.
  - `registry`: `LiveRegistry`, the open connections, the limits, the hub receiver and the reconciliation.
  - `stats`: `LiveStats`, the outbox lock waits and the summary log line.
  - `router`: the endpoint and the handshake.
- `pm.auth.sessions`:
  - `lock_session()`: the locking form of `check_session()`.
  - `session_time_left()`: the time left until the earlier deadline, for the timer.
  - `valid_session_ids()`: the reconciliation query.
  - `purge_ended_sessions()`: the purge of ended sessions.
- `pm.auth.csrf.origin_allowed()`: the `Origin` comparison of `request_allowed()`, now public.
- `pm.auth.dependencies`: the activity-class inventory also covers WebSocket routes under `/api/v1`.
- `pm.live.hub.LiveHub`: `add_listen_hook()` and `lag_seconds()`.
- `pm.live.purge.run_purges(engine, limits, stats)`: also runs the purge of ended sessions.

### Handshake (spec 025 section a, DEC-45.5)
The server examines the handshake in this order:
1. Process limit (P, ARCHITECTURE.md 6.8): with 1,000 open or waiting connections, the server refuses with `503` and `Retry-After: 1`. This check runs before any session check, so it discloses nothing about the session.
2. `Origin`: exactly one header, equal to the service origin in canonical form. The comparison is the one of `CsrfMiddleware` (New, spec 025 section a item 2).
3. Subprotocol: the client offers `pm.live.v1` (New, spec 025 section a). The server accepts only this value.
4. Session (C, AC-27 rule 1): the `__Host-session` cookie, hashed, passes `check_session()`. An expired or revoked session, or a suspended user, fails.

Steps 2 to 4 have one refused form (New, spec 025 section a item 4): HTTP `403` with an empty body. The client cannot tell a wrong origin from an ended session. The client then calls `GET /api/v1/me`.

After step 4, the server accepts the connection with the subprotocol `pm.live.v1`.
- At the upgrade, the registry holds the connection by session, and its deadline timer starts (round 2, finding 2). So the session limit, the session end signals, the reconciliation and the deadlines apply during the `hello` wait too.
- A close request during the `hello` wait ends the wait at once. The close frame carries the reason, and no other frame leaves.
- The first client message must be `{"type": "hello", "csrf_token": "<token>"}` within 5 seconds.
- The token must equal `csrf_token()` of the session cookie (constant-time comparison).
- A wrong token, another message or no message within 5 seconds closes the connection with the close reason `protocol`.
- The token must be URL-safe base64, at most 130 ASCII characters. Another token is a protocol error before the comparison (round 2, finding 4).
- A parser `RecursionError` is a protocol error. On Python 3.14.10, nesting that fits in 16 KiB parses without one. The check stays as a safeguard.
- The handshake never calls `refresh_activity()` (C, RT-05, SES-01 item 4). No token travels in the URL (C, SES-01 item 10).

### Frames and close reasons (spec 025 section b)
- Server frames in this packet: `{"type": "heartbeat"}`. The other frame types of section b come with packet 028.
- `connection.closed {reason}` is the WebSocket close frame (New, packet 027). The close code and the reason text carry the reason. A close frame holds no data beyond the reason, so the delivery guard does not stop it.

| Reason | Close code | When |
|---|---|---|
| `session_ended` | 4001 | The session ended: sign-out, revocation, suspension, a deadline, or a failed session step |
| `unavailable` | 4002 | The hand-off or the timer cannot read PostgreSQL, or a commit after a hand-off fails (DEC-37.14) |
| `connection_limit` | 4003 | An eleventh connection of the same session opened. The oldest connection closes |
| `protocol` | 1008 | No `hello` within 5 seconds, a wrong token, a binary message, malformed JSON or an unknown message type |
| `rate_limit` | 1008 | More than 20 messages in one second |
| `message_too_big` | 1009 | A message of more than 16 KiB, when the server limit is higher. At the deployed `--ws-max-size 16384`, Uvicorn closes first with 1009 and the reason `frame exceeds limit of 16384 bytes` |
| `slow_client` | none | The connection aborts without a closing handshake |

- In this packet, every client message after `hello` is an unknown message type. Packet 028 adds `subscribe` and `unsubscribe`.
- A close frame has the same 1-second send deadline as a hand-off. When it passes, the connection aborts. The log line and the summary then record `slow_client`, not the first reason (round 3, finding 5).

### Limits (P, ARCHITECTURE.md 6.8, DEC-45.12)

| Limit | Value | When exceeded |
|---|---|---|
| Connections per session | 10 | The oldest connection of the session closes with `connection_limit`. Connections that wait for `hello` count |
| Connections per API process | 1,000 | `503` with `Retry-After: 1`. Connections that wait for `hello` count. A closed connection counts until its transport closes (round 4) |
| Incoming message size | 16 KiB | Uvicorn has `--ws-max-size 16384` and closes first, with 1009 and the reason of the `websockets` library. A message of exactly 16 KiB passes. The application check (`message_too_big`) applies to a server with a higher limit (round 3, finding 7) |
| Incoming message rate | 20 per second | Close with `rate_limit` |
| Outbound queue | 500 frames or 1 MiB | The connection aborts as `slow_client` |
| Hand-off send deadline | 1 second from the clock reading before the session step | A wait on the socket past it: rollback, then abort as `slow_client` |
| Hand-off batch budget | 50 frames or 256 KiB | The next transaction sends the remaining frames |
| Heartbeat | every 25 seconds | - |

The subscription limit (50 for each connection) comes with the subscriptions in packet 028.

### Writer task and hand-off (spec 025 sections d2 and g, ARCHITECTURE.md 6.3)
Each connection has one writer task. The writer is the only task that sends to the socket (spec 025 section d2 item 5). The heartbeat goes into the queue like every other frame.

One hand-off transaction, READ COMMITTED (C, DEC-37.14), does these steps in order:
1. `SET LOCAL idle_in_transaction_session_timeout = '2s'` (database backstop).
2. `lock_disclosure_revision(exclusive=False)`: the `disclosure_revision` row `FOR SHARE` (C, DEC-29.3).
3. `lock_session()`: the session row with the `_valid()` conditions, `FOR SHARE OF session`. It returns the seconds left until the earlier deadline, measured with `clock_timestamp()`. No row: the hand-off rolls back and the connection closes with `session_ended`.
4. Send phase. The writer sends at most 50 frames or 256 KiB.
   - The writer reads its monotonic clock before step 3. The send deadline is that reading plus 1 second (round 2, finding 1). So an event loop stall after step 3 uses up the budget and gets no new one.
   - Delivery guard: the guard is the same clock reading plus the time left of step 3. So the guard ends no later than the real deadline.
   - For each frame, in order: check both deadlines, wait until the socket can take bytes, check both deadlines again, then write.
   - The wait on the socket has both deadlines as its bound (`asyncio.timeout_at()`).
5. Commit. A failed commit closes the connection with `unavailable` (DEC-37.14).

The send path of Uvicorn (round 2, finding 1). Uvicorn selects its sans-I/O protocol for `websockets==17.4`.
- Its `send()` yields at one place only: `await self.writable.wait()`, before it writes to the transport. Then it writes at once. It has no drain step and no lock.
- Starlette's `WebSocket.send()` and the middleware between them add no yield.
- So the writer waits for that `writable` event itself, under the deadlines. After the second check, `send()` writes without a yield, and no frame reaches the transport after a deadline.
- Without the Uvicorn protocol, the deadlines still bound each send.
- After the wait, the writer also checks for a close request (round 3, finding 2). From that check to the transport write, the code is synchronous, so no other task can run there. Uvicorn encodes and compresses the frame in that part, and the guard clock already starts before the session step.

Cancellation (round 3, finding 1). A close request cancels a running hand-off, in every wait: the pool, the row locks, the socket and the commit.
- psycopg then sends a cancel request for the running query and raises the cancel. SQLAlchemy treats it as an exit exception and discards the database connection.
- So the transaction ends, PostgreSQL frees its locks, and no connection goes back to the pool in a transaction.
- The writer counts each frame when the socket takes it. A cancel therefore keeps the count of the frames that left.
- The socket closes first (round 4, finding 2). The psycopg driver can need up to 10 seconds to end a cancelled query. It sends a cancel request (up to 5 seconds), then it waits again (up to 5 seconds).
- So the writer does not wait for the cancelled hand-off. A supervised cleanup (`pm.live.cleanup`) keeps the task until psycopg and SQLAlchemy end it, and the writer sends the close frame at once.
- After `cancel()`, the hand-off sends no more frames. The API lifespan waits for the cleanup at shutdown, at most 11 seconds.

Outcomes:
- The send deadline passes during a wait on the socket: the writer rolls back, which releases both locks. Then it aborts the transport without a close frame. The log reason is `slow_client`.
- The send deadline passes with no wait on the socket, for example after an event loop stall. The frames that went out before it stay sent. The transaction commits, and the next transaction takes the rest, with a new session step.
- The stall outlasts the database backstop: PostgreSQL ends the transaction. No frame goes out after the stall, and the failed commit closes the connection with `unavailable`.
- The guard passes: the writer rolls back and closes with `session_ended`.
- A database error in steps 1 to 3: the writer rolls back and closes with `unavailable`.
- The client disconnected during a send: the writer rolls back and ends.

Abort: Uvicorn gives the ASGI application no abort message. The writer reaches the `asyncio` transport through the `receive` callable of the Uvicorn protocol and calls `transport.abort()`. When this is not possible, the application returns without a close frame, and Uvicorn closes the transport.

Queue: the outbound queue holds at most 500 frames or 1 MiB. A frame that does not fit aborts the connection as `slow_client`. A second heartbeat does not go into a queue that already holds one. `LiveConnection.enqueue()` is the interface for packet 028 and for the tests.

### Deadline timer (spec 025 section g)
- At start and after each wait, the timer reads `session_time_left()` with database time. Then it waits until that time passes.
- Each read has a bound of 1 second. A read that waits longer, for example for a full pool, closes the connection with `unavailable` (round 3).
- A valid session re-arms the timer, because another tab can extend the idle clock (C, SES-01 item 7).
- An ended session closes the connection with `session_ended`. The writer drops its queued frames.
- The idle deadline is `last_user_activity_at` plus the idle limit plus 30 seconds (`IDLE_TOLERANCE`). The absolute deadline is `absolute_expires_at`, with no tolerance (C, SES-01, DEC-09).
- A database error closes the connection with `unavailable`.

### Session end signals (spec 025 section d2, DEC-45.8)
- `session_ended` with a session ID: the registry closes every connection of that session with `session_ended`.
- `disclosure_changed`: the registry runs the reconciliation at once. A suspension revokes the sessions in the same transaction, so the reconciliation closes the user's connections.
- After every `LISTEN` connect and reconnect, the hub calls its listen hooks as soon as `LISTEN` succeeds (round 3, finding 4). The hooks come before the catch-up read of the outbox.
- A hook only sets an event. The reconciliation runs in another task, so its query can run after the catch-up read starts (round 4, correction of the round 3 text).
- Packet 027 sends no event frames, so no frame can leave before the check. Packet 028 must order this: refer to "Follow-ups".
- The reconciliation runs every 3 seconds, measured from the start of each run (round 4, finding 1, David, PM-52 A). A signal or a listen hook starts a run at once. It is one `SELECT` of the valid session IDs among the sessions of the open connections. It closes the connections of each other session with `session_ended`.
- The query of the reconciliation has a limit of 1 second. When it does not answer in time, or fails, the check fails closed. Every connection that it covers closes with `unavailable`.
- The cancelled query ends in the supervised cleanup. The check does not wait for it.
- The bound for a lost `session_ended` is 5 seconds (ADR-0009): one cadence (3 seconds), one query limit (1 second) and one close frame (1 second).
- A failed session step at hand-off closes the connection (refer to the hand-off steps).

### Purge of ended sessions (DEC-45.17, AT-133 session part)
- `purge_ended_sessions()` deletes every `session` row that does not meet the `_valid()` conditions. These are revoked rows, rows of suspended users and rows past either deadline. It keeps valid sessions. It returns the number of deleted rows.
- `run_purges()` runs it at start-up and every hour, after the outbox purge, in its own transaction, as the runtime role. A failed run logs the error class and waits for the next run.

### Logs and the summary line (spec 025 section h, OPS-04, DEC-45.13)
- Connection open: connection ID, user ID. Connection close: connection ID, user ID and reason. Refused handshake: the step (`capacity`, `origin`, `subprotocol` or `session`) only.
- Uvicorn logs each WebSocket handshake through the `uvicorn.error` logger at INFO, with the path. `--no-access-log` does not turn this off (round 2, finding 3).
  - `create_app()` adds a filter to that logger. It cuts the path argument of the handshake records at the first `?`.
  - Uvicorn configures its loggers before it calls the application factory, and `dictConfig` keeps logger filters. So the filter stays in place.
- Every 60 seconds, one summary line:
  - open connections, hand-offs, frames sent, frames dropped and closures by reason since the last line
  - whether the hub listens, and the outbox lag: the age in seconds of the oldest outbox row after the hub cursor
  - the outbox lock wait since the last line: the count and the longest wait (measured in `publish()`)
  - the last run of each periodic task: the outbox purge, the purge of ended sessions and the reconciliation.
- "Frames dropped" counts queued frames that the writer drops at closure. Packet 028 adds the frames that the check before send drops.
- No line holds a token, a cookie, a query string or frame content.
- With the deployed command, Uvicorn's default logging configuration sets INFO and a handler only for the `uvicorn` loggers (round 3, finding 3). `create_app()` therefore sets the `pm` logger to INFO and adds one stderr handler.
  - It adds the handler only when neither the `pm` logger nor the root logger has a handler. So a test runner or another logging configuration gets no duplicate records.
  - The handshake filter on `uvicorn.error` stays in place.

Waits of a connection and their end (round 3, generalising check):

| Wait | How a close request or a limit ends it |
|---|---|
| The pool, the row locks and the commit of a hand-off | The close request cancels the hand-off. The socket closes at once, and the supervised cleanup ends the query (round 4) |
| The socket during a hand-off | The close request cancels it. The send deadline and the guard also bound it |
| The writer between hand-offs | The close request wakes it |
| The `hello` message | The close request ends the wait. A limit of 5 seconds also applies |
| A session read of the deadline timer | A bound of 1 second, then `unavailable`. The bound does not wait for the query cancel (round 4) |
| The close frame | A bound of 1 second, then an abort |
| The reader | The end of the connection cancels it |
| The session check of the handshake | No close request can exist before the upgrade. The first timer read after the upgrade closes an ended session |
| The reconciliation query | A limit of 1 second, then every covered connection closes with `unavailable` (round 4, PM-52 A) |
| The transport after the close frame | Uvicorn waits up to 10 seconds for the acknowledgement. The process limit counts the connection until the transport closes (round 4, finding 3) |

### Examples
```text
GET /api/v1/live  Origin: https://pm.localhost:8443  Sec-WebSocket-Protocol: pm.live.v1
                  Cookie: __Host-session=<token>                       -> 101 (pm.live.v1)
client -> {"type": "hello", "csrf_token": "<csrf>"}
server -> {"type": "heartbeat"}                                        every 25 seconds
POST /auth/logout                                                      -> close 4001 session_ended
GET /api/v1/live  Origin: https://evil.example                         -> 403, empty body
```

## Acceptance criteria
- AC1: `pyproject.toml` pins `websockets==17.4` as a runtime dependency. The `uv.lock` change adds only `websockets` 17.4. Uvicorn selects the `websockets` sans-I/O protocol. `make security` passes.
- AC2: These handshakes get one refused form, `403` with an empty body:
  - a wrong or missing `Origin`, or a missing or other subprotocol
  - a missing or invalid session cookie, an expired session or a suspended user.

  A full process gets `503` with `Retry-After`. A valid handshake gets `101` with the subprotocol `pm.live.v1`. A missing, wrong or late `hello` token, and a message other than `hello`, close the connection with `protocol`. Deep nesting and a token outside the base64url alphabet also close with `protocol`, with no traceback.
- AC3: After `hello`, the server sends a heartbeat every 25 seconds through the writer. These limits apply as the "Limits" table states:
  - the incoming message limits (16 KiB, 20 per second) and the outbound queue limit (500 frames or 1 MiB)
  - the per-session limit (10, the oldest closes) and the per-process limit (1,000).

  Connections that wait for `hello` count toward both limits. The process limit also counts a closed connection until its transport closes. At the deployed `--ws-max-size 16384`, a message of more than 16 KiB gets 1009 from Uvicorn with the reason of the `websockets` library.
- AC4: Each hand-off runs in one READ COMMITTED transaction. It sets `idle_in_transaction_session_timeout` to 2 seconds, locks `disclosure_revision` `FOR SHARE`, then the session row `FOR SHARE OF session` with the `_valid()` conditions. It sends at most 50 frames or 256 KiB within a send deadline of 1 second from the clock reading before the session step. After a stall past the send deadline or the session deadline, no frame reaches the transport. A failed session step closes the connection with `session_ended`. A failed commit closes it with `unavailable`.
- AC5: With a real Uvicorn server and a client that stops reading, the server fills the socket buffers. `logout()` and `bump_disclosure_revision()` then each commit within 2 seconds. The connection aborts as `slow_client`. After the abort, `pg_locks` shows no lock of the writer, and the server transport is gone while the client still reads nothing.
- AC6: A concurrent sign-out and hand-off are ordered in both orders. When the sign-out commits first, the hand-off sends no frame and the connection closes with `session_ended`. When the hand-off holds the lock first, the sign-out waits until the hand-off commits, and the connection then closes with `session_ended`.
- AC7: No frame, also no heartbeat, leaves after the idle deadline or after the absolute deadline. The connection closes with `session_ended` at the deadline, without the next event. The absolute case uses no tolerance. Activity in another tab before the idle deadline re-arms the timer, and the connection stays open.
- AC8: Sign-out closes the connections of the session through `session_ended`. A suspension closes the connections of the user. A lost `session_ended` notification closes the connection through the reconciliation within 5 seconds. A reconciliation query that does not answer within 1 second closes every covered connection with `unavailable`. A `LISTEN` reconnect starts the reconciliation at once. The reconciliation query can run after the catch-up read starts. Packet 027 sends no event frames, so no event leaves before the closure. A close request also ends a hand-off that waits for the pool or a row lock. The socket closes without a wait for the query cancel. A sign-out or a deadline during the `hello` wait closes the socket with `session_ended`, and no frame leaves.
- AC9: Live traffic never changes `last_user_activity_at`: not the handshake (also with the user-action marker), not `hello`, not heartbeats. The inventory registers `/api/v1/live` as `background`, and a WebSocket route under `/api/v1` without that class is found.
- AC10: `purge_ended_sessions()` deletes revoked sessions, sessions of suspended users and sessions past either deadline, and keeps valid sessions, as the runtime role. `run_purges()` runs it at start-up and every hour, and a failed run does not stop the timer.
- AC11: The live log lines hold connection IDs, user IDs and reasons only, never the cookie, the session token or the CSRF token. Uvicorn's handshake records hold no query string at the deployed log level. With the deployed command and its default logging, the summary line and the connection records reach stderr. The summary line appears every 60 seconds with the fields of "Logs and the summary line". `CHANGELOG.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact:
  - The handshake uses the same session as the API (AC-27 rule 1). An invalid session, a suspended user, a wrong `Origin` or a wrong subprotocol gets one refused form.
  - The `Origin` check stops cross-site WebSocket hijacking. The `hello` token is the second control, as for HTTP writes (DEC-45.5).
  - The session row lock orders every send against a sign-out and a suspension (spec 025 section d2). The deadline timer, the delivery guard, the signals and the reconciliation close the connection at every session end.
  - No subscription and no event data exist yet. Packet 028 adds the access checks.
- Input handling or injection risk: messages have a size and rate limit. The server accepts only `pm.live.v1` and the `hello` message. All statements use bound values.
- Secrets or credential handling:
  - No token in the URL. The CSRF token travels in the first message, not in a header that proxies log.
  - Only the connection keeps the expected CSRF token, and it hands the token to the `hello` check when the wait starts. After the `hello` exchange no reference stays (round 3, finding 6). No log line holds a token or the cookie.
- Data exposure or privacy impact: frames hold no data in this packet. Close reasons are fixed values.
- Database privileges: no new grant. `FOR SHARE` on `session` and `disclosure_revision` uses the existing UPDATE grants. The purge uses the existing DELETE grant on `session`.
- File system access impact: none.
- Network or external service impact: one more long-lived connection for each browser tab, through the existing Nginx route. No new database connection: hand-offs use the pool.
- Dependency or supply-chain impact: one new pinned runtime package, `websockets==17.4`, with no dependencies of its own (DEC-45.2). Dependabot (the `uv` ecosystem) and `pip-audit` cover it.
- Availability:
  - The bounded hand-off limits the lock time that one stalled client causes. It does not bound the total wait of a writer under contention (C, DEC-37.15). Packet 033 measures it.
  - Every connection holds memory for its queue (at most 1 MiB). The process limit caps the count.

## Edge cases
- An `Origin` of `null`: refused with the `403` form. A second `Origin` header: the `websockets` server protocol refuses it with `400` before the application runs.
- The subprotocol offered with another value first, for example `x, pm.live.v1`: accepted with `pm.live.v1`.
- A `hello` with extra keys, a non-string token or a binary frame: closed with `protocol`.
- A session that ends while the connection waits for `hello`: the signal, the reconciliation or the timer closes it with `session_ended` (round 2).
- A sign-out that commits between the session check of the handshake and the upgrade: its signal can reach the registry before the connection. The first timer read after the upgrade then closes it. Only the `101` answer goes out, never a frame.
- Eleven sockets of one session that never send `hello`: the oldest closes with `connection_limit`.
- A broken IPv6 literal or an invalid port in `Origin`: refused with the `403` form.
- A heartbeat due while a heartbeat is queued: no second heartbeat.
- A sign-out while the writer is in a stalled send: the sign-out waits at most the send deadline. The connection aborts as `slow_client`.
- A close frame to a stalled socket: the connection aborts after 1 second.
- An eleventh connection of one session: the oldest closes with `connection_limit`, the new one stays.
- A deadline that passes between two frames of one batch: the remaining frames stay unsent, and the connection closes with `session_ended`.
- A reconciliation that finds no open connection: no query.
- A purge with no ended session: deletes nothing.

## Test guidance
- AC1 -> `api/tests/test_live_dependency.py`, `make security`
- AC2 -> `api/tests/test_live_handshake.py`, `api/tests/test_live_protocol.py`
- AC3 -> `api/tests/test_live_close_first.py` (the process slot), `api/tests/test_live_limits.py`, `api/tests/test_live_protocol.py`, `api/tests/test_live_hello_wait.py`
- AC4 -> `api/tests/test_live_handoff.py`, `api/tests/test_live_send_deadline.py`, `api/tests/test_live_cancel.py`
- AC5 -> `api/tests/test_live_backpressure.py`
- AC6 -> `api/tests/test_live_handoff.py`
- AC7 -> `api/tests/test_live_deadlines.py`, `api/tests/test_live_send_deadline.py`, `api/tests/test_live_hello_wait.py`
- AC8 -> `api/tests/test_live_session_end.py`, `api/tests/test_live_hello_wait.py`, `api/tests/test_live_cancel.py`, `api/tests/test_live_reconcile.py`, `api/tests/test_live_close_first.py`
- AC9 -> `api/tests/test_live_activity.py`, `api/tests/test_route_protection.py`, `api/tests/test_viewer_team_exposure.py`
- AC10 -> `api/tests/test_session_purge.py`, `api/tests/test_outbox_purge.py`
- AC11 -> `api/tests/test_live_logs.py`, `api/tests/test_live_deployed_logs.py`, `api/tests/test_live_cancel.py`, `tests/test_access_log.py` and review of the documents

## Risks and open items
- Total closure timing under load is measured by packet 033. The 5 s session check, the deadline checks after the socket-ready wait and the fail-closed rule are the controls.
- Codex round 4, finding 4: no deadline check follows the step in which Uvicorn encodes the frame. This is best effort. The check after the socket-ready wait is the real control, and the encode step is synchronous, so no other task runs there.
- Codex round 4, finding 9 (non-blocking): `api/tests/test_live_handoff.py:148`, `test_hand_off_holds_lock_first`, orders the hand-off first with a gate in `send()`. The test does not wait for the lock of the session step itself.
- Codex round 4, finding 10 (non-blocking): `api/src/pm/live/runtime.py:38`, the summary line waits for the outbox lag query. A slow query delays the line, not a connection.
- Open question for David: one frame of more than 256 KiB goes alone in one transaction (Codex round 3, finding 5, round 4, finding 6).
- A pool that stays full for more than 1 second closes connections with `unavailable` at their next timer read. The client reconnects, and the handshake checks the session again.
- `connection.closed` as a close frame (New): spec 025 lists it among the control frames. It also says that the guard stops every control frame after a deadline. A close frame meets both statements. Packet 029 reads the close code.
- The abort reaches the Uvicorn transport through an internal attribute. A Uvicorn update can remove it. The test with a real Uvicorn server finds this.
- Uvicorn sends its own WebSocket pings every 20 seconds (`--ws-ping-interval`). They carry no data and do not pass through the writer.
- The summary line reads the outbox lag with one query every 60 seconds.
- A session step that always takes more than 1 second, for example under lock contention, gives one new transaction after another. No frame leaves late, but the writer makes no progress. Packet 033 measures the waits.
- The writer reads the `writable` event of the Uvicorn protocol, an internal attribute. A Uvicorn update can remove it. The deadlines then still bound each send, but a frame can reach the transport just after a deadline. The send-deadline tests find this.

## Follow-ups
- Packet 028 (Codex round 4, finding 2): after a `LISTEN` reconnect, the hub must wait for the session query and the close requests. Only then does it read a backlog. Packet 028 tests a real reconnect with an ended session and a backlog that waits.
- ARCHITECTURE.md 6.1: "`connection.closed {reason}` is the WebSocket close frame. The close codes are 4001 `session_ended`, 4002 `unavailable` and 4003 `connection_limit`. Protocol errors use 1008 and 1009."
- ARCHITECTURE.md 6.8: "A full process refuses the upgrade with `503` and `Retry-After: 1`. A full outbound queue aborts the connection without a close frame."
- ARCHITECTURE.md 6.4: "`disclosure_changed` and each `LISTEN` reconnect also start the session reconciliation at once."
- ARCHITECTURE.md 3.2: the stack list already names `websockets==17.4` (DEC-45). No change.
- Packet 028: subscriptions, `MessageGate` for `subscribe`, the subscription limit, the check before send inside `hand_off()` and the fail-closed rule.
- Packet 029: the client reads the close code. It calls `GET /api/v1/me` after `403` or 4001.

## Decision log
- 2026-12-10, round 4 (finding 1, David, PM-52 A): the session check runs every 3 seconds with a 1-second query limit and fails closed. Reason: ADR-0009 keeps 5 seconds for a lost sign-out, including the close frame.
- 2026-12-10, round 4 (finding 2): the socket closes before the database cleanup. Reason: psycopg can need 10 seconds to end a cancelled query.
- 2026-12-10, round 4 (finding 3): the route keeps the connection in the registry until the transport closes. Reason: Uvicorn keeps the transport up to 10 seconds after the close frame.
- 2026-12-10, round 4 (finding 5 of Codex): no change. Reason: a guard that stops a few milliseconds early is on the safe side.
- 2026-12-10, round 3 (finding 1): a close request cancels the hand-off task. Reason: a wait on the pool or a row lock must not delay a closure. psycopg and SQLAlchemy end the transaction on a cancel.
- 2026-12-10, round 3 (finding 2): no deadline check after Uvicorn encodes the frame. Reason: that code is synchronous, so no task can run there, and the guard clock starts before the session step.
- 2026-12-10, round 3 (finding 3): `create_app()` configures the `pm` logger. Reason: the deployed command keeps Uvicorn's default logging, which drops INFO records outside the `uvicorn` loggers.
- 2026-12-10, round 3 (finding 4): the listen hooks run before the catch-up read, and the reconciliation has a fixed cadence. Reason: a backlog or a slow query must not delay the closure.
- 2026-12-10, round 3: the timer read has a bound of 1 second. Reason: the same generalising check. A full pool must not delay the closure at a deadline.
- 2026-12-10, round 3: a frame of more than 256 KiB still goes alone in one transaction. David decides this (Codex finding 5).
- 2026-12-10: `connection.closed {reason}` is the WebSocket close frame. Reason: the delivery guard stops every frame after a deadline, but the client still needs the reason.
- 2026-12-10: the writer is the only sender, also of the close frame. Reason: one task for each connection keeps every send under the same deadline (spec 025 section d2 item 5).
- 2026-12-10: a database error in a hand-off closes the connection with `unavailable`. Reason: fail closed. A silent drop of heartbeats leaves the client unsure.
- 2026-12-10: `disclosure_changed` starts the reconciliation. Reason: a suspension revokes the sessions but sends no `session_ended`.
- 2026-12-10: the per-process limit refuses with `503`, not the `403` form. Reason: ARCHITECTURE.md 6.8 (P) names `503`, and the check runs before any session check, so it discloses nothing.
- 2026-12-10, round 2 (Codex, finding 1): the send budget starts at the clock reading before the session step. The writer waits for Uvicorn's `writable` event under the deadlines. Reason: a stall after the session step must not give the frames a new budget.
- 2026-12-10, round 2: a passed send deadline with no wait on the socket commits the frames that went out and retries the rest. Reason: the client did not stall, so `slow_client` is the wrong reason.
- 2026-12-10, round 2 (finding 2): the registry holds the connection from the upgrade. Reason: the session limit and the closure rules must cover the `hello` wait.
- 2026-12-10, round 2 (finding 3): a logger filter, not a change of the Uvicorn command. Reason: the filter keeps the INFO handshake records and removes only the query string.
- 2026-12-10, round 2 (finding 4): the token alphabet check comes before the comparison. Reason: the comparison encodes the token, and an unpaired surrogate cannot be encoded.
- 2026-12-10: the ended-session purge lives in `pm.auth.sessions`. Reason: it uses `_valid()`, and packet 031 changes `pm.live.purge` in parallel.
