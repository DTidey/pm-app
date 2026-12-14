# Build the live project board in the web client

**Spec file:** `docs/specs/029-live-board.md`  
**Spec slug:** live-board  
**Status:** Draft  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-13

## Problem statement
- DEC-45 approves the live updates design of spec 025. Packets 026, 027 and 028 built the server side: the outbox, the hub, `/api/v1/live`, the session rules, the subscriptions and the check before send.
- The web client has no live code. A second user sees a change only after a Refresh, a focus or a reload. RT-01 and RT-02 (C) need the change "within about 1 second".
- A background tab learns of a sign-out, an account switch or a session expiry only at its next focus. Packet 034 accepted this gap until packet 029 (David, PM-23 A, 2026-12-09).
- Packet 029 is the fourth build packet (spec 025, "Build plan", 029). Goal: a live project board in the browser, and the live parts of AT-108.
- Affected area: new modules in `web/src/`, `useBoard.ts`, `Board.tsx`, `App.tsx`, the AT-108 Playwright cases, one new Playwright case and two API tests.
- Expected outcome:
  - A board shows a change of another user without a Refresh. It shows Live or Reconnecting.
  - A dragged card does not move until the drop. A card that leaves the filter leaves with a short notice.
  - After a reconnect, the board reads its data again. The server replays nothing.
  - A sign-out, an account switch or a session expiry clears every open tab at once, with no queued refetch.

## Build plan section 029 (spec 025, quoted)
> - Scope:
>   - one live client module in `web/src/`: connection, backoff, `hello`, resubscribe and the refetch of open views on reconnect
>   - the AC-29 purge on `subscription.closed`, `view.refetch` and `connection.closed`
>   - the connection indicator (KX-01, RT-02)
>   - column reloads through the `useBoard()` queue with the 300 ms debounce, the drag hold and the filter-leave notice
>   - screen-reader announcements without a focus move.
> - Migration: none.
> - AT:
>   - AT-62 (project board parts), AT-96 (the live reorder part) and AT-65 (board part)
>   - AT-66 (client part) and AT-90 (client part)
>   - AT-108 (the live parts: no queued refetch after sign-out)
>   - AT-132 (the RT-07 part, built here).
> - Evidence for AT-96: an API test that a reorder sends `column.changed {order}` to a second project-board subscriber. A web test shows that the frame reloads the column. Packet 033 measures the time.
> - Evidence for AT-132: a test that restarts the hub with open connections. The client reconnects and its board matches the saved state. Increment 7 acceptance runs AT-132 itself, with a deploy rehearsal.
> - Gates (Decision 15): the Increment 2 part of AT-107.
> - Depends on: 028. Packet 024 (board filters).

Mapping of each line to an acceptance criterion:

| Line of section 029 | AC |
|---|---|
| Live client: connection, backoff, `hello`, resubscribe | AC1, AC2 |
| Refetch of open views on reconnect | AC3 |
| AC-29 purge on `subscription.closed` and `view.refetch` | AC8 |
| AC-29 purge on `connection.closed` | AC9 |
| Connection indicator (KX-01, RT-02) | AC4 |
| Column reloads through the `useBoard()` queue with the 300 ms debounce | AC5 |
| Drag hold | AC6 |
| Filter-leave notice | AC7 |
| Screen-reader announcements without a focus move | AC10 |
| Migration: none | AC15 |
| AT-62 (project board parts) | AC4, AC5, AC6, AC7, AC14 |
| AT-96 (the live reorder part) and its evidence | AC11 |
| AT-65 (board part) | AC3 |
| AT-66 (client part) | AC12 |
| AT-90 (client part) | AC3, AC8 |
| AT-108 (the live parts) and the packet 034 Follow-up | AC9, AC13 |
| AT-132 (the RT-07 part) and its evidence | AC3 |
| Gate: the Increment 2 part of AT-107 (DEC-45.15, R-014) | AC8 |
| Depends on 028 and packet 024 | AC5 (the filters of packet 024) |

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| RT-01 | C | 01-work-management.md | A second viewer of a project board sees a change without a manual refresh. Packet 033 measures the time |
| RT-02 | C | 01-work-management.md | Column reloads on an event, the drag hold, the filter-leave notice, the connection indicator and the AC-29 removal on the board |
| RT-05 | C | 01-work-management.md | Every refetch after an event or a reconnect is a background request without the marker |
| RT-07 | C | 01-work-management.md | After a reconnect, the board reads its data again. No replay. The clearing of queued updates on sign-out and account switch |
| KX-01 | C | 01-work-management.md | The last-refresh time becomes the connection indicator (RT-02) |
| KX-09 | C | 01-work-management.md | Live changes on the narrow view. No card moves under an ongoing drag. The counts update |
| AC-27 rules 15, 19 | C | 03-access-control.md, section 2.5 | The client side: a non-disclosing message and a reload after a closed subscription |
| AC-29 rules 2-5, 7 | C | 03-access-control.md, section 2.9 | The purge on `subscription.closed`, `view.refetch`, a session end and an account switch, in every tab |
| DEC-29.1 | C | 07-decision-register.md | Invalidation only. The client never places a card from an event |
| DEC-29.5 | C | 07-decision-register.md | Every tab clears before it renders, also when the live channel reports the session end |
| DEC-31.4 (300 ms) | C | ARCHITECTURE.md 5.3, 6.6, 6.8 | The refetch debounce for each view |
| DEC-45.1, DEC-45.5, DEC-45.6 | C | 07-decision-register.md, section 5.24 | The client of `/api/v1/live`, the `hello` message and the board event shape |
| DEC-48 | C | 07-decision-register.md, section 5.27 | Round 7: the session design relies on the server binding of every read (packet 051). The client session-doubt checks are removed |
| DEC-45.15 (R-014) | C | 07-decision-register.md, section 5.24 | The Increment 2 part of AT-107: the purge after a membership removal, the drag cancel and a web test of `view.refetch` |
| DEC-37.13 (N-017) | C | 07-decision-register.md | The strict frame check in the AT-108 browser cases |
| ARCHITECTURE.md 6.6, 6.8 (reconnect backoff) | C / P | ARCHITECTURE.md | Client behaviour. The backoff values "1 to 30 seconds with jitter" stay P |

