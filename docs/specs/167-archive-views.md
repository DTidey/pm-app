# Add archived task views and archive switches

**Spec file:** `docs/specs/167-archive-views.md`  
**Spec slug:** archive-views  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2027-01-01

## Problem statement

- Users must browse archived work (D-04, "Browse archived work"). Main has the archive writes of packets 157, 161 and 166, but no archived view.
- Search and My tasks must offer an explicit archive switch (FND-01, MY-01, DEC-44.9, DEC-46.4). On main, both show unarchived records only.
- The task counts of the project list and the project page must follow the selected archive scope (D-06, DEC-62.7). On main, the list counts ignore the project flag under Include archived, and the page has no scope choice.
- The board of an archived project must say why its columns are empty.
- This packet is build packet I4-13 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| D-04, "Browse archived work" | C (DEC-62.6) / P | 01-work-management | Two entry points of the archived view: the project and the team. The sentence "Provide an archived view under current visibility." stays P |
| D-06 | C (DEC-37.3) | 01-work-management | Archived only in the archived lists, Include archived in the switches, the labels, and counts and rows from the same set |
| FND-01 | C (DEC-46.4, DEC-62.5) | 01-work-management | `archive_scope` on search, with Unarchived only as the default |
| MY-01 | C (DEC-44.9, DEC-62.5) | 01-work-management | `archive_scope` on My tasks and its filter options |
| PR-03 | C (DEC-62.7) | 01-work-management | The counts of the project list and the project page follow the scope |
| LIF-02, LIF-03 | C | 01-work-management | The lists are reads. The only write is the existing task restore |
| AC-02 | C | 03-access-control | A Portfolio viewer gets no task record. The project list gives `403`, the team list `404` |
| AC-04, AC-17, AC-18, AC-21 | C | 03-access-control | The selectors decide visibility before the archive condition, the total and the paging |
| AC-14 | C | 03-access-control | Restore shows only when `task.restore` allows it |
| AC-29 rule 10 | C (DEC-29.5) | 03-access-control | The address holds the switch value only, never a term or a name |
| DEC-62.5, DEC-62.6, DEC-62.7 | C | 07-decision-register | Decisions 5, 6 and 7 of spec 147 |
| DEC-62.18 | C | 07-decision-register | Builds I4-13 as spec 147 designs it |
| AT-121 (archived view, My tasks, search, counts) | C | 06-delivery-and-acceptance | The I4-13 child cases of the Increment 4 catalogue |
| AT-25.4, AT-25.9, AT-25.10 | C | 06-delivery-and-acceptance | Zero default counts, the notice and the scope choice of an archived project page |
| AT-27.14, AT-27.15, AT-27.16 | C | 06-delivery-and-acceptance | An unreadable archived task stays out of the lists and search |

## Scope

In scope:

- `GET /api/v1/projects/{project_id}/archived-tasks` and `GET /api/v1/teams/{team_id}/archived-tasks`, in the new module `api/src/pm/modules/tasks/archived_router.py`.
- `archive_scope` with `unarchived_only` and `include_archived` on `GET /api/v1/search`, `GET /api/v1/my-tasks` and `GET /api/v1/my-tasks/filter-options`.
- `archive_scope` with the three D-06 values on `GET /api/v1/projects/{project_id}`. The counts of `GET /api/v1/projects` follow its existing `archive_scope`.
- `archived` on each project result of search and on the project of the project board.
- Web:
  - the archived task lists with Restore
  - the "Include archived" switch
  - the scope choice of the project list and the project page
  - the notice of the board of an archived project.

Out of scope / non-goals:

- A new write route. Restore uses `POST /api/v1/tasks/{task_id}/restore` of packet 157.
- The LIF-03 suite (I4-12c), custom values (I4-15b), field screens (I4-16a, I4-16b) and the I4-17 measurement.
- Owner transfer and the access screen (packet 165).
- A migration, a new dependency, and any change to the requirement documents, ARCHITECTURE.md, the ADRs or spec 147.

## Assumptions

