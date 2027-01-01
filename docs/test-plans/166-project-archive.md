# Test Plan: project-archive

Path: `docs/test-plans/166-project-archive.md`

## What changed

- Migration `0022`: `ck_activity_action` adds `project.archived` and `project.restored`. `ck_outbox_event_type` adds `project.archive_changed`.
- New routes `POST /api/v1/projects/{project_id}/archive` and `POST /api/v1/projects/{project_id}/restore` with `If-Match` on `project.revision`.
- Each write is an access change with `Timeouts(lock="2s", statement="10s")`. It bumps the disclosure revision, writes one history entry and one `project.archive_changed` row.
- A restore moves the returning tasks to the bottom of their columns on both boards, in one transaction.
- The hub resolver expands `project.archive_changed` into the board and task page events of the open views.
- Web: the archive and restore control of the project page, the `archive` live change and the history texts.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns these parts to I4-12b:
  - AT-25, AT-26 and AT-27 (projects)
  - AT-38 (viewer denial on archive and restore)
  - AT-62 (project archive) and AT-78 (project archive)
  - the AT-106 style restore pairs of section e.
- `docs/acceptance/increment-4-catalogue.md` gives I4-12b 49 child cases. The test names and comments hold their IDs.
- Cases with a browser part that this packet proves at the API level only: AT-62.50 to AT-62.52 (two browsers, live). "Follow-ups" of the spec lists the browser part.
- AT-106.54 to AT-106.58 name the transfer route. The route is not on main, so the tests use the SQL transfer. "Follow-ups" of the spec lists the rerun.

| Child case | Test |
|---|---|
| AT-25.1 to AT-25.3, AT-25.5 to AT-25.8 | `test_project_archive_api.py::test_at25_1_8_at26_4_11_boards_counts_and_flags`, `test_at25_archive_changes_no_task` |
| AT-26.4 to AT-26.11 | `test_project_archive_api.py::test_at25_1_8_at26_4_11_boards_counts_and_flags`, `test_project_archive_ranks.py::test_at26_only_tasks_with_a_clear_flag_return`. `project-archive.spec.ts` |
| AT-27.1, AT-27.3, AT-27.4 | `test_project_archive_api.py::test_at27_owner_and_admin_archive_and_restore` |
| AT-27.2 | `test_project_archive_api.py::test_at27_2_admin_without_grant` |
| AT-27.5, AT-27.6, AT-27.11, AT-27.12 | `test_project_archive_api.py::test_at38_at27_readers_without_authority_get_403` |
| AT-27.19, AT-27.20 | `ProjectArchive.test.tsx`: "AT-38, AT-27.19, AT-27.20". `project-archive.spec.ts` |
| AT-38.39 to AT-38.41, AT-38.49 | `test_project_archive_api.py::test_at38_at27_readers_without_authority_get_403`. `project-archive.spec.ts` |
| AT-62.50 to AT-62.53 (API part) | `test_project_archive_live.py::test_at62_archive_frames`, `test_at62_restore_frames` |
| AT-78.8, AT-78.9 | `test_project_archive_api.py::test_at27_owner_and_admin_archive_and_restore`, `test_one_outbox_row_for_each_write` |
| AT-95.33, AT-95.34 | `test_project_archive_ranks.py::test_at95_restore_keeps_the_old_relative_order` |
| AT-106.49 to AT-106.53 | `test_project_archive_access.py::test_at106_restore_against_downgrade` |
| AT-106.54 to AT-106.58 | `test_project_archive_access.py::test_at106_restore_against_owner_transfer`. `test_project_archive_access.py::test_at106_restore_against_route_owner_transfer` (packet 165: both orders through the owner transfer route) |
| AT-106.59, AT-106.60 | `test_project_archive_access.py::test_at106_restore_against_grant_removal` |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_project_archive_api.py`: `test_at27_owner_and_admin_archive_and_restore`, `test_at38_at27_readers_without_authority_get_403`, `test_at27_unreadable_project_not_found`, `test_every_lifecycle_state`, `test_restore_fixture_project`, `test_at27_2_admin_without_grant` |
| AC2 | `test_project_archive_api.py`: `test_at25_archive_changes_no_task`, `test_at25_1_8_at26_4_11_boards_counts_and_flags` |
| AC3 | `test_project_archive_api.py`: `test_at27_owner_and_admin_archive_and_restore`, `test_one_outbox_row_for_each_write` |
| AC4 | `test_project_archive_api.py`: `test_at78_if_match`, `test_unchanged_requests`, `test_adversarial_check_order`, `test_adversarial_bad_if_match` |
| AC5 | `test_project_archive_api.py::test_history_entries` |
| AC6 | `test_project_archive_ranks.py`: every test |
| AC7 | `test_project_archive_access.py`: every test |
| AC8 | `test_project_archive_live.py`: `test_at62_archive_frames`, `test_at62_restore_frames`, `test_ac27_rule7_unreadable_project_gives_no_team_frame`, `test_resolver_queries_only_for_open_views`, `test_adversarial_expansion_of_one_row`, `test_adversarial_bad_archive_row` |
| AC9 | `test_project_archive_live.py`: `test_timeouts_with_disclosure_lock_held`, `test_project_archive_lock_order`, `test_project_restore_lock_order`. `test_lock_inventory.py`, `test_write_inventory.py` |
| AC10 | `test_project_archive_migration.py`: every test. The head and list checks of the earlier migration tests and `test_database.py` |
| AC11 | `web/src/ProjectArchive.test.tsx`: every test. `web/src/api.test.ts`: the two new rows |
| AC12 | `e2e/tests/project-archive.spec.ts` |

## Adversarial cases

- `test_adversarial_check_order`: a stale revision on an unchanged request gets `409`, not `422`. A non-owner gets `403` before both.
- `test_adversarial_bad_if_match`: a weak tag, a bare number, a word and a list each get `428`.
- `test_adversarial_suspended_actor`: a suspended owner's session writes nothing.
- `test_adversarial_failure_rolls_back_everything`: a failure after the rank moves rolls back the ranks, the flag, the entry and the bump.
- `test_at106_archive_against_downgrade`: a downgrade that commits first rejects an archive too.
- `test_adversarial_restore_of_an_empty_project` and `test_adversarial_equal_old_keys`: no task, and equal old keys.
- `test_adversarial_expansion_of_one_row` and `test_adversarial_bad_archive_row`: an individually archived task leaves no board, and a bad row gives no frame.
- `test_adversarial_runtime_role_limits` and `test_adversarial_unknown_action` of the migration test.
- Vitest: "a 500 keeps the Dialog open" and "a double click sends one request".

## Large restore

- `test_large_restore_in_one_transaction` restores 5,000 tasks, the Decision 16 size. It checks the order on both boards, the keys after the old last key and the single outbox row.
- The test prints the time. It asserts no time, because a time bound on a shared CI host is not stable. I4-17 measures the hold time under load.

## Commands

- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `UV_NO_SYNC=1 make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
