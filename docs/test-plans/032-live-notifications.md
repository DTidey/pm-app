# Test Plan: live-notifications

Path: `docs/test-plans/032-live-notifications.md`

## What changed
- `web/src/live.ts` accepts the frame type `notifications.changed`.
- New hook `web/src/useNotificationFeed.ts`: the `user:{id}` subscription, the 300 ms window, the reload after `subscribed`, and the 60-second polling fallback with its visibility rules.
- `App.tsx` runs one feed for the session. `InboxLink.tsx`, `Inbox.tsx` and `useInbox.ts` reload on its signal.
- New test-only API file `api/tests/test_inbox_poll_activity.py`.
- New Playwright file `e2e/tests/live-notifications.spec.ts` and its project `live-notifications`.
- No server code, no migration and no dependency changes.

## Acceptance tests (06)
- AT-64 (C), assignment part: `web/src/NotificationLive.test.tsx` and `e2e/tests/live-notifications.spec.ts`. The comment part comes in Increment 3.
- AT-66 (C), the polling part: `api/tests/test_inbox_poll_activity.py` and the marker checks of `NotificationLive.test.tsx`.

## Catalogue cases (`docs/acceptance/increment-2-catalogue.md`)
Packet 032 owns 12 atomic cases. Each one maps to a test.

| Case | Test |
|---|---|
| AT-64.1 | `live-notifications.spec.ts`, case 1, step "A assigns B" (the inbox row). `NotificationLive.test.tsx` "notifications.changed reloads the count and the open inbox once after 300 ms" |
| AT-64.2 | The same Playwright step (the count in both tabs). The same Vitest case ("Inbox (2 unread)") |
| AT-64.3 | `live-notifications.spec.ts`, case 2, step "AT-64.3" (two count reads and two list reads in 120 seconds, no marker). `NotificationLive.test.tsx` "polling runs every 60 seconds while the connection is not open, without the marker" |
| AT-64.4 | `live-notifications.spec.ts`, case 2, step "AT-64.4" (an API read shows the new count on the server, the page does not show the row before the tick, and it shows the row after 60 seconds of the clock). `NotificationLive.test.tsx` "a new notification shows at the next poll while the connection is not open" |
| AT-64.5 | `live-notifications.spec.ts`, case 2, step "AT-64.5, AT-64.7" (a live frame passes and the row shows within 5 seconds). `NotificationLive.test.tsx` "polling stops when the connection is open again" |
| AT-64.6 | `live-notifications.spec.ts`, case 2, step "AT-64.6, AT-64.9" (exactly one list read after `subscribed`, and the row of an assignment made while blocked). `NotificationLive.test.tsx` "subscribed reloads once, also after a reconnect" |
| AT-64.9 | The same Playwright step (exactly one count read after `subscribed`). The same Vitest case |
| AT-64.7 | `live-notifications.spec.ts`, case 2, step "AT-64.5, AT-64.7" (each title once). `NotificationLive.test.tsx` "a reload whose pages overlap shows no row twice" |
| AT-64.13 | `NotificationLive.test.tsx` "a late notification below the cutoff shows after a live reload" and "a late row below the old bottom row shows after 50 newer rows". `Inbox.test.tsx` "a late commit below a full page shows once after the refresh and Load more" (packet 031). Server part: `api/tests/test_inbox_late_commit.py` (AT-64.11, AT-64.12) |
| AT-64.8 | Server: `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` (packet 028). Client: `NotificationLive.test.tsx` "the purge invalidation removes the purged row from the open inbox". The browser end-to-end case is an accepted gap (PM-126 A, refer to "Round 4") |
| AT-64.10 | Server: the same `test_purge_reaches_connected_inbox` (the other user gets no frame). Client: the same Vitest case. The client shows only what the reload returns |
| AT-66.4 | `api/tests/test_inbox_poll_activity.py::test_poll_does_not_change_the_idle_clock` and `test_repeated_polls_do_not_extend`. Control: `test_marker_control`. Client: the `noMarker()` checks of `NotificationLive.test.tsx` and the marker check of the Playwright case 2 |

