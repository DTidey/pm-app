# Notification inbox (read side)

**Spec file:** `docs/specs/031-notification-inbox.md`  
**Spec slug:** notification-inbox  
**Status:** In Progress  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-10

## Problem statement
- Packet 019 writes a notification row when a person becomes a new assignee (NT-01, DEC-42). No route reads these rows, and no screen shows them (DEC-42.1).
- NT-01-NT-03 and AC-21 (C) need an in-app inbox, an unread count, Mark read, Mark all read and a 90-day retention.
- DEC-45 (C, 07-decision-register.md, section 5.24) accepts the live updates design of spec 025. Its build plan names this packet: "031 Notification inbox (read side)".
- DEC-45 also sets two build-plan conditions for this packet:
  1. Late notifications: a refresh that finds newly committed rows independently of `created_at`, with a test of a commit below the cutoff.
  2. Purge invalidation: the 90-day purge publishes access-filtered invalidations in its own transaction, with a test on a connected client.
- Expected outcome: a Contributor or an administrator opens `/inbox`, sees the own notifications newest first, and marks them read. The user bar shows the unread count. The API deletes notifications older than 90 days and tells the affected inboxes.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| NT-01 | C | docs/requirements/01-work-management.md | The in-app inbox and the unread count, for the assignment notifications of packet 019 |
| NT-02 | C | docs/requirements/01-work-management.md | The read side: labels from current authorised data, and rows and counts with current task access |
| NT-03 | C | docs/requirements/01-work-management.md | Unread and all filters, opening the task, Mark read, Mark all read, newest first, the refresh on opening, the 90-day retention |
| AC-21 | C | docs/requirements/03-access-control.md | Contributors and administrators use their own inbox. No recipient reads another person's inbox |
| SES-01 item 4 | C | docs/requirements/04-non-functional-and-operations.md | The unread count route is `background`. The other three routes are `interactive` |
| AC-27 rule 13 | C | docs/requirements/03-access-control.md | A purge event names only the recipient's own inbox |
| RT-04 | C | docs/requirements/01-work-management.md | The inbox read side and the purge invalidation. Live delivery and polling stay in packet 032 |
| DEC-45.11 | C | 07-decision-register.md, section 5.24 | The route paths under `/api/v1/me/notifications` and the activity classes |
| DEC-45.17 | C | 07-decision-register.md, section 5.24 | The purge runs in the API process at start-up and every hour |
| DEC-45 build-plan conditions 1 and 2 | C | 07-decision-register.md, section 5.24 | Section "Build-plan conditions" below |
| DEC-42 | C | 07-decision-register.md | Packet 019 writes assignment notifications only. This packet shows them |
| OI-12 | O | 07-decision-register.md | The new runtime grants are exact and tested |

AT mapping:
- 06-delivery-and-acceptance names no acceptance test for the inbox read side (spec 025, build plan 031). The tests verify NT-01-NT-03 and AC-21 directly.
- AT-80 (C): a person field creates no notification. Main has no person field yet. The test `test_only_assignment_notifies` shows that only a new assignee other than the actor gets a notification.
- AT-64 (C): packet 032 owns it. This packet gives the refresh of build-plan condition 1, which AT-64 needs.

## Sources
- Spec 025, these parts:
  - section b (`notifications.changed`), section c (publishing) and section f (RT-04 and the NT-03 read API)
  - section h (the periodic tasks)
  - "Build plan" 026, 031 and 032
  - "Risks and open items", round 4 items 1 and 2.
- DEC-45.7, DEC-45.11 and DEC-45.17, and "Build-plan conditions of DEC-45" items 1 and 2.
- Spec 026: the outbox, the event collector in `run_protected_write()`, the hourly timer and the follow-up "the notification purge joins the hourly timer".
- Spec 039: read routes load the actor inside their read snapshot (`actor_snapshot()`).
- Spec 024: cursor paging and the My tasks screen pattern.

