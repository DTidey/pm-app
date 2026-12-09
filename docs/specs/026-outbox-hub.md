# Build the outbox and the live hub core (API only)

**Spec file:** `docs/specs/026-outbox-hub.md`  
**Spec slug:** outbox-hub  
**Status:** Draft  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-08

## Problem statement
- DEC-45 (07-decision-register, section 5.24) approves the live updates design of spec 025 ("all A", David Tidey, 2026-12-08). ADR-0009 records the transport and publishing choice.
- Packet 026 is the first build packet of that design (spec 025, "Build plan", 026). Main has no outbox, no `LISTEN` connection and no hub.
- The later live packets (027 to 033) need these parts first:
  - an outbox row for every live event, in the same transaction as the write (ARCHITECTURE.md 6.2)
  - the global `pos` order without a global gate (DEC-37.10)
  - the internal signals `disclosure_changed` and `session_ended` (spec 025, sections d and d2)
  - a hub in the API process that reads the outbox in `pos` order (DEC-45.3)
  - the 24-hour outbox purge (DEC-45.10, DEC-45.17).
- Expected outcome:
  - Every Increment 2 write of spec 025, section c, writes its events to the outbox in its transaction. A rejected write writes none.
  - Every disclosure revision increment writes `access.changed` and sends `NOTIFY disclosure_changed`.
  - Sign-out and a sign-in that replaces a session send `NOTIFY session_ended` with the session row ID.
  - The hub receives every committed event once, in `pos` order, also after a lost `LISTEN` connection.
  - No client-facing transport. A test interface of the hub receives the events.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-45.3 | C | 07-decision-register.md, section 5.24 | The hub runs in the API process, listens on PostgreSQL and reads the outbox directly |
| DEC-45.4 | C | 07-decision-register.md, section 5.24 | No worker, no Procrastinate and no job queue. ADR-0008 stays Proposed |
| DEC-45.6 | C | 07-decision-register.md, section 5.24 | The write events name a board column (`column.changed`) or a task (`task.changed`) |
| DEC-45.8 | C | 07-decision-register.md, section 5.24 | Sign-out sends `NOTIFY session_ended`. The closure itself is packet 027 |
| DEC-45.10 | C | 07-decision-register.md, ARCHITECTURE.md 5.5 | The outbox purge deletes rows older than 24 hours |
| DEC-45.17 | C | 07-decision-register.md, ARCHITECTURE.md 5.5 | The API process runs the outbox purge at start-up and every hour |
| DEC-37.10 | C | 07-decision-register.md, ARCHITECTURE.md 6.2 | The outbox advisory lock just before commit, `pos` from `nextval()`, no lock for a write with no events |
| DEC-29.1 | C | 07-decision-register.md | Events hold identifiers and a coarse change type only |
| DEC-30.2 | C | 07-decision-register.md | PostgreSQL `LISTEN/NOTIFY` is the fan-out. "The hub reads the outbox directly when notified" |
| DEC-31.5 | C | 07-decision-register.md | The `LISTEN` connection uses TLS to the central instance, with the runtime role |
| AC-25 rule 20 | C | 03-access-control.md | Every disclosure revision increment publishes `access.changed`, also the team change of packet 036 |
| AC-27 rules 6 and 14 | C | 03-access-control.md | Outbox payloads hold identifiers only. `pos` and `access.changed` stay inside the server |
| AC-28 | C | 03-access-control.md | The server denies a write by an old-team user that waits on the team change. That write writes no outbox row |
| AT-133 (outbox part) | C / P | 06-delivery-and-acceptance.md | The outbox purge runs at start-up and every hour (C, DEC-45.10, DEC-45.17) |
| OI-12 | O | 07-decision-register.md | The runtime role gets exactly the privileges that the outbox needs |
| OI-13 | O | 07-decision-register.md | Stays open. The hub needs one direct or session-pooled `LISTEN` connection |