## Acceptance criteria coverage
- AC1 (publish check, no server change): the existing tests
  - `api/tests/test_outbox_events.py` (the assignee add, AC3 of packet 026)
  - `api/tests/test_task_create_assignees_api.py` (a create with assignees)
  - `api/tests/test_inbox_api.py::test_mark_read_event` and `test_mark_all_read`
  - `api/tests/test_live_frames.py::test_notification_only_to_recipient` (AC-27 rule 13)
  - `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox`
  - `git diff --stat origin/main -- api/src` is empty.
- AC2 (one feed): `NotificationLive.test.tsx`
  - "a Contributor subscribes once to the own user topic"
  - "a Portfolio viewer subscribes to nothing and polls nothing"
  - "a denied inbox unsubscribes and polls nothing"
- AC3 (frame type): `live.test.ts` "a notifications.changed frame of an open sub reaches the frame handler". `NotificationLive.test.tsx` "a frame of the sub of an old connection reloads nothing"
- AC4 (live reload): `NotificationLive.test.tsx`
  - "notifications.changed reloads the count and the open inbox once after 300 ms". It checks 149 ms and 1 ms around the end of the window, with a second frame inside it
  - "a Mark read in another tab lowers the count and marks the row read"
  - "the purge invalidation removes the purged row from the open inbox"
- AC5 (subscribed and `view.refetch`): `NotificationLive.test.tsx`
  - "subscribed reloads once, also after a reconnect"
  - "view.refetch reloads at once and removes the rows that the reload does not return"
- AC6 (polling): `NotificationLive.test.tsx`
  - "polling runs every 60 seconds while the connection is not open, without the marker"
  - "a new notification shows at the next poll while the connection is not open"
  - "with the inbox closed, a poll reads the count only"
  - "no poll while the connection is open and the subscription is pending"
  - "a refused subscription on an open connection polls nothing and purges nothing"
  - "a resume with a pending /me polls nothing until /me answers"
  - "a failed /me read of a resume keeps the indicator hidden and polls nothing"
- AC7 (the 60-second rule, visibility and stop): `NotificationLive.test.tsx`
  - "a drop long after the last reload reloads at once, and a live connection never polls"
  - "the next poll counts from the last live reload"
  - "open and close flips of the connection keep the polls 60 seconds apart"
  - "a hidden page does not poll, and a late return reloads at once"
  - "a quick hide and show after a poll does not bring the next poll forward"
  - "polling stops when the connection is open again"
- AC8 (from the top, to the saved row after the loaded range, no duplicates):
  - `NotificationLive.test.tsx` "a late notification below the cutoff shows after a live reload"
  - `NotificationLive.test.tsx` "a late row below the old bottom row shows after 50 newer rows"
  - `NotificationLive.test.tsx` "refreshes of an unchanged long inbox keep the rows and the request count"
  - `NotificationLive.test.tsx` "Mark read on a long inbox keeps the range and the request count"
  - `inboxRange.test.ts` (5 cases of the range rules)
  - `NotificationLive.test.tsx` "a reload whose pages overlap shows no row twice"
  - `Inbox.test.tsx`: the packet 031 refresh tests, unchanged from main
- AC9 (idle clock): `api/tests/test_inbox_poll_activity.py`. The `noMarker()` checks of `NotificationLive.test.tsx`
- AC10 (session rules): `NotificationLive.test.tsx`
  - "subscription.closed clears the count and the rows and reads /me"
  - "the not_found error clears the count and the rows and reads /me"
  - "a 401 unauthenticated of a poll ends the session and stops the feed" (one `/me` read, the sign-in link)
  - "a 401 session_changed of a poll ends the session and stops the feed" (a second `/me` read)
  - "a 4001 close ends the session and stops the feed" (a second `/me` read)
- AC11 (Playwright): `e2e/tests/live-notifications.spec.ts` in `make e2e-dev`
- AC12 (scope): `git diff --stat origin/main`. Review of the documents

