# Test Plan: risks-issues-api

Path: `docs/test-plans/159-risks-issues-api.md`

## What changed

- New module `risks_issues` with nine routes: register, create, read, `PATCH`, withdraw, restore, revisions, history and responsible candidates.
- Six policy actions and the selector `responsible_candidates()`.
- `ProjectView.risk_count` and `ProjectView.issue_count`.
- The `project.changed` change value `risks_issues`, and five `risk_issue.*` history actions.
- Migration `0021`: the tables `risk_issue` and `risk_issue_revision`, the `RI-` sequence, the checks, the index, `activity.risk_issue_id` and the runtime grants.

## Acceptance tests (06)

- Spec 147, "Acceptance mapping", assigns these parts to I4-07:
  - AT-02 (risks), AT-12, AT-38 (risks), AT-98 (`RI-`) and AT-137.12
  - AT-28 (stale risk/issue write) and AT-37 (the risk/issue limits), as regressions.
- The tests name the child cases of `docs/acceptance/increment-4-catalogue.md` with the owner I4-07.
- AT-62.40 has an API part here, the frame to a viewer's page. Its screen part is I4-08.
- AT-120.135, AT-120.136 and AT-120.137 belong to I4-12c. This packet tests their API part in `test_lif03_*`.

## Acceptance criteria coverage

The tests are in `api/tests/test_risks_issues_api.py`, unless the line names another file.

- AC1: `api/tests/test_risk_issue_migration.py`: `test_runtime_role_privileges`, `test_revision_chain`, `test_grants_and_lists`, `test_checks_and_indexes`, `test_upgrade_downgrade_upgrade`, `test_adversarial_checks`, `test_adversarial_activity_needs_risk_issue`. Also `test_database.py` (head `0021`) and `test_migration_metadata.py`.
- AC2:
  - `test_at02_managers_create` (AT-02.5, AT-02.53, AT-98.16)
  - `test_at98_display_ids` (AT-98.16, AT-98.17), `test_at98_display_id_stays` (AT-98.18, AT-98.19)
  - `test_at38_create_denials` (AT-02.10, AT-02.11, AT-38.30, AT-38.31), `test_create_missing_project`
  - `test_at37_create_refusals` (AT-37.16, AT-37.17, AT-37.19, AT-37.20, AT-37.22, AT-37.23)
  - `test_at37_limits_stored_unchanged` (AT-37.15, AT-37.18, AT-37.21)
  - `api/tests/test_authorize.py::test_risk_issue_actions`.
- AC3: `test_lif03_archived_refuses_create` (AT-120.137 API part), `test_lif03_open_and_closed_allow_create` (AT-120.135, AT-120.136 API parts), `test_lif03_archived_refuses_managed_edit`.
- AC4: `test_at38_reads` (AT-38.21), `test_register_filters` (AT-38.20), `test_register_pages` (AT-37.29, AT-37.30, AT-37.31).
  - Cursor stability: `test_register_cursor_after_anchor_closes`, `test_register_cursor_after_anchor_withdrawn`, `test_register_cursor_of_other_project`.
- AC5:
  - `test_responsible_person_rules` (AT-02.14 to AT-02.18), `test_suspended_responsible_person`
  - `api/tests/test_responsible_candidates.py`: `test_candidate_sets`, `test_candidate_denials`, `test_archived_owner_reads`, `test_candidate_pages` (AT-37.32).
- AC6:
  - `test_managed_edit` (AT-12.37), `test_managed_edit_same_values`
  - `test_correction_with_managed_edit`, `test_patch_validation` (AT-12.34, AT-12.35, AT-37 for a correction over a text limit and a NUL in the reason)
  - `test_at38_patch_denials` (AT-02.12, AT-02.13, AT-02.30 to AT-02.35, AT-02.43, AT-02.44, AT-38.32, AT-38.33, AT-38.52, AT-38.53)
  - `test_at28_stale_patch` (AT-12.4, AT-12.5, AT-28.19, AT-28.20).
- AC7: in `api/tests/test_risks_issues_pub01.py`:
  - `test_at02_correction` (AT-12.30, AT-12.36), `test_same_text_correction`, `test_write_modes` (DEC-62.15)
  - `test_withdrawal` (AT-12.31, AT-12.40, AT-12.44), `test_withdrawn_record_writes`
  - `test_administrator_list_holds_every_status`, `test_include_withdrawn_denied` (AC-20)
  - `test_restoration` (AT-12.32, AT-12.41), `test_concurrent_restorations`, `test_restore_denials` (AT-02.40, AT-02.41, AT-12.46, AT-12.47, AT-38.58, AT-38.59)
  - `test_administrator_on_restricted_project` (AT-02.49, AT-02.50, AT-02.53, AT-02.54)
  - `test_lif03_archived_allows_pub01`, `test_at38_withdrawal_denials` (AT-02.36, AT-02.37, AT-02.45, AT-02.46, AT-38.34, AT-38.35)
  - `test_revisions` (AT-12.38, AT-12.45, AT-12.48, AT-12.49), `test_revisions_pages`, `test_owner_change`
  - `api/tests/test_live_risks_issues.py::test_watcher_frames` (AT-62.40 API part, AT-87.12).
- AC8: `test_counts` (AT-12.39), `test_at12_never_a_card` (AT-12.1, AT-12.2, AT-12.3).
- AC9: `test_at137_12_no_search_branch` (AT-137.12, AT-137.14).
- AC10: `test_history`, `test_history_pages` in `api/tests/test_risks_issues_pub01.py`.

## Shared inventories

New entries at the end of each list:

- `test_write_inventory.py`: create, `PATCH`, withdraw and restore.
- `test_read_snapshot_inventory.py`, `test_session_binding_inventory.py`, `test_viewer_team_exposure.py` and `test_route_protection.py`: the five read routes and the write routes.
- `test_cursor_keys.py`: the register, revision, history and candidate cursors.
- `test_lock_inventory.py`: `locked_risk_issue()` and `record_risk_issue_activity()`.

## Refused writes

Each test that expects a `4xx` from a write route asserts no new outbox row and the same disclosure revision. The helpers are `before_write()` and `assert_no_write()` in `api/tests/risk_support.py`.

## Adversarial cases

- A mixed `PATCH` with a reason, without a reason and with nulls (`test_correction_with_managed_edit`).
- A managed edit with a reason, an empty body, and a body with only a reason (`test_patch_validation`).
- A withdrawn record read and written by its own owner, and by an administrator (`test_withdrawn_record_writes`).
- A register cursor used with another filter, and a history cursor used for another record (`test_register_pages`, `test_history_pages`).
- The downgrade with history entries, then a second upgrade (`test_upgrade_downgrade_upgrade`).
- A `%` in the candidate search, and a search text over 200 characters (`test_candidate_pages`).
- A responsible person suspended after the selection (`test_suspended_responsible_person`).

## Commands

- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `UV_NO_SYNC=1 make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
