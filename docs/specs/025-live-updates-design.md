# Propose the live updates design for Increment 2

**Spec file:** `docs/specs/025-live-updates-design.md`  
**Spec slug:** live-updates-design  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-07

## Summary

This packet is a design packet. It changes no code and no requirement document. It gives one design for the live part of Increment 2 and a build plan in packets. The approver answers the questions in "Decisions for David". These answers approve the design. A later docs packet then records a DEC.

The recommended design in one list:

- Transport: one WebSocket per browser tab at `/api/v1/live`, inside the one API process.
- Events: invalidation-only frames that name a task or a board column and a coarse change type. The client refetches through the existing REST routes.
- Publishing: a transactional outbox row in the same transaction as the write. The live hub in the API process listens on PostgreSQL and reads the outbox directly. There is no worker and no Procrastinate in the live path.
- Access: the check before send of ARCHITECTURE.md 6.3 for every frame, and closure of unreadable subscriptions after an access change.
- Notifications: a new inbox read API, a live unread count and a 60-second polling fallback for the count and an open inbox page.
- Idle clock: live traffic never touches `last_user_activity_at`. A timer for each connection closes it at the session deadline.
- Session end: the hand-off locks the session row, so a sign-out orders against every send. A 5-second reconciliation closes connections when a `NOTIFY` is lost.
- Team change as an access change: AC-25 rule 20 (C) makes a responsible-team change an access change. Main does not bump `disclosure_revision` for it today. The build plan fixes this (Decision 16).
- Replacement gates: four DEC-37 gates name team-board tests at Increment 2 acceptance, and the N-002 gate names AT-106. Team boards are Increment 3. Decision 15 asks to split these gates. Packet 034 runs the AT-108 browser cases.

ADR-0009 (`docs/adr/0009-live-updates.md`, Status Proposed) records the transport and publishing choice.

## Problem statement

- Increment 2 includes the live part (06-delivery-and-acceptance, section 2.3, Increment 2 row):
  - the live board (RT-01, RT-02, RT-07)
  - the open-editor change notice (RT-03)
  - live notifications with the polling fallback (RT-04)
  - live traffic excluded from the idle clock (RT-05)
  - live-event access checks (03-access-control, AC-27).
- The design for this work is spread over many places:
  - ARCHITECTURE.md section 6 (mostly P)
  - DEC-17, DEC-28.6, DEC-29.1, DEC-30.2 and DEC-31.5
  - open item OI-13
  - ADR-0008 (Status Proposed), on which the relay in ARCHITECTURE.md 6.2 depends.
- Main has no live code. Packet 019 writes notification rows, but no route reads them (DEC-42.1).
- Goal: one design that David can approve before any code, and an ordered build plan in small packets.

## How to read the markers

Each design statement has one basis:

- **C (ID)**: a confirmed rule or a selected DEC binds the statement.
- **P (source)**: proposed text in ARCHITECTURE.md or another document. This packet keeps it unless it says otherwise.
- **New**: a proposal of this packet. It has no basis in the documents yet. "Decisions for David" lists each New choice that needs an answer.

## Requirements covered

This packet implements no requirement. It designs the implementation of the rules below. The build packets implement them.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| RT-01 | C | docs/requirements/01-work-management.md | Designs the delivery path within about 1 second |
| RT-02 | C | docs/requirements/01-work-management.md | Designs the board events and the board client behaviour |
| RT-03 | C | docs/requirements/01-work-management.md | Designs the open-editor notice with `If-Match` |
| RT-04 | C | docs/requirements/01-work-management.md | Designs live notifications and the polling fallback |
| RT-05 | C | docs/requirements/01-work-management.md | Designs the idle-clock rule for live traffic |
| RT-06 | C | docs/requirements/01-work-management.md | Confirms that no dashboard topic exists |
| RT-07 | C | docs/requirements/01-work-management.md | Designs the reconnect refetch with no replay |
| NT-01, NT-02, NT-03 | C | docs/requirements/01-work-management.md | Designs the inbox read API and the unread count |
| AC-21 | C | docs/requirements/03-access-control.md | Designs the own-inbox rule for routes and events |
| AC-27 | C / P | docs/requirements/03-access-control.md | Designs the subscription and send checks. The 5-second value stays P |
| AC-29 | C | docs/requirements/03-access-control.md | Designs the client purge on live controls |
| SES-01 | C | docs/requirements/04-non-functional-and-operations.md, ARCHITECTURE.md 4.3 | Designs live connection closure at the deadlines |
| Live update delivery (metric) | C | docs/requirements/04-non-functional-and-operations.md, section 5 | Plans the AT-130 measurement |
| OPS-01 note | C / P | docs/requirements/04-non-functional-and-operations.md | Designs the degraded behaviour without a separate service |
| OI-13 | O | docs/requirements/07-decision-register.md | States the connection need of this design |

## Sources

These rules and decisions bind the design. The quotes are short. The source documents hold the full text.

| ID | Status | Binding content |
|---|---|---|
| DEC-17 | C | Changes appear for other viewers of the same board, task or project "within about 1 second", without a manual refresh |
| RT-01 | C | The same for a board, task detail or project page |
| RT-02 | C | An event names only the changed task or board column and a coarse change type. The client refetches cards and column counts. A dragged card does not move until the drop. A task that leaves the filter leaves with a short notice. The board shows Live or Reconnecting |
| RT-03 | C | The client refetches an open task, shows "Changed by <name>" and the new values, and never discards unsaved text. CON-01 applies on save. AC-29 exceptions apply on access loss |
| RT-04 | C | Notifications and the unread count arrive live. "When the live connection is down, the client polls at most every 60 seconds" |
| RT-05 | C | "Live traffic, received events and heartbeats are never user activity for the session idle clock" |
| RT-06 | C | Dashboards and reports do not update live |
| RT-07 | C | After a reconnect, the client reads all its open views again. "There is no event replay." No presence |
| NT-02 | C | Notification rows commit with the business event. Rows, links and unread counts use current task access |
| NT-03 | C | Unread and all filters, Mark read, Mark all read, newest first. Fallback polling only while the inbox indicator is visible. Polling pauses when the page is hidden. 90-day retention |
| AC-21 | C | Contributors and administrators use their own inbox. "No recipient can read another person's inbox" |
| AC-27 rules 1-24 | C, rule 18 value P | Same session as the API. Subscriptions are protected reads. Check before hand-off. Identifier-only events. No sequence, count or resume token. Re-check and closure after access changes, closure deadline "P: 5 seconds". Closure at session deadlines, suspension and sign-out |
| AC-29 | C | The client removes data that the user can no longer read, from views, caches and queued updates |
| SES-01 (policy and implementation) | C | Two clocks, 30 minutes idle, 8 hours absolute. WebSocket and heartbeat endpoints are always `background`. The hub closes a connection at either deadline. It re-reads the session first at the idle deadline only. At the absolute deadline it closes without a read (DEC-49). (revised 2026-12-17, DEC-49) Superseded by DEC-49: "The hub closes a connection at either deadline and re-reads the deadlines first" |
| DEC-28.6 | C | One API replica in the first release |
| ARCHITECTURE.md 6.7, 12.1 | C (DEC-28.6) | "One API process serves all WebSocket connections." One Uvicorn worker process |
| DEC-29.1 | C | Invalidation-only events, entitlement-based naming, refetch through REST, no replay |
| DEC-29.3, DEC-37.14 | C | The check before send, the accepted boundary and the READ COMMITTED isolation level |
| DEC-30.2 | C | No Redis. PostgreSQL `LISTEN/NOTIFY` is the fan-out. "The relay's live consumer sends `NOTIFY` with the internal message, or the hub reads the outbox directly when notified" |
| DEC-31.5 | C | The central PostgreSQL 17 instance with TLS. The `LISTEN` connection needs a direct or session-pooled connection (OI-13) |
| DEC-37.10 | C | Ordering without a global gate: the outbox advisory lock just before commit. Measure the lock wait on the central instance before the Increment 2 live acceptance |
| DEC-36, DEC-37.16 | C | The live part of the first usable slice waits for GATE-I2 |
| AC-25 rule 20 | C | A listed change increments the disclosure revision in the same transaction. The list includes membership, team retirement, role and suspension. It also includes "changing a task's scope: its project link (AC-15) or its responsible team (AC-17)" |
| DEC-37.11 | C | R-014: "Increment 2 feature acceptance. AT-107 must pass" |
| DEC-37.12 | C | R-002: Increment 2 acceptance, AT-101. R-005: AT-104 and AT-92. N-005: the AT-101 reconnect case |
| DEC-37.13 | C | R-001: AT-100 (no client sequence), Increment 2 acceptance. N-002: the lock-order tests for board column and task rows, with AT-106, Increment 2 acceptance. N-017: "the browser cases of AT-108", Increment 2 acceptance |
| DEC-38 | C | Playwright is the browser test tool, Chromium only. Whether CI runs it as a required check is open item OI-16 |
| DEC-37.15 | C | Keep the access-change design. R-038 measures the wait before the Increment 2 live acceptance |
| Increment 2 row, 06 section 2.3 | C | "Live team boards and comment notifications are accepted in Increment 3." The live project page and live archive changes are accepted in Increment 4 |
| DEC-42 | C | Packet 019 writes assignment notifications only. Status and comment notifications are Increment 3 |
| Live update delivery row | C (DEC-37.3) | p95 at most one second, from the saved acknowledgement to the paint in the other browser |
| DEC-11, DEC-15 | C | The stack. No new runtime dependency without a decision |

## Current state on main

Main is at `b48b8c0`, with packets 017, 018, 019 and 023 merged.

What exists:

- **Sessions.** Table `session` (`api/src/pm/auth/models.py`) with `last_user_activity_at`, `absolute_expires_at` and `revoked_at`. `check_session()` and `refresh_activity()` are in `api/src/pm/auth/sessions.py`. `check_session()` takes a connection, so a hub can call it without an HTTP request. It is a plain `SELECT` with no row lock.
- **Activity classes.** `ActivityClass` and `MARKER_HEADER = "x-pm-interaction"` are in `api/src/pm/auth/dependencies.py`. Only an `interactive` route with the marker calls `refresh_activity()`.
- **Cookie and CSRF.** The cookie `__Host-session` is HttpOnly, Secure and SameSite=Lax (`api/src/pm/auth/cookies.py`). `CsrfMiddleware` (`api/src/pm/auth/csrf.py`) examines `Origin` and the header `x-pm-csrf-token` for unsafe HTTP methods only. It does not examine WebSocket scopes.
- **Sign-out and suspension.** `logout()` in `api/src/pm/auth/router.py` calls `delete_session()`. `suspend()` in `api/src/pm/modules/users/service.py` calls `suspend_user()`, which revokes all sessions of the user.
- **Protected writes.** `run_protected_write()` in `api/src/pm/policy/write.py` opens one transaction. It locks `disclosure_revision`, reloads the actor and locks the projects, then runs the work. It retries SQLSTATE 40P01 and 55P03, then returns `503`. Access changes call `bump_disclosure_revision()`.
- **Activity and notifications.** Tables `activity` and `notification`. `record_task_activity()` and `record_assignment_notification()` write them. The constraint `uq_notification_recipient_event` makes a recipient and activity pair unique.
- **Routes.** The board reads are `GET /api/v1/projects/{project_id}/board` and `GET /api/v1/projects/{project_id}/board/columns/{status}`. The task routes are `GET` and `PATCH /api/v1/tasks/{task_id}`, `POST .../move`, `POST .../reorder`, the assignee routes and `GET /api/v1/tasks/{task_id}/activity`.
- **Revisions.** `task.detail_revision`, `workflow_revision` and `scope_revision`. `PATCH /api/v1/tasks/{task_id}` needs `If-Match`. A stale revision returns `409 revision_conflict` with the current record.
- **Board paging.** `fingerprint()` in `api/src/pm/modules/boards/paging.py` seals the DEC-40 fingerprint into the cursor. `column_page()` in `api/src/pm/modules/boards/service.py` returns `409 column_changed`.
- **Web board queue.** `useBoard()` in `web/src/useBoard.ts` runs every board request in one private serial queue. It reloads one column with `reloadColumn()` and the whole board with `load()`.
- **Web task page.** `useTaskPage()` in `web/src/useTaskPage.ts` reloads the task and its activity together. The newest load wins. The page already reloads on window focus, without the marker.
- **Proxy.** `deploy/nginx/templates/pm.conf.template` and `deploy/nginx/dev.conf.template` route `/api/v1/live` with `deploy/nginx/snippets/websocket.conf`. That snippet sets the upgrade headers and `proxy_read_timeout 1h`. `web/vite.config.ts` has no proxy. The Nginx `proxy-dev` service is the one origin in development.
- **Process.** `deploy/app/entrypoint.sh` runs Uvicorn with `--workers 1`. Compose sets `deploy.replicas: 1` for `api`.
- **Session ends.** `logout()` and the sign-in handler `callback()` call `delete_session()`. `suspend_user()` sets `revoked_at`. `purge_sessions()` deletes every session, for the restore runbook (SES-01 item 9). The deadlines need no write.
- **Assignee changes.** `_touch()` in `api/src/pm/modules/tasks/assignees.py` sets `updated_at` and `updated_by` on the task. It does not change the revisions (D-05, CON-01). `TaskDetail` holds the three revisions but not `updated_at`.
- **Disclosure revision writes.** These writes run `run_protected_write()` with `access_change=True` and call `bump_disclosure_revision()`:
  - role change, suspension and reactivation (`_write()` in `api/src/pm/modules/users/service.py`)
  - membership add and remove (`api/src/pm/modules/memberships/service.py`)
  - team retirement (`retire_team()` in `api/src/pm/modules/teams/service.py`).

  `update_task()` in `api/src/pm/modules/tasks/edit.py` changes the responsible team without `access_change=True` and without the bump. Main has no route for the other AC-25 rule 20 changes: grants, visibility, owner, project link and published text.
