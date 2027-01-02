# Project and risk/issue field screens

**Spec file:** `docs/specs/172-field-screens.md`  
**Spec slug:** field-screens  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2027-01-02

## Problem statement

- Packets 163 (I4-15a) and 168 (I4-15b) add field definitions and values on projects and risks/issues to the API.
- Packet 168 shows and edits the values on the project page and in the risk/issue detail.
- The screens still lack these parts:
  - The Fields admin screen manages organisation task fields only.
  - The field form has no "Required when created" control.
  - The "Project fields" section of the board manages project custom fields on tasks only.
  - The project create form and the risk/issue create form offer no custom field.
  - The project list shows no custom value.
  - An edit that CF-05 refuses shows a general failure, not the field that needs a value.
- This packet is build packet I4-16b of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-01, CF-02 | C | 01-work-management | The admin screen and the "Project fields" section create fields for every record type that CF-02 allows |
| CF-04 | C | 01-work-management | The form sets the flags that apply to the record type |
| CF-05 | C | 01-work-management | "Required when created" on organisation project and risk/issue fields. The create forms mark and check required fields. An edit refusal names the field |
| CF-06 | C | 01-work-management | "Show on cards" and the card choice for task fields only |
| CF-09 | C | 01-work-management | A form offers active fields only |
| CF-14 | C | 01-work-management | The promotion of a project custom field on risks/issues names its record type |
| AC-23, AC-24 | C | 03-access-control | The screens use the definition routes. The server decides every access question |
| AC-25 rules 5 to 7 and 10 | C | 03-access-control | A Portfolio viewer sees only the values that the server returns |
| AC-29 rule 9 | C | 03-access-control | A purge of the project page data also drops the values of the project in the project list of every tab |
| DEC-62.18 | C | 07-decision-register | Builds I4-16b as spec 147 designs it |
| AT-54, AT-56 (bullets 2 to 4), AT-57, AT-70, AT-74, AT-76, AT-107 | C | 06-delivery-and-acceptance | The I4-16b child cases of the Increment 4 catalogue |

## Scope

In scope:

- `AdminFields.tsx`: a record type choice (tasks, projects, risks and issues).
- `FieldFlagControls.tsx`: "Required when created" on organisation project and risk/issue fields. "Show on cards" on organisation task fields only.
- `ProjectFields.tsx`: a record type choice (tasks, risks and issues). The card choice (`CardFieldsForm.tsx`) shows for task fields only.
- The project create form and the risk/issue create Dialog: the active fields of the record, with `FieldEditor.tsx`.
- The project list: the set values of each row.
- The project edit form and the risk/issue edit Dialog: a CF-05 refusal names the field.
- The project list drops the values of a project when the project page data of that project is purged in any tab.
- Vitest cases and one Playwright spec.

Out of scope:

- Any API change, migration or new dependency.
- The LIF-03 suite (I4-12c), the I4-17 measurement, reports (Increment 5), PDF and CSV (Increment 6).
- Any change to the requirement documents, the decision register, ARCHITECTURE.md, the ADRs or spec 147.

## Assumptions

- The API of main serves every screen. `GET /api/v1/fields` takes `record_type` `project` and `risk_issue`. `POST /api/v1/fields` takes `required_on_create`.
- The people search takes `record_type=project` for a new project and `record_type=risk_issue` with `project_id` for a new risk/issue (packet 163).
- The project page already purges its data in every tab on `view.refetch` (packet 153). The risk/issue register and detail are parts of that page, so the purge drops their values too.
- The project list has no live topic. It reads again on Refresh and on open.

## Proposed behavior / API

### Public interface

- No route change. No live frame change. No new browser channel: the project list listens to the `pm-purge` messages of `projectPurge.ts`.

### Rules

- New: the Fields admin screen has a "Record type" choice. Tasks is the default. Each choice shows the organisation fields of that record type, with the create form, retire, restore and the change status.
- New (CF-05, CF-06): the flag controls depend on the tier and the record type.
  - Organisation task field: "Show on cards", "Contributors only", "Show in summary".
  - Organisation project or risk/issue field: "Required when created", "Contributors only", "Show in summary".
  - Project custom field: "Contributors only", "Show in summary".
- New: the form sends `required_on_create` only for an organisation project or risk/issue field, and `show_on_cards` only for an organisation task field. An edit sends a flag only when it changed.
- New: the field list names "Required when created" in the flags of a row.
- New (spec 147 section f): the "Project fields" section has a "Record type" choice, tasks or risks and issues. It offers no project custom field on the project record (CF-02).
  - P change of spec 147: spec 147 says that the section "lists the risk/issue fields of the project too". This packet shows one record type at a time, with a choice. Reason: one list at a time keeps one create form and unique control IDs. The fields of both record types stay one choice away.
