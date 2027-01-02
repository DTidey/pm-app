# Test Plan: field-screens

Path: `docs/test-plans/172-field-screens.md`

## What changed

- The Fields admin screen has a record type choice: tasks, projects, risks and issues.
- The flag controls offer "Required when created" on organisation project and risk/issue fields, and "Show on cards" on organisation task fields only.
- The "Project fields" section of the board has a record type choice: tasks, risks and issues. The card choice shows for task fields only.
- The project create form and the risk/issue create Dialog show the active fields of the new record.
- The project edit form and the risk/issue edit Dialog name the field of a CF-05 refusal.
- The project list shows the set values of each row, and hides the values of a project that any tab purged.

## Acceptance tests (06, 03 and the Increment 4 catalogue)

- Spec 147, "Acceptance mapping", assigns AT-56 (bullets 2 to 4) and AT-76 (project detail, risk/issue detail and project list) to I4-16b.
- `docs/acceptance/increment-4-catalogue.md` gives I4-16b 19 child cases. The table maps each one.
- Vitest files are in `web/src/`. The Playwright spec is `e2e/tests/record-field-screens.spec.ts`.

| Child case or rule | Test |
|---|---|
| AT-54.14 | `AdminRecordFields.test.tsx`: "the projects choice lists the organisation project fields", "a project field create offers Required when created". Playwright: step "AT-54.14, AT-54.15, AT-56.32" |
| AT-54.15 | `AdminRecordFields.test.tsx`: "the risks and issues choice creates an organisation risk/issue field". Playwright: the same step |
| AT-54.22 | `ProjectRecordFields.test.tsx`: "the owner creates a project custom field on risks/issues". Playwright: "AT-54.22, AT-70.25" |
| AT-55.115, AT-55.134 | `ProjectListFields.test.tsx` and `AdminRecordFields.test.tsx`: the HTML tag cases. React renders every label and value as text. The project page and the register use the packet 168 `RecordFields.tsx` |
| AT-55.124 | `RecordCreateFields.test.tsx`: "AT-55.124 round 2: the person field of the project form searches with the new project record" opens the person field in the create form and checks the request path. "the person search of a new record names the new project or the new risk/issue" checks the query string. API side: the server lists enabled users only (packet 163) |
| AT-55.133 | `RecordCreateFields.test.tsx`: "AT-55.133 round 2: the person field of the risk/issue Dialog searches with the new risk/issue of the project" opens the person field in the create Dialog and checks the request path. API side: the server lists enabled users only (packet 163) |
| AT-56.31 | `RecordCreateFields.test.tsx`: "the project form shows the active project fields and marks the required one". Playwright: step "AT-56 bullet 2, AT-56.31" |
| AT-56.32 | `AdminRecordFields.test.tsx`: "a project field create offers Required when created". Playwright: step "AT-54.14, AT-54.15, AT-56.32" |
| AT-56 bullet 2 (projects and risks/issues) | `RecordCreateFields.test.tsx`: "a create without the required value stops locally", "the risk/issue Dialog refuses an empty required field". Playwright: the two bullet 2 steps |
| AT-56 bullets 3 and 4 | `RecordCreateFields.test.tsx`: "a project edit refused for an empty required field names the field", "a managed edit refused for an empty required field names the field". Playwright: step "AT-56 bullets 3 and 4" |
| AT-57.15 | `RecordCreateFields.test.tsx`: "the project form shows the active project fields". The project page shows only the fields that the server returns (packet 168) |
| AT-57.19, AT-57.22 | `RecordCreateFields.test.tsx`: "the risk/issue Dialog shows the active fields of this project only" |
| AT-70.25 | `ProjectRecordFields.test.tsx`: "the risk/issue list shows the project fields only and no card control". Playwright: "AT-54.22, AT-70.25" |
| AT-74.11 | Playwright: step "AT-76.10, AT-76.11" (no Set control for a reader without edit authority). The packet 168 test `RecordFields.test.tsx` covers a non-owner Contributor |
| AT-76.10, AT-76.11 | Playwright: step "AT-76.10, AT-76.11" |
| AT-76.12, AT-76.13 | Playwright: step "AT-76.12, AT-76.13" |
| AT-76 (project list) | `ProjectListFields.test.tsx`: "a viewer row shows the set values". Playwright: step "AT-76 project list" |
| AT-107.33 | `ProjectListFields.test.tsx`: "a mark change refetch removes the value from the project page in both tabs before the reread", "a purge of another tab hides the values of the project before the reread answers" |
| AC2 request bodies | `fieldDraft.test.ts`: "createBody: a %s field on %s sends required %s and cards %s" and "editBody: a %s field on %s sends a changed required %s and cards %s" for five tier and record type pairs. Also "editBody: an unchanged required flag is not sent" and "editBody: an edit uses the record type of its field" |
| CF-06 card control rule | `ProjectRecordFields.test.tsx`: "the risk/issue list shows the project fields only and no card control", "the task list keeps the card choice" |
| CF-14 record type | `ProjectRecordFields.test.tsx`: "the promotion Dialog of a risk/issue field names the organisation risk/issue set" |