AT mapping:
- AT-62 (C), project board parts: the move, the create, the edit and the assignment reach a second board through `column.changed`. The counts update in place. The drag hold. The filter-leave notice. The indicator. The team board, task detail and project page parts are later packets.
- AT-65 (C), board part: the reconnect refetch, also after a long outage with many changes.
- AT-66 (C), client part: refetches after an event and after a reconnect carry no marker.
- AT-90 (C), client part: after a reconnect, a board that the user can no longer read gets the denial. The client removes its data.
- AT-96 (C), the live reorder part.
- AT-107 (C), the Increment 2 part (DEC-45.15).
- AT-108 (C), the live parts.
- AT-132 (C / P), the RT-07 part.
- AT-31 (C / P) and AT-136 (C / P): the web tests of announcements without a focus move. Packet 033 runs the manual sessions.

## Scope
In scope:
- `web/src/live.ts`: the live client. One connection for each signed-in tab.
- `web/src/liveContext.ts`: the React context and the hook that owns the client for the session.
- `web/src/useLiveBoard.ts`: the board subscription, the 300 ms debounce, the drag hold and the reconnect refetch.
- `web/src/LiveIndicator.tsx`: Live, or Reconnecting with the time of the last update.
- `web/src/useBoard.ts`: a live column reload unit, the purge, the departure notice and the last update time.
- `web/src/Board.tsx` and `web/src/App.tsx`: the wiring and the session-end path.
- `web/src/testSetup.ts`: an inert `WebSocket` for every Vitest test, so no test opens a real socket.
- Vitest tests with a fake socket.
- `api/tests/test_live_at96.py` and `api/tests/test_live_restart.py`.
- The packet 034 Follow-up: the strict frame check in `at108-two-tabs`, `at108-account-switch` and `at108-session-expiry`.
- `e2e/tests/live-board.spec.ts`: one Playwright case with a live connection, and its project in `e2e/playwright.config.ts`.
- `CHANGELOG.md`, `log/changelog-2026-12-13.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Packet 030: the `task:{id}` subscription, the task page reload and the "Changed by" notice. Packet 032: the `user:{id}` subscription and polling. Packet 033: the measurements and the manual sessions.
- The team board (Increment 3). The project page (Increment 4).
- Any change in `api/src/pm/`. No server protocol change.
- A migration. A new dependency: the client uses the browser `WebSocket`.
- `docs/requirements/`, `docs/ARCHITECTURE.md`, the ADRs, other specs and `.github/`. Refer to "Follow-ups".

## Assumptions
- The server is as packets 027 and 028 built it. The close code 4001 means that the session ended. A refused handshake has one form, and the browser sees it only as a close before the open.
- A session that ended never becomes valid again. A 4001 therefore ends the session of the tab for certain.
- Headless Chromium runs the timers and the socket events of a background tab.

## Proposed behavior / API
### The live client (`web/src/live.ts`)
- One `LiveClient` for each signed-in tab and session. `App` creates it when a session is confirmed and closes it when the session, the user or the CSRF token changes.
- Address: `wss://<host>/api/v1/live` on HTTPS, `ws://` on HTTP. Subprotocol `pm.live.v1`. No token in the address (SES-01 item 10).
- On open, the client sends `{"type": "hello", "csrf_token": <token>}` first. Then it sends `subscribe` for each open subscription.
- Each subscribe gets a new `sub` ID (`s1`, `s2`, and so on, for each client). A frame of an old `sub` ID changes nothing.
- States: `connecting`, `open`, `waiting` (a reconnect timer runs), `stopped` (a session end, a disposal or a `pagehide`).
- A subscription has its own state: `pending`, `subscribed` or `closed`.

Backoff (P, ARCHITECTURE.md 6.8 and spec 025 section a: "Exponential backoff with jitter, 1 to 30 seconds"):
- Retry k (k = 0, 1, 2, ...) waits a random time between half and all of `min(30 s, 1 s × 2^k)`, at least 1 second.
- So the waits are 1 s, 1-2 s, 2-4 s, 4-8 s, 8-16 s, then 15-30 s.
- k goes back to 0 when a connection receives its first valid frame. That frame proves that the server accepted `hello`.
- Round 3 (finding 6): the `/me` check after a close before the first valid frame is not a wakeable wait. An `online` event or a `visibilitychange` during the check opens no socket.
- Round 2 (finding 8): a valid frame is a `heartbeat`, or a known frame type of an open `sub`. Malformed text, an unknown type and a frame of an old `sub` reset no backoff and rearm no watchdog.
- New (spec 025 section a): a `visibilitychange` to visible and an `online` event end a running wait at once.

Close codes (spec 027, "Frames and close reasons"):

| Close | Client action |
|---|---|
| 4001 `session_ended` | Stop. Tell `App` at once. No reconnect |
| 4003 `connection_limit` | Wait. Reconnect only at the next `visibilitychange` to visible or `online`, so 11 tabs do not push each other out |
| A close before the first valid frame (a refused handshake, no network, or 1008 for the CSRF token of an older session) | Ask `App` to check the session with `GET /api/v1/me`, without the marker. The next retry starts only after the answer (round 2, finding 2) |
| Any other close after a valid frame (4002, 1008, 1009, 1012, an abort) | Reconnect with backoff |

