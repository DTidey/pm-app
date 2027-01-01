# Add custom values on projects and risks/issues

**Spec file:** `docs/specs/168-custom-values.md`  
**Spec slug:** custom-values  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2027-01-01

## Problem statement

- Increment 4 adds organisation fields on projects, organisation fields on risks/issues and project custom fields on risks/issues (CF-01, CF-02). Packet 163 (I4-15a) builds their definitions. No record stores a value yet.
- CF-05 "required when created" applies to projects and risks/issues. Main stores the flag but checks no value.
- A Portfolio viewer must never receive a "Contributors only" value (AC-25 rules 5 to 7 and 10).
- The CF-10 job changes task values only. Packet 163 refuses every CF-10 request on the new record types with `record_type_not_available`.
- This packet is build packet I4-15b of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-01, CF-02 | C | 01-work-management | Values of organisation project fields on projects. Values of organisation risk/issue fields and of the project's own custom fields on risks/issues. No project custom field on the project record |
| CF-03, CF-08, CF-11, CF-16 | C | 01-work-management | The value checks and limits of the nine types, shared with tasks |
| CF-05 | C | 01-work-management | A required field needs a value at create and at the next ordinary edit. It never blocks archive, restore, access, ownership or PUB-01 routes |
| CF-09 | C | 01-work-management | A retired key is refused. Stored values stay and leave the reads |
| CF-10 | C | 01-work-management | The job maps project and risk/issue values, with one history entry for each changed record |
| CF-12 | C | 01-work-management | One history entry for each changed value. Long text has no old or new text |
| LIF-02, LIF-03 | C | 01-work-management | No value edit on an archived project. The CF-10 job checks the project state of a project custom field |
| PUB-01 | C | 01-work-management | A risk/issue correction and withdrawal need no custom value |
| AC-10, AC-11 | C | 03-access-control | The owner with the Contributor role and administrators set values |
| AC-23, AC-24 | C | 03-access-control | A project custom field on risks/issues applies to the risks/issues of its project only |
| AC-25 rules 5 to 7, 10, 16 to 18, 20 | C | 03-access-control | Viewer removal of "Contributors only" values, the unknown-key answer, the key and value checks and the atomic update |
| AC-26 rule 8 | C | 03-access-control | The web person picker names the project or the risk/issue record |
| DEC-52.11 | C | 07-decision-register | "Required when created" stays refused on tasks and project custom fields |
| DEC-62.9, DEC-62.14, DEC-62.17 | C | 07-decision-register | Decisions 9, 14 and 17 of spec 147 |
| DEC-62.18 | C | 07-decision-register | Builds I4-15b as spec 147 designs it |
| AT-54 (values), AT-55, AT-56 (required), AT-57 (values), AT-58, AT-60 (values), AT-74, AT-76 (API part), AT-77 (values) | C | 06-delivery-and-acceptance | The I4-15b child cases of the Increment 4 catalogue |

## Scope

In scope:

- Migration `0023`: `project.custom_values` and `risk_issue.custom_values`, the GIN indexes and the two new history actions.
- `custom_values` on `ProjectCreate`, the project `PATCH`, the risk/issue create and the risk/issue managed edit.
- One record adapter for each record type in `api/src/pm/modules/fields/record_values.py`, over the shared registry and value checks.
- CF-05 at create and at the next ordinary edit.
- `readable_fields()` in `fields/reading.py` and the value response on every project and risk/issue read.
- The value history entries and their web contracts.
- The CF-10 job on project and risk/issue fields.
- The project page and the risk/issue detail show and edit values through `FieldEditor.tsx`.

Out of scope:

- The "Contributors only" purge and the live refetch of I4-16a.
- The admin field screens, the `ProjectFields.tsx` risk/issue list, the project create form fields and the risk/issue create form fields (I4-16b).
- The LIF-03 suite (I4-12c), reports (Increment 5) and the I4-17 measurement.

## Assumptions

