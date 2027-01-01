# Test Plan: custom-values

Path: `docs/test-plans/168-custom-values.md`

## What changed

- Migration `0023`: `project.custom_values`, `risk_issue.custom_values`, their GIN indexes and the actions `project.custom_values_changed` and `risk_issue.custom_values_changed`.
- `custom_values` on the project create and `PATCH`, and on the risk/issue create and managed edit.
- CF-05 at create and at the next ordinary edit.
- `custom_values` on every project and risk/issue read, with the viewer removal of `readable_fields()`.
- The value history entries of both histories.
- The CF-10 job on project and risk/issue fields.
- Web: `RecordFields.tsx` on the project page and in the risk/issue detail, and the history contracts.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns to I4-15b: AT-54 (values), AT-55, AT-56 (required), AT-57 (values), AT-58, AT-60 (values), AT-74, AT-76 (API part) and AT-77 (values).
- `docs/acceptance/increment-4-catalogue.md` gives I4-15b its child cases. The table maps them to tests.
- The files are `api/tests/test_record_values_api.py` (API), `test_record_values_catalogue.py` (CAT), `test_record_values_job.py` (JOB) and `test_record_values_migration.py` (MIG).

| Child case | Test |
|---|---|
| AT-54.16 to AT-54.20, AT-54.23 to AT-54.25 | CAT `test_at54_fields_on_their_record_types`. API `test_at54_project_value_round_trip`, `test_at54_risk_values_org_and_own_project` |
| AT-55.45 to AT-55.53, AT-55.76, AT-55.80 to AT-55.88, AT-55.111, AT-55.116, AT-55.117, AT-55.125, AT-55.126 | CAT `test_at55_valid_values_read_back` (project and risk/issue) |
| AT-55.54 to AT-55.75, AT-55.77, AT-55.89 to AT-55.110, AT-55.112, AT-55.118 to AT-55.123, AT-55.127 to AT-55.132 | CAT `test_at55_refused_values_change_nothing` (project and risk/issue). API `test_at55_limits_and_atomic_update` |
| AT-55.78, AT-55.79, AT-55.113, AT-55.114 | CAT `test_at55_suspended_person_stays` |
| AT-56.17 to AT-56.21 | API `test_at56_required_at_project_create`, `test_at56_required_on_risks_issues`. CAT `test_at56_refused_creates_and_next_edit` |
| AT-56.22 to AT-56.26 | API `test_at56_required_after_projects_exist`, `test_at56_required_on_risks_issues`. CAT `test_at56_refused_creates_and_next_edit` |
| AT-56.27, AT-56.30, AT-56.33, AT-56.34, AT-56.36 | API `test_at56_required_after_projects_exist` |
| AT-56.28, AT-56.29, AT-56.35, AT-56.37 | CAT `test_at56_exempt_routes` |
| AT-56.38, AT-56.39 | API `test_at56_required_on_risks_issues`. CAT `test_at56_exempt_routes` |
| AT-57.16, AT-57.17 | API `test_at57_retired_key` |
| AT-57.18, AT-57.20 | CAT `test_at57_project_field_on_risks` |
| AT-58.17 to AT-58.20, AT-58.30 to AT-58.33 | JOB `test_at58_conversions_keep_values` |
| AT-58.22, AT-58.23, AT-58.35, AT-58.36 | CAT `test_at58_option_rename` |
| AT-58.24, AT-58.34, AT-58.37 | CAT `test_at58_refused_changes` |
| AT-58.25, AT-58.26, AT-58.28 | JOB `test_at58_option_removal_on_projects` |
| AT-58.27, AT-58.29 | JOB `test_at58_option_removal_on_risks_issues` |
| AT-60.21 to AT-60.24 | API `test_at60_project_value_history`, `test_at60_risk_value_history`. `historyContract.test.tsx`, `valueHistory.test.tsx` |
| AT-38.61 to AT-38.64 | CAT `test_at38_viewer_cannot_set_values` |
| AT-74.1 to AT-74.10, AT-74.12, AT-74.13 | API `test_at74_value_edit_authority`. CAT `test_at74_responsible_person_project_value` |
| AT-76.1, AT-76.2, AT-76.4 to AT-76.9 | API `test_at76_viewer_reads_no_contributors_only_values`, `test_decision17_viewer_gets_embedded_labels` |
| AT-76.3, AT-76.14, AT-76.15 | CAT `test_at76_no_task_field` |
| AT-77 (values) | API `test_at77_viewer_naming_hidden_key` (the authority-first order only) |
| AT-85.5, AT-85.7 | CAT `test_at85_viewer_events`. API `test_at85_outbox_names_keys_only` |
| AT-120.213 | JOB `test_at120_archived_project_mapped_for_organisation_field` |

