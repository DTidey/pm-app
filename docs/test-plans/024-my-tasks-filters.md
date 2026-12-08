# Test Plan: my-tasks-filters

Path: `docs/test-plans/024-my-tasks-filters.md`

Spec: `docs/specs/024-my-tasks-filters.md`

## What changed
- `api/`:
  - the board filters on the board route and the column route, the filter digest of the cursor and the filtered column change check
  - the route `GET /api/v1/projects/{project_id}/board/people`
  - the routes `GET /api/v1/my-tasks` and `GET /api/v1/my-tasks/filter-options`
  - the action `my_tasks.read` and the selector `eligible_project_people()`.
- `web/src`:
  - the board filter bar, the filter keys in the page address and the old-filter cancel in the board queue
  - the My tasks page, the landing page and the task page return.
- `e2e/tests`: the walk-through lands on My tasks, filters the board, comes back from the task page and opens My tasks. The Back test opens the project list first.
- README: the section "My tasks and board filters".

## Acceptance tests (06)
- Acceptance tests:
  - AT-37 (C part): pagination with filters. Complete counts stay correct and hidden records stay hidden.
  - AT-16 (C, part): an ungranted user does not see an assigned task of a restricted project. My tasks, its total and its options leave it out.
  - AT-11 (C, part): a task with several assignees is one card on a filtered board and one row in My tasks.
  - AT-61 (C, part): "The system must compute filtered column counts before pagination." The custom field bullets wait for Increment 3.
  - AT-31 (C / P, part): the filter bar and My tasks work by keyboard and by click (labelled controls, Vitest with Testing Library).
- No AT-nn names My tasks or board filters by themselves. These later increments hold the related tests: AT-61 custom field bullets (Increment 3), AT-137 search part (FND-01), and AT-25 to AT-27 for archive (Increment 4).

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). They use the access fixture of packet 008 and the test users of `access_support.py`. Every API test runs as the runtime role through the application.
- `filter_support.py` writes stored assignments on the owner role, also for people who are not eligible (ON-02 case). It sets states directly, because the tests read and do not move.
- The web tests run in Vitest with jsdom and Testing Library (`npm --prefix web test`). `testSupport.stubApi()` answers each request by "METHOD path" and fails the test on any other request. `deferred()` holds a request open to test late answers.
- The browser smoke test runs with `make e2e-dev` on its own port and Compose project. It is not part of `make test` or CI.

## Acceptance criteria coverage
- AC1:
  - `api/tests/test_board_filters_api.py`:
    - `test_assignment_modes`
    - `test_team_filter_and_combination`
    - `test_several_assignees_one_card`
    - `test_column_page_filters`
- AC2:
  - `api/tests/test_board_filters_api.py`:
    - `test_text_escaping`
    - `test_text_display_id`
    - `test_text_limits`
    - `test_long_display_id_term_matches_nothing` (review round 2)
- AC3:
  - `api/tests/test_board_filters_api.py`:
    - `test_filtered_counts`
    - `test_filter_does_not_open_a_board`
    - `test_suspended_assignee_stays_stored`
    - `test_people_list`
- AC4:
  - `api/tests/test_board_filters_api.py`:
    - `test_references_refused`
    - `test_person_eligible_per_project`
    - `test_parameter_rules`
- AC5:
  - `api/tests/test_board_filter_paging_api.py`:
    - `test_each_matching_card_once`
    - `test_cursor_bound_to_filter`
    - `test_same_filter_other_spelling`
    - `test_card_enters_filtered_range`
    - `test_filtered_total_changes`
    - `test_change_outside_filter_keeps_paging`
    - `test_text_filter_matching_all_cards`
  - `api/tests/test_cursor_keys.py`: the worst cases of the `board-people` and `my-tasks` cursor contexts
- AC6:
  - `api/tests/test_board_filters_api.py`:
    - `test_people_list`
    - `test_people_pages`
    - `test_people_denied`
- AC7:
  - `api/tests/test_my_tasks_api.py`:
    - `test_default_and_done`
    - `test_row_content_and_order`
    - `test_archive_excluded`
    - `test_each_task_once`
    - `test_options`
- AC8:
  - `api/tests/test_my_tasks_api.py`:
    - `test_filters`
    - `test_references_refused`
    - `test_bad_values`
    - `test_paging`
    - `test_cursor_rules`
    - `test_options_leave_out_a_retired_team` (review round 2)
- AC9:
  - `api/tests/test_my_tasks_api.py`:
    - `test_scope`
    - `test_lost_access`
    - `test_viewer_forbidden`
    - `test_anonymous`
  - `api/tests/test_authorize.py::test_my_tasks_read`
- AC10:
  - `api/tests/test_my_tasks_api.py::test_openapi_and_no_store`
  - `api/tests/test_route_protection.py::test_every_api_route_is_protected`
  - `api/tests/test_viewer_team_exposure.py` (`test_route_inventory`, `test_viewer_route_walk`)
- AC11:
  - `web/src/BoardFilters.test.tsx`:
    - "the text filter goes to the API, never to the address"
    - "Me and a team apply at once, and Clear filters keeps the sort"
    - "selected people apply with the first person"
    - "a filtered empty column says that no task matches"
    - "a filter value that is not available shows a message and Clear filters"
    - "an address with a team opens the controls and names the team"
  - `web/src/boardFilters.test.ts`
- AC12:
  - `web/src/BoardFilters.test.tsx`:
    - "Load more sends the filter of the shown answer"
    - "a late board answer of an old filter changes nothing"
    - "a late Load more answer of an old filter changes nothing"
    - "a queued load of an old filter never starts"
    - "a move during a filter change is not aborted and reloads with the new filter"
    - "a late 401 of an old filter still ends the session"
    - "a 401 on the team options ends the session at once" (review round 2)
    - "a 401 on a people page ends the session and stops the pages" (review round 2)