## Existing tests that change
- `web/src/live.test.ts`: the example of a frame type of a later packet is `comment.changed`, because `notifications.changed` is now known.
- Round 2 changed one packet 031 test in `web/src/Inbox.test.tsx`. Round 3 restores it, so `Inbox.test.tsx` is the same as on main. The first refresh after a load knows no boundary, so the late row there shows on Load more, as packet 031 expects.

## Edge cases
- From spec:
  - A frame during a poll reload: the newest inbox load wins (packet 031 tests in `Inbox.test.tsx`).
  - Connection flips: "open and close flips of the connection keep the polls 60 seconds apart".
  - A Portfolio viewer: "a Portfolio viewer subscribes to nothing and polls nothing".
- Additional adversarial cases:
  - An `error {code: limit}` on the user topic: the connection stays open, the feed does not poll, and nothing is purged. Test: "a refused subscription on an open connection polls nothing and purges nothing".
  - Attempts that open and close every second for 200 seconds keep the polls at least 60 seconds apart. Test: "open and close flips of the connection keep the polls 60 seconds apart".
  - A frame with the `sub` of an old connection reloads nothing. Test: "a frame of the sub of an old connection reloads nothing".
  - A reload whose second page repeats rows of the first page shows each row once. Test: "a reload whose pages overlap shows no row twice".
  - Five polls in a row do not keep an idle session alive. Test: `test_repeated_polls_do_not_extend`.
  - A `view.refetch` inside an open window drops the window, so the reload runs once, not twice. Test: "view.refetch reloads at once and removes the rows ...".

## Notes
- Flaky risks:
  - The Vitest timing cases fake the timers only after the setup, and they advance the clock inside `act()`. The counts are deltas from a settled baseline (`tally()`), not absolute numbers.
  - Round 2: the timing cases also fake `Date`, because the feed counts from its last reload. `mark()` sends `view.refetch` to set that reload at a known fake time. `flushIO()` lets fetch answers run without a move of the fake clock.
  - Round 2: a polling timer that started under real timers is invisible to the fake clock. So each timing case starts its timer on the fake clock, through a drop or `resumeOnFakeClock()`.
  - The Playwright case 2 pauses the page clock before it counts the polls. The interval started less than 60 seconds before the pause, so 120 seconds of the paused clock hold exactly two ticks.
  - The Playwright cases use no fixed wait (`tests/test_e2e_runner.py`). The paused clock runs no poll, so an absence check needs no wait.
  - The project names hold no task title. The AT-108 cases let a Portfolio viewer read project names, but a task title in a page of the viewer counts as a leak. The first run failed four AT-108 cases for this reason.
  - The e2e stack has a short idle limit. Case 2 has user actions at sign-in and at the inbox load. The real time of the case stays far below the limit.
- Determinism considerations:
  - The Vitest server data are mutable objects. A case changes them before the frame or the tick that reads them, so the order of the reads does not matter.
  - The Playwright cases write only after the server confirmed the user subscription, or while the socket is blocked.

## Round 2 (Codex review of `c75516f`)

### Mutation runs
Each run changed one rule in `useNotificationFeed.ts` or `useInbox.ts`, ran `NotificationLive.test.tsx` and `Inbox.test.tsx`, and restored the file from a saved copy.

| Change | Finding | Result |
|---|---|---|
| A restart waits a full 60 seconds, not the rest of the 60 seconds | 2 | 6 fail |
| A restart reloads at once, as round 1 did on a visible return | 2 | 13 fail |
| Polling ignores `indicatorShown` | 3 | 2 fail (the two resume cases) |
| Polling ignores the connection state | 1 | 8 fail |
| The connection never counts as open (the round 1 rule while a subscription is pending) | 1 | 10 fail, with the pending and the refused cases |
| The refresh stops at the old row count, as round 1 did | 4 | 3 fail |

### Generalising check
Every call of `reload` in `useNotificationFeed.ts`, with its rule and its test:

