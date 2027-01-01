# Open the field definitions to projects and risks/issues

**Spec file:** `docs/specs/163-field-definitions.md`  
**Spec slug:** field-definitions  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-31

## Problem statement

- Increment 4 adds organisation fields on projects, organisation fields on risks/issues and project custom fields on risks/issues (06 section 2.1, Increment 4 row).
- On main, every field definition gate accepts tasks only. A request for another record type gets `422 record_type_not_available`.
- This packet is build packet I4-15a of `docs/specs/147-increment-4-design.md`, section f. DEC-62.18 approves that design and build plan.
- Goal: administrators and project owners manage the definitions of the two new record types. Readers see the definitions that AC-23 and AC-24 allow.
- Expected outcome: the definition routes, the flags, the limits, the audit and the person picker serve all three record types. Values on projects and risks/issues come in I4-15b.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-01, CF-02 | C | 01-work-management | Organisation fields on projects and risks/issues. Project custom fields on risks/issues. No project custom field on the project record |
| CF-04 | C | 01-work-management | The system generates the key of each new definition. The key never changes |
| CF-05 | C | 01-work-management | "Required when created" on organisation fields of projects and risks/issues. Still refused on tasks and on project custom fields (DEC-52.11) |
| CF-06 | C | 01-work-management | "Show on cards" only on organisation task fields. The project card fields hold task fields only |
| CF-09 | C | 01-work-management | Retire and restore. No delete |
| CF-11 | C | 01-work-management | 50 active organisation fields for each record type. 30 active project custom fields for each project |
| CF-12 | C | 01-work-management | Every definition change writes an administrator audit entry with the record type |
| CF-14 | C | 01-work-management | A promotion counts the organisation set of the field's own record type |
| DEC-62.9 | C | 07-decision-register | The 30 project custom fields count tasks and risks/issues together |
| DEC-62.17 | C | 07-decision-register | Viewers read no project custom field definition |
| DEC-62.18 | C | 07-decision-register | Builds I4-15a as spec 147 designs it, with the P changes of "Changes to P statements of spec 147" |
| DEC-52.11 | C | 07-decision-register | No custom field on tasks is required at creation |
| AC-23 rules 1 to 9 | C | 03-access-control | Only administrators manage organisation fields. Any signed-in user reads the organisation definitions whose values the user can read, except "Contributors only" ones |
| AC-24 rules 1 to 6 and 10 | C | 03-access-control | The owner and administrators manage project custom fields. Other Contributors with project access read them. A non-reader of the project gets `404` |
| AC-25 rules 2 to 7 and 20 | C | 03-access-control | Viewer reads of organisation fields, the "Contributors only" mark and its disclosure revision bump |
| AC-26 rule 8 | C | 03-access-control | The person picker of a project or risk/issue field needs the edit or create authority of that record (AC-10, AC-11) |

## Scope

In scope:

- The task-only gates of spec 147, section f, in `api/src/pm/modules/fields/reading.py`, `service.py`, `people.py` and `router.py`.
- `FieldRecord`, `PickerRecord`, `_field_read()` and `_people_read()` in `api/src/pm/policy/actions.py`.
- `_check_flags()` with the `record_type` argument.
- The limit sets of CF-11 and DEC-62.9.
- The definition audit of the new record types.
- pytest tests for each gate.

Out of scope / non-goals:

- Values on projects and risks/issues, the `custom_values` columns and migration `0023` (I4-15b).
- CF-05 enforcement at create and edit, value history and CF-10 for the new records (I4-15b).
- The "Contributors only" purge events (I4-16a).
- Every screen (I4-16b).
- Any migration and any new dependency.
- Any change to the requirement documents, the register, ARCHITECTURE.md, the ADRs or spec 147. "Follow-ups" lists the needed changes.

## Assumptions

- The `field_definition` table of migration `0012` already allows the three record types. `ck_field_definition_project` already refuses a project custom field on the project record.
- The packet 159 table `risk_issue` exists on main.
- A Portfolio viewer can read organisation definitions of projects and risks/issues without a project. AC-23 rule 9 allows the read. It forbids only task and "Contributors only" definitions.

