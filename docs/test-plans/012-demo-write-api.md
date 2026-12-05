# Test Plan: demo-write-api

Path: `docs/test-plans/012-demo-write-api.md`

## What changed
- Alembic revision `0004`: the PR-02 project columns, the `task` table, `task_display_number_seq` and the runtime grants.
- `visible_tasks()`, `counted_project_tasks()`, the actions `task.create` and `task.move`, and `lock_projects()`.
- Four routes: `POST /api/v1/projects`, `POST /api/v1/tasks`, `GET /api/v1/projects/{project_id}/board` and `POST /api/v1/tasks/{task_id}/move`.
- The project list and detail show the PR-02 fields and the PR-03 task counts.
- The demo fixture of `dev-seed`, with its task activity.
- Revised DEC-36: the `activity` table in revision `0004`. A create writes `task.created`, and a move writes `task.workflow_changed`, in the same transaction.

## How the tests run
- The database tests use PostgreSQL 17 in testcontainers and the `world` fixture of packet 008:
  - the four synthetic users `admin`, `owner`, `contributor` and `viewer`
  - `stranger`: a Contributor with no relation
  - `outsider`: a Portfolio viewer with no relation
  - `suspended`: a suspended Contributor who is a member of Platform.
- The API tests make a session row directly and call the application in-process. Each `POST` sends the `Origin` and `X-PM-CSRF-Token` headers of packet 007.
- `task_support.insert_task()` writes task rows directly on the owner role. It sets states that no endpoint sets yet, for example archived tasks, old Done tasks and equal ranks.
- Each denied case is a direct JSON API request with a known record ID (03-access-control, section 5.2).
- The Docker tests must run. They ran in the local run. None was skipped.

## Acceptance tests (06 and 03-access-control)
- AT-01 (C): `test_project_create_api.py` (`test_contributors_create_projects`, `test_created_project_in_every_list`, `test_viewer_cannot_create`), `test_demo_slice.py::test_reload_shows_saved_state`.
- AT-03 (C): `test_task_counts.py::test_counts_in_every_column`. All four counts show, and moving every task to Done keeps the manual status.
- AT-06 (C), project board part: `test_board_api.py::test_empty_board_shape`, `test_task_move_api.py::test_any_state_to_any_other` (moves into Blocked). Team boards wait for Increment 3.
- AT-07 (C), move part: `test_task_move_api.py::test_who_moves` (`stranger` moves a task of team Data), `test_viewer_move_is_not_found`. Task edits wait for Increment 2.
- AT-13 (C): `test_task_create_api.py::test_create_project_task` (To Do, no assignee field), `test_task_move_api.py::test_any_state_to_any_other` (out of Done, out of Blocked to every state).
- AT-28 (C), move part: `test_task_move_api.py` (`test_stale_workflow_revision`, `test_move_away_and_back_is_stale`, `test_stale_scope_revision`, `test_adversarial_concurrent_moves`). Detail edits wait for Increment 2.
- AT-38 (C), create and move part: the viewer tests in `test_project_create_api.py`, `test_task_create_api.py` and `test_task_move_api.py`.
- AT-41 (C), part: `test_board_api.py::test_viewer_board_denied`, `test_task_counts.py::test_viewer_reads_counts`, `test_task_selectors.py::test_counted_project_tasks`. Task detail and discussion routes do not exist yet.
- AT-98 (C), part: the `T-` and `P-` display IDs in `test_task_create_api.py::test_create_project_task` and `test_display_numbers_increase`. Search waits for Increment 2.

These wait for later increments:
- AT-62, AT-63, AT-64 and AT-65 (live updates), section 2.4 DEC-17 sentence: Increment 2, behind GATE-I2.
- AT-92, AT-95, AT-96, AT-97 and AT-139 (reorder, Sort by): Increment 2.
- AT-02, AT-25, AT-26 and AT-27 (project edits, archive and restore): Increments 2 and 4.
- AT-04 and AT-10 (team boards, team changes): Increments 2 and 3.
- AT-17 and AT-18 (project-link changes): Increment 2.
- AT-106 (P) and AT-120 (C / P): Increments 2 and 4.

