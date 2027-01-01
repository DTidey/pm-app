# Packet 168: custom values on projects and risks/issues

## 2027-01-01: what packet 163 already built

- The person picker of project and risk/issue person fields (AC-26 rule 8) is on main. `PickerRecord` has `record_type`, and `_record_people_read()` checks AC-10 and AC-11. This packet adds no server change for it.
- The limit set of Decision 9 is on main. `in_limit_set()` counts the project custom fields of one project on tasks and risks/issues together.
- The web person picker knew tasks only. `peopleApi.ts` gains the project record and the risk/issue record.
- Packet 163 refused every CF-10 request on these record types with `record_type_not_available`, "until values exist". This packet removes the gate.
- The problem body stays in `common/problems.py`. ARCHITECTURE.md names the type, and `tests/test_architecture_names.py` checks that every named type exists in the code. The brief does not allow an ARCHITECTURE.md edit, so the PR draft lists it as a follow-up.

## 2027-01-01: the project PATCH takes the values

- The packet 150 docstring said that custom values have their own route (DEC-62.4). DEC-62.4 is about the visibility change only.
- Spec 147 section a names `custom_values` in the project `PATCH` from I4-15b. The packet follows spec 147 and changes the docstring.

## 2027-01-01: one record adapter over the task value code

- `plan_values()` and `values_expression()` of `task_values.py` gain a record type and a column argument. The defaults keep the task behaviour.
- `record_values.py` holds the adapters, CF-05, the history entries and the value response. `record_apply.py` holds the CF-10 part.
- The task history keeps one entry for each key scope. The new histories have one entry for each changed field, as the brief and CF-12 ask. So the history view and the CF-10 job write the same shape.

## 2027-01-01: CF-05 reads the flags without a lock

- The required check reads the active required fields of the record type with no lock. The flag is a definition setting, not a value.
- A flag that commits during a write orders that write before the flag. The next edit then needs the value.
- The value definitions that the body names are locked `FOR SHARE`, as on tasks.

## 2027-01-01: lock order and the CF-10 job

- A risk/issue managed edit with values locks the project, then the definitions, then the row. The CF-10 job locks the definition before the rows. The order matches.
- A project `PATCH` holds the project row before the definitions, because `run_protected_write()` locks the projects first. A job on an organisation project field locks the definition first. The two can deadlock. PostgreSQL aborts one, and `run_protected_write()` retries a deadlock, so no write is lost.
- The job of an organisation field maps archived projects too (AT-120.213). A project custom field of an archived project fails with `denied`, as on tasks.

## 2027-01-01: live events

- A value change names the changed field keys in `project.changed`. The hub of packet 153 already skips a viewer for "Contributors only" keys alone.
- A risk/issue managed edit keeps `changed_keys: []` when a standard field changes, as on main. A change of values alone names the keys.

## 2027-01-01: the viewer value response

- Decision 17 A: the risk/issue answer embeds the label, the type and the settings with the option labels. A viewer gets `help_text: null`, because the help text is definition content beyond Decision 17 A.

## 2027-01-01: the web create forms

- The project create form and the risk/issue create form get no field controls. I4-16b owns "project page and risk form fields".
- Until I4-16b, a required organisation field blocks a create from the web. The API accepts the values. The PR draft lists it for the approver.

## 2027-01-01: checks

- The first full pytest run found the expected inventory updates: the migration list tests of earlier revisions, two new lock sites and the architecture names check. Each fix appends to the existing pattern.
- The full e2e run had 162 passed and 1 failed: `at108-account-switch.spec.ts:54`, a Dex sign-in step. It is the flake of the packet 165 log. A rerun of the `at108` and `record-values` projects gave 56 passed and 1 failed. The account switch passed, and `at108-session-expiry.spec.ts:57` failed at its Dex sign-in step. `record-values` passed in both runs.

## 2027-01-01: review round 2

- The risk/issue detail swaps its record without a null step. The field section now has `key={record.id}`, so an open editor and its draft close when the record changes. `RiskIssueFieldSwitch.test.tsx` failed without the key and passes with it.
- `ProjectFieldValues` keys its section by the project ID too. `App.tsx` already keys the project page by `route.projectId`, so a project change remounts the page.
- The definition lock of a risk/issue managed edit stays before the row lock and the authority check. The CF-10 job locks the definition, then the rows, so the reverse order can deadlock. A comment at the call of `_value_definitions()` names the reason.
- The one-key save of the web and CF-05 together block a web repair of two or more missing required values. The spec and the PR draft record it for I4-16b.
- `test_at77_viewer_naming_hidden_key` shows the authority-first order only. Its comment and the test plan say so.

## 2027-01-01: round 2 checks

- All checks ran on `0149fae5`: lint, the full `make test` (pytest 6,441, Vitest 2,217), security and the changelog check pass.
- The full e2e run gave 162 passed and 1 failed. `record-values.spec.ts` passed with 0 axe violations.
- The failure was `at108-account-switch-gap.spec.ts:165` at its Dex sign-in step. The same test alone passed (38 passed with its dependencies).