## Values of each field type (AC4)

- `FieldEditor.tsx` offers nine types. For each type, one case of `RecordCreateFields.test.tsx` sets only that optional field on the project form.
- The case checks that `custom_values` holds exactly that key. So the eight empty optional fields are not sent.
- The test name is "AC4 round 2: an optional %s value is sent when set, and the empty fields are not".
- %s is one of these types: text, long_text, number, date, url, single_select, multi_select, checkbox, person.
- "AC4 round 2: a create with every optional field empty sends no custom_values" covers all nine types empty.
- Checkbox:
  - "AC4 round 2: a ticked optional checkbox is sent as true".
  - "AC4 round 2: an untouched optional checkbox is not sent, and an unticked required one is sent as false".
- Three cases fail on the round 1 code: the checkbox case of the type list, the ticked optional checkbox case and the signed-out case.

## Adversarial cases

- `AdminRecordFields.test.tsx`: a switch of the record type drops the open form, so a draft never goes to another record type.
- `AdminRecordFields.test.tsx`: a field label with HTML tags shows as text.
- `ProjectRecordFields.test.tsx`: a risk/issue field row ignores a stray `show_on_cards` flag of the answer. No card control shows.
- `ProjectRecordFields.test.tsx`: a failed risk/issue list read shows the failure and no table.
- `RecordCreateFields.test.tsx`: a field that became required after the form opened reads the fields again. The entered name stays.
- `RecordCreateFields.test.tsx`: a value refusal of a shown field shows next to that field.
- `RecordCreateFields.test.tsx`: an edit Dialog reads no field definition.
- `RecordCreateFields.test.tsx`: "round 2: a people search that ends the session signs out". A 401 answer of the picker calls `onSignedOut`.
- `ProjectListFields.test.tsx`: a purge of a project that is not in the list changes nothing and reads nothing.
- `ProjectListFields.test.tsx`: a crafted purge message of another view, an overlong ID or no ID changes nothing.

## Method

- Vitest stubs `fetch` with `stubApi()`. A request without a handler fails the test.
- `testSupport.ts` answers the create-form field reads with an empty list, unless a test names the route. The older create tests then keep their behaviour.
- The two-tab cases use a fake `BroadcastChannel` bus. Each tab has its own `ProjectPurges`. A held reread proves that the value leaves before the reread answers.
- The Playwright spec runs on the throwaway e2e stack with axe scans. The stack runs one test at a time. The AT-56 test retires its two required fields in `finally`, so later specs can still create projects and risks/issues.

## Regression

- The existing field screen tests: `AdminFields.test.tsx`, `ProjectFields.test.tsx`, `FieldListRefresh.test.tsx`, `FieldChangeStatus.test.tsx`.
- The create and list tests: `ProjectForm.test.tsx`, `ProjectList.test.tsx`, `RiskIssues.test.tsx`, `RiskIssuesLive.test.tsx`, `ProjectLive.test.tsx`.
- The full `make test` and `make e2e-dev`.