## Catalogue rows
- ACT-01 (C), part, KX-08 (activity part), CON-01 (same transaction): AC17 to AC20. Reading activity (ACT-01, AC-22) waits for Increment 2.
- PR-01, PR-02 (C parts), PR-03: AC4 and AC13.
- TK-01, TK-02, the task data table, KX-06 (server part): AC5.
- KB-01, KB-03, SC-04, KX-01, KX-02 and KX-04 (parts), KX-05: AC6 and AC7.
- Section 3.1 (C), KX-08, D-05, CON-01: AC8 and AC9.
- LIF-01, LIF-02 and AC-19 (C parts): `test_lifecycle`, `test_archived_fixture_project`, `test_closed_or_archived`, `test_closed_and_archived`.
- AC-02: the viewer tests above, and the viewer route walk in `test_viewer_team_exposure.py`.
- AC-04 (C parts): `test_downgraded_owner_cannot_create`, `test_access_loss_applies_next_request`, `test_suspended`.
- AC-05: AC4. AC-06: AC5. AC-07 and AC-17: `test_operational_task`, `test_operational_move`, `test_operational`.
- AC-08: `test_who_moves`. AC-18 and DEC-32.1: `test_board_access` (the Legacy grant), `test_adversarial_retired_team_operational_task`.
- VS-01, VS-02: `test_person_grant_opens_board`, `test_person_grant`, `test_board_access`.
- D-03.C, D-03.P, POL-03: AC13.
- POL-01, POL-02: AC2, AC3 and the 404 equality tests. DEC-29.4: `test_adversarial_concurrent_moves`.
- ARCHITECTURE.md 5.3: `test_rank_then_id_order`, `test_move_goes_to_bottom_on_both_boards`, `test_rank_collation`, `test_no_rank_in_any_response`.
- DEC-26: `test_display_numbers_increase`, `test_task_defaults_and_display_numbers`.
- DEC-19: `test_openapi_lists_demo_routes`. DEC-29.5: `test_new_routes_need_a_session` (no-store).

## Acceptance criteria coverage
- AC1:
  - `api/tests/test_task_migration.py`: privileges, defaults, checks, collation, downgrade to `0003` and upgrade again
  - `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`: head `0004`
  - `api/tests/test_migration_metadata.py`: `task` in the metadata, no autogenerate difference
  - `api/tests/test_access_migration.py::test_runtime_role_access_privileges`: `project` gains `INSERT`.
- AC2: `api/tests/test_task_selectors.py` (`test_visible_tasks` for 7 users, `test_missing_actor_sees_no_task`, `test_person_grant`).
- AC3: `api/tests/test_task_authorize.py`.
- AC4: `api/tests/test_project_create_api.py`.
- AC5: `api/tests/test_task_create_api.py`.
- AC6: `api/tests/test_board_api.py` (shape, order, limit, access, viewer, invisible equals missing).
- AC7: `api/tests/test_board_api.py::test_done_window`.
- AC8: `api/tests/test_task_move_api.py` (`test_any_state_to_any_other` with all 12 pairs, `test_move_changes_only_workflow_fields`, `test_move_goes_to_bottom_on_both_boards`, `test_move_to_same_state`, `test_who_moves`, `test_operational_move`).
- AC9: `api/tests/test_task_move_api.py` (the stale tests and `test_adversarial_concurrent_moves`).
- AC10: `api/tests/test_task_move_api.py` (`test_viewer_move_is_not_found`, `test_adversarial_invisible_task_same_as_missing`, `test_closed_or_archived`, `test_access_loss_applies_next_request`).
- AC11: `api/tests/test_demo_slice.py::test_reload_shows_saved_state`.
- AC12: `api/tests/test_demo_slice.py::test_no_rank_in_any_response` and the exact key sets in each API test file.
- AC13: `api/tests/test_task_counts.py`, `api/tests/test_task_selectors.py::test_counted_project_tasks`, `api/tests/test_projects_api.py` (`VIEW_KEYS`).
- AC14: `api/tests/test_route_protection.py::test_every_api_route_is_protected`, `api/tests/test_viewer_team_exposure.py` (`test_route_inventory`, `test_viewer_route_walk` with the board route), `api/tests/test_demo_slice.py` (`test_new_routes_need_a_session`, `test_posts_need_csrf`, `test_openapi_lists_demo_routes`), `api/tests/test_board_api.py::test_board_access` (suspended user: 401).
- AC15: `api/tests/test_demo_fixture.py`, `api/tests/test_operator.py` (`test_dev_seed_fixture`, `test_dev_seed_rerun`).
- AC17: `api/tests/test_task_activity.py` (`test_create_writes_one_event` for a project task and an operational task, `test_move_writes_one_event`). Each checks the exact key set.
- AC18: `api/tests/test_task_activity.py` (`test_same_state_move_writes_no_event`, `test_rejected_creates_write_no_event`, `test_rejected_moves_write_no_event`).
- AC19: `api/tests/test_task_activity.py` (`test_create_is_atomic`, `test_move_is_atomic`, `test_concurrent_moves_write_one_event`).
- AC20: `api/tests/test_task_activity.py::test_runtime_role_cannot_change_activity` (the real grants), `api/tests/test_task_migration.py` (grants and downgrade), `api/tests/test_demo_fixture.py` (`test_demo_history`, `test_demo_rows_match_history`, `test_seed_is_idempotent`).
- AC21: `api/tests/test_storable_text.py`:
  - `test_project_text_with_nul` and `test_task_text_with_nul`: name, title and both descriptions give 422, and no project, task or activity row changes
  - `test_unpaired_surrogate`: an unpaired surrogate escape gives 400 or 422, never 500
  - `test_cursor_with_nul`: a cursor with a NUL gives 400
  - `test_every_client_string_refuses_nul` and `test_adversarial_walk_finds_unchecked_field`: the walk over every route.
