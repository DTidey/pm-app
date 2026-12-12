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

# Packet 043: the project-link change

## Why every denial gets `404`
- 03-access-control section 2.1 (C, DEC-37.8): "A denied request gets the same response as for a missing task."
- ARCHITECTURE.md 4.5 gives `403` for a visible record that the actor must not change. That rule is P, so the C rule wins.
- So a reader of the task who does not own the destination also gets `404`. The web shows one message for every denial.

## Why the link endpoint calls `update_task()`
- AC-15 (C): "Ordinary task edit permission is insufficient. This applies to every write path."
- The link endpoint builds a `TaskUpdate` with only `project_id`. Both paths then run one function with one check.
- The general update with `title` and `project_id` is one atomic update. A denied link refuses the text change too.

## Why a link change restarts
- A link change is an access change (AC-25 rule 20). It needs `disclosure_revision` `FOR UPDATE` as its first lock.
- The current project is known only after the first read. DEC-29.4 forbids a lock upgrade.
- So the update reuses the packet 036 restart: a shared attempt that rolls back, then one access-change attempt.
- The write inventory counts two helper calls for the link route for this reason.

## Why only the destination columns are locked
- The card gets a new rank only on the destination project board. Packet 036 locks the four columns of the new team board in the same way.
- The source board gets no rank. The exclusive `disclosure_revision` lock already orders every other protected write.

## Why `access.changed` names the destination only
- The payload keys of `access.changed` are in `api/src/pm/live/outbox.py`. Packet 028 changes that module in parallel.
- `task.left_board` carries the source project. The spec lists new keys as a follow-up.

## Why the options route lists the audience
- KX-07 (C) shows the control only to an actor who can perform the change. Each option passes the `authorize()` check of the write.
- The actor manages every listed destination, so it can read the grants (AC-12). The web then needs one request only.
- People with a Portfolio viewer role and retired teams are left out, because they read no task (AC-02, DEC-32.1).

## Why the AT-106 tests simulate two revocations
- No route removes a grant or transfers ownership yet (Increment 4).
- The tests run them on the owner role as access changes: `disclosure_revision` `FOR UPDATE`, the change, then the increment.
- A grant gives no project-link authority (AC-15). So the grant removal test checks the order of the writes only. The spec asks David about it.

## Why the packet 019 body test changed
- Packet 019 refused `project_id` with `422`, because no project-link authority existed (DEC-42.2).
- AT-18 and AT-105 need the general update to run the project-link check. Two cases of `test_invalid_body` now use a malformed `project_id` and a body that also changes the team.

# Packet 043: review round 2

## Why the options reload after every task load
- Ownership, memberships and grants change the options. The task fields do not show them, so a key on the task fields keeps old options.
- The task object is new after every load, also a focus reload. The effect depends on it, and a load counter drops an older answer.
- The shown options stay until the newer answer arrives, so an open form does not flicker away during a reload.
- The assignee candidates had the same key on the team and the project only. They now reload in the same way. A change of scope still drops the old list at once.

## Why the refused-move answer goes to the page
- The form exists only while options exist. An empty or failed refresh after a denial removes it, and its alert went with it.
- The page alert of packet 019 does not depend on the form.

## Why the audience uses `task_reader()`
- `eligible_assignees()` already used the rule "enabled Contributor or administrator" through `_writer()`. `task_reader()` gives it a public name, and `_writer()` calls it.
- A retired team gives no membership access (DEC-32.1). So the operational audience is `null`, and the web names administrators only.

## Why the activity read filters in SQL
- With a filter after the read, the total and the cursor disagree with the page.
- An old release still fails on rows of an action that it does not know. The spec records this as a Follow-up for migrations `0006` and `0009`.

## Why "Back to board" uses the opening project
- Packet 024 validated the history state against the project of the task. After a move, the task has another project, so the state of the opening board failed that check.
- The page records the project of the task at its first load and validates the state against it.

# Packet 043: review round 3

## Why the options keep their task load
- After a reload, the form showed the old options with the new task. The confirmation then sent the new revision with an old audience.
- Each answer now keeps the task object of its load. The preview and "Move task" need the answer of the current load.
- The list stays while newer options load, so the choice is not lost. The form says that the choices are being refreshed.
- The assignee Add combined an older candidate list with a newer task in the same way. It now waits for the list of the current load.

## Why the rollback limit is stated, not fixed
- The tolerant reader runs only in this release and later. An earlier image has the old reader, which raises on an unknown action.
- ARCHITECTURE.md asks for expand and contract or a stated rollback limit. The packet stays whole, so the spec states the limit and a Follow-up asks David to choose.

## Why the opening board is in the history entry
- Component state ends at an unmount. Back and then Forward remount the page, and the first load then shows the new project.
- The history entry of the task page survives the remount. It holds the task ID and the project ID only (DEC-29.5), with the account stamp.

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
