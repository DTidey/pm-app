# Add the My tasks page and the project board filters

**Spec file:** `docs/specs/024-my-tasks-filters.md`  
**Spec slug:** my-tasks-filters  
**Status:** In Progress  
**Owner:** DTidey  
**Date:** 2026-12-07

## Problem statement
- Problem:
  - Packet 019 stores assignees in `task_assignment`. No view reads them yet, except the card list of assignees.
  - There is no My tasks page (MY-01). Contributors and administrators land on the project list.
  - The project board has no filters (KX-03). Packet 017 left the filter binding of the column cursor and filtered reorder neighbours for this work.
  - 06-delivery-and-acceptance, section 2.3, Increment 2 row (C) names "selected board filters" and "selected search/My tasks basics".
- Decision: David (product owner) chose this scope on 2026-12-07 as an Increment 2 part (packet 024 brief). GATE-I2 passed (DEC-37).
- Goal:
  - A Contributor or administrator opens the application and sees the tasks assigned to them, with filters and Load more.
  - A board user filters the project board by title or ID text, by assignment and by responsible team. Counts, pages and Load more follow the filters.
  - A return from the task page restores the applied board filters.
- Affected area:
  - `pm.modules.boards`: the filter parameters, the filtered queries, the filter binding of the cursor and the people list of the filter
  - `pm.modules.my_tasks` (new): the My tasks list and its filter options
  - `pm.policy.selectors`: the eligible people of a project, shared with the assignee candidates
  - `web/src`: the board filter bar and the board request queue
  - `web/src`: the My tasks page, the landing page and the task page return
  - `e2e/tests`: the walk-through and the sign-in test, because the landing page changes
  - the tests, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-07.md`.
- Expected outcome: a Contributor signs in and sees "My tasks". The Contributor opens the board, filters it to "Me" and a team, opens a card and goes back. The board shows the same filters and the filtered counts.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| David's decision 2026-12-07 (packet 024 scope, Increment 2) | Decision of the product owner | This spec | Build My tasks and the project board filters |
| David's decision PM-7 A (2026-12-07) | Decision of the product owner | This spec, "Decision log" | Keep the landing page, the text memory, the `422` answer, the sort and reorder rules, the My tasks order and the filter options of this branch |
| 06, section 2.3, Increment 2 row | C | 06-delivery-and-acceptance.md | Part: "selected board filters" and "selected search/My tasks basics". Search waits. Refer to "Follow-ups" |
| MY-01 | C | 01-work-management.md, section 10 | Fixed My tasks page for Contributors and administrators, as their landing page. Viewers keep the project list. Stored assignees with current task access. Default: unarchived To Do, In Progress and Blocked tasks whose project is not archived. State, team, project and work-origin filters. Explicit Done inclusion. Each task once, with a direct link. No saved views. Archive inclusion waits (Increment 4) |
| KX-03 | C | 01-work-management.md, section 9.1 | Project board: title/ID text, one assignment mode (Anyone, Me, Unassigned, selected eligible people) and responsible team. AND across fields, OR within one field. Clear filters. Every option, count and result in the actor's scope. Filters apply to all columns and loaded pages. No saved views. Team board filters wait (Increment 3) |
| KX-01 | C | 01-work-management.md, section 9.1 | Part: the filter controls and the applied-filter summary come after Create task and Refresh, before the columns. Counts are computed before pagination |
| KX-04 and its paging guarantees | C (DEC-04, DEC-40) | 01-work-management.md, section 9.1 | "A page request is bound to the board, the column, the filters and the sort that the user sees." Load more and the column change check work on the filtered column. Refer to "Paging with filters" |
| KX-05 | C | 01-work-management.md, section 9.1 | "Label both the recent count and the complete authorised Done count under the other active filters." The Done window counts follow the filters |
| KX-07 | C | 01-work-management.md, section 9.2 | "Return to board restores the applied filters". The page address and the history state hold IDs and keys only. The free-text term stays in page memory only |
| KX-09 | C | 01-work-management.md, section 9.2 | Part: filters work by keyboard. "No filter matches" has its own message, apart from an empty column |
| KX-10 | C | 01-work-management.md, section 9.3 | "When filters are active, a reorder places the card relative to its visible neighbours." The reorder sends the loaded neighbours. The reorder service does not change |
| KX-11 | C | 01-work-management.md, section 9.3 | The sort applies within the filtered column. "My tasks and search keep their own sort rules." |
| TK-03, ON-03 | C | 01-work-management.md, sections 3 and 10.1 | "Me" and "selected people" match stored assignees. "Unassigned" means no stored assignment (`unassigned_outstanding`) |
| AC-21 | C | 03-access-control.md, section 2 | Contributors and administrators use My tasks. Every row, label and count needs current task access. A Portfolio viewer gets `403` |
| AC-02, AC-04, AC-17, AC-18 | C | 03-access-control.md, section 2 | Every query uses `visible_tasks()`. Assignment never gives access. Operational tasks only for team members and administrators |
| POL-01, POL-03 | C | ARCHITECTURE.md 4.5 | Every result, count and option comes from the policy selectors. Counts come from the same selector before pagination |
| DEC-29.5 | C | 07-decision-register.md | `Cache-Control: no-store` on every new response. The page address holds IDs and option keys only |
| DEC-11 | C | 07-decision-register.md | No new dependency |
| AT-37 | C / P | 06-delivery-and-acceptance.md, section 5.6 | C part: pagination with filters. Complete counts stay correct, and hidden records stay hidden |
| AT-16 | C | 03-access-control.md, section 5.1 | Part: an assigned task of a restricted project does not appear in My tasks, options or counts for an ungranted user |
| AT-11 | C | 06-delivery-and-acceptance.md, section 5.3 | Part: a task with several assignees is one row in My tasks and one card on a filtered board |
| AT-61 | C | 06-delivery-and-acceptance.md, section 5.10 | Part: "The system must compute filtered column counts before pagination." The custom field bullets wait (Increment 3) |

This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. "Follow-ups" lists the document changes.

## Scope
In scope:
- Board filter parameters on `GET /api/v1/projects/{project_id}/board` and `GET /api/v1/projects/{project_id}/board/columns/{status}`.
- `GET /api/v1/projects/{project_id}/board/people`: the eligible people that the assignment filter offers.
- `GET /api/v1/my-tasks` and `GET /api/v1/my-tasks/filter-options`.
- The filter binding of the column cursor (KX-04).
- Web:
  - the board filter bar, the filters in the page address and the old-filter cancel in the board queue
  - the My tasks page, the landing page and the task page return.
- The browser smoke test: the landing page is My tasks, and the walk-through filters the board.
- Tests for each role, scope, each filter field, paging and the column change check, with at least three adversarial cases.

Out of scope / non-goals. "Follow-ups" names the C rules that each item touches.
- Team boards and their filters: project, Project/Operational origin and the explanation of the project filter (Increment 3).
- Custom field filters (CF-13, AT-61 custom field bullets, Increment 3).
- Global search (FND-01). No C rule makes it part of these views.
- Archive inclusion in My tasks. No archive operation exists on `main` (Increment 4, AC-14, D-04).
- Saved personal views. KX-03 and MY-01 forbid them.
- Live updates (RT-01 to RT-07), the inbox (NT-03) and notifications.
- Changes to the task move, reorder or rank code (packets 017 and 023).
- Admin code. Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. Changes to `.github/`, Dependabot files or the e2e configuration files.
- A database migration. Refer to "Indexes".
- Any new dependency.

## Assumptions
- "Eligible people" of a project board are the people who can become a new assignee of a task of that project.
  - These are enabled Contributors and administrators who can read the project (TK-03.P, packet 019 `eligible_assignees()`).
  - The filter offers these people and accepts only these people.
- A stored assignee who is no longer eligible, for example a suspended user, is not offered. "Anyone" and "Unassigned" still count that assignment as stored. ON-02 and ON-03 flag such people later (P).
- "Unassigned" means no stored assignment, the C definition of `unassigned_outstanding` (ON-03).
- The team filter offers the teams of `GET /api/v1/teams`: the teams that are not retired, and every team for an administrator.
- The title/ID text matches:
  - the title, case-insensitive, anywhere in the title
  - for a number such as `104`, also the display numbers that start with it (FND-01 display-ID rule)
  - for a term such as `T-104` (any case), the display numbers that start with `104`, and no title. A `T-` term with more digits than a display ID matches nothing (review round 2).
- My tasks keeps its own sort rule (KX-11): display ID descending, so the newest task comes first. A display ID never changes, so paging is stable.
- "Parent is not archived" (MY-01) means: the task has no archive flag, and its project, if any, has no archive flag. An operational task has no project parent.
- A Contributor gets no operational task of a retired team (DEC-32.1). An administrator reads every task, so an administrator can see such a task in My tasks.

## Proposed behavior / API

### Public interface
- `pm.modules.boards`:
  - `schemas.py`: `AssignmentMode` and `BoardFilter`.
  - `filters.py` (new): the filter conditions, the reference check and the filter digest.
  - `paging.py`: `ColumnContext` gains `filter`. The cursor binds the filter digest.
  - `service.py`: the board, the column page and `board_people()` apply the filter.
  - `router.py`: the filter parameters and `GET /api/v1/projects/{project_id}/board/people`. The people route reuses `CandidatePage` and the candidate paging of packet 019.
- `pm.modules.my_tasks` (new): `schemas.py`, `service.py` and `router.py`.
- `pm.policy.selectors`: `eligible_project_people(project_id)`. `eligible_assignees()` uses it.
- `pm.policy.actions`: `Action.MY_TASKS_READ` (`my_tasks.read`), allowed for an enabled Contributor or administrator, with no record.
- `pm.main`: the new router.
- `web/src`: `boardFilters.ts`, `BoardFilterBar.tsx`, `useFilterOptions.ts`, `myTasksApi.ts`, `useMyTasks.ts`, `MyTasks.tsx`, and changes to `api.ts`, `boardApi.ts`, `teamsApi.ts`, `useBoard.ts`, `Board.tsx`, `BoardColumn.tsx`, `route.ts`, `TaskDetail.tsx`, `App.tsx` and `styles.css`.

### Board filters
Query parameters on the board and on the column page:

| Parameter | Values | Meaning |
|---|---|---|
| `q` | 1 to 200 characters after the outer spaces are removed | Title or ID text. A blank value is the same as no value |
| `assignment` | `anyone` (default), `me`, `unassigned`, `people` | One assignment mode |
| `assignee` | 1 to 50 user UUIDs, repeated | The selected people. Only with `assignment=people`, and required there |
| `team` | 1 to 50 team UUIDs, repeated | The responsible teams |

- Different fields combine with AND. Values within one field combine with OR.
- `me`: the actor is a stored assignee. `people`: at least one selected person is a stored assignee. `unassigned`: the task has no stored assignee.
- The text match uses `ILIKE` with the escape character `/`. SQLAlchemy `icontains(..., autoescape=True)` escapes `%`, `_` and `/` in the term. The term is a bound parameter.
- `q` holds no NUL character and no unpaired surrogate (`StorableText`).
- Answers:
  - `422` (validation) for each of these:
    - a `q` longer than 200 characters
    - an unknown `assignment`
    - a value that is not a UUID, or more than 50 values
    - `assignee` without `assignment=people`, and `assignment=people` without `assignee`.
  - `422 invalid_reference` for a team that the actor cannot see, a missing team, and a person who is not an eligible person of the project. The answer is the same for a missing and a hidden record.
  - The other answers do not change (`401`, `403` for a viewer, `404` for an invisible project, `400 invalid_cursor`, `409 column_changed`).
- The filter applies to every column. Each column `total` counts the filtered cards before the limit (KX-01, AT-61). The Done window `recent_total` and `all_total` count the filtered Done cards (KX-05).
- The sort (KX-11) applies within the filtered column.

### Paging with filters (KX-04, DEC-40)
- The cursor binds a filter digest: SHA-256 over the canonical filter (the trimmed text, the mode, and the sorted people and teams). A cursor used with another filter gives `400 invalid_cursor`. The cursor stays encrypted, so the digest never leaves the server in readable form.
- The fingerprint covers the filtered loaded cards and the filtered column total. So a filtered column has its own total and its own fingerprint.
- The column change check (DEC-40) works on the filtered column:
  - A card that enters, leaves or moves within the filtered loaded range gives `409 column_changed`. This includes a card that starts or stops matching the filter, for example after an assignee change.
  - A change of the filtered total gives `409`.
  - A change only to cards that do not match the filter keeps the filtered range and total. The next page then continues without `409`.
- The keyset anchor is the last loaded card. The next page starts after it in the filtered order.

### Board people list
`GET /api/v1/projects/{project_id}/board/people?limit=&cursor=`:
- `200` with `CandidatePage` (packet 019): `items` (`id`, `name`), `total` and `next_cursor`, in name and ID order. No email.
- The same people as the assignee candidates of a task of this project.
- `limit` 1 to 200, default 50. The cursor holds the ID of the last person, bound to the project.
- `401`, `403` for a viewer of a visible project, `404` for a missing or invisible project, `400 invalid_cursor`.

### My tasks
`GET /api/v1/my-tasks?state=&team=&project=&origin=&limit=&cursor=`:

| Parameter | Values | Meaning |
|---|---|---|
| `state` | `todo`, `in_progress`, `blocked`, `done`, repeated | Default: `todo`, `in_progress` and `blocked`. Done comes only when the request names it |
| `team` | 1 to 50 team UUIDs, repeated | The responsible teams |
| `project` | 1 to 50 project UUIDs, repeated | The projects. A project filter excludes operational tasks |
| `origin` | `project`, `operational`, repeated | The work origin. Both values are the same as no value |
| `limit` | 1 to 200, default 50 | The page size |
| `cursor` | from `next_cursor` | The next page |

- The rows: tasks where the actor is a stored assignee, through `visible_tasks()`. The task and its project have no archive flag.
- Each task comes once. The query reads `task_assignment` for the actor only, and its key is (task, user).
- Order: display ID descending. The cursor holds the display number of the last row, bound to the filter digest. A cursor of another filter gives `400 invalid_cursor`.
- The total and the page come from one snapshot.
- `200` with `MyTaskPage`: `items`, `total`, `next_cursor`. Each item has `id`, `display_id`, `title`, `status`, `team` (`id`, `name`) and `project` (`id`, `display_id`, `name`, or null).
- `401` without a session. `403 forbidden` for a Portfolio viewer (AC-21). `422` for a bad value. `422 invalid_reference` for a team that the actor cannot see and for a project that the actor cannot see or that is missing.

`GET /api/v1/my-tasks/filter-options`:
- `200` with `teams` (`id`, `name`) and `projects` (`id`, `display_id`, `name`), each in name and ID order.
- The options are the teams and projects of the actor's own My tasks rows in every state. So every option is in the actor's scope and gives at least one row.
- Review round 2: the options pass the same selectors as the reference check, `visible_teams()` and `visible_projects()`. A readable task of a retired team does not offer that team to a Contributor. An administrator still gets it.
- `401`, and `403` for a Portfolio viewer.

### Indexes
- No migration. The next revision stays free (`0007`). The newest revision on `main` is `0006_task_detail`.
- The board queries read one project. `ix_task_project_board` (`project_id`, `workflow_state`, `project_board_rank`, `id`) limits them to that project. KX-04 names 5,000 tasks as the largest board. The text match then checks at most these rows.
- The assignment conditions use the primary key of `task_assignment` (`task_id`, `user_id`).
- My tasks starts from `ix_task_assignment_user` and joins `task` by its primary key. One person holds a small part of the 50,000 tasks of FIX-02.
- A trigram index belongs to global search (FND-01), which searches all tasks. Refer to "Follow-ups".

### Web: board filters
- The filter bar comes after Create task, Refresh and Sort by, before the columns (KX-01). "Show filters" opens the controls:
  - "Title or ID": a text field with an Apply button. Enter also applies.
  - "Assigned to": a select with Anyone, Me, Unassigned and Selected people. Selected people shows a checkbox for each eligible person.
  - "Responsible team": a checkbox for each team.
  - "Clear filters": shows while a filter is active. It removes every filter and keeps the sort.
- The applied-filter summary: "Filters: <list>." or "No filters.".
- A change applies at once and loads the board again. "Selected people" applies when at least one person is checked.
- The page address holds `assignment`, `assignee` and `team`, with the sort keys (DEC-29.5). `history.replaceState()` writes it. The text term is never in the address or in the history state (KX-07).
- The text term stays in page memory for each project while the user is signed in. The board restores it only on a return from the task page: "Back to board" or the browser Back button. A board opened from the project list starts without a text term. Sign-out, an account switch and a page load drop the memory.
- Before a card link opens a task, the board writes `{projectId, query}` (IDs and keys only) to its own history entry. "Back to board" pushes the same state. The board restores the text only when its entry holds this state for the same project.
- An unknown or malformed filter value in the address is dropped. A `422 invalid_reference` answer shows "A filter is not available. Clear filters to see the board." with Clear filters.
- A filtered column with no card shows "No tasks match the filters." An unfiltered empty column keeps "No tasks.".
- The heading count of a column is the filtered total. "N of M shown" uses it too.
- The filter options come through the board queue, like every board request. They load once, when the controls open. The controls open at once when the address names people or teams.

### Web: old-filter cancel
Every board request still runs in the packet 017 queue. A filter change adds these rules:
- A board answer applies only when its filter is still the chosen filter.
- A column request (Load more or a column reload) of an answer with another filter does not start. Its answer applies only when the filter of its answer is still the chosen filter.
- The filter change aborts the reads in flight (`AbortSignal`). Writes are never aborted. A write answer still shows its message, and the reload after it uses the chosen filter.
- So no late answer from an old filter changes the board.

### Web: My tasks
- The address `/my-tasks` opens My tasks. The address `/` opens My tasks for a Contributor or an administrator, and the project list for a Portfolio viewer (MY-01).
- The user bar has "My tasks" (Contributors and administrators) and "Projects".
- Filters:
  - "State" checkboxes. To Do, In Progress and Blocked start checked. Done starts unchecked. At least one state stays checked.
  - "Responsible team" and "Project" checkboxes from the filter options.
  - "Work origin": Any, Project work or Operational work.
- The address holds `state`, `team`, `project` and `origin` (IDs and keys only). The default states add nothing.
- Each row shows the display ID, the title as a link to the task page, the status, the project or "Operational", and the team.
- "N of M shown" and "Load more" while more rows exist. "No tasks are assigned to you." without filters. "No tasks match the filters." with filters.
- Request rule (packet 019): the page sends no request and applies no answer after the user leaves it. A late `401` still ends the session. A filter change drops the answers of the old filter.

### Web: return from the task page
- The task page "Back to board" keeps the sort and the filters of the board that opened it. It parses the history state again and writes only valid keys.

### Examples
```text
GET /api/v1/projects/<P>/board?assignment=me&team=<Platform>                -> 200 columns with filtered totals
GET /api/v1/projects/<P>/board?q=50%25_off                                  -> 200 titles that contain "50%_off" literally
GET /api/v1/projects/<P>/board?q=T-12                                       -> 200 T-12, T-120 ... no title match
GET /api/v1/projects/<P>/board?assignment=people&assignee=<suspended user>  -> 422 {"type": "invalid_reference", ...}
GET /api/v1/projects/<P>/board?assignee=<Ada>                               -> 422 (assignee needs assignment=people)
GET /api/v1/projects/<P>/board/columns/todo?assignment=me&cursor=<cursor of assignment=anyone> -> 400 invalid_cursor
GET /api/v1/projects/<P>/board/people                                       -> 200 {"items": [{"id": "...", "name": "Ada"}], "total": 3, "next_cursor": null}
GET /api/v1/my-tasks                                                        -> 200 {"items": [...], "total": 4, "next_cursor": null}
GET /api/v1/my-tasks?state=done&origin=operational                          -> 200 operational Done tasks of the actor
GET /api/v1/my-tasks                                         (Portfolio viewer) -> 403 {"type": "forbidden", ...}
GET /api/v1/my-tasks/filter-options                                         -> 200 {"teams": [...], "projects": [...]}
```

## Acceptance criteria
- AC1: The board and the column page filter by title/ID text, by one assignment mode and by responsible team. Fields combine with AND and values within one field with OR. `me`, `people` and `unassigned` use the stored assignees. A task with several assignees is one card.
- AC2: The text filter is case-insensitive. `%`, `_` and `/` in the term match literally. A number also matches display ID prefixes, and `T-<number>` matches display ID prefixes only. A term over 200 characters, or with a NUL character, gives `422`. A blank term is no filter.
- AC3: Each filtered column `total` and the Done window counts count only filtered cards that the actor can read. No hidden task, team or person shows in a result, an option or a count.
- AC4: A hidden team, a missing team and a person who is not eligible on the project give the same `422 invalid_reference`. An `assignee` without `assignment=people`, and `people` without `assignee`, give `422`.
- AC5: Load more with filters returns each matching card once under every sort. A cursor used with another filter gives `400 invalid_cursor`. A change in the filtered loaded range or the filtered total gives `409 column_changed`. A change only to cards that do not match gives no `409`.
- AC6: `GET /api/v1/projects/{project_id}/board/people` lists exactly the eligible people of the project, names only, in name order, with a total and a working cursor. A viewer gets `403` and an invisible project `404`.
- AC7: `GET /api/v1/my-tasks` lists the actor's assigned tasks that the actor can read, once each. The default is unarchived To Do, In Progress and Blocked tasks whose project is not archived. Done comes only when the request names it.
- AC8: My tasks filters by state, team, project and work origin, with AND and OR. A project filter excludes operational tasks. A hidden or missing team or project gives `422 invalid_reference`. Paging returns each row once, and a cursor of another filter gives `400`.
- AC9: These tasks do not show in My tasks, its total or its filter options:
  - an assigned task of a restricted project without a grant
  - an operational task of another team
  - a task assigned to another person.

  A Portfolio viewer gets `403` on both My tasks routes.
- AC10: Every new route is in OpenAPI under `/api/v1`, interactive and in the route inventories. Every answer has `Cache-Control: no-store`.
- AC11: Web: the filter bar changes the board by keyboard and by click. The address holds the assignment mode, the people and the teams, never the text. Clear filters removes every filter and keeps the sort. The summary names the applied filters.
- AC12: Web: Load more and column reloads send the filter of the shown answer. A filter change drops the queued and in-flight requests of the old filter, so no old answer changes the board.
- AC13: Web: "Back to board" and the browser Back button restore the filters and the text term. A board opened from the project list has no text term. Free text never enters the page address or the history state.
- AC14: Web: `/` and `/my-tasks` show My tasks for Contributors and administrators. `/` shows the project list for a Portfolio viewer. My tasks shows its filters, the rows with task links, "N of M shown" and Load more. Its address keeps the filters.
- AC15: Web: My tasks sends no request and applies no answer after the user leaves it. A late `401` still ends the session. A filter change drops the answers of the old filter. All user text renders as text.
- AC16: `README.md` lists the new routes and parameters. `CHANGELOG.md` and `log/changelog-2026-12-07.md` record the packet. The browser smoke test lands on My tasks, filters the board and passes with `make e2e-dev`.

## Security considerations
- Auth/authz impact:
  - No new write. Every new read uses `visible_tasks()`, `visible_projects()`, `visible_teams()` or `eligible_project_people()`.
  - The board routes keep `project.board.read`. A viewer gets `403`, and an invisible project `404`.
  - My tasks needs the Contributor or administrator role (AC-21). Assignment never opens a task (AC-04).
  - A filter value that the actor cannot see gives the same answer as a missing one, so the answer discloses nothing.
- Input handling or injection risk:
  - Every parameter is an enum, a UUID or bounded text. The text is a bound parameter, and the `LIKE` wildcards are escaped. Lists hold at most 50 values.
  - The cursor binds the filter digest and stays sealed (packet 017). The My tasks cursor holds a display number, checked as a BIGINT.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - The people list holds names only, never email. It lists the people who can read the project, which a board reader can already infer from the assignee candidates.
  - The free-text term is never in the page address or the history state (KX-07, DEC-29.5). It is in the API query string. Nginx logs the path without the query string (ARCHITECTURE.md 13), and Uvicorn writes no access log.
  - The text memory of the board drops on sign-out and on an account switch.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers:
  - Check that every count comes from the same filtered selector as the cards.
  - Check that a hidden team and a missing team give the same `422`.

## Edge cases
- A term with `%`, `_`, `/` and `\`.
- A term of 200 characters and of 201 characters. A term of spaces only.
- `T-` with no number, `t-0012`, and a number with 19 digits.
- "Me" for a user with no assignment.
- A task with three assignees under "people" with two of them selected.
- A suspended assignee: not offered, refused as a filter value, still counted as a stored assignee.
- A Done task older than 30 days under a filter.
- A filter that matches nothing: every column shows "No tasks match the filters.".
- My tasks for a task in an archived project and for an archived task.
- A My tasks team filter with a retired team for an administrator.
- A filter change while Load more waits in the board queue.

## Test guidance
- AC1 -> `api/tests/test_board_filters_api.py` (the field and combination tests)
- AC2 -> `api/tests/test_board_filters_api.py` (the text tests)
- AC3 -> `api/tests/test_board_filters_api.py` (the scope and count tests)
- AC4 -> `api/tests/test_board_filters_api.py` (the reference tests)
- AC5 -> `api/tests/test_board_filter_paging_api.py`
- AC6 -> `api/tests/test_board_filters_api.py` (the people tests)
- AC7 -> `api/tests/test_my_tasks_api.py` (the default and inclusion tests)
- AC8 -> `api/tests/test_my_tasks_api.py` (the filter and paging tests)
- AC9 -> `api/tests/test_my_tasks_api.py` (the scope tests)
- AC10 -> `api/tests/test_route_protection.py`, `api/tests/test_viewer_team_exposure.py`, `api/tests/test_my_tasks_api.py` (OpenAPI)
- AC11 -> `web/src/BoardFilters.test.tsx`, `web/src/boardFilters.test.ts`
- AC12 -> `web/src/BoardFilters.test.tsx` (the cancel tests)
- AC13 -> `web/src/BoardFilters.test.tsx` (the return tests), `web/src/route.test.ts`
- AC14 -> `web/src/MyTasks.test.tsx`, `web/src/App.test.tsx`, `web/src/route.test.ts`
- AC15 -> `web/src/MyTasks.test.tsx` (the close, 401 and filter tests)
- AC16 -> `tests/test_workflow_docs.py`, `make e2e-dev`

## Follow-ups
C rules that this packet touches but does not complete:
- KX-03 (C): team board filters by project and by Project/Operational origin. "A project filter excludes operational work and explains that result" applies there. Team boards come in Increment 3.
- KX-03 and CF-13 (C): custom field filters. AT-61 custom field bullets (Increment 3).
- MY-01 (C): explicit archive inclusion. No archive operation exists on `main`. It comes with archive and restore (Increment 4, AC-14, D-04, AT-25 to AT-27).
- FND-01 (C): global search, with indexed queries. A trigram index (`pg_trgm`) or another index decision belongs to it. AT-137 (search part) waits.
- KX-07 (C): "usable position" in the return to the board: the scroll position and the loaded pages. The filters and the sort return now.
- KX-09 (C): the narrow-screen column selector with counts. The filter bar wraps on narrow screens, but no column selector exists yet.
- RT-01, RT-02 (C): live updates of a filtered board. A live change in the filtered loaded range sends the new range (KX-04 guarantee 4). ADR-0008 is Proposed.
- ON-02, ON-03 (P parts): flags for ineligible stored assignees, and the task filter for outstanding work with no active eligible assignee.
- NT-03 (C): the inbox. My tasks does not show notifications.

Document changes for a separate docs packet. This packet must not edit these documents:
- 07-decision-register: record David's decision 2026-12-07 (packet 024 scope) and the answers to "Questions for David" in the PR draft.
- ARCHITECTURE.md 4.5: record the selector `eligible_project_people()`.
- ARCHITECTURE.md 5.3, "Pagination": record that the cursor binds a filter digest and that the fingerprint covers the filtered range and the filtered total.
- ARCHITECTURE.md 10.2: record the filter parameters, the people route and the My tasks routes.
- 01-work-management, section 10: record the My tasks sort rule (display ID descending).

## Decision log
- 2026-12-07: a filter value that the actor cannot see gives `422 invalid_reference`, not a silent drop. The brief says "refused if sent". A missing and a hidden value get the same answer, so nothing is disclosed. The web drops malformed address values and offers Clear filters for a `422`.
- 2026-12-07: the free-text term stays in page memory only. KX-07 (C, DEC-29) says so, and it wins over the brief's "Filters stay in the URL". The board restores the term only on a return, so a board opened from the project list does not show an old term.
- 2026-12-07: the cursor binds a SHA-256 digest of the canonical filter, not the filter itself. The digest has a fixed length, so a 200-character term cannot make the cursor too long.
- 2026-12-07: DEC-40 applies to the filtered column. A filtered column has its own total and fingerprint. A change to cards outside the filter keeps the filtered range, so the next page is still correct.
- 2026-12-07: no migration. The board filter reads one project through `ix_task_project_board`, and My tasks starts from `ix_task_assignment_user`. A trigram index helps only a search over all tasks.
- 2026-12-07: My tasks sorts by display ID descending. KX-11 says that My tasks keeps its own sort rule, and MY-01 gives none. A display ID never changes, so the keyset paging is stable.
- 2026-12-07: My tasks options come from the actor's own rows. Every option is then in scope and gives a result. The server still accepts any team or project that the actor can see.
- 2026-12-07: the state filter and the Done inclusion are one parameter. The default leaves Done out. A request that names `done` includes it explicitly.
- 2026-12-07: a filter change aborts only reads. An aborted write can still commit on the server, and the user then gets no answer.
- 2026-12-07: the old-filter rule uses a filter generation, not the filter value. A change from A to B and back to A must still drop the first A read.
- 2026-12-07: the filter options load when the controls open, not when the board opens. Options at mount add queue requests before any user action.
- 2026-12-07: the board marks its history entry only when a card link opens a task, not on mount. An account switch must leave the history state empty (DEC-29.5).
- 2026-12-07 (review round 2, Codex): each shown My tasks page keeps the filters and the load that produced it. Load more waits while a replacement load is in flight. Its answer applies only to the same shown page. A late `400` of an old cursor then cannot replace new results.
- 2026-12-07 (review round 2, Codex): the board filter options loader handles a `401` right after each answer. It does not wait for the people pages after a team `401`.
- 2026-12-07 (review round 2, Codex): every option list uses the selector of its reference check. The My tasks team and project options now pass `visible_teams()` and `visible_projects()`. The board teams (`GET /api/v1/teams`) and people already did.
- 2026-12-07 (review round 2, Codex): `useRoute()` counts each visit, also when only the query changes, and My tasks is keyed by it. "My tasks" from a filtered address resets the filters, and Back restores them.
- 2026-12-07 (review round 2, Codex): any `T-<digits>` term is an ID-only term. A number with more digits than a display ID matches nothing.
- 2026-12-07 (PM-7 A, David): the behaviour of the branch stays. David decided these points:
  - Contributors and administrators land on My tasks at `/`. Portfolio viewers keep the project list.
  - The board text term stays in page memory. The board restores it on a return from the task page (KX-07). It never goes to the page address or the history state.
  - A hidden or missing filter value gives `422 invalid_reference`.
  - Clear filters keeps the sort. Manual order still allows reorder while filters are active.
  - My tasks sorts by display ID descending.
  - Suspended people are not filter options, but their tasks still count as assigned.
  - Only administrators can filter by retired teams.
- 2026-12-07 (final round, Codex): the pending state of a My tasks Load more belongs to the shown page that sent it. A late answer of an old filter neither blocks nor clears the Load more of the new page.
- 2026-12-07 (final round, Codex): a filter change drops the follow-up read of a reorder or a move. The write still reports its `403` or `409` reason. The reason then has no reload claim. The move, placement and rank rules of packets 017 and 023 do not change.
- 2026-12-07 (final round, Codex): My tasks states use the board order of `WorkflowState`. No `state` and an explicit selection of the default states are one filter with one cursor context.
- 2026-12-08 (final round, Codex, PM-8 A): both work origins and no `origin` are one filter with one cursor context. One origin is another filter.
