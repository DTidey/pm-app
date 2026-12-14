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

# Packet 029, review round 5 (final, David, PM-114 A)

## Why the doubt check lives in requestJson
- An evicted tab keeps the user bar of A. After B signs in elsewhere, the cookie belongs to B, so a board read answers for B (blocker 1).
- The first version checked the doubt in the board request gate. The generalising test showed that the create form reads use another path. `requestJson` serves every screen request, so the check now lives there.
- `/me` uses `apiFetch` directly, so the check does not call itself.

## Why a valid live frame ends the doubt
- The server accepts `hello` only with the CSRF token of the session of the cookie. A valid frame after `hello` therefore proves that the cookie still belongs to the shown session.

## Why only a live column reload turns a denial into the board purge
- The column read checks the same project access as the board read (blocker 2). The reload after a user reorder keeps the alert of packet 017, which tells the user what happened to the action.

# Packet 029, review round 6 (last, David, PM-115 A)

## Why a /me check no longer ends a doubt
- An evicted tab has no live connection. After one `/me` check confirms A, B can still sign in elsewhere before any signal arrives (blocker 1).
- A valid live frame proves the session of the CSRF token at that moment, and the server closes the connection at a session end. So only that frame ends the doubt.

## Why a 401 skips the doubt check
- A 401 proves that the session ended. With the check first, a failing `/me` turned the 401 into a plain failure, and the create form kept its project notes (blocker 2).

## Why the restored-tab case waits for a stable view
- The first round 6 run of `make e2e-dev` failed the restored-tab case on a frame of A before the sign-out. The fresh document of tab two made tab one mount again.
- Those reads now wait for the `/me` checks of the doubt, so they render later, after the recorder started. The frame belongs to the valid session of A. The case now starts the recorder when the view of tab one is stable.