- Spec 147 names the list and the page of the build plan row: the project list and the project page (Decision 7, DEC-62.7, PR-03). This packet reads "counts by scope with a scope choice on the list and page" that way.
- The project list and the project page keep the scope choice in page state. The address does not hold it. The rule "the address holds the value only" of spec 147 names the switches of search and My tasks.

## Proposed behavior / API

### Public interface

- `GET /api/v1/projects/{project_id}/archived-tasks?limit&cursor`:
  - A project that the actor can read. A missing or hidden project gives `404`. A Portfolio viewer gets `403` (AC-02), as on the project board.
- `GET /api/v1/teams/{team_id}/archived-tasks?limit&cursor`:
  - `team.board.read` (AC-18). Every denied case gives `404`, before any `400` or `422` of the query.
- Both lists:
  - Rows come from `visible_tasks()`, so AC-04, AC-08 and AC-17 apply first.
  - A row is effectively archived: its own flag, an archived project, or both (D-06).
  - The order is display ID descending, newest first. P (this packet): spec 147 names no order. This order is the My tasks order (DEC-44.6).
  - Each item holds `id`, `display_id`, `title`, `status`, `team`, `project`, `archive_labels`, `scope_revision` and `can_restore`.
  - `can_restore` is true when the task has its own flag and `task.restore` allows it (AC-14, AC-17). A task that is archived only through its project has nothing to restore (LIF-02).
  - The page holds `items`, `total` and `next_cursor`. The cursor context names the entry point and its ID.
- `GET /api/v1/search` and `GET /api/v1/my-tasks`:
  - `archive_scope=unarchived_only` (default) or `include_archived`. Any other value gives the `422` of the validation contract.
  - Include archived drops the archive condition after the selectors. The order does not change.
  - The cursor context holds the scope. A cursor of one scope gives `400 invalid_cursor` in the other.
- `GET /api/v1/my-tasks/filter-options`: the same `archive_scope`. Under Unarchived only, no archived project is a choice (D-06).
- `GET /api/v1/projects/{project_id}?archive_scope=`: the counts of the page in that scope. Unarchived only gives zero for an archived project.
- `counted_project_tasks(actor, scope)` in `api/src/pm/policy/selectors.py`:
  - Unarchived only: tasks without their own flag. The default is the function of main.
  - Include archived: every task.
  - Archived only: the effectively archived tasks.
- `SearchProject.archived` and `BoardProject.archived`: new boolean fields. New (this packet): the web needs them for the labels and the board notice.

### Inputs / outputs

- Inputs: path IDs, `limit` (1 to 200), `cursor` and `archive_scope`.
- Outputs: the JSON pages above.
- Error handling: `401`, `403` (project list, viewer), `404`, `400 invalid_cursor` and `422` for a bad query value. No new problem type.

### Web

- `web/src/ArchivedTasks.tsx`: the list at `/projects/{id}/archived` and `/teams/{id}/archived`. It uses `TableScroll`, the Badge of `ArchiveLabels` and Button. Each row links to the read-only task page of packet 157.
- The list restore control:
  - A row with `can_restore` shows Restore. It sends the scope revision of the row with the restore write of packet 157.
  - The button shows "Restoring" with `aria-disabled` while the request runs.
  - Each answer except a failed one reads the list again. A conflict, a refusal and a busy server show their own message.
  - A row archived only through its project shows "Restore the project".
- `web/src/IncludeArchived.tsx`: the Checkbox and Label of the switch. Search and My tasks show it. The address holds `archive_scope=include_archived` only.
- `web/src/ProjectCountScope.tsx`: the counts of the project page with a scope choice. Unarchived only uses the counts of the page answer. Another scope reads the project again.
- `web/src/ProjectList.tsx`: a scope choice. An archived row shows "Project archived".
- `web/src/Board.tsx`: the notice "Project archived. Its tasks are not on the board." with a link to the project page, and an "Archived tasks" link on each board.
- The project page links to the archived list for Contributors and administrators.

## Acceptance criteria

