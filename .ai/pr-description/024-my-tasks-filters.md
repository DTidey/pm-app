## Summary
- Implements David's decision 2026-12-07: the next Increment 2 part (packet 024 brief). GATE-I2 passed (DEC-37).
- 06-delivery-and-acceptance, section 2.3, Increment 2 row (C): "selected board filters" and "selected search/My tasks basics". Search waits.
- API routes, all `interactive`, all reads. No new write and no migration:

| Method and path | Query parameters | Success | Errors |
|---|---|---|---|
| `GET /api/v1/projects/{project_id}/board` | packet 017: `done`, `sort`, `dir`, `limit`. New: `q`, `assignment`, `assignee` (repeated), `team` (repeated) | 200 `ProjectBoard`, filtered totals and Done window | 401, 403 (viewer), 404, 422 (bad value or `invalid_reference`) |
| `GET /api/v1/projects/{project_id}/board/columns/{status}` | as the board, and `cursor` | 200 `ColumnPage` | 400 `invalid_cursor` (also another filter), 401, 403, 404, 409 `column_changed`, 422 |
| `GET /api/v1/projects/{project_id}/board/people` | `limit`, `cursor` | 200 `CandidatePage` (names only) | 400, 401, 403 (viewer), 404 |
| `GET /api/v1/my-tasks` | `state` (repeated), `team` (repeated), `project` (repeated), `origin` (repeated), `limit`, `cursor` | 200 `MyTaskPage` | 400 `invalid_cursor`, 401, 403 (viewer), 422 (bad value or `invalid_reference`) |
| `GET /api/v1/my-tasks/filter-options` | none | 200 `MyTaskOptions` | 401, 403 (viewer) |

- Board filters (KX-03):
  - title or ID text: case-insensitive, with `%`, `_` and `/` escaped, 200 characters at most
  - one assignment mode: `anyone`, `me`, `unassigned`, or `people` with `assignee`
  - responsible teams.
- AND across fields, OR within one field. Every column total and the Done window count only the matching cards.
- A hidden team, a missing team and a person who is not eligible on the project give the same `422 invalid_reference`.
- Paging with filters (KX-04, DEC-40): the sealed cursor binds a SHA-256 digest of the canonical filter. The fingerprint covers the filtered loaded cards and the filtered total. A change only to cards outside the filter gives no `409`.
- My tasks (MY-01, AC-21): the tasks where the actor is a stored assignee, through `visible_tasks()`. Default: To Do, In Progress and Blocked, no archived task and no task of an archived project. Done comes only with `state=done`. Display ID descending. A Portfolio viewer gets `403` (new action `my_tasks.read`).
- Web screens:
  - Board (`/projects/<project_id>`): "Show filters" opens Title or ID (with Apply), Assigned to (with the people checkboxes for Selected people) and Responsible team. An applied-filter summary and Clear filters. The address holds `assignment`, `assignee` and `team`. The text stays in page memory (KX-07).
  - The board queue of packet 017 still runs every board request. A filter change starts a new filter generation: old-filter reads do not start, their answers change nothing, and reads in flight are aborted. Writes are never aborted.
  - Task page (`/tasks/<task_id>`): "Back to board" restores the sort and the filter keys. The board restores the text on "Back to board" and on the browser Back button.
  - My tasks (`/my-tasks`, and `/` for Contributors and administrators): state, work origin, team and project filters in the address. Rows with task links, "N of M shown" and Load more. Viewers keep the project list at `/`.
- The browser smoke test lands on My tasks and filters the board. It comes back from the task page with the text filter and opens My tasks.
- No change to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, the `e2e/` configuration, admin code, or the task move, reorder and rank code. No new dependency.

## Spec
- Spec: `docs/specs/024-my-tasks-filters.md`
- Test plan: `docs/test-plans/024-my-tasks-filters.md`
- PR draft path: `.ai/pr-description/024-my-tasks-filters.md`
- Requirements covered:
  - David's decision 2026-12-07, 06 section 2.3 Increment 2 row (C)
  - MY-01, KX-03 (project board), KX-01 (part), KX-04 paging guarantees with DEC-40, KX-05, KX-07 (filters), KX-09 (part), KX-10 (filtered neighbours), KX-11, TK-03, ON-03 (C part)
  - AC-21, AC-02, AC-04, AC-17, AC-18, POL-01, POL-03, DEC-29.5, DEC-11
  - AT-37 (C part), AT-16 (part), AT-11 (part), AT-61 (filtered counts bullet), AT-31 (part).