AT mapping:
- AT-133 (C / P): the outbox part of the start-up catch-up. The session-purge part is packet 027.
- AT-120 (C, Increment 4): groundwork. A rejected write rolls back, so it writes no outbox row (spec 025, "Acceptance mapping").
- AT-100 (C): groundwork for the R-001 gate. No `pos` leaves the hub. The gate itself is packet 028.
- AT-102 (C / P): groundwork. `NOTIFY disclosure_changed` exists. Packet 028 uses it.
- AT-106 (C, AC-28): the team change keeps its ordering with the outbox step added. Packet 035 extends the lock-order tests.

## Sources
- Spec 025, these sections:
  - section b (events), section c (publishing), sections d and d2 (signals), section d3 (team change)
  - section h (limits and operations), section i (failure modes)
  - "Build plan" 026, "Acceptance mapping" and "Risks and open items".
- ARCHITECTURE.md 5.5, 6, 6.1, 6.2, 6.4, 6.5 and 12.1, as DEC-45 revised them.
- ADR-0009 (Accepted). ADR-0008 (Proposed): this packet uses no part of it.
- Packet 036 (`docs/specs/036-team-change-access.md`): the team change already takes `disclosure_revision` `FOR UPDATE` and calls `bump_disclosure_revision()`.

## Scope
In scope:
- The event collector and the commit step in `run_protected_write()`.
- The events of the Increment 2 writes of spec 025, section c.
- `access.changed` and `NOTIFY disclosure_changed` from `bump_disclosure_revision()`.
- `NOTIFY session_ended` from `delete_session()`, which `logout()` and `callback()` call.
- The hub: the `LISTEN` connection, the in-memory cursor, the ordered batch read, the gap skip and the `LISTEN` reconnect. A test interface receives the events and the signals.
- The outbox purge at start-up and every hour, in the API process.
- Migration `0007` with the runtime grants.
- Tests on PostgreSQL 17 in testcontainers. `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Packet 027 and later:
  - the WebSocket endpoint, the `websockets` dependency and subscriptions
  - the check before send, the session hand-off, the delivery guard and the session purge
  - notifications, polling, web changes and metrics.
- The use of `disclosure_changed` and `session_ended` by the hub. This packet only receives them and gives them to the test interface.
- The ADR-0008 worker, the job queue and `outbox_relay_progress`.
- Packet 037 (search). This packet does not touch search code.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. Refer to "Follow-ups".

## Assumptions
- The writes that publish events are the writes of the spec 025, section c, table. Project create and team create, rename and description writes publish nothing. No Increment 2 topic shows them.
- A write that changes nothing publishes nothing. Examples are a move to the current state, an existing assignee and a role change to the same role.
- A board column event goes to the boards where the task appears. The hub of packet 028 sends it only to `project-board` topics in Increment 2. The team board part waits for Increment 3.
- Packet 037 runs in parallel from main `3896e0b`. If it adds a migration, it uses revision `0008` with `down_revision` `0006`. Hermes re-points the `down_revision` of the packet that merges second.

## Proposed behavior / API
### Public interface
- No route, body, answer or header changes. No web change.
- New package `pm.live`:
  - `pm.live.models`: the table `outbox` and the sequence `outbox_pos`.
  - `pm.live.outbox`: the event types, the collector `OutboxEvents` and the commit step `publish()`.
  - `pm.live.channels`: the channel names and `notify()`.
  - `pm.live.hub`: `LiveHub`, the hub.
  - `pm.live.purge`: `purge_outbox()` and the hourly timer.
  - `pm.live.runtime`: starts and stops the hub and the purge timer in the API lifespan.
- `pm.policy.write`:
  - `WriteAuthority` gets the field `events`, an `OutboxEvents` collector for the transaction.
  - `run_protected_write()` calls `publish()` after the work function and before the commit.
  - `bump_disclosure_revision(connection, events, change)` also adds `access.changed` with `change` and sends `NOTIFY disclosure_changed`.
- `pm.auth.sessions.delete_session()` returns the deleted session ID and sends `NOTIFY session_ended` with it.

### Commit step (DEC-37.10, spec 025 section c)
`run_protected_write()` creates a new collector for each attempt. After the work function returns, `publish()` does these steps in order:
1. When the collector is empty, it does nothing. A write with no events takes no lock (C, DEC-37.10).
2. `SET CONSTRAINTS ALL IMMEDIATE`.
3. `SET LOCAL lock_timeout = '2s'` (P, ARCHITECTURE.md 6.2).
4. `SELECT pg_advisory_xact_lock(<outbox order key>)`. The key is a fixed constant.
5. One `INSERT` for each event, in the order that the service raised them, with `pos = nextval('outbox_pos')`, a new UUIDv7 `id`, the event type and the payload.
6. `SELECT pg_notify('outbox', '')`. PostgreSQL delivers it at commit only.

Then the transaction commits. A lock timeout (SQLSTATE 55P03) uses the existing retry path of `run_protected_write()`: three retries, then `503` with `Retry-After: 1`.

### Outbox row (migration `0007`)

| Column | Type | Rule |
|---|---|---|
| `id` | `uuid` | Primary key. UUIDv7 from Python (DEC-31.5) |
| `pos` | `bigint` | Not null, unique (`uq_outbox_pos`). From `nextval('outbox_pos')` |
| `created_at` | `timestamptz` | Not null, default `now()` |
| `event_type` | `text` | Not null. Check `ck_outbox_event_type`: one of the event types below |
| `payload` | `jsonb` | Not null. Check `ck_outbox_payload`: a JSON object |

Runtime role grants (OI-12): `INSERT`, `SELECT` and `DELETE` on `outbox`, and `USAGE` on `outbox_pos`. There is no `SELECT` or `UPDATE` on the sequence, because the hub reads `max(pos)` from the table. `LISTEN`, `NOTIFY` and advisory locks need no grant. The downgrade drops the table and the sequence.

### Event types
Event types: `column.changed`, `task.left_board`, `task.changed`, `notifications.changed` and `access.changed`. No Increment 2 write publishes `task.left_board` (spec 025, section b). The check allows it, so packet 028 needs no migration for it.

Payload keys. Every ID is a UUID string. A payload holds no title, text, name, field value, rank, count or `pos` (C, DEC-29.1, AC-27 rule 6):

| Event | Keys |
|---|---|
| `column.changed` | `task_id`, `project_id` (null for an operational task), `team_id`, `boards` (`project`, `team` or both), `column` (a workflow state), `change`. A team change adds `old_team_id` |
| `task.changed` | `task_id`, `project_id`, `team_id`, `change`, `fields` (the changed field keys). A team change adds `old_team_id` |
| `task.left_board` | `task_id`, `project_id`, `team_id`, `boards`. No Increment 2 write publishes it |
| `notifications.changed` | `user_id` (the recipient), `task_id` |
| `access.changed` | `kind` (the audit or activity action name) and the IDs and states before and after the change: `user_id`, `from_role`, `to_role`, `team_id`, `task_id`, `project_id`, `from_team_id`, `to_team_id` |

`PAYLOAD_KEYS` in `pm.live.outbox` holds this table (Codex round 3). The collector refuses a payload outside it. The hub checks every event against it.

`change` is one value of the P list of ARCHITECTURE.md 6.1. This packet uses `created`, `detail`, `workflow`, `scope` and `order`.

### Writes and their events (spec 025, section c)

| Write | Events, in this order |
|---|---|
| Task create (`create_task()`) | `column.changed {created}` for the To Do column |
| Task move (`move_task()`) to another state | `column.changed {workflow}` for the old column, the same for the new column, `task.changed {workflow}` |
| Task reorder (`reorder_task()`) | `column.changed {order}`, with `boards` the reordered board only. Only when the non-archived order of the column changes |
| Task edit of title or description (`update_task()`) | `column.changed {detail}`, `task.changed {detail}` with `fields` |
| Team change (`update_task()`) | `column.changed {scope}`, `task.changed {scope}`, then `access.changed {kind: task.team_changed}` with `task_id`, `project_id`, `from_team_id` and `to_team_id` |
| Assignee added (`add_assignee()`) | `column.changed {detail}`, `task.changed {detail}` with `fields: ["assignees"]`, then `notifications.changed` when the write records a notification |
| Assignee removed (`remove_assignee()`) | `column.changed {detail}`, `task.changed {detail}` with `fields: ["assignees"]` |
| Role change, suspension, reactivation (`users/service.py`, `_write()`) | `access.changed {kind}` with `user_id`. A role change adds `from_role` and `to_role` |
| Membership add and remove (`memberships/service.py`) | `access.changed {kind}` with `team_id` and `user_id` |
| Team retirement (`retire_team()`) | `access.changed {kind: team.retired}` with `team_id` |

An edit that changes the text and the team publishes the `detail` events, then the `scope` events, then `access.changed`. This follows the activity rule: one event for each kind of change (ACT-01).

### Signals
- `bump_disclosure_revision()` runs `SELECT pg_notify('disclosure_changed', '')` in the transaction of the increment (P, ARCHITECTURE.md 6.4).
- `delete_session()` deletes the row with `RETURNING id`. When it deleted a row, it runs `SELECT pg_notify('session_ended', '<session id>')`. The payload is the session row ID, never the token or its hash (spec 025, section d).
- `logout()` and `callback()` call `delete_session()`. So sign-out and a sign-in that replaces a session send the signal. `purge_sessions()` and `suspend_user()` send none (spec 025, section d2).

### Hub (spec 025, section c, hub side)
1. `LiveHub.run()` opens one psycopg `AsyncConnection` in autocommit mode, outside the SQLAlchemy pool. It uses the runtime database URL and the same TLS connect arguments as the engine. It also sets libpq TCP keepalives on this connection only. It runs `LISTEN outbox`, `LISTEN disclosure_changed` and `LISTEN session_ended`.
2. At the first start, after the `LISTEN` commands, the hub sets its cursor to `coalesce(max(pos), 0)` of `outbox`. There is no replay (C, RT-07).
3. The hub reads `pos > cursor ORDER BY pos LIMIT 500` through the runtime engine. It reads again until a batch has fewer than 500 rows. It reads after each `outbox` notification and at least once every second.
4. The hub gives each event to the test interface in `pos` order. Then the cursor moves to the `pos` of that event. A missing `pos` is a permanent gap, and the read skips it (C, DEC-37.10).
   - Boundary check (AC6, Codex round 3): the hub drops an event with an unknown type, a key outside `PAYLOAD_KEYS` or `pos` at any level.
   - It logs the event ID and the event type only. The cursor moves past the dropped event.
5. The hub gives each `disclosure_changed` and `session_ended` notification to the test interface as a signal. A `disclosure_changed` payload must be empty. A `session_ended` payload must be a UUID in its canonical form. The hub drops and logs any other payload, with the channel name only.
6. When the `LISTEN` connection or a read fails, the hub logs the failure and waits. The wait starts at 1 second and doubles up to 30 seconds. Then it opens a new `LISTEN` connection, keeps its cursor and reads the range after the cursor before it waits for notifications (P, ARCHITECTURE.md 6.5).
7. The cursor lives in memory only. An API restart starts again at the highest `pos` (spec 025, section i).
8. Liveness (Codex round 3): a half-open socket raises no error. So the hub runs `SELECT 1` on the `LISTEN` connection every 10 seconds.
   - No answer within 5 seconds counts as a lost connection. The hub closes the socket and takes the reconnect path of step 6.
   - The reconnect logs the loss and reads the events that committed during the stall.

Test interface: `LiveHub.add_receiver(receiver)`. The hub calls each receiver with a `HubEvent` (`event_id`, `event_type`, `payload`) or a `HubSignal` (`channel`, `payload`). `HubEvent` has no `pos` field (C, AC-27 rule 14, R-001 groundwork).

### Outbox purge (DEC-45.10, DEC-45.17)
- `purge_outbox()` deletes the `outbox` rows whose `created_at` is more than 24 hours before `now()`. It returns the number of deleted rows.
- The cutoff uses the exact interval `interval '24 hours'`. A daylight-saving change in the session time zone does not move it (round 4).
- The API lifespan runs it at start-up and then every hour, in the runtime role. Each run logs one summary line with the number of deleted rows.
- A failed run logs the error. The next run is one hour later. The failure does not stop the API.

### API lifespan
- At start-up, the lifespan starts two tasks: the hub and the purge timer.
- At shutdown, it cancels both tasks, waits for them, and then disposes of the engine.
- The test application fixture calls the ASGI application without the lifespan, so the tests start a hub only where they need one.

### Examples
```text
POST /api/v1/tasks {"title": "A", "team_id": "<Platform>", "project_id": "<P>"} -> 201
     outbox: column.changed {created, column: todo}
