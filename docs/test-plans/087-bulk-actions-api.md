# Test Plan: bulk-actions-api

Path: `docs/test-plans/087-bulk-actions-api.md`

## What changed

- `api/src/pm/db/migrations/versions/0013_assignee_replaced.py` (new): `task.assignee_replaced` in `ck_activity_action`.
- `api/src/pm/modules/tasks/bulk.py`, `bulk_checks.py` and `bulk_schemas.py` (new): the preview, the write, the per-task checks and the bodies.
- `api/src/pm/modules/tasks/router.py`: `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk`.
- `api/src/pm/modules/teams/outstanding.py` (new), `router.py` and `schemas.py`: `GET /api/v1/teams/{team_id}/outstanding-tasks`.
- `api/src/pm/policy/write.py`: the `timeouts` argument of `run_protected_write()`.
- `api/src/pm/live/outbox.py` and `affected.py`: the scope records of `access.changed`.
- `api/src/pm/modules/activity/` and `notifications/inbox.py`: the new action, its reader entry and its inbox kind.
- `api/src/pm/common/problems.py`: `bulk_rejected` and `bulk_stale`.
- `web/src/taskApi.ts` and `web/src/TaskActivity.tsx`: the text "Replaced X with Y as an assignee."
- Inventory tests: the Alembic head, the write, read snapshot, session binding and viewer route inventories, the cursor contexts and the lock sites.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-106 | The bulk team change of three tasks against a grant removal and a downgrade to Portfolio viewer, in both orders (DEC-47.2). The owner transfer has no route before Increment 4 | API, database | `test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (2 orders), `test_at106_bulk_team_change_downgrade` (2 orders) |
| AT-86 | Team board departure of each task of a batch, regression | Live | `test_bulk_live.py::test_departures_only_for_readable_tasks` |
| AT-95 | Bullet 6, a team change: regression for a batch. The card goes to the bottom of the new column | API | `test_bulk_api.py::test_team_change_cards_at_bottom` |

## BK-01 and BK-02 cases

| Case | Test |
|---|---|
| BK-01: at most 100 IDs. 101 IDs, duplicates and no ID give `422` | `test_bk01_body_refused` (`101-ids`, `duplicate`, `empty`, `101-writes`), `test_bk01_hundred_ids` |
| BK-01: explicit IDs only, never a filter | `test_bk01_body_refused` (`filter`) |
| BK-01: the action, the count and the resulting team or assignees before confirmation | `test_preview_team_change_changes_nothing`, `test_preview_replacement_shows_assignees` |
| BK-01, DEC-52.5: no other action | `test_bk01_body_refused` (`unknown-action`) |
| BK-02: one transaction, one activity entry for each changed task | `test_team_change_of_three_tasks`, `test_replacement_notifies_new_assignee` |
| BK-02: a hidden item, non-disclosing (`not_found`) | `test_bk02_last_of_hundred_hidden` |
| BK-02: a stale item (`bulk_stale`, DEC-52.7) | `test_bk02_stale_after_preview`, `test_bulk_and_single_move` (`move` first) |
| BK-02: a denied item (AC-08, AC-17, LIF-03) | `test_bk02_denied_items`, `test_bk02_denied_closed_project`, `test_bk02_replacement_denied` (4 cases) |
| BK-02: a hidden item in a replacement | `test_bk02_replacement_hidden` |
| BK-02: a failure after the first task UPDATE changes nothing | `test_bk02_partial_failure_changes_nothing` (both actions) |
| BK-02: an invalid item (destination eligibility) | `test_replacement_ineligible_person`, `test_replacement_missing_person`, `test_destination_team_refused` |
| BK-02: the team-retirement checklist uses the bulk team change | `test_retirement_checklist` |

## AC-19 and LIF-03 bulk rows

| LIF-03 state | Team change | Replacement |
|---|---|---|
| Archived task | `test_bk02_denied_items` (position 1) | `test_bk02_replacement_denied` (`archived-task`) |
| Archived project (Old pilot, Completed) | `test_bk02_denied_items` (position 2) | `test_bk02_replacement_denied` (`archived-project`) |
| Closed project (Completed, not archived) | `test_bk02_denied_closed_project`, `test_retire_closed_projects.py::test_open_tasks_still_block` (packet 089) | `test_bk02_replacement_denied` (`closed-project`) |
| Open | `test_team_change_of_three_tasks` | `test_replacement_notifies_new_assignee` |

## Refusal classes and error codes for both actions

| Code or class | Team change | Replacement |
|---|---|---|
| `not_found` | `test_bk02_last_of_hundred_hidden` | `test_bk02_replacement_hidden`, `test_bk02_replacement_denied` (`non-member`) |
| `denied` | `test_bk02_denied_items` | `test_bk02_replacement_denied` |
| `invalid` | Not a class of a team change. The team is checked once (`invalid_reference`) | `test_replacement_ineligible_person`, `test_replacement_missing_person` |
| `409 bulk_stale` | `test_bk02_stale_after_preview`, `test_bulk_and_single_move` | `test_replacement_and_single_assignee_add`, `test_two_batches_opposite_order` |
| `422` validation body | `test_bk01_body_refused` | `test_bk01_body_refused` (`same-person`) |
| `422 invalid_reference` | `test_destination_team_refused` (3 cases) | Not a refusal of a replacement |
| `403 forbidden` | `test_viewer_forbidden`, `test_at106_bulk_team_change_downgrade` | `test_viewer_forbidden` |
| `503 write_conflict_retry` | `test_timeouts_with_disclosure_lock_held` | `test_timeouts_with_disclosure_lock_held` |

## Acceptance criteria coverage

- AC1: `api/tests/test_bulk_api.py`: `test_preview_team_change_changes_nothing`, `test_preview_replacement_shows_assignees`.
- AC2: `test_team_change_of_three_tasks`, `test_team_change_cards_at_bottom`, `test_patch_after_batch_conflicts`, `test_team_change_of_unchanged_task`.
- AC3: `test_bk01_body_refused` (9 cases), `test_bk01_hundred_ids`, `test_bk02_last_of_hundred_hidden`, `test_bk02_stale_after_preview`, `test_bk02_denied_items`, `test_bk02_denied_closed_project`, `test_bk02_replacement_denied` (4 cases), `test_bk02_replacement_hidden`, `test_bk02_partial_failure_changes_nothing` (2 cases), `test_destination_team_refused` (3 cases), `test_viewer_forbidden`. Packet 089 replaces `test_closed_project_task_blocks_retirement`, the spec gap case of round 2, with `api/tests/test_retire_closed_projects.py`.
- AC4: `test_replacement_notifies_new_assignee`, `test_replacement_variants` (3 cases), `test_replacement_ineligible_person`, `test_replacement_missing_person`. `web/src/TaskDetail.test.tsx`: "activity entries and Show more".
- AC5: `test_outstanding_tasks_paged`, `test_outstanding_tasks_project_item`, `test_outstanding_tasks_refused` (4 cases), `test_retirement_checklist`.
- AC6: `api/tests/test_bulk_concurrency.py`: `test_at106_bulk_team_change_grant_removal` and `test_at106_bulk_team_change_downgrade`, each in both orders.
- AC7: `test_team_change_lock_order`, `test_replacement_lock_order`, `test_bulk_and_single_move` (2 orders), `test_two_batches_opposite_order`, `test_replacement_and_single_assignee_add` (2 orders), `test_timeouts_with_disclosure_lock_held` (2 actions), `test_timeouts_refuse_other_text` (3 cases).
- AC8: `api/tests/test_bulk_live.py`: `test_departures_only_for_readable_tasks`, `test_scope_records_admissible`, `test_inbox_affected_by_each_record`.
- AC9: `api/tests/test_assignee_replaced_migration.py`: `test_activity_action`, `test_runtime_role_privileges`, `test_single_head`, `test_upgrade_and_downgrade`, `test_actions_match_the_enum`. `test_database.py` (head `0013`).

## Adversarial cases

- 100 IDs where the last one is hidden: `not_found` at position 99 (`test_bk02_last_of_hundred_hidden`). The body is the same as for a missing ID, and it names no ID or project.
- A filter object instead of IDs: `422` (`test_bk01_body_refused`, `filter`).
- A Y that does not exist: `invalid`, never a silent removal of X (`test_replacement_missing_person`).
- A Portfolio viewer sends a missing task ID: `403` before any task check (`test_viewer_forbidden`).
- A scope record with an extra key (`title`) is not admissible, and the collector refuses it (`test_scope_records_admissible`).
- A watcher who reads two of three tasks gets departures for those two only (`test_departures_only_for_readable_tasks`).
- Two batches of the same tasks in opposite orders meet at a barrier: no deadlock, no retry (`test_two_batches_opposite_order`).

## Commands

- `make lint`
- `make test`
- `make security`
- `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
