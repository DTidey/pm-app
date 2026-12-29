# ADR-0009: Live updates transport and publishing

| | |
|---|---|
| **Status** | Accepted (DEC-45, 2026-12-08) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "Proposed" |
| **Date** | 2026-12-07 |
| **Related** | Design spec `docs/specs/025-live-updates-design.md` (packet 025). ARCHITECTURE.md sections 4.3 (SES-01 implementation), 6 (real-time collaboration) and 12.1 (topology). ADR-0008 (job queue, Accepted by DEC-52.1). Rules RT-01-RT-07, NT-01-NT-03 (01-work-management), AC-27 and AC-29 (03-access-control), SES-01 (04-non-functional-and-operations). Decisions DEC-17, DEC-28.6, DEC-29.1, DEC-29.3, DEC-30.2, DEC-31.5 and DEC-37.10. Open item OI-13. DEC-45 (07-decision-register) accepts this ADR (revised 2026-12-08, DEC-45) (revised 2026-12-20, DEC-52.1) Superseded by DEC-52.1: "ADR-0008 (job queue, Proposed)." Design spec `docs/specs/147-increment-4-design.md` (Increment 4) and DEC-62 (added 2026-12-29, DEC-62) |

## Context

Increment 2 adds the live part of the first usable slice. Changes made by one user appear for other viewers within about 1 second (DEC-17, RT-01).

The documents already fix these points (C):

- Events are invalidation-only. The client refetches through the REST API. There is no replay (DEC-29.1).
- PostgreSQL `LISTEN/NOTIFY` is the fan-out. There is no Redis and no separate live-event service (DEC-30.2).
- One API replica with one Uvicorn worker process serves all live connections (DEC-28.6, ARCHITECTURE.md 6.7).
- Every change writes its events to an outbox in the same transaction. A short advisory lock just before commit orders them (DEC-37.10).
- A check before send runs against committed access state for every frame (DEC-29.3, DEC-37.14).

Two choices stay open in the documents:

1. **The transport.** ARCHITECTURE.md 6.1 proposes a WebSocket (P). No decision records it. Uvicorn has no WebSocket library installed on main.
2. **The publishing path.** ARCHITECTURE.md 6.2 proposes an outbox relay in the worker process under Procrastinate (P). That relay depends on ADR-0008, which is Proposed. DEC-30.2 also allows a second option: "the hub reads the outbox directly when notified".

Main has no worker container. Procrastinate is only in the `spike` dependency group. Increment 2 has no job that needs a worker.

## Decision drivers

- **Latency:** p95 at most one second from the saved acknowledgement to the paint in another browser (04-non-functional-and-operations, live update delivery row).
- **Access safety:** no frame under old authority after a revocation commits. No disclosure of a task that the recipient cannot read (AC-27).
- **Simple operations** (quality goal 5): no new service and no new container for Increment 2.
- **Stack fit** (DEC-11, DEC-15): FastAPI, psycopg 3 and PostgreSQL 17. The design names and pins each new runtime dependency.
- **Independence:** Increment 2 must not wait for a decision that it does not need.

## Options considered

### Transport

| Option | Assessment |
|---|---|
| **WebSocket at `/api/v1/live`** | One channel for subscribe requests and frames. Nginx already routes the path with the upgrade headers. Needs one WebSocket library for Uvicorn. **Chosen** |
| Server-Sent Events plus REST subscribe requests | FastAPI 0.165 has an SSE module, so no new library. But subscriptions need separate `POST` requests that the server ties to one open stream. Nginx buffering needs a change. **Rejected** |
| Polling | Cannot meet DEC-17 without one request every second for each viewer. **Rejected** |

### Publishing path

| Option | Assessment |
|---|---|
| **Hub in the API reads the outbox directly** | The write transaction inserts outbox rows and calls `pg_notify('outbox', '')`. The hub listens on one dedicated connection and reads `pos > cursor` in order. The cursor is in memory, because a restart ends every connection. No worker. **Chosen** |
| Relay task in the API sends `NOTIFY live` with the message | The first option of DEC-30.2. In one process it adds a hop, a payload size limit and a `prev_pos` check. **Rejected** |
| Relay in the worker under Procrastinate (ARCHITECTURE.md 6.2, P) | Needs ADR-0008 accepted, Procrastinate at runtime and a `worker` container. Adds one process to the commit-to-send path. **Rejected for the live path** |
| `NOTIFY` with the payload, no outbox | PostgreSQL drops notifications for a listener that is not connected. The hub cannot read a missed range. **Rejected** |