## Acceptance Criteria
- [x] AC1: The board and the column page filter by title/ID text, one assignment mode and responsible team. AND across fields, OR within one field. A task with several assignees is one card.
- [x] AC2: The text match is case-insensitive, and `%`, `_` and `/` match literally. Numbers and `T-<number>` match display ID prefixes. Over 200 characters or a NUL gives `422`. A blank term is no filter.
- [x] AC3: Filtered column totals and the Done window count only readable matching cards. No hidden task, team or person shows in a result, an option or a count.
- [x] AC4: A hidden team, a missing team and an ineligible person give the same `422 invalid_reference`. The `assignee` and `assignment=people` rules give `422`.
- [x] AC5: Filtered Load more returns each matching card once under every sort. A cursor of another filter gives `400`. A change in the filtered range or total gives `409`. A change outside the filter gives none.
- [x] AC6: The people route lists exactly the eligible people of the project, names only, in name order, with a total and a cursor. A viewer gets `403`, and an invisible project `404`.
- [x] AC7: My tasks lists the actor's readable assigned tasks once each. The default leaves out Done, archived tasks and tasks of archived projects. Done comes only when named.
- [x] AC8: My tasks filters by state, team, project and origin with AND and OR. A project filter excludes operational tasks. Hidden or missing references give `422`. Paging gives each row once, and another filter's cursor gives `400`.
- [x] AC9: My tasks, its total and its options never show tasks without project access, operational tasks of other teams or other people's tasks. A viewer gets `403` on both routes.
- [x] AC10: Every new route is in OpenAPI, interactive and in the route inventories, with `Cache-Control: no-store`.
- [x] AC11: Web: the filter bar works by keyboard and click. The address holds the mode, the people and the teams, never the text. Clear filters keeps the sort. The summary names the filters.
- [x] AC12: Web: Load more and column reloads send the shown filter. A filter change drops the queued and in-flight requests of the old filter.
- [x] AC13: Web: "Back to board" and the browser Back button restore the filters and the text. A board opened from the project list has no text. Free text never enters the address or the history state.
- [x] AC14: Web: `/` and `/my-tasks` show My tasks for Contributors and administrators, and `/` shows the project list for viewers. My tasks shows filters, linked rows, "N of M shown" and Load more, and its address keeps the filters.
- [x] AC15: Web: My tasks sends and applies nothing after it closes. A late `401` still ends the session, and a filter change drops old answers. User text renders as text.
- [x] AC16: README, CHANGELOG and the log record the packet. The browser smoke test lands on My tasks, filters the board and passes with `make e2e-dev`.

## Review round 2
- The Codex review of `de93ff0` found five issues. Each fix is a new commit with its own test:
  - `web/src/useMyTasks.ts`: each shown page keeps the filters and the load that produced it. Load more sends its cursor with those filters, waits while a filter reload is in flight, and applies only to the same page. A late `400` no longer replaces new results.
  - `web/src/useFilterOptions.ts`: a `401` on the team answer or on any people page ends the session at once. The loader sends nothing more.
  - `api/src/pm/modules/my_tasks/service.py`: the team and project options pass `visible_teams()` and `visible_projects()`, the selectors of the reference check. A retired team of a readable task is no longer offered to a Contributor.
  - `web/src/route.ts`, `web/src/App.tsx`: `useRoute()` counts each visit, also when only the query changes. My tasks is keyed by it, so "My tasks" resets the filters and Back restores them.
  - `api/src/pm/modules/boards/filters.py`: any `T-<digits>` term matches display IDs only. A too-long number matches nothing.
- Generalising check: the board queue binds Load more and column reloads to the filters and the generation of the shown answer (round 1). No other request combines a cursor of one filter with another filter. No other `401` waits for another request. Every option list now uses the selector of its reference check: board teams (`visible_teams()`), board people (`eligible_project_people()`), My tasks teams and projects.
- A mutation check put the round 1 `useMyTasks.ts` back. Two of the new My tasks tests then failed.