- New (CF-06): the card choice shows only for task fields. A risk/issue field row has no card control.
- New (CF-14): the promotion Dialog names the record type of the field in its text and in its limit.
- New (CF-05, CF-09): the project create form and the risk/issue create Dialog read the active fields of the record when they open.
  - The project form reads the organisation project fields.
  - The risk/issue Dialog reads the organisation risk/issue fields and the project custom fields on risks/issues of the project.
  - Each field shows with `FieldEditor.tsx`. A required field has "(required)" in its label.
  - A create before the fields show sends no value, and the server decides. No field shows yet, so no entered value is lost.
  - After a failed read, the form shows the failure with Try again. Create then sends no value, and the server decides.
  - A required field without a value stops the create locally, with a message next to the field.
  - A value refusal of the server shows next to the named field. A refusal that names a field the form does not show reads the fields again.
  - A person field searches through the picker of the new record (AC-26 rule 8). A search that ends the session signs out.
  - An optional field goes with the create only when it holds a value. An optional checkbox holds one only when it is ticked. A required checkbox always holds one: unticked sends false.
- New (CF-05): the server can refuse an edit and name a required field without a value. The project edit form and the risk/issue edit Dialog then show "<label> needs a value first".
- New (AT-76): the project list shows the set values of each project in a Fields column. The server sends only readable fields (AC-25 rule 10). An empty value does not show in the list. The project page shows every field.
  - The Fields column shows only when a row holds a readable field. A list without fields keeps its earlier columns.
- New (AC-29 rule 9): a project purge message names a project. The project list of every tab then hides the values of that project at once and reads the list again. An answer to a request sent before the purge does not show.

## Acceptance criteria

- AC1: The Fields admin screen offers the record types tasks, projects and risks and issues. It lists, creates, edits, retires and restores the organisation fields of the chosen record type. A create sends the chosen `record_type`.
- AC2: The flag controls offer "Required when created" only on an organisation project or risk/issue field. They offer "Show on cards" only on an organisation task field. The request bodies follow the same rule.
- AC3: The "Project fields" section offers the record types tasks and risks and issues. It creates a project custom field on risks/issues. The card choice shows for task fields only.
- AC4: The project create form and the risk/issue create Dialog show the active fields of the record. They mark required fields and refuse a create without a required value. They send the values with the create.
- AC5: The project edit form and the risk/issue edit Dialog name the required field of a CF-05 refusal.
- AC6: The project list shows the set values of each row that the server returns. A value of a field that the server omits never shows.
- AC7: A project purge in any tab hides the values of that project before the reread. This applies to the project list and the project page of every tab.
- AC8: A Playwright spec with axe scans covers AT-56 bullets 2 to 4. It also covers AT-76 on the project page, the risk/issue detail and the project list.

## Security considerations

- Auth/authz impact: none. The screens use the routes of main. The server decides every access question. A hidden control is never the only check.
- Input handling or injection risk: React renders every label and value as text (AT-55.115, AT-55.134). The URLs encode every ID.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - The screens show only the values and definitions that the server returns. A Portfolio viewer gets no "Contributors only" field from the server.
  - The project list now drops the values of a purged project in every tab (AC-29 rule 9).
  - The purge message names the view and the project only, as in packet 153.
- File system access impact: none.
- Network or external service impact: the create forms send one more read when they open.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that the project list drops the values of a purged project before the reread answers.

## Edge cases

- A field becomes required after the create form opened. The server refuses the create and names the field. The form reads the fields again and shows it.
- A field is retired after the create form opened. The server refuses the value. The form reads the fields again, and the retired field leaves the form.
- The risk/issue Dialog of another project. The project custom fields of that project never show.
- A project purge for a project that is not in the list. The list changes nothing.
- A field with an HTML label or value. The screen shows the tags as text.

## Test guidance

- AC1 -> `AdminRecordFields.test.tsx`
- AC2 -> `AdminRecordFields.test.tsx`, `fieldDraft.test.ts`
- AC3 -> `ProjectRecordFields.test.tsx`
- AC4 -> `RecordCreateFields.test.tsx`, with one case for each of the nine field types
- AC5 -> `RecordCreateFields.test.tsx`
- AC6 -> `ProjectListFields.test.tsx`
- AC7 -> `ProjectListFields.test.tsx`
- AC8 -> `e2e/tests/record-field-screens.spec.ts`

## Decision log

- 2027-01-02: one record type at a time in both field managers. Two managers on one page repeat the create form IDs and the list headings.
- 2027-01-02: the project list shows set values only. Fifty empty fields in each row hide the list. The project page shows every field.
- 2027-01-02: a local required check in the create forms. The server still checks every create, and the form handles its refusal.
- 2027-01-02: Create does not wait for the field read. While the fields load, no field shows, so no value can be lost. The server refuses a create that misses a required value.

## Follow-ups

- The project list has no live topic. A viewer tab with only the project list open does not hear a mark change. It drops the values only through a purge of another tab or a reread.
