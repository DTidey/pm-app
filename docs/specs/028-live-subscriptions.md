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
  - `outqueue` (round 2): `OutQueue` and `Queued`, the outbound queue with the binding of each frame, the coalescing and the limit rules.
  - `screen` (round 2): `BatchScreen`, the check before send of a batch, and `screen_queue()`, the screen of an over-limit queue.
- Changed modules:
  - `protocol`: the client messages, the subscription limit and the error codes.
  - `handoff`: `hand_off()` takes an optional `Screen`, the check before send of one batch.
  - `connection`: `LiveConnection.enqueue()` takes an optional check and subscription. The reader handles every client message.
  - `registry`: the topic index, the event receiver and an async listen hook.
  - `hub`: the listen hooks are async. The hub waits for them before the backlog read.
  - `runtime`, `pm.main`: the access watcher runs with the other live tasks.
- `pm.policy.selectors.scope_visible()`: New. The condition that an actor can read a task with a given project link and responsible team.
- `pm.policy.actor.Actor.restored_team_ids` (round 2): retired teams that count as not retired, only for the live state before a retirement. `load_actor()` never sets it.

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
- An `unsubscribe` of a `sub` that is not open does nothing. For example, the server closed it before the message arrived.

### Topics and the subscribe check (spec 025 sections b and d, AC-27 rules 2-4)

| Topic | The check (the same policy functions as the REST read) |
|---|---|
| `project-board:{project_id}` | `visible_projects()` finds the project, and `authorize()` allows `project.board.read`. This is the check of `GET /api/v1/projects/{project_id}/board` |
| `task:{task_id}` | `visible_tasks()` finds the task. This is the check of `GET /api/v1/tasks/{task_id}` |
| `user:{user_id}` | The ID is the actor's own ID, and `authorize()` allows `inbox.use` (AC-21) |

- The check runs in `actor_snapshot()`: the actor is the first statement of a REPEATABLE READ snapshot (packet 039).
- Round 2 (finding 8): the same snapshot gives the subscription its cutoff, the highest committed outbox position. The fan-out sends no event at or before the cutoff. Such an event is part of the state that the client refetches, so a late hub read gives no replay (RT-07).
- Round 4 (finding 2): after the snapshot, one synchronous step reads the hub cursor and registers the subscription. If the cursor is past the cutoff, the hub gave events that the new subscription missed. The check then reads its snapshot again: at least once, at most three times in total, within 2 seconds after the second attempt. Then the connection closes with `unavailable`.
- Round 3 (finding 6): the check starts only after the hub has its first cursor. The wait has a bound of 5 seconds, then the connection closes with `unavailable`. The cutoff therefore is at or after the first cursor, and the hub gives every event after the cutoff.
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
- `view.refetch` gets the check of its topic in the access step, as an event frame does (round 3). A folded refetch passes when one of its checks passes.
- The other control frames (`subscribed`, `error`, `subscription.closed`, `heartbeat`) need the session step only. A batch of these frames only runs no access query.
- Round 4 (finding 3): the access query takes its IDs in batches of 500, and its old scopes in batches of 100.
- Round 4 (finding 4): when a frame leaves, a later identical frame of the same subscription in the same batch is dropped. The frame leaves at the position of the first authorised one.
- Just before each send, the writer also checks the binding of each frame (refer to "Send-time binding and time bounds"). It drops a frame whose binding fails.
- Each dropped frame adds 1 to `frames_dropped` in the summary line (spec 027).
- The send deadline includes the access step. Round 2 (finding 6): the access step also runs under `asyncio.timeout_at()` with the budget left, and with `statement_timeout` set to the same budget. When the budget ends first, the transaction rolls back, both locks go, no frame leaves, and the connection closes with `unavailable`.

