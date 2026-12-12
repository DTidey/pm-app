# Test Plan: project-link

Path: `docs/test-plans/043-project-link.md`

Spec: `docs/specs/043-project-link.md`

## What changed
- Round 3 (review findings 1 to 3):
  - The preview and "Move task" use only options of the current task load. The assignee Add waits for candidates of the current load.
  - The history entry of the task page keeps the opening board for a remount.
  - The spec corrects AC9 and states the rollback limit.
- Round 2 (review findings 1 to 8):
  - The options reload after every task load and discard stale answers. The assignee candidates reload in the same way.
  - The audience names only people who read tasks: no suspended owner, no Portfolio viewer owner, no retired team.
  - The page shows the answer of a refused move, also when the control goes.
  - The activity read leaves out unknown actions.
  - "Back to board" keeps the board that opened the task.
  - Every denied request with `project_id` gets `404`, also on an archived task.
- `POST /api/v1/tasks/{task_id}/project-link`: the project-link change, with `If-Match`.
- `PATCH /api/v1/tasks/{task_id}`: the body accepts `project_id`. Both paths call `update_task()`.
- `GET /api/v1/tasks/{task_id}/project-link-options`: the choices that the write allows, with their audience.
- The policy action `task.link_project` (AC-15, AC-17, LIF-03). Every denial raises the missing-task `404`.
- A link change restarts as an access change and increments the disclosure revision (AC-25 rule 20).
- The activity action `task.project_changed`, its read entry and migration `0009`.
- The web control "Change project" on the task page (`web/src/TaskProjectLink.tsx`).

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). Each test gets a fresh access fixture from packet 008.
- Every API request runs as the runtime role through the application.
- Fixture facts that the tests use:
  - `owner` owns Intranet refresh (organisation), Research pipeline (restricted, a Platform team grant) and Private budget (restricted, no grant).
  - `owner` and `contributor` are Platform members. `viewer` is the only Data member, and is a Portfolio viewer.
  - `admin` owns Finance review and Board pack. The owner cannot see them.
  - Legacy is retired.
- Tests that need projects owned by `contributor` create them through `POST /api/v1/projects`.
- Tests that need a Closed or archived project, or an archived task, set the column on the owner role.
- The concurrency tests reuse the holds of packet 036 (`test_task_team_access.py`):
  - `_hold_after()` patches one function to run, then wait with its transaction open.
  - The link holds after `bump_disclosure_revision()` in `edit.py`, with `disclosure_revision` `FOR UPDATE`.
  - A role change or a membership removal holds after its own `bump_disclosure_revision()`.
  - `_ordered()` and `_revoke_first()` start the second write and wait until a backend waits for a lock (`pg_stat_activity`).
  - Then they check that the second write has no answer, and release the first.
- The owner transfer and the grant removal have no route yet (Increment 4). `_revoke()` runs each one on the owner role as an access change: `disclosure_revision` `FOR UPDATE`, the change, then the increment.
- `test_lock_order_board.py::test_project_link` records the row locks that `pgrowlocks` reports and the advisory locks, and compares them with the exact DEC-29.4 list of the spec.
- The web tests run in Vitest with jsdom. `stubApi()` fails a test on any request without a handler.

