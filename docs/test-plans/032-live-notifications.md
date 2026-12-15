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
| AT-64.3 | `live-notifications.spec.ts`, case 2, step "AT-64.3" (two count reads and two list reads in 120 seconds, no marker). `NotificationLive.test.tsx` "polling runs every 60 seconds while the connection is down, without the marker" |
| AT-64.4 | `live-notifications.spec.ts`, case 2, step "AT-64.4" (an API read shows the new count on the server, the page does not show the row before the tick, and it shows the row after 60 seconds of the clock). `NotificationLive.test.tsx` "a new notification shows at the next poll while the connection is down" |
| AT-64.5 | `live-notifications.spec.ts`, case 2, step "AT-64.5, AT-64.7" (a live frame passes and the row shows within 5 seconds). `NotificationLive.test.tsx` "polling stops when the feed is live again" |
| AT-64.6 | `live-notifications.spec.ts`, case 2, step "AT-64.6, AT-64.9" (a list read after the return, and the row of an assignment made while blocked). `NotificationLive.test.tsx` "subscribed reloads once, also after a reconnect" |
| AT-64.9 | The same Playwright step (a count read after the return). The same Vitest case |
| AT-64.7 | `live-notifications.spec.ts`, case 2, step "AT-64.5, AT-64.7" (each title once). `NotificationLive.test.tsx` "a reload whose pages overlap shows no row twice" |
| AT-64.13 | `NotificationLive.test.tsx` "a late notification below the cutoff shows after a live reload". Server part: `api/tests/test_inbox_late_commit.py` (AT-64.11, AT-64.12) |
| AT-64.8 | Server: `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` (packet 028). Client: `NotificationLive.test.tsx` "the purge invalidation removes the purged row from the open inbox" |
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
  - "polling runs every 60 seconds while the connection is down, without the marker"
  - "a new notification shows at the next poll while the connection is down"
  - "with the inbox closed, a poll reads the count only"
  - "a limit error on the user topic starts polling and purges nothing"
- AC7 (visibility and stop): `NotificationLive.test.tsx`
  - "a hidden page does not poll, and a reload runs when it shows again"
  - "polling stops when the feed is live again"
- AC8 (from the top, no duplicates): `NotificationLive.test.tsx`
  - "a late notification below the cutoff shows after a live reload"
  - "a reload whose pages overlap shows no row twice"
- AC9 (idle clock): `api/tests/test_inbox_poll_activity.py`. The `noMarker()` checks of `NotificationLive.test.tsx`
- AC10 (session rules): `NotificationLive.test.tsx`
  - "subscription.closed clears the count and the rows and reads /me"
  - "the not_found error clears the count and the rows and reads /me"
  - "a 401 of a poll ends the session and stops the feed"
  - "a 4001 close ends the session and stops the feed"
- AC11 (Playwright): `e2e/tests/live-notifications.spec.ts` in `make e2e-dev`
- AC12 (scope): `git diff --stat origin/main`. Review of the documents

## Existing tests that change
- `web/src/live.test.ts`: the example of a frame type of a later packet is `comment.changed`, because `notifications.changed` is now known.

## Edge cases
- From spec:
  - A frame during a poll reload: the newest inbox load wins (packet 031 tests in `Inbox.test.tsx`).
  - Reconnect attempts that never open: "failed reconnect attempts do not restart the polling interval".
  - A Portfolio viewer: "a Portfolio viewer subscribes to nothing and polls nothing".
- Additional adversarial cases:
  - An `error {code: limit}` on the user topic: the connection stays open, the feed polls, and nothing is purged. Test: "a limit error on the user topic starts polling and purges nothing".
  - Refused reconnect attempts every second for 59 seconds do not restart the interval. Test: "failed reconnect attempts do not restart the polling interval".
  - A frame with the `sub` of an old connection reloads nothing. Test: "a frame of the sub of an old connection reloads nothing".
  - A reload whose second page repeats rows of the first page shows each row once. Test: "a reload whose pages overlap shows no row twice".
  - Five polls in a row do not keep an idle session alive. Test: `test_repeated_polls_do_not_extend`.
  - A `view.refetch` inside an open window drops the window, so the reload runs once, not twice. Test: "view.refetch reloads at once and removes the rows ...".

## Notes
- Flaky risks:
  - The Vitest timing cases fake the timers only after the setup, and they advance the clock inside `act()`. The counts are deltas from a settled baseline (`tally()`), not absolute numbers.
  - The Playwright case 2 pauses the page clock before it counts the polls. The interval started less than 60 seconds before the pause, so 120 seconds of the paused clock hold exactly two ticks.
  - The Playwright cases use no fixed wait (`tests/test_e2e_runner.py`). The paused clock runs no poll, so an absence check needs no wait.
  - The project names hold no task title. The AT-108 cases let a Portfolio viewer read project names, but a task title in a page of the viewer counts as a leak. The first run failed four AT-108 cases for this reason.
  - The e2e stack has a short idle limit. Case 2 has user actions at sign-in and at the inbox load. The real time of the case stays far below the limit.
- Determinism considerations:
  - The Vitest server data are mutable objects. A case changes them before the frame or the tick that reads them, so the order of the reads does not matter.
  - The Playwright cases write only after the server confirmed the user subscription, or while the socket is blocked.