POST /api/v1/tasks/T/move {"status": "blocked"} -> 200
     outbox: column.changed (todo), column.changed (blocked), task.changed {workflow}
POST /api/v1/tasks/T/move with a stale revision -> 409, no outbox row, no NOTIFY
POST /auth/logout -> 204, NOTIFY session_ended '<session id>'
```

## Acceptance criteria
- AC1: Migration `0007` creates the table `outbox` and the sequence `outbox_pos` as "Outbox row" states. The runtime role has exactly `INSERT`, `SELECT` and `DELETE` on `outbox` and only `USAGE` on `outbox_pos`. It has no PostgreSQL 17 `MAINTAIN` on `outbox`. The downgrade to `0006` removes both, and a new upgrade restores them with the grants. Autogenerate finds no difference.
- AC2: `run_protected_write()` collects the events of each attempt. Before the commit, it takes the outbox advisory lock with a 2-second `lock_timeout`. Then it inserts the events in the order raised, with `pos` from `outbox_pos`, and sends `NOTIFY outbox`. A write with no events takes no outbox lock and sends no notification. A rejected or rolled-back write leaves no outbox row and sends no notification. A lock timeout on the outbox lock gives the retry path and then `503`.
- AC3: Each Increment 2 write of the "Writes and their events" table writes exactly the listed events, in the listed order, as the runtime role. A write that changes nothing writes no event. A reorder compares the non-archived order of the column before and after its write.
- AC4: Every disclosure revision increment writes `access.changed` with its `kind` and IDs, and sends `NOTIFY disclosure_changed`, in the same transaction. An operational-task team change writes `access.changed` with the old and new team. Take a write by an old-team user that waits on the exclusive lock of the team change. The server then denies it with the missing-task `404`, and it writes no outbox row (AC-28).
- AC5: Sign-out and a sign-in that replaces an earlier session send `NOTIFY session_ended` with the session row ID only. A sign-out without a session row sends nothing.
- AC6: Outbox payloads hold only the keys of the "Event types" table. They hold no title, text, value or `pos`. No `HubEvent` or `HubSignal` holds `pos` (R-001 groundwork). The hub drops and logs an event outside `PAYLOAD_KEYS`, and a malformed signal. Then it goes on with the next one.
- AC7: The hub runs as the runtime role and starts at the highest committed `pos`. It gives every later committed event to the test interface once and in `pos` order. It skips a gap from a rolled-back write. With two concurrent publishers, the second waits for the outbox lock of the first, and the hub gives their events in `pos` order. It reads at least every second without a notification. After its `LISTEN` connection ends, it reconnects and gives the events that committed during the loss. A `LISTEN` connection that stops answering counts as ended within the liveness bound. A stopped hub leaves no probe task and does not report that it listens. It gives `disclosure_changed` and `session_ended` to the test interface as signals.
- AC8: `purge_outbox()` deletes rows older than exactly 24 hours and keeps newer rows, as the runtime role. The API lifespan runs it at start-up and every hour, and logs the number of deleted rows. A failed run does not stop the timer.
- AC9: The API lifespan starts the hub and the purge timer and stops both at shutdown. `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact:
  - No route or answer changes. The policy checks do not change.
  - The outbox step runs after every check, so a denied write writes no event (AC-28).
  - `access.changed` never leaves the server (AC-27 rule 14). No client transport exists yet.
