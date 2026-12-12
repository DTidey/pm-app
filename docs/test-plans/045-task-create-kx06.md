# Test Plan: task-create-kx06

Path: `docs/test-plans/045-task-create-kx06.md`

## What changed
- `POST /api/v1/tasks` takes `assignee_ids`. The create checks each person with the rule of the assignee add, after the create authority. It saves the task, the assignments, the activity, the notifications and the events in one transaction.
- The per-assignment effects and the `user` row lock moved from `assignees.py` to the new `assignment.py`. The assignee add and the create share them.
- The Create task form on the project board has an assignee picker and a "Before you save" section with the owner, team and visibility notes. Create waits for the notes.
- Two existing tests now patch `pm.modules.tasks.assignment` instead of `pm.modules.tasks.assignees`, because the patched calls moved there:
  - `test_add_is_atomic` (`api/tests/test_task_assignees_api.py`)
  - `test_assignee_add_failure_after_insert_releases_user_locks` (`api/tests/test_lock_order_board.py`).
- The web tests that open the form spread the new helper `taskFormRoutes()` (`web/src/testSupport.ts`) into their handlers. It answers the project read and the people read.

## Acceptance tests (06)
- Acceptance tests:
  - AT-05 (C): several equal assignees on a new task (`test_create_with_several_assignees`).
  - AT-13 (C): a new task starts in To Do and can have no assignee (`test_create_without_assignees_unchanged`, `test_create_with_one_assignee`).
  - AT-16 (C): assignment and team membership do not open a restricted project (`test_create_ineligible_assignee[stranger]`, `test_create_assignment_gives_no_access`, the restricted notes test).
  - AT-31 (C / P), the Increment 2 part (DEC-47.7): the new controls are labelled native controls with named buttons (AC10 tests). Packet 033 runs the manual keyboard, pointer and screen-reader sessions.
  - AT-106 (C, AC-28): lock-order evidence for the create with assignees (`test_create_with_assignees`, `test_create_with_assignee_against_member_removal`).

## Acceptance criteria coverage
API tests (`api/tests/test_task_create_assignees_api.py`, PostgreSQL 17 in testcontainers):
- AC1:
  - `test_create_without_assignees_unchanged` (omitted, empty)
  - `test_create_with_one_assignee`
  - `test_create_with_several_assignees`
- AC2:
  - `test_create_ineligible_assignee` (missing, suspended, viewer, outsider, stranger)
  - `test_create_operational_assignee_rule` (contributor 201, admin 422, stranger 422)
  - `test_create_assignee_check_after_authority` (viewer 403, non-member 403, retired team 422)
- AC3:
  - `test_create_assignee_list_validation` (duplicate, too many, not a uuid)
- AC4:
  - `test_create_assignee_activity_and_notifications`
  - `test_create_self_assignment`
  - `test_create_with_assignees_events`
  - Review round 2: the order tests send the IDs in descending order and assert ascending order.

Lock-order tests (PostgreSQL 17 in testcontainers, `pgrowlocks` recorder of packet 035):
- AC5:
  - `test_create_with_assignees` in `api/tests/test_lock_order_board.py` (actor-lower-id, actor-higher-id, several, self)
  - `test_create_ineligible_assignee_locks_no_user` in the same file
  - the unchanged `test_create_project_task` and `test_create_operational_task` in the same file
  - `test_every_lock_site_is_listed` in `api/tests/test_lock_inventory.py`
  - `test_every_path_has_tests` in `api/tests/test_lock_inventory.py`
- AC6:
  - `test_create_with_assignee_against_member_removal` (create first, removal first) in `api/tests/test_lock_order_assignees.py`
  - The test uses holds and `pg_blocking_pids()`, no sleeps. The retry spy of packet 035 sees every database error.

Web tests (Vitest, `web/src/TaskFormAssignees.test.tsx` unless named):
- AC7:
  - "the picker adds and removes people, and the body names the chosen ones" (two pages)
  - "a chosen person missing from the reloaded list is dropped"
  - "a removed person stays removed after a failed reload" (review round 2)
  - "a not-found reload clears every chosen person" (review round 2)
  - "a not-found project read clears the people when the people reload fails" (review round 3)
  - "a not-found project read clears the people while the people reload is pending" (review round 3)
  - "a failed people list still allows a create without assignees"
  - the packet 013 tests in `TaskForm.test.tsx`: a body with no chosen person has no `assignee_ids`
- AC8:
  - "the notes of an organisation project follow the chosen team"
  - "the notes of a restricted project say who reads the task"
  - "Create stays disabled until the notes load, and Try again reloads them"
- AC9:
  - "invalid_reference reloads the people and keeps the eligible choice"
  - "a validation message at assignee_ids shows at the picker"
  - "invalid_reference reloads the team list without the old team" in `TaskForm.test.tsx`
  - "a queued create does not send a person that a reload removed" (review round 3)
  - "a queued create sends nothing when the notes changed" (review round 3)
- AC10: the role and label queries of the tests above find these controls:
  - the group "Assignees (optional)" and the select "Add assignee"
  - the buttons "Add", "Remove <name>" and "Try again"
  - the region "Before you save".
- AC11: review of `CHANGELOG.md`, `log/changelog-2026-12-12.md`, this plan and the PR draft. `.github/scripts/validate_pr.py` on the PR draft.

## Edge cases
- From spec:
  - Self-assignment: `test_create_self_assignment`, `test_create_with_assignees[self]`.
  - Empty list: `test_create_without_assignees_unchanged[empty]`.
  - Duplicate ID: `test_create_assignee_list_validation[duplicate]`.
  - A person who becomes ineligible while the form is open: "invalid_reference reloads the people and keeps the eligible choice".
  - A person without a name: "Unnamed user" in the picker test.
  - A team change keeps the chosen people and changes the team note: the organisation notes test.
- Additional adversarial cases:
  - `test_create_mixed_list_is_all_or_nothing`: one eligible and one ineligible person. No task, no row, no event.
  - `test_create_operational_admin_names_self`: an administrator can create operational work for Platform, but is no eligible operational assignee as a non-member, also for themself (AC-17).
  - `test_create_failure_after_assignments_keeps_nothing`: a failure after the assignment rows and the first notification rolls back every row and writes no outbox row.
  - `test_create_assignment_gives_no_access`: a person assigned at creation through a named grant cannot read the task after the grant goes. The stored assignment stays (DEC-10).
  - `test_create_ineligible_assignee_locks_no_user`: a refused create takes no column and no `user` lock.

## Notes
- Flaky risks: the concurrency test waits for a lock wait with a 50 ms poll, at most 10 seconds, as packet 041 does. The holds have a 10 second limit.
- Determinism considerations: the people and the notifications come in ID order. The web tests use the fetch stub of packet 013, with no timers.

## Review round 2
- Finding 1: the form keeps only people that the last successful list confirmed. Two new Vitest cases cover a failed reload after a removal and a `404` reload.
- Finding 2: the notes state the full AC-15, AC-17, LIF-03, AC-02, AC-03 and AC-04 conditions. The two notes tests assert the new text.
- Finding 3: the order tests send the IDs in descending order.
- Finding 4: each test of a mapping has its own bullet.

## Review round 3
- Finding 1: two new Vitest cases cover a project read with `404` while the people reload fails or is still pending.
- Finding 2: two new Vitest cases hold the board queue with a Refresh. A people reload or a project reload then changes the form while the create waits.
- Finding 3: the organisation notes test asserts the new owner note.
- All four new cases fail against the round 2 version of `TaskForm.tsx`. They pass against the round 3 version.

