# Add status and comment notifications

**Spec file:** `docs/specs/088-status-comment-notifications.md`  
**Spec slug:** status-comment-notifications  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-22

## Problem statement

- NT-01 notifies the current eligible assignees of another person's workflow-state change or new comment. DEC-42.3 places these two notifications in Increment 3.
- Main writes assignment notifications only. A move and a comment write their activity rows, but nobody gets an inbox row.
- This packet is the build packet I3-08 of `docs/specs/065-increment-3-design.md`. DEC-52.16 approves that design and its build plan.
- Goal: the `STATUS` and `COMMENT` kinds, one writer `record_task_notifications()`, the recipient rules of spec 065 section c, the inbox labels and the live inbox event.
- Goal: the AT-84 comment case on project and team boards, and the inbox test of spec 065 section f, round 7.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| NT-01 | C | `docs/requirements/01-work-management.md` | A workflow-state change and a new comment notify the current eligible assignees. The actor is omitted. A comment edit notifies nobody |
| NT-02 | C | `docs/requirements/01-work-management.md` | The rows commit with the event. The (recipient, event) pair stays unique. No comment text is copied. The inbox rechecks access |
| DEC-42.3 | C | `docs/requirements/07-decision-register.md` | The status-change and comment parts of NT-01, in Increment 3 |
| RT-04 | C | `docs/requirements/01-work-management.md` | Each new row writes `notifications.changed` on the recipient's `user` topic |
| TK-03.P, ON-02, AC-17 | C | `docs/requirements/01-work-management.md`, `03-access-control.md` | Eligible means an enabled Contributor or administrator who can read the task now. An operational task needs membership of the responsible team |
| AC-21 | C | `docs/requirements/03-access-control.md` | Every row and count requires current task access. The reader of packet 031 does this already |
| AC-09, AC-27 rule 10 | C | `docs/requirements/03-access-control.md` | A hidden comment never reaches a reader through a notification. No row and no event holds comment text |
| AC-26 rule 4 | C | `docs/requirements/03-access-control.md` | Only stored assignees get a row. A person field is not an assignment |
| AC-27 rules 7 and 14, AC-18 | C | `docs/requirements/03-access-control.md` | AT-84 comment case: a board watcher without access gets no event. The new `access.changed` key stays inside the server |
| AC-29 rule 2 | C | `docs/requirements/03-access-control.md` | An inbox that loses a task through a project move gets `view.refetch` |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | Builds I3-08 of the approved plan. Its "New" statements are P, and this spec makes them exact |

Acceptance tests: AT-64 (comment part), AT-84 (comment case on project and team boards). NT-01 (status and comment parts) and NT-02 have no AT of their own.

## Scope

In scope:

- `NotificationKind.STATUS` and `NotificationKind.COMMENT`. `KINDS` maps `task.workflow_changed` and `task.comment_added` to them.
- `record_task_notifications()` in `api/src/pm/modules/notifications/service.py`. It serves the assignment, the move and the comment add.
- The recipient rule of spec 065 section c: the stored assignees joined with `eligible_assignees()`, minus the actor.
- The calls in `move_task()` and `add_comment()`, in the transaction of the event.
- The `to_state` field of an inbox item, from the event.
- The inbox labels in `web/src/Inbox.tsx`.
- Spec 065 section f, round 7: `from_project_id` in the `access.changed` payload of a project-link change, and its undo in `pm.live.affected`.
- Tests: pytest, Vitest and Playwright.

Out of scope / non-goals:

- Bulk actions (packet 087). Packet 087 already notifies a bulk replacement as an assignment. Bulk team changes notify nobody.
- Custom fields, the worker, e-mail and push. NT-01 excludes e-mail and push.
- Any migration. Spec 065 section i lists none for I3-08.
- Any new dependency. Any change to the requirement documents, the register or spec 065.

## Assumptions

- The `task.workflow_changed` activity row is the event of a status notification. The `task.comment_added` activity row is the event of a comment notification (spec 065 section c).
- `move_task()` is the only runtime writer of `task.workflow_changed`. The demo fixture and the scale loader write rows directly and notify nobody.
- A comment hide and unhide are not new comments. They notify nobody (NT-01: only a new comment notifies).

## Proposed behavior / API

### Public interface

- `pm.modules.notifications.enums.NotificationKind`: new values `status` and `comment`.
- `pm.modules.notifications.service`:
  - `record_task_notifications(connection, *, recipients, task_id, activity_id, events=None)`: inserts one row for each recipient in ID order with `ON CONFLICT DO NOTHING` on `uq_notification_recipient_event`. It returns the recipients of the new rows. With `events`, each new row writes `notifications.changed {user_id, task_id}`.
  - `record_assignment_notification()` keeps its signature and calls `record_task_notifications()`. The bulk code of packet 087 does not change.
  - `assignee_recipients(connection, actor_id, row)`: the stored assignees of the task that `eligible_assignees(project_id, team_id)` returns now, minus the actor.
  - `notify_assignees(connection, events, *, actor_id, row, activity_id)`: the two calls above.
- `pm.modules.tasks.service._apply_move()` returns the ID of the `task.workflow_changed` row. `move_task()` calls `notify_assignees()` after it.
- `pm.modules.comments.service.add_comment()` calls `notify_assignees()` after the activity row.
- `pm.modules.tasks.link.link_change()`: the payload gets `from_project_id`. `PAYLOAD_KEYS` of `access.changed` allows it.
- `pm.live.affected._Before.undo()`: a change with `task_id`, `from_project_id` and `team_id` restores the scope (`from_project_id`, `team_id`) of the task.

