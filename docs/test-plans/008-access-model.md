# Test Plan: access-model

Path: `docs/test-plans/008-access-model.md`

## What changed
- Alembic revision `0003` with the tables `team`, `team_membership`, `project`, `project_access_grant` and `disclosure_revision`, the sequence `project_display_number_seq` and the runtime grants.
- The policy package `pm.policy`: the `Actor`, the selectors, `authorize()` and the write-transaction helper.
- The routes `GET /api/v1/projects`, `GET /api/v1/projects/{project_id}`, `GET /api/v1/teams` and `GET /api/v1/teams/{team_id}`.
- The access fixture in `dev-seed`, and the README section about it.
- The import-linter contracts in `pyproject.toml` and `make lint`.

## How the tests run
- The database tests use PostgreSQL 17 in testcontainers, with the migration role and the runtime role of packet 007.
- The `world` fixture writes the access fixture of `pm.operator.access_fixture` for the four synthetic users. It also adds three test-only users:
  - `stranger`: a Contributor with no relation
  - `outsider`: a Portfolio viewer with no relation
  - `suspended`: a suspended Contributor who is a member of Platform.
- The API tests make a session row directly and call the application in-process. `api/tests/test_dex_sign_in.py` signs in through the real Dex image and reads the project list.
- Each denied case is a direct JSON API request with a known record ID (03-access-control, section 5.2).
- There are no write endpoints. The write decisions are tested on `authorize()`, and the helper is tested directly on the runtime role.

## Acceptance tests (06 and 03-access-control)
- AT-14 (C), part: `api/tests/test_project_selectors.py` (`test_fixture_visibility`, `test_administrator_sees_everything`), `api/tests/test_projects_api.py::test_grant_list`. The "manage" part is the decision only: `api/tests/test_authorize.py::test_manager_actions`.
- AT-15 (P), part: `api/tests/test_access_changes.py::test_removing_routes`. Tasks and comments wait for Increment 2.
- AT-16 (P), part: `api/tests/test_project_selectors.py::test_adversarial_membership_without_grant`. Team boards and assignment wait for Increment 2.
- AT-24 (P), part: `api/tests/test_access_changes.py` (`test_new_grant_applies_next_request`, `test_downgrade_applies_next_request`, `test_suspension_applies_next_request`), `api/tests/test_actor.py::test_dependency_uses_current_role`.
- AT-38 (C), part: `api/tests/test_projects_api.py::test_viewer_reads_project_detail`, `api/tests/test_authorize.py::test_viewer_owner_gets_no_write`. Progress updates and risks and issues wait for Increment 2 and 4.
- AT-39 (C / P), part: C: `api/tests/test_project_selectors.py::test_grants_do_not_change_role`, `api/tests/test_authorize.py::test_viewer_owner_gets_no_write`. P: `api/tests/test_projects_api.py::test_downgraded_owner_loses_manager_schema`, `api/tests/test_protected_write.py::test_rereads_actor`.
- AT-41 (C), part: `api/tests/test_projects_api.py` (`test_invisible_project_same_as_missing`, `test_fixture_visibility_per_user`, `test_adversarial_total_before_pagination`), `api/tests/test_authorize.py::test_project_board`, `api/tests/test_teams_api.py::test_viewer_cannot_list_teams`. Task counts wait for Increment 2.
- AT-106 (P): not covered. It needs write endpoints (Increment 2). The helper tests in AC10 cover the lock order that it depends on.
- AT-01, AT-02 (C): not covered. Project creation and owner edits are Increment 2 and 4.

## Acceptance criteria coverage
- AC1: `api/tests/test_access_migration.py`:
  - `test_runtime_role_access_privileges`, `test_adversarial_runtime_role_cannot_write_access` (4 cases)
  - `test_project_defaults_and_display_numbers`, `test_project_checks` (4 cases), `test_grant_constraints`, `test_team_constraints`, `test_disclosure_revision_single_row`
  - `test_downgrade_removes_access_model`.
  - Also `api/tests/test_database.py::test_alembic_upgrade_and_downgrade` (head is `0003`).