## Decision

1. Use **one WebSocket per browser tab** at `/api/v1/live`, inside the API process. The subprotocol is `pm.live.v1`.
2. Install the **`websockets`** library for Uvicorn, pinned exactly as `websockets==17.4` (DEC-45.2). (revised 2026-12-08, DEC-45) Superseded by DEC-45: "pinned exactly. The design spec names the pin as a decision for the approver."
3. Protect the handshake with the session cookie, an `Origin` check against the service origin and the CSRF token in the first client message.
4. Write events to the **outbox** in `run_protected_write()`, under the advisory lock of DEC-37.10. Call `pg_notify('outbox', '')` in the same transaction.
5. The **live hub reads the outbox directly**. It runs in the API process, on one dedicated `LISTEN` connection outside the SQLAlchemy pool. It also listens on `disclosure_changed` and `session_ended`.
6. The hub keeps its cursor in memory. At start-up it starts at the highest committed `pos`. It reads every second as well as on each notification. It skips permanent gaps.
7. The API process deletes outbox rows older than 24 hours, at start-up and every hour. DEC-45.10 selects the 24-hour value. (revised 2026-12-08, DEC-45) Superseded by DEC-45: "The 24-hour value is a proposal for the approver." The same timer runs the 90-day notification purge (NT-03) and the purge of ended sessions until the ADR-0008 worker exists.
8. The hand-off transaction locks the `disclosure_revision` row and then the session row `FOR SHARE`. A sign-out or a suspension that commits first stops the frame. One that comes later waits for the hand-off.
9. Every write that AC-25 rule 20 lists writes `access.changed` with its disclosure revision bump. This includes a responsible-team change, which main does not treat as an access change today (design spec, section d3).
10. A control frame goes only to a view whose access result changed. An unrelated connected user receives no frame (AC-27 rule 14, AC-29 rule 2).
11. A delivery guard stops every frame at the idle deadline, with its 30-second tolerance, and at the absolute deadline, with no tolerance (SES-01).
12. A failed session step at hand-off closes the connection. After every `LISTEN` reconnect, and every 3 seconds, the hub examines the sessions of its open connections. A lost `NOTIFY session_ended` delays a closure by at most 5 seconds. The 5 seconds are one 3-second interval, a 1-second query limit and a 1-second close frame (spec 027). (revised 2026-12-20, DEC-50.12) Superseded by DEC-50.12: "After every `LISTEN` reconnect, and every 5 seconds, the hub examines the sessions of its open connections. A lost `NOTIFY session_ended` therefore delays a closure by at most 5 seconds."

The ADR-0008 jobs consumer is not part of this decision. When the worker exists, it reads the same outbox with its own persisted cursor.

### Increment 3 additions (DEC-52)

(added 2026-12-20, DEC-52)

DEC-52.16 approves the Increment 3 design of spec 065. DEC-52.14 decides the live events of the CF-10 job. Increment 3 adds these parts to the live path:

- P (spec 065, DEC-52.16): the topic `team-board:{team_id}`. Its subscribe check is `TEAM_BOARD_READ`, the check of the REST read (AC-27 rule 2). It carries `column.changed` and `task.left_board` (DEC-45.6).
- P (spec 065, DEC-52.16): a team change and a project-link change write `task.left_board` on the team board. The check of the frame holds the old scope. The frame never names the destination project or team.
- P (spec 065, DEC-52.16): the hub screens each team board item with its task check before the item enters the queue. A fold counts only screened items. The hand-off recomputes the fold from the changes that are still authorised.
- P (spec 065, DEC-52.16): the coarse change `comments`. A comment add, edit, hide or unhide writes `task.changed {change: comments}` on the task topic. It also writes `column.changed {change: comments}` on every board of the task. The client treats a `comments` change as a purge of the discussion of that task. It drops the cached comment pages and the cached link preview of the task. It raises its purge generation and discards any response to an earlier request. Every tab applies the same purge. The purge applies on a `comments` event, a folded `view.refetch` and a reconnect (I3-06).
- C (DEC-52.14): the CF-10 job writes one grouped outbox event. The hub expands it for each board column and recipient. Reason: the outbox commit lock stays short (DEC-37.10).
- P (spec 065, DEC-52.16): the grouped event is `field.values_changed`, with the changed task IDs grouped by board column. At hand-off, a frame from a CF-10 change reaches a watcher only under one condition. The watcher passes both current task access and originating-scope access for the same task. This applies to column frames and task-page frames. The OR rule of the old-scope check does not apply to these frames.
- P (spec 065, DEC-52.16): the jobs consumer of the ADR-0008 relay reads the same outbox with its cursor in `outbox_relay_progress` (DEC-52.1). The live path still does not use the relay (DEC-45.3).
- P (spec 065, DEC-52.16): Increment 3 adds the jobs consumer (DEC-52.1). When the ADR-0008 jobs consumer exists, the purge also keeps the rows after its persisted cursor. `purge_outbox()` reads that cursor in `outbox_relay_progress`. Thus the relay does not lose a CF-10 event. Decision item 7 keeps its schedule and its 24-hour value.