- Input handling or injection risk: the statements use SQLAlchemy Core with bound values. The channel names are constants. The payloads come from server values, never from request text.
- Secrets or credential handling:
  - The `session_ended` payload is the session row ID. It is never the token or its hash.
  - The `LISTEN` connection uses the runtime URL and the same TLS arguments as the engine (DEC-31.5). The log never shows the URL.
- Data exposure or privacy impact: payloads hold identifiers, workflow states, change kinds, field keys and role names only (DEC-29.1). `pos` stays in PostgreSQL and the hub.
- Database privileges (OI-12): new grants on `outbox` and `outbox_pos` only. The migration test asserts them exactly.
- File system access impact: none.
- Network or external service impact: one more long-lived database connection for `LISTEN` (OI-13). The API then needs the SQLAlchemy pool plus one.
- Dependency or supply-chain impact: none. psycopg 3 is already a runtime dependency.
- Availability:
  - The outbox lock serialises the last step of every write with events (DEC-37.10). Packet 033 measures the wait.
  - A hub failure does not stop REST writes. The hub reconnects with backoff.
  - The hourly purge keeps the table small.

## Edge cases
- A move to the current state: no event, no outbox lock.
- An existing assignee, or a removal of a person who is not an assignee: no event.
- A role change to the same role, a second suspension, a reactivation of an enabled user: no event, no signal.
- A team change of a project task: `boards` names both boards. The project board keeps the task.
- A reorder on a team board: `boards` is `["team"]`. The project board gets no event.
- A reorder to the place where the card already is: no event. Examples:
  - the sole card to the top or the bottom
  - the first card to the top, or the last card to the bottom
  - a drop between the current neighbours.