- AC1: The project archived list holds only effectively archived tasks of a readable project, newest first, with labels, `scope_revision` and `can_restore`. A viewer gets `403`. A hidden or missing project gets `404`.
- AC2: The team archived list holds the effectively archived project and operational tasks of the team that the reader can read. A viewer, a nonmember, a member of a retired team and a missing team get `404`, also with a bad query.
- AC3: Search with `include_archived` adds the archived projects and effectively archived tasks that the reader can read. The FND-01 order does not change. Each project result holds `archived`.
- AC4: My tasks and its filter options with `include_archived` add the effectively archived rows and projects that the reader can read, newest first, with labels.
- AC5: A cursor of one scope gives `400` in the other scope, on search and My tasks. An `archive_scope` value other than the two switch values gives `422`.
- AC6: The counts of the project list and the project page follow the scope. An archived project page shows zero under the default scope. No count holds a hidden project.
- AC7: The web archived lists show the rows with labels, links and restore controls. Restore sends the scope revision and reads the list again.
- AC8: Search and My tasks show the "Include archived" checkbox. The request and the address hold the value only.
- AC9: The project list and the project page offer a scope choice, and the counts follow it.
- AC10: The board of an archived project shows empty columns and a notice with a link to the project page.
- AC11: A Playwright test runs the archived view, search and My tasks with the switch, with the axe scan of each screen.

## Security considerations

- Auth/authz impact:
  - The new routes are reads through `visible_tasks()`, `visible_projects()` and `visible_teams()`. The archive condition, the total and the paging come after the selectors (AC-21, POL-03).
  - The project entry point uses `project.board.read` for the viewer refusal. The team entry point uses `team.board.read` with one `404` for every denied case (AT-41).
  - `can_restore` comes from `task.restore`. The restore route checks it again inside its write.
- Input handling or injection risk: `archive_scope` is an enum. The cursor binds the entry point, the ID and the scope.
- Secrets or credential handling: none.
- Data exposure or privacy impact: no row, label or count of a hidden record. The address holds the switch value only (AC-29 rule 10).
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check the viewer refusal on both entry points and the cursor scope binding.

## Edge cases

- A task restored inside an archived project stays in the list with the label "Project archived" and no Restore (LIF-02, AT-26).
- A restore answer that says the task is not archived reads the list again, so the row leaves.
- A new search from another screen opens the search path with no query, so the switch starts unchecked.
- A new search from the search page keeps the switch of the address.
- My tasks with Include archived can filter by an archived project. When the user unticks the switch, the new options drop that project, and the filter drops it too.
- A live `counts` change of the project page reads the chosen scope again.

## Test guidance

- AC1 -> `test_project_list_rows_and_labels`, `test_project_list_viewer_forbidden`, `test_project_list_hidden_not_found`, `test_restored_task_leaves_the_list`
- AC2 -> `test_team_list_filters`, `test_team_list_denials`, `test_list_paging_and_cursor_binding`
- AC3 -> `test_search_include_archived_order`, `test_search_include_archived_labels`, `test_search_include_archived_visibility`, `test_d06_truth_table`
- AC4 -> `test_my_tasks_include_archived`, `test_my_task_options_by_scope`, `test_d06_truth_table`
- AC5 -> `test_search_cursor_scope_binding`, `test_my_tasks_cursor_scope_and_viewer`, `test_switch_rejects_other_values`
- AC6 -> `test_list_counts_by_scope`, `test_page_counts_by_scope`, `test_counts_hide_invisible_projects`
- AC7 -> `ArchiveViews.test.tsx`: the list, restore and refusal tests
- AC8 -> `ArchiveViews.test.tsx`: the search and My tasks switch tests
- AC9 -> `ArchiveViews.test.tsx`: the project page and project list scope tests
- AC10 -> `test_archived_project_board_flag` and the board notice test in `ArchiveViews.test.tsx`
- AC11 -> `e2e/tests/archive-views.spec.ts`

## Decision log

- 2027-01-01: The new routes live in `tasks/archived_router.py`, not in `projects/router.py`. The project and team boards live in `boards/router.py`, so no existing router owns both paths.
- 2027-01-01: `counted_project_tasks()` takes the scope. Its default is the function of main, so the live counts mapping of packet 153 does not change.
- 2027-01-01: The project page scope choice reads the project again for a scope other than the default. So `ProjectOverview.tsx` changes by one component and one link.
