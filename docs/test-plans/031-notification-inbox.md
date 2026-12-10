# Test Plan: notification-inbox

Path: `docs/test-plans/031-notification-inbox.md`

Spec: `docs/specs/031-notification-inbox.md`

## What changed
- `api/src/pm/modules/notifications/`:
  - `inbox.py` (new): the list page and the unread count, in `actor_snapshot()`, joined to `visible_tasks()`
  - `marks.py` (new): Mark read and Mark all read, as protected writes, with `notifications.changed` for the actor
  - `purge.py` (new): the 90-day purge with the inbox events, and `run_notification_purge()` for the timer
  - `router.py`, `schemas.py`, `enums.py` (new): the four routes under `/api/v1/me/notifications`.
- `api/src/pm/policy/actions.py`: the action `inbox.use` (AC-21).
- `api/src/pm/live/purge.py`: the hourly timer calls `run_notification_purge()` once in each cycle.
- `api/src/pm/operator/__main__.py`: the command `notifications-purge`.
- `api/src/pm/db/migrations/versions/0008_notification_inbox.py` (new): `UPDATE (read_at)` and `DELETE` on `notification` for the runtime role.
- `web/src/`: `Inbox.tsx`, `InboxLink.tsx`, `useInbox.ts` and `notificationsApi.ts` (new), and changes to `App.tsx`, `route.ts`, `styles.css` and `testSupport.ts`.
- `e2e/tests/browser-state.ts`: `/inbox` joins the list of application paths.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`), with the access fixture (`world`). The API engine uses the runtime role `pm_runtime`.
- `inbox_support.add_notification()` writes an assignment activity row and its notification on the owner role, with a chosen age. So the tests control `created_at`.
- The late-commit tests hold a transaction open on the owner role. It runs `SELECT now()` first, which fixes its start time. Then other notifications commit and the client loads. Then the open transaction writes its notification and commits.
- The purge event tests start the packet 026 hub (`running_hub()`) on the runtime role. They read the `HubEvent` messages of the test receiver.
- The web tests run in Vitest with the stubbed API of `web/src/testSupport.ts`.

## Acceptance criteria and tests
| AC | Tests |
|---|---|
| AC1 | `test_inbox_api.py::test_list_newest_first`, `::test_labels_are_current`, `::test_unread_and_all_filters`, `::test_paging`, `::test_adversarial_cursors`, `::test_unread_paging_after_mark` |
| AC2 | `test_inbox_api.py::test_unread_count` |
| AC3 | `test_inbox_api.py::test_unreadable_task_hidden`, `::test_adversarial_task_became_unreadable`, `::test_viewer_and_signed_out`, `::test_administrator_reads_own_rows_only`, `test_read_snapshot_race.py::test_inbox_after_membership_loss`, `::test_suspended_in_window` (2 new cases), `::test_suspended_in_window_bad_cursor` (1 new case), `test_inbox_api.py::test_adversarial_revoked_cursor_anchor`, round 3: `test_read_snapshot_race.py::test_inbox_after_membership_loss` (2 cases, list and unread count) |
| AC4 | `test_inbox_api.py::test_mark_read`, `::test_adversarial_mark_read_not_found`, `::test_mark_read_needs_csrf`, `::test_mark_read_event` |
| AC5 | `test_inbox_api.py::test_mark_all_read`, `::test_adversarial_mark_all_read_races_new_row`, `::test_adversarial_concurrent_mark_all_read` |
| AC6 | `test_inbox_late_commit.py::test_late_commit_below_the_top_cutoff`, `::test_late_commit_below_the_bottom_cutoff`, `web/src/Inbox.test.tsx` "Mark all read reloads from the top and shows a late commit below the cutoff", "the reload reads pages until it holds the shown count", round 3: `Inbox.test.tsx` "a late commit below a full page shows once after the refresh and Load more" |
| AC7 | `test_database.py::test_alembic_upgrade_and_downgrade` (head is `0008`), `tests/test_workflow_docs.py::test_readme_grants_match_migrations` (the README grant list accepts the column grant), `test_inbox_migration.py::test_runtime_role_notification_privileges`, `::test_mark_read_as_runtime_role`, `::test_adversarial_other_columns_refused` (5 cases), `::test_downgrade_revokes`, `::test_page_uses_the_recipient_index` (2 cases), `test_task_detail_migration.py` (updated for revision 0008) |
| AC8 | `test_notification_purge.py::test_purge_boundary_as_runtime_role`, `::test_purge_exact_cutoff`, `::test_timer_runs_with_the_outbox_purge`, `::test_failed_run_logs_class_only`, `::test_operator_command`, `::test_purge_waits_for_an_access_change`, round 3: `tests/test_entrypoint.py::test_operator_commands[notifications-purge]`, `::test_every_operator_command_is_dispatched`, `test_notification_purge.py::test_operator_command_failure_prints_class_only` |
| AC9 | `test_notification_purge.py::test_purge_publishes_one_event_per_recipient`, `::test_adversarial_unreadable_rows_publish_nothing`, `::test_adversarial_rolled_back_purge`, `::test_adversarial_suspended_recipient` |
| AC10 | `web/src/Inbox.test.tsx` (list, filters, empty states, errors, Load more, Mark read, Mark all read, request order), `web/src/App.test.tsx` (the count link, the viewer cases, the refresh on opening, the 401), `web/src/route.test.ts` ("/inbox is the inbox"), round 2: `App.test.tsx` "a role change drops the rows of the open inbox before the new answer" and "a failed count read after a nonzero count shows the plain Inbox link", `Inbox.test.tsx` "a 404 on the last shown row reads again from the top and shows the next rows" and "an empty page with a next cursor shows Load more, not the empty state", round 3: `Inbox.test.tsx` "a 404 drops a pending filter load, so the revoked row does not come back", "a 403 on Mark read clears the rows before any new answer", "a 403 on Mark all read clears the rows", round 4: `Inbox.test.tsx` "Mark read in the Unread view removes the row and lowers the total", "a filter load that answers after a successful Mark read changes nothing", "the read after a successful Mark read carries no activity marker", `App.test.tsx` "a 403 on Mark read keeps the denial and sends no inbox read until /me answers", round 5: `App.test.tsx` "a list 403 clears the rows and the count until /me answers", "a count 403 clears the count and the open inbox rows until /me answers" |
| AC11 | `test_route_protection.py::test_every_api_route_is_protected`, `test_read_snapshot_inventory.py::test_every_read_route_uses_actor_snapshot`, `test_write_inventory.py::test_every_write_uses_the_helper`, `test_viewer_team_exposure.py`, `test_cursor_keys.py`, `test_authorize.py::test_inbox_use`, `test_inbox_api.py::test_only_assignment_notifies` |
| AC12 | Review of `README.md`, `CHANGELOG.md`, `log/changelog-2026-12-10.md`, this plan and the PR draft |

## Mapping to the acceptance tests in 06
- 06 names no acceptance test for the inbox read side. The tests verify NT-01, NT-02, NT-03 and AC-21 (C) directly.
- AT-80 (C): `test_only_assignment_notifies` shows that a self-assignment, a task edit and a state move add no notification. Only a new assignee other than the actor gets one. Main has no person field yet.
- AT-64 (C): packet 032 owns it. AC6 gives its refresh: a late commit appears in an open inbox after the refresh.

## Query plans (AC7)
- `test_page_uses_the_recipient_index` seeds 20,000 notifications. About 19,900 belong to one recipient. Set `INBOX_PRINT_PLANS=1` and run with `-s` to print the plans.
- The first page of the `all` filter on PostgreSQL 17.12:

```text
Limit  (cost=16.92..243.06 rows=51 width=168)
  ->  Nested Loop  (cost=16.92..66090.46 rows=14901 width=168)
        ->  Nested Loop  (cost=16.77..63576.02 rows=14901 width=136)
              ->  Nested Loop  (cost=16.49..57825.63 rows=14901 width=104)
                    Join Filter: (task.id = notification.task_id)
                    ->  Index Scan Backward using ix_notification_recipient on notification
                          Index Cond: (recipient_id = '<recipient>'::uuid)
