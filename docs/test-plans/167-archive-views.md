# Test Plan: archive-views

Path: `docs/test-plans/167-archive-views.md`

## What changed

- New routes `GET /api/v1/projects/{project_id}/archived-tasks` and `GET /api/v1/teams/{team_id}/archived-tasks` (D-06 Archived only).
- `archive_scope` on search, My tasks and the My tasks filter options, with Unarchived only as the default.
- The counts of the project list and the project page follow the archive scope. `GET /api/v1/projects/{project_id}` takes `archive_scope`.
- `archived` on each search project result and on the project board project.
- Web:
  - the archived task lists with Restore
  - the "Include archived" switch
  - the scope choice of the project list and the project page
  - the board notice of an archived project.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns these parts to I4-13: AT-121 (archived view, My tasks, search), MY-01 and the FND-01 switch.
- `docs/acceptance/increment-4-catalogue.md` gives I4-13 53 child cases. The table maps each case to a test.
- `test_d06_truth_table` runs the six D-06 rows through the team list, the project lists, My tasks and search in both scopes.

| Child case | Test |
|---|---|
| AT-25.4 | `test_archive_views_api.py::test_page_counts_by_scope`. `test_project_page_counts.py::test_archived_project_read_counts_zero` |
| AT-25.9, AT-25.10 | `archive-views.spec.ts` ("the project page counts follow the scope choice"). `ArchiveViews.test.tsx` ("the project page counts follow the scope choice") |
| AT-27.14 | `test_archive_views_api.py::test_project_list_hidden_not_found` |
| AT-27.15 | `test_archive_views_api.py::test_search_include_archived_visibility` |
| AT-27.16 | `test_archive_views_api.py::test_team_list_filters` |
| AT-121.11 to AT-121.20 | `test_archive_views_api.py::test_d06_truth_table`, `test_project_list_rows_and_labels`, `test_team_list_filters` |
| AT-121.21 to AT-121.32 | `test_archive_views_api.py::test_d06_truth_table`, `test_my_tasks_include_archived` |
| AT-121.33 to AT-121.44 | `test_archive_views_api.py::test_d06_truth_table`, `test_search_include_archived_order` |
| AT-121.45 to AT-121.48 | `test_projects_api.py::test_fixture_visibility_per_user`, `test_archive_scopes` (rerun) |
| AT-121.49, AT-121.50, AT-121.52, AT-121.53 | `test_archive_views_api.py::test_list_counts_by_scope` |
| AT-121.51, AT-121.54 | `test_archive_views_api.py::test_page_counts_by_scope` |
| AT-121.55 | `test_archive_views_api.py::test_project_list_rows_and_labels` |
| AT-121.65 | `ArchiveViews.test.tsx` ("the project list shows labels and restore controls"). `archive-views.spec.ts` |
| AT-121.66 | `test_archive_views_api.py::test_list_counts_by_scope` |

- The I4-17 fixture does not exist yet. These tests build the same D-06 rows with their own rows. The acceptance run of I4-19 can rerun them on the fixture.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_project_list_rows_and_labels`, `test_project_list_viewer_forbidden`, `test_project_list_hidden_not_found`, `test_restored_task_leaves_the_list` |
| AC2 | `test_team_list_filters`, `test_team_list_denials`, `test_list_paging_and_cursor_binding` |
| AC3 | `test_search_include_archived_order`, `test_search_include_archived_labels`, `test_search_include_archived_visibility`, `test_d06_truth_table` |
| AC4 | `test_my_tasks_include_archived`, `test_my_task_options_by_scope`, `test_d06_truth_table` |
| AC5 | `test_search_cursor_scope_binding`, `test_my_tasks_cursor_scope_and_viewer`, `test_switch_rejects_other_values` |
| AC6 | `test_list_counts_by_scope`, `test_page_counts_by_scope`, `test_counts_hide_invisible_projects` |
| AC7 | `ArchiveViews.test.tsx`: "the project list shows labels and restore controls", "restore sends If-Match and reads the list again", "a %s restore shows its message" (one row for each result kind with a message), "a refused list shows the refusal", "load more reads the next page" |
| AC8 | `ArchiveViews.test.tsx`: "search switch sends the scope and keeps the term out of the address", "search reads the switch from the address", "a new search at %s keeps the switch of the address", "my tasks switch sends the scope", "unticking the switch drops a project filter that the options no longer offer" |
| AC9 | `ArchiveViews.test.tsx`: "the project page counts follow the scope choice", "a failed scope read hides the counts", "the project list follows the scope choice" |
| AC10 | `test_archived_project_board_flag`. `ArchiveViews.test.tsx`: "the board notice of an archived project" |
| AC11 | `e2e/tests/archive-views.spec.ts`: both tests, with the axe scans |

The inventories also change: `test_read_snapshot_inventory.py`, `test_viewer_team_exposure.py` and `test_cursor_keys.py` list the new routes and cursor contexts.

## Adversarial cases

- A cursor of the team list sent to a project list and to another team gives `400` (`test_list_paging_and_cursor_binding`).
- A denied team reader with `limit=0` or a bad cursor still gets `404`, not `422` or `400` (`test_team_list_denials`).
- `archived_only`, an upper-case value and an empty value give `422` on search, My tasks and the options (`test_switch_rejects_other_values`).
- A hidden archived project adds no count in any scope, and its page read gives `404` (`test_counts_hide_invisible_projects`).
- A second Restore press while the first runs sends nothing (`ArchiveViews.test.tsx`).
- A failed scope read of the project page shows no counts of another scope (`ArchiveViews.test.tsx`).

## Commands

```bash
UV_NO_SYNC=1 uv run --no-sync pytest api/tests/test_archive_views_api.py -q
npm --prefix web test -- src/ArchiveViews.test.tsx
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```
