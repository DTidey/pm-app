# Packet 029, review round 4 (final, David, PM-113 A)

## Why a loading tab reads /me again after a signal
- Before its first answer, the tab has no user, so the round 3 receiver ignored the signal. Its pending answer can still show the account of before the signal (finding 1).
- The boundary makes the pending answer stale, so only a read after the signal can show a user.

## Why the request gate also checks the running token
- The unit token was checked only when the unit started. A live reload in flight at a socket close still applied its answer (finding 3). `request()` now checks the token before each read and after each answer.

## Why a REST denial runs the local purge
- A 403 or 404 board read can come before the live control. The create form and the filter options then stay with project data (finding 4). The denial callback now closes them, and the denial message stays.

## Why the bound of the departure check stays
- David accepted the bound of 10 cards and 5 pages for each reload (PM-113 A). A `task.left_board` is a statement of the server, so it needs no check and counts outside the bound.