### Increment 4 additions (DEC-62)

(added 2026-12-29, DEC-62)

DEC-62.18 approves the Increment 4 design of spec 147. DEC-62.8 decides the live event of a project archive or restore. Increment 4 adds these parts to the live path:

- P (spec 147, DEC-62.18): the topic `project:{project_id}`. Its subscribe check is the check of the REST project read, `visible_projects()` (AC-27 rule 2). A Portfolio viewer can subscribe to a readable project page (AC-27 rule 3).
- P (spec 147, DEC-62.18): the event `project.changed {sub, project_id, change}` on this topic. The `change` values are `detail`, `updates`, `risks_issues`, `counts`, `fields`, `archive` and `withdrawn`. They never carry field keys or values (AC-27 rule 6).
- P (spec 147, DEC-62.18): the outbox row of `project.changed` holds `changed_keys`. The hub reads it to skip viewers. No client frame holds it.
- P (spec 147, DEC-62.18): a `counts` event needs no new writer. The hub maps the project board events that change column totals to `project.changed {change: counts}` for the project page.
- P (spec 147, DEC-62.18): `AccessWatcher` also re-checks `project:` subscriptions. An unreadable one gets `subscription.closed {reason: access}`.
- C (DEC-62.8): a project archive or restore writes one grouped outbox event, `project.archive_changed`. The hub expands it into the frames of each recipient. Reason: the outbox commit lock stays short (DEC-37.10).
- C (DEC-62.8): for an archive, the hub sends `task.left_board` for each task on the open project board and team boards, to entitled recipients only. It also sends `task.changed {change: archive}` to open task pages. This keeps "the hub sends a 'task left this board' event" (DEC-29.1).
- C (DEC-62.8): for a restore, tasks re-enter the boards. The hub sends `column.changed {change: archive}`. P (spec 147, DEC-62.18): it also sends `task.changed {change: archive}` to open task pages.
- P (spec 147, DEC-62.18): the event holds the project ID only. The hub finds the open views by a query that uses `visible_tasks()` of the recipient. Each frame passes the check before send (DEC-29.3). `OutQueue` folds many frames into one `view.refetch` at its limits.

## Consequences

### Positive

- **No worker for Increment 2.** The live part does not depend on ADR-0008 or Procrastinate. ADR-0008 can stay Proposed until the first job needs it.
- **Short path.** Commit, notification, one outbox read, the check before send and the frame. No extra process.
- **One channel.** Subscribe requests, frames and controls use one connection. The server keeps no state after the connection closes.
- **No new service.** PostgreSQL carries the fan-out (DEC-30.2).
- **Room for a second replica.** Each replica can listen and read the outbox itself. Reconnects need no server state (DEC-29.1).

### Negative and risks

- **New runtime dependency:** `websockets`. Dependabot and `pip-audit` cover it.
- **One process:** the REST API, the hub and the `LISTEN` connection share one process. A crash drops every connection. Clients reconnect and refetch.
- **Database connections:** the API needs its pool plus one session-level `LISTEN` connection. The central service must allow this (OI-13).
- **Lost notifications:** PostgreSQL drops a notification while the `LISTEN` connection is down. The outbox read recovers events. The session reconciliation every 3 seconds recovers a lost `session_ended` within 5 seconds (DEC-50.12). (revised 2026-12-20, DEC-50.12) Superseded by DEC-50.12: "The 5-second session reconciliation recovers a lost `session_ended`."
- **Session lock wait:** a sign-out or an activity write can wait for one hand-off transaction, normally a few milliseconds. A 1-second send deadline with a rollback limits the wait when a client stops reading.
- **Outbox lock wait:** every event-writing transaction takes one advisory lock just before commit. DEC-37.10 requires a measurement on the central instance when it exists, and before the Increment 7 pilot (DEC-50.17). (revised 2026-12-20, DEC-50.17) Superseded by DEC-50.17: "DEC-37.10 requires a measurement on the central instance before the Increment 2 live acceptance."
- **ADR-0008 text:** its live consumer and validation points 2 and 4 describe the worker path. A docs packet must align ADR-0008 with this ADR.
- **Blocked WebSocket:** a network that blocks WebSocket stops live boards. Notifications fall back to polling (RT-04).