| Caller | When it runs | Test |
|---|---|---|
| The frame window | 300 ms after the first `notifications.changed` frame. Frames come only on an open connection | "notifications.changed reloads the count and the open inbox once after 300 ms" |
| `subscribed` | At once, also after a reconnect | "subscribed reloads once, also after a reconnect" |
| `view.refetch` | At once. It drops the open window | "view.refetch reloads at once and removes the rows ..." |
| The poll timer | Only while the three polling conditions hold, and only 60 seconds or more after the last reload | "polling runs every 60 seconds ...", "the next poll counts from the last live reload" |
| A return to a visible tab | The same timer starts again. At once only after 60 seconds or more | "a hidden page does not poll, and a late return reloads at once", "a quick hide and show after a poll ..." |
| A drop of the connection | The same timer starts again. At once only after 60 seconds or more | "a drop long after the last reload reloads at once ...", "open and close flips ..." |
| The end of a resume | The same timer starts again. At once only after 60 seconds or more | "a resume with a pending /me polls nothing until /me answers" |

- Every reload sets the kept time. So no path runs two reloads within 60 seconds without a frame, a `subscribed` or a `view.refetch`.
- The inbox opening, Mark read and Mark all read refresh the count through the packet 031 signal, not through the feed. They are user actions (NT-03).

## Round 3 (Codex review of `2c19549`)

### Mutation runs
Each run changed one rule in `web/src/inboxRange.ts`, ran `NotificationLive.test.tsx` and `Inbox.test.tsx`, and restored the file from a saved copy.

| Change | Finding | Result |
|---|---|---|
| The page cap also ends the reads when the old bottom row is present and last | 1 | 1 fails ("a late row below the old bottom row ...") |
| The refresh shows every row read, as round 2 did | 2 | 4 fail, also the two long-inbox cases and the packet 031 Load more case |
| No late rows next to the old bottom row | 1 | 1 fails |

### Generalising check: every path that sets the inbox rows
The counts are list requests for an unchanged inbox with n shown rows. Pages hold 50 rows.

| Path | List requests | Changes the user range | Test |
|---|---|---|---|
| First load | 1 | Sets it to the first page | `Inbox.test.tsx` "lists the notifications with a direct task link" |
| Filter change | 1 | Sets it to the first page of the filter | `Inbox.test.tsx` "the Unread filter and the empty states" |
| Load more | 1 | Extends it to the end of the answer | "refreshes of an unchanged long inbox ..." (Load more at the end), "a late row below the old bottom row ..." |
| Refresh after a frame | ceil((n + 1) / 50) | No | "refreshes of an unchanged long inbox keep the rows and the request count" |
| Refresh after `subscribed` | ceil((n + 1) / 50) | No | `longInbox()` setup (2 requests for 50 rows), "subscribed reloads once, also after a reconnect" |
| Refresh after `view.refetch` | ceil((n + 1) / 50) | No | "view.refetch reloads at once ..." |
| Poll | ceil((n + 1) / 50) | No | "polling runs every 60 seconds ..." |
| Mark read | 0 for the write, then one refresh | No | "Mark read on a long inbox keeps the range and the request count" |
| Mark all read | 0 for the write, then one refresh | No | `Inbox.test.tsx` "the reload reads pages until it holds the shown count" |

- A refresh adds rows to the range only for late rows, or when the old range held the whole list.
- A refresh after the old bottom row is gone reads until it holds one page more than the old row count. It ends the range at the end of a read page, once.

### Purge invalidation in the browser (AT-64.8, AT-64.10)
- Spec 031 asks packet 032 for a browser end-to-end check of the purge. It is a gap of this packet.
- The Playwright runner is a separate container. It has no PostgreSQL client, and the e2e package has no `pg` dependency. It cannot run the `notifications-purge` operator command, which needs Docker on the host. The API runs the purge at start-up and every hour only.
- To age a row and start the purge during a test, the harness needs one of three things. These are a new runner-to-host channel, a test-only route or a new dependency. The brief allows none of these.
- Evidence now: the server test `test_purge_reaches_connected_inbox` (packet 028) and the Vitest case "the purge invalidation removes the purged row from the open inbox".