- Watchdog (New, spec 025 section h): 60 seconds without a valid frame closes the socket, and the client reconnects with backoff.
- `pagehide`: the client closes the socket and stops. A page with an open socket does not enter the back-forward cache. A restored page gets a new client after `/me`.
- Frames: `subscribed`, `error`, `subscription.closed`, `view.refetch`, `column.changed`, `task.left_board` and `heartbeat`. The client ignores an unknown frame type and a frame of an unknown `sub`.
- `error {code}` closes the subscription. The client does not subscribe again until the next connection.

### Session design after DEC-48 (round 7, David, PM-117 A)
- Packet 051 (DEC-48) binds every API read to its session. Every request carries the CSRF token of its session. The server answers a read whose token does not match the cookie with `401 session_changed`.
- So a tab of A that sends a read after B signed in never gets data of B. The client needs no session check of its own on reads.
- One rule for a session end. These events take the session-end path of packet 051 (`endSession()` in `web/src/App.tsx`):
  - a `401` of any reason, on a board read, a column reload or any other screen request
  - a `4001` close of the live connection (`session_ended`)
  - a content-free signal of another tab (`BroadcastChannel`, refer to below).
- The path closes the protected screens and clears the session token at once. So no queued board unit sends after the end: the board refuses a request while no session is current. Then the path purges the browser state and reads `/me`.
- The `/me` answer decides. The same user opens fresh screens. Another user runs the account-change purge. No session shows the sign-in link.
- A `4003` eviction keeps its existing state: the board shows Reconnecting, and the client reconnects at the next visibility change or `online` event. It needs no `/me` gate, because every read carries its own token.
- A close before the first valid frame asks for one `/me` read, and the next retry waits for the answer. The server refuses the `hello` of an older session with 1008, so a reconnect after a switch reaches the account-change purge.
- Before the unmount, the live client drops every queued refetch, every held reload and every debounce timer (AT-108, RT-07, AC-29 rule 4).
- Every tab has its own connection. The server closes each one with 4001 at a sign-out, at a sign-in that replaces the session and at a deadline. So every connected tab clears at once, with no focus.

### Session-end signal between tabs (PM-108 A, kept in round 7)
- `web/src/sessionSignal.ts` uses `BroadcastChannel` on the channel `pm-session`. The signal is the fixed text `session-end`. It carries no user data.
- A tab posts the signal when it learns of a session end itself: a 401, a 4001 or a sign-out. A tab that gets the signal does not post it again, so signals never chain between tabs.
- A signed-in tab that gets any message takes the session-end path. A receiver never reads the content. A signed-out tab ignores the signal.
- The signal still speeds up the purge of a tab without a live connection, for example after a 4003. That tab otherwise keeps the cards of A on the screen until its next read.
- The channel closes at `pagehide` and opens again when the page comes back from the back-forward cache. Chromium evicts a cached page when its channel receives a message.
- Without `BroadcastChannel`, nothing is sent. A tab then learns of the end at its next read, focus or visibility change.

### Removed in round 7 (superseded by DEC-48)
- Superseded: the request gate of the session (`web/src/sessionGate.ts`, round 3). The session token of packet 051 does its job.
- Superseded: the session doubt and the `/me` check of each held board, column and filter answer (rounds 5 and 6). The server binding makes these checks unnecessary.
- Superseded: the fresh-document `session-changed` signal (round 3, PM-109 A). It made every signed-in sibling tab mount again at each new tab. An evicted tab now learns of a switch at its next read or reconnect.
- Superseded: the loading-tab rule (round 4, finding 1) and the 403 rule for `/me` (round 2). A late answer of an older session carries the token of A, and the server refuses its reads.
- Superseded: the 4001 purge of round 3, finding 3, as its own path. The session-end path of packet 051 advances the epoch and purges the search memory and the browser state.

### The board (`web/src/useLiveBoard.ts`, `web/src/useBoard.ts`)
- The board subscribes to `project-board:{project_id}` while it is mounted and a client exists.
- `column.changed {column}`: the column joins the waiting set. The first frame of a window starts a 300 ms timer (C, DEC-31.4). The timer does not restart on later frames, so a stream of frames cannot hold the reloads forever.
- When the timer fires, the board adds one `reloadColumn()` unit to the `useBoard()` queue for each waiting column. A column that already has a queued unit that has not started gets no second unit.
- Each unit reads the board view, the filters, the sort and the Done scope when it starts, through `reloadColumn()` (packet 024). It reloads the loaded range of the column. A filter change before the unit starts drops it (the view generation of packet 024).
- Round 2 (finding 4): each unit belongs to one connection. Every close of the connection drops its queued and held units. A unit of a closed connection does nothing when it starts.
- Round 3 (findings 1 and 5): every queued or deferred unit of the board carries a token. The token holds the access generation, and the connection generation of a live unit. This covers reads, live column reloads, live full loads, writes and their continuations. A purge and a session end advance the access generation. A unit with an old token does not start. A write that answers after the change reports nothing and loads nothing. The full load after `subscribed` carries both generations, also when a drag defers it.
- `task.left_board {task_id}`: the board removes the card when its batch runs, then reloads its column. Round 2 (finding 6): the reload asks for the range that the column had before the removal.
- Drag hold (C, RT-02, ARCHITECTURE.md 6.6): while a drag runs, the timer still fires, but the units wait. After the drop, the units go to the queue after the drop write. Simple rule: every live reload waits during any drag, not only the reload of the dragged card.
- Round 2 (finding 5): a drag can also defer a full load. After the drop, that load runs once, and it decides the departures of the held work as one batch.
- Filter-leave notice (C, RT-02): the last unit of a batch counts the cards that left a reloaded column. It counts only the cards that are on no column now.
- Superseded in round 3: "a card that left a reloaded column counts only when every column of the batch is complete."
- Round 3 (finding 7): each other candidate is checked through the paginated API. A task read gives the column of the card now. Then pages of that column with the board filters show whether the card still matches. A denied task read means that the card left.
  - At most 10 candidates and 5 pages of 200 cards for each candidate are checked. Without an answer within these limits, the card gives no notice (David, PM-113 A).
  - A card of a `task.left_board` frame always counts. Round 4 (finding 6): these cards do not count toward the bound of 10.
  - So a filter departure from a paginated column gives the notice. A card after the loaded range and a move whose frames fall in two windows give no notice.
