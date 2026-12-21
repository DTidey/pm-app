# Add the team board read API

**Spec file:** `docs/specs/075-team-board-read-api.md`  
**Spec slug:** team-board-read-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-21

## Problem statement

- Increment 3 is "Daily team working". A team works from one board that holds its project work and its operational work together (KB-02, TK-01).
- Main has the groundwork only: `task.team_board_rank`, `Action.TEAM_BOARD_READ` and the rule `_team_board()`. No route reads a team board.
- This packet is the build packet I3-01 of `docs/specs/065-increment-3-design.md`. DEC-52.16 approves that design and its build plan.
- Goal: the five read routes of spec 065, section a, on the existing project board code. The team board screen (I3-02) then has an API to call.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KB-02, KB-02.P | C | `docs/requirements/01-work-management.md` | The board holds the tasks of the team, project and operational together. Assignment plays no part. Each permitted task appears once |
| TK-01 | C | `docs/requirements/01-work-management.md` | A team board shows its project tasks and its operational tasks together |
| KX-01 | C | `docs/requirements/01-work-management.md` | Four columns in the fixed order, each with its total before the limit |
| KX-02 | C | `docs/requirements/01-work-management.md` | The card names the project, or has no project for Operational. Multiple assignees never duplicate a card |
| KX-03 | C | `docs/requirements/01-work-management.md` | Team board filters: text, assignment mode, project and Project/Operational origin. "A project filter excludes operational work". Every option, count and result stays in the actor's scope |
| KX-04 | C | `docs/requirements/01-work-management.md` | Read order `(team_board_rank, id)` (DEC-23). Paging of 50 cards, Load more and the column change check (DEC-40) |
| KX-05 | C | `docs/requirements/01-work-management.md` | The 30-day Done window, as on the project board |
| KX-11 | C | `docs/requirements/01-work-management.md` | The five standard Sort by options. No custom field exists yet |
| D-06 | C | `docs/requirements/01-work-management.md` | "Unarchived only": no task with its own archive flag and no task of an archived project |
| AC-02 | C | `docs/requirements/03-access-control.md` | A Portfolio viewer gets the answer of a missing record on each team board read |
| AC-04 | C / P | `docs/requirements/03-access-control.md` | C parts only: assignment and membership never open a restricted project. A retired team gives no access (DEC-32.1) |
| AC-17 | C | `docs/requirements/03-access-control.md` | Operational tasks only for members of the team and administrators. The people choices are the eligible members |
| AC-18 | C | `docs/requirements/03-access-control.md` | Entry for Contributor members and administrators. Every project task passes project visibility |
| DEC-40 | C | `docs/requirements/07-decision-register.md` | The column change check of the team board column route |
| DEC-44.9 | C | `docs/requirements/07-decision-register.md` | Delivers the deferred team board filters by project and by origin |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | Builds I3-01 of the approved plan. Its "New" statements are P, and this spec makes them exact |

Acceptance tests: AT-04, AT-06 (team board), AT-11 (team board), AT-16 and AT-41 (team board part).

## Scope

In scope:

- The five routes of spec 065, section a:
  - `GET /api/v1/teams/{team_id}/board`
  - `GET /api/v1/teams/{team_id}/board/columns/{status}`
  - `GET /api/v1/teams/{team_id}/board/people`
  - `GET /api/v1/teams/{team_id}/board/projects`
  - `GET /api/v1/team-boards`.
- The board scope of `api/src/pm/modules/boards/service.py` becomes a board kind and a scope ID (`BoardScope`). The project board keeps its behaviour.
- The column cursor binds the board kind. The filter digest covers the project and origin filters.
- The README section "Team board API" and the route inventories of the tests.

Out of scope / non-goals:

- The check order of the project board routes. A Portfolio viewer gets `403` on a visible project board, and an invalid cursor gives `400` before the access check. A later packet can align it with the team board.
- I3-02 onward: the team board screen, the navigation, the TaskForm team context, drag and reorder controls, KX-07 position and live updates (`team-board` topic, fan-out, `AccessWatcher`).
- Comments, bulk actions, custom fields and the job worker.
- Custom field cards, filters and sorts (CF-06, CF-13, KX-11 custom part). No custom field exists before I3-11 and I3-12.
- Migrations and new dependencies. The design needs neither.
- Changes to the requirement documents, the register and spec 065.

## Assumptions

- `_team_board()` in `api/src/pm/policy/actions.py` is the entry rule (C, AC-18). This packet does not change it.
- `visible_tasks()` is the project visibility selector (POL-01). A team board reads only through it.
- The web client has no generated API types. `web/src/boardApi.ts` holds hand-written types, and I3-02 adds the team board types. OpenAPI comes from FastAPI.

