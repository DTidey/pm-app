# Build the live subscriptions and the per-recipient check

**Spec file:** `docs/specs/028-live-subscriptions.md`  
**Spec slug:** live-subscriptions  
**Status:** Draft  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-11

## Problem statement
- DEC-45 (07-decision-register, section 5.24) approves the live updates design of spec 025. ADR-0009 (Accepted) records the transport and publishing choice.
- Packet 026 built the outbox and the hub. Packet 027 built `/api/v1/live`, the writer, the bounded hand-off and the session rules. A connection gets only heartbeats.
- Packet 028 is the third build packet (spec 025, "Build plan", 028). It adds:
  - `subscribe` and `unsubscribe` for the `project-board`, `task` and `user` topics, with the REST policy checks
  - the non-disclosing denial
  - the event frames and the check before send, in batch mode, inside `hand_off()`
  - the re-check and closure after an access change, `view.refetch` and the fail-closed rule.
- It also closes these named follow-ups:
  - spec 027, "Follow-ups": the order after a `LISTEN` reconnect, `MessageGate` for `subscribe`, the subscription limit and "frames dropped"
  - DEC-47.15: the connected-client test of the purge invalidation (DEC-45 build-plan condition 2)
  - DEC-45 build-plan condition 4: the operational-task part of AT-86.
- Expected outcome:
  - A client subscribes to the views that it shows. It gets one invalidation frame for each change that it is entitled to see.
  - A user without access gets no frame and no control about the record.
  - After an access change, an unreadable subscription closes within 5 seconds (P). An affected inbox gets `view.refetch`.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-27 rules 2, 3 and 4 | C | 03-access-control.md, section 2.5 | A subscription is a protected read with the REST checks. A Portfolio viewer cannot subscribe to a board or a task. A denial has the answer of a missing record |
| AC-27 rules 5, 6, 12 and 16 | C | 03-access-control.md, section 2.5 | The check before hand-off of every event frame, in its old or new scope. Identifier-only frames |
| AC-27 rule 8 | C | 03-access-control.md, section 2.5 | Operational-task events go only to team members and administrators (the task-topic part, DEC-45 condition 4) |
| AC-27 rule 13 | C | 03-access-control.md, section 2.5 | `notifications.changed` goes only to the recipient's own `user` topic |
| AC-27 rule 14 | C | 03-access-control.md, section 2.5 | No sequence, count, resume token or revision in a frame |
| AC-27 rules 17, 18, 19 and 20 | C / P | 03-access-control.md, section 2.5 | The re-check and the closure after an access change. The 5-second value stays P. A remaining route keeps a subscription |
| AC-29 rule 2 | C | 03-access-control.md, section 2.9 | `view.refetch` only for an affected view |
| AC-21 | C | 03-access-control.md | Only the user's own inbox, only Contributors and administrators |
| RT-07 | C | 01-work-management.md | No event replay. The server keeps no state for a closed connection |
| DEC-45.6 | C | 07-decision-register.md, ARCHITECTURE.md 6.1 | Board topics carry `column.changed` and `task.left_board`. Only the task topic carries `task.changed` |
| DEC-45.12 | C | 07-decision-register.md, ARCHITECTURE.md 6.8 | The P limit of 50 subscriptions for each connection |
| DEC-45.15 | C | 07-decision-register.md | The Increment 2 parts of the AT-100 and AT-92 gates |
| DEC-45 condition 2 and DEC-47.15 | C | 07-decision-register.md, sections 5.24 and 5.26 | The connected-client test of the purge invalidation |
| DEC-45 condition 4 | C | 07-decision-register.md, section 5.24 | The operational-task part of AT-86 |
| DEC-29.3, DEC-37.14 | C | 07-decision-register.md, ARCHITECTURE.md 6.3 | The access step runs in the hand-off transaction, after the two locks |
| ARCHITECTURE.md 6.4 | C / P | ARCHITECTURE.md | The independent signal, the 1-second revision read and the fail-closed rule |

