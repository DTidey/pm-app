# feat(api): add the notification inbox read side (packet 031)

## Summary
- Builds packet 031 of the spec 025 build plan under DEC-45 (C, 07-decision-register.md, section 5.24): the notification inbox, read side.
- Four routes under `/api/v1/me/notifications` (DEC-45.11):

| Route | Activity class | Answer |
|---|---|---|
| `GET /api/v1/me/notifications?state=all\|unread&limit=&cursor=` | `interactive` | `200` page, `400`, `401`, `403`, `422` |
| `GET /api/v1/me/notifications/unread-count` | `background` | `200 {"unread": n}`, `401`, `403` |
| `POST /api/v1/me/notifications/{notification_id}/read` | `interactive` | `204`, `401`, `403`, `404`, `422`, `503` |
| `POST /api/v1/me/notifications/read-all` | `interactive` | `204`, `401`, `403`, `503` |

- Every row and the count join `visible_tasks()` of the actor (NT-02, AC-21). Labels come from the current rows. Only the caller's own rows. A Portfolio viewer gets `403`.
- The read routes open `actor_snapshot()` (packet 039). The writes run `run_protected_write()`.
- Mark read and Mark all read publish `notifications.changed {user_id}` when they change a row. It is one call through the existing event collector, so this packet adds it. The assignee add already publishes it (packet 026).
- The web app has the inbox screen at `/inbox` and the link "Inbox (N unread)" in the user bar, for Contributors and administrators. No live part: the count refreshes on load, on opening the inbox and after a mark.
- The 90-day purge (DEC-45.17) is in the `notifications` module. The hourly timer of packet 026 calls it once in each cycle. The operator command `notifications-purge` runs the same function.
- Migration `0008`: the runtime role gets `UPDATE (read_at)` and `DELETE` on `notification`. No index: the plans use `ix_notification_recipient`.

## Build-plan conditions of DEC-45
- Condition 1 (late notifications): the refresh is `reload()` in `web/src/useInbox.ts`. It reads again from the top, until it holds at least as many rows as the inbox shows. It keys rows by ID and never filters by `created_at`. Tests commit a notification below the top cutoff and below the bottom cutoff. The refresh finds it once in both cases.
- Condition 2 (purge invalidation): the purge publishes `notifications.changed {user_id}` through the outbox in its own transaction. It publishes one event for each recipient whose inbox showed a deleted row. Tests on the hub test interface of packet 026 show:
  - exactly one event for each affected recipient, and none for other users
  - no event for a recipient whose deleted rows are all unreadable, or who is suspended
  - nothing after a rollback.
- The end-to-end check on a connected browser inbox is a follow-up of packets 028 and 032.

## Round 5 (PM-51 B)
David chose PM-51 B on 2026-12-10: fix the one new finding of the Codex review of `eb062db`.
- Every inbox `403`, from the list, Load more, refresh, count, Mark read or Mark all read, now goes to the shell denial.
- The shell clears the rows and the count together, keeps the denial and sends no inbox request until `/me` answers.

## Round 4 (PM-50 A)
David chose PM-50 A on 2026-12-10: fix findings 2 and 3 of the Codex review of `f4c3581` only.
- A successful Mark read now reads the active filter again without the activity marker. In the Unread view the row leaves the list, and an older filter answer changes nothing.
- A `403` on a mark now holds the denial and a count-free "Inbox" link until `/me` answers. No inbox read goes out before the answer.
- The other findings stay as they are. Open risks names the lock order and the client-side stale state.

## Review round 3
Codex reviewed `3685f2a`. Hermes judged six findings valid. The test plan lists the red-to-green result of each test:
1. The image entry point now dispatches `notifications-purge`. A test compares every subcommand of `pm.operator` with the dispatch.
2. A `404` on Mark read now drops every pending read and reads the active filter again. A `403` on a mark clears the rows and asks the shell to check `/me`.
3. A database failure of `notifications-purge` now prints the error class only and exits 1 (OPS-04).
4. A merge commit brings in `origin/main` (packet 041). The 2026-12-10 log keeps both packets' sections.
5. The refresh fixture is newest first, and a new full-page case follows the refreshed cursor.
6. The race test runs the list and the unread count each on its own.

