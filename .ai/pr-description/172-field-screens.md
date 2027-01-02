## Summary

Spec: `docs/specs/172-field-screens.md`

This packet is build packet I4-16b of `docs/specs/147-increment-4-design.md` (DEC-62.18). It adds the screens for custom fields on projects and risks/issues. It uses the API of main. No API change, no migration and no new dependency.

- The Fields admin screen manages organisation fields on tasks, projects and risks/issues.
- "Required when created" shows on organisation project and risk/issue fields only. "Show on cards" shows on organisation task fields only.
- The "Project fields" section of the board manages project custom fields on tasks and on risks/issues. The card choice shows for task fields only.
- The project create form and the risk/issue create Dialog show the active fields of the new record. A required field is marked and checked.
- The project edit form and the risk/issue edit Dialog name the required field of a CF-05 refusal.
- The project list shows the readable set values of each project. A project purge in any tab hides the values of that project in the list of every tab.

## Changes

- Field screens:
  - `web/src/RecordTypeChoice.tsx` (new): the "Record type" select.
  - `web/src/AdminFields.tsx`, `web/src/ProjectFields.tsx`: the record type choice. `ProjectFields.tsx` shows `CardFieldsForm.tsx` for task fields only.
  - `web/src/FieldManager.tsx`, `web/src/FieldForm.tsx`, `web/src/FieldFlagControls.tsx`, `web/src/fieldDraft.ts`: the record type, the required flag and the flag rule.
  - `web/src/fieldsApi.ts`: `RecordType` and the list path of a record type.
  - `web/src/fieldLabels.ts`: the record type names, `offersRequired()`, `offersCards()` and the "Required when created" flag name.
  - `web/src/fieldMessages.ts`, `web/src/FieldActionDialog.tsx`: the limit and promotion texts name the record type.
- Create and edit forms:
  - `web/src/RecordCreateFields.tsx` (new): the field section of a create form.
  - `web/src/ProjectForm.tsx`, `web/src/RiskIssueDialogs.tsx`: the field section, the local required check and the value refusals.
  - `web/src/ProjectEditForm.tsx`: the CF-05 refusal names the field.
  - `web/src/peopleApi.ts`: the people search of a new project and of a new risk/issue.
  - `web/src/projectsApi.ts`, `web/src/riskIssuesApi.ts`: `custom_values` on the create bodies and the project list item.
- Project list: `web/src/ProjectList.tsx` and `web/src/styles/index.css`: the Fields column and the purge of a project's values.
- Accessibility: `web/src/FieldFlagControls.tsx` gives each flag row a height of at least 24 px (WCAG 2.2 target size).
- Tests: five new Vitest files (with `fieldDraft.test.ts`), a default handler in `web/src/testSupport.ts`, and the Playwright spec `e2e/tests/record-field-screens.spec.ts` with its entry in `e2e/playwright.config.ts`.
- Docs: the spec, the test plan, the changelog fragment, the log and this draft.

## Tests

- [x] AC1: The Fields admin screen offers the record types tasks, projects and risks and issues. It lists, creates, edits, retires and restores the organisation fields of the chosen record type. A create sends the chosen `record_type`.
- [x] AC2: The flag controls offer "Required when created" only on an organisation project or risk/issue field. They offer "Show on cards" only on an organisation task field. The request bodies follow the same rule.
- [x] AC3: The "Project fields" section offers the record types tasks and risks and issues. It creates a project custom field on risks/issues. The card choice shows for task fields only.
- [x] AC4: The project create form and the risk/issue create Dialog show the active fields of the record. They mark required fields and refuse a create without a required value. They send the values with the create.
- [x] AC5: The project edit form and the risk/issue edit Dialog name the required field of a CF-05 refusal.
- [x] AC6: The project list shows the set values of each row that the server returns. A value of a field that the server omits never shows.
- [x] AC7: A project purge in any tab hides the values of that project before the reread. This applies to the project list and the project page of every tab.
- [x] AC8: A Playwright spec with axe scans covers AT-56 bullets 2 to 4. It also covers AT-76 on the project page, the risk/issue detail and the project list.

