# Add the bulk actions API

**Spec file:** `docs/specs/087-bulk-actions-api.md`  
**Spec slug:** bulk-actions-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-22

## Problem statement

- BK-01 and BK-02 allow bulk actions on selected tasks. DEC-52.5 places two of them in Increment 3: the assignee replacement and the responsible-team change.
- DEC-41.1 makes the reassignment of outstanding work a precondition of team retirement. Main has no bulk tool, so a team with outstanding work cannot retire.
- This packet is the build packet I3-09 of `docs/specs/065-increment-3-design.md`. DEC-52.16 approves that design and its build plan. Spec 065 marks I3-09 as risky.
- Goal: the bulk preview and bulk write routes, the one-transaction rules of spec 065 section e, the outstanding-tasks route and migration `0013`.
- The select mode, the dialog and the retirement checklist screen come with I3-10.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| BK-01 | C | `docs/requirements/01-work-management.md` | At most 100 explicit task IDs, never a filter. The preview shows the action, the count and the resulting team or assignees |
| BK-02 | C | `docs/requirements/01-work-management.md` | Every selected task is checked in one transaction. One stale, denied or invalid item changes nothing. One activity entry for each changed task. Non-disclosing errors |
| DEC-52.5 | C | `docs/requirements/07-decision-register.md` | The assignee replacement and the responsible-team change. No bulk archive |
| DEC-52.6 | C | `docs/requirements/07-decision-register.md` | Replace person X with person Y, or remove X. The other assignees stay |
| DEC-52.7 | C | `docs/requirements/07-decision-register.md` | The write compares the `change_revision` of each task with the preview |
| DEC-41.1 | C | `docs/requirements/07-decision-register.md` | The outstanding-tasks route feeds the retirement checklist. `409 team_has_outstanding_work` stays |
| Section 5.1, team retirement | C | `docs/requirements/01-work-management.md` | The bulk team change moves outstanding work. Done tasks stay with the retired team |
| ACT-01 | C | `docs/requirements/01-work-management.md` | The new action `task.assignee_replaced`, read as "replaced X with Y" |
| NT-01, NT-02 | C | `docs/requirements/01-work-management.md` | The added person gets an assignment notification, anchored on the replacement entry. The actor gets none |
| AC-08, AC-17 | C | `docs/requirements/03-access-control.md` | The rules of the single team write and the single assignee writes, for each task |
| AC-19, LIF-03 | C | `docs/requirements/03-access-control.md`, `01-work-management.md` | The bulk rows of LIF-03: no change of an archived task or of a task in a Closed or archived project |
| AC-25 rule 20 | C | `docs/requirements/03-access-control.md` | A bulk team change counts as a single change: one increment of the disclosure revision for the batch |
| AC-27 rule 12, AC-29 rule 2 | C | `docs/requirements/03-access-control.md` | `task.left_board` and `column.changed` for each task, and one `access.changed` with a scope record for each task |
| AC-28 rule 7, DEC-29.4 | C | `docs/requirements/03-access-control.md`, `07-decision-register.md` | The checks and the writes in one protected write, in the lock order |
| DEC-43 | C | `docs/requirements/07-decision-register.md` | A retired team is not a destination |
| DEC-45.9 | C | `docs/requirements/07-decision-register.md` | Each changed task raises `change_revision` under its row lock |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | Builds I3-09 of the approved plan. Its "New" statements are P, and this spec makes them exact |

Acceptance tests: AT-106 (the bulk team change, DEC-47.2), the BK-01 and BK-02 cases, and the AC-19 and LIF-03 bulk rows.

## Scope

In scope:

- Migration `0013` with exactly the content of the `0012` row of spec 065 section i.
- `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk` for the two actions.
- The transaction of spec 065 section e, steps 1 to 9, with the `timeouts` of section g.
- `GET /api/v1/teams/{team_id}/outstanding-tasks`.
- The activity entry `task.assignee_replaced`, its reader entry and its text on the task page.
- The inbox kind of the replacement notification.
- Tests for every route, rule, refusal, AT and BK case, lock order and live frame, and the migration test.

Out of scope / non-goals:

- I3-10: the select mode, Checkbox, Dialog, the retirement checklist screen and the handover flags of DEC-52.9.
- I3-08: the status and comment notification kinds.
- Bulk archive (Increment 4, DEC-52.5). Custom field work. The worker.
- Any new dependency. Any change to the requirement documents, the register or spec 065.

## Assumptions