Findings judged not valid:
- the lock order of Mark all read against the purge. PostgreSQL detects the deadlock, and both recover.
- the INFO log level. It is older than this packet, so it is a follow-up.

## Review round 2
Codex reviewed `f9e3083`. Hermes judged six findings valid. Each test ran red first, except finding 5 (refer to the test plan):
1. A cursor whose anchor task became unreadable gave `200`. The anchor now uses `own_visible()`, so it gives the same `400` as a forged cursor.
2. The open inbox kept the rows of the old role after a role change. `<Inbox>` and `<InboxLink>` are now keyed by the user and the role.
3. A `404` on the last shown row hid Load more. The inbox now reads again from the top when more rows exist. The empty state needs no `next_cursor`.
4. The plan test now runs `EXPLAIN` on the production statement `page_statement()`, with a deep cursor anchor.
5. The failed-count test now starts from a nonzero count and triggers the failing read.
6. Two documentation sentences had more than 25 words.

## Spec
- Spec: `docs/specs/031-notification-inbox.md`
- Test plan: `docs/test-plans/031-notification-inbox.md`
- PR draft path: `.ai/pr-description/031-notification-inbox.md`
- Requirements covered: NT-01, NT-02, NT-03, AC-21, SES-01 item 4, AC-27 rule 13 and RT-04 (C). DEC-45.11, DEC-45.17 and build-plan conditions 1 and 2 (C). DEC-42 (C). OI-12 (O).

## Acceptance Criteria
- [x] AC1: `GET /api/v1/me/notifications` returns the actor's own rows newest first, with the exact item keys. It has the unread and all filters, the total and cursor paging. Labels are the current task title and actor name. A cursor of the other filter, of another user's row or of a missing row gives `400 invalid_cursor`.
- [x] AC2: `GET /api/v1/me/notifications/unread-count` returns the number of the actor's unread rows whose task the actor can read now.
- [x] AC3: Every row and the count join `visible_tasks()` of the actor. A row of a task that the actor cannot read, also after an access change in the read window, shows nothing and counts nothing. A Portfolio viewer gets `403` on all four routes. No user reads another person's rows. A cursor whose anchor belongs to a task that the actor can no longer read gives the same `400` as a forged cursor.
- [x] AC4: Mark read sets `read_at` once and answers `204`. A missing row, another person's row and a row of an unreadable task give the same `404` and change nothing. A mark that changes a row publishes one `notifications.changed {user_id}`. A mark that changes nothing publishes nothing.
- [x] AC5: Mark all read marks every unread row of the actor whose task the actor can read now, and no other row. A row that commits after the statement starts stays unread.
- [x] AC6: Build-plan condition 1: the inbox refresh reads from the top until it holds at least the shown number of rows. It keys rows by ID. A notification that commits below the top cutoff or below the bottom cutoff appears once after the refresh, or stays reachable through `next_cursor`.
- [x] AC7: Migration `0008` gives the runtime role exactly SELECT, INSERT and DELETE on `notification` and UPDATE on `read_at` only. Mark read runs as the runtime role. An update of another column fails. The downgrade revokes the grants. The newest-first page uses `ix_notification_recipient`.
- [x] AC8: The 90-day purge, run as the runtime role, deletes a row 91 days old and keeps a row 89 days old. Task activity stays. It runs at start-up and every hour in the timer of packet 026, and through `notifications-purge`. The log line holds the number of deleted rows. The image entry point dispatches `notifications-purge`. A database failure of the command prints the error class only and exits 1.
- [x] AC9: Build-plan condition 2: the purge publishes `notifications.changed {user_id}` through the outbox in its transaction. A connected hub listener receives exactly one event for each recipient whose inbox showed a deleted row, and none for other users. A rolled-back purge publishes nothing.
- [x] AC10: The web app has the inbox screen at `/inbox` and the unread count link for Contributors and administrators. The screen has keyboard access, empty, loading and error states and the narrow view. A Portfolio viewer sees neither. The count refreshes on load, on opening the inbox and after a mark. It has no timer. A role change drops the rows of the open inbox and reads the count again. A `404` that removes the last shown row reads again from the top when more rows exist. A `404` on Mark read drops every pending read and reads the active filter again. A `403` on a mark clears the rows at once. A successful mark reads the active filter again without the marker. After a `403`, the denial stays and no inbox read goes out until `/me` answers. Every inbox `403`, from any request, goes to the shell denial.
- [x] AC11: The route inventories register the four routes: the list, Mark read and Mark all read are `interactive`, and the count is `background`. The two read routes open `actor_snapshot()`, and the two writes use `run_protected_write()`. AT-80 still holds: only a new assignee other than the actor gets a notification.
- [x] AC12: `README.md`, `CHANGELOG.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft describe the change and the follow-ups.

## Security Review
- Disposition: reviewed. The change adds authenticated routes and two runtime grants. No new dependency and no new secret.
- Auth and authz: a session on every route. The action `inbox.use` denies Portfolio viewers (AC-21). Every query filters on the actor's own `recipient_id` and joins `visible_tasks()`. Mark read gives one `404` for every cause.
- CSRF: the two POST routes need the CSRF header (packet 007).
- Data exposure: no label is copied (NT-02). Outbox events hold user IDs only. The purge event goes only to recipients who saw a change.
- Database privileges: `UPDATE (read_at)` and `DELETE` on `notification` only. A test asserts the exact privileges, and another shows that every other column is refused.
- Logs: counts and error classes only (OPS-04).

## Validation
Round 5 (PM-51 B), on tip `aa9b43d` plus this draft:
- `make lint`: passed. Ruff, the format check, mypy (238 files), import-linter (4 contracts kept), tsc and ESLint.
- `make test`: passed in one run. pytest 3012 passed, none skipped. Docker was available, so every testcontainers test ran.
- Vitest 546 passed in 26 files. The build and the no-eval check passed.
- `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no issue.
- `make precommit`: passed.
- `.github/scripts/validate_pr.py`: passed, with this draft as the PR body, on base `62180cc`.
- Round 3 note: two web runs at a high machine load timed out in `scripts/eslint-config.test.mjs`. Rounds 4 and 5 had no timeout.