- Packet 163 already built the person picker of project and risk/issue person fields (AC-26 rule 8) and the project limit set of Decision 9. This packet adds no server change for them. The log records the check.
- No Increment 4 route filters or sorts projects or risks/issues by a custom field (spec 147 section f).

## Proposed behavior / API

### Public interface

- `POST /api/v1/projects`: the body takes `custom_values`, an object of field keys and values.
- `PATCH /api/v1/projects/{project_id}`: the body takes `custom_values`. Only the named keys change. Null clears one key.
- `POST /api/v1/projects/{project_id}/risks-issues`: the body takes `custom_values`.
- `PATCH /api/v1/risks-issues/{risk_issue_id}`: `custom_values` is a managed edit (Decision 2). A body with text fields and values gets `422 correction_with_managed_edit`.
- Every project read (`GET /api/v1/projects`, `GET /api/v1/projects/{project_id}`, the write answers) and every risk/issue read hold `custom_values`, a list of readable fields with their values.
- `POST /api/v1/fields/{field_id}/convert` and `.../options/{option_id}/remove` accept project and risk/issue fields. No route answers `record_type_not_available` any more.
- `GET /api/v1/projects/{project_id}/history` and `GET /api/v1/risks-issues/{risk_issue_id}/history` show the new `*.custom_values_changed` entries.

### Inputs / outputs

- A value entry (`RecordFieldValue`): `field_id`, `key`, `tier`, `label`, `help_text`, `type`, `settings`, `display_order`, `required_on_create`, `value`, `people` and `change_state`.
  - A Portfolio viewer gets `help_text: null`. The settings hold the option labels (Decision 17 A).
- A history entry: `change` with `field_id`, `key`, the current `label` and `type`, `edited`, `before`, `after` and `labels`.
  - `labels` holds the current label of each option ID and the name of each person ID in the values.
- Errors: `422 field_key_not_available` with the key for an unknown, retired or foreign key. `422 field_value_not_valid` with the key and label for a refused value and for a missing required value.

### Rules

- New (P statement of spec 147 section a changed): the project `PATCH` takes `custom_values`. The docstring of packet 150 said that custom values have their own route. Spec 147 line 210 names the `PATCH` as the route, so this packet follows spec 147.
- CF-05 applies to every project `PATCH` and every risk/issue managed edit, also when the body names no value. It applies to nothing else.
- The required check reads the flags without a lock. The named definitions are locked `FOR SHARE` after the project row (DEC-29.4).
- A value change writes one history entry for each changed field (CF-12). The project `PATCH` also writes `project.edited` when standard fields change.
- The outbox event `project.changed` names the changed field keys. The hub of packet 153 skips a viewer for a change of "Contributors only" fields alone (AC-27 rule 9).

### Web

- `RecordFields.tsx` lists the fields of a record and opens one `FieldEditor.tsx` at a time. A refusal shows next to the editor and keeps the draft.
- `ProjectFieldValues.tsx` shows it on the project page. The owner and administrators edit on a project that is not archived.
- `RiskIssueFieldValues.tsx` shows it in the risk/issue detail, with the same writers.
- `historyContract.ts` and `valueHistory.ts` render the new history entries. A malformed entry shows the fallback text of its list.

## Acceptance criteria