## Proposed behavior / API

### Public interface

- `GET /api/v1/fields?record_type=&project_id=&state=`: `record_type` is `task`, `project` or `risk_issue`.
- `POST /api/v1/fields`: creates a definition of each record type. `record_type: project` with a `project_id` gets the FastAPI `422` body (CF-02).
- `GET`, `PATCH /api/v1/fields/{field_id}`, `.../retire`, `.../restore`, `.../promotion` and `.../promote`: serve the three record types.
- `GET /api/v1/people`: new record forms of AC-26 rule 8. The table below lists them.

| Query | Record | Authority |
|---|---|---|
| `task_id` | An existing task | AC-08, AC-17, as on main |
| `record_type=task` and `project_id` | A new task in the project | AC-06, as on main |
| `record_type=task` | A new operational task | AC-07, AC-17, as on main |
| `project_id` | The project | AC-10 and AC-25 rule 12: the owner or an administrator, not archived |
| `record_type=project` | A new project | The create authority: a Contributor or an administrator |
| `risk_issue_id` | A published risk/issue | AC-11 and AC-25 rule 13 in its project, not archived |
| `record_type=risk_issue` and `project_id` | A new risk/issue in the project | AC-11 in the project, not archived |

- Each other combination gets the FastAPI `422` body. The record type of the field must be the record type of the request. A field of another record type gets `404`.

### Gates

- `require_task()`: removed. The enum `RecordType` holds the three record types of CF-02, so the gate has no record type left to refuse.
- `readable_row()` and `locked_field()`: read a definition of any record type. The policy record holds the record type and the "Contributors only" mark.
- `_listed()`: lists the organisation set and the project set of the requested record type. Each row passes `field.read`. `card_field_keys` is `null` for projects and risks/issues, and for a viewer.
- `active_project_keys()`: stays task-only (CF-06).
- `_organisation_set()` and `promotion_preview()`: the organisation set of the field's own record type.
- `_check_flags(tier, record_type, required_on_create, show_on_cards)`:
  - `required_on_create` only on an organisation field of `project` or `risk_issue`.
  - `show_on_cards` only on an organisation field of `task`.
  - Each refusal is `422 field_settings_not_valid`. `contributors_only` is accepted on every field, as on main.

### Read-side role gates (AC-23 rule 9, DEC-62.17)

- A Contributor or an administrator reads every definition of a readable project, as on main. A retired definition stays for its defining authority only.
- A Portfolio viewer reads an active organisation field on projects or risks/issues that is not "Contributors only".
- A Portfolio viewer reads no task field (AC-25 rule 4) and no project custom field (AC-24 rule 4, DEC-62.17).
- A hidden definition reads as a missing one: `404` with the body of an unknown ID (AT-77).

### Limit sets (CF-11, DEC-62.9)

- Organisation set: (`organisation`, record type). At most 50 active fields in each set.
- Project set: (`project`, `project_id`), for tasks and risks/issues together. At most 30 active fields.
- `set_lock_key()` gives one advisory lock key for each set. Two concurrent creates of a task field and a risk/issue field of one project take the same lock.
- The display order stays one order for each tier, record type and project.

### CF-10 requests

- A conversion or an option removal of a field on projects or risks/issues runs the authority and request checks first.
- A change that CF-10 does not allow gets `422 field_type_change_not_allowed` (AT-58.21).
- An allowed change gets `422 record_type_not_available`. The values and the job of these records come in I4-15b.

### Audit

- The existing `field.*` audit entries hold `record_type` in their details. Each create, change, retirement, restoration and promotion of the new record types writes one entry (CF-12, AT-60).

### Changes to P statements of spec 147

