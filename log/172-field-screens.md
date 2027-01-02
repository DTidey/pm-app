# Packet 172: project and risk/issue field screens

## 2027-01-02: scope against main

- Packet 168 already shows and edits the values on the project page and in the risk/issue detail, through `RecordFields.tsx` and `FieldEditor.tsx`. This packet does not change that part.
- The project page already purges its data in every tab on `view.refetch` (packet 153). The risk/issue register and detail are inside that page, so the purge also drops their values. The Vitest case for AT-107.33 proves it with two tabs.
- The project list holds the values of many projects. It had no purge. It now listens to the `pm-purge` project messages. No new channel and no new message shape.
- The project list has no live topic. A viewer tab with only the list open drops values only through the purge of another tab or a reread. The spec lists this as a follow-up.

## 2027-01-02: one record type at a time

- Spec 147 says that `ProjectFields.tsx` "lists the risk/issue fields of the project too". Two `FieldManager` lists on one page repeat the create form IDs (`project-field-create-*`) and the list headings. Each also keeps its own open form.
- So both screens show one record type at a time, with a "Record type" select. The key of `FieldManager` is the record type, so a switch drops an open form and its draft. The spec records this as a P change.

## 2027-01-02: flags by tier and record type

- `offersRequired()` and `offersCards()` in `fieldLabels.ts` hold the CF-05 and CF-06 rule once. The controls, the create body and the edit body use them.
- An edit uses the record type of its field, not the current choice.
- The promotion Dialog and the limit message named "organisation task fields". They now name the record type of the field (CF-14: a promotion keeps the record type).

## 2027-01-02: create forms

- First draft: Create waited while the fields loaded, as "More fields" of the task form does. The older project form tests press Create at once and then failed. The hold protects no value here: the section is always open, and while it loads no field shows. So a create before the fields show sends no value, and the server decides.
- A required checkbox always holds a value: unchecked sends `false`. The server counts a present key as a value.
- A refusal that names a field the form does not show reads the fields again. This covers a field that became required after the form opened.
- The people search of a new record uses the packet 163 queries: `record_type=project`, and `record_type=risk_issue` with `project_id`.

## 2027-01-02: project list values

- The list shows set values only. A row with 50 empty fields hides the list. The project page shows every field.
- The Fields column shows only when a row holds a field. The packet 013 list test pins the exact cells of a row without fields, and an organisation without project fields keeps its earlier table.
- The purge hides the values of the named project at once and reads the list again. `useApiData` drops an answer to an older request, so a stale answer cannot bring the values back.

## 2027-01-02: axe target size

- The first `make e2e-dev` run found two WCAG 2.2 target-size violations. No spec on main scanned these screens before.
  - The field form flags: three stacked 16 px checkboxes in rows of about 20 px. Each flag row now has a minimum height of 24 px (`min-h-6`).
  - The board header links ("All projects", "Project overview", "Archived tasks"). A rerun with spaced links still failed. The screenshot shows the cause: the page was scrolled, and the sticky app header covered the links. A second rerun flagged the project page buttons for the same reason.
  - So the spec scrolls to the top before these two scans (`scanFromTop()`). We reverted the board change. These two scans need no layout change.
- The first run failed `at108-two-tabs.spec.ts` (a wait for the "Sign in" link). The rerun passed it but failed `at108-restored-tab.spec.ts` and `at108-session-expiry.spec.ts`. Packet 171 owns these unstable specs. This packet does not change sign-in.

## 2027-01-02: round 2 review

- `holdsValue()` returned `field.required` for every checkbox. So the create forms never sent a ticked optional checkbox. An optional checkbox now holds a value when it is ticked. A required checkbox still always holds one, and unticked sends `false`.
- The field section passed `(call) => call()` to the person picker. A 401 of a people search then did nothing. The hook now gives a `send` that forwards `signed-out` to `onSignedOut`, as `RecordFields.tsx` does.
- The spec named `fieldDraft.test.ts`, which did not exist. The file now checks the flags of `createBody()` and `editBody()` for five tier and record type pairs.
- The AT-76 Playwright test now retires its four organisation fields in `finally`, as the AT-56 test does.
- Generalising check of the field types. `FieldEditor.tsx` offers nine types. Each type has a case "AC4 round 2: an optional <type> value is sent when set, and the empty fields are not":
  - text, long_text, number, date, url
  - single_select, multi_select, checkbox, person.
- Each case sets one optional field and checks that `custom_values` holds only its key. So the eight empty optional fields are not sent. "AC4 round 2: a create with every optional field empty sends no custom_values" covers all nine empty.
- Before the fix, three new cases failed on the round 1 code. They are the checkbox case of the type list, the ticked optional checkbox case and the signed-out case. After the fix, all pass.
- Round 2 checks:
  - The full `make e2e-dev` failed `archive-views.spec.ts` at the "Project archived" label of the archived list. It also failed `at108-first-frame.spec.ts`.
  - This packet does not change the archived list, and the spec runs before the packet 172 spec. A rerun of both projects alone passed `archive-views.spec.ts` and `at108-first-frame.spec.ts`.
  - The rerun failed `at108-restored-tab.spec.ts`, as the round 1 rerun did. Packet 171 owns it.