- AC1: Migration `0023` adds both columns with their GIN indexes and the two actions. The downgrade keeps history rows (NOT VALID). The runtime privileges stay exact. One Alembic head.
- AC2: A project and a risk/issue take the values of their own fields only, with the limits of the nine types. An unknown, retired or foreign key is refused. One refused value changes nothing.
- AC3: CF-05 refuses a create and the next ordinary edit without a required value, with the key. Archive, restore, RAG, visibility, grants, ownership, progress update and risk/issue corrections and withdrawals succeed.
- AC4: Only the owner with the Contributor role and administrators set values, on a project that is not archived. A non-owner Contributor, the responsible person and a Portfolio viewer get `403`.
- AC5: A Portfolio viewer reads no "Contributors only" field in any project or risk/issue read, and no task field. The risk/issue answer embeds the label, type and option labels. A request that names a hidden key gets the answer of an unknown key.
- AC6: Each changed value writes one history entry with the key, before, after, actor and time. Long text has no text. The web contracts render valid entries and fall back on malformed ones.
- AC7: A value change writes one `project.changed` row that names the keys and no value. A viewer gets no event for a "Contributors only" change alone.
- AC8: The project page and the risk/issue detail show the values and let the owner edit them through `FieldEditor.tsx`. A Playwright test runs both with axe scans.
- AC9: The CF-10 job maps project and risk/issue values, with one revision step, one history entry and one `project.changed` row for each project. A project custom field of an archived project is not changed.

## Security considerations

- Auth/authz impact:
  - The value writes reuse `project.update` (AC-10) and `risk_issue.write` (AC-11). Both refuse an archived project (LIF-02, LIF-03).
  - The authority check runs before any key check, so a viewer learns nothing about keys (AT-77).
- Input handling or injection risk:
  - The shared normalisers check every value. The SQL changes only the named keys (`custom_values || :set - :cleared`).
  - Text is stored as plain text, and the web renders it as text.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - `readable_fields()` removes "Contributors only" fields for a Portfolio viewer. The field is absent, never empty.
  - History entries are for the owner and administrators only. Long text history holds no text.
  - The outbox rows hold field keys, never values.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check the viewer removal in the project list, project detail, risk/issue detail and register.

## Edge cases

- A required organisation project field is added after projects exist. A project `PATCH` without the value is refused, but an archive and a RAG change succeed (CF-05, Decision 14).
- A CF-10 job maps a required field to empty. The project stays readable, and the next `PATCH` needs the value (CF-10).
- A project edit and a CF-10 job on an organisation project field can deadlock. PostgreSQL aborts one, and `run_protected_write()` retries it.
- A retired field keeps its stored value. A restore shows the value again.
- Known limit for I4-16b: the web saves one key for each save, and CF-05 checks every required field after the write.
  - So a record that misses two or more required values cannot be repaired from the web.
  - The API accepts one `PATCH` with all the values.

## Test guidance

- AC1 -> `test_record_values_migration.py`
- AC2 -> `test_record_values_api.py` (AT-54, AT-55, AT-57 tests), `test_record_values_catalogue.py` (AT-54 and AT-55 matrix)
- AC3 -> `test_record_values_api.py` (AT-56 tests), `test_record_values_catalogue.py` (AT-56 tests)
- AC4 -> `test_at74_value_edit_authority`, `test_lif03_archived_project_refuses_values`, `test_at74_responsible_person_project_value`, `test_at38_viewer_cannot_set_values`
- AC5 -> `test_at76_viewer_reads_no_contributors_only_values`, `test_decision17_viewer_gets_embedded_labels`, `test_at77_viewer_naming_hidden_key`, `test_at76_no_task_field`
- AC6 -> `test_at60_project_value_history`, `test_at60_risk_value_history`, `historyContract.test.tsx`, `valueHistory.test.tsx`
- AC7 -> `test_at85_outbox_names_keys_only`, `test_at85_viewer_events`
- AC8 -> `RecordFields.test.tsx`, `RiskIssueFieldSwitch.test.tsx`, `e2e/tests/record-values.spec.ts`
- AC9 -> `test_record_values_job.py`

## Decision log

- 2027-01-01: The project `PATCH` takes `custom_values`, as spec 147 section a names it. The packet 150 docstring changes.
- 2027-01-01: One history entry for each changed field, on projects and on risks/issues. The task history keeps one entry for each key scope.
- 2027-01-01: The CF-10 gate of packet 163 (`record_type_not_available`) is removed, because I4-15b builds CF-10 for these records.
- 2027-01-01: The risk/issue create form and the project create form get no field controls in this packet. I4-16b owns them.