### Inputs / outputs

- `GET /api/v1/me/notifications`: each item gets `to_state`. It is the `to_state` of the activity details for a `status` row. It is null for the other kinds.
- `kind` can be `assignment`, `status` or `comment`.
- The web inbox shows:
  - "`<actor>` assigned you to `T-1042` `<title>`" (unchanged)
  - "`<actor>` moved `T-1042` to Blocked: `<title>`"
  - "`<actor>` commented on `T-1042` `<title>`".
- Error handling: no new error. A refused move or comment writes no row, because the rows are in the same transaction.

### Examples

```json
{"id": "...", "kind": "status", "to_state": "blocked", "created_at": "...", "read": false,
 "actor": {"id": "...", "name": "Owner"}, "task": {"id": "...", "display_id": "T-1042", "title": "Plan"}}
```

## Acceptance criteria

- AC1: A workflow-state change through `move_task()` writes one `status` notification for each current eligible assignee other than the actor, in the transaction of the change.
- AC2: A new comment writes one `comment` notification for each current eligible assignee other than the author, in the transaction of the comment. A comment edit, hide or unhide writes none.
- AC3: An assignee who cannot read the task now, a suspended assignee, an assignee with the Portfolio viewer role and a former member of the team of an operational task get no row. A refused move or comment writes no row.
- AC4: No notification row, inbox item or live event holds comment text. A hidden comment never reaches a reader through a notification.
- AC5: The inbox item of a `status` row names the destination state of its event. The web inbox shows the labels of the three kinds, with the task link.
- AC6: Each new row writes one `notifications.changed` event with the recipient and the task IDs only. B's open inbox shows a comment notification and the unread count without a reload (AT-64 comment part).
- AC7: An inbox with a status, a comment and an assignment notification of a task gets `view.refetch` after a move of the task to a project that the user cannot read. The refetch shows no row and no count.
- AC8: A board watcher without access to a restricted task gets no event about a comment on it, on the team board and on the project board. A granted watcher gets `column.changed {comments}` within about 1 second (AT-84 comment case).
- AC9: The (recipient, event) pair stays unique. A second write of the same event adds no row.

## Security considerations

- Auth/authz impact: recipients come from `eligible_assignees()`, the policy selector of packet 019. The inbox read keeps the access recheck of packet 031 (NT-02, AC-21). No new route.
- Input handling or injection risk: none. The new field `to_state` is a fixed workflow state from the activity row, validated against `WorkflowState`.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - No notification copies comment text (NT-02). The inbox schema forbids extra fields.
  - The new `from_project_id` key is in the internal `access.changed` event only. That event never becomes a frame (AC-27 rule 14).
  - The link undo closes a gap: an inbox that lost a task through a project move now gets `view.refetch`, so the client drops the stale rows (AC-29 rule 2).
- File system access impact: none.
- Network or external service impact: none. No e-mail and no push (NT-01).
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that `assignee_recipients()` filters on the task scope after the change, and that the actor is omitted.

## Edge cases

- An assignee leaves the team of an operational task. The status notification skips them. The stored assignment stays (spec 065 edge cases).
- Two moves give two rows. Each names its own destination state, not the current state.
- The actor is the only assignee. Nobody gets a row, and no event goes out.
- A user is assigned, comments and then moves the task. The user gets no row for the own comment or move.

## Test guidance

- AC1 -> `test_nt01_status_notifies_assignees_not_actor`
- AC2 -> `test_nt01_at64_comment_notifies_assignees_not_author`, `test_nt01_edit_hide_unhide_notify_nobody`
- AC3 -> `test_assignee_without_access_not_notified`, `test_operational_member_left_not_notified`, `test_ineligible_assignee_not_notified`, `test_refused_writes_notify_nobody`
- AC4 -> `test_hidden_comment_text_never_in_inbox`, `test_rt04_one_event_for_each_recipient`
- AC5 -> `test_status_label_uses_event_state`, Vitest "labels the status and comment kinds (NT-01, AT-64)"
- AC6 -> `test_rt04_one_event_for_each_recipient`, `test_at64_comment_reaches_open_inbox_live`, Playwright "comment and status notifications reach the open inbox of B live"
- AC7 -> `test_inbox_loses_rows_after_move_to_unreadable_project`, `test_inbox_loses_operational_task_attached_to_restricted`, `test_move_between_readable_projects_no_refetch`
- AC8 -> `test_at84_comment_team_board`, `test_at84_comment_project_board`, `test_at84_member_cannot_watch_restricted_board`, Playwright "a comment on a restricted task reaches only granted board watchers"
- AC9 -> `test_nt02_one_row_for_each_recipient_and_event`

## Decision log

- 2026-12-22: `record_assignment_notification()` stays as a thin call of `record_task_notifications()`. The bulk code of packet 087 then needs no change.
- 2026-12-22: the inbox item gets a nullable `to_state` field for every kind. The schema stays strict, and the client needs no kind-specific type.
- 2026-12-22: the round 7 link undo of spec 065 section f ships here, because its test is an I3-08 test and fails without it.
- 2026-12-22: no user row lock before the insert. The notification row has one foreign key to `user`, and `FOR KEY SHARE` locks do not conflict with each other.