- The status line then says:
  - with a filter, for one card: "A task no longer matches the filters and left the board."
  - with a filter, for n cards: "<n> tasks no longer match the filters and left the board."
  - without a filter: "A task left this board." or "<n> tasks left this board."
  - The notice names no task, because the task can be one that the user can no longer read (AC-29 rule 3).
- Reconnect refetch (C, RT-07): after each `subscribed` of the board subscription, the board queues one background full load. The server sends events only after its subscribe snapshot, so a load after `subscribed` misses nothing. This also covers the first subscribe and a subscribe after a reconnect.
- Every live reload and every reconnect load is a background request, without the marker (SES-01 item 3, AT-66).
- Last update time: the time of the last board or column answer that the board applied.

### The connection indicator (`web/src/LiveIndicator.tsx`)
- C (RT-02, KX-01): "Live" while the client is open and the board subscription is `subscribed`.
- Otherwise "Reconnecting." and, after a first update, "Last update at HH:MM:SS." in local time.
- The indicator is plain text. It is not a live region, so a short reconnect does not interrupt a screen reader.
- The board shows the indicator only when a live client exists and the board answer is ok.

### Background work and the focus (round 2, finding 7)
- The `useBoard()` queue marks a unit of a user action as `busy`, and every unit as `working`.
- Background units are the focus load, the live reloads, the reconnect load and the purge load.
- During `busy`, the board controls are disabled, as before.
- During background work only, the controls stay focusable. They get `aria-disabled="true"`, and each handler ignores the action until the work ends. So a live reload never takes the focus away from a control that stays on the page.
- Round 3 (finding 8): some reorder buttons name a position that the card cannot take. These are Up and Top of the first card, and Down and Bottom of the last. They also use `aria-disabled`. So a live reorder that makes the focused card first keeps the focus.
- Round 3 (finding 8): a live purge closes the create form with no focus restoration.

### The AC-29 purge on the board
- `subscription.closed {reason: access}` and `view.refetch`: the board purges at once:
  1. It drops the waiting columns, the held reloads and the deferred load.
  2. It starts a new view generation, so every queued read stops and the reads in flight are aborted.
  3. It removes the board answer from memory. The columns, the cards and the saved-move link go. A drag in progress ends, because its columns go.
  4. Round 2 (finding 3): it closes the create form, with the project notes that it read, and drops the loaded filter options. The options load again only for a readable board.
  5. The status line says "The board is loading again." With a drag in progress, it says the lost-drag notice of packet 047 instead.
  6. It queues a background full load. The load gets the normal denial, or the board that the user can still read.
- After `subscription.closed`, the board subscribes again after its next ok load. After `error`, it subscribes again only on the next connection.

### Announcements
- The live notices use the existing status line (`role="status"`, polite). No live code moves the focus.
- A live reload keeps the focus on a control that is still on the page. React keeps the nodes of the cards that stay, by card ID.

### Examples
```text
client -> {"type":"hello","csrf_token":"<csrf>"}
client -> {"type":"subscribe","sub":"s1","topic":"project-board:<id>"}
server -> {"type":"subscribed","sub":"s1"}            -> one background board load
server -> {"type":"column.changed","sub":"s1","column":"todo","change":"order"}
                                                       -> 300 ms later: one To Do reload
server close 4001 session_ended                        -> hide, GET /api/v1/me, purge
```

### The AT-108 Playwright cases (packet 034 Follow-up)
- `at108-two-tabs`: tab two shows the sign-in link after the sign-out in tab one, with no focus. Its frames use the strict check (`leaks`).
- `at108-account-switch`: tabs one and two show B after the sign-in of B in tab three, with no focus. Their frames use the strict check. The tab of A sends no read of the old page after the switch. The held reads of packet 048 therefore hold no read from before the purge. `expectOldReadChangesNothing()` becomes `expectNoOldRead()`.
- `at108-session-expiry`: tabs one and two show the sign-in link after the expiry, with no focus. Their frames use the strict check.
- Round 2: `at108-account-switch` also records both tabs of its second case and runs the strict check (finding 9).
- Round 2 (PM-108 A): `at108-evicted-tab.spec.ts`. A board tab and a second tab of one session open ten more sockets, so the board tab is evicted with 4003. A sign-out in the second tab clears the evicted tab with no focus, through the session signal.
- `at108-screen-signed-out`: the case tests the order of a screen 401 and the `/me` 401 at a focus. A live channel ends the session before the focus. So the test routes the live connection of the case to a silent mock (`routeWebSocket`). The focus check stays only for this case. It models a tab without live delivery, for example on a network that blocks WebSocket.
- `live-board.spec.ts` (New): two users on one new project board. A moves and reorders cards. The board of B shows each change with no reload, and shows Live.

