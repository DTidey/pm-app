# Build live notifications and the polling fallback

**Spec file:** `docs/specs/032-live-notifications.md`  
**Spec slug:** live-notifications  
**Status:** Draft  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-15

## Problem statement
- DEC-45 approves the live updates design of spec 025. Packets 026 to 031 built the outbox, the hub, `/api/v1/live`, the subscriptions, the live board, the live task page and the inbox.
- The inbox and the unread count have no live part. The count reloads only on page load, on opening the inbox and after a Mark read. A new assignment shows only after one of these.
- RT-04 (C) needs live notifications and a live unread count. When the live connection is down, the client polls at most every 60 seconds. NT-03 (C) pauses this polling in a hidden page. RT-05 (C) keeps polls off the idle clock.
- Packet 032 is the seventh build packet (spec 025, "Build plan", 032).
- Goal: the `user:{id}` subscription and the live reload of the count and the open inbox. Also the 60-second polling fallback and the single reload when the connection returns.
- Affected area:
  - `web/src/live.ts`, a new hook `web/src/useNotificationFeed.ts`, `App.tsx`, `InboxLink.tsx`, `Inbox.tsx` and `useInbox.ts`
  - one pytest file that proves the idle-clock rule for the two poll requests
  - one Playwright file with two cases.
- Expected outcome:
  - A new assignment shows in the open inbox and in the unread count of the recipient without a manual refresh.
  - When the live connection is down, the count and an open inbox reload every 60 seconds, but not in a hidden tab.
  - When the connection returns, polling stops. The count and the open inbox reload once. No row shows twice.

## Build plan section 032 (spec 025, quoted)
> - Scope:
>   - the `user:{id}` subscription
>   - `notifications.changed` from the assignment write and from Mark read
>   - the 60-second polling fallback with the visibility rules, for the count and the open inbox page
>   - the single reload when the connection returns.
> - Migration: none.
> - AT: AT-64 (assignment part, with an open inbox during the fallback. Comment notifications come in Increment 3).
> - Depends on: 029 and 031.

Mapping of each line to an acceptance criterion:

| Line of section 032 | AC |
|---|---|
| The `user:{id}` subscription | AC2, AC3 |
| `notifications.changed` from the assignment write and from Mark read | AC1 (server, on main), AC4 (client) |
| The 60-second polling fallback, for the count and the open inbox page | AC6 |
| The visibility rules | AC7 |
| The single reload when the connection returns | AC5, AC8 |
| Migration: none | AC12 |
| AT-64 (assignment part, with an open inbox during the fallback) | AC4 to AC8, AC11 |
| Depends on 029 and 031 | AC2 (the live client of packet 029), AC4 (the inbox refresh of packet 031) |

Other rules that the brief of this packet names:

| Rule | AC |
|---|---|
| Spec 025 section f: Mark read and Mark all read also publish `notifications.changed` | AC1, AC4 |
| AC-27 rule 13: the event goes only to the recipient, and the client refetches the inbox and the count | AC1, AC4 |
| DEC-45 build-plan condition 1 (AT-64.13): the reload starts from the top and shows no row twice | AC8 |
| DEC-45 build-plan condition 2 and DEC-47.15 (AT-64.8, AT-64.10): the client part of the purge invalidation | AC4 |
| RT-05 and AT-66.4: a poll does not change the idle clock | AC9 |
| AC-29 and DEC-48: a `401`, a 4001 close and `subscription.closed` | AC10 |
| Gate: the brief asks for two browser sessions and a blocked socket case | AC11 |

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| RT-04 | C | 01-work-management.md | Live notifications and a live unread count. The 60-second polling fallback while the live connection is down |
| RT-05 | C | 01-work-management.md | Live reloads, reconnect reloads and polls carry no `X-PM-Interaction` marker, so they never refresh the idle clock |
| RT-07 | C | 01-work-management.md | After a reconnect, the count and the open inbox read their data again. No replay |
| NT-01 | C | 01-work-management.md | An assignment notification shows without a manual refresh |
| NT-03 | C | 01-work-management.md | The fallback runs while the inbox indicator is visible and pauses while the page is hidden. Opening the inbox still refreshes the count |
| AC-21 | C | 03-access-control.md | Only Contributors and administrators subscribe to their own `user:{id}` topic |
| AC-27 rule 13 | C | 03-access-control.md, section 2.5 | The client side: a notification event makes the client refetch the inbox and the unread count |
| AC-29 | C | 03-access-control.md, section 2.9 | `subscription.closed` on the user topic clears the count and the inbox rows. A `401` and a 4001 close take the existing session-end path |
| DEC-29.1 | C | 07-decision-register.md | Invalidation only. The client reads the count and the inbox again through the REST routes |
| DEC-31.4 (300 ms) | C | ARCHITECTURE.md 6.6, 6.8 | The refetch debounce for the view |
| DEC-45.7 | C | 07-decision-register.md, section 5.24 | The polling interval is 60 seconds |
| DEC-45.11 | C | 07-decision-register.md, section 5.24 | A poll sends no marker |
| DEC-45 build-plan conditions 1 and 2 | C | 07-decision-register.md, section 5.24 | The reload from the top. The client part of the purge invalidation |
| DEC-47.15 | C | 07-decision-register.md | Packet 032 does the connected-client test of condition 2 (browser part) |
| DEC-48 | C | 07-decision-register.md, section 5.27 | Every read carries the session token. A `401` takes the session-end path of packet 051. No new session logic |

AT mapping:
- AT-64 (C), assignment part: live delivery to the list and the count, and polling while blocked. Also a new notification within one interval, the reconnect reload and no duplicate row. Comment notifications come in Increment 3.
- AT-66 (C), the polling part (catalogue AT-66.4). Packets 027 and 029 own the other parts.

