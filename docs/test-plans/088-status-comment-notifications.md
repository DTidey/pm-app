# Test Plan: status-comment-notifications

Path: `docs/test-plans/088-status-comment-notifications.md`

## What changed

- `api/src/pm/modules/notifications/enums.py`: the kinds `status` and `comment`.
- `api/src/pm/modules/notifications/service.py`: `record_task_notifications()`, `assignee_recipients()` and `notify_assignees()`.
- `api/src/pm/modules/notifications/inbox.py` and `schemas.py`: `KINDS` maps the two actions. The item gets `to_state`.
- `api/src/pm/modules/tasks/service.py`: `move_task()` notifies after the move.
- `api/src/pm/modules/comments/service.py`: `add_comment()` notifies after the activity row.
- `api/src/pm/modules/tasks/link.py`, `api/src/pm/live/outbox.py` and `api/src/pm/live/affected.py`: `from_project_id` in the `access.changed` payload of a project-link change, and its undo.
- `web/src/Inbox.tsx` and `web/src/notificationsApi.ts`: the labels of the three kinds.
- `e2e/playwright.config.ts`: the project `comment-notifications`.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-64 | Comment part: A comments and B's inbox and count update without a refresh | API, live | `test_task_notifications.py::test_at64_comment_reaches_open_inbox_live` |
| AT-64 | Comment part, in the browser | Playwright | `comment-notifications.spec.ts`, "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)" |
| AT-84 | Comment case, team board: no event for the watcher without a grant, also after a reconnect. The granted watcher gets a frame within about 1 second | Live | `test_live_board_comments.py::test_at84_comment_team_board` |
| AT-84 | Comment case, project board: add, edit, hide and unhide, with no text | Live | `test_live_board_comments.py::test_at84_comment_project_board` |
| AT-84 | Comment case, both boards, in the browser | Playwright | `comment-notifications.spec.ts`, "a comment on a restricted task reaches only granted board watchers (AT-84 comment case)" |

## NT-01 and NT-02 cases

| Case | Test |
|---|---|
| NT-01 status part: every current eligible assignee except the actor | `test_nt01_status_notifies_assignees_not_actor` |
| NT-01 comment part: the author is omitted | `test_nt01_at64_comment_notifies_assignees_not_author` |
| NT-01: a comment edit notifies nobody. A hide and an unhide notify nobody | `test_nt01_edit_hide_unhide_notify_nobody` |
| NT-02: no comment text in a row, an item or an event | `test_hidden_comment_text_never_in_inbox`, `test_rt04_one_event_for_each_recipient` |
| NT-02: the unique (recipient, event) pair | `test_nt02_one_row_for_each_recipient_and_event` |
| NT-02: the rows commit with the event | `test_refused_writes_notify_nobody` |
| RT-04: one `notifications.changed` for each new row, with IDs only | `test_rt04_one_event_for_each_recipient` |
| Spec 065 section c: the state comes from the event | `test_status_label_uses_event_state` |

## Recipient rules (TK-03.P, ON-02, AC-17, AC-18)

| Case | Test |
|---|---|
| An assignee who lost access to the project | `test_assignee_without_access_not_notified` |
| An assignee who left the team of an operational task. The assignment stays | `test_operational_member_left_not_notified` |
| A suspended assignee, an assignee downgraded to Portfolio viewer | `test_ineligible_assignee_not_notified` (2 cases) |

## Spec 065 section f, round 7 (New test I3-08)

| Case | Test |
|---|---|
| An inbox with a status, a comment and an assignment notification loses them after a move to an unreadable project | `test_inbox_loses_rows_after_move_to_unreadable_project` |
| An operational task attached to a restricted project | `test_inbox_loses_operational_task_attached_to_restricted` |
| A move between two readable projects: no `view.refetch` | `test_move_between_readable_projects_no_refetch` |

A sabotage run checked the round 7 tests. With the undo branch of `affected.py` disabled, the first two tests fail.

## Web (Vitest)

| Case | Test |
|---|---|
| The labels of the status, comment and assignment kinds, with the task link | `Inbox.test.tsx`, "labels the status and comment kinds (NT-01, AT-64)" |
| Each destination state has its label. An unnamed actor keeps the fallback name | `Inbox.test.tsx`, "a status row to %s names %s" (3 cases) |

## Adversarial cases

1. A refused move (stale revision) and a refused comment (Portfolio viewer) write no row: `test_refused_writes_notify_nobody`.
2. A suspended assignee and a downgraded assignee get no row: `test_ineligible_assignee_not_notified`.
3. A second write of the same event adds no row: `test_nt02_one_row_for_each_recipient_and_event`.
4. A member subscribes to the readable project board and the team board, and a restricted comment reaches neither: `test_at84_member_cannot_watch_restricted_board`.
5. A move between readable projects sends no purge control: `test_move_between_readable_projects_no_refetch`.

## Changed existing tests

- `inbox_support.ITEM_KEYS` gets `to_state`.
- `test_inbox_tolerant.py`: the unknown action is now `task.assignee_removed`, because `task.comment_added` has a kind.
- `test_outbox_events.py::test_payloads_hold_identifiers_only`: 10 events, because the move notifies the assignee.
- `test_project_link_access.py::test_link_events`: the `access.changed` payload holds `from_project_id`.
- Vitest fixtures of `InboxItem` get `to_state: null`.
- `test_lock_inventory.py`: the lock site `record_task_notifications` with the move, drop and comment add paths.

## Commands

- `make lint`, `make test`, `make security`, `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
