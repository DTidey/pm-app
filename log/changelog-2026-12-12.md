# Packet 028, review round 3

## Why three rules instead of one more guard
- Rounds 1 and 2 found new cases of one class: a race between the access watcher, the hub, the fan-out, the queue and the writer.
- Each case was one of three faults:
  - a value read before an `await` and used after it
  - two reads in different snapshots
  - a frame that is not tied to a completed check.
- Spec 028 now states three rules, R1 to R3, and maps every path to them. Each round 3 finding is a case of one rule.

## Why a merge stays in place and only ready items count
- A merge that moved the frame to the tail let a hidden duplicate delay a readable frame. A closure at a ceiling of all items let hidden traffic close the connection.
- Rule R2: a pending item never changes the order or the closure count. So a merge keeps the position, and the slow-client closure counts only ready items.
- The P limit of 500 frames or 1 MiB still decides the closure for ready items. A queue of control frames alone still closes at once. No documented rule changes.
- A merge in place still keeps the position of the first item. When that item was hidden and the merged one is readable, the readable frame leaves earlier than its own position. It never leaves before its own event reached the queue. This is a known limit.

## Why pending items over the ceiling fold into a refetch
- `push()` runs in the synchronous fan-out, so it cannot wait for a screen. Without a bound, distinct pending items (for example `task.left_board` with task IDs) can possibly fill the memory.
- Over the ceiling, a pending item folds into one `view.refetch {sub}` of its subscription with all the folded checks. The refetch leaves only when one check passes, so it shows nothing that the folded frames do not show. One refetch for each subscription bounds the memory.

## Why the hub wait target comes from the decision snapshots
- The target was read before the user snapshots. A team move that committed between the two reads was in the decision but not in the target, so the closure went first.
- A change commits its revision and its events together. A target read in the same snapshot as the decision therefore covers the events of every change that the decision saw.

## Why each change keeps its outbox position
- An inbox that subscribed after a change already reads the state after it. A refetch for that change shows the client nothing new and repeats a past event.
- The hub names each event by its cursor while the receivers run. The watcher stores that position with the payload, and an inbox counts only the changes after its own cutoff.

## Why a subscribe waits for the first hub cursor
- The hub starts at the highest position at its start. A subscribe snapshot before that start can have a lower cutoff, and the events between the two never reach it.
- A wait of at most 5 seconds is simpler for the client than a new error code. After the wait, the connection closes with `unavailable`, and the client reconnects.

## Why the screen copies its checks
- `push()` can merge new checks into an item while the screen waits for PostgreSQL. The old code read the check counts again after the query, so one item used the results of the next one.
- The screen now copies the checks of each item before the query. A result applies only to an item whose checks did not change. A changed item stays pending, and the next screen decides.

# Packet 028, review round 4 (David, PM-85 A)

## Why the examination reads the access changes in its snapshot
- The watcher copied the changes that the hub gave before it opened the user snapshot. A change that committed between the two was in the snapshot but not in the copy, so the state before was wrong.
- Each user snapshot now reads the `access.changed` rows of the outbox after the position up to which each inbox was examined. The hub events only wake the watcher.

## Why a subscribe checks the hub cursor in the step that registers it
- The hub gave events after the subscribe snapshot while the subscription was not in the topic index. Those events reached no one.
- One synchronous step now compares the hub cursor with the cutoff and registers. A cursor past the cutoff means a missed event, so the snapshot runs again. A slow snapshot gets at least one retry. After that, a fixed bound applies, and the connection fails closed.

## Why an item merges only into an item that holds all its checks
- A merge in place kept the position of the first item. When that item was hidden, the readable frame moved ahead of another readable frame.
- When the queued item holds every check of the new item, it leaves whenever the new item leaves, and not later. So that merge changes nothing that the client sees. Any other identical item queues on its own, and the hand-off sends the first one that passes.

## Why the retained checks have a bound
- A folded refetch collected one check for each folded event, with no limit.
- A frame now retains at most 64 checks, and the pending ceiling counts each one. At the bound, the refetch keeps the check of its topic. This is an Open Risk: under load, the refetch can leave for a readable topic whose events were all hidden.

## Why the scope events queue before a late closure
- AC11 needs the scope frame before the closure. A hub later than the 2-second wait let the closure go first.
- The user snapshot reads the frame events of each closing topic after the hub cursor. At apply, the watcher queues those that the hub has not given. The subscription leaves the index in the same step, so each event reaches it once.

## Why a closure has a delivery deadline
- A hand-off can wait on the session row lock with no bound (DEC-37.15). A queued closure then waited too.
- A timer fires 2 seconds after the closure queues. If the closure is still in the queue, the connection closes with `unavailable`. The close request cancels the waiting hand-off.

## Why further cases are Open Risks
- David decided PM-85 A: this is the last round, and further race cases of this class are non-blocking.
- The real control is the check before send under both locks, with the fail-closed deadline. A race case can give an extra frame, an extra refetch or a late closure. It cannot give a frame that the check before send denies.

# Packet 044: drag to another column with a drop position

## Why the drop position is part of the move
- KX-08 says that dragging and Move to invoke one narrow workflow operation. A second route for a drag breaks that rule.
- So `POST /api/v1/tasks/{task_id}/move` takes an optional `drop` object. Without it, the move is the packet 012 move.

## Why the drop reuses the reorder neighbour model
- KX-10 decides the answers when a named neighbour left. One model keeps one behaviour for the drag within a column and the drag to another column.
- The helpers moved from `reorder.py` to `placement.py`. `reorder.py` imports `service.py`, so the move service cannot import `reorder.py` without an import cycle.