## Scope
In scope:
- `web/src/live.ts`: the client accepts the frame type `notifications.changed`.
- `web/src/useNotificationFeed.ts` (new): the `user:{id}` subscription, the 300 ms debounce, the reload after `subscribed`, the polling fallback and its visibility rules.
- `web/src/App.tsx`: one feed for each signed-in session. It passes the reload signal to the indicator and the inbox.
- `web/src/InboxLink.tsx`, `Inbox.tsx` and `useInbox.ts`: reload on the signal.
- `api/tests/test_inbox_poll_activity.py` (new, test only): the two poll requests leave `last_user_activity_at` unchanged.
- Vitest tests with a fake socket and fake timers.
- `e2e/tests/live-notifications.spec.ts` (new) and its project in `e2e/playwright.config.ts`.
- `CHANGELOG.md`, `log/changelog-2026-12-15.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Packet 033: the measurements and the manual sessions.
- Comment notifications and the team board (Increment 3).
- A change to the server code. Every publish that spec 025 requires is on main (section "The publish check").
- A change of the live protocol in `api/src/pm/live/`.
- New session logic or new cross-tab logic. DEC-48 and packets 029 and 051 cover them.
- A polling fallback for the board or the task page. Spec 025, "Risks and open items", says that no rule needs it.
- A new dependency. A migration.
- `docs/requirements/`, `docs/ARCHITECTURE.md`, the ADRs, other specs and `.github/`. Refer to "Follow-ups".

## Assumptions
- The server is as packets 026 to 031 built it. The topic `user:{id}` accepts only the own ID of a Contributor or an administrator. The frame is `{type: "notifications.changed", sub}`.
- The hub closes a `user:{id}` subscription with `subscription.closed {reason: access}` when the inbox check fails after an access change. An example is a role change to Portfolio viewer. It sends `view.refetch` when a notification of the user changes readability.
- The idle clock is a server rule only. The web client has no idle timer. The server refreshes `last_user_activity_at` only for a successful request with `X-PM-Interaction: user` to an `interactive` route (SES-01 items 3 and 4, packet 007).

## Proposed behavior / API
### The publish check (server, no change)
Each write of spec 025 that changes an inbox publishes `notifications.changed` through the event collector of `run_protected_write()`. The outbox row commits in the transaction of the write.

| Write | Function | Payload | Existing test |
|---|---|---|---|
| Assignee add | `_insert()` in `api/src/pm/modules/tasks/assignees.py` | `user_id` (the recipient), `task_id` | `api/tests/test_outbox_events.py` (AC3 of packet 026). `api/tests/test_live_frames.py::test_notification_only_to_recipient` |
| Task create with assignees | `create_task()` in `api/src/pm/modules/tasks/service.py` | `user_id`, `task_id` for each notified person | `api/tests/test_task_create_assignees_api.py` |
| Mark read | `_mark()` in `api/src/pm/modules/notifications/marks.py` | `user_id` (the actor) | `api/tests/test_inbox_api.py::test_mark_read_event` |
| Mark all read | the same `_mark()` | `user_id` (the actor) | `api/tests/test_inbox_api.py::test_mark_all_read` |
| The 90-day purge | `api/src/pm/modules/notifications/purge.py` | `user_id` | `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` |

- A self-assignment records no notification and publishes no `notifications.changed` (NT-01).
- A Mark read that changes nothing publishes nothing.
- No write is missing. This packet therefore changes no server code.

### The live frame (`web/src/live.ts`)
- The client accepts `notifications.changed {sub}` for an open subscription. It goes to the `frame` handler of the subscription. A frame of an unknown or old `sub` changes nothing, as for the other frame types.

### The notification feed (`web/src/useNotificationFeed.ts`)
`useNotificationFeed(client, userId, onAccessLost)` returns a number, the reload signal. Each reload adds 1 to it. The App calls it once.
- `userId` is the ID of the signed-in user when the user bar shows the inbox indicator. That is, the role is Contributor or administrator and the inbox is not denied (packet 031, round 4). Otherwise `userId` is null, and the feed subscribes to nothing and polls nothing.
- Subscription: while a client and a `userId` exist, the feed subscribes to `user:{userId}` through the client of `useLiveClient()`. A new session gives a new client, so the feed subscribes once for each signed-in session. The unmount sends `unsubscribe`.
- `notifications.changed`: the frame opens a 300 ms window (DEC-31.4). The window starts at the first frame and does not restart. When it ends, one reload runs.
- `subscribed`: one reload runs at once. This also covers the reconnect. The server sends events only after its subscribe snapshot, so nothing is missed (RT-07).
- `view.refetch`: the window closes, and one reload runs at once. The inbox reload replaces the rows, so a row that the reload does not return goes (AC-29 rule 2).
- `subscription.closed {reason: access}` and `error {code: not_found}`: the window closes, and the feed calls `onAccessLost`. The App runs its existing inbox denial (packet 031, round 4): the count and the rows go at once, and the App reads `/me` again. When `/me` answers with the inbox role, the denial ends and the feed subscribes again.
- Another `error` code, for example `limit`: no purge. The subscription is not confirmed, so the polling fallback runs.
- A close of the connection (the `reset` handler): the window closes. A 4001 close takes the session-end path of the App.

The polling fallback:
- The feed is live when the client state is `open` and the server confirmed the `user:{userId}` subscription. Packet 029 names the client state as the input of the polling rule. This packet adds the confirmation, so that an `error {code: limit}` also starts polling.
- The feed polls when all three hold (NT-03, spec 025 section f):
  - the feed is not live
  - `userId` is not null, that is, the inbox indicator is visible
  - the page is not hidden (`document.visibilityState`).
- Interval: 60 seconds (DEC-45.7). The interval starts when the three conditions start to hold. Each tick runs one reload.
- A hidden page stops the interval. When the page shows again and the other two conditions hold, one reload runs at once, and a new interval starts.
- When the feed becomes live, the interval stops. The `subscribed` reload is the single reload of AT-64.

### A reload
A reload adds 1 to the signal. Two views read it:
- `InboxLink` (the count) reads `GET /api/v1/me/notifications/unread-count` again. The request carries no marker (`background`, SES-01 item 4).
- `Inbox` (only when the inbox page is open) calls the refresh of packet 031 (`reload()` of `useInbox`). It reads from the top until it holds at least as many rows as the list shows, then replaces the list. Each request carries no marker. Rows are keyed by notification ID, so no row shows twice (DEC-45 build-plan condition 1).
- An inbox that is not open sends no list request.

### Session rules (AC-29, DEC-48)
- A `401` of any reload or poll goes to `onSignedOut` of the view. The App takes the packet 051 path: it purges and reads `/me`.
- A 4001 close takes the packet 029 path: the App ends the session and reads `/me`.
- A `403` of a reload takes the packet 031 inbox denial.
- This packet adds no session logic.

### Examples
- B has the inbox open and the connection is live. A assigns B to a task. About 300 ms after the frame, the count reads "Inbox (1 unread)" and the row shows at the top.
- The network blocks the WebSocket of B. The count and the open inbox reload every 60 seconds. A assigns B. The row shows at the next poll, within 60 seconds.
- B switches to another tab for 5 minutes. No poll runs. B comes back. One reload runs at once.
- The connection of B returns. The server confirms the subscription. The count and the inbox reload once. Polling stops.

## Acceptance criteria
- AC1: No server code changes. Each write of the publish table publishes `notifications.changed` for its user in the transaction of the write. The named existing tests prove it, and they pass.
- AC2: The App runs one notification feed for the signed-in session. For a Contributor or an administrator with the inbox indicator, the feed subscribes to `user:{me.id}` through `useLiveClient()`. A Portfolio viewer, a signed-out tab and a denied inbox subscribe to nothing and poll nothing. A new session closes the old subscription and opens a new one. The unmount sends `unsubscribe`.
- AC3: `web/src/live.ts` accepts `notifications.changed` for an open `sub` and passes it to the frame handler. A frame of an unknown `sub` changes nothing.
- AC4: Each `notifications.changed` frame joins a 300 ms window that starts at the first frame and does not restart. When the window ends, the count reloads once, and an open inbox runs one refresh from the top. The count and the rows show the new data. This covers an assignment, a Mark read in another tab and the purge invalidation (AT-64.8, AT-64.10).
- AC5: After each `subscribed`, also after a reconnect, the count and an open inbox reload once at once. `view.refetch` closes the window and reloads once at once, and a row that the reload does not return goes.
- AC6: The feed can be not live while the page is not hidden. Then the count and an open inbox reload every 60 seconds and not more often. A closed inbox sends no list request. An `error {code: limit}` on the user topic counts as not live.
- AC7: A hidden page sends no poll. When the page shows again while the feed is not live, one reload runs at once, and the interval starts again. When the feed becomes live, polling stops.
- AC8: The reload of the inbox starts from the top and replaces the list. A late notification that commits below the loaded cutoff shows after the reload (AT-64.13). No notification ID shows twice after a reload, a reconnect or a poll.
- AC9: Every live reload, reconnect reload and poll request carries no `X-PM-Interaction` header. A pytest test proves that the two poll requests, the count and the inbox page without the marker, leave `last_user_activity_at` unchanged (AT-66.4).
- AC10: `subscription.closed {reason: access}` and `error {code: not_found}` on the user topic clear the count and the inbox rows at once. The existing inbox denial does this, and it reads `/me` again. A `401` of a reload or a poll takes the packet 051 session-end path. A 4001 close takes the packet 029 path. After either, no feed request goes out.
- AC11: `e2e/tests/live-notifications.spec.ts` has two cases with two browser sessions:
  - Live: A assigns B. The open inbox and the count of B update without a reload (AT-64.1, AT-64.2). A Mark read in one tab of B lowers the count in another tab of B.
  - Blocked socket: the WebSocket of B is blocked. With the Playwright clock, the count and the inbox poll once each 60 seconds, without the marker (AT-64.3). A new notification shows within one interval (AT-64.4). When the socket returns, the subscription is confirmed. The list and the count reload once (AT-64.6, AT-64.9). A new assignment arrives live (AT-64.5), and no row shows twice (AT-64.7).
  - `make e2e-dev` passes every test.
- AC12: No migration, no dependency and no file in `api/src/` changes. `CHANGELOG.md`, `log/changelog-2026-12-15.md`, the test plan and the PR draft describe the packet.

## Security considerations
- Auth and authz: no change. The server checks the user topic at subscribe and before each frame (packet 028, AC-21, AC-27 rule 13). The client only reads the count and the inbox through the existing REST routes, with the session token (DEC-48).
- Data exposure: the frame holds no data (DEC-29.1). The client keeps no notification data after `subscription.closed`, a `401` or a 4001 close (AC-29).
- Session: no reload and no poll carries the marker, so live traffic cannot keep an idle session alive (RT-05). A pytest test proves the server side.
- Load: at most two requests each 60 seconds for each visible tab while the live connection is down. A hidden tab sends none.
- Input handling, secrets, database privileges, dependencies: no change.
- Security review disposition: low risk. No new route, no new grant, no new dependency.

## Edge cases
- A frame arrives while a poll reload runs. Both reloads run. The newest inbox load wins (packet 031).
- The connection flaps between `connecting` and `waiting` while it never opens. The feed stays not live, so the interval does not restart.
- The App hides the content during a resume (packet 029). The feed keeps its state. The resume reads `/me` itself.
- A Load more is in flight when a reload starts. The reload starts a new load generation, so the Load more answer is dropped (packet 031). The reload reads at least as many rows as the list showed.
- A Portfolio viewer gets no subscription, so the server never answers it with `not_found`.

## Test guidance
- AC1 -> the existing tests of the publish table
- AC2, AC4, AC5, AC6, AC7, AC10 -> `web/src/NotificationLive.test.tsx` (new, App with a fake socket and fake timers)
- AC3 -> `web/src/live.test.ts`
- AC8 -> `web/src/NotificationLive.test.tsx` (a late row below the cutoff, no duplicates). The server part: `api/tests/test_inbox_late_commit.py`
- AC9 -> `web/src/NotificationLive.test.tsx` (no marker), `api/tests/test_inbox_poll_activity.py` (new)
- AC11 -> `e2e/tests/live-notifications.spec.ts` in `make e2e-dev`
- AC12 -> `git diff --stat origin/main`, review of the documents

## Follow-ups
- Packet 033: the live measurements, also the time from an assignment to the count of the recipient.
- The docs packet after Increment 2:
  - ARCHITECTURE.md 6.6: the polling rule "not live" includes an unconfirmed user subscription.
  - `docs/acceptance/increment-2-catalogue.md`: the evidence of the 12 cases of packet 032.

## Risks and open items
- The E2E polling case uses the Playwright clock, not 60 real seconds. The production code has no test-only interval. The clock controls the page timers, so the interval runs as in production.
- A Portfolio viewer has no inbox, so the feed does not run for this role (AC-21).
- An inconsistent server, which denies the user topic while `/me` gives the inbox role, can make the denial and the `/me` read repeat. Each round waits for a `/me` answer. The server rules of packet 028 make this case impossible today.

## Decision log
- 2026-12-15: No server change. Reason: each publish that spec 025 requires is on main with a test (the publish table).
- 2026-12-15: One feed in the App, not in the inbox. Reason: the count needs the subscription on every screen, and the build plan asks for one subscription for each session.
- 2026-12-15: The feed is live only when the subscription is confirmed. Reason: an open connection with a denied or limited user subscription delivers no notification.
- 2026-12-15: The access closure reuses the inbox denial of packet 031. Reason: it already clears the count and the rows and reads `/me`. The brief forbids new session logic.
- 2026-12-15: The E2E case uses the Playwright clock. Reason: spec 025 and the E2E harness have no test-only interval, and a 60-second real wait is slow.