- AC2: `api/tests/test_actor.py` (`test_load_actor_fields`, `test_suspended_actor_is_disabled`, `test_unknown_user_has_no_actor`, `test_actor_without_memberships`, `test_dependency_uses_current_role`).
- AC3: `api/tests/test_project_selectors.py`:
  - `test_fixture_visibility` (4 users), `test_administrator_sees_everything`, `test_no_relation_sees_organisation_projects` (2 users)
  - `test_suspended_actor_sees_nothing`, `test_missing_actor_sees_nothing`, `test_grants_do_not_change_role`, `test_downgraded_owner_keeps_visibility`
  - `test_project_grants_for_managers_only`.
- AC4: `api/tests/test_team_selectors.py` (`test_visible_teams` with 6 users, `test_missing_actor_sees_no_team`).
- AC5: `api/tests/test_authorize.py`:
  - one test for each action group: read, create, manager actions, archive rules, boards, administration, team list, team read and team board
  - `test_suspended_actor_denied` (every action, Contributor and administrator), `test_viewer_owner_gets_no_write`
  - `test_unknown_action_denies` (6 cases), `test_missing_actor_denies`, `test_action_string_matches_enum`.
- AC6: `api/tests/test_projects_api.py` (`test_fixture_visibility_per_user`, `test_archive_scopes`, `test_pagination_keeps_total`, `test_limit_bounds`, `test_invalid_cursor` with 8 cases). `api/tests/test_cursor_keys.py` (`test_project_cursor_keys` with 9 cases, `test_other_context_cursor`, `test_cursor_key_edges`, the helper tests).
- AC7: `api/tests/test_projects_api.py` (`test_viewer_reads_project_detail`, `test_manager_schema` with 4 cases, `test_grant_list`, `test_downgraded_owner_loses_manager_schema`, `test_invisible_project_same_as_missing` with 4 users).
- AC8: `api/tests/test_teams_api.py` (all tests), `api/tests/test_cursor_keys.py::test_team_cursor_keys` (10 cases), `test_team_pages_with_non_bmp_names`, `test_worst_case_cursor_round_trips` (11 cases), `test_every_cursor_context_has_a_worst_case`, `test_cursor_one_over_limit`.
- AC9: `api/tests/test_access_changes.py` (all tests).
- AC10: `api/tests/test_protected_write.py` (`test_lock_order`, `test_waits_for_access_change`, `test_access_change_waits_for_write`, `test_opposite_order_does_not_deadlock`, `test_rereads_actor`, `test_invisible_project` with 2 cases).
- AC11: `api/tests/test_protected_write.py` (`test_retry_then_success` with 2 cases, `test_retries_exhausted`, `test_retry_exhausted_gives_503`, `test_lock_timeout_rolls_back_failed_attempt`).
- AC12: `api/tests/test_import_boundary.py::test_contracts_kept`, `tests/test_repo_config.py::test_makefile_targets`.
- AC13: `api/tests/test_operator.py` (`test_dev_seed_fixture`, `test_dev_seed_rerun`), `api/tests/test_projects_api.py::test_fixture_visibility_per_user`, `api/tests/test_dex_sign_in.py::test_sign_in_through_dex_as_each_role`.
- AC14: `api/tests/test_route_protection.py::test_every_api_route_is_protected`, `api/tests/test_projects_api.py` (`test_routes_need_a_session` with 3 paths, `test_openapi_lists_access_routes`), `tests/test_proxy_image.py::test_protected_route_reaches_api`.
- AC15: `tests/test_workflow_docs.py::test_readme_access_fixture`.
- AC16: `api/tests/test_migration_metadata.py`:
  - `test_env_metadata_in_fresh_process`: a separate process runs Alembic offline and records the `target_metadata` of `env.py`
  - `test_registry_imports_every_model_module`, `test_every_model_table_is_expected`
  - `test_autogenerate_finds_no_difference` (Docker).
  - Also `api/tests/test_import_boundary.py` (the `db-beside-registry` case).
- AC17: `tests/test_workflow_docs.py` (`test_readme_grants_match_migrations`, `test_adversarial_readme_grant_drift_detected`).