## Scope
In scope:
- The four routes of spec 025, section f.
- The inbox screen at `/inbox` and the unread count link in the user bar.
- The 90-day notification purge in the `notifications` module, in the hourly timer of packet 026, and the operator command `notifications-purge`.
- The inbox events of the purge (condition 2).
- The client refresh of condition 1.
- Migration `0008`: runtime grants only.
- Tests, `README.md`, `CHANGELOG.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft.

Out of scope / non-goals:
- The WebSocket endpoint (packet 027), subscriptions and the `user` topic (packet 028), the live client (packet 029).
- Live delivery and the 60-second polling fallback (packet 032). The inbox has no timer and no poll.
- Status and comment notifications (Increment 3, DEC-42.3).
- The ADR-0008 worker and job queue. No new dependency.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/` and `.github/`. Refer to "Follow-ups".

## Assumptions
- PostgreSQL 17 sets `now()` to the start time of the current transaction. So `notification.created_at` is the start time of the writing transaction, not its commit time.
- A READ COMMITTED UPDATE does not see rows that commit after its statement starts.
- The hub test interface of packet 026 (`LiveHub.add_receiver()`) is the only consumer of outbox events on main.

## Proposed behavior / API

### Routes

| Method and path | Activity class | Answer | Errors |
|---|---|---|---|
| `GET /api/v1/me/notifications?state=all\|unread&limit=&cursor=` | `interactive` | `200` with `items`, `total` and `next_cursor` | `400 invalid_cursor`, `401`, `403 forbidden`, `422` |
| `GET /api/v1/me/notifications/unread-count` | `background` | `200` with `{"unread": n}` | `401`, `403 forbidden` |
| `POST /api/v1/me/notifications/{notification_id}/read` | `interactive` | `204` | `401`, `403`, `404 not_found`, `422`, `503` |
| `POST /api/v1/me/notifications/read-all` | `interactive` | `204` | `401`, `403`, `503` |

- The default `state` is `all`. `limit` is 1 to 200, with the default 50 (ARCHITECTURE.md 10.2).
- An item has `id`, `kind`, `created_at`, `read`, `actor` (`id`, `name`) and `task` (`id`, `display_id`, `title`). `kind` is `assignment` (DEC-42).
- The list is newest first, by `created_at` and then `id`, both descending (NT-03).
- `total` is the number of rows of the filter before paging. It comes from the same snapshot as the page (POL-03).
- A cursor holds the ID of the last row of the page. Its context names the filter, so a cursor of the other filter gives `400`. The anchor is one of the actor's own rows in any state. So a row that the user marks read while the unread filter pages still anchors the next page.
- Round 2 (NT-02, AC-21): the anchor must also belong to a task that the actor can read now. A revoked anchor gives the same `400` as a missing one.
- The two POST routes need the CSRF header, as every unsafe route (packet 007).

### Access rules
- C (NT-02, AC-21): every row and the count join `visible_tasks()` of the actor. A row of a task that the actor cannot read now shows nothing and counts nothing.
- C (NT-02): the task title, the display ID and the actor name come from the current rows. No notification row copies a label.
- C (AC-21): each route reads only the rows whose `recipient_id` is the actor. The new action `inbox.use` allows Contributors and administrators. A Portfolio viewer gets the normal `403 forbidden` on all four routes.
- An administrator also reads only the own rows.
- Mark read gives one `404` for these three causes:
  - a missing row
  - another person's row
  - a row of a task that the actor cannot read now.
- Packet 039: the two read routes open `actor_snapshot()`. The two POST routes run `run_protected_write()`, which reloads the actor after the `disclosure_revision` lock.

### Mark read and Mark all read
- Mark read sets `read_at` on one unread row. A row that is already read keeps its first `read_at`, and the answer is `204`.
- Mark all read sets `read_at` on every unread row of the actor whose task the actor can read now (NT-03). A row whose transaction commits after the statement starts stays unread.
- Both run as protected writes (DEC-37.9). They lock no project row and no task row. The only row locks are the notification rows of the UPDATE. The DEC-29.4 order does not change.
- Item 7 of the packet brief: `notifications.changed` from Mark read and Mark all read is one call through the existing event collector (`WriteAuthority.events`). This packet adds it. A mark that changes at least one row adds one event `{user_id}` for the actor. A mark that changes nothing adds no event and takes no outbox lock.
- Packet 026 already publishes `notifications.changed {user_id, task_id}` from the assignee add, for each new recipient (`api/src/pm/modules/tasks/assignees.py`). This packet does not change it.

