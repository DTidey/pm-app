# Test Plan: grant-management-api

Path: `docs/test-plans/158-grant-management-api.md`

## What changed

- Migration `0020`: `INSERT, DELETE` on `project_access_grant` for the runtime role, and four new history actions.
- New routes: grant add, grant removal, the visibility change, the grant list and the grant candidates.
- Each write is an access change with the `Timeouts` of DEC-62.15, a bump, an audit row and a history entry.
- `_Before.undo()` in `pm.live.affected` undoes the grant and visibility payloads.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", gives I4-09b these parts:
  - AT-14 (grant management), AT-15 (new regression case) and AT-24 (grant change)
  - AT-88, AT-102 and AT-107 (grant removal)
  - AT-106 (grant removal through the route).
- The test names hold the child case IDs of `docs/acceptance/increment-4-catalogue.md` where one test covers a case.
- Cases of other packets or not covered here:
  - AT-14.18 to AT-14.20 are I4-11 screen cases.
  - AT-88.13 and the WEB parts of AT-107.21 to AT-107.27 need the access screen and a browser. The only web change of this packet is the history guard. The API and LIVE parts are covered.

## Acceptance criteria coverage

The tests are in `api/tests/`.

- AC1: `test_project_grants_migration.py`: `test_runtime_role_privileges`, `test_down_revision`, `test_lists_match_the_enum`, `test_check_holds_the_actions`, `test_upgrade_downgrade_upgrade`, `test_adversarial_runtime_role_limits`. `test_access_migration.py::test_runtime_role_access_privileges`. `test_database.py::test_alembic_upgrade_and_downgrade` (head `0020`).
  - `0020` is on `0021` of packet 159, and `0021` is on `0019` of packet 157. `test_upgrade_downgrade_upgrade` checks that the task archive and risk/issue actions stay at each step.
  - `test_risk_issue_migration.py`, `test_task_archive_migration.py`, `test_project_rag_migration.py`, `test_progress_update_migration.py` and `test_project_edit_migration.py` follow the new head and action lists.
- AC2: `test_project_grants_api.py`:
  - `test_at14_24_user_grant_added` (AT-14.1, AT-14.14, AT-24.10)
  - `test_at14_team_grant_added` (AT-14.2, AT-14.3, AT-14.25)
  - `test_add_refusals` (AT-14.8 to AT-14.13)
  - `test_add_body_refused`, `test_add_both_grantees_refused`
  - `test_add_unknown_key_refused`: a valid grantee with a `role` key gets `422`, and no grant row is added
  - `test_at37_34_no_grant_limit` (AT-37.34).
- AC3: `test_project_grants_api.py`: `test_at24_grant_removed` (AT-14.4, AT-14.15, AT-14.17, AT-14.22, AT-14.26), `test_remove_other_grant_not_found`.
- AC4: `test_project_grants_api.py`: `test_visibility_changed` (AT-14.16, AT-14.27, AT-24.12, AT-24.13), `test_visibility_revision_rules`, `test_visibility_value_refused`.
- AC5: `test_project_grants_api.py`:
  - `test_non_manager_forbidden` (AT-14.6, AT-14.7, AT-14.23, AT-14.24, AT-38.42, AT-38.43, AT-38.50, AT-38.51)
  - `test_unreadable_not_found`, `test_archived_project_accepts_access_changes` (LIF-03)
  - `test_at38_56_57_viewer_cannot_remove_own_grant` (AT-38.56, AT-38.57)
  - `test_non_manager_forbidden_before_grantee_checks` (the authority check comes first)
  - `test_at14_viewer_grant_confers_no_role` (AC-01).
- AC6: `test_project_grants_api.py`: `test_access_change_mode`, `test_history_entries`, and the payload, audit and entry checks of the AC2 to AC4 tests.
- AC7: `test_project_grants_api.py`: `test_candidates`, `test_candidate_pages` (AT-37.33), `test_candidate_text_limit`. The grant list in `test_at14_24_user_grant_added` (AT-14.21). The route inventories.
- AC8: `test_project_grants_access.py`:
  - `test_at106_route_removal_first_rejects_grantee_edit`, `test_at106_route_edit_first_stays` (team grant route)
  - `test_at106_39_42_user_grant_route_pair` (AT-106.39 to AT-106.42)
  - `test_at106_route_removal_against_rag` (AT-106.43, AT-106.44)
  - The regression `test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit`.
- AC9: `test_project_grants_access.py`:
  - `test_at88_102_removal_closes` (AT-88.10, AT-88.11, AT-88.15, with the task page)
  - `test_purge_paths_close_every_lost_view`: each lost view of both purge paths, and the watcher who keeps them
  - `test_at88_14_remaining_route_keeps` (AT-88.14), `test_at88_16_visibility_change_closes` (AT-88.16).
  - `test_project_grants_handoff.py` (AT-88.12, AT-102.12 to AT-102.16).
- AC10: `test_project_grants_access.py`:
  - `test_at107_removal_refetches_team_board` (AT-107.21 to AT-107.24, API part, and AT-107.28)
  - `test_visibility_restricted_refetches_team_board` (AT-107.29, AT-107.30)
  - `test_grant_on_organisation_project_no_refetch`
  - `test_removal_refetches_inbox_only_when_affected`, `test_grant_added_refetches_inbox`
  - `test_undo_grant_branches`, `test_undo_visibility_branch`, `test_undo_grant_keeps_other_state`, `test_undo_mixed_visibility_and_grant`
  - `test_mixed_restrict_then_removal_refetches_once` (a visibility change and a grant removal of one project).
- AC11: `test_project_grants_access.py::test_at15_route_removes_one_of_two_routes` (AT-15.14 to AT-15.17).
- AC12: `web/src/ProjectHistory.test.tsx`:
  - the grant and visibility entries show a neutral text with the name, never the ID
  - a grant entry with an empty name shows a neutral grantee and no ID
  - an unknown action without fields shows a neutral text and does not fail
  - the RAG, status and edit entries keep their text.
- Written updates of packet 155, after the merge of main: `test_project_grants_access.py`:
  - `test_updates_follow_grant_removal`: the update list and a publication get `404` after the grant removal
  - `test_at45_2_grant_change_keeps_update_time` (AT-45.2)
  - `test_undo_ignores_update_payloads`: the `progress_update.*` payloads change no before-state.

## Adversarial cases

- A body with both grantees, no grantee or a bad ID gets `422`, and nothing changes.
- A grant ID of another project gets `404`, and that grant stays.
- A candidate cursor of another kind or another project gets `400`. A `%` text matches nothing.
- A grant payload that names no grantee changes no before-state.
- The runtime role still cannot update a grant row.
- A non-manager who names a missing user, a suspended user or a retired team gets `403`, not `422` or `409`.
- A candidate text of 201 characters gets `422`. A text of 200 characters is read.
- Mutation check: the log lists the tests that fail without the undo branches, with the pytest summary lines.

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_project_grants_migration.py api/tests/test_project_grants_api.py api/tests/test_project_grants_access.py api/tests/test_project_grants_handoff.py -q
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
```