### The outbound queue (rounds 2 to 4)
- The P limit stays: 500 frames or 1 MiB (ARCHITECTURE.md 6.8, spec 025 section h).
- A pending item is a queued item with checks that no screen has passed yet. A ready item has passed a screen, or has no check.
- Round 4 (finding 4): a new item can be identical to a queued item of the same subscription. It merges into it only when the queued item holds every check of the new item. The queued item then leaves whenever the new one leaves, and not later. Any other identical item queues on its own. The order that the client sees therefore never depends on a hidden event. An item that a running hand-off took does not merge.
- The slow-client closure counts the ready items only. The connection closes as soon as they are over the limit. A queue of control frames alone therefore closes at once, as in packet 027.
- Over the limit as a whole, the writer first screens the pending items. It drops the items whose binding fails and the items whose checks all fail. The screen takes no lock, because a drop is always safe. It has a bound of 1 second and fails closed with `unavailable`. A close request ends the wait for it at once (round 3, finding 7).
- Round 3 (finding 5): the pending items have a ceiling of 1,000 or 2 MiB (New). Over the ceiling, a further pending item folds into one `view.refetch {sub}` of its subscription, with the checks of every folded item. The memory stays bounded, and the refetch leaves only when one of its checks passes. The ceiling never closes the connection.
- Round 4 (finding 3): the ceiling counts each retained check: one unit, and 64 bytes. A frame retains at most 64 checks (New). At that bound, a folded refetch keeps only the check of its topic, and later checks add nothing.
- Packet 116 amendment (2026-12-25): a CF-10 check also counts 16 bytes for each task ID that it names. Over the ceiling, the refetch with the largest check cost collapses first. The units, the 64 bytes and the ceiling do not change.

### Re-check and closure after an access change (AC-27 rules 17-20, spec 025 section d)
- The access watcher starts an examination at these times:
  - at once after `disclosure_changed`, after each `access.changed` and after each `LISTEN` connect
  - when the 1-second read of `disclosure_revision` shows a new value (ARCHITECTURE.md 6.4, the independent signal)
  - after a subscribe whose snapshot revision differs from the last value that the watcher read.
- Round 2 (finding 1): each registration stays pending until an examination covers it. A tick copies the subscriptions after its revision read. A registration after the copy with an older snapshot revision starts the next examination.
- Packet 056 amendment (2026-12-16): one examination opens one snapshot for every user with an open subscription (`actors_snapshot()`). The actors of all users are its first statement. Set-based queries then run the topic check of each subscription with the actor of its user. In the bullets below, a "user snapshot" means this examination snapshot. The results of the examination do not change. Superseded by packet 056: "One examination opens one `actor_snapshot()` for each user with an open subscription. It runs the topic check of each subscription of that user."
- A failed check closes the subscription with `subscription.closed {sub, reason: "access"}`. A remaining route keeps it open (rule 20).
- Round 2 (finding 7): the closures and the refetches of an examination wait for the hub. The hub must first read the outbox up to the position that the examination saw. Round 3 (finding 3): each user snapshot of the examination reads that position, after its actor. The wait target is the highest of them. The wait has a bound of 2 seconds and never passes the fail-closed deadline. A closed subscription takes no new frame. Its frames that are already queued still leave in order, each after its own check before send. `subscription.closed` follows them. A former team member therefore gets the scope frame of a team change, then the closure.
- A user that is missing or suspended in the snapshot: the connections of the user close with `session_ended`.
- `view.refetch {sub}` goes to an open `user` subscription only in one case (spec 025, affected views table). The user has a notification whose task readability differs before and after the changes.
- Round 3 (finding 2): the watcher keeps the outbox position of each `access.changed`. An inbox subscription counts only the changes after its cutoff. A change at or before the cutoff was already in its subscribe snapshot.
- Round 3 (finding 1): a `view.refetch` also gets the check of its topic in the hand-off. A downgrade that commits before the send therefore stops it.
- Round 4 (finding 1): each user snapshot reads the `access.changed` rows of the outbox after the position up to which each inbox was examined. No copy from before the snapshot is used. After the examination, each inbox records the highest position of its snapshot.
- Round 4 (finding 5): for a subscription that closes, the user snapshot also reads committed frame events. These are the events of its topic after the hub cursor, at most 200. If the hub has not given them when the closures apply, the watcher queues them first, each with its check. The subscription leaves the index at the same synchronous step, so the hub later gives them to no one.
- Round 4 (finding 6): `subscription.closed` has a delivery deadline of 2 seconds after the examination applies. If it is still queued at the deadline, the connection closes with `unavailable`. The close request also cancels a hand-off that waits on a lock.
- Round 2 (finding 2): both states use the same policy inputs and the same SQL filters, in the same snapshot. The state before undoes every change of the examination together, newest first:

