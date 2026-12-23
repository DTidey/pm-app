# Packet 088: status and comment notifications

## 2026-12-22: one writer, and no change to the bulk code

- Spec 065 section c asks for one writer, `record_task_notifications()`, for the move, the comment add and the assignment.
- Packet 087 calls `record_assignment_notification()` from `bulk.py`. The brief forbids changes to the bulk code.
- So `record_assignment_notification()` stays, with the same signature, and calls `record_task_notifications()`. Every insert goes through the one writer.
- The assignment callers keep their own `notifications.changed` events. The new callers pass `events`, so the writer adds one event for each new row.

## 2026-12-22: the recipient query

- `assignee_recipients()` joins `task_assignment` with `eligible_assignees(project_id, team_id)` of the locked task. A move and a comment do not change the scope, so the locked row is the scope after the change.
- `eligible_project_people()` returns `user.id` only, and the operational branch returns `user.id` and `user.name`. `with_only_columns(user.c.id)` gives one column for the IN subquery.
- No user row lock before the insert. Packet 041 locked users because `task_assignment` has two foreign keys to `user`. A notification row has one, and the rows are inserted in recipient ID order. `FOR KEY SHARE` locks do not conflict with each other, and no write takes a key lock on `user`.

## 2026-12-22: `to_state` on every inbox item

- Spec 065 section c takes the destination state from the event. The inbox query reads `activity.details ->> 'to_state'`.
- The item schema is strict (`extra="forbid"`), so the field is present on every item and null outside `status`. The client type stays one interface.

## 2026-12-22: the round 7 link undo ships here

- Spec 065 section f, round 7, adds `from_project_id` to the `access.changed` payload of a link and an undo in `pm.live.affected`. The test of that item is marked I3-08.
- Main did not have it. Before this packet, a project move to an unreadable project sent no `view.refetch` to the inbox. That affected assignment rows too.
- A sabotage run disabled the new undo branch. Both round 7 tests then failed, so the tests exercise the change.
- The undo restores the scope (`from_project_id`, `team_id`). A null `from_project_id` is the operational scope, which covers an attachment to a restricted project.

## 2026-12-22: hidden comments

- Section c names no rule for a hide beyond NT-02. A notification stores no text, and the inbox item has no text field.
- So a hide removes nothing from the inbox. The row stays as a pointer to the task, which the reader can still read. The tests check that the comment text never appears in a row, an item or an event.

## 2026-12-22: the tolerant reader test

- `test_inbox_tolerant.py` used `task.comment_added` as an action with no kind. This packet gives it a kind, so the test now uses `task.assignee_removed`, which never notifies.

## 2026-12-22: check results

- The first full pytest run found 2 inventory failures. `test_lock_inventory.py` lists the new lock site `record_task_notifications`, with the move, drop and comment add paths. Spec 035 names no notification site, so it does not change. `test_e2e_runner.py` forbids `.locator(`, so the inbox row helper uses `getByRole("listitem")`.
- The e2e run failed `live-team-board.spec.ts:55` with `428 preview_token_required` on its project-link step. Packet 081 wrote that step before packet 082 turned on deploy step 2 in the e2e stack. This packet does not touch that spec. The PR draft lists the fix as a follow-up.
- `make changelog-check` ran a plain `uv run`, which synced the shared `.venv`. It now points `pm_app.pth` at this worktree. The `.venv` is outside the allowed directories, so the packet run could not restore it.