## Final round
- The branch merges `origin/main` (`b48b8c0`: packets 023 and docs-019-sync). Only `log/changelog-2026-12-07.md` had a conflict. Both entries stay, main first.
- The Codex review of `d7de727` found three issues. Each fix is a new commit with its own test. Each test fails on the old code:
  - `web/src/useMyTasks.ts`: the pending Load more belongs to the shown page that sent it. After a filter change, the new page loads its next page while the old request still waits. The late old answer neither changes the new results nor clears the new pending state.
  - `web/src/useBoard.ts`: a filter change drops the follow-up read of a reorder or a move. The write still reports its `403` or `409` reason, without a reload claim. The move, placement and rank rules of packets 017 and 023 do not change.
  - `api/src/pm/modules/my_tasks/router.py`: the states use the board order of `WorkflowState`. No `state` and an explicit selection of the default states share one cursor context. Both work origins and no `origin` also share one cursor context. Another effective filter still gives `400`.
- Generalising check:
  - The board column cursor already binds a canonical filter: sorted unique people and teams, and the trimmed text.
  - The people cursor binds the project.
  - The web sends My tasks filters in one canonical order.
  - The other write followed by a read is Create task. Its notice shows before the refresh, so a dropped refresh hides no feedback.

## Validation
- `make lint`: ruff, ruff format, mypy (strict), import-linter (4 contracts kept), `tsc` and ESLint pass.
- `make test` (final round, after the merge): 2534 pytest tests pass. The Docker tests ran on PostgreSQL 17 testcontainers, and none skipped. Vitest: 477 tests in 24 files pass. `vite build` and `check:no-eval` pass.
- `make security`: Bandit, pip-audit ("No known vulnerabilities found"), `npm audit` in `web/` and `e2e/` (0 vulnerabilities) pass.
- `make precommit`: ruff and ruff-format pass on every file.
- `make e2e-dev` with `PM_E2E_HTTPS_PORT=28424` (round 1), 28425 (round 2) and 28426 (final round): 10 passed each time. Each run removed every container, network, volume and image tag. `make e2e-clean` then found nothing to remove.
- The final round ran with the shared `.venv`, `UV_NO_SYNC=1` and `PYTHONPATH=<worktree>/api/src`. No install and no sync ran. The `.venv` did not change.
- `.github/scripts/validate_pr.py` passes with this draft as the PR body.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Notes:
  - No new write. Every new read goes through `visible_tasks()`, `visible_projects()`, `visible_teams()` or `eligible_project_people()`. A filter never widens a board: the project check (`404` and `403`) runs before the reference check.
  - New action `my_tasks.read` with deny by default. A Portfolio viewer gets `403`.
  - Filter values are enums, UUIDs or bounded text. The text is a bound parameter with escaped `LIKE` wildcards. Lists hold at most 50 values.
  - The free-text term is never in the page address or the history state (KX-07). It is in the API query string, which Nginx does not log (ARCHITECTURE.md 13) and Uvicorn does not log (no access log).
  - The people route holds names only, never email.
- Reviewer focus:
  - every count uses the same filtered selector as the cards (`boards/service.py`, `_on_board()`)
  - the filter generation and the abort in `web/src/useBoard.ts`.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Product decisions (PM-7 A, David, 2026-12-07)
David decided to keep the behaviour of the branch. The spec "Decision log" records it:
- Contributors and administrators land on My tasks at `/`. Portfolio viewers keep the project list.
- The board text term stays in page memory. The board restores it on a return from the task page (KX-07). It never goes to the page address or the history state.
- A hidden or missing filter value gives `422 invalid_reference`.
- Clear filters keeps the sort. Manual order still allows reorder while filters are active.
- My tasks sorts by display ID descending.
- Suspended people are not filter options, but their tasks still count as assigned.
- Only administrators can filter by retired teams.

## Open Risks
- Archive inclusion in My tasks is not built, because no archive operation exists on `main` (Increment 4). The default exclusion of archived work is built and tested through the stored flags.
- Team board filters (project and origin, and the explanation of the project filter) wait for team boards (Increment 3). Custom field filters wait for CF-13 (Increment 3).
- KX-07 "usable position": the scroll position and the loaded pages do not return. The filters and the sort return.
- The text filter checks every row of one project with `ILIKE`. No index serves it. KX-04 bounds a board at about 5,000 tasks, so we expect this to stay fast. The FIX-02 performance run (AT-32, Increment 7) checks it.
- No live update of a filtered board (RT-01, RT-02). ADR-0008 is Proposed.
- `web/src/adminAccess.test.tsx` (packet 018) is known to be flaky under load. This packet does not touch it.
- ARCHITECTURE.md 4.5, 5.3 and 10.2 do not yet describe the filters, the people route, My tasks and `my_tasks.read`. The spec lists each line under "Follow-ups".
- Migration: none. The next free revision stays `0007`.

Generated with [Claude Code](https://claude.com/claude-code)