AT mapping (spec 025, "Acceptance mapping" and "Replacement gates"):
- AT-83 (C), board and task parts: a Portfolio viewer cannot subscribe to a project board or a task. The answer is the answer for a missing record.
- AT-86 (C), operational-task part (DEC-45 condition 4): task-topic delivery and the recipient limits. The team board departure part waits for Increment 3.
- AT-88 (C / P): membership removal, downgrade and suspension, with the New team-change case. The grant removal case waits for the Increment 4 grant routes.
- AT-90 (C), server part: no replay after a reconnect. A lost view gets the non-disclosing answer.
- AT-92 (C / P), the viewer and project-board parts (DEC-45.15).
- AT-100 (C), the Increment 2 part (DEC-45.15): a project-board watcher and a task-page watcher.
- AT-102 (C / P), with a concurrent sign-out case. Membership removal replaces grant removal, because main has no grant route.

## Sources
- Spec 025:
  - sections b, c, d, d2, d3, f, h and i
  - "Build plan" 027, 028, 029 and 032
  - "Acceptance mapping", "Replacement gates", "Risks and open items" and "Security considerations".
- Spec 026, "Event types". Spec 027, "Risks and open items" and "Follow-ups". Spec 031, "Follow-ups".
- 07-decision-register: DEC-45 (section 5.24), DEC-47.12 and DEC-47.15 (section 5.26), DEC-37.13 and DEC-37.14, DEC-28.6.
- ARCHITECTURE.md 6.1, 6.3, 6.4, 6.5 and 6.8. ADR-0009.