- **Timestamps.** `activity.occurred_at` and `notification.created_at` default to `now()`, the transaction start time. The activity route sorts by `occurred_at` and `id`. A late commit can therefore sort below an earlier commit.
- **Runtime role grants.** Each migration lists `RUNTIME_GRANTS`. The relevant grants are:
  - `session`: SELECT, INSERT, UPDATE, DELETE (`0002_identity_sessions.py`)
  - `disclosure_revision`: SELECT, UPDATE (`0003_access_model.py`)
  - the display-number sequences: USAGE, for `nextval()` (`0004_demo_slice.py`)
  - `activity`: SELECT, INSERT (`0004_demo_slice.py`)
  - `notification`: SELECT, INSERT only (`0006_task_detail.py`).
- **Spike code.** `spikes/adr-0008/spike0008/` holds an outbox, a relay and a hub. The import-linter contract "The pm package imports no spike code" forbids its use. The build packets write new code.

The gaps:

- No `/api/v1/live` route, no outbox table and no `LISTEN` connection.
- No notification read route and no inbox screen (DEC-42.1).
- No `access.changed` event. The docstring of `suspend_user()` names this gap.
- No WebSocket server library. The lock file holds `uvicorn==0.55.0` without its optional WebSocket packages.
- No project grant write route. Grant management comes with "owner/grant management" in Increment 4.
- No metrics endpoint.
- No team board route. Live team boards are Increment 3.
- Procrastinate is only in the `spike` dependency group. There is no `worker` service in Compose.

## Scope

In scope:

- The design of the transport, events, publishing, access checks, the RT-03 notice, live notifications, the idle-clock rule, limits, operations and failure modes.
- The build plan and the acceptance mapping.
- The decision questions for David.
- ADR-0009, Status Proposed.

Out of scope:

- Code, migrations and tests.
- Edits to the requirement documents, ARCHITECTURE.md and ADR-0008. "Follow-ups" lists them.
- A DEC. The later docs packet records it.
- Live team boards (Increment 3), live project pages and archive events (Increment 4). The design covers them only where the Increment 2 build must leave room for them.
- Dashboards. They never update live (RT-06).

## Assumptions

- The live scope of Increment 2 is the scope that the Increment 2 row of 06-delivery-and-acceptance states. It is the project board, task detail and assignment notifications (Decision 14).
- GATE-I2 passes before the live build starts (DEC-36). The evidence record `docs/reviews/gate-i2-evidence.md` shows no open finding and approved deferrals for the rest.
- Packet 024 (My tasks and board filters) merges before or during the board packet. The board packet then reloads the columns with the applied filters.
- The development PostgreSQL instance allows `LISTEN` on a session-level connection. OI-13 must confirm this for production.

## Design

### a. Transport

**Recommended: one WebSocket per browser tab (Decision 1).**

- P (ARCHITECTURE.md 6.1): The endpoint is `/api/v1/live`, served inside the API process. Nginx already routes it.
- C (DEC-28.6, ARCHITECTURE.md 6.7): One API process serves all connections.
- New: The client offers the subprotocol `pm.live.v1`. The server accepts only this value. A later version gets a new subprotocol name. This implements the versioned schema `live/v1` of ARCHITECTURE.md 6.1 (P).
- New: The server library is `websockets`, pinned exactly (Decision 2). Uvicorn needs it for WebSocket support. It is a new runtime dependency.

Authentication and handshake checks:

1. C (AC-27 rule 1): The handshake carries the `__Host-session` cookie. The server hashes the token and calls `check_session()`. An invalid session or a suspended user gets a refused handshake.
2. New: The server compares the `Origin` header with `IdentitySettings.allowed_origin`. It uses the same comparison as `_origin_matches()`. A missing or other origin gets a refused handshake (Decision 5).
3. New: The first client message is `hello {csrf_token}`. The server compares it with `csrf_token()` of the session token. A wrong token, or no `hello` within 5 seconds, closes the connection (Decision 5).
4. New: A refused handshake has one form for every reason. The client cannot tell a bad origin from an ended session. The client then calls `GET /api/v1/me` to learn whether the session ended.
5. C (SES-01 item 10, OPS-04): No token travels in the URL. Logs never hold the cookie or the CSRF token.

Why these checks: browsers do not apply the same-origin policy to a WebSocket handshake. The SameSite=Lax cookie travels on a same-site handshake from another subdomain. The `Origin` check stops cross-site WebSocket hijacking. The `hello` token is a second control that matches the HTTP rule.

Reconnect:

- P (ARCHITECTURE.md 6.8): The client reconnects with exponential backoff and jitter, from 1 to 30 seconds.
  - Update (packet 053, P): full jitter. Before attempt n, counted from 0, the client waits a random time from 1 second to the lower of 30 seconds and 5 seconds x 2^n.
  - The first window is 1 to 5 seconds. Before packet 053, the first reconnect waited exactly 1 second, so a herd came back together.
- C (RT-07, DEC-29.1): After a reconnect, the client subscribes again and refetches every open view. The server keeps no state for a closed connection.
- New: The client also reconnects at once when the page becomes visible or the browser comes online.

Rejected alternatives:

- **Server-Sent Events with REST subscribe requests.** It needs no new dependency, because FastAPI 0.165 has an SSE module. But subscriptions then need separate `POST` requests that name a stream ID. The server must tie each request to one open stream and examine it again. Nginx buffers proxied responses by default, so the `/api/v1/live` location needs a change. Each tab also holds one more HTTP connection. The protocol becomes two channels instead of one.
- **Long polling or short polling.** Polling cannot meet "within about 1 second" (DEC-17) without a request every second for each viewer.

### b. Events

C (DEC-29.1, RT-02, AC-27 rule 6): A frame holds only identifiers and a coarse change type. It never holds field values, titles, names, text, counts, ranks or `pos`.

Topics (P, ARCHITECTURE.md 6.1), with the Increment 2 subset:

| Topic | Increment | Subscribe check (C, AC-27 rule 2) |
|---|---|---|
| `project-board:{project_id}` | 2 | The same check as `GET /api/v1/projects/{project_id}/board` |
| `task:{task_id}` | 2 | The same check as `GET /api/v1/tasks/{task_id}` |
| `user:{user_id}` | 2 | Only the user's own ID. Only Contributors and administrators (AC-21) |
| `team-board:{team_id}` | 3 | The team board read check |
| `project:{project_id}` | 4 | The project page read check |

There is no `portfolio` topic (C, RT-06, DEC-28.7).

Event types for Increment 2 (New, Decision 6):

| Frame | Topic | When the server sends it | Client action |
|---|---|---|---|
| `column.changed {sub, column, change}` | `project-board:{id}` | A write created, moved in or out, reordered or edited a task in that column | Reload the loaded window of that column |
| `task.left_board {sub, task_id}` | board topics | A task left the board's scope | Remove the card, then reload its column |
| `task.changed {sub, task_id, change}` | `task:{id}` | The task changed | Reload the task page |
| `notifications.changed {sub}` | `user:{id}` | The user's inbox changed | Reload the unread count and an open inbox |

- `change` is one value of the P list in ARCHITECTURE.md 6.1: `created`, `detail`, `workflow`, `scope`, `order`, `comments`, `archive` or `withdrawn`.
- `column` is a workflow state, for example `in_progress`. RT-02 allows an event to name a board column.
- `sub` is the client's own subscription ID. The server echoes it.
- A move from one column to another produces two `column.changed` frames.
- In Increment 2 no write removes a task from a project board. The project-link change (DEC-42.2) and archive (Increment 4) come later. `task.left_board` is in the schema now, so that later packets need no schema change.

Why the board topic does not carry `task.changed`: the ARCHITECTURE.md 6.1 table (P) sends `task.changed` on board topics too. But the client cannot place a task that it did not load. An example is a task that now matches the filter "Me". A column event lets the client reload the correct column. It also resets the DEC-40 fingerprint through a fresh first page.

Client actions:

- **Board.** C (ARCHITECTURE.md 6.6, DEC-31.4): The client debounces refetches for each view for 300 ms. New: it puts one `reloadColumn()` unit for each named column into the `useBoard()` serial queue. A column that already waits for a reload gets no second unit. C (RT-02): A reload that affects a dragged card waits until the drop. C (RT-02): A card that no longer matches the filter after the reload leaves with a short notice. New: A queued Load more reads the column cursor when its unit starts, as now. After a live reload, it therefore uses the fresh cursor and gets no `409 column_changed`.
- **Task page.** New: On `task.changed`, the client calls the `reload("background")` function of `useTaskPage()`. The newest load wins, as now. Section e describes the editor.
- **Notifications.** Section f describes them.
- C (SES-01 item 3, AT-66): Every refetch after an event or a reconnect is a background request without the `X-PM-Interaction` marker.
- C (ARCHITECTURE.md 6.5, N-022): A duplicate frame causes at most one extra refetch. The client does not deduplicate by event ID.

Control frames (P, ARCHITECTURE.md 6.1 and 6.4): `subscribed {sub}`, `error {sub, code}`, `subscription.closed {sub, reason}`, `view.refetch {sub}`, `connection.closed {reason}` and `heartbeat`. A denied subscription gets `error {sub, code: not_found}`, the same as for a missing record (C, AC-27 rule 4).

### c. Publishing

**Recommended: an outbox in the API transaction, and a hub that reads the outbox directly (Decision 3).**

Write side:

1. C (ARCHITECTURE.md 6.2, DEC-37.10): The service code collects the events of a transaction in its unit of work. New: The collector lives in `run_protected_write()`. The work function adds events to it.
2. C (DEC-37.10): Just before commit, `run_protected_write()` runs `SET CONSTRAINTS ALL IMMEDIATE`. It takes `pg_advisory_xact_lock(<outbox order key>)` with `lock_timeout` 2 seconds (P). It inserts the events with `pos = nextval('outbox_pos')` and commits.
3. New: In the same transaction it calls `pg_notify('outbox', '')`. PostgreSQL delivers the notification at commit only. A rolled-back write therefore wakes nobody.
4. C (DEC-37.10): A write with no events takes no lock. Read-only transactions take no lock.
5. P (ARCHITECTURE.md 6.2): A `lock_timeout` failure returns a retryable `503`. New: `run_protected_write()` already retries SQLSTATE 55P03 three times, then returns `503` with `Retry-After: 1`. The outbox lock uses this path.