```

- The `unread` filter adds `Filter: (read_at IS NULL)` to the same index scan. A cursor page adds `created_at <= <anchor>` to the index condition.
- No plan has a sort or a sequential scan of `notification`. So the existing index serves the page, and the packet adds no index.
- The `total` of a page counts every row of the filter. This is the same cost model as My tasks (POL-03).

## Test-first evidence
- The four routes, the migration and the purge do not exist on `62180cc`. So the new API tests cannot pass there. They were not run on `62180cc`.
- The inventory entries were added in the same step as the routes. A route without an entry fails the existing inventory tests by design (packets 018 and 039).
- `test_task_detail_migration.py` asserted the head grants of revision 0006 on `notification`. Migration `0008` changes them, so the test now asserts the 0006 part only and names `test_inbox_migration.py`.
- The first full `make test` run failed 3 tests. `test_database.py` expected head `0007`. The README grant check of `tests/test_workflow_docs.py` did not parse the column grant `UPDATE (read_at)`. Both tests now know revision `0008`.
- The first plan test used random data. Observed: it failed once and passed on the next run. A small inbox lets the planner use the other recipient index `uq_notification_recipient_event` with a sort. The test now seeds fixed data and checks a large inbox, which is the case that the index must serve.

## Round 2: red to green
Each new test ran on `f9e3083` before its fix:
- Finding 1, `test_adversarial_revoked_cursor_anchor`: red, the revoked anchor gave `200` and the forged cursor `400`. Green after `_after()` uses `own_visible()`.
- Finding 2, `App.test.tsx`, "a role change drops the rows of the open inbox before the new answer":
  - red: the task link of the old role stayed after the `/me` answer
  - green: the role joined the keys of `<Inbox>` and `<InboxLink>`.
- Finding 3, "a 404 on the last shown row reads again from the top and shows the next rows": red, the list stayed empty. Green after the reload from the top.
- Finding 3, "an empty page with a next cursor shows Load more, not the empty state": red, the empty state showed. Green after the empty state checks `next_cursor`.
- Finding 4, `test_page_uses_the_recipient_index`: red at import, because `page_statement()` did not exist. Green after `inbox_page()` builds its page through it. The deep cursor plan has `ROW(created_at, id) < ROW(<anchor>)` in the index condition of `ix_notification_recipient`, and no sort.
- Finding 5, `App.test.tsx`, "a failed count read after a nonzero count shows the plain Inbox link":
  - green on `f9e3083`: the code was right, and only the old test checked nothing.
  - red with a temporary mutation that keeps the old count on a failure. The mutation was then removed.

## Round 3: red to green
Each new or changed test ran on `3685f2a`, merged with `origin/main`, before its fix:
- Finding 1, `test_operator_commands[notifications-purge]` and `test_every_operator_command_is_dispatched`:
  - red: the entry point exited 64 for an unknown command
  - green: `notifications-purge` is in the `case` branch and in `COMMANDS`.
- Finding 2, "a 404 drops a pending filter load, so the revoked row does not come back":
  - red: the task link of the revoked row came back with the older answer
  - green: a `404` always calls `reload()`, which starts a new load generation.
- Finding 2, "a 403 on Mark read clears the rows before any new answer" and "a 403 on Mark all read clears the rows":
  - red: the old rows stayed, with only an alert
  - green: `denied()` clears the rows and calls `onAccessLost`.
- Finding 2 also changed the old test "Mark read of a row that is gone drops the row". Its stub now answers the new read without the removed row.
- Finding 3, `test_operator_command_failure_prints_class_only`:
  - red: the `OperationalError` with the marker text escaped the command
  - green: the command prints the error class only and exits 1.
- Finding 5, the rewritten "the reload reads pages until it holds the shown count" and the new full-page case:
  - green on `3685f2a`: the code was right, and only the fixture was wrong
  - red with a temporary mutation that keeps the old cursor after a refresh: the full-page case failed. The mutation was then removed.
- Finding 6, `test_inbox_after_membership_loss` (2 cases):
  - green on `3685f2a`: the code was right
  - red with a temporary mutation that makes `unread_count()` use the request actor: the unread-count case failed. The mutation was then removed.
- `scripts/eslint-config.test.mjs` timed out once at 5 seconds in a full Vitest run on the loaded machine. It passed when it ran again. This packet does not change it.

## Round 4 (PM-50 A): red to green
Each new test ran on `f4c3581` before its fix:
- Finding 1, the three new `Inbox.test.tsx` cases of round 4:
  - red: the row stayed in the Unread view, the old filter answer came back, and no second read went out
  - green: a successful Mark read calls `reload()`.
- Finding 1 also changed two older tests:
  - "Mark read marks the row and refreshes the count"
  - "a double click on Mark read sends one request". Their stubs now answer the new read with the row read.
- Finding 2, `App.test.tsx`, "a 403 on Mark read keeps the denial and sends no inbox read until /me answers":
  - red: the denial went away before the `/me` answer
  - green: the shell holds `inboxDenied` until a `/me` answer applies.
- Process deviation: the spec was committed after the code commits of round 1, and the history stays as it is.

## Round 5 (PM-51 B): red to green
Each new test ran on `eb062db` before its fix:
- `App.test.tsx`, "a list 403 clears the rows and the count until /me answers":
  - red: the shell got no report, so `/me` did not run again and the count stayed
  - green: `request()` in `useInbox.ts` sends every `403` to `denied()`.
- `App.test.tsx`, "a count 403 clears the count and the open inbox rows until /me answers":
  - red: the open inbox kept the row and its task label
  - green: `InboxLink` reports a `403` to the shell denial.
- The count test first answered the oldest count read with the `403`. `InboxLink` ignores a read that a newer read replaced, so the test now answers the newest read. It is red on `eb062db` in this form too.

## Adversarial cases
Beyond the spec edge cases (AGENTS.md rule 4):
- `test_adversarial_mark_read_not_found`: another user's notification ID, a missing ID and the ID of a row whose task became unreadable. All give the same `404` and change nothing.
- `test_adversarial_task_became_unreadable`: a membership loss hides the row and its count.
- `test_adversarial_mark_all_read_races_new_row`: Mark all read runs while a new notification is not committed. The new row stays unread.
- `test_adversarial_concurrent_mark_all_read`: two calls at the same time. Each row changes once, and one event goes out.
- `test_adversarial_revoked_cursor_anchor` (round 2): the anchor task becomes unreadable between two pages. The answer equals the answer of a forged cursor.
- `test_adversarial_cursors`: five bad cursors:
  - a cursor of the other filter
  - a forged ID
  - another user's row ID
  - a number in place of an ID
  - a malformed cursor.
- `test_adversarial_unreadable_rows_publish_nothing`, `test_adversarial_suspended_recipient` and `test_adversarial_rolled_back_purge`: the purge publishes no event for a recipient who saw no change, and none after a rollback.
- `test_adversarial_other_columns_refused`: the runtime role cannot update any other column, also together with `read_at`, and cannot truncate.
- Web, four cases:
  - a row repeated across pages shows once
  - a late answer of the old filter changes nothing
  - a Load more answer after a reload started is dropped
  - a double click sends one Mark read.

## Docker
- Every API test of this packet needs Docker (testcontainers). `make test` runs them. None is skipped when Docker is available.