- A reorder that starts a rank respace or a rank repair, but keeps the visible order: no event.
- An edit body with the current team: no event. An empty edit body gets `422` and writes no event.
- A reactivation of an enabled user, a removal of a non-member and a second retirement: no event and no signal.
- Two concurrent publishers: the second waits for the outbox lock of the first. When the first rolls back, its `pos` values become a gap.
- A reorder past an archived card, to the place where the card already is among the non-archived cards: no event.
- A `LISTEN` socket that stops answering without an error: the liveness check ends it, and the hub reconnects.
- An outbox row with `pos` in its payload, or with an extra key: the hub drops it, logs it and reads on.
- A failure after `bump_disclosure_revision()`: the increment, `access.changed` and the signal roll back together.
- A write that retries after a deadlock: the events of the failed attempt are gone with its transaction. The new attempt collects its own events.
- An outbox lock timeout: the write rolls back, retries and can end in `503`.
- More than 500 events after the cursor: the hub reads them in several batches, in `pos` order.
- A hub that starts with an empty outbox: the cursor is 0.

## Test guidance
- AC1 -> `api/tests/test_outbox_migration.py`, `api/tests/test_migration_metadata.py`
- AC2 -> `api/tests/test_outbox_publish.py`
- AC3 -> `api/tests/test_outbox_events.py`
- AC4 -> `api/tests/test_outbox_access.py`, `api/tests/test_task_team_access.py`, `api/tests/test_protected_write.py`
- AC5 -> `api/tests/test_outbox_sessions.py`
- AC6 -> `api/tests/test_outbox_events.py`, `api/tests/test_live_hub.py`
- AC7 -> `api/tests/test_live_hub.py`
- AC8 -> `api/tests/test_outbox_purge.py`
- AC9 -> `api/tests/test_live_runtime.py` and review of the documents