## Validation

The build packets of the design spec verify this decision:

1. A rolled-back write produces no outbox row and no notification.
2. Events reach the hub in `pos` order. The hub skips a rolled-back `pos`.
3. After a lost `LISTEN` connection, the hub reads the missed range before it continues.
4. A revocation that commits during a send hands no frame under the old authority to the socket (AT-102).
5. A connection closes at the idle deadline while frames and heartbeats continue (AT-89).
6. A sign-out that commits between the session read and the hand-off lets no frame out after the commit. A lost `session_ended` notification closes the connection within 5 seconds.
7. An operational-task team change closes the old-team user's task page subscription, and the inbox refetch omits the entry. An unrelated connected user receives no frame.
8. No frame, also no heartbeat, leaves after the absolute deadline.
9. A handshake with another `Origin`, or without the `hello` token, gets no frames.
10. The live-update metric passes at p95 one second or less (AT-130). The outbox lock wait is measured on the central instance when it exists, and before the Increment 7 pilot (DEC-37.10, DEC-50.17). (revised 2026-12-20, DEC-50.17) Superseded by DEC-50.17: "Packet 033 measures the outbox lock wait on the central instance (DEC-37.10)."

If points 2-4 or 6-8 fail, re-open this ADR. The worker relay of ARCHITECTURE.md 6.2 is then the fallback.

## Change history

| Date | Change |
|---|---|
| 2026-12-07 | First draft, with the packet 025 design spec. Status Proposed |
| 2026-12-07 | Review round 2: the session row lock at hand-off, the closure on a failed session step, and the 5-second session reconciliation. Status stays Proposed |
| 2026-12-08 | Review round 3: a responsible-team change writes `access.changed` with the disclosure revision bump (AC-25 rule 20). Status stays Proposed |
| 2026-12-08 | Review round 4: control frames only for affected views and the delivery guard at both session deadlines. The periodic purges run in the API until the worker exists. Status stays Proposed |
| 2026-12-08 | Review round 5: a send deadline, a batch budget and a rollback bound each hand-off, so a stalled client cannot hold the locks. Status stays Proposed |
| 2026-12-08 | DEC-45, the answer "all A" of David Tidey to the 17 decisions of the design spec. Status Accepted. Decision item 2 names the pin `websockets==17.4` (DEC-45.2). Decision item 7 names the 24-hour value as selected (DEC-45.10). The Related row names DEC-45. Old text is in "Superseded by DEC-45" notes |
| 2026-12-20 | DEC-50.12: decision 12 and the "Lost notifications" risk state both values. The hub examines the sessions every 3 seconds. A lost `session_ended` closes the connection within 5 seconds. Old text is in "Superseded by DEC-50.12" notes. Status stays Accepted |
| 2026-12-20 | DEC-50.17: the "Outbox lock wait" risk and validation point 10 move the run on the central instance. It comes when the instance exists, and before the Increment 7 pilot. Old text is in "Superseded by DEC-50.17" notes. Status stays Accepted |
| 2026-12-20 | DEC-52, the Increment 3 design answers. New section "Increment 3 additions (DEC-52)": the team board topic, the `comments` change and the grouped `field.values_changed` event (DEC-52.14), as decided design. The Related row names ADR-0008 as Accepted (DEC-52.1). The additions also state the client purge of a `comments` change and the outbox purge after the jobs consumer cursor, once that consumer exists. Old text is in a "Superseded by DEC-52.1" note. Status stays Accepted |
| 2026-12-29 | DEC-62, the Increment 4 design answers ("all A"). New section "Increment 4 additions (DEC-62)": the `project:{project_id}` topic, the `project.changed` change values and the grouped `project.archive_changed` event (DEC-62.8), as decided design. The Related row names spec 147 and DEC-62. No old text replaced. Status stays Accepted |