Outbox row (New, packet 026 migration `0007`): `id` (UUIDv7, generated in Python, DEC-31.5), `pos` (`bigint`, unique, from sequence `outbox_pos`), `created_at`, `event_type` and `payload` (JSONB). The payload holds only internal identifiers:

- task, project and team IDs
- the old and new scope, and the old and new column
- the changed field keys and the recipient user IDs.

The payload holds no titles, text or values (P, ARCHITECTURE.md 6.2). `pos` never leaves the server (C, AC-27 rule 14).

Increment 2 writes that publish events:

| Write (function) | Events |
|---|---|
| Task create (`create_task()` in `api/src/pm/modules/tasks/service.py`) | `column.changed {created}` |
| Task move (`move_task()` in the same file) | `column.changed {workflow}` for two columns, `task.changed {workflow}` |
| Task reorder (`api/src/pm/modules/tasks/reorder.py`) | `column.changed {order}` |
| Task edit (`update_task()` in `api/src/pm/modules/tasks/edit.py`) | `column.changed {detail}`, `task.changed {detail}` |
| Team change (the same `update_task()`) | `column.changed {scope}`, `task.changed {scope}`, `access.changed` (internal, AC-25 rule 20). Section d3 |
| Assignees (`api/src/pm/modules/tasks/assignees.py`) | `column.changed {detail}`, `task.changed {detail}`, `notifications.changed` for each new recipient |
| Role change, suspension, reactivation (`api/src/pm/modules/users/service.py`) | `access.changed` (internal) |
| Membership add and remove (`api/src/pm/modules/memberships/service.py`) | `access.changed` (internal) |
| Team retirement (`api/src/pm/modules/teams/service.py`) | `access.changed` (internal, C, DEC-33) |

`access.changed` never reaches a client (C, AC-27 rule 14, ARCHITECTURE.md 6.4).

Hub side (New, Decision 3):

1. At start-up, the API lifespan opens one dedicated psycopg `AsyncConnection` in autocommit mode, outside the SQLAlchemy pool. It runs `LISTEN outbox`, `LISTEN disclosure_changed` and `LISTEN session_ended`.
2. At start-up, the hub sets its cursor to the highest committed `pos`. There is no replay (C, RT-07). Clients reconnect and refetch anyway.
3. On each `outbox` notification, and also every second, the hub reads `pos > cursor ORDER BY pos` in batches of 500. P (ARCHITECTURE.md 6.2): The 1-second read covers a lost notification.
4. C (DEC-37.10): A lower `pos` cannot commit after a higher `pos` is visible. A missing `pos` is a permanent gap. The hub skips it.
5. The hub processes events in `pos` order. It finds the local subscriptions that match and queues one frame for each.
6. P (ARCHITECTURE.md 6.5): After a lost `LISTEN` connection, the hub reconnects and reads the range after its cursor before it continues.

The cursor lives in memory only. The live path needs no `outbox_relay_progress` row, because a hub restart ends every connection. DEC-30.2 allows this option: "the hub reads the outbox directly when notified".

Retention (New, Decision 10): The hub deletes outbox rows older than 24 hours, at start-up and every hour. This is the outbox part of the start-up catch-up (P, OPS-01 note, AT-133). When the ADR-0008 jobs consumer exists, the purge also keeps rows after its persisted cursor.

Effect on ADR-0008 (Decision 4):

- The live path does not need ADR-0008, Procrastinate or a `worker` container.
- ADR-0008 keeps the outbox ordering and the jobs consumer. Its live consumer moves to ADR-0009.
- ADR-0008 can stay Proposed through Increment 2. The first job (CF-10 in Increment 3, or exports in Increment 6) needs its acceptance.

Rejected alternatives:

- **A relay task in the API that sends `NOTIFY live` with the message.** This is the first option of DEC-30.2. In one process it adds a second hop, a payload size limit and a `prev_pos` check for no benefit.
- **The relay in the worker under Procrastinate (ARCHITECTURE.md 6.2, P).** It needs ADR-0008 accepted, Procrastinate in the runtime dependencies and a new `worker` container. It adds one more process to the commit-to-send path. Increment 2 has no job that needs the worker.
- **`NOTIFY` with the event payload from the write transaction, with no outbox.** PostgreSQL drops notifications for a listener that is not connected. The hub then cannot read a missed range. ARCHITECTURE.md 6.2 also requires an outbox row for every change.

### d. Per-recipient access check (AC-27)

When the check runs:

1. **At subscribe.** C (AC-27 rules 2-4): The hub runs the same policy check as the REST read. It reuses `load_actor()`, `authorize()`, `visible_projects()` and `visible_tasks()` of `pm.policy`. A denial gets `error {code: not_found}`.
2. **Before each hand-off.** C (DEC-29.3, DEC-37.14, AC-27 rule 5): The connection's writer task opens a READ COMMITTED transaction. In that transaction it does these steps in order:
   1. It locks the `disclosure_revision` row `FOR SHARE` (C, DEC-29.3).
   2. New: It reads the session row with the `_valid()` conditions and locks it `FOR SHARE OF session`. A new locking form of `check_session()` does this. Section d2 explains the order.
   3. It makes sure that the user can read the task in its old or new scope (C, DEC-29.1).
   4. It hands the frame to the socket within the send deadline, then commits. Section d2 bounds this step.

   A failed access step drops the frame. New: A failed session step closes the connection with `connection.closed {reason: session_ended}`. C (DEC-37.14): A failed commit after a hand-off closes the connection.
3. **Batch mode.** P (ARCHITECTURE.md 6.3, packet 014 follow-up 6): One transaction examines the queued frames of one connection. It takes the two locks once. New: One transaction hands over at most the batch budget of section d2. The next transaction takes the remaining frames.
4. **After an access change.** C (AC-27 rules 17-18): On `access.changed` or `disclosure_changed`, the hub examines open subscriptions again. This examination stays inside the server. It closes each unreadable subscription with `subscription.closed {reason: access}`. P (AC-27 rule 18): It does this within 5 seconds of the commit.
5. **Independent signal.** P (ARCHITECTURE.md 6.4): `bump_disclosure_revision()` also calls `pg_notify('disclosure_changed', '')`. The hub also reads the `disclosure_revision` row every second. This second examination therefore does not depend on the outbox read.
6. **Partial access loss.** C (AC-29, ARCHITECTURE.md 6.4): The hub sends `view.refetch {sub}` when the user's own authority changed, or a readable record or field changed. The frame names no record. C (AC-29 rule 2): It goes only to a connection that has an affected view open.
7. **No broadcast.** C (AC-27 rule 14, AC-29 rule 2): No control frame goes to a subscription whose access result did not change. An unrelated connected user receives no frame, so no frame shows the timing of a change to a task that the user cannot read.

Affected views (New). The hub decides from the `access.changed` payload. That payload names the change and the state before and after it. Examples are the old and new team of a task, a membership change, and the old and new role.

| View | Affected when | Frame |
|---|---|---|
| `task:{id}` | The user had read access to the task before the change and has none after it | `subscription.closed {reason: access}` |
| `project-board:{id}` | The user can no longer read the board | `subscription.closed {reason: access}` |
| `user:{id}` (inbox) | The user has a notification row whose task readability differs between the before state and the after state | `view.refetch {sub}` |

- The hub evaluates "before" with a New `pm.policy` function that takes a scope or an authority instead of the current rows. Packet 028 adds it (refer to "Old-scope check" in the risks).
- A user with read access in neither state receives nothing. This keeps the entitlement rule of DEC-29.1.
- `disclosure_changed` alone, without an `access.changed` payload, only starts the closure examination. It never starts a `view.refetch`.

What the user sees:

- **Revoked access to a view.** C (AC-27 rule 19): The client shows a non-disclosing message. It purges the view's cached data under AC-29 and reloads the view. The reload gets the normal denial.
- **Suspension.** C (SES-01 item 8, AC-27 rule 22): The same transaction revokes all sessions and publishes `access.changed`. The hub closes every connection of the user with `connection.closed {reason: session_ended}`. The client then calls `GET /api/v1/me` and shows the signed-out page.
- **Sign-out.** C (AC-27 rule 22): New: `logout()` also calls `pg_notify('session_ended', <session id>)` in the transaction that deletes the session. The hub closes the connections of that session. The payload is the session row ID, never the token or its hash. Sign-in also deletes an earlier session of the browser, so `callback()` sends the same notification. Section d2 covers a lost notification.
- **Fail closed.** P (ARCHITECTURE.md 6.4, AC-27 rule 18): If the hub cannot read PostgreSQL for 5 seconds, it closes every connection with `connection.closed {reason: unavailable}`.

No disclosure of an invisible task:

- C (AC-27 rules 5, 7, 8, 12, DEC-29.1): The hub sends a frame only to a recipient who can read the task at send time. The old or the new scope can give this access.
- C (AC-27 rule 14): Frames carry no sequence number, count, resume token or revision.
- C (AC-08 note 13): Reorder frames carry no rank. A recipient who cannot read the reordered task receives no frame (ARCHITECTURE.md 6.3).
- New: The hub coalesces identical queued frames of one subscription. This changes no observable count, because each frame is an invalidation.
- C (AC-27 rule 24): A frame already handed to the network before a revocation commits can still arrive. This is the accepted boundary.

### d2. Session end and the hand-off (AC-27 rules 5, 21, 22 and 24)

Problem: `check_session()` is a plain `SELECT`. Without a lock, a sign-out can delete the session and commit after that read and before the hand-off. The `disclosure_revision` lock does not order a sign-out, because `logout()` does not take it.

Rule (New): the hand-off transaction locks the session row `FOR SHARE OF session` after the `disclosure_revision` row. The proof:

- A `DELETE` of the session row needs a lock that conflicts with `FOR SHARE`. An `UPDATE` of `revoked_at` needs `FOR NO KEY UPDATE`, which also conflicts.
- If the end commits first, the hand-off read under READ COMMITTED does not find a valid row. The writer sends no frame and closes the connection.
- If the hand-off holds the lock first, the end waits until the hand-off commits. The frame left before the end committed. This is the accepted boundary (C, AC-27 rule 24).
- Lock order: the hand-off takes `disclosure_revision`, then `session`. An access change (`run_protected_write()` with `access_change=True`) takes `disclosure_revision`, then `session` through `suspend_user()`. Sign-out, sign-in, `refresh_activity()` and `purge_sessions()` take only `session`. No lock cycle exists.
- Privileges: `FOR SHARE` needs UPDATE on the table. The runtime role already has UPDATE on `session` and on `disclosure_revision`. No new grant is necessary.
- Cost: `refresh_activity()`, a sign-out or an access change can wait for hand-off transactions. The normal wait is a few milliseconds. The bounded hand-off below limits the send phase of each hand-off. It does not limit the total wait of a writer under contention (C, DEC-37.15).

Bounded hand-off (New, review round 5). A socket send can stall when a client stops reading. The bounded outbound queue does not limit a send that has already started. The hand-off transaction therefore has these limits:

1. **Send deadline.** The writer task wraps all socket sends of one hand-off transaction in `asyncio.timeout(1.0)` (Python standard library). The deadline starts after the session step and stops before the commit.
2. **Batch budget.** One hand-off transaction sends at most 50 frames or 256 KiB. The next transaction takes the remaining frames, with new locks and a new session step.
3. **Cancellation.** When the deadline passes, the writer rolls back the transaction. The rollback releases both `FOR SHARE` locks. The writer then aborts the connection without a closing handshake, because a stalled socket cannot take a close frame. The log records the reason `slow_client`. The client reconnects and refetches, the same as for a full outbound queue (P, ARCHITECTURE.md 6.8).
4. **Database backstop.** The transaction also runs `SET LOCAL idle_in_transaction_session_timeout = '2s'`. If the event loop cannot run the cancellation, PostgreSQL ends the transaction and releases the locks.
5. **No sends outside a hand-off.** Heartbeat, control frames and data frames all use the same path, so every send has the same limits.