## Adversarial cases (AGENTS.md: at least 3 beyond the spec edge cases)
- A selector that forgets the visibility filter: `test_project_selectors.py::test_adversarial_unfiltered_select_differs`. A raw select shows the four restricted names that the selector hides.
- A grant to a retired team, also with a stale actor that still carries the team ID: `test_project_selectors.py::test_adversarial_retired_team_grant`, `test_projects_api.py::test_adversarial_retired_team_grant_detail`.
- A count computed after pagination: `test_projects_api.py::test_adversarial_total_before_pagination`. With `limit=1` the total stays 3.
- A forged cursor: `test_projects_api.py::test_adversarial_forged_cursor_stays_filtered`. It moves the start only and never widens the result.
- Membership without a grant: `test_project_selectors.py::test_adversarial_membership_without_grant`.
- A viewer who is a team member: `test_team_selectors.py::test_adversarial_viewer_member_sees_no_team`.
- A record of the wrong type for an action: `test_authorize.py::test_adversarial_wrong_record_type` (6 cases).
- A forbidden import in a route, the users route, `auth`, `operator` and `policy`: `test_import_boundary.py::test_adversarial_forbidden_import_fails` (6 cases).
- Locks in the wrong order: `test_protected_write.py::test_adversarial_unsorted_order_blocks`. It shows the wait that the ID order prevents.
- A database error that is not a lock conflict: `test_protected_write.py::test_other_errors_not_retried`. The write is not repeated.
- The runtime role tries to add a grant, add a membership or delete rows: `test_access_migration.py::test_adversarial_runtime_role_cannot_write_access`.
- Cursor keys that PostgreSQL cannot compare: `test_cursor_keys.py`. Each one gives the exact 400 body with no SQL text, host or role.
- A table import in `pm.db` beside the registry, and SQLAlchemy in the users route: `test_import_boundary.py` (`db-beside-registry`, `users-router-sqlalchemy`).
- A README without one grant line: `test_workflow_docs.py::test_adversarial_readme_grant_drift_detected`.

## Edge cases from the spec
- A missing project ID and a restricted project ID: `test_invisible_project_same_as_missing`.
- Two routes to one project: `test_removing_routes`.
- A downgraded owner and a suspended owner: `test_downgraded_owner_keeps_visibility`, `test_downgraded_owner_loses_manager_schema`, `test_rereads_actor`, `test_suspension_applies_next_request`.
- `limit=0` and `limit=201`: `test_limit_bounds`.
- The last page: `test_pagination_keeps_total`, `test_team_pagination`.
- An empty cursor: FastAPI passes `cursor=` as an empty string, and `decode_cursor()` refuses it with 400 (`test_invalid_cursor`).

## Commands
```bash
make lint
make test
make security
make precommit
uv run pytest api/tests/test_protected_write.py -q
```

## Result
- `make lint`: passed. ruff, ruff format, mypy (97 files), `lint-imports` (3 contracts kept), `tsc` and ESLint.
- `make test`: 1225 pytest tests passed, 0 skipped. The Docker tests ran, including PostgreSQL 17, the Dex sign-in and the image tests. Vitest: 54 passed. The web build and the `eval` check passed.
- `make security`: bandit, pip-audit and npm audit found no issues.
- `make precommit`: ruff and ruff-format passed.

## Review round 2
Codex reviewed tip `c3c483c`. The round adds these tests:
- Finding 1 (migration metadata): `api/tests/test_migration_metadata.py` (4 tests) and one boundary case.
- Finding 2 (cursor keys): `api/tests/test_cursor_keys.py` (33 tests). `test_adversarial_forged_cursor_stays_filtered` now starts after a real display number, because a key below 1 is refused.
- Finding 3 (README grants): 2 tests in `tests/test_workflow_docs.py`.
- Finding 4 (route contract): the `users-router-sqlalchemy` boundary case.
- Findings 5 and 6 change only the spec.

## Review round 3
Codex reviewed tip `d0ee580`. The round adds these tests:
- Finding 1 (cursor length): 14 tests in `api/tests/test_cursor_keys.py`.
  - The worst valid key of every list context round-trips within `MAX_CURSOR_LENGTH`. The keys use 4-byte characters, control characters, quotes and extreme integers.
  - A test fails when a new module makes cursors without a worst case.
  - A Docker test pages through teams with 100-character non-BMP names, one team for each page.
  - A cursor one character over the limit gives the exact 400 body.
  - The bad-cursor tests forge cursors with ASCII JSON escapes, because the server encoder never writes a lone surrogate.
- Finding 2 (retry rollback): `test_lock_timeout_rolls_back_failed_attempt` uses a real lock timeout on the runtime role.
