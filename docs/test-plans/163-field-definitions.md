# Test Plan: field-definitions

Path: `docs/test-plans/163-field-definitions.md`

## What changed

- The field definition gates accept the record types `project` and `risk_issue`. `require_task()` is removed.
- `_check_flags()` takes the record type. "Required when created" is accepted on organisation fields of projects and risks/issues. "Show on cards" is refused on them.
- `field.read` lets a Portfolio viewer read active organisation fields of projects and risks/issues that are not "Contributors only".
- The project limit set counts tasks and risks/issues together (DEC-62.9). The organisation set stays one set for each record type.
- The person picker serves the project, a new project, a risk/issue and a new risk/issue.
- An allowed CF-10 change of a project or risk/issue field gets `422 record_type_not_available` until I4-15b.

## Acceptance tests (06)

- Spec 147, "Acceptance mapping", assigns these parts to I4-15a: AT-54 (definitions), AT-57 (definitions), AT-59, AT-60 (definition audit), AT-70, AT-71 (risks) and AT-77 (definitions).
- `docs/acceptance/increment-4-catalogue.md` gives I4-15a 59 child cases. The comment of each test names its child cases.

| Child cases | Test |
|---|---|
| AT-54.12, AT-54.13, AT-54.21, AT-54.28 | `test_at54_definitions_of_each_record_type` |
| AT-54.26, AT-54.27 | `test_at54_cf02_project_field_rules` |
| AT-54.29, AT-54.30 | `test_at54_key_never_changes` |
| AT-56.14, AT-56.15 | `test_at56_required_on_organisation_records` |
| AT-56.16 | `test_at56_required_refused_on_tasks_and_project_fields` |
| AT-57.14, AT-57.21, AT-57.23 | `test_at57_retire_and_no_delete` |
| AT-58.21 | `test_at58_project_date_to_number_refused` |
| AT-59.8, AT-59.9, AT-59.10, AT-59.14 | `test_at59_organisation_set_per_record_type` |
| AT-59.11, AT-59.12, AT-59.13 | `test_at59_project_set_spans_record_types` |
| AT-59.15 | `test_at59_restore_at_project_organisation_limit` |
| AT-59.16 | `test_at59_risk_option_limit` |
| AT-60.25, AT-60.26, AT-60.30, AT-60.31 | `test_at70_at60_records_audited` |
| AT-60.27, AT-60.28 | `test_at71_risk_project_field_authority` |
| AT-60.29 | `test_at70_promotion_of_risk_field` |
| AT-70.11 to AT-70.15 | `test_at70_records_organisation_field_denied` |
| AT-70.16 to AT-70.19 | `test_at70_at60_records_audited` |
| AT-70.20, AT-70.21 | `test_at70_promotion_of_risk_field` |
| AT-70.22, AT-70.23 | `test_at70_show_on_cards_refused` |
| AT-70.24 | `test_at70_card_fields_refuse_risk_key` |
| AT-71.11 to AT-71.16 | `test_at71_risk_project_field_authority` |
| AT-71.17 to AT-71.20 | `test_at71_former_owner_denied_on_risk_field` |
| AT-77.1, AT-77.2 | `test_at77_viewer_hidden_definition_reads_as_unknown` |
| AT-77.3, AT-77.4 | `test_at77_viewer_reads_organisation_definitions`, `test_at77_viewer_single_reads_and_lists_without_project` |

- AT-72 (definitions part) for the new record types: `test_hidden_project_risk_definitions` and `test_viewer_hidden_project_is_missing`.

## Acceptance criteria coverage

The tests are in `api/tests/test_field_definitions_records.py`, unless the line names another file.

- AC1: `test_at54_definitions_of_each_record_type`, `test_at54_key_never_changes`, `test_at54_cf02_project_field_rules`, `test_at57_retire_and_no_delete`, `test_hidden_project_risk_definitions`, `test_archived_project_blocks_risk_field`, and `api/tests/test_fields_api.py::test_cf02_no_project_field_on_projects`.
- AC2: `test_at56_required_on_organisation_records`, `test_at56_required_refused_on_tasks_and_project_fields`, `test_at70_show_on_cards_refused`, `test_at70_card_fields_refuse_risk_key`, `test_contributors_only_mark`.
- AC3: `test_at70_records_organisation_field_denied`, `test_at70_at60_records_audited`, `test_at71_risk_project_field_authority`, `test_at71_former_owner_denied_on_risk_field`.
- AC4: `test_at77_viewer_reads_organisation_definitions`, `test_at77_viewer_single_reads_and_lists_without_project`, `test_at77_viewer_hidden_definition_reads_as_unknown`, `test_viewer_hidden_project_is_missing`.