- Spec 065 proposes `0012` for this migration. Revision numbers follow the merge order (the `0005` rule). Main holds `0012_field_definition` (packet 084) at base `2349e10`, so this packet adds `0013`. David approved the migration inside this packet (PM-263 A).
- The migration is applied to test databases only, never to a shared database.

## Proposed behavior / API

### Data (migration `0013`)

- `ck_activity_action` adds `task.assignee_replaced`. Nothing else changes.
- No grant: revision `0004` grants `SELECT, INSERT` on `activity` to the runtime role.
- The downgrade restores the older check as `NOT VALID`, so the rows of the new action stay.

### Request bodies

- Both routes take one of two bodies, chosen by `action`:
  - `{"action": "replace_assignee", "task_ids": [...], "remove_user_id": X, "add_user_id": Y}`. `add_user_id` is optional. Without it, the action removes X.
  - `{"action": "change_team", "task_ids": [...], "team_id": T}`.
- `task_ids` holds 1 to 100 IDs, with no duplicate (BK-01).
- The write also takes `change_revisions`: one revision for each ID, in the same order (DEC-52.7).
- These bodies get `422` with the validation body:
  - more than 100 IDs, a duplicate or no ID
  - an unknown key, for example a filter, or an unknown action
  - `add_user_id` equal to `remove_user_id`
  - revisions that do not match the IDs.

### Answer

- Both routes answer `BulkResult`: `action`, `count`, `changed_count` and `items` in request order.
- Each item holds `task_id`, `display_id`, `change_revision`, `changed`, the resulting `team` and the resulting `assignees`.
- The preview gives the revisions before the change. The write gives the revisions after it.
- `changed: false` marks a task that the action leaves as it is. Examples: a task already in the team, or a task without X.

### Authority and checks

- The role check comes first. A Portfolio viewer gets `403` before any task check.
- A team change needs a destination team that the actor can see and that is not retired (DEC-43). Any other team gets the `422 invalid_reference` of the single team write.
- Each selected task, with the fresh actor:
  - a task that the actor cannot read now, or a missing task: `not_found`
  - a team change: the rule of the single team write (AC-08, AC-17, LIF-03). A failure is `denied`
  - a replacement: the rule of the assignee add and remove (AC-08, LIF-03). A failure is `denied`
  - a replacement where X is an assignee and Y is not: Y must be an eligible assignee of that task now (TK-03.P, AC-17). A failure is `invalid`. A Y that does not exist is `invalid` too.
- One failed item gives `422 bulk_rejected` with every failed position and its class. Positions count from 0 in `task_ids`.
- After the checks, the write compares each `change_revision` with the request. One difference gives `409 bulk_stale` with the stale positions.
- The body never names a task, a project or a team. A hidden task and a missing task get the same class.

### Replacement rules (DEC-52.6, NT-01)

- A task with X and without Y: X leaves, Y joins. One `task.assignee_replaced` entry with `removed_user_id` and `added_user_id`.
- Y gets an assignment notification anchored on that entry, unless Y is the actor (NT-01).
- A task with X and Y, or a request without Y: X leaves. One `task.assignee_removed` entry. No notification.
- A task without X does not change.
- Each changed task raises `change_revision` and sets `updated_at` and `updated_by`, as the single assignee writes do.

### Team change rules (spec 065 section e)

- Each changed task gets the values of the single team write: `team_id`, a new `team_board_rank`, and `detail_revision`, `scope_revision` and `change_revision` each raised by 1.
- The card goes to the bottom of its current column on the new team board (KX-04, DEC-42.4). The tasks of one batch go in task ID order.
- One `task.team_changed` entry for each changed task.
- One increment of `disclosure_revision` for the batch, only when a task changed (AC-25 rule 20).

### Transaction and lock order (DEC-29.4)

- The write is one `run_protected_write()` transaction. Before its first lock it runs `SET LOCAL lock_timeout = '2s'` and `SET LOCAL statement_timeout = '30s'` (spec 065 section g). A new `timeouts` argument of the helper does this.
- Lock order:
  1. `disclosure_revision`: `FOR UPDATE` for a team change, `FOR SHARE` for a replacement
  2. the projects of the selected tasks, `FOR SHARE`, in ID order
  3. a team change: every column of the old and the new team boards, in one sorted list
  4. the selected task rows, `FOR NO KEY UPDATE`, in ID order, before any `UPDATE`
  5. a replacement: the actor and Y `user` rows, then the assignment rows.
- A deadlock or a lock timeout retries at most 3 times, then answers `503 write_conflict_retry`. Nothing commits.