- AT-58.25 asks for reads during the job. The job runs in one transaction, as for tasks (packet 110). The packet 110 tests of the task job cover the read isolation. This packet reads the values after the job.
- AT-85.6 (refetch on the page) and the WEB child cases of I4-16b wait for that packet.

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | MIG `test_down_revision`, `test_lists_match_the_enums`, `test_head_columns_indexes_and_privileges`, `test_upgrade_downgrade_upgrade`, `test_adversarial_runtime_role_limits`, `test_adversarial_null_values_refused` |
| AC2 | API `test_at54_project_value_round_trip`, `test_at54_risk_values_org_and_own_project`, `test_at55_limits_and_atomic_update`, `test_at57_retired_key`, `test_adversarial_wrong_record_keys`, `test_adversarial_suspended_person_refused`, `test_adversarial_malformed_bodies`. CAT AT-54 and AT-55 tests |
| AC3 | API `test_at56_required_at_project_create`, `test_at56_required_after_projects_exist`, `test_at56_required_on_risks_issues`. CAT `test_at56_refused_creates_and_next_edit`, `test_at56_exempt_routes` |
| AC4 | API `test_at74_value_edit_authority`, `test_lif03_archived_project_refuses_values`. CAT `test_at74_responsible_person_project_value`, `test_at38_viewer_cannot_set_values` |
| AC5 | API `test_at76_viewer_reads_no_contributors_only_values`, `test_decision17_viewer_gets_embedded_labels`, `test_at77_viewer_naming_hidden_key`. CAT `test_at76_no_task_field` |
| AC6 | API `test_at60_project_value_history`, `test_at60_risk_value_history`. `historyContract.test.tsx` (the new entries in the valid list, with every missing and wrong-typed top key). `valueHistory.test.tsx` (valid entries, each missing and wrong-typed key of `change`) |
| AC7 | API `test_at85_outbox_names_keys_only`. CAT `test_at85_viewer_events` |
| AC8 | `RecordFields.test.tsx` (values, reader, save, CF-05 refusal, conflict, no field). `RiskIssueFieldSwitch.test.tsx` (a record switch closes the editor, and the draft of A never reaches the save of B). `e2e/tests/record-values.spec.ts` with 3 axe scans |
| AC9 | JOB `test_at58_option_removal_on_projects`, `test_at58_conversions_keep_values`, `test_at58_option_removal_on_risks_issues`, `test_lif03_archived_project_blocks_the_job`, `test_at120_archived_project_mapped_for_organisation_field` |

## Adversarial cases

- A key of the wrong record type (`test_adversarial_wrong_record_keys`):
  - a project custom field on risks/issues, sent on the project record
  - a task field of the project, sent on a risk/issue.
- `custom_values: null`, an empty object, and values with a text correction (`test_adversarial_malformed_bodies`).
- A new person value of a suspended user (`test_adversarial_suspended_person_refused`).
- A viewer `PATCH` that names a hidden key gets the same answer as one that names an unknown key (`test_at77_viewer_naming_hidden_key`).
  - The test shows the authority-first order only. Both writes answer `403` before any key check.
  - No Increment 4 route lets a viewer name a key after the authority check.
- A null `custom_values` column and runtime deletes are refused (`test_adversarial_null_values_refused`, `test_adversarial_runtime_role_limits`).

## Changed existing tests

- `test_projects_api.py` and `test_risks_issues_api.py`: the pinned answer keys gain `custom_values`.
- `test_project_archive_migration.py`, `test_progress_update_migration.py` and `test_database.py`: the head is `0023`.
- `test_project_edit_migration.py`, `test_project_rag_migration.py`, `test_risk_issue_migration.py`, `test_task_archive_migration.py` and `test_project_grants_migration.py`: the two new actions count as newer actions. The risk/issue head check expects `custom_values` now.
- `test_lock_inventory.py`: two appended lock sites, `lock_records()` of the CF-10 job and `record_owner_activities()`.
- `test_field_definitions_records.py`: an allowed CF-10 change of a project or risk/issue field is accepted (`202`) now.