- `require_task()` is removed, not opened. Its only job was the refusal, and no record type of CF-02 remains to refuse.
- New: an allowed CF-10 request on a project or risk/issue field gets `422 record_type_not_available` until I4-15b. Spec 147 assigns CF-10 for these records to I4-15b. A job on records without values changes only the definition, so this packet refuses it.
- New: the query forms of `GET /api/v1/people` in the table above. Spec 147 names the authority, not the parameters.
- New: a withdrawn risk/issue gets `404` in the picker for every role. A withdrawn risk/issue takes no managed edit (packet 159), so no role has edit authority.
- New: a project custom field on the project record gets the FastAPI `422` validation body. On main, `require_task()` refused it with `422 record_type_not_available`.

## Acceptance criteria

- AC1: Administrators create, read, list, change, retire and restore organisation fields on projects and on risks/issues. The owner and administrators do the same for project custom fields on risks/issues. Each new key has the generated form and never changes. A project custom field on the project record gets `422`. A delete request gets `405`. A non-reader of the project gets `404` with the body of an unknown ID.
- AC2: "Required when created" is accepted on organisation fields of projects and risks/issues, and refused on tasks and project custom fields. "Show on cards" is refused on every project and risk/issue field. Both refusals are `422 field_settings_not_valid`. `PUT /projects/{id}/card-fields` refuses a risk/issue key. A "Contributors only" change bumps the disclosure revision.
- AC3: A Contributor, a project owner and a Portfolio viewer are denied every change of an organisation field of the new record types. A non-owner Contributor and a former owner are denied every change of a project custom field on risks/issues. Every administrator, owner or promotion change writes an audit entry with the record type.
- AC4: A Portfolio viewer lists and reads the active organisation fields of projects and risks/issues that are not "Contributors only". The viewer gets no task field, no project custom field and no retired field. A hidden definition gets the answer of an unknown ID.
- AC5: Each record type has its own organisation set of 50 active fields. One project has one set of 30 active project custom fields, for tasks and risks/issues together. Retired fields do not count. A create, a restore or a promotion at the limit gets `409 field_limit_reached`. Of two concurrent creates at 29, exactly one succeeds.
- AC6: A promotion of a project custom field on risks/issues gives an organisation risk/issue field with the same key. The preview counts the organisation set of the field's own record type. A CF-10 change that CF-10 does not allow gets `422 field_type_change_not_allowed`. An allowed CF-10 change of a project or risk/issue field gets `422 record_type_not_available`.
- AC7: The person picker serves the project, a new project, a published risk/issue and a new risk/issue, with the authority of the table above. A field of another record type, a field of another project, a withdrawn risk/issue, an archived project and a hidden project each get `404`.
- AC8: Task behaviour stays as on main. This covers the task lists, the card field keys, the flags of task fields, the task limits and the task picker. The existing field tests pass.

## Security considerations

- Auth/authz impact:
  - The definition writes keep their policy actions and the AC-28 write transaction. The record types change no authority rule.
  - The viewer read rule is new. A viewer reads only active organisation fields of projects and risks/issues that are not "Contributors only".
  - The picker checks the edit or create authority of the named record. Every denial is a `404`.
- Data exposure or privacy impact:
  - A viewer gets no task field definition, no project custom field definition and no "Contributors only" definition (AC-23 rule 9, AC-25 rule 4, DEC-62.17).
  - A hidden definition and a hidden project give the same `404` body as an unknown ID (AC-24 rule 6, AT-77).
  - A risk/issue key never joins the project card fields (CF-06).
- Disclosure revision: four changes of the new record types bump the revision, as on main (AC-25 rule 20). These are a "Contributors only" change, a retirement, a restoration and a promotion. The bump payload is unchanged. I4-16a adds the field ID for these record types.
- Concurrency: the project set has one advisory lock key for tasks and risks/issues, so concurrent creates cannot pass the limit of 30.
- Input handling or injection risk: no new free text. The new query parameter `risk_issue_id` is a UUID. SQLAlchemy binds every value.
- Secrets or credential handling: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No migration.

## Edge cases

