# Packet 087: the bulk actions API (I3-09)

## 2026-12-22: choices inside spec 065, sections c, e, g, i and j

- Migration number: spec 065 lists `0012` for I3-09. Main holds `0012_field_definition` (packet 084) at base `2349e10`, so the `0005` rule gives `0013`. The content is exactly the `0012` row: one action in `ck_activity_action`, no grant. David approved the migration inside this packet (PM-263 A). It ran on test databases only.
- No conflict between spec 065 and main stopped the packet. Each rule of section e maps to existing code:
  - `run_protected_write()` and `bump_disclosure_revision()`
  - the single team write: `_apply()` and `_live_events()` in `edit.py`
  - the assignee writes: `_touch()`, `_assignee_events()` and `lock_users()`
  - the departure events of packet 081.
- Refusal body: spec 065 says that the error names the position and a reason class. The body lists every failed position, not only the first. The I3-10 screen can then mark every bad card at once. A list discloses nothing more than one item.
- Unchanged tasks: a task without X, or a task already in the destination team, stays as it is and does not fail. The single writes behave the same way: a remove of a non-assignee and a `PATCH` with the current team change nothing. Its `change_revision` still must match, so BK-02 "revision for every selected task" holds.
- Destination team: checked once for the request, with the `422 invalid_reference` of the single team write. A per-item class adds nothing, because the team is the same for every task.
- Role check first: a Portfolio viewer gets `403` before any task read, as the task create does. Otherwise a viewer can learn which selected IDs exist.
- Columns: spec 065 says "every affected board column, on both boards". The batch locks every column of the old and the new team boards in one sorted list. The single team write locks only the four columns of the new board. The project board rank does not change, so no project column is locked.
- Rank order: the changed tasks reach the bottom of the new column in task ID order (UUIDv7, creation order).
- `access.changed` payload: `{"kind": "task.team_changed", "tasks": [...]}`. Each record has exactly `task_id`, `project_id`, `from_team_id` and `to_team_id`. `admissible()` checks the record keys, and `_json()` converts the UUIDs inside the records. `inboxes_affected()` undoes each record as it undoes a single scope change. `team_boards_affected()` needs no change: it does not undo task moves, and the departure frames cover them.
- Rollback: an image before this packet reads the `tasks` payload as a change with no known key, so its inbox examination skips it. The hub logs a dropped `access.changed` there, which never becomes a frame anyway.
- Timeouts: spec 065 section g asks for a `timeouts` argument of `run_protected_write()`. The bulk write sets `lock_timeout` 2 s and `statement_timeout` 30 s before the first lock. `Timeouts` holds the two values and accepts only digits and a unit. The CF-10 job of I3-19 can add the idle setting when it needs it.
- Notification kind: `KINDS` maps `task.assignee_replaced` to `assignment` (spec 065 section c). Without it the tolerant reader of packet 077 hides the new rows.
- Activity text: the task page shows "Replaced X with Y as an assignee." The other assignee entries use the same sentence form.
- Inventories: the head test of packet 084 (`test_field_migration.py::test_single_head`) now checks one head only, and the new migration test checks `0013` on `0012`.

## 2026-12-22: self-review before the final checks

- Defect found: a replacement with an `add_user_id` that names no user was planned as "remove X only". The plan read the person first and took a missing person as "no Y". Now a missing Y is `invalid`, the class of an ineligible Y. `test_replacement_missing_person` covers it.
- The write result no longer reads the tasks again after the change. Each changed task raised `change_revision` by exactly 1 under its row lock, so the result adds 1 to the locked value. A second read can miss a task whose visibility changed in the batch.
- A `statement_timeout` (SQLSTATE 57014) is not retryable in `run_protected_write()`, so it gives a `500`. Spec 065 asks for retries of deadlocks and lock timeouts only. A 100-task batch takes far less than 30 seconds.

## 2026-12-22: review round 2 (Claude Sonnet review of `a489b1e`, APPROVE WITH NITS)

- Rebase: the branch is now on `origin/main` `6e55562` (packet 086). The 3 conflicts in `activity/enums.py`, `reading.py` and `schemas.py` kept both sides. Main dropped `RESERVED_ACTIONS`. The model now derives `ck_activity_action` from `ActivityAction`. `test_actions_match_the_enum` checks that the actions of migration `0013` equal the enum. `down_revision` stays `0012`, the head of main.
- Missing tests, now added:
  - the replacement `denied` branch, and the replacement `not_found` and viewer cases
  - a hidden destination team, and a Closed project for both actions
  - the outstanding item of a project task
  - a failure after the first task UPDATE
  - a replacement against a single assignee add.
- Replacement and AC-17: a non-member cannot read an operational task of another team. The replacement then gives `not_found`, not `denied`, so the answer does not show that the task exists. AC-17 `denied` exists only for the destination of a team change.
- Hidden destination team: `visible_teams()` hides only retired teams from a non-administrator. So the hidden case is the retired Legacy team for the owner. The administrator sees Legacy and still gets the same `422`.
- Partial failure: the test makes `record_task_activity()` raise for the second task. The first task UPDATE already ran. Nothing commits: no task row, revision, activity, notification or outbox row changes.
- Spec gap: an administrator also gets `denied` for a task of a Closed project. `_task_move()` checks `open_for_task_work` for every role. `retire_team()` counts that task as outstanding. So the team cannot retire. This packet changes no behaviour. The PR draft lists three options.
- Statement timeout: SQLSTATE 57014 is not in `RETRYABLE_SQLSTATES`, so it gives `500`. Follow-up in the PR draft.
- `Timeouts`: `test_timeouts_refuse_other_text` covers the duration literal check.