- AC13:
  - `web/src/BoardFilters.test.tsx`:
    - "opening a task marks the board entry with the sort and the filter keys"
    - "a return restores the text term from page memory"
    - "no return with state ... drops the text"
  - `web/src/TaskDetail.test.tsx` ("Back to board with state ...")
  - `web/src/route.test.ts` (`markBoardEntry`)
  - `web/src/App.test.tsx`:
    - "a return from the task page restores the board text term"
- AC14:
  - `web/src/MyTasks.test.tsx`:
    - "lists the assigned tasks with direct links"
    - "Done comes only when checked, and the address keeps the filters"
    - "the last checked state cannot be unchecked"
    - "team, project and origin filters, then Clear filters"
    - "no assigned task gives its own message"
    - "Load more appends the next page"
    - "Load more waits while a filter reload is in flight" (review round 2)
    - "the hook sends no Load more while a reload is in flight" (review round 2)
  - `web/src/App.test.tsx`:
    - "My tasks follows the address on navigation and on Back" (review round 2)
    - "/ is My tasks for a ..."
    - "/ is the project list for a Portfolio viewer ..."
    - "/my-tasks shows Page not found for a Portfolio viewer ..."
  - `web/src/route.test.ts`
- AC15:
  - `web/src/MyTasks.test.tsx`:
    - "an answer of an old filter changes nothing"
    - "a late Load more 400 of an old filter changes nothing" (review round 2)
    - "a closed page applies nothing, but a late 401 ends the session"
    - "titles render as text"
  - `tests/test_web_config.py::test_web_source_renders_text_only`
- AC16:
  - `tests/test_workflow_docs.py::test_readme_my_tasks_and_filters`, `make e2e-dev` (`e2e/tests/walk-through.spec.ts`, `e2e/tests/back-after-sign-out.spec.ts`)


## Edge cases
- From spec:
  - A term with `%`, `_`, `/` and `\`: `test_text_escaping`.
  - A term of 200 and 201 characters, and spaces only: `test_text_limits`.
  - `T-` with no number, `t-<number>` and a 19-digit number: `test_text_display_id`.
  - "Me" for a user with no assignment: `test_assignment_modes` (the stranger has none through the fixture).
  - A task with three assignees: `test_several_assignees_one_card`, `test_each_task_once`.
  - A suspended assignee: `test_suspended_assignee_stays_stored`, `test_references_refused`.
  - A Done task older than 30 days under a filter: `test_filtered_counts`.
  - A filter that matches nothing: "a filtered empty column says that no task matches".
  - My tasks for an archived task and a task of an archived project: `test_archive_excluded`.
  - A retired team for an administrator: `test_references_refused` (board and My tasks).
  - A filter change while Load more waits: "a late Load more answer of an old filter changes nothing".
- Additional adversarial cases:
  - A filter never opens a board: an ungranted Contributor gets the same `404`, and a viewer the same `403`, before any reference check (`test_filter_does_not_open_a_board`).
  - A person eligible on one project is refused on a restricted project (`test_person_eligible_per_project`).
  - The same filter in another spelling keeps the cursor valid, and every other filter gives `400` (`test_same_filter_other_spelling`, `test_cursor_bound_to_filter`).
  - Forged My tasks cursor keys (overflow, zero, float, bool, text, wrong length) give `400`, never a database error (`test_cursor_rules`).
  - A user who loses the team grant loses the rows and the options at once (`test_lost_access`).
  - A late `401` of an old filter still ends the session (web).
  - A write is never aborted by a filter change (web).
  - Malformed address values never reach the API (`boardFilters.test.ts`, `TaskDetail.test.tsx`).

## Review round 2
- The Codex review of `de93ff0` found five issues. Each fix has a test that fails without it. One exception is "a late Load more 400 of an old filter changes nothing". The load counter already covered that case, so the test guards it.
- A mutation check put the round 1 `useMyTasks.ts` back. "Load more waits while a filter reload is in flight" and "the hook sends no Load more while a reload is in flight" then failed.

## Final round
- The Codex review of `d7de727` found three issues. Each fix has a test that fails without it. A mutation check put the old code back for each test:
  - `web/src/MyTasks.test.tsx`: "a pending Load more of an old filter does not block or clear the new one" (AC14, AC15).
  - `web/src/BoardFilters.test.tsx`: "a reorder 403 during a filter change still shows its reason" and the `409` case (AC12).
  - `web/src/BoardFilters.test.tsx`: "a move 403 with a dropped follow-up read still shows its reason" and the `409` case (AC12).
  - `api/tests/test_my_tasks_api.py::test_cursor_across_default_state_forms` (AC8).
  - `api/tests/test_my_tasks_api.py::test_cursor_across_origin_forms` (AC8).
- The branch merges `origin/main` (packets 023 and docs-019-sync). Only the day log had a conflict. Both entries stay, main first.

## Notes
- Flaky risks:
  - The web tests that hold a request with `deferred()` wait for the request before they change the filter. Otherwise the old request never starts, which is the rule under test in another test.
  - `web/src/adminAccess.test.tsx` (packet 018) is known to be flaky under load. This packet does not change it.
- Determinism considerations:
  - The API tests create their own projects with fixed titles. Display numbers differ between runs, so the display-ID test computes its terms from the created cards.
  - The paging tests compare with a single read of the same filter and sort, not with a hard-coded order.