### Timing tests
- `NotificationLive.test.tsx` and `live-notifications.spec.ts` use their own `MINUTE = 60_000`.
- The Playwright case checks no count read at 59,999 ms after the last poll and one at 60,000 ms. A `fetch` wrapper, set in the page by the test, counts the count reads.
- The Playwright clock fires a timer inside `runFor`, but React renders and sends the request after `runFor` returns. So the case steps the paused clock and lets the page tasks run between steps through `MessageChannel`, which the clock does not fake.
- The case finds the next poll in 1-second steps, then the one after it in 1-millisecond steps. From that exact poll time it runs the clock 59,999 ms and then 1 ms.
- The first round 3 runs (`8a35eef09230`, `7936d0174851`) failed this step. They used the request time as the poll time, which is the end of `runFor`.

## Round 4 (Codex review of `bb05248`, PM-125 B and PM-126 A)

### What changed
- `web/src/inboxRange.ts` has one rule. The load reads the next page in the background and saves its first row. A refresh reads to that row with no page cap and shows every row above it.
- `useInbox.ts` keeps only the saved row (`next`). The round 3 anchor and boundary are gone.
- The poll timer checks again that the connection is not open and the tab is visible before it sends.

### New and changed tests
- `inboxRange.test.ts`, rewritten for the one rule (6 cases):
  - "a late row shows after more than one page of new rows" (finding 1)
  - "a late row before the first refresh shows and is never the saved row" (finding 2)
  - the unchanged inbox, a gone saved row and an unknown saved row.
- `NotificationLive.test.tsx`:
  - "a late row below the old bottom row shows after 60 newer rows" (finding 1, in the App)
  - "a late row before the first refresh shows, and so does the next one" (finding 2, in the App)
  - "a poll that comes due in a hidden tab sends nothing" (finding 5)
  - the long-inbox cases count the background read of the load: 2 list requests at the load, 2 for each unchanged refresh.
- `Inbox.test.tsx` (packet 031) changes where the round 4 rule changes the result:
  - The load also reads the cursor URL once in the background. "Load more appends the next page", "Load more sends nothing after the session token changed", "a 404 on the last shown row ..." and "an empty page with a next cursor ..." count or stub that read.
  - "the reload reads pages until it holds the shown count": the loaded range ended the list, so the refresh reads to the end and shows every row.
  - "a late commit below a full page shows once after the refresh and Load more": the late row shows after the refresh (51 of 52), and Load more shows the older row.

### Mutation runs
| Change | Finding | Result |
|---|---|---|
| The poll timer sends without the check at fire time | 5 | 1 fails ("a poll that comes due in a hidden tab sends nothing") |
| The load saves no row after the range | 2 | 1 fails ("a late row before the first refresh ...") |

### Request count of a poll (finding 7)
- A poll sends one count request.
- With the inbox open, it also sends the list requests of one refresh: ceil((n + k + 1) / 50).
- Here n is the loaded row count, and k is the count of new rows above the saved row.

### Purge in the browser (PM-126 A)
- The browser end-to-end check of the 90-day purge is an accepted gap (AT-64.8, AT-64.10, DEC-47.15).
- The evidence is the packet 028 server test `test_purge_reaches_connected_inbox` and the Vitest case "the purge invalidation removes the purged row from the open inbox", with an injected frame.
- A later test-harness packet adds the browser case.

## Round 5 (Codex review of `8f56b5d`, PM-127 A)

### New tests
- `NotificationLive.test.tsx` "a poll skipped by the fire-time check runs once the socket is down again" (finding 1). The socket opens at the poll time and closes before React updates. The next poll runs 1 second later.
- `NotificationLive.test.tsx` "a poll sends nothing when the socket opens before its requests start" (finding 2). The poll fires, and the socket opens before the count and the inbox start their requests. No count read and no list read go out.
- Both cases open and close the fake socket inside the `act()` that moves the fake clock. React applies the state change only when the `act()` ends.

### Mutation runs
| Change | Finding | Result |
|---|---|---|
| A skipped poll sets no new timer, as in round 4 | 1 | 1 fails ("a poll skipped by the fire-time check ...") |
| The count and the inbox ignore the guard of a poll | 2 | 1 fails ("a poll sends nothing when the socket opens ...") |

### Request count (finding 4)
- When the saved row no longer exists, a refresh reads to the end of the inbox: ceil(N / 50) list requests for N rows.