### Build-plan conditions

Condition 1, late notifications (AT-64 groundwork):
- `created_at` is the transaction start time. A notification whose transaction starts first and commits last sorts below rows that a client loaded before the commit. It can sort below the newest loaded row, or below the oldest loaded row.
- The refresh (`reload()` in `web/src/useInbox.ts`) never asks for rows "newer than" a loaded row. It reads the list again from the top, with no cursor.
- It reads pages until it holds at least as many rows as the inbox shows, and at least one page.
- It then replaces the list. Rows are keyed by notification ID, so no row shows twice.
- It keeps the `next_cursor` of its last page. So a row below the refreshed range stays reachable through Load more.
- The refresh is background traffic without the marker (SES-01 item 3). Mark all read calls it. Packet 032 calls it on a poll and when the live connection returns.
- The tests commit a notification below the top cutoff and below the bottom cutoff. The refresh finds it once in both cases.

Condition 2, purge invalidation (NT-03, RT-04):
- The purge publishes `notifications.changed {user_id}` through the outbox in its own transaction. It publishes one event for each recipient whose inbox showed at least one deleted row.
- The event names only the recipient (AC-27 rule 13). It holds no task ID, so it discloses no task.
- Access filter (NT-02): a recipient whose deleted rows all belong to tasks that the recipient cannot read now saw no change. That recipient gets no event. A suspended or missing recipient gets no event.
- A rolled-back purge deletes nothing and publishes nothing. The outbox `NOTIFY` goes at commit only.
- No client transport exists yet. The tests use the hub test interface of packet 026. A connected hub listener receives exactly one event for each affected recipient, and none for other users.

### The 90-day purge
- `purge_notifications(connection)` in `api/src/pm/modules/notifications/purge.py`. In order, it:
  1. takes `disclosure_revision` FOR SHARE, so the access filter is ordered against every access change (DEC-29.4 step 1)
  2. deletes the rows whose `created_at` is more than 2,160 hours before `now()`, in one statement with RETURNING
  3. checks the access filter for each recipient of a deleted row
  4. publishes the events with `publish()` of packet 026, which takes the outbox lock last.
- 90 days is an exact number of hours. A "90 days" interval follows the session time zone and moves by one hour across a daylight-saving change (packet 026, round 4).
- Task activity stays (NT-03).
- Trigger (DEC-45.17): `run_purges()` in `api/src/pm/live/purge.py` calls `run_notification_purge(engine)` once in each cycle, after the outbox purge. So it runs at API start-up and every hour.
- `run_notification_purge()` uses its own transaction. It logs `Notification purge deleted <n> rows and published <m> inbox events`. A failed run logs the error class only, and the timer goes on.
- The operator command `notifications-purge` runs the same function on the migration role. It prints the two numbers.
- The image entry point `deploy/app/entrypoint.sh` dispatches `notifications-purge` to `python -m pm.operator` (round 3).
- A database or network failure of the command prints `notifications-purge: failed (<error class>)` and exits 1. No driver text reaches the output (OPS-04, round 3).
- Owner: the development team, which operates the whole service (04-non-functional-and-operations).

### Migration `0008`
- `down_revision` is `0007`. It adds no table and no index.
- It grants the runtime role `UPDATE (read_at)` and `DELETE` on `notification`. The downgrade revokes both.
- At head, the runtime role has exactly SELECT, INSERT and DELETE on the table, and UPDATE on the column `read_at` only.
- Index: `ix_notification_recipient` (`recipient_id`, `created_at`, `id`) serves the newest-first page. The test seeds about 19,900 rows for one recipient. The plans of the first page and a cursor page then use an "Index Scan Backward" on it. They have no sort and no sequential scan. The test plan holds the plans.