## Acceptance criteria
- AC1: The live client opens `/api/v1/live` with the subprotocol `pm.live.v1` and no token in the address. It sends `hello` with the CSRF token of the session first, then one `subscribe` for each open subscription, each with a new `sub` ID. A frame of an unknown `sub`, an unknown frame type and malformed JSON change nothing. They also reset no backoff and rearm no watchdog.
- AC2: After a close other than 4001 and 4003, the client reconnects with exponential backoff and jitter, from 1 to 30 seconds. The first valid frame of a connection resets the backoff. A `visibilitychange` to visible or an `online` event ends a wait at once. 60 seconds without a valid frame closes the socket and starts a reconnect. A 4003 reconnects only at the next `visibilitychange` to visible or `online`. A close before the first valid frame asks the app to check the session with `GET /api/v1/me` without the marker. The next retry starts only after the answer. A wake event during the check opens no socket. `pagehide` closes the socket and stops the client.
- AC3: After every `subscribed` of the board subscription, also after a reconnect, the board queues one background full load. After a long outage with many changes, the board then matches the saved state, and no change is applied from a replay. When the server restarts with open connections, the client reconnects and its board matches the saved state (AT-132). After a reconnect, a board that the user can no longer read shows the denial and no card of that project (AT-90).
- AC4: The board shows "Live" while the client is open and the board subscription is confirmed. Otherwise it shows "Reconnecting." with "Last update at HH:MM:SS." after a first update. The indicator is not a live region.
- AC5: Each `column.changed` adds its column to a 300 ms window. When the window ends, the board adds one reload unit for each column to the `useBoard()` queue. A column with a queued unit that has not started gets no second unit. A reload asks for the range that the column had before a `task.left_board` removal. The unit uses the filters, the sort and the Done scope that are current when it starts. A filter change drops a queued unit. A queued Load more after a live reload uses the fresh cursor. On the narrow view, the column selector counts follow the reload (KX-09).
- AC6: While a drag runs, no live reload starts and no card moves. After the drop, the held reloads run after the drop write. `task.left_board` waits in the same way. When the drag also deferred a full load, that load decides the held departures.
- AC7: A batch can end with a card that left a reloaded column and is on no column. The status line then shows the departure notice. The notice says "no longer match the filters" on a filtered board and "left this board" otherwise. It names no task. A card that moved to another column gives no notice, also when its two frames fall in two windows. A card that a reload pushed after the loaded range gives no notice. A card that left a paginated filtered column gives the notice. The client checks each card through the paginated API first. `task.left_board` removes the card and reloads its column. Every `task.left_board` card counts, outside the bound of the check.
- AC8: `subscription.closed` and `view.refetch` purge the board at once. Queued, held and debounced reloads are dropped, and reads in flight are aborted. The columns, the cards and the saved-move link go. The create form with its project notes closes, and the loaded filter options go. A queued write does not start, and a write that answers after the purge reports nothing. A drag in progress ends with the lost-drag notice. Then a background full load runs. After a membership removal, the board shows the denial and no card of the project (AT-107, Increment 2 part). After `subscription.closed`, the board subscribes again after its next ok load. After `error`, it does not subscribe again on the same connection. A board read that the REST API denies (403 or 404) also closes the create form and drops the filter options. The denial message stays. A live column reload that the API denies (403 or 404) runs the same board purge. Round 9: every column read of the current board does the same. This covers a column page of the departure check, a Load more page and the column reload after a reorder. A denial also ends the queued units and clears their pending live work, so a later frame on the same connection reloads its column.
- AC9: On a 4001 close, the client drops every queued refetch and stops. The app takes the session-end path of packet 051: the screens close, the session token clears and the browser state goes. Then it reads `GET /api/v1/me` without the marker. No session shows the sign-in link. Another user runs the account-change purge. The same user gets fresh screens. No request of an old screen goes out after the 4001. Every other close drops the queued and held reloads of the old connection and waits for the reconnect refetch.
- AC10: The live notices use the polite status line. A live reload, a purge and a reconnect do not move the focus. A focused control that stays on the page keeps the focus, also while the reload is in flight. During background work, no board control becomes disabled. The controls get `aria-disabled` and ignore the action. A reorder button for a position that the card cannot take also uses `aria-disabled`. A live purge moves no focus.
- AC11: An API test shows that a reorder sends `column.changed {change: order}` for the column to a second project-board subscriber, with no other key. A web test shows that this frame reloads that column, in the new order, without the marker (AT-96, live reorder part).
- AC12: Every request that a live frame or a reconnect causes carries no `X-PM-Interaction` header (AT-66, client part).
- AC13: The AT-108 cases two tabs, account switch and session expiry check every frame of every tab with the strict check. The tabs clear without a focus. In the account switch, the tab of A sends no read of the old page after the switch. Both account switch cases record their tabs. A tab evicted with 4003 clears with no focus after a sign-out in another tab. The screen 401 case runs with a silent live connection and keeps the focus check. Packet 034 AC1, AC4, AC5 and AC7 are then complete. `make e2e-dev` passes every test.
- AC14: The Playwright case `live-board.spec.ts` shows a move and a reorder of user A on the board of user B without a reload. The board of B shows "Live".
- AC15: No file in `api/src/`, no migration and no dependency changes. `CHANGELOG.md`, `log/changelog-2026-12-13.md`, the test plan and the PR draft describe the packet.
- AC16: A tab can learn of a session end itself, through a 401, a 4001 or a sign-out. That tab posts the fixed signal `session-end` on the `BroadcastChannel` `pm-session`. The signal holds no user data. Every other signed-in tab, also one that waits after a 4003, takes the session-end path and reads `/me`. A receiving tab does not post again. A malformed message only starts the same path. A signed-out tab ignores the signal. Without `BroadcastChannel`, the app works as before. Round 7 (DEC-48): a board read or a column reload can get `401 session_changed`. It takes the same path. The `/me` answer of B then runs the account-change purge with no data of A left.
- AC17: Every queued or deferred board unit carries its access generation and, for live work, its connection generation. Each change ends the units that it makes stale. The changes are a socket close, a purge, a board denial (403 or 404), a 4001, a 401 and a sign-out. A stale unit sends nothing, and its continuation reports nothing. A `401` answer of a stale unit still goes to the app shell (round 8). The departure lookups check the connection generation before each request and before the notice (round 9). A socket close ends only the live units. With no current session, the board sends nothing. A running live unit checks its token before each request and after each answer. A queued column unit also records the filter generation.