## Scope
In scope:
- The client messages `subscribe` and `unsubscribe`, the topic parser and the subscription limit.
- The subscribe check in a read snapshot that loads the actor first (packet 039).
- The event frames of the hub events, the per-recipient check in batch mode inside `hand_off()` and the "frames dropped" count.
- The access watcher: the re-check after `access.changed`, `disclosure_changed` and the 1-second revision read. `subscription.closed`, `view.refetch` and the fail-closed rule.
- The order after a `LISTEN` reconnect: the session query and the close requests come before the backlog read.
- A New policy function, `scope_visible()`, that checks a task scope instead of a task row.
- Tests on PostgreSQL 17 in testcontainers, with a real Uvicorn server and a real WebSocket client.
- `CHANGELOG.md`, `log/changelog-2026-12-11.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Web client code (packets 029, 030 and 032). Polling (packet 032). The measurements (packet 033).
- Team board and project page topics (Increments 3 and 4). A subscription to them gets `not_found`.
- DEC-47.12: one frame of more than 256 KiB stays alone in its own transaction, as built.
- A migration. The checks read existing tables with existing grants.
- The coalescing of identical queued frames (spec 025, section d, New). Refer to "Follow-ups".
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, specs 025, 026, 027 and 031 and `.github/`.
- `api/src/pm/modules/tasks/` and `bump_disclosure_revision()`. Packet 043 changes them in parallel.

## Assumptions
- The hub gives each event and signal to its receivers in `pos` order (packet 026). The registry and the access watcher are receivers.
- The `access.changed` payloads of spec 026, "Event types", name the change. Packet 028 reads them as they are.
- Project tasks inherit project visibility (AC-04). A reader of a project board can read every card on it.

## Proposed behavior / API
### Public interface
- New modules in `pm.live`:
  - `topics`: `Topic`, `Subscription`, `parse_topic()` and `TopicIndex`.
  - `checks`: `Check`, `topic_check()`, `permitted()` and `subscribe_allowed()`.
  - `fanout`: `event_frames()`, the frames of one hub event.
  - `subscribe`: the handler of one client message after `hello`.
  - `access`: `AccessWatcher`, the re-check, `view.refetch` and the fail-closed rule.
- Changed modules:
  - `protocol`: the client messages, the subscription limit and the error codes.
  - `handoff`: `hand_off()` takes an optional `Screen`, the check before send of one batch.
  - `connection`: `LiveConnection.enqueue()` takes an optional check and subscription. The reader handles every client message.
  - `registry`: the topic index, the event receiver and an async listen hook.
  - `hub`: the listen hooks are async. The hub waits for them before the backlog read.
  - `runtime`, `pm.main`: the access watcher runs with the other live tasks.
- `pm.policy.selectors.scope_visible()`: New. The condition that an actor can read a task with a given project link and responsible team.

### Client messages (New)
- `{"type": "subscribe", "sub": "<sub>", "topic": "<topic>"}`.
- `{"type": "unsubscribe", "sub": "<sub>"}`.
- `sub` is the client's own subscription ID: 1 to 64 characters of `A-Z`, `a-z`, `0-9`, `_` and `-`.
- Each message passes `MessageGate` first: 16 KiB and 20 messages each second (P, ARCHITECTURE.md 6.8).
- These close the connection with `protocol` (1008):
  - text that is not a JSON object with exactly these keys
  - an unknown `type`
  - a `sub` outside the pattern
  - a `subscribe` with a `sub` that is open on the connection.
- An `unsubscribe` of a `sub` that is not open does nothing. The server can have closed it first.

### Topics and the subscribe check (spec 025 sections b and d, AC-27 rules 2-4)

| Topic | The check (the same policy functions as the REST read) |
|---|---|
| `project-board:{project_id}` | `visible_projects()` finds the project, and `authorize()` allows `project.board.read`. This is the check of `GET /api/v1/projects/{project_id}/board` |
| `task:{task_id}` | `visible_tasks()` finds the task. This is the check of `GET /api/v1/tasks/{task_id}` |
| `user:{user_id}` | The ID is the actor's own ID, and `authorize()` allows `inbox.use` (AC-21) |

- The check runs in `actor_snapshot()`: the actor is the first statement of a REPEATABLE READ snapshot (packet 039).
- Answers:
  - Allowed: `subscribed {sub}`. Event frames of the topic follow it.
  - Denied: `error {sub, code: "not_found"}`. These get this one answer (AC-27 rules 3 and 4):
    - a missing record, a hidden record and a denied role
    - a malformed ID and a topic outside the table.
  - The 51st open subscription: `error {sub, code: "limit"}`. The server runs no check for it.
  - A user that is missing or suspended in the snapshot: the connection closes with `session_ended`.
  - A database failure: the connection closes with `unavailable`.
- The topic ID must be a UUID in its canonical lower-case form.
- The log records a denial with the user ID and the topic kind. It never records a frame body.

### Event frames (DEC-45.6, spec 025 section b)

| Hub event | Topic | Frame | Check before send |
|---|---|---|---|
| `column.changed` with `project` in `boards` | `project-board:{project_id}` | `column.changed {sub, column, change}` | Board check, and the task check |
| `task.left_board` with `project` in `boards` | `project-board:{project_id}` | `task.left_board {sub, task_id}` | Board check, and the task check |
| `task.changed` | `task:{task_id}` | `task.changed {sub, task_id, change}` | Task check |
| `notifications.changed` | `user:{user_id}` | `notifications.changed {sub}` | Inbox check. When the event names a task, the recipient must also read the task |
| `access.changed` | none | none. The access watcher reads it | none |

- The task check: the recipient can read the task now (`visible_tasks()`), or in its old scope (AC-27 rule 12). The old scope is the event's project and its `old_team_id`.
- A frame holds only the keys of the table. It holds no title, value, count, rank, `pos` or revision (AC-27 rules 6 and 14).

### The check before send (DEC-29.3, DEC-37.14, AC-27 rules 5 and 16)
- `hand_off()` runs the access step in the hand-off transaction, after the `disclosure_revision` lock and the session step. One batch has one step:
  1. `load_actor()` reads the recipient.
  2. One query reads the readable tasks of the batch. One query reads the readable boards. One query reads the old scopes.
  3. The writer drops each frame that fails its check. It sends the others within the send deadline and the batch budget.
- Control frames (`subscribed`, `error`, `subscription.closed`, `view.refetch`, `heartbeat`) need the session step only. A batch with control frames only runs no access query.
- Just before each send, the writer also drops an event frame whose subscription is no longer open. An unsubscribe or a closure therefore stops the frames that are still in the queue.
- Each dropped frame adds 1 to `frames_dropped` in the summary line (spec 027).
- The send deadline includes the access step. A slow access step gives a new transaction, as a slow session step does (spec 027).

### Re-check and closure after an access change (AC-27 rules 17-20, spec 025 section d)
- The access watcher starts an examination at these times:
  - at once after `disclosure_changed`, after each `access.changed` and after each `LISTEN` connect
  - when the 1-second read of `disclosure_revision` shows a new value (ARCHITECTURE.md 6.4, the independent signal)
  - after a subscribe whose snapshot revision differs from the last value that the watcher read.
- One examination runs in one REPEATABLE READ snapshot. For each user with an open subscription, it loads the actor and runs the topic check of each subscription.
- A failed check closes the subscription with `subscription.closed {sub, reason: "access"}`. A remaining route keeps it open (rule 20).
- A user that is missing or suspended in the snapshot: the connections of the user close with `session_ended`.
- `view.refetch {sub}` goes to an open `user` subscription only in one case (spec 025, affected views table). The user has a notification whose task readability differs before and after the change.
- The examination finds the state before the change from the `access.changed` payload:

| Payload keys | The state before the change |
|---|---|
| `task_id`, `from_team_id`, `to_team_id` | The task scope with `from_team_id`. It applies to users with a notification of the task |
| `user_id`, `from_role`, `to_role` | The user's actor with `from_role` |
| `user_id`, `team_id` | The user's actor without the team when the user is a member now, else with the team when the team is not retired |
| `team_id` only | For each member of a retired team: the actor with the team |
| other payloads | None. The examination only closes subscriptions |

- `disclosure_changed` alone, or a revision read, never starts a `view.refetch`.
- No other connection gets a frame. This includes a connected user with no notification of the task (rule 14, AC-29 rule 2).

### Fail closed (ARCHITECTURE.md 6.4, AC-27 rule 18)
- Each read of the watcher has a bound of 1 second. An examination has a bound of 2 seconds.
- The watcher records the time of the first failed read or examination. When 3 seconds pass with no success, it closes every connection with `unavailable`.
- Worst case for a lost `disclosure_changed`: 1 second to the next read, 3 seconds of failed checks and 1 second for the close frame. This is the P closure deadline of 5 seconds.

### Order after a `LISTEN` reconnect (spec 027, "Follow-ups")
- The listen hooks are async. The hub awaits each hook before it reads the backlog.
- The registry hook runs the session query of the reconciliation (bound 1 second, fail closed) and requests the closes. The connection of an ended session then takes no backlog frame.
- The access watcher hook starts an examination. It does not wait for it, because the check before send stops every frame.

### Examples
```text
client -> {"type":"subscribe","sub":"b1","topic":"project-board:019ae4c0-0000-7000-8000-000000000201"}
server -> {"type":"subscribed","sub":"b1"}
server -> {"type":"column.changed","sub":"b1","column":"todo","change":"created"}
client -> {"type":"subscribe","sub":"t9","topic":"task:019ae4c0-0000-7000-8000-00000000ffff"}
server -> {"type":"error","sub":"t9","code":"not_found"}
server -> {"type":"subscription.closed","sub":"b1","reason":"access"}
```

## Acceptance criteria
- AC1: `subscribe` and `unsubscribe` work for the `project-board`, `task` and `user` topics. The check uses the REST policy functions in a snapshot that loads the actor first. An allowed request gets `subscribed {sub}`. Malformed messages and a duplicate open `sub` close with `protocol`. `MessageGate` applies to every message.
- AC2: A denied subscription gets `error {sub, code: not_found}`, the same frame as for a missing record (AT-83, AT-92 viewer part). This covers a hidden record and a Portfolio viewer on a board or a task. It also covers another user's `user` topic and a topic outside Increment 2.
- AC3: The 51st open subscription of a connection gets `error {sub, code: limit}`. After an unsubscribe, a new subscription succeeds.
- AC4: The hub events become the frames of the "Event frames" table on the matching topics. A frame holds only the listed keys (AT-100, AT-104 rank part).
- AC5: `hand_off()` checks every event frame of a batch in the hand-off transaction, after both locks, for the old and the new scope. A frame that fails, or whose subscription is no longer open, is not sent and adds 1 to `frames_dropped`. No event frame leaves before its check (AT-102).
- AC6: After an access change, each unreadable subscription closes with `subscription.closed {sub, reason: access}` within 5 seconds of the commit. This covers membership removal, downgrade and the team change. Suspension closes the connection with `session_ended`. A remaining route keeps the subscription open (AT-88).
- AC7: An operational-task team change closes the old-team user's task subscription and sends `view.refetch` to the user's inbox subscription. The inbox refetch omits the entry. A connected user with no notification of the task gets no frame (spec 025, "Build plan" 028).
- AC8: The 1-second revision read starts the examination without `disclosure_changed` and without the hub. When the watcher cannot confirm access for 3 seconds, every connection closes with `unavailable`.
- AC9: After a `LISTEN` reconnect, the hub reads the backlog only after the session query and the close requests. A connection of an ended session takes no backlog frame.
- AC10: The notification purge sends `notifications.changed {sub}` to the connected recipient's `user` subscription. The inbox refetch omits the purged row. Another connected user gets no frame (DEC-47.15).
- AC11: Operational-task events reach only team members and administrators. A former team member gets the task frame of the team change, then the closure. A Contributor outside both teams cannot subscribe and gets no frame (AT-86, task-topic part).
- AC12: After a disconnect, an access loss and a reconnect, the server sends no event of the gap. A subscribe to the lost view gets `not_found` (AT-90, server part).
- AC13: `CHANGELOG.md`, `log/changelog-2026-12-11.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact:
  - Subscriptions are protected reads with the REST policy functions (AC-27 rule 2).
  - Every event frame is checked against committed access in the hand-off transaction (AC-27 rule 5). The subscription is not authority.
  - Denials are non-disclosing (rule 4). Controls go only to affected views (AC-29 rule 2).
  - The examination and the frames never send `access.changed`, a revision or `pos` (rule 14).