## Risks and open items
- Hub payload values (David, PM-20 A, 2026-12-09). The hub checks payload key names but not their values. This check is best effort.
  - The controls: only the server's own event builders write the outbox, and the collector checks the keys.
  - Nothing reaches a client before packet 027.
- Hub stall detection (David, PM-20 A, 2026-12-09). Stall detection is best effort in this packet.
  - The hub can still stall while it sets up `LISTEN`, or while it reads the outbox through the pool.
  - The liveness probe can delay the 1-second outbox read for up to 5 seconds.
- A test database URL with `connect_timeout` stops the hub with a duplicate-keyword error (`hub.py:128`). Production URLs are not affected unless they set it (David, PM-21 A, 2026-12-09).
- The daylight-saving purge test picks a wrong time zone change only when it runs on 29 February (David, PM-21 A, 2026-12-09).
- The move example in the spec has no expected revisions, so the request as written gets a `422`. The example is wrong, not the route (David, PM-21 A, 2026-12-09).

## Follow-ups
- ARCHITECTURE.md 6.2: record the outbox order key, the event payload keys of this spec and the `boards` key.
- ARCHITECTURE.md 7.5: `policy.bump_disclosure(tx)` is `bump_disclosure_revision(connection, events, change)`.
- ARCHITECTURE.md 6.4: `delete_session()` sends `session_ended`, so both sign-out and sign-in use one place.
- ADR-0009: name packet 026 as the first build packet in its change history, if David wants this.
- Packet 027: the hub uses `session_ended` and the reconnect re-examination. The summary log line can include the outbox purge count.
- Packet 028: the hub turns events into frames for each subscription. It uses `access.changed` and `disclosure_changed`.
- Packet 031: the notification purge joins the hourly timer of `pm.live.runtime`.
- Packet 035: the lock-order tests can include the outbox lock as the last lock.