## Open risks
- Mark all read and the purge can lock the same old rows in different orders. PostgreSQL then ends one with a deadlock. `run_protected_write()` retries the mark, and the purge runs again in one hour.
- A Mark read that races the purge of a 90-day-old row can answer `204`. The row is gone after the purge, so no inbox shows it.
- Client-side stale-state cases in the inbox are best effort. The server access checks on every read (403 and 404) are the control.
- Packet 027 also edits the hourly timer in `api/src/pm/live/purge.py`. The packet that merges second keeps both calls.
- The `total` of a page counts every row of the filter, as My tasks does. A very large inbox makes each page count all its rows.

## Questions for David
- Generalising check of finding 2: `MyTasks`, `TaskDetail` and `Board` are not keyed by the role, and no test covers a role change on them. After a role change they show the old data until their focus reload answers. A role in the shared Screen key fixes this, but it also drops drafts and board text, which RT-03 protects. Options:
  - A. A small follow-up packet keys each of these screens by the role and keeps the drafts of a readable task (recommended).
  - B. Add the role to the shared Screen key, and accept the lost drafts on a role change.
  - C. Keep the current behaviour. The focus reload removes the data that the user can no longer read.

## Follow-ups
- `sessions-purge` still prints a traceback on a database failure. A later packet can give it the round 3 rule of `notifications-purge`.
- The API log level, a follow-up. Proposed wording for a later packet:
  - "Configure the API log level so INFO lines of `pm.*` loggers reach the container log, and test the purge count lines under the deployed settings."
- Packets 028 and 032: the end-to-end check of condition 2 on a connected browser inbox.
- Packet 032: call `reload()` on each poll and when the live connection returns. Reload the count on `notifications.changed`.
- ARCHITECTURE.md 4.3 item 4 and 10.2, proposed wording: "The notification routes are under `/api/v1/me/notifications`. The list, Mark read and Mark all read are `interactive`. The unread count is `background` (DEC-45.11)."
- ARCHITECTURE.md 5.5, proposed wording: "The API process deletes notifications older than 90 days at start-up and every hour. It publishes `notifications.changed` for each affected inbox (DEC-45.17, packet 031)."
- ADR-0008 "Context": the notification purge runs in the API until the worker exists (DEC-45.17).
- `CLAUDE.md`: add `notifications-purge` to the list of operator commands in a later docs packet.