AT cases:

- AT-56 bullets 2 to 4, AT-56.31, AT-56.32, AT-54.14 and AT-54.15 are in one Playwright test.
  - Its name is "AT-56: required when created on the Fields screen, the create forms and the next edit".
- AT-54.22, AT-70.25: Playwright "AT-54.22, AT-70.25: the owner creates a project custom field on risks/issues, with no card control".
- AT-76.10 to AT-76.13 and the project list: Playwright "AT-76: a Portfolio viewer reads readable values and no Contributors only field".
- AT-107.33: Vitest "AT-107.33: a mark change refetch removes the value from the project page in both tabs before the reread".
- The test plan maps all 19 I4-16b child cases of the Increment 4 catalogue.

### Security review

- Auth/authz: no change. The server decides every access question. A hidden control is never the only check.
- Data exposure: the screens show only what the server returns. The project list now drops the values of a purged project in every tab (AC-29 rule 9). The purge message names the view and the project only.
- Input handling: React renders every label and value as text. URLs encode every ID.
- No secrets, no file system access, no new network service, no new dependency.

## Items for the approver

- P change of spec 147 section f: spec 147 says that `ProjectFields.tsx` "lists the risk/issue fields of the project too". This packet shows one record type at a time, with a "Record type" choice. Reason: two lists on one page repeat the create form IDs and headings. The spec records the change and the reason.
- New design choices that spec 147 does not state:
  - The project list shows set values only, in a Fields column that shows only when a row holds a field.
  - The create forms check required fields locally. The server still checks every create.

## Not in this PR (Follow-ups)

- The project list has no live topic. A viewer tab with only the project list open does not hear a mark change. It drops the values only through the purge of another tab or a reread.
- The LIF-03 suite (I4-12c), the I4-17 measurement, reports (Increment 5), PDF and CSV (Increment 6).

## Checks

Round 2, on the final code:

- `make lint`: passed. It runs ruff, ruff format, mypy, import-linter, tsc and ESLint.
- `make test`: passed. 6543 pytest tests and 2280 Vitest tests passed. The web build and the no-eval check passed.
- `make security`: passed. Bandit, pip-audit and npm audit of `web/` and `e2e/` found no issue.
- `make changelog-check`: passed, 26 fragments.
- Full `make e2e-dev` under the shared lock, on its own: 164 tests passed, 2 tests failed.
  - The three `record-field-screens` tests passed with 0 axe violations.
  - `at108-first-frame.spec.ts` failed. Packet 171 owns the AT-108 specs.
  - `archive-views.spec.ts` failed at the "Project archived" label of the archived list. This packet does not change that list.
- Rerun of the `archive-views` and `at108` projects alone on this branch: 57 tests passed, 1 test failed.
  - Both `archive-views` tests passed, and `at108-first-frame.spec.ts` passed.
  - `at108-restored-tab.spec.ts` failed. It also failed in the round 1 rerun. Packet 171 owns it.
- `.github/scripts/validate_pr.py` with a fake event (base origin/main, head HEAD): passed on the final HEAD.

Round 1:

- The full `make e2e-dev` found two axe target-size findings in this spec. The field form flags now have 24 px rows. The two scans of scrolled pages now start from the top of the page.

## Review rounds

- Round 2:
  - A ticked optional checkbox was not sent with a create. Now it is sent.
  - A people search that ended the session did nothing. Now it signs out.
  - The new `fieldDraft.test.ts` checks the flags of the request bodies.
  - New Vitest cases open the person field of both create forms and check the request path.
  - The AT-76 Playwright test retires its four organisation fields in `finally`.
  - The test plan lists one value case for each of the nine field types.

## Open risks

- The AT-56 Playwright test creates required organisation fields on the shared e2e stack. It retires them in `finally`. An interrupted run can leave them active until `make e2e-clean`.
