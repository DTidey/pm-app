# Packet 017, review round 1: column requests, long reloads and reload messages

Packet: `docs/specs/017-board-order.md`

## Why a request generation for each column

- Load more read the loaded cards before its request and appended the answer after it. Sometimes a reload after a reorder answered first. The late Load more answer then wrote the old order back.
- A counter for each column now marks the newest request. A reload or a Load more increments it. An answer with an older number changes nothing. A reload also ends a pending Load more, so its button works again.
- A new board answer already drops every column change, because the changes belong to one board answer.

## Why the reload follows the cursors

- The server gives at most 200 cards for each request. Load more can load more than 200 cards, so a reload with one request lost cards (KX-04).
- The reload asks for the first page with the loaded count, at most 200. Then it follows `next_cursor` until every loaded card is back or the column ends.
- A `409` between two pages means that the column changed during the reload. The reload then starts once more from the first page. A second `409` gives the reload alert.

## Why the messages wait for the reload

- The messages said "The column is reloaded." before the reload answered. A failed reload left the old order on screen with a message that said the opposite.
- The reload now returns its result. The reason of a failure gets "The column is reloaded." only after a successful reload. A failed reload shows its own alert. A `403` or `404` reload says that access or the project is gone, as the board does.
- The generalising check found the same pattern in Move to. `useApiData().reload()` now resolves with the kind of the newest answer, so the move message can use it.

## Why the Done column keeps its window

- A column answer of the Done column has its own `done_window`. The note under the column showed the window of the first board answer, so its counts and cutoff disagreed with the cards (KX-05).
- The newest Done column answer now sets the window of the note. A new board answer replaces it again.

# Packet 017, review round 2: task row lock order, board answer identity and the shown order

Packet: `docs/specs/017-board-order.md`

## Why the reorder locks the whole column

- DEC-29.4 step 4 locks task rows in ID order. The reorder locked the moved task first. The respace and the repair then wrote other rows, which took their locks later and in another order.
- With equal keys on both boards, a project-board reorder held one task and waited for a second. A team-board reorder held the second and waited for the first. The deadlock retry hid it, but the rule was broken.
- Which rows the respace and the repair write depends on the keys. A smaller lock set needs a plan of every write before the locks, and a check of the set after them.
- The reorder therefore locks the moved task and every task of the named column in one statement, ordered by `id`, before any write. The column lock already serialises every rank writer of the column, so these row locks wait only for writes without that column lock.
- The mode is `FOR NO KEY UPDATE`, the mode of every later `UPDATE`, so no lock is upgraded.

## Why column requests belong to one board answer

- The request generation of round 1 covered one column only. A Refresh gave a new board answer, but a To Do reload of the old answer was still current for its column. Its late answer then reset the column changes to the old board answer, and a Done page of the new answer disappeared.
- A new board answer now makes every pending column request stale and ends a pending Load more. A column answer for an older board answer changes nothing.
- A layout effect records the shown board answer in the same commit. So no answer callback runs between the new render and the record.

## Why each board answer keeps its order

- `useApiData` keeps the old answer on screen while a new one loads. The reorder gate read the newest Sort by choice. After the sort was cleared, the sorted cards were reorderable, and their neighbours rewrote the manual order.
- Each board answer now carries the order and the Done scope of its request. Reordering needs a manual choice and a shown answer in manual order.
- Load more and column reloads send the order and the Done scope of the shown answer. Its cursors are bound to them, so the server does not refuse them with `400`.

# Packet 017, review round 3: one board request at a time

Packet: `docs/specs/017-board-order.md`

## Why one rule replaces the per-case guards

- Rounds 1 and 2 each found another web answer that arrived out of order and wrote over newer state. Each fix added a guard for one case, and the next review found another case.
- David decided on 2026-12-07 to replace the guards with one rule: the board runs at most one request at a time.
- `useSerialQueue()` runs every board request in the order it starts. A request starts at once when the queue is idle, so the timing of a single request does not change.
- `useBoard()` owns the board data and every board request: board loads, column reloads, Load more, Move to, reorders and Create task.
- A write and the reload after it are one unit. The reload reads the board answer that is current when it runs, so a Refresh can never throw the reload away.

## Why the controls are disabled as well

- The queue alone keeps the answers in order. A queued reorder still uses the neighbours of the cards that the user saw, and a pending Refresh can replace those cards.
- So Refresh, Move to, Load more, drag and the four reorder actions are disabled while the queue is busy. A user acts only on cards that no pending request replaces.
- Sort by, the Done scope and a window focus stay available. They replace the whole board answer, so a queued load is correct.

## What became smaller

- `useColumnPages.ts`, `useReorderTask.ts` and `useMoveTask.ts` are gone. The request generations, the shown-board ref and the reload result of `useApiData` are gone.
- `useApiData` is the packet 013 version again. The project list and the team list of the form still use it.
- The column answer still checks that its board answer is shown. That is the second line of defence, not the rule.

## Known limit

- A request that never answers keeps the queue busy. The browser ends it with a network error after its own timeout. A page reload also ends it.

# Packet 017, review round 6: Create task through the guarded queue

Packet: `docs/specs/017-board-order.md`

- Create task used the raw board queue. A create queued behind a Refresh still sent its POST after the board closed, and its handlers ran on the closed form.
- Create now goes through the same guard as every other board request. The guard gives the form `null` when the board closed, and the form stops.
- The raw queue moved from `serialQueue.ts` into `useBoard.ts` and is private there. So no new call site can bypass the guard.
- A late `401` is the one answer that still counts after the close. It ends the session for the whole app (packet 013). The packet 013 test for an account switch during a create found this.
