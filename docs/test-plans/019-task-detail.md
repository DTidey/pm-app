# Test Plan: task-detail

Path: `docs/test-plans/019-task-detail.md`

Spec: `docs/specs/019-task-detail.md`

## What changed
- `api/`:
  - Alembic revision `0006`
  - the task detail and the general update
  - the assignee routes and the candidate list
  - the activity read route and the notification record of an assignment
  - the actions `task.update`, `task.assign` and `task.unassign`, and the selector `eligible_assignees()`
  - every task card gains `assignees`.
- `web/src`: the task page at `/tasks/<task_id>`, the edit form, the assignee controls, the activity list, the card title link and the card assignees.
- `e2e/tests/walk-through.spec.ts`: the walk-through opens the task page, edits the title, adds an assignee and goes back to the board.
- README: the "Task detail" section and the new runtime grants.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). They use the access fixture of packet 008 and the test users of `access_support.py`. Every API test runs as the runtime role through the application.
- `detail_support.py` sends the new requests with the CSRF headers of packet 007 and reads the database on the owner role.
- The concurrency tests put a barrier before the task row lock. So both requests read the task before either of them locks it.
- The web tests run in Vitest with jsdom and Testing Library (`npm --prefix web test`). `testSupport.stubApi()` answers each request by "METHOD path" and fails the test on any other request.
- The browser smoke test runs with `make e2e-dev` on its own port and Compose project. It is not part of `make test` or CI.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_task_detail_migration.py` (grants, runtime limits, the unique pairs, the activity actions, the downgrade that keeps history). `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`, `api/tests/test_migration_metadata.py` (the table set and `compare_metadata`), `tests/test_workflow_docs.py::test_readme_grants_match_migrations` |
| AC2 | `api/tests/test_task_detail_api.py`: `test_detail`, `test_operational_detail`, `test_same_404`, `test_anonymous` |
| AC3 | `api/tests/test_task_edit_api.py`: `test_edit_title_and_description`, `test_unchanged_values_and_clearing`, `test_edit_task_of_retired_team` |
| AC4 | `api/tests/test_task_edit_api.py`: `test_team_change`, `test_title_and_team_two_events`, `test_unusable_team`, `test_operational_team_change`. `api/tests/test_task_authorize.py::test_team_change` |
| AC5 | `api/tests/test_task_edit_api.py`: `test_if_match_required`, `test_stale_revision`, `test_invalid_body` |
| AC6 | `api/tests/test_task_edit_concurrency.py`: `test_concurrent_edits`, `test_edit_and_move_coexist`, `test_team_change_makes_move_stale` |
| AC7 | `api/tests/test_task_assignees_api.py`: `test_add_assignee`, `test_self_assignment`, `test_repeat_add_and_readd`. `api/tests/test_task_edit_concurrency.py::test_concurrent_double_assign` |
| AC8 | `api/tests/test_task_assignees_api.py`: `test_ineligible`, `test_project_task_needs_no_membership`, `test_operational_eligibility` |
| AC9 | `api/tests/test_task_assignees_api.py`: `test_remove`, `test_remove_only_on_named_task` |
| AC10 | `api/tests/test_task_assignees_api.py`: `test_candidates_project_task`, `test_candidates_restricted_and_operational`, `test_candidate_pages`, `test_candidate_cursor_of_ineligible_user` (review round 1). `api/tests/test_cursor_keys.py`: the worst cases of the `candidates:<task>` and `activity:<task>` contexts |
| AC11 | `api/tests/test_task_edit_denials.py`: `test_who_can_write`, `test_not_readable`, `test_lifecycle_denies`, `test_session_and_csrf`. `api/tests/test_task_authorize.py`: `test_edit_actions_match_move`, `test_adversarial_edit_wrong_record` |
| AC12 | `api/tests/test_task_activity_api.py`: `test_every_action_newest_first`, `test_hidden_team_is_redacted`, `test_operational_creation`, `test_activity_pages`, `test_activity_not_readable` |
| AC13 | `api/tests/test_task_assignees_api.py::test_cards_show_assignees`. The packet 012 and 017 card tests check the new key set (`task_support.CARD_KEYS`). `api/tests/test_demo_slice.py::test_no_rank_in_any_response` |
| AC14 | `api/tests/test_task_edit_api.py::test_edit_is_atomic`, `api/tests/test_task_assignees_api.py::test_add_is_atomic`. The denial tests check that the server writes no event |
| AC15 | `api/tests/test_route_protection.py::test_every_api_route_is_protected`, `api/tests/test_viewer_team_exposure.py` (`test_route_inventory`, `test_viewer_route_walk`), `api/tests/test_write_inventory.py::test_every_write_uses_the_helper`, `api/tests/test_task_detail_api.py::test_openapi` |
| AC16 | `web/src/route.test.ts` (the task path, the not-found paths, `boardReturn()`). `web/src/TaskDetail.test.tsx`: "shows the KX-07 items in order", "an operational task", "Back to board with state". `web/src/Board.test.tsx`: "cards show assignees and open the task through the title" |
| AC17 | `web/src/TaskDetail.test.tsx`: "Save sends the changed fields with If-Match", "description clear, team change and no change", "pending save". Also "denied save keeps the text", "conflict keeps the unsaved text and shows the current state" and "field errors". Review round 1: "a failed reload after a conflict keeps the draft". Review round 2: "the fields are read-only until the save answers" |
| AC18 | `web/src/TaskDetail.test.tsx`: "add and remove assignees", "ineligible assignee", "viewer", "viewer controls stay hidden even with a task answer". Review round 1: "the candidate list follows the responsible team". `web/src/Board.test.tsx` (the card test) |
| AC19 | `web/src/TaskDetail.test.tsx`: "a closed page sends nothing more" and "a late 401 after the page closed still signs out". Also "focus reloads and keeps the draft" and "HTML in a title is text". Review round 1: "no candidate page after the page closed" and "a late 401 on the team list still signs out". Review round 2: "a write answers null when the page closes during its reload". `tests/test_web_config.py::test_web_source_renders_text_only` |
| AC20 | `tests/test_workflow_docs.py::test_readme_task_detail`, `make e2e-dev` (`e2e/tests/walk-through.spec.ts`) |

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_same_404`: four callers get the same status, body, content type and no `ETag`. They are a viewer, a Contributor without access to a restricted project, a Contributor outside an operational team and a missing task.
2. `test_invalid_body`: a `project_id` in the general update gives `422` and changes nothing (AC-15, "every write path"). So does a revision in the body.
3. `test_concurrent_double_assign`: two adds of one person both read the task before either locks it. One row, one event and one notification result.
4. `test_concurrent_edits`: two edits with the same `If-Match` both read before either locks. One gets `409` with the state of the winner.
5. `test_if_match_required`: `W/"1"`, `*`, two tags, an empty tag, 19 digits and a negative value give `428`.
6. `test_hidden_team_is_redacted`: a Contributor reads the activity of a task whose old team is now retired. The old team has null fields. An administrator still reads the name.
7. `test_ineligible` (`stranger` on Research pipeline): a Contributor who cannot read the restricted project cannot be assigned, so assignment never gives access (AC-04).
8. `test_activity_pages`: a cursor of another task gives `400`.
9. `test_remove`: a suspended stored assignee stays on the task, and the owner removes that assignee.
10. Web: a closed page with a pending save sends no reload, also on a window focus.
11. Web: "Back to board" with `sort=evil` in the history state gives the plain board address.
12. Web: an HTML title renders as text and adds no element.
13. Review round 1: a cursor that names a suspended user, a viewer or a Contributor without project access gives `400`, although the user exists.
14. Review round 1: a conflict, then a failed reload. The editor stays open with the unsaved title, and the alert shows next to it.
15. Review round 1: the page closes before the first candidate page answers. The page never requests the second page.
16. Review round 1: the page closes before the team list of the editor answers, and the answer is `401`. The session ends.
17. Review round 1: a responsible team change reloads the candidate list. A person of the old team leaves the select.
18. Review round 1 mutation checks (not committed): without the reload fix, the per-page guard or the team key, the matching new web test fails.
19. Review round 2: Save holds the PATCH. Title, Description and Responsible team are disabled until the answer, so no text typed after Save gets lost.
20. Review round 2: a 409, then a failed reload. The heading shows the title of the `current` task, and the editor keeps "Mine".
21. Review round 2: a write succeeds, the test holds its reload and closes the page. The write then answers null, so its caller shows nothing.
22. Review round 2 mutation checks (not committed): without each of the three fixes, the matching new web test fails.