Effect on the rules of this section:

- A frame that the socket took before the deadline passed and before a rollback is a frame handed to the network. The accepted boundary covers it (C, AC-27 rule 24). DEC-37.14 already closes the connection after a failed commit, and the abort does the same.
- The send deadline limits how long one hand-off holds the locks while it sends to a stalled socket. A stalled client therefore cannot hold the locks for longer than the send deadline plus the short queries of the transaction.
- Limit of this bound (C, DEC-37.15): the bound covers one stalled send only. It is not a bound on the total wait of a writer:
  - New `FOR SHARE` hand-offs can go ahead of a waiting `FOR UPDATE` on `disclosure_revision`. The check-before-send spike measured an access-change wait of up to 18.6 seconds in this way (`docs/reviews/check-before-send-spike.md`, section 3.1).
  - The send deadline starts after the session step. It does not limit the lock waits of the first two steps.
  - Packet 033 measures the access-change wait at the real workload (C, DEC-37.15, R-038). This design makes no other claim about the total wait.
- The values 1 second, 50 frames, 256 KiB and 2 seconds are New start values. Decision 12 covers them, and packet 033 measures them.

How the hub learns of each session end:

| Session end | How the hub learns | Order against a hand-off | Recovery when a `NOTIFY` is lost |
|---|---|---|---|
| Sign-out (`logout()`) | New: `NOTIFY session_ended` with the session ID, in the deleting transaction | The `DELETE` waits for the hand-off lock | Reconciliation within 5 seconds. Re-examination after a `LISTEN` reconnect. The next hand-off closes the connection |
| Sign-in that replaces an earlier session (`callback()`) | The same `NOTIFY` | The same | The same |
| Suspension (`suspend()`, `suspend_user()`) | `access.changed` in the outbox, `NOTIFY disclosure_changed` and the 1-second `disclosure_revision` read | `disclosure_revision FOR UPDATE` and the `revoked_at` update both wait for the hand-off locks | The outbox row is durable. The hub reads it after a `LISTEN` reconnect. Reconciliation within 5 seconds |
| Idle deadline | No write. The timer for each connection (section g) | The delivery guard of section g. No frame leaves after the effective idle deadline, which already holds the 30-second tolerance (C, SES-01, DEC-09) | Not `NOTIFY`-based. The timer closes the connection at the deadline |
| Absolute deadline | No write. The same timer | The same guard. SES-01 gives the absolute deadline no tolerance, so no frame leaves after `absolute_expires_at` | The same |
| `purge_sessions()` (`sessions-purge`) | No `NOTIFY`. The restore runbook runs it while the service is down (SES-01 item 9) | The `DELETE` waits for the hand-off lock | Reconciliation within 5 seconds, if the API runs |

Three rules close the gap of a lost `NOTIFY session_ended` (New, Decision 8):

1. **After every `LISTEN` reconnect**, the hub examines the session of every open connection at once. It closes each connection whose session ended.
2. **A failed session step at hand-off** closes the connection with `connection.closed {reason: session_ended}`. It does not only drop the frame.
3. **Reconciliation every 5 seconds.** The hub runs one `SELECT` of the session IDs of its open connections with the `_valid()` conditions. It closes the connections of each ended session. The 5-second value is New. It matches the P closure deadline of AC-27 rule 18.

Worst-case time to close (New):

- Idle and absolute deadlines: the timer closes the connection at the deadline, and the guard stops every frame before it (section g).
- Sign-out, normal path: the `NOTIFY` latency, well under 1 second.
- Sign-out with a lost `NOTIFY`: at most 5 seconds plus one query. No C rule sets a closure time for a sign-out. The lock of this section stops every frame at the commit.
- Suspension: the P closure deadline of AC-27 rule 18, 5 seconds. The lock stops every frame at the commit.
- At no time does a frame leave after the end commits, except one frame that the accepted boundary already covers (C, AC-27 rule 24, DEC-37.14).

### d3. A responsible-team change is an access change (AC-25 rule 20)

C (AC-25 rule 20, AC-17): a change of a task's responsible team must increment the disclosure revision in the same transaction. For an operational task, members of the old team lose read access (AC-17).

Gap on main: `update_task()` takes `disclosure_revision` only `FOR SHARE` and never calls `bump_disclosure_revision()`. Main therefore does not meet AC-25 rule 20 for a team change today. This gap exists without live updates too. For example, a write by an old-team user is not ordered against the team change (AC-28).

Fix (New, Decision 16):

1. When the request body sets `team_id`, `update_task()` runs `run_protected_write()` with `access_change=True`. The `disclosure_revision` row is then locked `FOR UPDATE` as the first lock. The project, column and task locks follow in the DEC-29.4 order, as in `_write()` of `users/service.py`.
2. When the team really changes, the same transaction calls `bump_disclosure_revision()`. A body that names the current team changes nothing and bumps nothing.
3. Packet 026: the same transaction writes `access.changed` with the task's old and new team (internal, C, AC-27 rule 14). `bump_disclosure_revision()` also sends `NOTIFY disclosure_changed` (section d).
4. C (AC-27 rules 17-19, AC-29 rule 2): the hub examines the affected views of section d (affected views table), inside the server:
   - A `task:{id}` subscription closes with `subscription.closed {reason: access}` when its user had read access under the old team and has none under the new team. The client purges the page (AC-29).
   - A `user:{id}` subscription gets `view.refetch {sub}` only in one case. Its user has a notification row for this task, and the user's read access differs between the old and new team. The inbox refetch then omits or adds the notification, because the read joins `visible_tasks()` (NT-02).
   - Every other connection receives no frame. This includes a connected user with no notification row for the task.
   - A `project-board:{id}` subscription stays open. The project board keeps a project task after a team change. An operational task is on no project board.
   - Team board subscriptions come in Increment 3 and follow the same rule.

Lock-order effect: a team change now waits for every running protected write, and every later protected write waits for it. It also waits for running hand-offs. These are short transactions. Packet 033 measures the access-change wait (C, DEC-37.15).

The project-link change (AC-15) needs the same treatment. Main has no route for it (DEC-42.2). The packet that builds it must use `access_change=True` and the bump.

### e. RT-03 open-editor notice

- C (RT-03): On `task.changed`, the client reloads the task and its activity through `useTaskPage()`.
- New: `TaskEditForm` keeps the user's draft and its base task, which holds the base `detail_revision`. The reload does not replace the base. The form shows the new values next to the draft.
Change detection (New, Decision 9):

- An activity entry cannot detect a change reliably. `occurred_at` is the transaction start time (`now()`). A transaction that starts before the editor opens and commits after it sorts below the entry that the editor saw. An assignee change raises no revision, so nothing else shows it.
- The task row gets a New counter, `change_revision` (`bigint`, not null, default 1). Every write that changes what the task page shows raises it by 1, in the update that already holds the task row lock. That lock serialises the commits on one row, so the counter only rises in commit order.
- `TaskDetail` gets two New fields: `change_revision`, and `updated_by` as a user reference. `updated_by` already exists on the task row, and the same locked update sets it.
- The client keeps the base `change_revision` when the editor opens. After a reload, the notice shows when the reloaded `change_revision` differs from the base.
- The notice reads "Changed by <name>". The name comes from `updated_by` of the reloaded task, the actor of the latest committed change. When several changes arrive in one reload, the notice names the latest actor.
- A change by the same user in another tab shows "Changed by" with the user's own name.
- C (D-05, CON-01): `If-Match` stays on `detail_revision`. An assignee change raises `change_revision` but not `detail_revision`, so it does not make a save stale.
- Migration: packet 030 adds the column. The runtime role already has UPDATE on `task` (`0004_demo_slice.py`). No new grant is necessary.

Writes that publish `task.changed`, and the notice:

| Write | Revisions it raises | `change_revision` | Notice shows |
|---|---|---|---|
| Move (`move_task()`) | `workflow_revision` | +1 | Yes |
| Edit of title or description (`update_task()`) | `detail_revision` | +1 | Yes |
| Team change (`update_task()`) | `scope_revision` and `detail_revision` | +1 | Yes, unless the user lost access (section d3) |
| Assignee added or removed (`_touch()` in `assignees.py`) | None | +1 | Yes |

A reorder publishes no `task.changed`, writes no activity (AT-96) and does not raise `change_revision`. It shows no notice. A create opens no editor. The activity list on the page still reloads, but it only displays entries.
- C (RT-03, CON-01, D-05): A save sends `If-Match` with the base revision. If another user changed the task, the API returns `409 revision_conflict`. The existing conflict flow keeps the draft (packet 019 round 2) and shows `CONFLICT_MESSAGE`.
- C (RT-03 exceptions, AC-29): If the reload returns the not-found answer, the editor closes with a non-disclosing notice and discards the draft. `useTaskPage()` already replaces the page on a not-found answer.
- C (KX-09, 04-non-functional-and-operations accessibility): The notice goes to a polite live region. Focus does not move. A reload never replaces a field while the user types in it.

### f. RT-04 live notifications and NT-03 read API

The read API (New, Decision 11). Main has none (DEC-42.1).

| Route | Activity class | Purpose |
|---|---|---|
| `GET /api/v1/me/notifications?state=unread\|all&cursor=` | `interactive` (Decision 11) | One page, newest first (NT-03). A poll calls it without the marker |
| `GET /api/v1/me/notifications/unread-count` | `background` | The unread count. The poll uses it (C, SES-01 item 4) |
| `POST /api/v1/me/notifications/{notification_id}/read` | `interactive` | Mark read |
| `POST /api/v1/me/notifications/read-all` | `interactive` | Mark all currently accessible notifications read (NT-03) |

- C (NT-02, AC-21): Every row and the count join `visible_tasks()` of the actor. A row for a task that the user can no longer read shows nothing and counts nothing.
- C (NT-02): Labels come from current authorised data. No row copies a title or a comment body.
- C (AC-21): The routes read only the caller's own rows. A Portfolio viewer gets the normal denial.
- C (SES-01 item 4): Only a request with the marker to an `interactive` route refreshes the idle clock. A poll of the list route sends no marker, so it never refreshes the clock. SES-01 item 4 names the notification poll endpoint as `background`. The count route is that endpoint. Decision 11 asks whether the list route is also `background`.
- C (NT-03): Retention is 90 days. New (Decision 17): the API process deletes older rows at start-up and every hour (packet 031).

Live delivery:

- C (AC-27 rule 13): `notifications.changed` goes only to `user:{recipient}`. The client reloads the unread count and an open inbox.
- New: Mark read and Mark all read also publish `notifications.changed` for the same user. Other tabs then update their count.

Polling fallback (C, RT-04, NT-03, ARCHITECTURE.md 6.6):

- The client polls only when all three hold:
  - the live connection is not open
  - the inbox indicator is visible
  - the page is not hidden.
- New: Each poll does two background requests, without the marker:
  - `GET /api/v1/me/notifications/unread-count`
  - the loaded pages of `GET /api/v1/me/notifications`, only when the inbox is open. A new notification therefore appears in an open inbox within one interval (AT-64).
- New: No client detector depends on `now()` order. The unread count is a count, not an order. The inbox reload reads the whole loaded range again, so a late commit with an earlier `created_at` still appears in it.
- New: The interval is 60 seconds (Decision 7). RT-04 says "at most every 60 seconds". The phrase has two readings: no more often than 60 seconds, or no longer apart than 60 seconds. A fixed 60 seconds meets both. AT-64 then gets a new notification within one interval.
- C (NT-03): The client also refreshes the count when the user opens the inbox.
- C (AT-64): When the connection returns, polling stops. The client reloads the list and the count once. The list uses the notification ID as its key, so no notification shows twice.

### g. RT-05 and the session rules