### Screens
- `/inbox`: the inbox screen. Contributors and administrators only. A Portfolio viewer gets "Page not found.".
- The screen has the heading "Inbox", a "Show" filter with All and Unread, a "Mark all read" button and the list.
- A row shows "Read" or "Unread" as text, then "<actor> assigned you to <T-n> <title>", with the title linking to the task page. It shows the time as "YYYY-MM-DD HH:MM UTC".
- An unread row has a "Mark read" button. Its accessible name is "Mark read: T-n title".
- "Load more" shows when the page has a `next_cursor`.
- Empty states: "No notifications." and "No unread notifications.".
- Errors: "Your notifications could not be loaded." with "Try again". A `403` shows "The inbox is not available for your role.". A failed mark shows "The notification could not be marked read. Try again.".
- A `404` on Mark read removes the row from the list. The inbox then reads the active filter again from the top, without the cursor of the removed row (rounds 2 and 3).
- The empty state shows only when the page has no rows and no `next_cursor` (round 2).
- A `403` on Mark read or Mark all read clears the rows and labels at once. The inbox shows "The inbox is not available for your role.", and the app shell checks `/me` again (round 3, AC-29).
- After a successful Mark read, the inbox reads the active filter again. In the Unread view the row then leaves the list (round 4).
- After a `403` on a mark, the denial and a count-free "Inbox" link stay until a `/me` answer applies. No inbox read goes out before it (round 4).
- The inbox and the count link are keyed by the user and the role. A role change drops the rows and labels of the old role (round 2, AC-29).
- The user bar shows the link "Inbox" for Contributors and administrators. With unread rows, its text is "Inbox (N unread)".
- No live part (spec 025, build plan 031). The count loads with the user bar, when the inbox opens, and after Mark read and Mark all read. A failed count read shows "Inbox".
- The count is kept for each session. An account switch drops it (DEC-29.5).
- Keyboard access uses native links and buttons. The narrow view follows the My tasks list styles.