## Security considerations
- Auth/authz impact:
  - The server stays the authority. The client reads every card through the REST routes, which apply POL-01. A frame never places a card (DEC-29.1).
  - The connection uses the session cookie and the CSRF token in `hello`, as packet 027 requires. The token never goes in the address.
  - A 4001 or a refused handshake leads to a `/me` check. A session end hides the content before the next paint and purges as the existing `/me` path does (DEC-29.5, AC-29 rule 7).
- Input handling or injection risk: the client parses each frame as JSON. It acts only on known types, known `sub` IDs and the four workflow states. Other values change nothing. No frame text reaches the page.
- Secrets or credential handling: the CSRF token travels only in the first message. No token is logged or stored.
- Data exposure or privacy impact:
  - The purge drops queued and held reloads and removes the board data at once on `subscription.closed` and `view.refetch` (AC-29 rules 2-4).
  - The departure notice names no task.
  - Every tab clears at a session end, with no focus (AT-108).
- File system access impact: none.
- Network or external service impact: one long-lived WebSocket for each signed-in tab, through the existing Nginx route. Reconnects use backoff from 1 to 30 seconds. A 4003 does not reconnect at once, so tabs of one session do not push each other out in a loop.
- Dependency or supply-chain impact: none. The browser `WebSocket` only.
- Security notes for reviewers/testers: examine `onClose()` in `web/src/live.ts`, `liveSessionEnded` in `web/src/App.tsx` and `purge()` in `web/src/useBoard.ts`.

## Edge cases
- Two `column.changed` frames of one move in one window: one unit for each column, and no departure notice for the moved card.
- A frame while a column unit waits in the queue: no second unit.
- A frame while the column unit runs: a new unit after it.
- A filter change while a live unit waits: the unit drops, and the load of the new filter runs.
- A 4001 while a debounce timer runs: the timer stops, and no reload goes out.
- A `subscription.closed` during a drag: the drag ends with the lost-drag notice, and the board loads again.
- A refused handshake with a valid session (for example a full process): `/me` answers 200, and the client reconnects with backoff.
- A sign-out in the same tab: the app closes the client. A 4001 that arrives later changes nothing.
- A sign-in of the same user in another tab: the 4001 leads to `/me`, which gives the same user with a new CSRF token. The content shows again, and a new client connects.

## Test guidance
- AC1, AC2 -> `web/src/live.test.ts`, `web/src/AppLive.test.tsx` ("after a close before the first valid frame, no socket opens until /me answers")
- AC3 -> `web/src/BoardLive.test.tsx` ("a reconnect ...", "a long outage ...", "a server restart ...", "a reconnect to a lost board ..."), `api/tests/test_live_restart.py`
- AC4, AC5, AC6, AC7, AC8, AC10, AC12 -> `web/src/BoardLive.test.tsx`
- AC8 (round 9) -> `web/src/BoardLive.test.tsx` (the departure check denial cases), `web/src/BoardOrder.test.tsx` ("a column read answered with %s %i applies the board denial")
- AC9 -> `web/src/live.test.ts`, `web/src/AppLive.test.tsx`
- AC16 -> `web/src/AppLive.test.tsx` (the fake channel cases, "a %s with 401 session_changed purges the board ..."), `e2e/tests/at108-evicted-tab.spec.ts`, `e2e/tests/at108-account-switch.spec.ts`
- AC17 -> `web/src/AppLive.test.tsx` (the stale board units matrix, the round 8 cases), `web/src/BoardLive.test.tsx` (the round 8 denial cases)
- AC11 -> `api/tests/test_live_at96.py`, `web/src/BoardLive.test.tsx` ("a reorder frame reloads the column ...")
- AC13 -> `e2e/tests/at108-*.spec.ts` in `make e2e-dev`, `tests/test_e2e_at108.py`
- AC14 -> `e2e/tests/live-board.spec.ts` in `make e2e-dev`
- AC15 -> `git diff --stat origin/main`, review of the documents

Test plan: `docs/test-plans/029-live-board.md`

## Follow-ups
- Packet 030: subscribe to `task:{id}` through `useLiveClient()` and the same `subscribe()` interface. A 4001 already hides the task page. The task page reload on reconnect can follow the board pattern (a load after `subscribed`).
- Packet 032: subscribe to `user:{id}`. The client state (`open` or not) is the "live connection is not open" input of the polling rule. A `visibilitychange` already ends a reconnect wait.
- Packet 033: measure AT-62 and AT-96 (AT-130). Run the manual screen-reader sessions with live changes during a drag. Examine the focus when a live reload removes the focused card.
- ARCHITECTURE.md 6.6, proposed wording: "A 4001 close unmounts the screens, drops queued refetches and reads `/me`. A 4003 close reconnects at the next visibility change. The client closes its socket at `pagehide`. Tabs share a content-free session-end signal over `BroadcastChannel`."
- ARCHITECTURE.md 6.8, the client reconnect row. Proposed wording: "Retry k waits a random time between half and all of min(30 s, 2^k s), at least 1 second."
- The packet 034 test plan and AC text: record that packet 029 completes AC1, AC4, AC5 and AC7.
- Round 2, finding 10 (not required by David): a Playwright case that restarts the hub of a real browser session. The API test and the web test of AC3 cover the parts today.
- Round 2, new edge cases of the same kinds, not fixed:
  - Round 3 fixed the fresh-tab sign-in, the positional reorder buttons and the move split over two windows.
