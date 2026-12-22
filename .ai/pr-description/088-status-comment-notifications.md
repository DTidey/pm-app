## Summary

- Spec: `docs/specs/088-status-comment-notifications.md`
- Test plan: `docs/test-plans/088-status-comment-notifications.md`
- PR draft: `.ai/pr-description/088-status-comment-notifications.md`
- Build packet I3-08 of spec 065, "Increment 3 design" (DEC-52.16).
- A workflow-state change and a new comment now notify the current eligible assignees, minus the actor (NT-01, DEC-42.3).
- The inbox shows "moved T-1042 to Blocked" and "commented on T-1042". The state comes from the event.
- No migration. No new dependency. The bulk code of packet 087 does not change.

## Changes

- `NotificationKind` gets `status` and `comment`. `KINDS` maps `task.workflow_changed` and `task.comment_added` to them.
- `record_task_notifications()` in `notifications/service.py` is the one writer. It inserts one row for each recipient in ID order, with `ON CONFLICT DO NOTHING` (NT-02). With `events`, each new row writes `notifications.changed {user_id, task_id}` (RT-04).
- `record_assignment_notification()` keeps its signature and calls the writer.
- `assignee_recipients()`: the stored assignees that `eligible_assignees()` returns for the task scope now, minus the actor (TK-03.P, ON-02, AC-17).
- `move_task()` and `add_comment()` call `notify_assignees()` in the transaction of the event. An edit, a hide and an unhide notify nobody.
- The inbox item gets `to_state`: the destination state of a `status` event, null for the other kinds.
- `web/src/Inbox.tsx`: the labels of the three kinds.
- Spec 065 section f, round 7: the `access.changed` payload of a project-link change holds `from_project_id`. `undo()` in `pm.live.affected` restores the old scope. An inbox that loses a task through a project move now gets `view.refetch` (AC-29 rule 2).
- `e2e/playwright.config.ts`: the project `comment-notifications`.

## Tests

- `api/tests/test_task_notifications.py` (new, 16 cases): NT-01 status and comment parts, the actor rule, edits and hides, recipients without access, suspended and downgraded assignees, a member who left the team, refused writes, the event state, the unique pair, the live events, AT-64 (comment part) and the round 7 inbox cases.
- `api/tests/test_live_board_comments.py` (new, 3 cases): AT-84 comment case on the team board and the project board.
- `web/src/Inbox.test.tsx`: the labels of the three kinds, and each destination state (4 cases).
- `e2e/tests/comment-notifications.spec.ts` (new, 2 cases): AT-64 comment part and AT-84 comment case in the browser.
- Changed: `inbox_support.ITEM_KEYS`, the unknown action of `test_inbox_tolerant.py`, the event count of `test_outbox_events.py` and the link payload of `test_project_link_access.py`.
- A sabotage run disabled the new undo branch. Both round 7 inbox tests failed.

Acceptance criteria:

- [x] AC1: A workflow-state change through `move_task()` writes one `status` notification for each current eligible assignee other than the actor, in the transaction of the change.
- [x] AC2: A new comment writes one `comment` notification for each current eligible assignee other than the author, in the transaction of the comment. A comment edit, hide or unhide writes none.
- [x] AC3: An assignee who cannot read the task now, a suspended assignee, an assignee with the Portfolio viewer role and a former member of the team of an operational task get no row. A refused move or comment writes no row.
- [x] AC4: No notification row, inbox item or live event holds comment text. A hidden comment never reaches a reader through a notification.
- [x] AC5: The inbox item of a `status` row names the destination state of its event. The web inbox shows the labels of the three kinds, with the task link.
- [x] AC6: Each new row writes one `notifications.changed` event with the recipient and the task IDs only. B's open inbox shows a comment notification and the unread count without a reload (AT-64 comment part).
- [x] AC7: An inbox with a status, a comment and an assignment notification of a task gets `view.refetch` after a move of the task to a project that the user cannot read. The refetch shows no row and no count.
- [x] AC8: A board watcher without access to a restricted task gets no event about a comment on it, on the team board and on the project board. A granted watcher gets `column.changed {comments}` within about 1 second (AT-84 comment case).
- [x] AC9: The (recipient, event) pair stays unique. A second write of the same event adds no row.

## Items for the approver

- Security review disposition: reviewed. Recipients come from the policy selector `eligible_assignees()`. The inbox keeps its access recheck. No row, item or event holds comment text. The new `from_project_id` key stays in the internal `access.changed` event (AC-27 rule 14).
- The round 7 link undo of spec 065 section f ships in this packet. Its test is an I3-08 test. It also fixes the same gap for assignment rows.
- A hide does not remove a comment notification. The row holds no text, and the task stays readable. Section c names no other rule.
- The inbox item has a new field `to_state` on every kind. A client before this packet ignores it.

## Not in this PR (Follow-ups)

- `e2e/tests/live-team-board.spec.ts` (packet 081) posts a project link without `preview_token`. The e2e stack runs deploy step 2 since packet 082, so that step gets `428`. Packets 081 and 082 merged separately. The fix is to send the token of `project-link-options`, as `purge-invalidation.spec.ts` does.
- Spec 065 and ARCHITECTURE.md 5.1 can name the `to_state` field of the inbox item and the `from_project_id` key of `access.changed`. The later docs packet I3-00 can record them.
- A person field holder gets no notification by construction (AC-26 rule 4). A test with a person field value can come with the field screens.

## Checks

- `make lint`: passed (ruff, ruff format, mypy, import-linter, tsc, ESLint).
- `make test`, pytest: 4900 passed and 2 failed in the first full run. The 2 failures were inventory checks of this packet: the lock site of the renamed writer and a `.locator(` in the new e2e spec. Both are fixed, and both test files pass (160 passed).
- `make test`, Vitest: 1320 passed, 4 expected fail and 1 failed under host load. `scripts/eslint-config.test.mjs` timed out at 5 s during the parallel pytest and e2e runs. It passed alone (6 passed). The web build and the no-eval check passed.
- `make security`: passed (Bandit, pip-audit, npm audit in web/ and e2e/).
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 116 passed, 11 skipped and 1 failed. Both new cases passed. The failure is `live-team-board.spec.ts:55`: its project-link step gets `428 preview_token_required`. This packet did not cause it (see Follow-ups). After the selector fix, a run of the project `comment-notifications` alone: 6 passed.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.

Open risks: none known beyond the follow-ups.

Generated with [Claude Code](https://claude.com/claude-code)