## Why cards stay draggable while sorted
- KX-11 turns off "drag to reorder within a column" while sorted. It also says that a move to another column still works.
- AT-139 bullet 2 tests a drag to another column while sorted. ARCHITECTURE.md 5.3 says "Moves to another column stay available".
- The brief said "No drag while a sort is active ... as today". The brief also closes the AT-139 drag. So the packet reads that sentence as the drag within a column.

## Why the client sends no drop position while sorted
- The sort lives in the page address only (KX-11). The server does not know it.
- Without a position, the move puts the card at the bottom on both boards, which is the KX-04 rule for a sorted drag.

## Why the drop locks the whole destination column
- The respace and the repair can write any card of the destination column on the drop board, also cards that the actor cannot read.
- `lock_task_rows()` locks the moved task and every card of that column in one statement, in ID order. The move then takes its own row lock again in the same mode, so nothing is upgraded.

## Why the repair writes the moved row once
- The first version wrote the moved row in the move UPDATE and again in the repair. The lock recorder showed `KEY SHARE` locks on the team and user rows after the task rows.
- PostgreSQL runs the foreign key checks of an UPDATE again when the old row version was written by the same transaction (`RI_FKey_fk_upd_check_required`).
- `repair_column(..., write_moved=False)` now returns the moved key, and the move UPDATE writes it. The exact lock list of `test_move_drop_repair` checks this.

## Why a drop below the cards goes after the last loaded card
- KX-10 and DEC-44.5 place a card relative to its visible neighbours. Cards that are not loaded keep their place.

# Packet 044, review round 2 (Codex round 1)

## Why the placement plans its keys in memory
- Round 1 wrote the moved row once. The respace and the repair still wrote some neighbour rows twice.
- In a team column, such a neighbour can belong to another project. Its second UPDATE runs the foreign key checks again and locks that project after the task rows (DEC-29.4).
- `rank_plan.py` computes the respace and the repair from one read of the column. `write_ranks()` then writes each changed row once.
- The generalising check found the same double write in the reorder. The reorder now uses the same plan. The new lock tests fail on the round 1 code for both writes.

## Why the drag keeps the card of its start
- The drop read the card again from the current board. A focus reload during the drag gave it newer revisions, so a stale action passed the CON-01 check.
- The drag now keeps the card, its column and its revisions. A changed card cancels the drop with a notice, and the user drags again.

## Why a card drag carries its own data type
- While the board was busy, the cards had no drag-end handler. A cancelled drag left its state behind, and a later file drop on a column moved the card.
- The drag-end handler now stays attached. A drop also needs the data type `application/x-pm-card`, so a foreign drop never moves a card, even with a stale drag state.

## Why the saved message checks the reloaded board
- KX-08 asks for a saved message and a task link when a moved card falls outside the filter or the page. The server pages and filters the board, so only the reloaded answer can tell.
- The link uses the same `Link` form as the card titles, with the board return state.

## Why the concurrency test holds the first writer
- The barrier checked the arrival order before the shared column lock. So both runs possibly took the locks in the same order.
- The first writer now holds after its column lock and its task rows. The test checks with `pg_blocking_pids()` that the second writer waits for it.

# Packet 044, review round 3 (Codex round 2)

## Why a background load waits for the drag end
- RT-02 says that a dragged card does not move until the drop ends. A focus reload during a drag moved or removed the card under the pointer.
- The window focus reload and the reload after a create now wait while a drag runs. They run once after the drop, the drag end or the end of the columns.
- The drag-start revision check stays as the second guard, for a read that is not deferred.

## Why a denial does not wait
- AC-29 removes data that the user can no longer read at once. So a board read that answers `401`, `403` or `404` applies at once, also during a drag.
- The columns go with the denial, so the drag ends with them. The deferred load and the pending saved message are dropped.

## Why a denial clears the saved link
- The link names a task. After a denial, the user possibly cannot read that task, so the page must not show its ID or its link.

## Why a saved move waits for the current view
- A filter change drops the follow-up read of a move. Round 2 then lost the saved message, although the new view hid the card.
- The move now stays pending in the queue state. The first load of the current view decides the saved message and the link.

## Why a reorder counts the old key of its card
- The column read left out the moved card. When it held the only overlong key, the reorder skipped the full-column repair of packet 017 AC6.
- The read now includes the moved card, so its old key counts. A drop has no old key in the destination column, so it does not change.

## Why the move route documents two 422 formats
- A missing reference answers a problem body. A malformed field answers the FastAPI `detail` list as `application/json`.
- The move route names both. The shared `INVALID_REFERENCE_RESPONSE` lives outside the tasks module, so its change is a follow-up.

# Packet 044, review round 4 (Codex round 3)

## Why the saved link needs a task read
- KX-08 asks for a "permitted task link". A board answer without the card does not prove that the user can still read the task.
- An owner can link the task to a restricted project after the move. The board still answers `200`, but the task answers `404` for this user.
- So the board reads the task before it shows the ID and the link. The read runs in the queue unit of the deciding load, so the one-request rule holds.

## Why every view change starts a new generation
- Only a filter change dropped an old board read. A sort or Done scope change let an old answer decide the saved notice of the new view.
- One rule now covers the three view changes. The filter generation of packet 024 becomes the view generation.

## Why the route names the validation schema
- FastAPI does not merge a route-level `422` with the entry that it generates. The route entry therefore names `HTTPValidationError` by reference.

# Packet 044, review round 5 (Codex round 4, final round)

## Why the move notice waits for the access decision
- The notice named the task as soon as the move succeeded. The task read can still answer `403` or `404` afterwards.
- So the notice says "The move is saved." until the board shows the card or the task read answers `200`.

## Why the task read uses the view abort signal
- A view change left the task read in the queue, and other reads waited for it.
- The task read now runs through `read()` with the view abort signal. A view change aborts it, and a late `401` still ends the session.
