# Packet 030, live task page and the open-editor notice

## Why packet 030 adds a migration
- Section 030 of the spec 025 build plan has two "Migration:" lines: "none" and "`task.change_revision`".
- DEC-45.9 (C) decides: "Packet 030 adds the column." The first line is a left-over of the first draft.
- Migration `0010` adds the column with a constant default. PostgreSQL 17 stores that default in the catalogue, so the upgrade rewrites no table. It still takes a short `ACCESS EXCLUSIVE` lock on `task` and waits for open transactions on it (round 3).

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

# Packet 030, review round 2

## Why one helper purges on every not-found answer
- Round 1 purged only on `subscription.closed`. A 404 of a reload waited for the other read, and an activity 404 kept the task.
- A 404 of any read or write of this task means one thing: the user can no longer read the task.
- `lose()` calls `purge()`, then sets the not-found answer. So the `subscription.closed` path and the not-found path share one code path.
- `purge()` raises the access generation. A write that started before it then changes nothing when it answers.

## Why the project-link write keeps its 404
- The link route answers every denial with the missing-task answer (DEC-37.8). A readable task can get it.
- A purge discards the draft, and RT-03 forbids that while the task is readable. So the reload after the answer decides.

## Why the error code goes to the handler as a second argument
- The board of packet 029 needs no change. Its handler ignores the argument.
- No frame changes. The server already sends `error {sub, code}` (spec 028). This is a client change only.

## Why the API tests use a third writer
- The creator was also the writer. A reload that kept the actor of the create passed the check.
- With the administrator as the writer, `updated_by` must name the actor of the late commit.

## Why AT-100 checks the rise of the counter
- Round 1 left the counter out of the comparison. A hidden write that raised the counter of the shown task then passed.
- Each run now reads the counter first and requires a rise of exactly one, the visible edit.

## Note on the shared `.venv`
- In round 1, one background command ran `make e2e-clean` before it set `UV_NO_SYNC=1`. That plain `uv run` re-pointed the shared `pm_app.pth`.
- Round 2 sets `UV_NO_SYNC=1` on every Make target.

# Packet 030, review round 3

## Why one callback ends every purge
- Round 2 shared `purge()` for the data. But only the `subscription.closed` path replaced the notice, and only the live handlers dropped the window.
- So `purge()` now calls one callback of the page. `TaskDetail` sets it, because it owns the notice, the alert and the live hook.
- The callback lives in a ref. `useTaskPage` runs before `useLiveTask` in the render, so the ref joins them without a new hook order.

## Why the migration documents name a lock
- `ALTER TABLE ... ADD COLUMN` takes an `ACCESS EXCLUSIVE` lock on `task`, also with a constant default. It is short, but it waits for open transactions on `task`.
- The round 1 text said "no new lock". That was true for the task writes only, which reuse their row locks.

## Why the ETag test uses its own task
- `test_each_write_raises_by_one` checks the exact counter after each write. A save with `If-Match: 2` there changes every later value.
- A separate test makes the detail revision and the counter differ, then checks `ETag` and `If-Match`.

# Packet 030, review round 3 fix

## Why the purge keeps the editor notice
- After `subscription.closed`, the page purges and the open editor closes with its own notice. The reload then gets a not-found answer and purges again.
- The second purge replaced the editor notice with the shorter text. A screen reader can miss the first notice.
- Both texts name no task. So the purge keeps the editor notice when it already shows.