### Live events

- A team change: for each changed task, `task.left_board` on the old team board, then `column.changed` and `task.changed` with the old team. Then one `access.changed`.
- The `access.changed` payload is `{"kind": "task.team_changed", "tasks": [...]}`. Each record holds `task_id`, `project_id`, `from_team_id` and `to_team_id`.
- `inboxes_affected()` reads every record, so the inbox purge accounts for every changed task.
- The outbox collector and the hub accept a record with exactly these four keys only.
- A replacement: for each changed task, `column.changed` and `task.changed` with the change `detail`, then `notifications.changed` for Y when Y got a notification.

### Outstanding tasks

- `GET /api/v1/teams/{team_id}/outstanding-tasks?limit=&cursor=`. Administrators only (`team.manage`).
- It lists the tasks of the team that are not Done and not archived, in task ID order, with `total` and `next_cursor`.
- It does not list a task of a Closed or archived project (revised 2026-12-22, packet 089). `retire_team()` uses the same rule, so such a task does not block the retirement. It keeps the retired team.
- Each item holds `id`, `display_id`, `title`, `status`, `project` and `change_revision`.
- A non-administrator gets `403`. A missing team gets `404`. A bad cursor gets `400`.

### Errors

| Status | Type | When |
|---|---|---|
| 403 | `forbidden` | The actor is a Portfolio viewer, or the CSRF check failed |
| 409 | `bulk_stale` | A `change_revision` differs from the request |
| 422 | validation body | The body breaks a rule of "Request bodies" |
| 422 | `invalid_reference` | The destination team is missing, hidden or retired |
| 422 | `bulk_rejected` | An item is `not_found`, `denied` or `invalid` |
| 503 | `write_conflict_retry` | Lock timeouts or deadlocks on every attempt |

## Acceptance criteria

- AC1: The preview answers the action, the count, the resulting team or assignees and the `change_revision` of each task. The items are in request order and come from one snapshot. It changes no row, no revision and no outbox row.
- AC2: A bulk team change of three tasks commits in one transaction. Each task gets the revisions of the single team write, one activity entry and its live events. The disclosure revision rises once, and one `access.changed` holds a scope record for each task. A `PATCH` with an `If-Match` from before the batch gets `409 revision_conflict`.
- AC3: The BK-01 limits and the BK-02 refusals hold. More than 100 IDs, duplicates and other bad bodies get `422`. A hidden, missing, denied or invalid item gets `422 bulk_rejected`. A stale item gets `409 bulk_stale`. A retired or missing destination gets `422 invalid_reference`. A viewer gets `403`. In each case nothing changes.
- AC4: A replacement follows DEC-52.6 and NT-01. Each changed task gets one entry. Y gets an assignment notification anchored on the `task.assignee_replaced` entry, and the inbox shows it. Y already assigned, no Y and Y as the actor give no notification. The task page shows "Replaced X with Y".
- AC5: The outstanding-tasks route lists the outstanding tasks of a team, for administrators only, with a cursor. The bulk team change of those tasks lets the retirement pass.
- AC6: AT-106: the bulk team change of three tasks runs against a grant removal and a downgrade to Portfolio viewer, in both orders. Revocation first: the batch is refused and nothing commits. Write first: the change stays and the next request is denied.
- AC7: The write takes its locks in the DEC-29.4 order with no upgrade. A concurrent move and a concurrent batch neither deadlock nor retry. The timeouts come before the first lock, and a held disclosure lock gives `503` with no change.
- AC8: The live frames of a bulk team change reach only recipients that can read the task now or in its old scope. The inbox examination reads every scope record of the batch.
- AC9: Migration `0013` adds `task.assignee_replaced` to `ck_activity_action`, with no grant. Its downgrade keeps the rows of the new action. Alembic has one head, `0013` on `0012`.

## Security considerations

- Auth/authz impact:
  - two new write routes and one new read route
  - every write checks the actor, the role and each task inside its transaction (AC-28 rule 7)
  - the outstanding-tasks route is for administrators only.
- Input handling or injection risk:
  - the body holds IDs and two enum values only, with at most 100 IDs
  - the timeout values are constants. The helper accepts only digits and a unit.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - the refusal names positions and classes only, never a hidden task, project or team
  - a hidden task and a missing task get the same class (AC-27 rule 4 principle)
  - each live frame has its check before send (AC-27 rule 12)
  - the scope records of `access.changed` hold IDs only, and the hub never sends that event to a client (AC-27 rule 14).
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Denial of service: at most 100 tasks, and a 30-second statement limit.

