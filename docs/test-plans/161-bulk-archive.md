# Test Plan: bulk-archive

Path: `docs/test-plans/161-bulk-archive.md`

## What changed

- The bulk action `archive` for `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk`.
- The per-task checks of the action: visibility, the rule of the single archive, Done only, and the DEC-58.3 no-op item.
- The write: the values of the single archive, one `task.archived` entry for each changed task, the live events and one bump for the batch.
- The write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")`.
- Web: the action "Archive Done tasks" in the board selection bar, its preview texts and its refusal text.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns AT-141 (bulk archive part) and AT-78 (bulk archive) to I4-14.
- `docs/acceptance/increment-4-catalogue.md` gives I4-14 22 child cases. The test names and comments hold their IDs.

| Child case | Test |
|---|---|
| AT-141.53, AT-141.64 | `test_bulk_archive_api.py::test_at141_53_64_at78_10_three_done_tasks` |
| AT-141.54, AT-141.55 | `test_bulk_archive_api.py::test_at141_54_55_not_done_stops_batch`. `BoardSelect.test.tsx`: "AT-141.55: bulk archive of a task that is not Done stops the preview". `bulk-archive.spec.ts` |
| AT-141.56, AT-141.57 | `test_bulk_archive_api.py::test_at141_56_57_hundred_and_one_refused` |
| AT-141.58 | `test_bulk_archive_api.py::test_at141_58_hundred_done_tasks` |
| AT-141.59, AT-141.60 | `test_bulk_archive_api.py::test_at141_59_60_preview_three_done_tasks` |
| AT-141.61 | `test_bulk_archive_api.py::test_at141_61_stale_after_preview` |
| AT-141.62, AT-141.63 | `test_bulk_archive_api.py::test_at141_62_63_restricted_task_as_missing` |
| AT-141.65, AT-141.66 | `test_bulk_archive_api.py::test_at141_65_66_mixed_batch_no_op_item` |
| AT-141.67, AT-141.68 | `test_bulk_archive_api.py::test_at141_67_68_viewer_forbidden` |
| AT-141.69, AT-141.70 | `BoardSelect.test.tsx`: "AT-141.69, AT-141.70: bulk archive preview with changed and no-op items, then confirm". `bulk-archive.spec.ts` |
| AT-141.71 | `test_bulk_archive_api.py::test_at141_71_who_can_bulk_archive[member-operational]` |
| AT-78.10 | `test_bulk_archive_api.py::test_at141_53_64_at78_10_three_done_tasks` |
| AT-78.11 | `test_bulk_archive_api.py::test_bulk_archive_already_archived_no_event` |
| AT-120.216 | `test_bulk_archive_api.py::test_at120_216_done_task_of_completed_project` |

## Acceptance criteria coverage

The API tests are in `api/tests/`. The web tests are in `web/src/`. The browser test is `e2e/tests/bulk-archive.spec.ts`.

- AC1: `test_bulk_archive_api.py`: `test_at141_59_60_preview_three_done_tasks`, `test_at141_preview_mixed_batch_changes_nothing`.
- AC2: `test_bulk_archive_api.py`: `test_at141_53_64_at78_10_three_done_tasks`, `test_at141_65_66_mixed_batch_no_op_item`, `test_bulk_archive_already_archived_no_event`, `test_bk02_bulk_archive_partial_failure_changes_nothing`. `test_bulk_archive_live.py`: `test_at141_departures_only_for_readable_tasks`, `test_batch_record_matches_single_archive`.
- AC3: `test_bulk_archive_api.py`: `test_at141_54_55_not_done_stops_batch` (To Do, In Progress, Blocked), `test_bk01_archived_task_not_done_is_invalid`, `test_at141_58_hundred_done_tasks`, `test_at141_56_57_hundred_and_one_refused`, `test_bk01_archive_body_refused` (nine bodies). `test_bulk_api.py::test_bk01_body_refused[unknown-action]` now sends `restore`.
- AC4: `test_bulk_archive_api.py`: `test_at141_67_68_viewer_forbidden`, `test_at141_62_63_restricted_task_as_missing`, `test_ac28_hidden_task_not_found` (restricted, operational, missing), `test_at141_71_who_can_bulk_archive` (organisation project, member operational, administrator operational), `test_at120_216_done_task_of_completed_project`, `test_lif03_done_task_of_archived_project`.
- AC5: `test_bulk_archive_api.py`: `test_at141_61_stale_after_preview`, `test_at78_restore_after_bulk_archive_needs_new_revision`, `test_at78_bulk_archive_first_move_conflicts`, `test_bk01_move_first_bulk_archive_invalid`.
- AC6: `test_bulk_archive_api.py::test_bulk_archive_access_change_timeouts`. `test_bulk_archive_live.py::test_bulk_archive_lock_order` (DEC-29.4 order, no column lock).
- AC7: `BoardSelect.test.tsx`: "AT-141.69, AT-141.70: bulk archive preview with changed and no-op items, then confirm", "AT-141.55: bulk archive of a task that is not Done stops the preview", "AT-78 bulk archive: a stale batch disables Confirm", "AT-141 bulk archive: the action shows for a Contributor only".
- AC8: `bulk-archive.spec.ts`: "AT-141, BK-01, BK-02: the owner archives the selected Done tasks".

## Edge cases

- Every task already archived: `test_bulk_archive_already_archived_no_event`.
- A mixed batch: `test_at141_65_66_mixed_batch_no_op_item`.
- An archived task that is not Done: `test_bk01_archived_task_not_done_is_invalid`.
- A Done task of a Completed or an archived project: `test_at120_216_done_task_of_completed_project`, `test_lif03_done_task_of_archived_project`.
- A move out of Done first: `test_bk01_move_first_bulk_archive_invalid`.
- A bulk archive first, then a move: `test_at78_bulk_archive_first_move_conflicts`.

Adversarial cases beyond the spec edge cases:

- The batch fails at the second activity entry, after the first UPDATE. Nothing commits (`test_bk02_bulk_archive_partial_failure_changes_nothing`).
- A `team_id` key, a filter and a `restore` action in an archive body give `422` (`test_bk01_archive_body_refused`).
- A single restore with the `If-Match` from before the batch gets `409` (`test_at78_restore_after_bulk_archive_needs_new_revision`).
- The batch payload gives the same examination answer as the single archive payload (`test_batch_record_matches_single_archive`).
- A live departure frame never reaches a user who cannot read the task (`test_at141_departures_only_for_readable_tasks`).

## Regression risks

- `bulk_checks.plan_batch()` and `bulk._write()` gain one branch. `test_bulk_api.py`, `test_bulk_live.py`, `test_bulk_concurrency.py`, `test_i3_gap_bulk_api.py` and `test_i3_gap_section8_bulk.py` run in `make test`.
- `BulkResult.action` gains a value. The OpenAPI and the web types change together.
- `test_lock_inventory.py` (spec 035) lists the new UPDATE site and the path "bulk archive" with its two tests.
- `refusalMessage()` gains an optional action. The team retirement checklist calls it without one, and `AdminRetireTeam.test.tsx` runs in `make test`.

## Commands

```bash
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```