## Acceptance criteria
- AC1: `GET /api/v1/me/notifications` returns the actor's own rows newest first, with the exact item keys. It has the unread and all filters, the total and cursor paging. Labels are the current task title and actor name. A cursor of the other filter, of another user's row or of a missing row gives `400 invalid_cursor`.
- AC2: `GET /api/v1/me/notifications/unread-count` returns the number of the actor's unread rows whose task the actor can read now.
- AC3: Every row and the count join `visible_tasks()` of the actor. A row of a task that the actor cannot read, also after an access change in the read window, shows nothing and counts nothing. A Portfolio viewer gets `403` on all four routes. No user reads another person's rows. A cursor whose anchor belongs to a task that the actor can no longer read gives the same `400` as a forged cursor.
- AC4: Mark read sets `read_at` once and answers `204`. A missing row, another person's row and a row of an unreadable task give the same `404` and change nothing. A mark that changes a row publishes one `notifications.changed {user_id}`. A mark that changes nothing publishes nothing.
- AC5: Mark all read marks every unread row of the actor whose task the actor can read now, and no other row. A row that commits after the statement starts stays unread.
- AC6: Build-plan condition 1: the inbox refresh reads from the top until it holds at least the shown number of rows. It keys rows by ID. A notification that commits below the top cutoff or below the bottom cutoff appears once after the refresh, or stays reachable through `next_cursor`.
- AC7: Migration `0008` gives the runtime role exactly SELECT, INSERT and DELETE on `notification` and UPDATE on `read_at` only. Mark read runs as the runtime role. An update of another column fails. The downgrade revokes the grants. The newest-first page uses `ix_notification_recipient`.
- AC8: The 90-day purge, run as the runtime role, deletes a row 91 days old and keeps a row 89 days old. Task activity stays. It runs at start-up and every hour in the timer of packet 026, and through `notifications-purge`. The log line holds the number of deleted rows. The image entry point dispatches `notifications-purge`. A database failure of the command prints the error class only and exits 1.
- AC9: Build-plan condition 2: the purge publishes `notifications.changed {user_id}` through the outbox in its transaction. A connected hub listener receives exactly one event for each recipient whose inbox showed a deleted row, and none for other users. A rolled-back purge publishes nothing.
- AC10: The web app has the inbox screen at `/inbox` and the unread count link for Contributors and administrators. The screen has keyboard access, empty, loading and error states and the narrow view. A Portfolio viewer sees neither. The count refreshes on load, on opening the inbox and after a mark. It has no timer. A role change drops the rows of the open inbox and reads the count again. A `404` that removes the last shown row reads again from the top when more rows exist. A `404` on Mark read drops every pending read and reads the active filter again. A `403` on a mark clears the rows at once. A successful mark reads the active filter again without the marker. After a `403`, the denial stays and no inbox read goes out until `/me` answers. Every inbox `403`, from any request, goes to the shell denial.
- AC11: The route inventories register the four routes: the list, Mark read and Mark all read are `interactive`, and the count is `background`. The two read routes open `actor_snapshot()`, and the two writes use `run_protected_write()`. AT-80 still holds: only a new assignee other than the actor gets a notification.
- AC12: `README.md`, `CHANGELOG.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft describe the change and the follow-ups.

## Security considerations
- Auth and authz:
  - Every route needs a session. The new action `inbox.use` denies Portfolio viewers (AC-21).
  - Each query filters on `recipient_id` equal to the actor and joins `visible_tasks()` (NT-02).
  - Mark read gives one `404` for every cause, so it discloses no other person's row ID.
  - The POST routes need the CSRF header and run as protected writes.
- Input handling or injection risk: SQLAlchemy binds every value. `state` is an enum. The cursor decodes through the existing checked helpers. Path IDs are UUIDs.
- Secrets or credential handling: none. Logs hold counts and error classes only (OPS-04).
- Data exposure or privacy impact:
  - Labels come from current authorised data. No title or body is copied (NT-02).
  - Outbox events hold user IDs only, and the hub never sends `pos` (AC-27 rule 14).
  - The purge event goes only to recipients who saw a change.
- Database privileges: two new runtime grants, the smallest that the features need. A test asserts them exactly.
- File system access impact: none.
- Network or external service impact: none. No new connection.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers and testers: Mark all read and the purge can lock the same old notification rows in different orders. PostgreSQL then ends one with a deadlock. `run_protected_write()` retries the mark, and the purge runs again in one hour.

## Edge cases
- The unread filter pages while the user marks rows read. The cursor anchor is found in any state.
- The purge deletes a cursor anchor, or the anchor task becomes unreadable. The next Load more gives `400 invalid_cursor`, and the screen shows the error state with "Try again".
- Two Mark all read calls at the same time. Each row changes once, and one event goes out.
- An access change between the request actor and the snapshot (packet 039). The snapshot actor decides.
- A notification of a task that becomes readable again shows again, with its old read state.

## Test guidance
- AC1 -> `test_inbox_api.py::test_list_newest_first`, `::test_labels_are_current`, `::test_unread_and_all_filters`, `::test_paging`, `::test_adversarial_cursors`, `::test_unread_paging_after_mark`
- AC2 -> `test_inbox_api.py::test_unread_count`
- AC3 -> `test_inbox_api.py::test_unreadable_task_hidden`, `::test_adversarial_task_became_unreadable`, `::test_viewer_and_signed_out`, `::test_administrator_reads_own_rows_only`, `test_read_snapshot_race.py::test_inbox_after_membership_loss`, `test_inbox_api.py::test_adversarial_revoked_cursor_anchor`
- AC4 -> `test_inbox_api.py::test_mark_read`, `::test_adversarial_mark_read_not_found`, `::test_mark_read_needs_csrf`, `::test_mark_read_event`
- AC5 -> `test_inbox_api.py::test_mark_all_read`, `::test_adversarial_mark_all_read_races_new_row`, `::test_adversarial_concurrent_mark_all_read`
- AC6 -> `test_inbox_late_commit.py`, `web/src/Inbox.test.tsx` (the reload cases)
- AC7 -> `test_inbox_migration.py`, `test_task_detail_migration.py`
- AC8 -> `test_notification_purge.py` (boundary, cutoff, timer, failure, operator command, lock order)
- AC9 -> `test_notification_purge.py::test_purge_publishes_one_event_per_recipient` and the adversarial purge cases
- AC10 -> `web/src/Inbox.test.tsx`, `web/src/App.test.tsx`, `web/src/route.test.ts`. Round 2 adds four web tests. Refer to the test plan.
- AC11 -> `test_route_protection.py`, `test_read_snapshot_inventory.py`, `test_write_inventory.py`, `test_viewer_team_exposure.py`, `test_cursor_keys.py`, `test_authorize.py::test_inbox_use`, `test_inbox_api.py::test_only_assignment_notifies`
- AC12 -> review

## Follow-ups
- `sessions-purge` still prints a traceback on a database failure. A later packet can give it the round 3 rule of `notifications-purge`.
- The API log level, a follow-up. Proposed wording for a later packet:
  - "Configure the API log level so INFO lines of `pm.*` loggers reach the container log, and test the purge count lines under the deployed settings."
  - Reason: the API has no log configuration. So the purge count lines of packets 026 and 031 do not reach the log at the default level.
- Packets 028 and 032: the end-to-end check of condition 2 on a connected browser inbox. A purge commits, the `user:{id}` subscription receives `notifications.changed`, and the open inbox reloads without the deleted rows.
- Packet 032: call `reload()` of `useInbox` on each poll and when the live connection returns. Reload the count on `notifications.changed`.
- Packet 027 merges in parallel. It also edits the hourly timer in `api/src/pm/live/purge.py`. The packet that merges second keeps both calls.
- ARCHITECTURE.md 4.3 item 4 and 10.2, proposed wording: "The notification routes are under `/api/v1/me/notifications`. The list, Mark read and Mark all read are `interactive`. The unread count is `background` (DEC-45.11)."
- ARCHITECTURE.md 5.5, proposed wording: "The API process deletes notifications older than 90 days at start-up and every hour. It publishes `notifications.changed` for each affected inbox (DEC-45.17, packet 031)."
- ADR-0008 "Context": the notification purge runs in the API until the worker exists (DEC-45.17). The spec 025 follow-up already names this change.
- `CLAUDE.md` lists the operator commands `admin-bootstrap`, `sessions-purge` and `dev-seed`. A later docs packet can add `notifications-purge`.

## Review round 2
Codex reviewed `f9e3083`. Hermes judged six findings valid:
1. The cursor anchor checked only the recipient. It now uses `own_visible()`. A revoked anchor gives the same `400` as a forged cursor.
2. `<Inbox>` had no key. It is now keyed by the user and the role, and the count link by the role too.
3. A `404` that removed the last shown row showed the empty state and hid Load more. The inbox now reads again from the top when more rows exist.
4. The plan test did not test the production cursor seek. It now runs `EXPLAIN` on `page_statement()`, the statement of `inbox_page()`.
5. The failed-count test never triggered its failing read. It now starts from a nonzero count and opens the inbox.
6. Two sentences had more than 25 words.

Generalising check of finding 1: every query of `api/src/pm/modules/notifications/` that reads a `notification` or `task` row applies `visible_tasks()` of the actor. The list joins it. The count, Mark read, Mark all read and the cursor anchor use `own_visible()`. The purge filter uses `visible_tasks()` of each recipient.

Generalising check of finding 2: `MyTasks`, `TaskDetail` and `Board` in `web/src/App.tsx` are not keyed by the role. Their keys are the visit, the task ID and the project ID. No test covers a role change on them. They reload on window focus, but they show the old data until the reload answers. This gap is older than packet 031. A role in the shared Screen key also drops drafts and board text, which RT-03 protects. So this packet does not change it. "Questions for David" in the PR draft asks for a decision.

## Review round 3
Codex reviewed `3685f2a`. Hermes judged six findings valid:
1. The image entry point rejected `notifications-purge`. It now dispatches it. A test compares the subcommands of `pm.operator` with the dispatch.
2. Two stale-data paths in `web/src/useInbox.ts`. A `404` on Mark read now always starts a new load generation and reads the active filter again. A `403` on a mark clears the rows and asks the app shell to check `/me`.
3. A database failure of `notifications-purge` printed a traceback. It now prints the error class only and exits 1.
4. The branch conflicted with `origin/main` (packet 041). A merge commit keeps the log sections of both packets.
5. The refresh fixture had an older row ahead of a newer one. The pages are now newest first, and a new case covers a full page.
6. The race test now runs each inbox read route on its own.

Generalising check of finding 1: the test `test_every_operator_command_is_dispatched` compares the subcommands of `_parser()` with the usage text and the dispatch of the entry point.

Generalising check of finding 2, every answer path of `useInbox.ts`:

| Path | Rule |
|---|---|
| `load()` | Drops an answer when a newer load started |
| `reload()` | Starts a new load generation. Drops each page answer when a newer load started |
| `loadMore()` | Drops an answer when the load of its page is not the newest load |
| `markOne()`, `200` | Marks the shown row read, then `reload()` starts a new generation (round 4) |
| `markOne()`, `404` | Removes the row, then `reload()` starts a new generation |
| Every inbox request, `403` (round 5) | `request()` calls `denied()`. It starts a new generation, clears the rows and calls `onAccessLost` |
| `markAll()`, other answers | `reload()` starts a new generation |

## Review round 4 (PM-50 A)
David chose PM-50 A on 2026-12-10: one narrowed round that fixes two findings.
1. A successful Mark read now reads the active filter again, as background traffic. A filter load that started before the mark then changes nothing.
2. A `403` on a mark now holds the denial until `/me` answers. The badge shows no count, and no inbox read goes out before the answer.

Generalising check of both findings, every place that starts an inbox read:

| Place | Activity marker | Load generation |
|---|---|---|
| `useInbox` first load on mount | Only when the mount follows a user `/me` read (`MountInteraction`) | `load()` starts a new generation |
| `useInbox` filter change and "Try again" | Yes, a user action | `load()` starts a new generation |
| `useInbox` Load more | Yes, a user action | Drops the answer when its load is not the newest |
| `useInbox` `reload()` after Mark read (`200` and `404`) and Mark all read | No | Starts a new generation and checks each page |
| `useInbox` `denied()` after a `403` | No read | Starts a new generation |
| `InboxLink` count read, on mount and on each count change | No (`background` route) | The newest count read wins |
| App shell while `inboxDenied` holds | No read: neither `Inbox` nor `InboxLink` mounts | Not applicable |

## Review round 5 (PM-51 B)
David chose PM-51 B on 2026-12-10: one narrowed round for one finding. A `403` cleared only the inbox part that got it. Now one rule covers every inbox request.

Generalising check, the `403` of every inbox request:

| Request | Where the `403` goes |
|---|---|
| List, first load and filter change (`load()`) | `request()` calls `denied()`, which calls `onAccessLost` |
| Load more (`loadMore()`) | The same, through `request()` |
| Refresh (`reload()`) | The same, through `request()` |
| Mark read (`markOne()`) | The same, through `request()` |
| Mark all read (`markAll()`) | The same, through `request()` |
| Unread count (`InboxLink`) | `InboxLink` calls `onAccessLost` |

`onAccessLost` is `inboxAccessLost()` in `App.tsx`. It sets `inboxDenied` and starts the `/me` re-check. The shell then unmounts the inbox and the count link, so the rows and the count clear together.

## Decision log
- 2026-12-10, round 5: the `403` rule lives in `request()`, the one wrapper of every `useInbox` request. So the per-path `403` branches of `markOne()` and `markAll()` are gone.
- 2026-12-10, round 4: the denial state lives in the app shell, not in the inbox. The shell re-check remounts the screen, so the inbox cannot keep it.
- 2026-12-10, round 3: the 403 of a mark calls the existing shell re-check (`onSessionChanged` in `App.tsx`), as the admin screens do. The shell then reads `/me` as background traffic.
- 2026-12-10, round 3: a failed `notifications-purge` exits 1. The command has no exit code for a failure, and 1 already means "not done".
- 2026-12-10, round 2: after a `404` removes a row, the inbox reads again from the top, not with Load more. The old cursor can anchor on the removed row, which gives `400` after the finding 1 fix.
- 2026-12-10: the refresh of condition 1 is count-based from the top, not range-based. A range read from the old bottom misses a late row below that bottom, also when the inbox shows every row.
- 2026-12-10: the purge event holds `user_id` only. A task ID needs a task check for each frame. The client reloads the whole inbox in any case.
- 2026-12-10: the purge takes `disclosure_revision` FOR SHARE first, so its access filter uses committed access and orders against access changes.
- 2026-12-10: Mark read and Mark all read publish `notifications.changed`, because it is one call through the existing collector (packet brief item 7).
- 2026-12-10: 90 days is 2,160 hours, for the reason of the 24-hour outbox cutoff of packet 026.