## Edge cases

- A task moves to Done after the preview. Its `change_revision` rose, so the batch gets `bulk_stale` and nothing changes.
- A replacement selects a task without X. That task does not change, and its revision still must match.
- A team change selects a task already in the destination team. That task does not change. If no task changes, the disclosure revision does not rise.
- Y already is an assignee of one task. That task gets `task.assignee_removed` for X only, and Y gets no notification for it.
- The actor is Y. The replacement entry is written, with no notification (NT-01).

## Test guidance

- AC1 -> `api/tests/test_bulk_api.py`: `test_preview_team_change_changes_nothing`, `test_preview_replacement_shows_assignees`.
- AC2 -> `test_team_change_of_three_tasks`, `test_team_change_cards_at_bottom`, `test_patch_after_batch_conflicts`, `test_team_change_of_unchanged_task`.
- AC3 -> `test_bk01_body_refused`, `test_bk01_hundred_ids`, `test_bk02_last_of_hundred_hidden`, `test_bk02_stale_after_preview`, `test_bk02_denied_items`, `test_bk02_denied_closed_project`, `test_bk02_replacement_denied`, `test_bk02_replacement_hidden`, `test_bk02_partial_failure_changes_nothing`, `test_destination_team_refused`, `test_viewer_forbidden`.
- AC4 -> `test_replacement_notifies_new_assignee`, `test_replacement_variants`, `test_replacement_ineligible_person`, `test_replacement_missing_person`, and `web/src/TaskDetail.test.tsx` ("activity entries and Show more").
- AC5 -> `test_outstanding_tasks_paged`, `test_outstanding_tasks_project_item`, `test_outstanding_tasks_refused`, `test_retirement_checklist`.
- AC6 -> `api/tests/test_bulk_concurrency.py`: `test_at106_bulk_team_change_grant_removal`, `test_at106_bulk_team_change_downgrade`.
- AC7 -> `test_team_change_lock_order`, `test_replacement_lock_order`, `test_bulk_and_single_move`, `test_two_batches_opposite_order`, `test_replacement_and_single_assignee_add`, `test_timeouts_with_disclosure_lock_held`, `test_timeouts_refuse_other_text`.
- AC8 -> `api/tests/test_bulk_live.py`: `test_departures_only_for_readable_tasks`, `test_scope_records_admissible`, `test_inbox_affected_by_each_record`.
- AC9 -> `api/tests/test_assignee_replaced_migration.py` (with `test_actions_match_the_enum`), `test_database.py` (head `0013`).

## Decision log

- 2026-12-22: Migration `0013`, not `0012`. Main ends at `0012` (packet 084), and the `0005` rule numbers by merge order. The content is the `0012` row of spec 065 section i.
- 2026-12-22: The refusal lists every failed position, not only the first. Spec 065 says that the error names the position and the class. A list of all positions lets the I3-10 screen show every bad item at once, and it discloses nothing more.
- 2026-12-22: A task that the action does not change is allowed and left as it is. Examples: a task without X, or a task already in the team. This matches the single writes, where an assignee remove of a non-assignee and a `PATCH` with the current team change nothing.
- 2026-12-22: The destination team is checked once for the request, with the single team write answer `422 invalid_reference`. It is the same team for every task, so a per-item class adds nothing.
- 2026-12-22 (round 2): The branch is rebased on packet 086. The model derives `ck_activity_action` from `ActivityAction`, and the actions of migration `0013` equal that set.
- 2026-12-22 (round 2): Spec gap, no behaviour change. The outstanding count includes a task of a Closed or archived project. The bulk team change gives `denied` for it, also to an administrator (LIF-03). Such a team cannot retire. The PR draft lists the options for a decision.
- 2026-12-22 (packet 089): The approver decided the spec gap of round 2. The outstanding-tasks route and `retire_team()` exclude the tasks of a Closed or archived project. Such a task keeps the retired team. The bulk team change keeps LIF-03, so these tasks still give `denied`. Refer to `docs/specs/089-retire-team-closed-projects.md`.
- 2026-12-22 (round 2): A replacement does not have the AC-17 `denied` case. An operational task of another team is not readable, so it is `not_found`.
- 2026-12-22: The lock of the old team board columns. Spec 065 says "every affected board column, on both boards". The batch locks all columns of the old and the new team boards in one sorted list. The single team write locks only the new board. The extra locks write nothing and keep the order.