- AC16: `tests/test_workflow_docs.py` (`test_readme_demo_slice`, `test_readme_grants_match_migrations`).

## Edge cases
- From spec:
  - A project with no tasks: `test_empty_board_shape`.
  - Done tasks just inside and just outside 30 days: `test_done_window` (29 days 23 hours, 30 days 5 seconds).
  - A move to the current status: `test_move_to_same_state`.
  - Moves out of Done and out of Blocked: `test_any_state_to_any_other`.
  - A stale workflow revision and a stale scope revision: `test_stale_workflow_revision`, `test_stale_scope_revision`.
  - An archived task, a Completed and a Cancelled project: `test_closed_or_archived`.
  - An archived project and an On Hold project: `test_lifecycle`.
  - A blank title, a 251-character title, a retired team and a missing team: `test_validation`, `test_retired_or_missing_team`.
  - A downgraded owner: `test_downgraded_owner_cannot_create`. A suspended Contributor: `test_board_access`, `test_access_loss_applies_next_request`.
  - `limit=1`: `test_limit_and_totals`.
- Additional adversarial cases:
  - A move on a task in an invisible project gives the same status, body and headers as a missing task: `test_adversarial_invisible_task_same_as_missing`.
  - A create that links a project the caller cannot see gives the same body as a missing project, also through a retired-team grant: `test_adversarial_invisible_project_same_as_missing`.
  - Two concurrent moves with the same revision: exactly one wins: `test_adversarial_concurrent_moves`.
  - Extra fields cannot set the owner, the status, the display number, the revision or a rank: `test_adversarial_extra_fields_refused`, `test_validation` in `test_task_create_api.py`.
  - An invisible board gives the same answer as a missing board: `test_adversarial_invisible_board_same_as_missing`.
  - A wrong record type denies every task action: `test_adversarial_wrong_record_type`.
  - The runtime role cannot delete or truncate tasks or projects: `test_adversarial_runtime_role_cannot_delete`.
  - A forced failure after the task write and the event write, before commit, keeps neither: `test_create_is_atomic`, `test_move_is_atomic` (case `after-both`).
  - A failing event write, refused by a database check, keeps no task change: the same tests (case `event-write`).
  - The runtime role cannot update, delete or truncate activity: `test_runtime_role_cannot_change_activity`.

## Notes
- Flaky risks:
  - `test_adversarial_concurrent_moves` and `test_concurrent_moves_write_one_event` force a real overlap. `force_move_overlap()` makes each move wait at an `asyncio.Barrier` after it reads the task and before the column locks.
  - Both moves therefore read the same revision before either one locks. If one move finishes before the other starts, the barrier times out after 10 seconds and the test fails. It cannot hang.
  - `test_stale_workflow_revision` covers the serial case.
  - `test_done_window` compares the cutoff with the clock before and after the request.
- The atomicity tests replace `record_task_activity` in the task service with `monkeypatch`. The application then raises inside the write transaction, and the test checks the database afterwards.
- Determinism considerations:
  - Each test starts from empty tables (`TRUNCATE ... CASCADE` through `user`).
  - Display numbers come from sequences. Tests compare their order, not their values.
