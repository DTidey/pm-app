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