- Input handling or injection risk: client messages are size and rate limited. The parser accepts exact keys, a `sub` pattern and canonical UUIDs. Statements use SQLAlchemy Core with bound values.
- Secrets or credential handling: none new. The logs hold user IDs, topic kinds and reasons only.
- Data exposure or privacy impact: frames hold identifiers and coarse change types only (DEC-29.1). No frame shows a change to a record that the recipient cannot read.
- Database privileges: none new. The checks read `task`, `project`, `project_access_grant`, `team`, `team_membership`, `user`, `notification` and `disclosure_revision` with existing grants.
- File system access impact: none.
- Network or external service impact: none new. The examination uses the existing pool.
- Dependency or supply-chain impact: none. `websockets` stays `17.4`.
- Availability: the examination reads every subscribed user after each access change. The fail-closed rule closes connections when PostgreSQL does not answer. Packet 033 measures the cost.
- Security notes for reviewers: examine the check in `pm.live.checks`, the drop path in `pm.live.handoff` and the affected-view rules in `pm.live.access`.

## Edge cases
- A `sub` ID used again after an unsubscribe gets no frame of the old subscription.
- A subscription closed during a hand-off: its frames in the same batch are dropped.
- Two connections of one user subscribe to one topic: each gets its own frames.
- One connection subscribes twice to one topic with two `sub` IDs: each subscription gets the frame.
- A reorder on a team board only (`boards` is `["team"]`): no project-board frame.
- A notification event without a task (Mark read, the purge): the inbox check only.
- A team change of a project task: the board subscription and the task subscription stay open.
- An access change while a subscribe check runs: the revision of the snapshot differs, so the watcher examines again.
- A suspended user: the examination and the reconciliation both close the connection with `session_ended`.
- A payload without known keys (for example `dev_seed`): the examination closes subscriptions only.

