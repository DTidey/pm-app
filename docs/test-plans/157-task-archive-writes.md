# Test Plan: task-archive-writes

Path: `docs/test-plans/157-task-archive-writes.md`

## What changed

- Migration `0019`: `ck_activity_action` adds `task.archived` and `task.restored`.
- New routes `POST /api/v1/tasks/{task_id}/archive` and `POST /api/v1/tasks/{task_id}/restore` with `If-Match` on the scope revision.
- New actions `task.archive` and `task.restore`.
- Each write bumps the disclosure revision, writes one activity entry and the live events.
- A restore puts the task at the bottom of its column on each board that it enters.
- `archive_labels` on `TaskDetail`, `MyTask` and `SearchTask`.
- The project board of an archived project holds no task.
- `task_teams()` of the live checks treats an archived task as off its team board.
- Web: the archive and restore control of the task page, the labels, and no other write control on an archived task page.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns these parts to I4-12a: AT-27 (tasks), AT-38 (archive), AT-62 (task archive), AT-78 (task archive) and AT-95.14.
- `docs/acceptance/increment-4-catalogue.md` gives I4-12a 37 child cases. The test names and comments hold their IDs.
- Cases with a browser part that this packet proves at the API level only: AT-62.45 to AT-62.49 (two browsers, live). The frames and their checks are tested in `test_task_archive_live.py`. "Follow-ups" of the spec lists the browser part.

| Child case | Test |
|---|---|
| AT-26.1 to AT-26.3 | `test_task_archive_ranks.py::test_at26_1_3_at95_35_restore_inside_archived_project` |
| AT-27.7 to AT-27.9 | `test_task_archive_api.py::test_at27_7_9_at78_6_7_who_can_archive_and_restore` |
| AT-27.10, AT-27.21, AT-38.36 to AT-38.38 | `test_task_archive_api.py::test_at27_10_at38_36_viewer_gets_missing_task` |
| AT-27.13, AT-27.22 | `test_task_archive_api.py::test_at27_13_22_ungranted_contributor_not_found` |
| AT-27.17, AT-27.18 | `TaskArchive.test.tsx`: "AT-27.17, AT-27.18: an archived task page offers Restore only". `task-archive.spec.ts` |
| AT-62.45 to AT-62.49 (API part) | `test_task_archive_live.py::test_archive_bump_and_events`, `test_restore_bump_and_events`, `test_at62_archive_frames_pass`, `test_at62_restore_counts_frame` |
| AT-78.6, AT-78.7 | `test_task_archive_api.py::test_at27_7_9_at78_6_7_who_can_archive_and_restore`, `test_task_archive_live.py::test_archive_bump_and_events`, `test_restore_bump_and_events` |
| AT-95.14, AT-95.31 | `test_task_archive_ranks.py::test_at95_14_31_restore_to_the_bottom_of_both_boards`. `task-archive.spec.ts` |
| AT-95.32 | `test_task_archive_ranks.py::test_at95_32_operational_restore_team_board_only` |
| AT-95.35 | `test_task_archive_ranks.py::test_at26_1_3_at95_35_restore_inside_archived_project` |
| AT-121.56 to AT-121.59 | `test_task_archive_api.py::test_at121_56_59_d06_labels` |
| AT-121.60, AT-121.68 | `test_task_archive_api.py::test_at121_60_68_d06_labels_operational` |
| AT-121.61 to AT-121.64 | `TaskArchive.test.tsx`: "labels", "task page labels" |
| AT-121.67 | `test_task_archive_api.py::test_at121_67_state_kept` |

## Acceptance criteria coverage

The API tests are in `api/tests/`. The web tests are in `web/src/`. The browser test is `e2e/tests/task-archive.spec.ts`.