- Round 3, new edge cases of the same kinds, not fixed:
  - The sibling mounts after each fresh document: closed by DEC-48 (round 7).
  - A departure check that reaches the limit of 10 candidates or 5 pages gives no notice.
  - The missing request gate of the task page and My tasks: closed by DEC-48 (round 7).
  - A `/me` read that fails after a 4001 leaves the tab on "Loading." until the next focus or visibility change.
- Codex round 8, finding 1 (David): a plain `401` shows the sign-in link without a `/me` read. This is the behaviour of packet 051. No change in this packet.

## Risks and open items
- Round 4, Follow-ups that David moved out of the packet (PM-113 A):
  - Finding 2 of round 4: closed by DEC-48 (round 7). The server refuses each read of the old session with `401 session_changed`, also for the same user.
  - Finding 5 of round 4: the board reload after a drop between columns can hide a departure notice that the drag held.
- Round 5, non-blocking findings that David moved to Follow-ups (PM-114 A):
  - Finding 3: a filter options read has no abort signal, and its automatic load counts as user work, which disables the board controls.
  - Finding 4: after Cancel gives the focus to Create task, a live purge removes that button and moves the focus to the board heading.
  - Finding 5: two successive one-card departures give the same text, so the second gives no new announcement.
  - Finding 6: the 60-second watchdog starts at `open`. A stalled handshake can stay in "connecting" past the deadline.
  - Finding 7: the API restart test accepts any close but 4001. It can assert the 1012 of Uvicorn, and read the saved board with the cookie of the reconnected session.
  - Finding 8: the evicted-tab E2E cases read "Reconnecting", not the 4003 itself. They can assert the 4003 and that the board stays disconnected.
  - Finding 9: the account-switch frame checks leave out the board text filter of A.
- Round 6, open items (David, PM-115 A):
  - The session token check in each `/me` check of the doubt: closed by DEC-48 (round 7). The server compares the token of every read.
  - The extra `/me` read of each screen answer of an evicted tab: closed by DEC-48 (round 7). Round 7 removes the doubt.
- Round 5, new edge cases of the same kind:
  - The extra `/me` read of a board read during a reconnect: closed by DEC-48 (round 7).
  - A failed `/me` read during a doubt that fails the held answer closed: closed by DEC-48 (round 7).
  - A same-user sign-in during a doubt: closed by DEC-48 (round 7).
- Earlier findings that stay partly open:
  - Round 2, finding 10: no Playwright case restarts the hub with a real browser session.
  - Round 3, finding 6, second part: the departure check does not continue in later batches beyond the bound. PM-113 A accepts this.
  - The sibling mounts after each fresh document: closed by DEC-48 (round 7). Round 7 removes the fresh-document signal.
  - The missing request gate of the task page and My tasks: closed by DEC-48 (round 7). Their reads carry the session token of packet 051.
  - A `/me` read that fails after a 4001 leaves the tab on "Loading." until the next focus or visibility change.
- Round 8, Follow-up (David):
  - Codex round 8, finding 1: a plain `401`, not `session_changed`, shows the sign-in link without a `/me` read. This is the behaviour of packet 051. It misses only a sign-in in another tab at the same moment, and no data of another user shows.