## Test guidance
- AC1, AC2, AC3 -> `api/tests/test_live_subscribe.py`.
- AC4, AC5 -> `api/tests/test_live_frames.py`, `api/tests/test_live_checks.py`, `api/tests/test_live_at100.py`.
- AC5 (AT-102) -> `api/tests/test_live_at102.py`.
- AC6, AC7, AC11 -> `api/tests/test_live_access_change.py`.
- AC8 -> `api/tests/test_live_access_watch.py`.
- AC9 -> `api/tests/test_live_reconnect_order.py`.
- AC10 -> `api/tests/test_live_purge_invalidation.py`.
- AC12 -> `api/tests/test_live_subscribe.py`.
- AC13 -> review of the documents.

## Risks and open items
- The examination reads every subscribed user after each access change. At 1,000 connections this is many queries. Packet 033 measures it, with the access-change wait (DEC-37.15).
- The state before a change comes from the payload and the current state. A second change to the same user in the same examination can give one extra or one missing `view.refetch`. The closure does not depend on it.
- Packet 043 (project-link change) runs in parallel. Its `access.changed` payload can need a new row in the "state before the change" table. Until then, the examination closes the subscriptions only.
- A slow access step under load gives new transactions without progress, as a slow session step does (spec 027).

## Follow-ups
- ARCHITECTURE.md 6.1, proposed wording: "The client messages are `subscribe {sub, topic}` and `unsubscribe {sub}`. `sub` has 1 to 64 characters of `A-Z`, `a-z`, `0-9`, `_` and `-`. A malformed message or a duplicate open `sub` closes the connection with `protocol`."
- ARCHITECTURE.md 6.4, proposed wording: "The examination finds the state before an access change from the `access.changed` payload. When the hub cannot confirm access for 3 seconds, it closes every connection with `unavailable`."
- ARCHITECTURE.md 6.8, proposed wording: "The 51st subscription gets `error {sub, code: limit}`."
- Spec 025, section d, New coalescing of identical queued frames: not built. A later packet can add it if packet 033 shows queue pressure.
- Packet 043: add its payload shape to the "state before the change" table.
- Packets 029, 030 and 032: the client handles `subscribed`, `error`, `subscription.closed` and `view.refetch`. Packet 032 adds the browser part of the purge invalidation.

## Decision log
- 2026-12-11: One answer, `not_found`, for every denied or unknown topic. Reason: AC-27 rule 4, and a later topic family must not close the connection of an older client.
- 2026-12-11: A duplicate open `sub` closes the connection. Reason: it is a client defect. A second meaning for one ID makes frames ambiguous.
- 2026-12-11: The frame keeps a reference to its subscription object, not only the `sub` text. Reason: a reused `sub` must not get the frames of the old subscription.
- 2026-12-11: The send deadline includes the access step. Reason: it bounds the time that the hand-off holds the locks.
- 2026-12-11: The examination reads the state before a change from the payload keys, not the `kind` text. Reason: the keys are the spec 026 contract, and the live package then imports no service module.
- 2026-12-11: The watcher fails closed after 3 seconds. Reason: with the 1-second read and the 1-second close frame, the worst case is 5 seconds. This is the P closure deadline, and packet 027 uses the same sum.
