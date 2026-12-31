## Summary

- Spec: `docs/specs/163-field-definitions.md`
- Test plan: `docs/test-plans/163-field-definitions.md`
- PR draft path: `.ai/pr-description/163-field-definitions.md`
- Build packet I4-15a of `docs/specs/147-increment-4-design.md`, section f, approved by DEC-62.18. I4-15b (values) and I4-16b (screens) follow in later PRs.
- Requirements covered:
  - CF-01, CF-02, CF-04, CF-05, CF-06, CF-09, CF-11, CF-12 and CF-14
  - AC-23 rules 1 to 9, AC-24 rules 1 to 6 and 10, AC-25 rules 2 to 7 and 20, AC-26 rule 8
  - DEC-52.11, DEC-62.9, DEC-62.17 and DEC-62.18.
- Behaviour change:
  - Administrators manage organisation fields on projects and on risks/issues. The owner and administrators manage project custom fields on risks/issues.
  - "Required when created" is available on organisation fields of projects and risks/issues. "Show on cards" is refused on every project and risk/issue field.
  - A Portfolio viewer reads the active organisation fields of projects and risks/issues that are not "Contributors only". No task field and no project custom field.
  - One project has 30 active project custom fields, for tasks and risks/issues together. Each record type has 50 organisation fields.
  - The person picker serves the project, a new project, a risk/issue and a new risk/issue.
  - An allowed CF-10 change of a project or risk/issue field gets `422 record_type_not_available` until I4-15b.

## Changes

- API:
  - `api/src/pm/modules/fields/reading.py`: `require_task()` removed. `readable_row()` reads every record type. `_listed()` checks each row with `field.read`. `in_limit_set()` for CF-11. `promotion_preview()` counts the organisation set of the field's own record type. `active_project_keys()` stays task-only.
  - `api/src/pm/modules/fields/service.py`: `_check_flags()` with `record_type`. `set_lock_key()` gives one key for the project set. `locked_field()` reads every record type. `_organisation_set()` uses the field's record type. `create_field()` stores `required_on_create`.
  - `api/src/pm/modules/fields/schemas.py`: `FieldCreate` refuses a project custom field on the project record (CF-02).
  - `api/src/pm/modules/fields/changes.py`: the CF-10 refusal of project and risk/issue fields.
  - `api/src/pm/modules/fields/people.py` and `router.py`: the project and risk/issue records of the picker, and the query parameter `risk_issue_id`.
  - `api/src/pm/policy/actions.py`: `FieldRecord` and `PickerRecord` hold the record type. `_field_read()` has the viewer rule. `_people_read()` has the project and risk/issue rule.
  - `api/src/pm/common/problems.py`: the OpenAPI examples of the field and people answers.