## Proposed behavior / API

### Public interface

- `api/src/pm/modules/boards/team_board.py` (new): `team_board()`, `team_column_page()`, `team_board_people()`, `team_board_projects()`, `team_boards()` and `team_cards()`.
- `api/src/pm/modules/boards/service.py`: `BoardScope` replaces the private `_Scope`. `board_population()`, `read_columns()` and `read_column_page()` serve both boards. `project_board()`, `column_page()` and `board_people()` keep their signatures.
- `api/src/pm/modules/boards/paging.py`: `ColumnContext` has `scope_id` and `board`. The property `project_id` returns `scope_id`.
- `api/src/pm/modules/boards/sorting.py`: manual order uses the rank of the board kind.
- `api/src/pm/modules/boards/filters.py`: the project and origin conditions. `check_references()` takes the people choices of the board.
- `api/src/pm/modules/boards/schemas.py`: `BoardFilter.projects` and `BoardFilter.origins`. New schemas `TeamBoardCard`, `TeamBoardColumn`, `TeamBoard`, `TeamColumnPage`, `TeamBoardProjects` and `TeamBoardList`.
- `api/src/pm/modules/boards/router.py`: the five routes and `team_board_filter()`.

### Inputs / outputs

- Entry (C, AC-18, AC-02, AC-04, DEC-32.1):
  - The team must be visible (`visible_teams()`) and pass `team.board.read`.
  - A missing team, a Portfolio viewer, a Contributor who is not a member and a member of a retired team get `404 not_found`. The body and headers are the same in each case (AT-41).
  - An administrator opens every team board, also the board of a retired team. A retired team has no outstanding work (DEC-41.1, DEC-43), so its board shows Done tasks.
  - Order of the checks (round 2): the entry check runs first on the four team-specific reads. A route dependency, `team_board_entry()`, comes before every other dependency and query parameter. FastAPI solves dependencies in order and checks the query parameters of the route after them.
  - A denied reader therefore gets the `404` before any `400` or `422`. This applies to the cursor, the filter references and every query parameter.
  - Each service function checks entry again in its own snapshot, then opens the cursor, then checks the filter references.
- OpenAPI (round 2): the four team-specific reads declare `401` and `404`, and their own `400`, `409` and `422`. They declare no `403`, because they never give it. `GET /api/v1/team-boards` declares `401`.
- Board population (C, KB-02, TK-01, D-06, AC-18):
  - `task.team_id` is the team, through `visible_tasks()`.
  - No task with its own archive flag. No task of an archived project.
  - Assignment plays no part.
- `GET /api/v1/teams/{team_id}/board`:
  - Parameters as on the project board: `done` (`recent` or `all`), `limit` (1 to 200, default 50), `sort`, `dir` and the filters below.
  - Response `TeamBoard`: `team` (`id`, `name`), four `columns` and `done_window`.
  - Each column has `status`, `items`, `total` and `next_cursor`, as `BoardColumn`.
- `GET /api/v1/teams/{team_id}/board/columns/{status}`:
  - Parameters of the board and `cursor`.
  - Response `TeamColumnPage`, as `ColumnPage`.
  - A cursor of another context gives `400 invalid_cursor`. A changed loaded range or total gives `409 column_changed` (DEC-40).
- Cards (C, KX-02): `TeamBoardCard` holds the keys of `TaskCard` and `project`. `project` is `{id, display_id, name}` or `null` for operational work. The client shows "Operational" for `null`. No card holds a rank.
- One row for each task (C, AT-11): the card query reads task rows. The assignees come from one more query (`cards_from_rows()`). No join multiplies a card or a count.
- Order (C, KX-04, DEC-23): manual order is `(team_board_rank, id)`. The four other standard sorts work as on the project board.
- Filters (C, KX-03, DEC-44.9):
  - `q`, `assignment` and `assignee`, with the rules of the project board.
  - `project`: repeated UUID, at most 50 values. It keeps tasks of the named projects. It excludes operational work.
  - `origin`: `project` or `operational`, repeated, at most two values. Both values are the same filter as no `origin`.
  - Different fields combine with AND. Values of one field combine with OR.
  - A `project` value that the actor cannot see, or that does not exist, gives `422 invalid_reference`. The answer is the same in both cases (AC-18).
  - A person who is not a people choice gives `422 invalid_reference`.
  - The team board does not read `team`. The project board does not read `project` or `origin`.