| Payload keys | The undo of the change |
|---|---|
| `task_id`, `from_team_id`, `to_team_id` | The task gets its old scope. The earliest change of a task wins |
| `user_id`, `from_role`, `to_role` | The user's own role becomes `from_role`. A `null` role: no profile, so no access before |
| `user_id`, `team_id` | The user's own membership of the team changes direction on the state being built |
| `team_id` only | The team is not retired. Its grants count again through `restored_team_ids` |
| other payloads | Nothing. The examination only closes subscriptions |

- `disclosure_changed` alone, or a revision read, never starts a `view.refetch`.
- No other connection gets a frame. This includes a connected user with no notification of the task (rule 14, AC-29 rule 2).

### Fail closed (ARCHITECTURE.md 6.4, AC-27 rule 18)
- Round 2 (finding 5): the deadline is absolute. It is 4 seconds after the start of the last confirmed tick.
- Each read has a bound of 1 second, an examination 2 seconds and the hub wait 2 seconds. No bound passes the deadline.
- When the deadline passes with no confirmation, the watcher closes every connection with `unavailable`. This also applies while a read or an examination still runs.
- A connection therefore closes within 5 seconds of the last confirmed state, with the 1-second close frame. An access change commits after that state, so the closure is within 5 seconds of the commit. This is the P closure deadline.

### Order after a `LISTEN` reconnect (spec 027, "Follow-ups")
- The listen hooks are async. The hub awaits each hook before it reads the backlog.
- The registry hook runs the session query of the reconciliation (bound 1 second, fail closed) and requests the closes. The connection of an ended session then takes no backlog frame.
- The access watcher hook starts an examination. It does not wait for it, because the check before send stops every frame.

### Rules of the live check (round 3)
Every path keeps three rules:
- R1: a decision that sends, drops, reorders or closes uses inputs read in one snapshot or one synchronous step. A value read before an `await` is used after it only when it is immutable, or when it is checked again after the `await`.
- R2: no frame or control leaves, and no closure or slow-client closure happens, because of an item whose check is not complete. A pending item never changes the order of the frames that leave, or the count that decides the slow-client closure.
- R3: every wait has an absolute bound. On the watcher path, every bound ends inside the fail-closed deadline.