- Tests: `api/tests/test_field_definitions_records.py` (new). `test_fields_api.py`, `test_people_api.py` and `test_people_operational_api.py` change their task-only gate cases. `field_support.py::insert_fields` gets an optional `record_type`.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/163-field-definitions.md` and `log/163-field-definitions.md`.
- No migration, no web change, no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: Administrators manage organisation fields on projects and on risks/issues. The owner and administrators manage project custom fields on risks/issues. Keys are generated and never change. A project custom field on the project record gets `422`. A delete gets `405`. A non-reader of the project gets `404`.
- [x] AC2: "Required when created" is accepted on organisation fields of projects and risks/issues, and refused on tasks and project custom fields. "Show on cards" is refused on every project and risk/issue field, with `422 field_settings_not_valid`. The card fields refuse a risk/issue key. A "Contributors only" change bumps the disclosure revision.
- [x] AC3: A Contributor, an owner and a viewer are denied every change of an organisation field of the new record types. A non-owner Contributor and a former owner are denied every change of a project custom field on risks/issues. Each change writes an audit entry with the record type.
- [x] AC4: A viewer lists and reads the active organisation fields of projects and risks/issues that are not "Contributors only". No task field, no project custom field and no retired field. A hidden definition gets the answer of an unknown ID.
- [x] AC5: 50 active organisation fields for each record type. 30 active project custom fields for each project, tasks and risks/issues together. Retired fields do not count. Create, restore and promotion at the limit get `409`. Of two concurrent creates at 29, exactly one succeeds.
- [x] AC6: A promotion of a project custom field on risks/issues gives an organisation risk/issue field with the same key. The preview counts the field's own record type. A disallowed CF-10 change gets `field_type_change_not_allowed`. An allowed one gets `record_type_not_available`.
- [x] AC7: The picker serves the project, a new project, a published risk/issue and a new risk/issue with the authority of AC-10 and AC-11. A field of another record type or project, a withdrawn risk/issue, an archived project and a hidden project get `404`.
- [x] AC8: Task behaviour stays as on main. The existing field tests pass.

## Items for the approver

- Viewer definition reads (DEC-62.17, AC-23 rule 9):
  - A viewer reads active organisation fields of projects and risks/issues that are not "Contributors only".
  - A viewer reads no project custom field definition, also on risks/issues. The embedded label of a risk/issue value comes with I4-15b.
  - A viewer can list organisation project fields without naming a project. AC-23 rule 9 forbids only task and "Contributors only" definitions.
  - A hidden definition gives the exact bytes of an unknown ID (AT-77).
- The shared limit of 30 (DEC-62.9):
  - The project set is (`project`, `project_id`) for the count and the advisory lock. A task field and a risk/issue field of one project share the lock and the limit.
  - 30 active task fields block the restore of a risk/issue field of the same project.
  - The display order stays one order for each record type.
- P details that the spec sets, with reasons in "Changes to P statements of spec 147":
  - `require_task()` is removed, not opened, because no record type of CF-02 remains to refuse.
  - An allowed CF-10 change of a project or risk/issue field gets `422 record_type_not_available` until I4-15b.
  - The picker query forms:
    - `project_id` alone for the project, and `record_type=project` for a new project
    - `risk_issue_id` for a risk/issue, and `record_type=risk_issue` with `project_id` for a new one.
  - The picker gives `404` for a withdrawn risk/issue to every role, administrators included, because a withdrawn risk/issue takes no managed edit.

## Not in this PR (Follow-ups)

- I4-15b: values on projects and risks/issues, migration `0023`, CF-05 at create and next edit, and value history. Also the embedded value labels of DEC-62.17 and CF-10 for these records. I4-15b removes the CF-10 refusal.
- I4-15b: when the CF-10 refusal is lifted, decide whether a viewer sees the `change` object of `FieldView`. Viewers receive it now, and no change row exists for these record types.
- I4-16a: the field ID in `field.contributors_only_changed` for these record types, and the record type in `_Field` of `api/src/pm/live/field_affected.py`. Until then, two cases give an extra `view.refetch` that discloses nothing:
  - A retirement or restoration of an organisation project field reaches board viewers.
  - A retirement or restoration of a project custom field on risks/issues reaches the task pages of that project.
- I4-16b: the screens.
- ARCHITECTURE.md 5.2: the packet 084 sentence on `record_type_not_available` and the `require_task()` reference in "Increment 4 additions".
- ARCHITECTURE.md 5.2 and 10.2: the new query forms of `GET /api/v1/people`. Section 4.5: the viewer rule of `field.read` and the records of `field.people.read`.

## Checks

The checks ran on commit `10f0c8a`. The final amend changes only this draft, and `validate_pr.py` ran again on the final commit.

- `UV_NO_SYNC=1 make lint`: passed.
- `UV_NO_SYNC=1 make test`: pytest 6106 passed and 1 failed.
  - The failure: `test_i3_gap_field_values.py::test_at60_4_long_text_edit_holds_no_old_text`. Its secret text holds `4711`, and the project display ID in the answer was `P-4711`.
  - The display number comes from a shared sequence, so it depends on the test order. The answer held no old text.
  - The test alone: 1 passed. This packet does not change that test or its route.
  - pytest stopped `make test`, so the web steps ran alone: Vitest 1737 tests in 87 files passed. The web build and the no-eval check passed.
- `UV_NO_SYNC=1 make security`: passed. pip-audit and both npm audits found no vulnerabilities.
- `UV_NO_SYNC=1 make changelog-check`: passed, 15 fragments.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 152 passed. The cleanup left nothing.
- `.github/scripts/validate_pr.py` with a fake event, base `origin/main` and head on the final commit: passed.

## Review round 2

- The concurrency test holds the first create inside the lock of the project set and waits for the second create in `pg_locks`. No fixed sleep.
- `test_at59_project_set_lock_key` checks the lock key directly.
- New viewer positive cases: single reads and lists without a project, for projects and risks/issues.
- The picker answer for a withdrawn risk/issue and the task page case of I4-16a are now named in this draft.

## Review round 3

- `test_picker_refused_on_archived_project`: the archive check of the picker gives `404` for the project, a risk/issue and a new risk/issue, for the owner and an administrator.
- The denial tests assert the exact status of each actor and request. The suspended former owner uses sessions made before the suspension.
- `RECORD_TYPE_NOT_AVAILABLE` has one copy, in `field_support.py`.
- The I4-15b follow-up names the viewer decision on the `change` object.

## Security review

- Authorisation: the definition writes keep their policy actions and the AC-28 write transaction. The viewer read rule allows only active organisation fields of projects and risks/issues that are not "Contributors only".
- Non-disclosure: a hidden project, a hidden definition and an unknown ID give the same `404`. A risk/issue key never joins the card fields. Every picker denial is a `404`.
- Concurrency: one advisory lock for the project set of tasks and risks/issues.
- No secret, no new dependency, no migration, no file system or network change.