- `GET /api/v1/teams/{team_id}/board/people` (P, this spec): the enabled Contributor and administrator members of the team while it is not retired. These are the eligible assignees of the team's operational work (`eligible_assignees(None, team_id)`, AC-17). Names only, in name order, with `limit` and `cursor`, as `CandidatePage`.
- `GET /api/v1/teams/{team_id}/board/projects` (C, KX-03, D-06): the projects that hold a task of the board population that the actor can read, in name order. Response `TeamBoardProjects` with `items` of `ProjectRef`. A restricted project that the actor cannot read is never a choice.
- `GET /api/v1/team-boards` (spec 065): the teams that pass `team.board.read`, without retired teams, in name order. A Contributor gets the member teams. An administrator gets every team that is not retired. A Portfolio viewer gets an empty list. Response `TeamBoardList` with `items` of `{id, name}`.
- Cursor (C, KX-04): the sealed cursor binds the board kind, the team, the column, the sort, the direction, the Done scope, the Done cutoff, the actor and the filter digest.
- Filter digest: the keys of packet 024, and the project and origin keys only when they are set.
  - A project board filter therefore keeps its packet 024 digest. Under the same sealing key, a project board cursor has the same payload as before this packet.
  - The sealing key is random for each API process (`CursorSealer.random()` in `create_app()`). A restart, and so every deployment, makes every cursor invalid. The client then gets `400 invalid_cursor` and reloads the column. This packet does not change that.

### Examples

```text
GET /api/v1/teams/<team id>/board?project=<project id>&origin=project&sort=title&limit=50
GET /api/v1/teams/<team id>/board/columns/todo?project=<project id>&cursor=<next_cursor>
```

## Acceptance criteria

- AC1: The five routes exist and need a session. The board has the team, four columns in the fixed order and the Done window. The team board list follows `team.board.read` without retired teams.
- AC2: A team board holds the readable tasks of the team, with project and operational origin together. Assignment plays no part (KB-02, TK-01, AT-04).
- AC3: A missing team, a Portfolio viewer, a nonmember and a member of a retired team get the same `404` on each team board read. They get it before any check of a cursor, a filter, `limit`, `sort` or `done`. An administrator opens every board, also a retired one. A restricted project task that the reader cannot read is absent from the cards, the totals, the project choices and the pages (AC-18, AT-16, AT-41).
- AC4: The board is "Unarchived only" (D-06). One task gives one card and one count with any number of assignees (AT-11). The columns read in `(team_board_rank, id)` order.
- AC5: A card holds the `TaskCard` keys and `project`, which is a project reference or `null` for operational work. No card holds a rank.
- AC6: The Done window and the five standard sort options work as on the project board.
- AC7: The team board filters are `q`, `assignment`, `assignee`, repeated `project` (at most 50) and repeated `origin`. A project filter excludes operational work. A project that the actor cannot see gives the same `422 invalid_reference` as an unknown project.
- AC8: The people route lists the enabled Contributor and administrator members of the team, names only, with paging. A person outside this list gives `422 invalid_reference`.
- AC9: A team board cursor binds the board kind, the team, the column, the sort, the Done scope, the actor and the filter, including `project` and `origin`. Another context gives `400`. A changed loaded range or total gives `409`. A change only to tasks that the reader cannot read gives no `409`.
- AC10: The project board keeps its behaviour. Its existing tests pass unchanged, and a project board filter keeps its cursor digest.
- AC11: The README documents the routes. The route inventories of the tests list them.

## Security considerations

- Auth/authz impact:
  - New read routes. Entry uses the existing rule `_team_board()` (AC-18). It does not change.
  - Every failure of entry gives the answer of a missing record, so a viewer or a nonmember cannot tell a team board from a missing team (AC-02, AT-41).
  - Every card, count, choice and page reads through `visible_tasks()`, so a restricted project task stays hidden from a member who cannot read the project (AC-18, AT-16).
  - The column change check counts only readable tasks. A hidden task gives no `409`, so the check is no oracle for hidden work.
  - The routes are interactive reads in an actor snapshot, bound to the session (packet 051).
- Input handling or injection risk: `q` is `StorableText` with a limit of 200 characters, and it reaches the database as a bound, escaped LIKE parameter. `project` and `origin` are typed lists with bounds. No raw SQL.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - The people route gives names only, never email.
  - A restricted project and an unknown project give the same `422`.
  - The project choices name only readable projects that hold a readable task of the board.
  - The cursor is sealed and holds no rank.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check the viewer walk in `api/tests/test_viewer_team_exposure.py` and the `404` parity tests in `api/tests/test_team_board_api.py`.

## Edge cases