## Acceptance tests (06 and 03-access-control)
- AT-05 (C): one responsible team and multiple equal assignees without a lead (`test_cards_show_assignees`, `test_add_assignee`).
- AT-07 (C): an unassigned Contributor of another team edits a visible task. Viewers cannot write (`test_who_can_write`, `test_not_readable`).
- AT-11 (C), part: a task with three assignees is one card and counts once (`test_cards_show_assignees`). The team board part waits for team boards (Increment 3).
- AT-28 (C): the second of two edits of the same revision gets `409` with the reload message. Nothing partial commits (`test_stale_revision`, `test_concurrent_edits`, "conflict keeps the unsaved text").
- AT-38 and AT-41 (C), parts: viewer task reads, edits and assignee changes are denied, also as direct requests (`test_not_readable`, `test_same_404`).

These wait for later increments or a decision:
- AT-17 and AT-18 (C): the project-link change. A separate packet builds it (David's decision 2026-12-07).
- AT-10 (C / P): a re-teamed task leaves the board of team A and appears on the board of team B. The rank is ready. Team boards come in Increment 3.
- AT-63 (C): the open-editor change notice (RT-03). It needs the live hub.
- AT-64 (C): live notifications and the polling fallback. It needs the live hub and the inbox.
- AT-08 and AT-29 (C): comments (Increment 3).
- AT-25 to AT-27 (C): archive and restore (Increment 4).

## Not covered by automated tests
- A manual walk through the task page on David's development stack. `make e2e-dev` covers the card link, the edit, the assignee and the return to the board in a real browser on a throwaway stack.
- The visual layout of the task page. jsdom does not apply CSS.
- Narrow screens (KX-09). The task page is a full page, and its layout is one column.