## Decision log
- 2026-12-09, round 5 (David, PM-21 A): the runtime role name refuses the PostgreSQL reserved role names and the `pg_` prefix, because the migrations grant to it.
- 2026-12-08: the collector lives on `WriteAuthority`. Every work function already receives the authority, so no new argument reaches the route layer.
- 2026-12-08: `bump_disclosure_revision()` writes `access.changed` and the signal itself. A caller cannot increment the revision without the event (ARCHITECTURE.md 6.4: every increment publishes `access.changed`).
- 2026-12-08: `delete_session()` sends `session_ended`. Both `logout()` and `callback()` call it, so one place covers both.
- 2026-12-08: one `INSERT` for each event. Then `nextval()` runs in the order raised, also with a multi-row write.
- 2026-12-08: the hub reads the outbox through the runtime engine, not the `LISTEN` connection. psycopg holds the connection lock while it waits for notifications.
- 2026-12-08: column events carry `boards`. A reorder changes one board only, so the hub must not refetch the other board.
- 2026-12-08 (Codex round 2, finding 1): a reorder compares the task IDs of the whole column in `(rank, id)` order before and after its write. It publishes only when they differ. A respace or a repair keeps this order, so it alone publishes nothing.
- 2026-12-08 (Codex round 2, finding 2): a test with two real publishers shows the lock order and the gap skip across transactions.
- 2026-12-09 (Codex round 3, finding 1): the reorder comparison leaves out archived cards. No board shows them. Tasks that some actors cannot read stay in it.
- 2026-12-09 (Codex round 3, finding 2): the hub checks its `LISTEN` connection with `SELECT 1` every 10 seconds, with a 5-second bound. libpq keepalives also apply.
- 2026-12-09 (Codex round 3, finding 3): one key list, `PAYLOAD_KEYS`, serves the collector and the hub. The hub enforces AC6 at its boundary, not only the builders.
- 2026-12-09 (round 4): a stopped hub ends its liveness probe and no longer reports that it listens.
- 2026-12-09 (round 4): the purge cutoff is `interval '24 hours'`. A `timedelta` reaches PostgreSQL as "1 day", which can be 23 or 25 hours.
- 2026-12-09 (round 4): David answered PM-20 A. The hub payload value check and the stall detection stay best effort. "Risks and open items" records both.
