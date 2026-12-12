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