## Decision log
- 2026-12-14, round 7 (David, PM-117 A): the session design relies on DEC-48. A 401, a 4001 and a session signal take the session-end path of packet 051, and `/me` decides. Reason: the server refuses every read of another session, so the client checks of rounds 2 to 6 add only cost and races.
- 2026-12-14, round 7: the content-free session-end signal stays, without the fresh-document signal. Reason: it speeds up the purge of a tab without a live connection. The fresh-document signal made every sibling tab mount again at each new tab.
- 2026-12-14, round 6 (David, PM-115 A): only a valid live frame ends a session doubt. Reason: while the tab has no live connection, the cookie can change again after any `/me` check.
- 2026-12-14, round 6: a screen 401 skips the doubt check. Reason: a 401 already proves the end of the session, and a failed `/me` check must not hide it.
- 2026-12-14, round 5 (David, PM-114 A): the session doubt check lives in `requestJson`, the one function of every screen request. Reason: a check at each call site misses a read. The generalising test found the create form reads, which bypass the board queue.
- 2026-12-14, round 5: only a live column reload turns a 403 or 404 into the board purge. Reason: the reload after a user reorder keeps its alert of packet 017. Its user can still act on the alert.
- 2026-12-14, round 4 (David, PM-113 A): the departure check is bounded. For each reload, the client checks at most 10 cards, with at most 5 pages of 200 cards for each card. Beyond the bound, the client can skip the filter-leave notice of an inferred departure. Reason: RT-02 asks for the notice, and an unbounded check costs a read for each card. Every explicit `task.left_board` still gets its notice.
- 2026-12-13: one connection for each signed-in tab, for the whole session, not only while a board is open. Reason: the 4001 close is the signal that clears a background tab at once (AT-108).
- 2026-12-13: a 4001 reuses the `/me` path of packet 034. Reason: the `/me` path already holds the purge and the account switch rules. A second purge path can drift from it.
- Superseded in round 2: "a 4001 hides the content". Now a 4001 unmounts the screens (finding 1). Reason: a hidden screen keeps its request queue and its state.
- 2026-12-13, round 2 (David, PM-108 A): a content-free session-end signal over `BroadcastChannel`. Reason: a tab without a working socket, also after a 4003, must learn of a session end.
- 2026-12-13, round 2: a 403 from `/me` is a confirmed session end. Reason: PM-108 A names it. A tab that keeps its session on a 403 and posts the signal starts its siblings again at each read. The siblings then post again.
- 2026-12-13, round 2 (finding 7): background work sets `aria-disabled`, not `disabled`. Reason: a disabled control loses the focus. User actions keep `disabled`, as before.
- Superseded in round 3: "no departure notice for a card of an incomplete column." Now the API checks each card (finding 7). Reason: a real filter departure from a paginated column needs a notice.
- 2026-12-14, round 3: one request gate for every confirmed session end, and one token for every queued unit. Reason: findings 1, 2, 3 and 5 have one root cause, stale work that survives a change.
- 2026-12-14, round 3 (David, PM-109 A): a fresh document posts `session-changed`. Reason: a sign-in of B in a fresh tab ends the session of A. A tab of A without a socket then learns of it at once.
- 2026-12-14, round 3: a signal receiver unmounts its screens, and it does not purge before `/me`. Reason: a signal is not a confirmation. The unmount alone stops every request of the old screens.
- 2026-12-13, round 2 (finding 3): the filter options load only for a readable board. Reason: a denied board must not read options again after a purge.
- 2026-12-13: the board loads again after every `subscribed`, also the first. Reason: the server sends events only after its subscribe snapshot. A load that started before `subscribed` can miss a change.
- 2026-12-13: all live reloads wait during any drag. Reason: simpler than a check of which reload affects the dragged card, and KX-09 forbids card moves under an ongoing drag.
- 2026-12-13: the debounce window starts at the first frame and does not restart. Reason: a steady stream of frames must not hold the reloads past about 1 second (RT-01).
- 2026-12-13: the departure notice names no task. Reason: the task can be one that the user can no longer read (AC-29 rule 3).
- 2026-12-13: a 4003 does not reconnect at once. Reason: with 11 tabs, each reconnect closes the oldest tab, which reconnects in turn.
- 2026-12-13: the screen 401 case keeps the focus check with a silent live mock. Reason: its purpose is the order of two 401 answers at a focus. That path still exists for a tab without live delivery.

## Review round 2
Codex reviewed `6c49699` and requested changes. David decided PM-108 A for the second part of finding 2. Findings 1 to 9 and 11 are fixed. Finding 10 is a Follow-up. The test plan, "Round 2", lists the tests, the generalising checks and the mutation runs.

## Review round 3
Codex reviewed `36eeaf3` and requested changes. David decided PM-109 A for finding 4. Findings 1 to 10 are fixed. The test plan, "Round 3", lists the tests, the generalising checks and the mutation runs.

## Review round 4
Codex reviewed `d8838dd` and requested changes. This is the final round (David, PM-113 A). Findings 1, 3, 4 and 7 and the first part of finding 6 are fixed. Findings 2 and 5 are Follow-ups. The bound of the departure check is a product decision.

## Review round 5
Codex reviewed `3df2f47`. This is the final round (David, PM-114 A). Blockers 1 and 2 are fixed. Findings 3 to 9 are Follow-ups under "Risks and open items".

## Review round 6
Codex reviewed `e4cf9ca`. This is the last round (David, PM-115 A). Blockers 1 and 2 are fixed. The other points are open items under "Risks and open items".

## Review round 7 (DEC-48, David, PM-117 A)
Packet 051 merged as `e90e3b4`. This round merges `main` and simplifies the session handling. It adds no feature. The section "Removed in round 7" lists the removed parts. The PR draft marks the cross-tab findings that DEC-48 closes.

## Review round 8 (Codex review of `d20eeb2`)
Codex reviewed the round 7 tip. David's decisions PM-117 A, PM-113 A and the Follow-ups of PM-113, PM-114 and PM-115 stay binding. No session-doubt part comes back.
- Finding 1: a stale running unit dropped its answer before the 401 check. Now `request()` reports a `401` to the app shell before it drops a stale answer. The generalising check found the same gap in `guarded()`, the queue of a Create. It now reports the `401` of a stale write too.
- Finding 2: the live `check` signal returned before its `/me` read finished, so the next retry did not wait. Now `read()` in `web/src/App.tsx` returns a promise, and `check` returns it. The promise ends after the answer applies or fails.
- Finding 3: a board denial did not end the queued units. Now a denial in `apply()` advances the access generation, as a purge does. A queued Create does not start, and the denial message stays.
- Finding 4: "Risks and open items" marks the entries that DEC-48 closes.
- The generalising check found no other site. `read()` in `useBoard.ts` and the filter options loader report a `401` before their own staleness checks. `useLiveBoard.ts` handles no answers. `check` is the one path of the live client that waits for a `/me` read.

## Review round 9 (Codex review of `8105d42`)
Codex reviewed the round 8 tip. This is the last automatic round. David's decisions PM-117 A, PM-113 A and the earlier Follow-ups stay binding.
- Codex item 1: a denial now also clears the pending live work of the ended units. The connection generation stays. A later frame on the same connection reloads its column again.
- Codex item 2: a column page of the departure check that answers 403 or 404 applies the board denial and stops the batch. A denied task read still means that the card left (PM-113 A).
- Codex item 3: the departure lookups check the connection generation before each request and before the notice. This also covers a deferred focus refresh after a drag, whose unit token has no connection generation.
- Codex item 4: two tests show the bounds of PM-113 A. The eleventh inferred candidate and the sixth page are not read.
- Wider check: the column reload after Load more and after a reorder, and a Load more page, now apply the board denial. Packet 017 showed a column message there. The board read, the live column reload and the move reload already applied the denial.
