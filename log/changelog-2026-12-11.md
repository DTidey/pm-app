# Packet 027: merge of main after #75 (packet 031)

## Why the notification purge is a `_run_purge` step
- Main ran the notification purge through `run_notification_purge()`, with its own transaction and log lines. Packet 027 runs each purge through `_run_purge()`, which also records the run in `LiveStats`.
- A separate call keeps the notification purge out of the summary line. So the purge is one more step, with the key `notification_purge`.
- `purge_notifications()` returns the deleted rows and the inbox events. `_run_purge()` accepts this pair and logs main's exact INFO line.
- The failure line is the same as main's line, because `_run_purge()` uses the step name.

## Why the notification purge runs second
- Main's timer test reads the first two log lines that contain "purge". It expects the outbox line first and the notification line second.
- Each purge has its own transaction, so the order does not change what each purge deletes.
- The ended-session purge therefore runs third. Its tests count its lines and do not read their position.

## What stays from main
- `run_notification_purge()` stays in `pm.modules.notifications.purge`. The timer no longer calls it, but a main test calls it directly.

# Packet 028: live subscriptions and the per-recipient check

## Why the check before send sits in `hand_off()` behind a `Screen`
- DEC-29.3 and DEC-37.14 need the access step in the hand-off transaction, after the `disclosure_revision` lock and the session step.
- `hand_off()` stays the only place that sends. The connection gives it a `Screen` with the checks of the batch. A batch of control frames reads nothing, so the packet 027 tests and costs do not change.
- One batch has at most three access queries: readable tasks, readable boards and old scopes.
- The send deadline includes the access step. It bounds the time that the hand-off holds the locks, as in packet 027.

## Why a queued frame keeps its subscription object
- A client can unsubscribe and use the same `sub` again for another topic. A frame of the old subscription must not go out with that `sub`.
- The writer drops an event frame whose subscription object is no longer the open one, just before the send. No yield comes between this check and the write.

## Why one answer, `not_found`, for every denied topic
- AC-27 rule 4 needs the answer of a missing record for a denial.
- A topic of a later increment (`team-board`, `project`) gets the same answer. An older client then keeps its connection when the server adds a topic.
- A malformed message, by contrast, is a client defect and closes the connection with `protocol`, as in packet 027.

## Why the examination reads the state before a change from the payload keys
- AC-29 rule 2 allows `view.refetch` only for an affected view. The hub keeps no state for each connection (spec 025, decision log, round 4).
- The spec 026 payload keys say what changed. The live package then imports no service module for the `kind` names.
- A membership change has no direction key. A member now joined, so the state before has no team. A non-member left, so the state before has the team, when the team is not retired.
- An unknown payload, for example `dev_seed`, only starts the closure re-check.

## Why the examination uses one `actor_snapshot()` for each user
- Packet 039 requires subscription checks to load the actor as the first statement of their snapshot. `test_read_snapshot_inventory.py` allows `read_snapshot()` only in listed modules.
- The examined revision is the lowest revision that a user snapshot saw. A change during the run therefore starts another run.

## Why the watcher fails closed after 3 seconds
- Superseded in round 2: the deadline is now 4 seconds after the start of the last confirmed tick. Refer to "Why the fail-closed deadline is absolute".
- ARCHITECTURE.md 6.4 and AC-27 rule 18 (P 5 seconds): when the hub cannot confirm access, it closes the connections.
- A lost `disclosure_changed` waits at most 1 second for the next revision read. Then 3 seconds of failed reads or examinations, then 1 second for the close frame. This is 5 seconds, the same sum as the packet 027 reconciliation.
- The watcher reads nothing while no subscription is open. A connection without a subscription gets only control frames, and the reconciliation covers its session.

## Why the subscribe registration can wake the watcher
- An access change can commit between the subscribe snapshot and the registration. The watcher can examine the new revision before the subscription exists.
- The subscription keeps the revision of its snapshot. When it differs from the last revision that the watcher read, the watcher examines again.