- C (RT-05, SES-01 item 4): The live endpoint is `background`. It never calls `refresh_activity()`. The handshake, frames, heartbeats and client messages never change `last_user_activity_at`.
- C (SES-01 item 3): Refetches after events, reconnect refetches and polls send no marker. This includes both poll requests of section f: the count and the open inbox page.
- New: The route inventory registers `/api/v1/live` as `background`, so that the existing activity-class tests cover it.
- C (AC-27 rule 21, SES-01 item 7): The hub closes a connection when the session reaches either deadline. New (Decision 8): Each connection has a timer. The timer fires at the earlier deadline:
  - `last_user_activity_at` plus the idle limit plus 30 seconds (`IDLE_TOLERANCE`)
  - `absolute_expires_at`.
- C (SES-01, DEC-09): The 30-second tolerance belongs to the idle deadline only. The absolute deadline has no tolerance.
- C (SES-01 item 7, revised by DEC-49): When the timer fires at the idle deadline, the hub re-reads the session first, because another tab can extend the idle clock. A valid session re-arms the timer. An ended session closes the connection with `connection.closed {reason: session_ended}`, and the writer drops its queued frames. At the absolute deadline, the hub closes the connection with `session_ended` from the admission read, without a new database read. That deadline never moves later. (revised 2026-12-17, DEC-49) Superseded by DEC-49: "When the timer fires, the hub re-reads the session first, because another tab can extend the idle clock."
- New: The deadline read uses database time. A new helper in `pm.auth.sessions` returns the time left until the earlier deadline, measured with `clock_timestamp()`.
- New, the delivery guard: the session step of every hand-off (section d2) also returns the time left until the earlier deadline. The writer hands the frame over only while its monotonic clock shows that this time has not passed. The guard covers every frame, also `heartbeat` and control frames. No frame therefore leaves after either effective deadline.
- The close itself happens when the timer fires. Event-loop scheduling can add milliseconds. The guard stops every frame before the deadline, so no data leaves late.
- C (AC-27 rule 5, DEC-37.14): The check before send also confirms the session, under the session row lock of section d2. The timer is the control for a quiet connection. The 5-second reconciliation of section d2 is the control for a lost `NOTIFY`.

### h. Limits and operations

Limits (P, ARCHITECTURE.md 6.8, Decision 12):

| Limit | Value (P) | When exceeded |
|---|---|---|
| Connections per session | 10 | The oldest connection of the session closes |
| Connections per API process | 1,000 | The server refuses the handshake |
| Subscriptions per connection | 50 | The subscribe request gets `error {code: limit}` |
| Incoming message size | 16 KiB | The connection closes |
| Incoming message rate | 20 per second | The connection closes |
| Outbound queue | 500 frames or 1 MiB | The connection closes as a slow client |
| Hand-off send deadline | 1 second (New, section d2) | The transaction rolls back, the locks release and the connection aborts as a slow client |
| Hand-off batch budget | 50 frames or 256 KiB (New, section d2) | The next transaction sends the remaining frames |
| Refetch debounce | 300 ms (C, DEC-31.4) | - |
| Reconnect backoff | 1 to 30 seconds with full jitter. The first window is 1 to 5 seconds (packet 053) | - |
| Live check pool | 3 connections, no overflow (packet 053). The access check and the session reconciliation | The check fails closed after its bound |
| Live connection pool | 15 connections, no overflow (packet 055). The deadline timer at each idle deadline, the subscribe check, the hand-off and the queue screen of each connection. The admission read gives the first deadline. At the absolute deadline the connection closes without a read (DEC-49). (revised 2026-12-17, DEC-49) Superseded by DEC-49: "The deadline timer at each deadline" | The check fails closed after its bound, for its own connection |

- Connections per user: the documents limit sessions, not users. A user with one browser has one session. New: No separate limit for each user.
- Heartbeat: P (ARCHITECTURE.md 6.1): The server sends `heartbeat` every 25 seconds. New: The client treats 60 seconds without any frame as a lost connection. The Nginx `proxy_read_timeout 1h` is much more than 25 seconds.
- Back-pressure: C (ARCHITECTURE.md 6.3): each connection has one writer task. The bounded outbound queue sits in front of it. New: The send deadline and the batch budget of section d2 bound a send that has already started.
- The `LISTEN` connection (C, DEC-31.5, open item OI-13): one direct or session-pooled connection to the central instance. It uses the runtime role and TLS. New: The API then needs the SQLAlchemy pool (default size 5, overflow 10) plus one. The check before send uses the main pool for short transactions.
  - Update (packets 053 and 055): each API process needs at most 34 connections. They are the request pool (15), the live connection pool (15), the live check pool (3) and `LISTEN` (1).
  - The check before send now uses the live connection pool, not the request pool. Requests cannot take the connections of the live pools.
- Development stack: no Compose change. `proxy-dev` already routes `/api/v1/live` to `api-dev`. Uvicorn `--reload` drops the connections on a code change. The client then reconnects.
- E2E stack: `e2e/compose.e2e.yaml` overrides `api-dev` and `proxy-dev` only. The live route passes through them unchanged. New: A live check in Playwright is a follow-up, under open item OI-16.
- Logs (C, OPS-04): connection open and close with reason, user ID and connection ID, subscription denials, slow-client closures and dropped frames. No token, no cookie, no query string and no frame content beyond identifiers.
- Metrics (New, Decision 13): Main has no metrics endpoint. Packet 027 logs one summary line every 60 seconds. It holds open connections, outbox lag, the outbox lock wait, frames dropped by the check before send and closures. The Prometheus endpoint of ARCHITECTURE.md 13 (P) is a later packet.

Periodic and recovery tasks (each has a trigger, an owner and a check):

| Task | Trigger | Owner | Check |
|---|---|---|---|
| Outbox purge, rows older than 24 hours (Decision 10) | API start-up and every hour (Decision 17) | The development team. Code in packet 026 | Integration test. Summary log line |
| Notification purge, 90 days (C, NT-03) | API start-up and every hour (Decision 17) | The development team. Code in packet 031 | Integration test with 89 and 91 days. Summary log line |
| Purge of ended sessions (P, AT-133 session-purge catch-up) | API start-up and every hour (Decision 17) | The development team. Code in packet 027 | Integration test: an ended session goes, a valid one stays |
| `purge_sessions()` (all sessions, restore runbook) | The operator during a restore (SES-01 item 9, OPS-03) | The operator who runs the restore runbook | Existing command. AT-34 and AT-127 in Increment 7 |
| Session reconciliation | Every 5 seconds | The hub, packet 027 | Lost-`NOTIFY` test |
| `disclosure_revision` read | Every second | The hub, packet 028 | AT-102 point 3 |
| Outbox range read after a `LISTEN` loss | Each `LISTEN` reconnect | The hub, packet 026 | Reconnect test |

The development team operates the whole service (C, 04-non-functional-and-operations). The summary log line of packet 027 shows the last run of each periodic task.

### i. Failure modes

| Failure | Behaviour | Basis |
|---|---|---|
| API restart or deploy | All connections drop. Clients show Reconnecting, back off and reconnect. They refetch every open view. The hub starts at the highest `pos`. Outbox rows remain for the purge only | C (RT-07, DEC-28.6). New: cursor start |
| Database failover | The `LISTEN` connection fails. The hub reconnects with backoff. If it cannot read PostgreSQL for 5 seconds, it closes all connections with `unavailable`. REST requests fail until the pool reconnects (`pool_pre_ping`) | P (ARCHITECTURE.md 6.4, 6.8). C (OPS-01 note: Reconnecting, polling for notifications) |
| Short `LISTEN` loss | The hub reads the range after its cursor before it continues. It also examines the session of every open connection, because a `session_ended` notification can be lost | P (ARCHITECTURE.md 6.5). New: session re-examination |
| Sign-out during a send | The session row lock orders the two. No frame leaves after the sign-out commits | New (section d2) |
| Slow client | The outbound queue fills. The hub closes the connection. The client reconnects and refetches | P (ARCHITECTURE.md 6.8) |
| Stalled socket during a hand-off | The send deadline passes. The writer rolls back, releases both locks and aborts the connection. The client reconnects and refetches | New (section d2) |
| Client offline for long | On return, the client reconnects. An ended session gets a refused handshake. The client calls `GET /api/v1/me` and shows the signed-out page after the AC-29 purge. A valid session refetches every open view | C (RT-07, AC-29, DEC-29.5) |
| Hidden tab | The connection stays open. Notification polling pauses | C (NT-03) |
| Outbox lock wait of more than 2 seconds | The write rolls back and returns `503`. The client shows the existing failure state | P (ARCHITECTURE.md 6.2) |
| Network blocks WebSocket | Boards show Reconnecting. Notifications poll. Boards stay correct on Refresh and on load | C (RT-02, RT-04, KX-01) |

## Build plan

The numbers are proposals. Each packet takes the next free prefix when it starts. Packets 034 and 035 can run at any time before Increment 2 acceptance, within the dependencies that they state. Each packet is the size of packet 019 or smaller. The later docs packet with the DEC comes first.

### 026 Outbox and the live hub core (API only)

- Scope:
  - the event collector and the commit step in `run_protected_write()`
  - the events of the Increment 2 writes in section c
  - `access.changed` from the access-change writes, `disclosure_changed` from `bump_disclosure_revision()` and `session_ended` from `logout()` and sign-in
  - the hub's `LISTEN` connection, in-memory cursor, ordered batch read, gap skip and `LISTEN` reconnect
  - the outbox purge at start-up and every hour
  - the AC-25 rule 20 fix for a team change in `update_task()` (section d3), unless Decision 16 B ships it first.
- No client-facing transport. A test interface of the hub receives the events.
- Migration `0007` (the next free revision, refer to 031):
  - table `outbox` and sequence `outbox_pos`
  - runtime role grants: INSERT, SELECT and DELETE on `outbox`, and USAGE on `outbox_pos` for `nextval()`. No SELECT on the sequence, because the hub reads `max(pos)` from the table
  - `LISTEN`, `NOTIFY` and advisory locks need no grant.
- Runtime role check: a migration test asserts the exact privileges, as `test_runtime_role_access_privileges` does. An integration test runs a publishing write and the hub read as the runtime role (`RUNTIME_ROLE` in `api/tests/conftest.py`).
- AT: AT-133 (the P outbox part, with the session-purge part in 027). Groundwork for AT-100 and AT-102.
- Gates: the R-001 groundwork (no `pos` in any frame).
- Tests: a rejected write writes no outbox row. An operational-task team change bumps `disclosure_revision` and writes `access.changed`. A write by an old-team user that waits on the exclusive lock is then denied (AC-28).
- Depends on: the DEC docs packet.

### 027 WebSocket endpoint and session rules

- Scope:
  - the pinned `websockets` dependency (Decision 2)
  - `/api/v1/live` with the subprotocol, the `Origin` check, the `hello` token check and the refused-handshake form
  - heartbeat, the writer task and bounded queue, the limits of section h
  - the deadline timer, and closure on suspension, sign-out and `session_ended`
  - the locking form of `check_session()`, the re-examination after a `LISTEN` reconnect and the 5-second reconciliation (section d2)
  - the bounded hand-off: the send deadline, the batch budget, the cancellation and the database backstop (section d2)
  - the delivery guard and the deadline timer of section g
  - the hourly purge of ended sessions (Decision 17), a New function that keeps valid sessions
  - the route inventory entry and the log summary line.
- Subscriptions: none yet, except the protocol frames.
- Migration: none. `FOR SHARE` on `session` uses the existing UPDATE grant.
- Tests: a concurrent sign-out and hand-off in both orders, and a lost `session_ended` notification. No frame, also no heartbeat, leaves after the idle deadline or after the absolute deadline. The absolute case uses no tolerance.
- Back-pressure test (section d2): a real socket client that stops reading. The server fills the socket buffers. Then `logout()` and `bump_disclosure_revision()` each commit within 2 seconds. The connection aborts as `slow_client`. After the abort, `pg_locks` shows no lock of the writer. No other connection starts a hand-off during this test. The test proves the stalled-send bound only. The total writer wait under contention is the packet 033 measurement (C, DEC-37.15).
- AT: AT-89 (with the concurrent sign-out case), AT-66 (server part), AT-35 (live background traffic part), AT-134 (live traffic part), AT-129 (live log part).
- Depends on: 026.

### 028 Subscriptions and the per-recipient check (AC-27)

