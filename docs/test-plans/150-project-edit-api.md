# Test Plan: project-edit-api

Path: `docs/test-plans/150-project-edit-api.md`

## What changed

- New route `PATCH /api/v1/projects/{project_id}` with `If-Match` on `project.revision`.
- Each edit with a change raises the revision, writes one project history entry in `activity` and one `project.changed` outbox row.
- `project.changed` is in `PAYLOAD_KEYS`. `event_frames()` gives no frame for it.
- Migration `0016`: two activity actions, `ck_activity_project`, `ix_activity_project` and the outbox event type.

## Acceptance tests (06)

- Acceptance tests: AT-02 (the standard fields part), AT-03, AT-51, AT-38 (the project edit denial) and AT-28 (regression for a stale project write). Spec 147, "Acceptance mapping", assigns these parts to I4-01.
- AT-106 has no I4-01 pair. Spec 147 assigns the RAG and owner transfer pairs to I4-04 and I4-10.

## Acceptance criteria coverage

The tests are in `api/tests/test_project_edit_api.py`, unless the line names another file.

- AC1: `test_owner_edits_fields` (AT-02), `test_only_named_fields_change`, `test_unchanged_body_writes_nothing`.
- AC2: `test_at02_managers_edit` (AT-02), `test_at38_denials` (AT-38), `test_at38_denials_with_stale_revision` (AT-38), `test_missing_project_not_found`, `test_archived_project_refused`, `test_archived_refused_with_stale_revision`, `test_closed_project_edit_allowed`.
- AC3: `test_downgraded_owner_refused`, `test_downgraded_owner_refused_with_stale_revision`. The new entry in `api/tests/test_write_inventory.py` proves that the route runs `run_protected_write()` once.
- AC4: `test_if_match_required`, `test_at28_stale_revision` (AT-28), `test_future_revision_conflict`.
- AC5: `test_extra_fields_refused`, `test_refused_body_with_stale_revision`, `test_limits_refused`, `test_limits_accepted_in_full`.
- AC6: `test_dates_refused`, `test_null_clears_dates`.
- AC7: `test_at03_task_completion_keeps_status` (AT-03), `test_at51_five_statuses` (AT-51), `test_lif01_reopen_keeps_task_states`.
- AC8: `test_history_entries`.
- AC9: `test_outbox_event`, `test_project_changed_gives_no_frame`, `test_project_changed_payload_keys`.
- AC10: `api/tests/test_project_edit_migration.py`: `test_runtime_role_privileges`, `test_single_head`, `test_lists_match_the_enums`, `test_index_and_checks`, `test_upgrade_downgrade_upgrade`, `test_adversarial_project_entry_needs_project`.

Shared tests that this packet updates:

- `test_database.py`: the head is `0016`.
- `test_field_change_migration.py::test_single_head`: one head, without the number.
- `test_assignee_replaced_migration.py::test_actions_match_the_enum`: compares the `task.*` actions only.
- `test_route_protection.py`: the project read and the project edit share their path.
- `test_lock_inventory.py`: `record_project_activity()` is an "other table" site, because its entry has no task.

## Edge cases

- From spec:
  - A body with the stored values only: `test_unchanged_body_writes_nothing`.
  - Clearing the start date allows an earlier target: `test_null_clears_dates`.
  - A Completed project is renamed and reopened, and no task changes: `test_closed_project_edit_allowed`, `test_lif01_reopen_keeps_task_states`.
  - A suspended owner: `test_downgraded_owner_refused` (`401`, the session ends).
  - An administrator edits another owner's project: `test_at02_managers_edit`.
- Additional adversarial cases:
  - A body that names `owner_id`, `visibility`, `archived`, `rag`, `rag_reason`, `grants`, `custom_values`, `revision`, `display_id` or `task_counts` gets `422`, and nothing changes: `test_extra_fields_refused`.
  - A missing project and an unreadable project get the same `404` body: `test_missing_project_not_found`, `test_at38_denials`.
  - A revision ahead of the stored revision is stale: `test_future_revision_conflict`.
  - Every error that comes before the revision check wins over a stale `If-Match` (revision 7). The body holds no `current` project, no grant and no other manager-view field. Nothing changes:
    - `404` for an unreadable project: `test_at38_denials_with_stale_revision`.
    - `403` for a viewer, an outsider, a non-owner Contributor and a viewer of a restricted project: `test_at38_denials_with_stale_revision`.
    - `403` for the downgraded owner: `test_downgraded_owner_refused_with_stale_revision`.
    - `403` for an archived project: `test_archived_refused_with_stale_revision`.
    - `422` for a refused field and for a blank name: `test_refused_body_with_stale_revision`.
  - A weak tag, a list of tags and `*` are not a valid `If-Match`: `test_if_match_required`.
  - A name with an unpaired surrogate gets `422`: `test_limits_refused`.
  - The history entry holds no project name: `test_history_entries`.
  - A `project.changed` payload with a value, a `pos` or a task ID is not admissible: `test_project_changed_payload_keys`.
  - A `project.*` entry without a project is refused by the database: `test_adversarial_project_entry_needs_project`.

## Notes

- Flaky risks: none known. The tests use no timer and no live hub.
- Determinism considerations: each test starts from the access fixture. The history order uses UUIDv7 IDs, which follow the write order in one process.
