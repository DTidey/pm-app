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
