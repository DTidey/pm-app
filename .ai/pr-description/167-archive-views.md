## Summary

Spec: `docs/specs/167-archive-views.md`

This packet is build packet I4-13 of `docs/specs/147-increment-4-design.md` (DEC-62.18). It adds:

- the archived view with two entry points (DEC-62.6)
- the archive switch of search and My tasks (DEC-62.5)
- the task counts by archive scope (DEC-62.7).

It adds no write route and no migration.

- `GET /api/v1/projects/{project_id}/archived-tasks` and `GET /api/v1/teams/{team_id}/archived-tasks` list the effectively archived tasks (D-06 Archived only), newest first, with labels and a restore permission.
- `archive_scope` (`unarchived_only` by default, `include_archived`) on search, My tasks and the My tasks filter options. The cursor context holds the scope.
- The counts of the project list and the project page follow the archive scope. An archived project page shows zero by default.
- The web adds the archived task lists with Restore and the "Include archived" checkbox. It also adds the scope choices and the notice of the board of an archived project.

## Changes

- API:
  - `api/src/pm/modules/tasks/archived_router.py`, `archived_views.py` and `archived_schemas.py`: the two archived list routes, registered in `main.py` after the task router.
  - `api/src/pm/modules/tasks/enums.py`: `ArchiveSwitch` with the two switch values.
  - `api/src/pm/modules/search/`: the switch, the scope in the cursor context and `archived` on each project result.
  - `api/src/pm/modules/my_tasks/`: the switch on the list and the filter options, and the scope in the cursor context.
  - `api/src/pm/policy/selectors.py`: `counted_project_tasks(actor, scope)`. The default is the function of main.
  - `api/src/pm/modules/projects/service.py` and `router.py`: the list counts follow the list scope. `GET /api/v1/projects/{project_id}` takes `archive_scope`.
  - `api/src/pm/modules/boards/`: `archived` on the board project.
- Web:
  - New: `ArchivedTasks.tsx`, `archiveViewsApi.ts`, `IncludeArchived.tsx` and `ProjectCountScope.tsx`.
  - `route.ts` and `App.tsx`: `/projects/{id}/archived` and `/teams/{id}/archived`.
  - `Search.tsx`, `useSearch.ts`, `searchApi.ts`, `MyTasks.tsx`, `useMyTasks.ts` and `myTasksApi.ts`: the switch.
  - `ProjectList.tsx` and `projectsApi.ts`: the scope choice and the "Project archived" label.
  - `ProjectOverview.tsx`: the scoped counts component and an "Archived tasks" link. No other change.
  - `Board.tsx` and `boardApi.ts`: the notice and the "Archived tasks" links.
- Tests: `api/tests/test_archive_views_api.py`, `web/src/ArchiveViews.test.tsx` and `e2e/tests/archive-views.spec.ts`. The route, snapshot and cursor inventories get appended entries.
- Docs: the spec, the test plan, the changelog fragment, the log and this draft.

## Tests

- [x] AC1: The project archived list holds only effectively archived tasks of a readable project, newest first, with labels, `scope_revision` and `can_restore`. A viewer gets `403`. A hidden or missing project gets `404`.
- [x] AC2: The team archived list holds the effectively archived project and operational tasks of the team that the reader can read. A viewer, a nonmember, a member of a retired team and a missing team get `404`, also with a bad query.
- [x] AC3: Search with `include_archived` adds the archived projects and effectively archived tasks that the reader can read. The FND-01 order does not change. Each project result holds `archived`.
- [x] AC4: My tasks and its filter options with `include_archived` add the effectively archived rows and projects that the reader can read, newest first, with labels.
- [x] AC5: A cursor of one scope gives `400` in the other scope, on search and My tasks. An `archive_scope` value other than the two switch values gives `422`.
- [x] AC6: The counts of the project list and the project page follow the scope. An archived project page shows zero under the default scope. No count holds a hidden project.
- [x] AC7: The web archived lists show the rows with labels, links and restore controls. Restore sends the scope revision and reads the list again.
- [x] AC8: Search and My tasks show the "Include archived" checkbox. The request and the address hold the value only.
- [x] AC9: The project list and the project page offer a scope choice, and the counts follow it.
- [x] AC10: The board of an archived project shows empty columns and a notice with a link to the project page.
- [x] AC11: A Playwright test runs the archived view, search and My tasks with the switch, with the axe scan of each screen.

AT cases: the test plan maps the 53 I4-13 child cases of `docs/acceptance/increment-4-catalogue.md` to tests. `test_d06_truth_table` runs the six D-06 rows through each view and scope (AT-121.11 to AT-121.44).

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- The new routes are reads through the policy selectors. The archive condition, the total and the paging come after them (AC-21, POL-03).
- A Portfolio viewer gets `403` on the project list and `404` on the team list (AC-02, AT-41).
- `archive_scope` is an enum. The cursor binds the entry point, the ID and the scope.
- No new dependency, secret or write route.

## Items for the approver

- Counts by scope: this packet reads "the list and page" of the build plan row as the project list and the project page. Spec 147, Decision 7 and DEC-62.7 name both, so the reading needs no new decision.
- P statement (this packet): the archived lists use display ID descending, the order of My tasks (DEC-44.6). Spec 147 names no order.
- New (this packet): `archived` on the search project result and on the board project. The web needs them for the label and the board notice.
- New (this packet): the My tasks filter options take `archive_scope`, so an archived project is a choice only under Include archived (D-06).
- The project entry point refuses a viewer with `403`, as the project board does. The team entry point gives `404`, as the team board does.
- No P statement of spec 147 changes.

## Not in this PR (Follow-ups)

- I4-12c: the LIF-03 suite, with the boards and counts parts of AT-121.
- I4-17: the fixture rows of the AT-121 cases. The tests of this packet build the same D-06 rows themselves.
- Live refresh of an open archived list. The list reads again on Refresh and after its own restore. A live update of the list is not in spec 147.
- ARCHITECTURE.md records the routes of each packet. The docs packet of Increment 4 can add the two archived list routes.

## Checks

All checks ran on `80da0ce7`, after the merge of `origin/main` `256d105d`. The last commit changes this draft only.

- [x] `UV_NO_SYNC=1 make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 make test` (full): pytest 6,384 passed with no failure. Vitest 2,139 tests in 94 files pass. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 make security`: Bandit reports no issue. pip-audit and npm audit in `web/` and `e2e/` report no vulnerability.
- [x] `UV_NO_SYNC=1 make changelog-check`: 22 fragment files and the Unreleased section pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev` (full): 161 passed, 1 failed. Both tests of `archive-views.spec.ts` ran and passed, and their 5 axe-core scans report 0 violations.
  - The failure was `at108-session-expiry.spec.ts`: the Dex sign-in text did not show within 20 seconds, while the full `make test` ran in parallel.
  - The same test alone passed, with 38 passed including its dependencies. Each cleanup left no container, network, volume or image tag.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main` `256d105d`, head `HEAD`) prints "PR validation passed." on `80da0ce7` and on the final tip.