- AC1: `test_task_archive_migration.py`: `test_runtime_role_privileges`, `test_revision_on_0018` (one head, `0019` on `0018`), `test_lists_match_the_enum`, `test_check_at_head`, `test_upgrade_downgrade_upgrade`, `test_adversarial_entries`. `test_database.py::test_alembic_upgrade_and_downgrade` (head `0019`). `test_project_rag_migration.py` and `test_progress_update_migration.py` no longer pin `0017` or `0018` as the head.
- AC2: `test_task_archive_api.py`: `test_at27_7_9_at78_6_7_who_can_archive_and_restore`, `test_operational_task_ac17`, `test_at27_10_at38_36_viewer_gets_missing_task`, `test_at27_13_22_ungranted_contributor_not_found`, `test_suspended_actor`.
- AC3: `test_task_archive_api.py::test_every_lifecycle_state` (Planned, Active, On Hold, Completed, Cancelled, archived project), `test_at121_67_state_kept`. `test_task_archive_live.py::test_archive_bump_and_events`, `test_restore_bump_and_events`.
- AC4: `test_task_archive_api.py::test_at78_if_match`, `test_unchanged_requests`, `test_stale_before_unchanged`. `test_task_archive_live.py::test_refusals_write_nothing`.
- AC5: `test_task_archive_api.py::test_activity_entries`.
- AC6: `test_task_archive_api.py::test_at121_56_59_d06_labels`, `test_at121_60_68_d06_labels_operational`, `test_list_rows_hold_labels`.
- AC7: `test_task_archive_ranks.py`: all six tests.
- AC8: `test_task_archive_live.py`: `test_archive_bump_and_events`, `test_restore_bump_and_events`, `test_restore_inside_archived_project_events`, `test_operational_restore_events`, `test_at62_archive_frames_pass`, `test_at62_restore_counts_frame`, `test_task_teams_leave_out_archived`, `test_every_case_that_changes_counts_sends_a_counts_frame` (the six cases of archive and restore by parent), `test_archived_project_page_gets_counts` (a live project page subscription on an archived project, restore and archive).
- AC9: `test_task_archive_live.py`: `test_timeouts_with_disclosure_lock_held`, `test_archive_lock_order`, `test_restore_lock_order`, `test_archive_against_move`, `test_two_archives_at_once`, `test_downgrade_first_denies`.
- AC10: `TaskArchive.test.tsx`: "archive with confirmation sends the scope revision", "cancel sends nothing", "restore texts", "conflict shows the current task", "503 keeps the dialog and retries", "unchanged answer reloads", "no control for a viewer", "AT-27.17, AT-27.18: an archived task page offers Restore only", "a task of an archived project offers Archive only", "forbidden closes the dialog with the denial", "generic failure %i keeps the dialog open" (500, and 503 without `write_conflict_retry`). `api.test.ts`: the `503` and `422` rows of "requestJson maps status".
- AC11: `TaskArchive.test.tsx`: "labels", "task page labels".
- AC12: `task-archive.spec.ts`: "AT-27, AT-95.14: the owner archives and restores a task on the task page", "AT-38: a Portfolio viewer has no archive control".

## Edge cases

- A restore inside an archived project: `test_at26_1_3_at95_35_restore_inside_archived_project`, `test_restore_inside_archived_project_events`.
- A restore in Blocked: `test_at95_14_restore_in_its_own_column`.
- Archive and restore on a Completed or Cancelled project: `test_every_lifecycle_state`.
- Two archives at once: `test_two_archives_at_once`.
- An archive against a move, in both orders: `test_archive_against_move`.

Adversarial cases beyond the spec edge cases:

- A detail revision sent in place of the scope revision gets `409` (`test_at78_if_match`).
- A stale revision on an unchanged request gets `409`, not `422` (`test_stale_before_unchanged`).
- An archived card of another team in the same project column counts for the bottom key (`test_bottom_counts_archived_cards`).
- Two restores in a row keep their order at the bottom (`test_restore_order_kept`).
- A role downgrade that commits first gets exactly `404`, and nothing commits (`test_downgrade_first_denies`).
- A suspended Contributor gets exactly `401 unauthenticated`, and nothing changes (`test_suspended_actor`).
- An entry without a task and near action names fail the checks (`test_adversarial_entries`).
- A `503` body without `write_conflict_retry` stays a plain failure (`api.test.ts`).

## Regression risks

- The project board read of an archived project changes. The board, filter, paging and sort tests run in `make test`.
- `task_teams()` changes the departure check of packet 081. `test_live_team_board.py`, `test_live_i3_gap_team_board.py` and `test_at101` style tests run in `make test`.
- `card_statement()` selects one more column. The search plan tests run in `make test`.
- The shared inventories get the two routes at their end.

## Commands

```bash
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```