- Scope:
  - subscribe and unsubscribe for `project-board`, `task` and `user` topics, with the REST policy checks
  - the non-disclosing denial
  - the check before send in batch mode, for the old and new scope
  - the re-check and closure after `access.changed` and `disclosure_changed`, `view.refetch`, and the fail-closed rule.
- Migration: none.
- AT:
  - AT-83 (board and task parts) and AT-90 (server part)
  - AT-88 (membership removal, downgrade and suspension cases, plus a New team-change case)
  - AT-102 (with a concurrent sign-out case).
- Test (New): an operational-task team change while an old-team user has the task page and the inbox open. The task page subscription closes. The inbox gets `view.refetch` and its refetch omits the entry. An unrelated connected user, with no notification row for the task, receives no frame. The team board part follows in Increment 3.
- Gates (Decision 15): the Increment 2 parts of AT-100 and AT-92 (section "Replacement gates").
- Depends on: 027.

### 029 Live project board (web)

- Scope:
  - one live client module in `web/src/`: connection, backoff, `hello`, resubscribe and the refetch of open views on reconnect
  - the AC-29 purge on `subscription.closed`, `view.refetch` and `connection.closed`
  - the connection indicator (KX-01, RT-02)
  - column reloads through the `useBoard()` queue with the 300 ms debounce, the drag hold and the filter-leave notice
  - screen-reader announcements without a focus move.
- Migration: none.
- AT:
  - AT-62 (project board parts), AT-96 (the live reorder part) and AT-65 (board part)
  - AT-66 (client part) and AT-90 (client part)
  - AT-108 (the live parts: no queued refetch after sign-out)
  - AT-132 (the RT-07 part, built here).
- Evidence for AT-96: an API test that a reorder sends `column.changed {order}` to a second project-board subscriber. A web test shows that the frame reloads the column. Packet 033 measures the time.
- Evidence for AT-132: a test that restarts the hub with open connections. The client reconnects and its board matches the saved state. Increment 7 acceptance runs AT-132 itself, with a deploy rehearsal.
- Gates (Decision 15): the Increment 2 part of AT-107.
- Depends on: 028. Packet 024 (board filters).

### 030 Live task page and the open-editor notice

- Scope:
  - the `task:{id}` subscription from `useTaskPage()`
  - the reload on `task.changed`
  - the "Changed by <name>" notice, the kept draft and base revision, and the AC-29 exceptions.
- Migration: none.
- Migration: `task.change_revision` (section e), the next free revision. No new grant.
- AT: AT-63 (with an assignee-change case), AT-62 (task detail part), AT-65 (task detail part), AT-28 (the conflict path stays the same).
- Test (New): a transaction that starts before the editor opens and commits after it. The notice still shows, with the correct name.
- Depends on: 029.

### 031 Notification inbox (read side)

- Scope:
  - the four routes of section f
  - the inbox screen and the unread count indicator
  - the 90-day notification purge (Decision 17).
- Notification purge (New, Decision 17 A):
  - Trigger: the API process runs it at start-up and every hour, with the outbox purge of packet 026.
  - Rule: delete `notification` rows whose `created_at` is more than 90 days old (C, NT-03). Task activity stays (NT-03).
  - Owner: the development team, which operates the whole service (C, 04-non-functional-and-operations). The code lives in the `notifications` module.
  - Check: an integration test inserts rows 91 days and 89 days old. It runs the purge as the runtime role. Only the older row goes. The summary log line holds the number of deleted rows.
  - The operator command `notifications-purge` also runs the same function, for a manual run.
- No live part. The count refreshes on load and on opening the inbox.
- Migration: the next free revision. It is `0008` if packet 026 merges first, or `0007` if this packet merges first. If packet 024 adds a migration, the later packet sets its `down_revision` so that Alembic keeps one head.
  - runtime role grants: `UPDATE (read_at)` on `notification` for Mark read, and DELETE on `notification` for the purge. Migration `0006` grants only SELECT and INSERT.
  - The index `ix_notification_recipient` already serves the newest-first page.
- Runtime role check: a migration test asserts the exact privileges. An integration test runs Mark read as the runtime role, and makes sure that an update of another column fails.
- AT: none in 06 by name. Tests verify NT-01-NT-03 and AC-21 directly. AT-80 (no notification for a person-field selection) still holds.
- Depends on: the DEC docs packet only. It can run in parallel with 026-030.

### 032 Live notifications and the polling fallback

- Scope:
  - the `user:{id}` subscription
  - `notifications.changed` from the assignment write and from Mark read
  - the 60-second polling fallback with the visibility rules, for the count and the open inbox page
  - the single reload when the connection returns.
- Migration: none.
- AT: AT-64 (assignment part, with an open inbox during the fallback. Comment notifications come in Increment 3).
- Depends on: 029 and 031.

### 033 Live acceptance measurement

- Scope:
  - AT-130 at the AT-32 workload, with an export running when exports exist, and with reconnects
  - the outbox lock wait on the central PostgreSQL 17 instance at the FIX-02 workload (C, DEC-37.10)
  - the live workload test of ARCHITECTURE.md 6.8 (R-038), with slow clients and a reconnect burst
  - the access-change wait at the real workload (C, DEC-37.15)
  - P (AT-31, UX-01): the manual keyboard, pointer and screen-reader sessions with live updates from another user. They examine the announcements during a drag and during an edit. The record goes in `docs/reviews/`.
- Output: a record in `docs/reviews/`. No production code, unless a finding needs a fix packet.
- AT: AT-130 (Increment 2 part), AT-31 (the live part).
- Depends on: 029, 030 and 032.

### 034 Browser state cases of AT-108 (Playwright)

- Scope: the browser cases that DEC-37.13 defers for N-017. They run in the existing Playwright harness of `e2e/` (DEC-38, Chromium only):
  - two tabs, and clearing in both tabs after sign-out in one
  - Back and Forward after sign-out
  - a restored tab, from the back-forward cache
  - an account switch to a second Dex user in the same browser
  - session expiry. The packet sets a short idle limit for the e2e stack. The minimum is 60 seconds (`MIN_IDLE_SECONDS`).
- The live parts (no queued refetch after sign-out) run after packet 029.
- Migration: none.
- Evidence: a local `make e2e-dev` run record, and the `E2E` workflow run on `main`. Whether `E2E` becomes a required check stays open item OI-16.
- AT: AT-108 (the browser cases).
- Depends on: nothing for the non-live cases. Packet 029 for the live parts. It must finish before Increment 2 acceptance.

### 035 Lock-order tests for column and task rows (N-002)

- Scope: extend `api/tests/test_protected_write.py` to the board column and task row locks that packet 017 added. The tests prove the DEC-29.4 order (project, then board column, then task) and no lock upgrade. They include the team change of section d3.
- Migration: none.
- AT: the N-002 gate, Increment 2 part. AT-106 itself needs a project-link move (no increment yet), a bulk team change (BK-01, Increment 3) and an owner-only RAG change (Increment 4). Decision 15 covers these parts.
- Depends on: 026 for the team change case. The other cases can start now.

## Acceptance mapping

Rules:

| Rule | Packet | Note |
|---|---|---|
| RT-01 | 029, 030, measured in 033 | Project page in Increment 4 |
| RT-02 | 029 | Team board in Increment 3 |
| RT-03 | 030 | Includes the assignee-change case |
| RT-04 | 032 (inbox in 031) | |
| RT-05 | 027 (server), 029 and 032 (no marker) | |
| RT-06 | none | No dashboard topic exists. Dashboards come in Increment 5 |
| RT-07 | 028 (no server state), 029 and 030 (refetch) | |
| NT-01 | done in 019 for assignments | Status and comment notifications in Increment 3 (DEC-42.3) |
| NT-02 | 031 (read side) | The write side is done in 019 |
| NT-03 | 031, 032 | |
| AC-21 | 031, 028 (`user` topic) | |
| AC-27 rules 1-4 | 028 (rule 1 in 027) | |
| AC-27 rules 5, 6, 14, 16 | 026, 028 | |
| AC-27 rules 7, 8, 10 | Increment 3 | Team boards, operational tasks, comments. The 028 policy checks already apply them |
| AC-27 rules 9, 11 | Increment 4 | Project pages, withdrawn content |
| AC-27 rule 12 | 028 (frame type) | Emitted by the later scope-change packets |
| AC-27 rule 13 | 032 | |
| AC-27 rule 15 | 029, 030 | |
| AC-27 rules 17-20 | 028, client part in 029 | Grant changes need the Increment 4 grant routes. A team change counts after section d3 |
| AC-25 rule 20 (team change) | 026 | Main gap today. Section d3 |
| AC-27 rules 21-23 | 027 | With the session row lock and the reconciliation of section d2 |
| AC-27 rule 24 | accepted boundary | |
| AC-29 | 029, 030 | |
| SES-01 items 4 and 7 | 027 | |

Acceptance tests:

| AT | Packet | Note |
|---|---|---|
| AT-35 (live background traffic part) | 027 | |
| AT-62 | 029, 030 | Team board in Increment 3. Project page and archive in Increment 4 |
| AT-63 | 030 | Add an assignee-change case: the notice shows |
| AT-28 | 030 | The CON-01 path stays the same. Increment 2 |
| AT-29 | Increment 3 | Hidden comment placeholder (index: 3). Live part: a comment frame names only the task (AC-27 rule 10). The 028 frame rules already carry no text |
| AT-30 | Increment 7 | Offboarding revokes sessions. Live part: suspension closes connections (027, 028) |
| AT-31 | 029, 030, 033 | Index: "2 (final in 7)". C: announcements do not move focus or interrupt input, with web tests in 029 and 030. P: the manual sessions with live updates, recorded in 033 |
| AT-34 | Increment 7 | Restore deletes all sessions while the service is down. No connection survives. Nothing to build |
| AT-69 | Increment 5 | No notification from custom fields. No live part |
| AT-120 | Increment 4 | Index: 4. Live part: a write that LIF-03 blocks rolls back, so it writes no outbox row and sends no frame. Packet 026 has a test for a rejected write |
| AT-64 | 032 | The fallback refreshes an open inbox. Comment part in Increment 3 |
| AT-65 | 029, 030 | |
| AT-66 | 027, 029 | Dashboard part in Increment 5 |
| AT-83 | 028 | Project page part in Increment 4. Team board part in Increment 3 |
| AT-84, AT-86 | Increment 3 | Team board tests (AT-62 index: "team board in 3"). 028 builds the mechanism |
| AT-100, AT-101, AT-104, AT-107 | Replacement gates at Increment 2 | Refer to "Replacement gates" and Decision 15 |
| AT-85, AT-87 | Increments 3 and 4 | Project page and comments |
| AT-88 | 028 | The grant removal case waits for the Increment 4 grant routes. Add a New team-change case (section d3), with an unrelated user who receives no frame |
| AT-89 | 027 | Add a concurrent sign-out and send case, and the absolute deadline with no tolerance |
| AT-90 | 028, 029 | |
| AT-92 | Replacement gate at Increment 2 | Refer to "Replacement gates" and Decision 15 |
| AT-96 (live part) | 029, measured in 033 | Increment 2 |
| AT-102 | 028 | With a real WebSocket (packet 014 follow-up 7). Add a concurrent sign-out case |
| AT-103 (the refetch after a live event) | Increment 4 | RAG history |
| AT-108 | 034 (browser cases), 029 (live part) | DEC-37.13 gate at Increment 2 acceptance. Playwright (DEC-38) |
| AT-129 (live log part) | 027 | |
| AT-130 | 033 | Final in Increment 7 |
| AT-132 (RT-07 part) | 029 builds it | Accepted in Increment 7 with a deploy rehearsal |
| AT-133 (P part) | 026 (outbox), 027 (sessions) | The outbox and session-purge catch-up at start-up (Decision 17) |
| AT-134 (live traffic part) | 027 | Index: "1 (final in 7)" |
| AT-136 (accessibility sessions with live updates, P) | 029, 030 | Index: "2 (final in 7)" |
| AT-80 | 031 | No notification for a person field. Increment 3 (custom fields) |
| AT-95, AT-97, AT-139 | none | Reorder and sort tests with no live part |
| AT-99 | none | No notification from custom fields. Increment 3 |
| AT-106 | 035 (lock-order tests), Decision 15 (scenarios) | N-002 gate (DEC-37.13) at Increment 2 acceptance |
| AT-135 | none | Not adopted (DEC-31.3) |