| Viewer read path | Project | Risk/issue | Task (negative only) |
|---|---|---|---|
| List with `project_id` | `test_at77_viewer_reads_organisation_definitions` | `test_at77_viewer_reads_organisation_definitions` | `test_at77_viewer_reads_organisation_definitions` |
| List without `project_id` | `test_at77_viewer_single_reads_and_lists_without_project` | `test_at77_viewer_single_reads_and_lists_without_project` | `test_at77_viewer_single_reads_and_lists_without_project` |
| Single read | Positive: `test_at77_viewer_single_reads_and_lists_without_project`. Negative: `test_at77_viewer_hidden_definition_reads_as_unknown` | The same two tests | `test_fields_api.py::test_ac25_viewer_gets_no_task_fields` |
| Retired list | `test_at77_viewer_single_reads_and_lists_without_project`, `test_at77_viewer_hidden_definition_reads_as_unknown` | `test_at77_viewer_single_reads_and_lists_without_project` | `test_at77_viewer_single_reads_and_lists_without_project` |
| Hidden project | `test_viewer_hidden_project_is_missing` | `test_viewer_hidden_project_is_missing` | `test_viewer_hidden_project_is_missing` |
- AC5: `test_at59_project_set_spans_record_types`, `test_at59_restore_counts_both_record_types`, `test_at59_organisation_set_per_record_type`, `test_at59_restore_at_project_organisation_limit`, `test_at59_risk_option_limit`, `test_at59_project_set_lock_key`, `test_at59_concurrent_creates_across_record_types`.
- AC6: `test_at70_promotion_of_risk_field`, `test_cf14_promotion_at_risk_limit`, `test_at58_project_date_to_number_refused`, `test_cf10_refused_for_new_record_types`.
- AC7: `test_picker_for_project_and_risk_records`, `test_picker_refusals`, `test_picker_refused_on_archived_project`, `api/tests/test_people_api.py::test_query_names_one_record`, `api/tests/test_people_operational_api.py::test_operational_search_record_type`.
- AC8: the existing tests of `test_fields_api.py`, `test_people_api.py`, `test_people_operational_api.py`, `test_field_change_api.py`, `test_lock_order_fields.py`, `test_board_field_reads_api.py` and `test_field_values_api.py`, and the full `make test`.

## Changed tests

- `api/tests/test_fields_api.py::test_cf02_record_type_not_available` becomes `test_cf02_no_project_field_on_projects`. The record types are now open, and only the CF-02 refusal stays.
- `api/tests/test_people_api.py::test_query_names_one_record` adds three wrong combinations. `project_id` alone now names the project record, so that case leaves the list. `test_record_type_not_available` is removed.
- `api/tests/test_people_operational_api.py::test_operational_search_record_type`: `record_type=project` alone is a new project, so an unknown field gets `404`.
- `api/tests/field_support.py::insert_fields` gets an optional `record_type`.

## Adversarial cases

These cases go beyond the spec edge cases:

1. `test_at59_concurrent_creates_across_record_types`: at 29 project custom fields, a task field create holds inside the lock of the project set. A risk/issue field create waits for the same lock key, blocked by exactly the first. After the release, it gets `409`.
2. `test_picker_refusals`: a project field with a risk/issue record, a field of another project, a withdrawn risk/issue and a hidden project each get `404`. The hidden and the unknown risk/issue give the same body.
3. `test_at77_viewer_hidden_definition_reads_as_unknown`: a viewer read of a "Contributors only" field, a project custom field and a retired field gives the bytes of an unknown ID.
4. `test_cf10_refused_for_new_record_types`: a Contributor gets `403` before the record type refusal, and no `field_change` row exists.
5. `test_at59_restore_counts_both_record_types`: 30 task fields block the restore of a risk/issue field of the same project.

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src uv run --no-sync pytest api/tests/test_field_definitions_records.py -q
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```