- A task of a restricted project that one member can read and another cannot. Each member sees a different column total. Neither sees the other's count.
- A member of a retired team asks for its board. The answer is `404`, as for a missing team.
- An administrator who is not a member opens the board. The administrator reads every task of the team.
- A project filter names a project with no task on this board. The board is empty, and the answer is `200`.
- A project filter and `origin=operational` together match nothing.
- An archived project holds a task of the team. The task is not on the board, and the project is no choice.
- A people cursor of another team board gives `400 invalid_cursor`.

## Test guidance

- AC1 -> `api/tests/test_team_board_api.py`: `test_at06_empty_team_board_shape`, `test_at06_each_state_in_its_column`, `test_team_board_list`, `test_needs_session`, `test_bad_path`.
- AC2 -> `test_at04_team_board_membership`, `test_assignment_does_not_place_a_card`.
- AC3 -> `test_denied_reader_gets_404_before_input_checks`, `test_allowed_reader_gets_input_errors`, `test_at41_viewer_gets_missing_record`, `test_nonmember_gets_missing_record`, `test_retired_team`, `test_administrator_opens_any_board`, `test_at16_restricted_task_absent`, `test_at16_restricted_task_absent_from_paging`, and the viewer walk in `test_viewer_team_exposure.py`.
- AC4 -> `test_unarchived_only`, `test_at11_shared_task_counted_once`, `test_team_rank_order`, `test_rank_tie_by_id`.
- AC5 -> `test_cards_name_project_or_operational`.
- AC6 -> `test_done_window`, `test_sort_options`, `test_state_entered_at_sort_across_pages`.
- AC7 -> `api/tests/test_team_board_filters_api.py`: `test_project_filter_excludes_operational`, `test_origin_filter`, `test_fields_combine_with_and`, `test_text_and_assignment`, `test_restricted_project_same_as_unknown`, `test_readable_project_without_cards`, `test_project_value_limit`, `test_filter_bounds`.
- AC8 -> `test_people_choices`, `test_people_cursor_bound_to_team`.
- AC9 -> `test_each_matching_card_once`, `test_cursor_bound_to_filter`, `test_same_filter_other_spelling`, `test_cursor_bound_to_board`, `test_board_kind_bound_in_cursor`, `test_card_enters_loaded_range`, `test_total_changes`, `test_reorder_changes_loaded_range`, `test_reorder_after_loaded_range_pages`, `test_state_entered_at_sort_across_pages`, `test_hidden_card_gives_no_conflict`, `test_column_reload`, `test_team_filter_digest_differs`.
- AC10 -> the existing project board tests, unchanged: `test_board_api.py`, `test_board_filters_api.py`, `test_board_filter_paging_api.py`, `test_board_paging_api.py`, `test_board_sort_api.py`, `test_sealed_cursor.py`. Also `test_project_board_digest_unchanged`.
- AC11 -> `tests/test_workflow_docs.py::test_readme_team_board_api`, `test_route_protection.py`, `test_viewer_team_exposure.py::test_route_inventory`, `test_session_binding_inventory.py`, `test_read_snapshot_inventory.py`, `test_cursor_keys.py`.

## Decision log

- 2026-12-21: The team board people choices are the eligible assignees of the team's operational work. Spec 065 names the route but not the set. The set reuses `eligible_assignees()` and leaks no person outside the team. Rejected: every reader of every project on the board, which is wide and slow. Rejected: the stored assignees of readable cards, which offers ineligible people (ON-02).
- 2026-12-21: A team board card is `TeamBoardCard`, that is `TaskCard` with `project`. Rejected: `project` on `TaskCard`, because it changes the project board response and every client type of it.
- 2026-12-21: The filter digest adds the project and origin keys only when they are set. The project board cursor format and digest stay the same under the same key. A restart makes every cursor invalid, because the key is random for each process (round 2 correction).
- 2026-12-21: `GET /api/v1/team-boards` gives a Portfolio viewer an empty list, not `403`. The list answers "which boards can I open", and the true answer is none. AT-41 denies the boards themselves, and they give `404`.
- 2026-12-21: An archived project in `project` is a valid reference with no cards, as on My tasks. The choices list holds only unarchived projects (D-06).
- 2026-12-21 (round 2): The entry check runs before every input check, through a route dependency. The dependency costs one more small query for each request. Rejected: parsing `limit`, `sort` and `done` by hand in the service, because the routes then lose their typed OpenAPI parameters.
- 2026-12-21 (round 2): The project board keeps its order. Its column route opens the cursor before the access check, and FastAPI checks its query parameters first. A change alters its documented `400` and `403` answers, so it is a follow-up, not part of this packet.