- A viewer lists `record_type=project` without a project. The viewer gets the readable organisation project fields.
- A viewer lists the risk/issue fields of a hidden project. The viewer gets `404`, not an empty list.
- A Contributor restores a retired project custom field that the Contributor does not manage. The retired definition reads as missing, so the answer is `404`.
- A project has 30 active task fields. The owner restores a retired risk/issue field of the project. The answer is `409 field_limit_reached`.
- A full organisation task set does not block an organisation project field.

## Test guidance

The tests are in `api/tests/test_field_definitions_records.py`, unless the line names another file.

- AC1 -> `test_at54_definitions_of_each_record_type`, `test_at54_key_never_changes`, `test_at54_cf02_project_field_rules`, `test_at57_retire_and_no_delete`, `test_hidden_project_risk_definitions`, `test_archived_project_blocks_risk_field`, `test_fields_api.py::test_cf02_no_project_field_on_projects`
- AC2 -> `test_at56_required_on_organisation_records`, `test_at56_required_refused_on_tasks_and_project_fields`, `test_at70_show_on_cards_refused`, `test_at70_card_fields_refuse_risk_key`, `test_contributors_only_mark`
- AC3 -> `test_at70_records_organisation_field_denied`, `test_at70_at60_records_audited`, `test_at71_risk_project_field_authority`, `test_at71_former_owner_denied_on_risk_field`
- AC4 -> `test_at77_viewer_reads_organisation_definitions`, `test_at77_viewer_single_reads_and_lists_without_project`, `test_at77_viewer_hidden_definition_reads_as_unknown`, `test_viewer_hidden_project_is_missing`
- AC5 -> `test_at59_project_set_spans_record_types`, `test_at59_restore_counts_both_record_types`, `test_at59_organisation_set_per_record_type`, `test_at59_restore_at_project_organisation_limit`, `test_at59_risk_option_limit`, `test_at59_project_set_lock_key`, `test_at59_concurrent_creates_across_record_types`
- AC6 -> `test_at70_promotion_of_risk_field`, `test_cf14_promotion_at_risk_limit`, `test_at58_project_date_to_number_refused`, `test_cf10_refused_for_new_record_types`
- AC7 -> `test_picker_for_project_and_risk_records`, `test_picker_refusals`, `test_picker_refused_on_archived_project`, `test_people_api.py::test_query_names_one_record`, `test_people_operational_api.py::test_operational_search_record_type`
- AC8 -> the existing field, board field, people and lock order tests, and the full `make test`

## Follow-ups

- ARCHITECTURE.md 5.2: the sentence "Another record type gets `422 record_type_not_available`" of packet 084 no longer applies. The "Increment 4 additions" name `require_task()`, which this packet removes.
- ARCHITECTURE.md 5.2 and 10.2: the new query forms of `GET /api/v1/people`.
- ARCHITECTURE.md 4.5: the viewer read rule of `field.read` and the project and risk/issue records of `field.people.read`.
- I4-15b: remove the CF-10 refusal of project and risk/issue fields when the values and the job support these records.
- I4-15b: when the CF-10 refusal is lifted, decide whether a viewer sees the `change` object of `FieldView`. Viewers receive it now, and no change row exists for these record types.
- I4-16a: `_Field` in `api/src/pm/live/field_affected.py` has no record type yet. Until then, two cases give an extra `view.refetch` that discloses nothing:
  - A retirement or restoration of an organisation project field reaches board viewers.
  - A retirement or restoration of a project custom field on risks/issues reaches the task pages of that project.

## Decision log

- 2026-12-31: `require_task()` is removed. The record type enum holds the three types of CF-02, so the gate refused nothing.
- 2026-12-31: An allowed CF-10 change of a project or risk/issue field gets `422 record_type_not_available` until I4-15b. The check runs after the request check, so AT-58.21 gets `field_type_change_not_allowed`.
- 2026-12-31: The project set lock key holds the tier and the project only. Tasks and risks/issues of one project share it (DEC-62.9).
- 2026-12-31: The picker names the project record with `project_id` alone. On main, that form was a `422`, so no old client sends it.
- 2026-12-31: `create_field()` now stores `required_on_create`. Before, it dropped the flag, because tasks refused it anyway.