## Acceptance tests (06)
- AT-17 (C): `test_at17_ownership_matrix`, `test_general_update_same_answers`.
- AT-18 (C): `test_identity_and_history_kept`, `test_destination_visibility_applies`, `test_general_update_same_answers`, `test_text_and_link_in_one_update`. The preservation of comments waits for Increment 3, which delivers comments.
- AT-105 (C), first case: `test_at105_owner_not_member` (both write paths, the missing-task answer, the administrator attach).
- AT-105 (C), second case: `test_restricted_to_organisation_choice` (API) and `the confirmation shows what becomes visible` (web). The preview shows the description. The preview of comments waits for Increment 3.
- AT-106 (C), the project-link scenario: `test_at106_downgrade`, `test_at106_owner_transfer`, `test_at106_membership_removal`, `test_at106_grant_removal`, each in both orders. The grant-removal pair proves the commit order only, and the loss of read access of the grantee (David, 2026-12-11).
- AT-95 bullet 6 (C), the project-link part: `test_leave_and_return_goes_to_bottom`.
- AT-98 (C), the project-link move: `test_identity_and_history_kept`.
- AT-101 (C): not in this packet (DEC-45 PM-14 A).

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_project_link_api.py`: `test_attach_operational_task`, `test_detach_project_task`, `test_move_between_projects` |
| AC2 | `test_project_link_api.py`: `test_at17_ownership_matrix` |
| AC3 | `test_project_link_api.py`: `test_general_update_same_answers` (7 cases), `test_text_and_link_in_one_update`, `test_link_body_rules` (4 cases), `test_link_with_team_change_refused`, `test_link_revision_rules`. `api/tests/test_task_edit_api.py`: `test_invalid_body` |
| AC4 | `api/tests/test_project_link_denials.py`: `test_at105_owner_not_member`, `test_denials_match_missing_task` (6 denials, 2 write paths) |
| AC5 | `test_project_link_denials.py`: `test_detach_needs_membership` (2 write paths) |
| AC6 | `test_project_link_denials.py`: `test_lifecycle_denials` (6 cases), `test_archived_task_link_requests` |
| AC7 | `test_project_link_api.py`: `test_identity_and_history_kept`, `test_destination_visibility_applies` |
| AC8 | `test_project_link_api.py`: `test_card_goes_to_bottom`, `test_leave_and_return_goes_to_bottom` |
| AC9 | `test_project_link_api.py`: `test_activity_entry`, `test_activity_redaction`. `api/tests/test_project_link_migration.py`: `test_project_link_action`, `test_runtime_role_privileges_unchanged`, `test_downgrade_keeps_history`. `api/tests/test_activity_unknown_actions.py`: `test_reader_leaves_out_an_action_it_does_not_know`, `test_unknown_action_left_out`. These tests prove the tolerant reader only, not a rollback to an earlier image (spec, "Rollback limit"). `api/tests/test_database.py`: `test_alembic_upgrade_and_downgrade` (head `0009`) |
| AC10 | `api/tests/test_project_link_access.py`: `test_link_bumps_once`, `test_no_bump_without_change` (2 cases), `test_link_rollback_keeps_revision`. `test_project_link_denials.py`: `test_at105_owner_not_member`, `test_denials_match_missing_task` (no increment) |
| AC11 | `test_project_link_access.py`: `test_link_restarts_as_access_change`. `api/tests/test_lock_order_board.py`: `test_project_link` (3 directions). `api/tests/test_lock_inventory.py`: `test_every_lock_site_is_listed`, `test_every_path_has_tests` |
| AC12 | `test_project_link_access.py`: `test_at106_downgrade`, `test_at106_owner_transfer`, `test_at106_membership_removal`, `test_at106_grant_removal` (each in 2 orders), `test_move_waits_for_link`, `test_concurrent_links`, `test_link_against_team_change` |
| AC13 | `test_project_link_access.py`: `test_link_events`, `test_link_events_operational` |
| AC14 | `api/tests/test_project_link_options.py`: `test_owner_on_operational_task`, `test_restricted_to_organisation_choice`, `test_administrator_choices`, `test_no_authority_no_choices`, `test_unreadable_task`, `test_lifecycle_limits_choices`, `test_every_offered_choice_works` (owner, administrator), `test_owner_who_reads_no_task` (suspended, Portfolio viewer), `test_detach_task_of_retired_team`. `api/tests/test_read_snapshot_inventory.py` |
| AC15 | `web/src/TaskProjectLink.test.tsx`: 21 tests, among them `a focus reload refreshes the choices`, `a stale choices answer is discarded`, `a denial stays visible after an empty refresh`, `a denial stays visible after a failed refresh`, `the audience leaves out people who read no task` and `Back to board after a %s` (move, detach), `a reload after a team change holds the confirmation until its choices arrive`, `Back to board survives a remount after a %s` (move, detach) and `an opening board of another task is ignored`. `web/src/TaskDetail.test.tsx`: the packet 019 tests, `a focus reload refreshes the assignee candidates` and `Add waits for the candidates of the current load` |
| AC16 | `api/tests/test_write_inventory.py::test_every_write_uses_the_helper`, `api/tests/test_route_protection.py`, `api/tests/test_viewer_team_exposure.py::test_route_inventory`, `api/tests/test_read_snapshot_inventory.py`, review of `CHANGELOG.md`, `log/changelog-2026-12-11.md` and this plan |

## Edge cases
- From spec:
  - The current project as the destination, and `null` for an operational task: `test_no_bump_without_change`.
  - A missing or invisible destination: `test_denials_match_missing_task` (`unknown`, Finance review for the owner).
  - A destination owner who is not a member of the team: `test_at105_owner_not_member`.
  - A source owner who is not a member of the team: `test_detach_needs_membership`.
  - A move to a restricted project removes the access of other readers: `test_destination_visibility_applies`.
  - A body with `title` and `project_id`: `test_text_and_link_in_one_update`.
  - A link change and a concurrent change of the same task: `test_move_waits_for_link`, `test_concurrent_links`, `test_link_against_team_change`.
  - An archived destination is not offered: `test_lifecycle_limits_choices`.
- Additional adversarial cases:
  - A denied actor with a stale `If-Match` gets `404`, never the `409` body with the current task: `test_link_revision_rules`.
  - A denied link in a general update also refuses the text change in the same body: `test_text_and_link_in_one_update`.
  - A failure after the increment rolls back the task change and the increment: `test_link_rollback_keeps_revision`.
  - A retained assignee who cannot read the restricted destination gets no access: `test_destination_visibility_applies`.
  - A Portfolio viewer grantee and a retired team grant are not in the audience: `test_administrator_choices`.
  - Every offered destination and the detachment work through the write, for the owner and for an administrator: `test_every_offered_choice_works`.
  - A request that names the current project on an archived task gets `404`, and a text-only update keeps `403`: `test_archived_task_link_requests`.
  - An activity row with an unknown action is left out with no error and no data: `test_unknown_action_left_out`.
  - HTML in a project name shows as text, and a list longer than the limit says so: `a long list and HTML in a name` (web).
  - The events hold no title: `test_link_events`.

## Notes
- Flaky risks:
  - The concurrency tests wait for a lock wait in `pg_stat_activity`, at most 10 seconds. They use no sleeps between the writes. A hold has a 10-second timeout, so a test cannot hang.
  - `test_concurrent_links` and `test_link_against_team_change` use `asyncio.gather()` without a hold. Either order gives one `200` and one `409`, so the assertion does not depend on the order.
- Determinism considerations:
  - The board order assertions read whole columns on the owner role in `(rank, id)` order.
  - The options are in name order, then ID order.