### Replacement gates

DEC-37.11, DEC-37.12 and DEC-37.13 set these gates at Increment 2 acceptance. Each test as written needs a team board, and AT-107 also needs grant removal. The sources place both later:

- 06-delivery-and-acceptance, section 2.3, Increment 2 row: "Live team boards and comment notifications are accepted in Increment 3."
- The same section, Increment 4 row: "owner/grant management". Main has no grant write route.
- The 06 index rows: AT-62 "2 (team board in 3, project page and archive in 4)", AT-95 and AT-139 "2 (team board in 3)".

The gates' reasons say "The live board comes in Increment 2" (`docs/reviews/gate-i2-evidence.md`, section 3.1). The Increment 2 live board is the project board. P (AC-04): project tasks inherit project visibility. A reader of a project board can therefore read every card on it, so hidden cards cannot occur.

| Gate | Test needs | Increment 2 part (packet) | Later part |
|---|---|---|---|
| R-001, DEC-37.13: AT-100 | A team board watcher and hidden R tasks | 028: the same two runs with a project-board watcher and a task-page watcher of project P. Another user makes 50 changes to R tasks. Frames and refetches are equal. No frame carries a sequence, resume token, count, field value or revision | The team board run, Increment 3 |
| R-002, DEC-37.12: AT-101 | A task that leaves a board, watched by entitled and other watchers | None. No Increment 2 write moves a task off a project board. The project-link change (DEC-42.2) has no increment yet | The whole test on a team board after a team change, Increment 3 |
| N-005, DEC-37.12: the AT-101 reconnect case | The same | None for AT-101. AT-65 and AT-90 show no replay after a reconnect (029) | Increment 3, with AT-101 |
| R-005, DEC-37.12: AT-104 | Hidden cards in a team board column | None. 028 shows that reorder frames carry no rank | The whole test, Increment 3 |
| R-005, DEC-37.12: AT-92 | A project board and a team board | 028: the viewer and project-board parts. A Contributor without access cannot subscribe and receives no reorder frame | The team board part, Increment 3 |
| N-017, DEC-37.13: AT-108 browser cases | Two tabs, Back and Forward, a restored tab, an account switch, session expiry | 034, all cases. The gate stays as written | None |
| N-002, DEC-37.13: AT-106 with column and task locks | A project-link move, a bulk team change and an owner-only RAG change | 035: the lock-order tests for column and task rows | The AT-106 scenarios: the project-link move when its packet lands, the bulk team change in Increment 3, the RAG change in Increment 4 |
| R-014, DEC-37.11: AT-107 | A team board, a grant removal and a project page | 029: the purge on `subscription.closed` after a membership removal, the drag cancel and the editor purge. A web test drives `view.refetch` | Team board part, Increment 3. Grant removal and the viewer project page part, Increment 4 |

Except AT-108, these parts do not meet the gates as written. This packet does not move a gate. Decision 15 asks the approver to revise the gates through the decision register.

## Decisions for David

Each answer is one letter. The recommended option is first.

1. **Transport.**
   - A. WebSocket at `/api/v1/live` (recommended). One channel carries subscribe requests and frames. Nginx already routes it.
   - B. Server-Sent Events plus REST subscribe requests. No new dependency, but two channels and an Nginx buffering change.
   - C. Polling. It cannot meet DEC-17.
   - Changes: ADR-0009. Packets 027-030.
2. **WebSocket server library (new runtime dependency, DEC-11).**
   - A. `websockets==17.4` (recommended). Uvicorn selects it first. It has no dependencies of its own.
   - B. `wsproto==1.3.2`. It uses `h11`, which Uvicorn already installs.
   - Changes: `pyproject.toml`, `uv.lock` and the stack list in ARCHITECTURE.md 3.2. Packet 027. Dependabot covers it.
3. **Where the live path runs.**
   - A. In the API process. The hub listens and reads the outbox directly (recommended). It is the shortest path and needs no worker.
   - B. In the API process, with a relay task that sends `NOTIFY live` with the message to the hub.
   - C. In the worker under Procrastinate, as ARCHITECTURE.md 6.2 (P) describes.
   - Changes: ARCHITECTURE.md 6.2, 12.1 (`worker` row) and the diagram in section 6. ADR-0008 item 3.
4. **ADR-0008 dependency.**
   - A. Increment 2 live does not wait for ADR-0008 (recommended). ADR-0008 stays Proposed until the first job needs it.
   - B. Accept ADR-0008 and build the worker before the live packets.
   - Changes: ADR-0008 "How it is used" item 3 and "Validation" points 2 and 4. GATE-I2 does not change.
5. **Handshake protection.**
   - A. `Origin` check plus the CSRF token in the first `hello` message (recommended). Two controls, as for HTTP writes.
   - B. `Origin` check only.
   - C. The CSRF token in the `Sec-WebSocket-Protocol` header. Proxies and logs can record this header.
   - Changes: ARCHITECTURE.md 6.1 and 4.3. Packet 027.
6. **Board event shape.**
   - A. Board topics carry `column.changed` and `task.left_board`. Only the task topic carries `task.changed` (recommended). The client can always reload the correct column.
   - B. The ARCHITECTURE.md 6.1 table as written, with `task.changed` on board topics too.
   - Changes: the event table in ARCHITECTURE.md 6.1. Packets 026 and 029.
7. **Notification polling interval.**
   - A. 60 seconds (recommended). It meets both readings of "at most every 60 seconds". Each poll refreshes the count and, when the inbox is open, its first page.
   - B. 30 seconds. Faster fallback, twice the requests.
   - Changes: ARCHITECTURE.md 6.6. Packet 032. No C text changes.
8. **Closure at session end.** Every option keeps the SES-01 deadlines. The timer and the delivery guard stop delivery at the idle deadline, with its 30-second tolerance. They also stop it at the absolute deadline, with no tolerance. Every option locks the session row at hand-off (section d2). The options differ only for sign-out and revocation, which have no C closure time.
   - A. Sign-out sends `NOTIFY session_ended`. A 5-second reconciliation and a re-examination after each `LISTEN` reconnect cover a lost notification (recommended).
   - B. `NOTIFY session_ended` only. A lost notification leaves a quiet connection open, with no frames, until its deadline or its next frame.
   - C. The 5-second reconciliation only, with no `NOTIFY`. A sign-out closes in up to 5 seconds.
   - A later close than SES-01 permits is in no option. It needs a change to SES-01, and this design does not ask for one.
   - Changes: ARCHITECTURE.md 4.3 item 7, 6.3 and 6.4. Packet 027.
9. **Change detection and the name in "Changed by <name>".**
   - A. A New task counter `change_revision`, raised under the task row lock by every change. `TaskDetail` adds it and `updated_by` (recommended). It cannot miss a committed change.
   - B. `updated_at` compared for inequality, with `updated_by`. No migration. Two changes in the same microsecond can give the same value, so it can miss one.
   - C. The set of activity entry IDs since the editor opened. No migration. The page reload must read every new entry, so a long burst can fall outside the page.
   - Changes: packet 030 (a migration for A, the `TaskDetail` schema for A and B).
10. **Outbox retention.**
    - A. Delete rows older than 24 hours, at start-up and every hour, from the API (recommended).
    - B. Seven days, for diagnosis.
    - C. No purge until the worker exists.
    - Changes: ARCHITECTURE.md 5.5 and 6.2. The OPS-01 note and AT-133 wording. Packet 026.
11. **Notification route paths and activity classes.**
    - A. Under `/api/v1/me/notifications`. The list route is `interactive` and the count route is `background` (recommended). A user who opens the inbox then counts as active. A poll sends no marker.
    - B. The same paths. Both read routes are `background`. Opening the inbox then never refreshes the idle clock.
    - C. Under `/api/v1/notifications`, with the classes of A.
    - Changes: ARCHITECTURE.md 4.3 item 4 and 10.2. Packet 031.
12. **Limits.**
    - A. Use the P values of ARCHITECTURE.md 6.8 and the New hand-off bounds of section d2 (1-second send deadline, 50 frames or 256 KiB for each transaction) as the start values (recommended). Packet 033 measures them.
    - B. Other values that David names.
    - Changes: ARCHITECTURE.md 6.8 if B.
13. **Metrics in Increment 2.**
    - A. A summary log line every 60 seconds. The Prometheus endpoint comes later (recommended).
    - B. Add the Prometheus endpoint in packet 027. This adds a dependency or custom code.
    - Changes: ARCHITECTURE.md 13 (Live updates row). Packet 027.
14. **Live scope of Increment 2.**
    - A. Project board, task detail and assignment notifications, as the Increment 2 row states (recommended).
    - B. Also live team boards now. Team boards do not exist on main.
    - Changes: none for A. Decision 15 follows from A.
15. **Replacement gates that need team boards (DEC-37.11, DEC-37.12, DEC-37.13).**
    - A. Revise the gates through the decision register (recommended). Increment 2 acceptance runs the Increment 2 parts of "Replacement gates". The team board parts move to Increment 3 acceptance. The AT-107 grant and project page parts move to Increment 4. Reason: the C Increment rows place team boards in Increment 3 and grant management in Increment 4.
    - B. Bring the team board read route, the team board screen and the live team board into Increment 2, about three more packets. AT-107 also needs grant removal, which is Increment 4 work.
    - C. Keep the gates. Increment 2 acceptance then waits until Increments 3 and 4 deliver the parts.
    - The N-002 gate is in the same position. Packet 035 gives the lock-order tests for column and task rows. A also moves the AT-106 scenarios to the increments of their features.
    - N-017 (AT-108) needs no revision. Packet 034 runs the browser cases in Playwright before Increment 2 acceptance.
    - Changes: a new DEC that revises the replacement gates of R-001, R-002, R-005, R-014, N-005 and N-002. `docs/reviews/gate-i2-evidence.md`, section 3.1 rows. 06-delivery-and-acceptance does not change for A.
16. **When the AC-25 rule 20 fix for a team change ships.**
    - A. A small fix packet now, with the next free prefix, before packet 026 (recommended). The gap exists without live updates, and AC-28 ordering depends on it.
    - B. Inside packet 026, with `access.changed`.
    - Changes: the build plan order. The code change is the same in both: `access_change=True` and `bump_disclosure_revision()` in `update_task()` when the team changes.
17. **How the periodic clean-up runs before the worker exists (ADR-0008).**
    - A. Inside the API process on a timer, at start-up and every hour (recommended). It runs the outbox purge, the 90-day notification purge and the purge of ended sessions. The API already runs the hub. One replica runs it (DEC-28.6).
    - B. A scheduled host job that runs the operator command on each stack. The dev stack and the e2e stack have no scheduler, so retention depends on host configuration.
    - C. Wait for the ADR-0008 worker and its periodic jobs. NT-03 retention then has no trigger until the worker exists.
    - Changes: packets 026 and 031. ADR-0008 "Context" lists outbox and session purges as periodic jobs. For A, the follow-up docs packet notes that the API runs them until the worker exists.

## Risks and open items

