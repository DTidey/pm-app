# Test Plan: written-updates-api

Path: `docs/test-plans/155-written-updates-api.md`

## What changed

- New module `progress_updates` with six routes: list, publish, correct, withdraw, restore and revisions.
- Four policy actions for the routes.
- The `project.changed` change values `updates` and `withdrawn`.
- Migration `0018`: the tables `progress_update` and `progress_update_revision`, `ck_progress_update_body`, `ix_progress_update_project` and the runtime grants.

## Acceptance tests (06)

- Spec 147, "Acceptance mapping", assigns these parts to I4-05:
  - AT-02 (updates), AT-12 (append), AT-38 (updates) and AT-87 (progress update)
  - AT-45 sentence 3, AT-28 (stale update write) and AT-37 (the update limits), as regressions.
- The tests name the child cases of `docs/acceptance/increment-4-catalogue.md` with the owner I4-05.
- AT-62.39 has an API part here, the frame to a viewer's page. Its screen part is I4-06.

## Acceptance criteria coverage

The tests are in `api/tests/test_progress_updates_api.py`, unless the line names another file.

- AC1: `api/tests/test_progress_update_migration.py`: `test_runtime_role_privileges`, `test_single_head`, `test_grants_and_lists`, `test_index_and_check`, `test_upgrade_downgrade_upgrade`, `test_adversarial_body_check`.
- AC2:
  - `test_at02_managers_publish` (AT-02.4, AT-02.52)
  - `test_at38_publish_denials` (AT-02.8, AT-02.9, AT-38.24, AT-38.25)
  - `test_publish_missing_project`, `test_archived_project_refuses_publish`, `test_closed_project_allows_publish` (LIF-03)
  - `test_at12_append` (AT-12.6, AT-12.7, AT-12.8)
  - `test_at38_viewer_reads_list` (AT-38.19)
  - `test_at37_28_paging` (AT-37.28), `test_cursor_bound_to_list`
  - `api/tests/test_authorize.py::test_progress_update_actions`.
- AC3:
  - `test_correction_does_not_refresh_progress_age` (AT-12.9, AT-12.12, AT-12.27)
  - `test_at02_47_ungranted_admin_on_restricted` (AT-02.47, AT-02.48)
  - `test_change_times_match_revisions` (PUB-02: `edited_at` and `withdrawn_at` equal the revision times)
  - `test_at37_correction_reason_limits` (AT-12.10, AT-12.11, AT-37.24, AT-37.25, AT-37.26)
  - `test_same_body_correction_writes_nothing`
  - `test_at38_correct_withdraw_denials` (AT-02.26 to AT-02.29, AT-38.26 to AT-38.29)
  - `test_current_owner_corrects_former_owner_update` (AC-10)
  - `test_archived_project_allows_pub01` (LIF-03)
  - `test_at28_stale_correction` (AT-28.17, AT-28.18), `test_if_match_required`, `test_downgraded_owner_refused`.
- AC4:
  - `test_at12_withdrawal` (AT-12.15, AT-12.28, AT-87.6, AT-87.7)
  - `test_at12_withdrawal_needs_reason` (AT-12.16, AT-12.17)
  - `test_at12_18_withdrawn_is_not_found` (AT-12.18)
  - `test_at12_19_latest_after_withdrawal` (AT-12.19, PUB-02).
- AC5:
  - `test_at12_restoration` (AT-12.21, AT-12.22, AT-12.29)
  - `test_at12_23_restore_denials` (AT-12.23, AT-02.38, AT-02.39, AT-38.54, AT-38.55)
  - `test_state_conflicts`
  - `test_at12_24_revisions` (AT-12.24), `test_at12_25_revisions_denied` (AT-12.25, AT-02.42, AT-38.60)
  - `test_administrator_list_of_withdrawn` (AC-20)
  - `test_restore_non_reader_not_found` (AC-02)
  - `test_revisions_paging` and `test_administrator_list_paging`: paged walks by 2 with the cursor.
- AC6:
  - `test_at12_33_publish_no_bump` (AT-12.33), `test_at87_11_correction_events` (AT-87.11), `test_at12_withdrawal`, `test_at12_restoration`, `test_write_modes` (DEC-62.15)
  - `api/tests/test_live_progress_updates.py::test_at87_watcher_frames` (AT-62.39 API part, AT-87.6, AT-87.7, AT-87.8, AT-87.11).
- AC7: `test_at37_body_limits` (AT-37.12, AT-37.13, AT-37.14), `test_at37_unicode_body` (AT-37.27), `test_publish_extra_fields_refused`, `test_at37_correction_reason_limits`.
- AC8: `test_at45_1_task_edit_keeps_update` (AT-45.1).

Shared tests that this packet updates. Each new entry is at the end of its list:

- `test_database.py`: the head is `0018`.
- `test_project_rag_migration.py::test_single_head`: one head, without the number.
- `test_project_edit_migration.py::test_single_head`: one head, without the number.
- `test_write_inventory.py`: the four write routes run `run_protected_write()` once each.
- `test_read_snapshot_inventory.py`: the list and the revisions read in an actor snapshot.
- `test_route_protection.py`: the new routes are interactive.
- `test_authorize.py`: the four new actions.
- `test_cursor_keys.py`: the update list and revision cursor contexts with their worst cases.
- `test_lock_inventory.py`: the update row lock of `_locked_update()` is an "other table" site.
- `test_migration_metadata.py`: the two new tables.
- `test_session_binding_inventory.py`: the two new reads are checked reads.
- `test_viewer_team_exposure.py`: the viewer walk of the new reads and the new write paths.
- `tests/test_workflow_docs.py`: the README grant lines match the migration grants.

## Edge cases

- The only update is withdrawn: `test_at12_19_latest_after_withdrawal`.
- A same-body correction: `test_same_body_correction_writes_nothing`.
- An owner after a withdrawal: `test_at12_18_withdrawn_is_not_found`.
- An owner transfer by SQL: `test_current_owner_corrects_former_owner_update`.
- An archived project: `test_archived_project_allows_pub01`.

## Adversarial cases

- Denied users with a stale `If-Match` get `403` or `404`, never the `409` with the update: `test_at38_correct_withdraw_denials`.
- A backdated publication that names `progress_published_at`, the author or the revision: `test_publish_extra_fields_refused`.
- A cursor of the ordinary list in the administrator list, and of one project in another: `test_cursor_bound_to_list`.
- An owner downgraded to Portfolio viewer: `test_downgraded_owner_refused`.
- A blank body of ASCII whitespace at the database check: `test_adversarial_body_check`.

## Commands

- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `UV_NO_SYNC=1 make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