| Path | R1 | R2 | R3 |
|---|---|---|---|
| Watcher tick | The subscriptions are copied after the revision read. The revision only decides whether an examination runs | The tick sends nothing itself | Read bound and fail-closed deadline |
| Examination | Each user's decision (closures, refetches, wait target, access changes, scope events) comes from one `actor_snapshot()` (round 4) | A refetch also gets its topic check at send time | Examination bound and deadline |
| Hub wait and apply | The target comes from the decision snapshots. Apply is synchronous: it reads the hub cursor once for the scope events (round 4). `close_subscription()` acts only on the open subscription object | A closed subscription drains its frames, each after its own check | Hub wait bound and deadline. A closure deadline of 2 seconds (round 4) |
| Hub start and cursor | A subscribe waits for the first cursor, then reads its cutoff in its own snapshot. One synchronous step compares the cursor with the cutoff and registers (round 4) | No frame at or before a cutoff | Subscribe wait of 5 seconds. Snapshot retries within 2 seconds |
| Fan-out | Synchronous: no `await` | Each frame carries its checks and its subscription | None needed |
| Queue push and coalescing | Synchronous. A merge never touches an item in flight | A merge only into an item that holds every new check (round 4). Only ready items count toward the closure. Over the pending ceiling, items fold into one checked refetch | None needed |
| Screen | The checks of each item are copied before the query. A result applies only to an item whose checks did not change | Drops only. Each drop is counted when it happens | Screen bound. A close request ends the wait |
| Hand-off | The frames are in flight, so no merge changes them. The binding is checked again just before each send, with no yield | Every item with checks passes the access step after both locks | Send deadline, `statement_timeout`, backstop and guard |
| Close | `request_close()` is synchronous. The first reason wins, except a slow client | A close frame holds no data | Close deadline of 1 second, else an abort |

Values read before an `await` and used after it (`api/src/pm/live/`):
- `access.py`, `tick()`: the change list and the registration count. Both lists only grow during a tick, so the leading part that the tick removes is the part that it examined. The examined revision is the lowest snapshot revision, so a later change starts another run.
- `access.py`, `_apply()`: the closures, refetches and ended users come from the snapshots. A closure acts only on an open subscription object. A refetch is checked at send time. An ended user has no valid session.
- `connection.py`, `_hand_off_once()`: the batch is in flight. `pop_front()` removes the items that went out or were dropped, in queue order.
- `connection.py`, `_screen_once()`: the screen task holds its own copies (refer to `screen.py`). After a close request, the cancelled screen stops at its query and changes nothing more.
- `screen.py`, `screen_queue()`: the copies of the checks. Each result applies only to an unchanged item, found by identity.
- `subscribe.py`: the limit count before the check can only fall during the check, because only the reader adds subscriptions. The revision and the cutoff are immutable values of the snapshot.
- `handoff.py`: the deadlines are fixed values on the loop clock. The access result belongs to the in-flight frames.
- `registry.py`, `reconcile()`: the session IDs are immutable. A connection that opens during the query is checked in the next run.
- `hub.py`: the rows of one batch are given in order, with no `await` between them. `fanout.py` and `outqueue.py` have no `await`.

### Send-time binding and time bounds (round 2, generalising check)
Every path that queues or sends a frame:

| Frame | Queued by | What binds it at send time | What bounds its time |
|---|---|---|---|
| Event frames | The fan-out of the registry | The cutoff of the subscription at fan-out. At send time, its checks pass in the hand-off transaction. Its subscription is open, or closed for access with its `sub` not in use again | The send deadline (1 second) with the access step in it, `statement_timeout`, the batch budget and the delivery guard |
| `view.refetch` | The access watcher, or a fold of the queue. No rule sets a delivery time for it | Its topic check passes in the hand-off transaction (round 3). A folded refetch passes when one folded check passes. Its subscription object is the open subscription of its `sub` | The same hand-off bounds. The examination and the hub wait have their bounds |
| `subscription.closed` | The access watcher | No later subscription uses its `sub` | The same hand-off bounds, and a delivery deadline of 2 seconds (round 4) |
| `subscribed`, `error` | The subscribe handler | They answer a request, in request order. They hold no data beyond the answer to that request. The session step | The same hand-off bounds |
| `heartbeat` | The writer | The session step | The same hand-off bounds |
| Close frames | `request_close()` | The reason only, with no data (spec 027) | The 1-second close deadline, else an abort |

Every timer and bound:

| Place | Bound |
|---|---|
| Watcher wait between ticks | 1 second, never past the fail-closed deadline |
| Watcher revision read | 1 second, never past the deadline |
| Watcher examination | 2 seconds, never past the deadline |
| Watcher hub wait | 2 seconds, never past the deadline |
| Watcher fail-closed deadline | 4 seconds after the start of the last confirmed tick |
| Hand-off session step and access step | Inside the 1-second send deadline. The access step also has `statement_timeout`. The lock waits of the first two steps stay unbounded (DEC-37.15) |
| Hand-off database backstop | `idle_in_transaction_session_timeout` of 2 seconds |
| Over-limit screen | 1 second, then the connection closes with `unavailable`. A close request ends the wait at once (round 3) |
| Subscribe wait for the first hub cursor | 5 seconds, then the connection closes with `unavailable` (round 3) |
| Subscribe check | No bound. It holds no lock, and the close of the connection cancels it |

Other cases of the same kinds that round 2 fixed:
- `subscription.closed` was bound to the `sub` text only. It is now bound to the absence of a later subscription with the same `sub`.
- The connection removed its subscriptions only on a normal writer exit (finding 11). It now removes them in `finally`.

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
- AC4: The hub events become the frames of the "Event frames" table on the matching topics. A frame holds only the listed keys (AT-100, AT-104 rank part). A subscribe waits for the first hub cursor, so no event after its cutoff is lost.
- AC5: `hand_off()` checks every event frame of a batch in the hand-off transaction, after both locks, for the old and the new scope. The access step ends within the send budget. A frame whose check or binding fails is not sent and adds 1 to `frames_dropped`. No event frame leaves before its check. A pending item never closes the connection and never changes the order of the frames that leave (AT-102).
- AC6: After an access change, each unreadable subscription closes with `subscription.closed {sub, reason: access}` within 5 seconds of the commit. This covers membership removal, downgrade and the team change. Suspension closes the connection with `session_ended`. A remaining route keeps the subscription open (AT-88).
- AC7: An operational-task team change closes the old-team user's task subscription and sends `view.refetch` to the user's inbox subscription. The inbox refetch omits the entry. A connected user with no notification of the task gets no frame (spec 025, "Build plan" 028). The state before and after use the same policy inputs. A `view.refetch` leaves only while its subscription is open and its topic check passes. It counts only the changes after the cutoff of its subscription.
- AC8: The 1-second revision read starts the examination without `disclosure_changed` and without the hub. No registered subscription stays outside an examination at or after its snapshot revision. When the watcher cannot confirm access, every connection closes with `unavailable` within 5 seconds of the last confirmed state.
- AC9: After a `LISTEN` reconnect, the hub reads the backlog only after the session query and the close requests. A connection of an ended session takes no backlog frame.
- AC10: The notification purge sends `notifications.changed {sub}` to the connected recipient's `user` subscription. The inbox refetch omits the purged row. Another connected user gets no frame (DEC-47.15).
- AC11: Operational-task events reach only team members and administrators. A former team member gets exactly one task frame of the team change, then the closure. This also holds when the examination runs before the hub reads the event. A Contributor outside both teams cannot subscribe and gets no frame (AT-86, task-topic part).
- AC12: After a disconnect, an access loss and a reconnect, the server sends no event of the gap. A subscribe to the lost view gets `not_found`. An event that committed before a subscribe check never reaches that subscription (AT-90, server part).
- AC13: `CHANGELOG.md`, `log/changelog-2026-12-11.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact:
  - Subscriptions are protected reads with the REST policy functions (AC-27 rule 2).
  - Every event frame is checked against committed access in the hand-off transaction (AC-27 rule 5). The subscription is not authority.
  - A denial discloses nothing (rule 4). Controls go only to affected views (AC-29 rule 2).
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
- Round 4 -> `api/tests/test_live_round4.py`, `api/tests/test_live_queue_bounds.py`.
- AC5 (AT-102) -> `api/tests/test_live_at102.py`, `api/tests/test_live_handoff_bound.py`, `api/tests/test_live_queue.py`, `api/tests/test_live_queue_rules.py`, `api/tests/test_live_screen.py`.
- AC4 (first cursor) -> `api/tests/test_live_hub_start.py`.
- AC2, AC4 (AT-92) -> `api/tests/test_live_at92.py`.
- AC6, AC7, AC11 -> `api/tests/test_live_access_change.py`, `api/tests/test_live_inbox_before.py`, `api/tests/test_live_watch_order.py`.
- AC8 -> `api/tests/test_live_access_watch.py`, `api/tests/test_live_watch_order.py`.
- AC9 -> `api/tests/test_live_reconnect_order.py`.
- AC10 -> `api/tests/test_live_purge_invalidation.py`.
- AC12 -> `api/tests/test_live_subscribe.py`, `api/tests/test_live_cutoff.py`.
- AC13 -> review of the documents.

## Risks and open items
- The examination reads every subscribed user after each access change. At 1,000 connections this is many queries. Packet 033 measures it, with the access-change wait (DEC-37.15).
- The state before the changes comes from the payloads and the current state of one snapshot. A change whose payload has no known keys gives no `view.refetch`. The closure does not depend on it.
- Packet 043 (project-link change) runs in parallel. Its `access.changed` payload can need a new row in the "undo of the change" table. Until then, the examination closes the subscriptions only.
- Codex round 2, finding 13: `task.left_board` has no field for the departing scope. No Increment 2 write publishes it. Packet 043, or the first packet that publishes it, defines that payload field. The check before send then uses it as the old scope.
- A stalled access step now closes the connection with `unavailable`. Under load, this possibly closes connections that a later transaction can serve. Packet 033 measures the access step.
- Known limits of the race class (round 3). The real control for each is the check before send, which holds both locks:
  - The closure of an examination can act on a state that changes during the hub wait. A closure that is no longer needed costs one refetch and one subscribe. The next tick examines again.
  - A pending item folded into a refetch makes the client refetch the whole view, not one column.
- More than 200 committed scope events of one closing topic: the watcher queues the first 200. The rest leave with no frame, and the client refetches after the closure.

### Open Risks
- David decided on 2026-12-12 (PM-85 A) that further race cases of this class are non-blocking. Round 4 fixed the cases that the review named.
- The real control is the check before send under both locks, with the fail-closed deadline.
- A race case of this class can give an extra frame, an extra refetch or a late closure. It cannot give a frame that the check before send denies.
- Known cases:
  - A folded refetch at its bound of 64 checks keeps only the check of its topic. It then leaves when the topic is readable, also when every folded event was hidden.
  - A fold happens only under load, and its position in the queue depends on the first folded item.
  - `view.refetch` has no delivery deadline. No rule sets one.
- Packet 033 measures the load cases.

## Follow-ups
- ARCHITECTURE.md 6.1, proposed wording: "The client messages are `subscribe {sub, topic}` and `unsubscribe {sub}`. `sub` has 1 to 64 characters of `A-Z`, `a-z`, `0-9`, `_` and `-`. A malformed message or a duplicate open `sub` closes the connection with `protocol`."
- ARCHITECTURE.md 6.4, proposed wording: "The examination finds the state before an access change from the `access.changed` payloads. When the hub cannot confirm access within 4 seconds of the last confirmed state, it closes every connection with `unavailable`."
- ARCHITECTURE.md 6.8, proposed wording: "The 51st subscription gets `error {sub, code: limit}`. Identical queued event frames of one subscription merge. Over the queue limit, the writer first drops the event frames that fail their check. The slow-client closure applies to the frames that passed a check and to the control frames."
- Packet 043: add its payload shape to the "undo of the change" table, and define the departing scope of `task.left_board`.
- Packets 029, 030 and 032: the client handles `subscribed`, `error`, `subscription.closed` and `view.refetch`. Packet 032 adds the browser part of the purge invalidation.

## Decision log
- 2026-12-11: One answer, `not_found`, for every denied or unknown topic. Reason: AC-27 rule 4, and a later topic family must not close the connection of an older client.
- 2026-12-11: A duplicate open `sub` closes the connection. Reason: it is a client defect. A second meaning for one ID makes frames ambiguous.
- 2026-12-11: The frame keeps a reference to its subscription object, not only the `sub` text. Reason: a reused `sub` must not get the frames of the old subscription.
- 2026-12-11: The send deadline includes the access step. Reason: it bounds the time that the hand-off holds the locks.
- 2026-12-11: The examination reads the state before a change from the payload keys, not the `kind` text. Reason: the keys are the spec 026 contract, and the live package then imports no service module.
- 2026-12-11: Superseded in round 2: "The watcher fails closed after 3 seconds."
- 2026-12-11, round 2: The watcher fails closed 4 seconds after the start of the last confirmed tick. Reason: an absolute deadline holds also while a read runs. With the 1-second close frame, a connection closes within 5 seconds of the last confirmed state.
- 2026-12-11, round 2: Coalescing, and a screen before the slow-client closure. Reason: unchecked frames must not show hidden activity through a closure. The P limit still applies to frames that passed a check.
- 2026-12-11, round 2: The closures wait for the hub cursor, and a closed subscription drains its queued frames. Reason: AC11 defines the order, and each frame still passes its own check before send.
- 2026-12-11, round 2: A stalled access step closes the connection with `unavailable`. Reason: the transaction state after a cancelled query is unknown, so the connection fails closed.
- 2026-12-11, round 2: `subscribed` and `error` stay bound to the request order. Reason: they answer a request and hold no data beyond that answer.
- 2026-12-12, round 3: Three rules, R1 to R3, instead of one more guard for each case. Reason: rounds 1 and 2 found new cases of one class of race.
- 2026-12-12, round 3: Superseded: "The merged frame moves to the tail" and "Over the ceiling, the connection closes as a slow client."
- 2026-12-12, round 3: A merge stays in place. Only ready items count toward the closure. Pending items over the ceiling fold into a checked refetch. Reason: R2. The P limit of 500 frames or 1 MiB still decides the closure for ready items, so no documented rule changes.
- 2026-12-12, round 3: A subscribe waits for the first hub cursor. Reason: a cutoff before that cursor misses events. A wait is simpler for the client than a new error code.
- 2026-12-12, round 4: Superseded: the round 3 merge of any identical pending item "in place". Now an item merges only into an item that holds all its checks. Reason: the first item can be hidden, and its position then depends on a hidden event.
- 2026-12-12, round 4: The examination reads the access changes from the outbox in its snapshot, not from a list that the hub filled. Reason: rule R1.
- 2026-12-12, round 4: A subscribe retries its snapshot when the hub cursor passed its cutoff. Reason: events after the snapshot and before the registration reached no one.
- 2026-12-12, round 4: A closure has a delivery deadline of 2 seconds and fails closed. Reason: a hand-off can wait on the session row lock with no bound (DEC-37.15).
- 2026-12-12, round 4 (David, PM-85 A): further race cases of this class are Open Risks, not blockers.
- 2026-12-16 (packet 056): the examination reads every user in one snapshot, with set-based queries. Reason: one snapshot for each user passed the 2-second bound under burst load. The equivalence test of packet 056 compares the results with the per-user examination.

## Review round 4
Codex reviewed `d72910c`. David decided PM-85 A: this is the last round. Hermes judged findings 1 to 7 valid. Each code fix has a test that failed on `d72910c` first. The test plan, "Round 4", lists the tests and their results.

## Review round 3
Codex reviewed `f2e50d4`. Hermes judged findings 1 to 9 valid. Each code fix has a test that failed on `f2e50d4` first. The test plan, "Round 3", lists the tests and their results.

## Review round 2
Codex reviewed `d26dd5c`. Hermes judged findings 1 to 12 valid and finding 13 as an open item. Each fix has a test that failed on `d26dd5c` first. The test plan, "Round 2", lists the tests and their results.