- **OI-13 stays open.** Production needs one `LISTEN` connection on a direct or session-pooled connection. The central service owner must confirm this. Without it, live updates cannot run in production.
- **Outbox lock wait.** DEC-37.10 requires a measurement on the central instance before the Increment 2 live acceptance. A p95 of more than 50 ms starts a review of per-stream ordering (P).
- **One process.** The hub, the REST API and the `LISTEN` connection share one process (DEC-28.6). A crash drops every connection. Clients recover by reconnect and refetch.
- **Database connections (packets 053 and 055).** Each API process needs up to 34 connections, and OI-13 must allow them. The live connection pool is a share of 15, not one connection for each check. Many checks at the same moment wait for each other. A deadline timer read that waits more than 1 second closes its connection. Since packet 055 round 2, the timer reads only at a deadline, not when a connection opens.
- **Site-wide `online` (packet 053).** A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay, because this design requires the reconnect at once.
- **Blocked WebSocket.** A network path that blocks WebSocket stops live boards. Notifications still poll. No rule makes a board polling fallback necessary.
- **New dependency.** `websockets` adds supply-chain surface. Dependabot, `pip-audit` and the exact pin limit it.
- **Packet 024 overlap.** The board filters change the column reads. Packet 029 must use the filter state of packet 024.
- **Clean-up before the worker.** Decision 17 A runs the periodic purges in the API. ADR-0008 lists them as worker jobs. The move to the worker is a later decision.
- **AC-25 rule 20 gap on main.** A responsible-team change does not increment the disclosure revision today (section d3). The other changes on the list that main can make do increment it. Packet 026 or the Decision 16 fix packet closes the gap.
- **Replacement gates.** Five DEC-37 gates cannot pass as written in Increment 2 (Decision 15). Until the approver decides, Increment 2 acceptance has an open item.
- **Session lock wait.** The hand-off holds the session row `FOR SHARE`. A sign-out or an activity write can wait for one hand-off transaction. The bounded hand-off of section d2 limits the wait that one stalled client causes. Under contention, a writer can still wait longer. Packet 033 measures this wait (C, DEC-37.15).
- **Open review items (round 4).** The final Codex review found four gaps that this spec does not close. The DEC docs packet or the named build packet must close them:
  1. Late notifications (section f, AT-64). `created_at` uses the transaction start time. A notification that commits late can sort below the loaded page cutoff. The unread count then rises, but the open inbox does not show the row. Packet 031 must define a refresh that finds newly committed rows independently of `created_at`, with a test of a commit below the cutoff.
  2. Purge invalidation (section h, NT-03, RT-04). The 90-day purge publishes no invalidation. A connected inbox keeps deleted notifications until a reload. Packet 031 must publish access-filtered invalidations in the purge transaction, with a test on a connected client.
  3. AT-101 (replacement gates). The plan uses a team-change case in place of the confirmed project-link case of AT-101. The project-link case of AT-101 must stay as written and get a packet, a dependency and a gate. The team-change test is additional coverage.
  4. AT-86 (acceptance mapping). The mapping defers all of AT-86 to Increment 3. The task-topic delivery and the recipient limits for operational tasks belong in packet 028. Only the team-board departure part waits for Increment 3.
- **Grant changes.** There is no grant write route on main. The grant case of AT-88 and the re-check after a grant change wait for Increment 4.
- **The 5-second value** in AC-27 rule 18 stays P. This design uses it.
- **Old-scope check.** A frame for a task that moved needs a policy check against the old scope. `pm.policy` has no function that takes a scope instead of a task row. Packet 028 adds one.

## Follow-ups

The later docs packet makes these changes after David answers:

- **07-decision-register:** a new DEC with the answers to Decisions 1-17. For Decision 15 A, the revised replacement gates of DEC-37.11, DEC-37.12 and DEC-37.13. A note on OI-13 with the connection need of section h. ADR-0009 in the list of affected documents.
- **ARCHITECTURE.md:**
  - section 3.2: the WebSocket library and its pin
  - section 4.3 item 4: the classes of the notification routes
  - section 4.3 item 7: the deadline timer, `session_ended` and the 5-second reconciliation
  - section 6.3: the session row lock in the check before send
  - section 6 diagram: the hub reads the outbox, no worker relay
  - section 6.1: the Increment 2 topics, the board event shape, `hello`, the subprotocol and the control frames
  - section 6.2: relay steps for the live path in the API, no live consumer cursor
  - section 6.4: the `session_ended` signal
  - section 6.6: the 60-second polling interval
  - sections 5.5 and 6.2: outbox retention
  - section 12.1: the `worker` row no longer runs the live relay
  - section 13: the Live updates and Metrics rows
  - section 17: no new open question, unless David adds one.
- **ADR-0008:** "Context" and item 5 (queues): the purges run in the API until the worker exists, for Decision 17 A. "How it is used" item 3, because the live consumer moves to ADR-0009. "Validation" points 2 and 4 (the live part), the Related row and the change history. Status stays Proposed.
- **ADR-0009:** the status after the DEC.
- **ARCHITECTURE.md section 5.1:** the New `task.change_revision` column, if Decision 9 A.
- **`docs/reviews/gate-i2-evidence.md`:** for Decision 15 A, the replacement gates of R-001, R-002, R-005, R-014, N-005 and N-002 in section 3.1.
- **06-delivery-and-acceptance:** AT-133, the wording of the P outbox part. The Increment 2 row does not change.
- **04-non-functional-and-operations:** none. The OPS-01 note already fits this design.
- **01-work-management and 03-access-control:** none. No C rule changes.
- **Code packets:** packets 026-033 of the build plan. Packet 027 also updates `CLAUDE.md` and `README.md` for the new dependency, if needed.

## Acceptance criteria

- AC1: The spec gives one recommended option and at least one rejected alternative for each choice. The choices are those that "Decisions for David" lists.
- AC2: Every design statement has a basis: a C rule or DEC with its ID, P text with its source, or the mark New.
- AC3: Every file, function, route, table, column and setting that the spec names as existing is present on main at `b48b8c0`.
- AC4: The build plan lists ordered packets with scope, migrations, acceptance tests and dependencies.
- AC5: The acceptance mapping covers RT-01-RT-07, NT-01-NT-03, AC-21 and AC-27. It also covers every AT-nn that names RT, AC-27, AC-29, live updates, reconnect, reorder or notifications. It also covers every DEC-37 replacement gate on these tests.
- AC6: "Decisions for David" covers at least the transport, the relay host, the ADR-0008 dependency, the polling interval and the idle-clock rule. Each decision has 2-4 options, a recommendation and its effect.
- AC7: `docs/adr/0009-live-updates.md` exists in the ADR-0008 format, with Status Proposed and CRLF line endings.
- AC8: The packet changes no code, no requirement document, no ARCHITECTURE.md and no ADR-0008.

## Security considerations

- This packet changes no code. It has no direct security impact.
- The design itself has security content. Reviewers must examine it:
  - Auth and authz: the handshake checks, subscription checks, the check before send and the session row lock (sections a, d and d2).
  - Database privileges: new runtime grants in packets 026 and 031 only. The spec names each one.
  - Input handling: client messages have a size and rate limit. The server accepts only the `pm.live.v1` subprotocol and known message types.
  - Secrets: no token in the URL, in `NOTIFY` payloads or in logs. The `session_ended` payload is the session row ID only.
  - Data exposure: frames hold identifiers only (DEC-29.1). Access controls apply at subscribe and at every hand-off.
  - Network: one more long-lived connection per tab through the existing proxy. One `LISTEN` connection to the database.
  - Dependency: one new pinned runtime package (Decision 2).

## Test guidance

- AC1, AC2, AC6 -> review of this spec and the PR draft.
- AC3 -> a search for each name on main. The PR draft lists the result.
- AC4, AC5 -> review of the build plan and the acceptance mapping tables.
- AC7 -> a Python check that every line of `docs/adr/0009-live-updates.md` ends with CRLF.
- AC8 -> `git diff --name-only origin/main...HEAD`.

Cases for the build packets (New):

- 027 and 028: a sign-out that commits between the session read and the hand-off, in both orders. No frame leaves after the commit. The connection closes with `session_ended`.
- 027: a lost `session_ended` notification. The reconciliation closes the connection within 5 seconds. A `LISTEN` reconnect closes it at once.
- 030: an assignee change by another user shows "Changed by <name>". A later save with the base `detail_revision` succeeds.
- 030: a change whose transaction starts before the editor opens and commits after it still shows the notice.
- 026 and 028: an operational-task team change while an old-team user has the task page and the inbox open. The disclosure revision rises. The task page closes, and the inbox refetch omits the entry.
- 034: the AT-108 browser cases in Playwright.
- 027: no frame and no heartbeat after the absolute deadline, with no tolerance.
- 028: a team change sends no frame to an unrelated connected user.
- 031: the 90-day purge removes a 91-day row and keeps an 89-day row.
- 032: with the connection blocked and the inbox open, a new notification appears within one interval. The poll requests carry no marker.
- 026 and 031: the new runtime grants, asserted as the runtime role.

## Review rounds

- Round 1 (`e32c74a`): first version.
- Round 2: fixes for seven review findings:
  1. The replacement gates AT-100, AT-101, AT-104, AT-107 and AT-92: split into Increment 2 parts and later parts, with Decision 15.
  2. The session row lock at hand-off (section d2).
  3. A lost `session_ended` notification: re-examination after a `LISTEN` reconnect, closure on a failed session step and a 5-second reconciliation.
  4. The RT-03 notice for assignee changes, through the newest activity entry.
  5. The polling fallback also refreshes an open inbox page.
  6. The runtime role grants of packets 026 and 031.
  7. AT-96 and AT-132 in the mapping.
- Round 3: fixes for three review findings:
  1. A responsible-team change is an access change under AC-25 rule 20. Section d3 and Decision 16.
  2. RT-03 change detection uses a New task counter, not activity order. Decision 9.
  3. The AT-108 browser cases get packet 034. The N-002 gate gets packet 035 and joins Decision 15.
- Round 4: fixes for four review findings, and a full pass for the same kinds of gap:
  1. A control frame goes only to an affected view. The affected views table and the "No broadcast" rule.
  2. The 30-second tolerance applies to the idle deadline only. A delivery guard stops every frame at both deadlines. Decision 8 rewritten.
  3. The notification purge has a trigger, an owner and a check. Decision 17.
  4. AT-29, AT-31 and AT-120 in the mapping. The full pass added AT-30, AT-34 and AT-69, the session-purge catch-up of AT-133 and the table of periodic and recovery tasks.
- Round 5 (Hermes, after David's PM-12 A): the bounded hand-off of section d2 fixes the one session finding of the round 4 review. The other four findings are open items under "Risks and open items".
- Round 6 (Hermes, after David's PM-13 A): the bounded hand-off claims and the packet 027 test cover the stalled-send bound only. The total writer wait stays the DEC-37.15 measurement.

## Decision log

- 2026-12-07: The design keeps the documented choices where a C rule binds them. It adds New proposals only where the documents leave a gap.
- 2026-12-07: Recommend the hub reads the outbox directly in the API. Reason: DEC-30.2 allows it, one replica needs no relay hop, and Increment 2 has no job for the worker.
- 2026-12-07: Recommend column events on board topics. Reason: the client cannot place a task that it did not load.
- 2026-12-07: Recommend a fixed 60-second polling interval. Reason: "at most every 60 seconds" (RT-04) has two readings, and 60 seconds meets both.
- 2026-12-07 (round 2): Lock the session row at hand-off. Reason: `check_session()` is a plain `SELECT`, and a sign-out does not take the `disclosure_revision` lock.
- 2026-12-07 (round 2): Do not move a replacement gate. Reason: the gates are C. Decision 15 asks the approver.
- 2026-12-08 (round 3): Use a task counter for RT-03. Reason: `now()` is the transaction start time, so activity order is not commit order.
- 2026-12-08 (round 3): Run the AT-108 browser cases in a build packet, not a gate revision. Reason: Playwright is the agreed tool (DEC-38), and the harness exists.
- 2026-12-08 (round 5): Bound each hand-off with a send deadline, a batch budget and a rollback on timeout. Reason: the locks of section d2 must not wait on a socket that a client stopped reading.
- 2026-12-08 (round 4): Decide affected views from the `access.changed` payload. Reason: AC-29 rule 2 allows a control only for an affected view, and the hub keeps no state for each connection.
- 2026-12-07: No test plan. Reason: the packet holds no code and no test. The acceptance mapping in this spec replaces it.
- 2026-12-07: No entry in `log/` and no `CHANGELOG.md` line. Reason: `.github/scripts/validate_pr.py` counts `log/` as code, so the PR then needs a test plan. This decision log holds the reasoning instead. `CHANGELOG.md` records shipped behaviour, and this packet ships none.
