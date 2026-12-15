# Packet 030, live task page and the open-editor notice

## Why packet 030 adds a migration
- Section 030 of the spec 025 build plan has two "Migration:" lines: "none" and "`task.change_revision`".
- DEC-45.9 (C) decides: "Packet 030 adds the column." The first line is a left-over of the first draft.
- Migration `0010` adds the column with a constant default. PostgreSQL 17 stores that default in the catalogue, so the upgrade rewrites no table.

## Why a counter and not the activity
- `occurred_at` of an activity entry is the transaction start time (`now()`).
- `test_late_commit_still_raises_the_counter` shows the problem on PostgreSQL 17. A write starts, waits for the task row and commits after the editor read. Its entry sorts before the editor read.
- The counter rises in the `UPDATE` that holds the task row lock. So it rises in commit order, and the editor sees the late change.

## Why the project-link change raises the counter
- Spec 025, section e, lists the move, the edit, the team change and the assignee changes. Packet 043 added the project-link change later.
- DEC-45.9 says "raised under the task row lock by every change". The link change shows on the task page, so it raises the counter too.
- The link change runs through `_apply()` in `edit.py`, like the edit and the team change. One line covers all three.

## Why `updated_by` is a separate read
- `card_statement()` serves the boards and the search. A join of `user` there adds cost to every board read.
- `read_detail()` reads the name in the same snapshot with one primary-key read. The name is the current profile name, as for the activity actor.

## Why an `error` at subscribe reloads and does not purge
- The client maps every `error` code to one kind. The code `limit` (50 subscriptions) is not an access loss.
- A purge discards the unsaved text. So the page reloads, and a not-found answer then closes the editor (RT-03 exception).
- A real access loss on an open subscription arrives as `subscription.closed {reason: access}`. That frame purges at once.

## Why the editor closes in render
- A purge or a not-found reload makes the task null. `TaskDetail` then sets `editing` to false in the same render.
- So no frame shows the editor without its task, and the notice comes in the same commit.

## Why the purge also advances the load counter
- The reload after the purge already drops older reloads (the newest load wins). The mutation run confirms that the test still passes without the line.
- The line stays, so `purge()` is correct without a following reload. A later caller can call it alone.

## Why the 029 test of an unknown frame type changed
- `live.test.ts` used `task.changed` as the example of a frame type of a later packet. Packet 030 makes it a known type.
- The two tests now use `notifications.changed`, a frame type of packet 032.