## Why the registry listen hook awaits the reconciliation
- Spec 027, "Follow-ups" (Codex round 4, finding 2): after a `LISTEN` reconnect, the session query and the close requests must come before the backlog read.
- The hooks are now async, and the hub awaits them. The reconciliation keeps its 1-second bound and fails closed, so a slow database cannot hold the hub for longer.
- The access watcher hook does not wait. The check before send stops every frame of the backlog.

## Why a reader defect closes the connection
- The reader now runs the subscribe check. Without a handler, an unexpected error stops the reader task without a sign, and the client waits.
- The reader logs the error with its traceback and closes the connection with `unavailable`. The client reconnects.

# Packet 028, review round 2

## Why registrations stay pending until an examination covers them
- A tick copied the subscriptions before its revision read. A registration during the read, with a snapshot at the old revision, did not wake the watcher. The tick then examined only the copy and recorded the new revision as examined.
- The tick now copies after the read, and each registration stays in a list until a successful examination covers it. A registration with an older snapshot revision than the last read starts an examination.

## Why the state before an access change is built by undoing all changes together
- The selectors filter retired teams in SQL. Adding a retired team back to `team_ids` therefore showed nothing, and a notification seen only through that team's grant gave no `view.refetch`.
- `Actor.restored_team_ids` names teams that count as not retired. Only the live state before a retirement sets it. `load_actor()` never does, so no route changes.
- Two changes in one examination, for example a team move and the removal of the old-team membership, hid each other when each was compared alone. The undo now runs over all changes, newest first, on one evolving state.
- A membership change has no direction key. On the evolving state, a member now joined and a non-member left, so two changes of one team stay right.

## Why the queue coalesces and screens before a slow-client closure
- Superseded in round 3 (log of 2026-12-12): a merge stays in place, and the ceiling folds pending items instead of a closure.
- A revoked subscription that waits for its closure can get a burst of hidden events. A slow-client abort then shows that activity and drops the other subscriptions.
- Spec 025, section d, already proposes coalescing (New). Identical event frames of one subscription merge into one frame with all their checks. The merged frame moves to the tail, so it never leaves earlier than its newest part.
- Over the P limit, the writer screens the queue first. A drop is always safe, so the screen needs no lock. The hand-off still checks each frame that survives.
- The P limit of 500 frames or 1 MiB still decides the slow-client closure for frames that passed a check and for control frames. A ceiling of twice the limit bounds the memory while a screen waits. Packet 033 measures it.

## Why the fail-closed deadline is absolute
- The old clock started at the first failure that the watcher saw, after a 1-second wait and a 1-second read bound. A stalled read closed after about 6 seconds.
- The deadline is now 4 seconds after the start of the last confirmed tick. Every read, examination and hub wait stops at it. With the 1-second close frame, a connection closes within 5 seconds of the last confirmed state.

## Why a stalled access step closes the connection
- `idle_in_transaction_session_timeout` does not end an active query, and the access step runs while both locks are held.
- The step now runs under the budget left on the loop clock and with the same `statement_timeout`. After a cancel, the state of the transaction is unknown, so the hand-off rolls back and the connection fails closed with `unavailable`.

## Why the closures wait for the hub
- AC11 needs the scope frame of a team change before the closure. The examination can run on `disclosure_changed` before the hub reads the events of the same commit.
- The watcher reads the highest outbox position with the revision, in one statement. A change commits its revision and its events together. The closures wait until the hub cursor reaches that position, for at most 2 seconds and never past the deadline.
- A closed subscription takes no new frame. Its queued frames still leave, each after its own check, and `subscription.closed` follows them.

## Why each subscription has a cutoff
- RT-07: no replay. An event that committed during a disconnect and that the hub reads after the resubscribe reached the new subscription.
- The subscribe snapshot also reads the highest committed outbox position. DEC-37.10: a lower position cannot commit after a higher one is visible. So every event that the client's refetch misses has a higher position.
- `HubEvent` keeps no `pos` (packet 026 asserts it). The hub sets its cursor to the event before it calls the receivers, and the registry reads the cursor. `pos` stays in the server.
