# Add custom fields to the task page and the board cards

**Spec file:** `docs/specs/100-task-card-fields.md`  
**Spec slug:** task-card-fields  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-24

## Problem statement

- Build plan row I3-15 of spec 065 adds the custom field screens for tasks. The API of packets 086, 094, 097 and 102 is on main, but no screen shows a value.
- Users must see and edit the custom field values of a task. They must choose people for person fields and see the chosen fields on cards.
- From I3-15 on, the screens hold field data. So a field retirement must purge that data from the open views that showed it (AC-29).
- Affected area: the task page, the create form and the board cards in `web/src/`. On the server, the access examination in `api/src/pm/live/`.
- Expected outcome: the field section, nine editors, the person picker, "More fields" in the create form, card display and the field purges.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KX-07 | C | `docs/requirements/01-work-management.md` | The task page shows the custom fields after the assignees and before the description. Explicit Save and Cancel, with pending, saved, denied and conflict states |
| CF-06, KX-02 | C | `docs/requirements/01-work-management.md` | Project board cards show the fields of `card_fields`. Team board cards show organisation fields only |
| CF-05, KX-06, DEC-52.11 | C | `docs/requirements/01-work-management.md`, `07-decision-register.md` | The create form has a "More fields" section, closed by default. Project custom fields appear after the project choice. No field is required |
| CF-08, CF-16 | C | `docs/requirements/01-work-management.md` | The person picker lists enabled users with name and team names. A stored inactive person shows as inactive. Single and multiple cardinality, at most 20 people |
| CF-09 | C | `docs/requirements/01-work-management.md` | A retired field leaves the task page and the cards |
| CF-11 | C / P | `docs/requirements/01-work-management.md` | Values show as plain text, never as HTML. A refusal names the field |
| CF-17 | C | `docs/requirements/01-work-management.md` | After a project move, the client drops the removed project field values (packet 086 rule) |
| AC-24 rule 7 | C | `docs/requirements/03-access-control.md` | A team board never shows a project field |
| AC-25 rules 10, 16 to 18 | C | `docs/requirements/03-access-control.md` | The screens show only the fields of the server answer. A refused key or value shows next to its editor |
| AC-26 rules 1, 3, 6, 8 and 9 | C | `docs/requirements/03-access-control.md` | The picker uses the people search of packets 094 and 102. It offers only the people of the answer |
| AC-27 rule 17, AC-29 rules 2 to 5 | C | `docs/requirements/03-access-control.md` | A field retirement sends `view.refetch` only to the views that showed the field. The client purges values, open editor values and queued refetches in every tab |
| Spec 065 section f, "Purges after a field or role change" | P (DEC-52.16) | `docs/specs/065-increment-3-design.md` | The extended examination and its eligibility rule before I3-17 |
| AT-55, AT-56, AT-107, AT-122 | C / P, C, C, C / P | `docs/requirements/06-delivery-and-acceptance.md` | The screen parts named in the test plan |

The statements marked "New (P)" below are new P statements of this packet. DEC-52.16 allows a build packet to set P statements in its own spec.

## Scope

In scope:

- The task page field section with an editor for each of the nine types.
- The person picker on the task page and in the create form.
- The "More fields" section of the create form.
- Card display on the project board and the team board.
- The extended access examination and the client purges.
- Vitest, pytest and Playwright tests.

Out of scope:

- The field administration screens (I3-14, packet 099). This packet does not edit `AdminNav.tsx` or the admin field files.
- Board filters and the Sort by screen (I3-17). CF-10 conversion (I3-19).
- Any migration, any new dependency, any new route and any change to the requirements, the register or spec 065.

## Assumptions

- Every reader of a task reads its fields (AC-25 rules 4 and 8, packet 086). The task answer holds exactly the fields that the reader can see.
- The board answers hold `card_fields` and `card_values` (packet 102). The move and reorder answers do not. The board reloads after a write.
- The `access.changed` payload is internal. It never reaches a client (AC-27 rule 14).
- Each browser tab has its own live connection, so each tab gets its own `view.refetch`.

## Design

### Task page field section (KX-07, CF-06, CF-08, CF-11)

- New (P): a "Fields" section at the end of the facts panel, after the assignees. The main panel with the description follows, so the KX-07 order holds.
- The section lists each field of `custom_fields` in the answer order. Each field shows its label, its help text and its value. An empty value shows "Not set".
- Display forms:
  - select types show the current option labels, or "(removed option)"
  - a checkbox shows Yes or No
  - a number shows its unit when the field has one
  - a person field shows each name, with "(inactive)" for a suspended user.
- With no field, the section is absent.
- A writer (`canWrite`) gets one "Set" button for each field. Its accessible name is "Set" and the label. The name holds no "Edit", so the "Edit" button of the task stays the only "Edit" button.

### Editors and writes (AT-55, D-05, CON-01)

- One editor is open at a time. It is a form with Save and Cancel.
- The nine editor controls:
  - text and URL: one line
  - long text: a text area
  - number: the typed text
  - date: a date input
  - single-select: a list with "Not set"
  - multi-select: one checkbox for each option
  - checkbox: one checkbox
  - person: the picker.
- The save sends `PATCH /api/v1/tasks/{task_id}` with `custom_values` that holds only the key of the field. `If-Match` holds the detail revision of the opened editor. A cleared value sends null.
- New (P): a number draft becomes a JSON number only when two conditions hold (01 section 12.1):
  - it matches a plain decimal with an optional exponent, so not hex, binary or octal
  - it has at most 15 significant digits, so a double holds it exactly.
- Any other number draft goes as typed. The server then refuses it with the field named.
- Each refusal of packet 086 shows next to the editor. The refusal is linked to the control with `aria-describedby`, and the draft stays:
  - `422 field_value_not_valid`: the label and the rule of the type
  - `422 field_key_not_available`: the field is not available on this task
  - `409 revision_conflict`: the current value is shown, and the next save sends the revision of the current record
  - `403`: the user cannot edit the fields of the task now (for example LIF-03)
  - a FastAPI 422: its messages.
- The web client keeps the `key` of a 422 field problem (`ApiResult` `field-refused`). It adds `field_value_not_valid` to the known field problems.
- Notices go to the page notice of the task page. The section adds no live region of its own.

### Person picker (CF-16, AC-26)

- The picker sends `GET /api/v1/people` with the field and the record. The record is the task, the project of a new task, or a new operational task.
- The user searches by name. "More people" asks for the next page with its cursor.
- Each result shows the name and the team names. A chosen person is not offered again.
- A single field holds one person, so a new choice replaces it. A multiple field holds at most 20, and the picker offers no 21st.
- A stored inactive person shows as inactive and can be removed. The picker offers only the people of the answer, which holds enabled users only.
- A refused search (404) offers nobody.

### Create form (DEC-52.11, CF-05, KX-06)

- New (P): "More fields" is a Collapsible, closed by default. It reads `GET /api/v1/fields` only when the user opens it. So quick creation sends no extra request.
- New (P): a read for another record shows no field until it answers. Create waits during that read. Create also waits after a failed read while a filled value cannot show. So a filled value never drops from the create unseen.
- New (P): after such a failed read, a note next to Create names the failure. "Try again" reads the fields once more. "Discard field values" clears the values, so Create always works again.
- It offers the active organisation task fields, then the project custom fields of the chosen project.
- On a team board, before the Project or Operational choice, it offers the organisation fields. A person field then asks for the choice first. Operational work offers the organisation fields only (CF-07).
- The create sends `custom_values` with the filled values only. With no filled value, the body has no `custom_values`.
- A value refusal names the key. It shows next to its field, and the section opens.

### Card display (CF-06, KX-02, packet 091)

- New (P): each card shows the filled values of the fields of `card_fields`, as a list of label and value. An empty value shows nothing, so the card stays compact.
- The server sends each value in full (packet 102). So the card shows three lines of a value at most (`line-clamp`).
- A value of a key that the board does not show is absent.
- A column page carries `card_fields` too. The board takes them, so a `column.changed {fields}` refetch shows the new field.
- Paint speed: the board keeps one `card_fields` list object while its content is the same. So a live column reload renders no unchanged card again.

### Field purges on the server (AC-29 rule 2, spec 065 section f)

- New (P): the `access.changed` payload of a retirement and of a restore also holds `field_id` and `show_on_cards`. `show_on_cards` is the flag at the change. The outbox allows these two keys.
- New (P): `pm.live.field_affected` decides which open views a retirement or a restore affects. The examination adds a pass over the task pages and boards that stay readable. It sends `view.refetch` to an affected view that no other rule refetches.
- A task page is affected by:
  - an organisation field
  - a project custom field of the current project of the task.
- A board is affected only where the field was eligible for card display. Before I3-17 a board has no field filters and no Sort by (spec 065, round 7). So:
  - an organisation field with "show on cards" on affects every project board and every team board
  - a project custom field affects its project board when `project.card_field_keys` holds its key
  - a team board is never affected by a project field.
- A `contributors_only` change names no field. It sends no control frame (AC-25 rule 8).
- New (P): a restore uses the same rule, because the field returns to the same views. A promotion sends no control from the examination. It removes no value, and packet 102 writes its board event.
- The tier, the project and the key come from the examination snapshot. They never change after a retirement.

### Field purges on the client (AC-29 rules 3 to 5)

- The task page already purges values on `view.refetch` and on `task.changed {scope}`, in every tab, over `pm-purge-fields` (packet 086).
- New (P): a purge also closes an open field editor and discards its draft at once. The page notice says so.
- A reload without the edited field closes the editor too, for example after a retirement.
- A write that started before a purge shows no task from its answer (the packet 086 generation). A search that started before a purge offers nobody.
- A board `view.refetch` already removes the board answer at once, drops the queued reloads and aborts the reads in flight (packet 029). So the card values go with it.
- A project move (CF-17) purges through the packet 086 rule. The open field editor closes with it.

## Acceptance criteria

- AC1: The task page lists each field of the task answer with its label, help text and value, after the assignees. An inactive person shows as inactive. Values are plain text. With no field, the section is absent. A reader without the write role gets no Set control.
- AC2: Each of the nine editors sends only its key in `custom_values` with `If-Match`. `field_value_not_valid`, `field_key_not_available`, a revision conflict and a 403 each show next to the editor, and the draft stays. A conflict saves again against the current revision. A number draft becomes a JSON number only when it is a plain decimal that a double holds exactly.
- AC3: The person picker searches with the field and the task, the project or the operational record, page by page. A single field replaces its person. A multiple field offers no 21st person. An inactive stored person shows as inactive and is never offered. A refused search offers nobody.
- AC4: "More fields" is closed by default and reads no field until it opens. It offers organisation fields, then the project fields after the project choice. Operational work offers organisation fields only. The create sends only filled values. Create waits while the fields of the opened section load. A value refusal shows next to its field.
- AC5: Project and team board cards show the filled values of `card_fields` with their labels. A key that the board does not show is absent. A live column reload with equal card fields renders no unchanged card again. A `column.changed {fields}` refetch shows a new card field. A long value shows three lines at most.
- AC6: A board `view.refetch` removes the card values before the reload answers.
- AC7: A field purge closes an open field editor and discards its draft. This holds for a project move frame, a `view.refetch` frame and a purge message of another tab. A write answer or a search answer from before the purge shows nothing. A reload without the edited field closes its editor.
- AC8: A retirement sends `view.refetch` to an open task page and to the boards that showed the field on cards. A team board gets none for a project field. A sortable field with card display off sends no board control. A retired long-text field with card display off sends no frame to any board. A `contributors_only` change sends none.
- AC9: A Playwright test edits a text field on the task page, picks a person and sees the card field on the board.

## Security considerations

- Authorisation: no new route and no new authority. The screens show only the fields of the server answers. The server checks every write and every picker request (AC-25, AC-26 rule 8).
- Input handling: values render as React text nodes, never as HTML (CF-11). Option colours are not used as CSS. The picker text goes through `encodeURIComponent`.
- Data exposure: the picker shows ID, name and team names only (AC-26 rule 9). A refused picker search offers nobody.
- Live events: the new payload keys stay in the internal `access.changed` event. No frame carries a field ID, key, label or value (AC-27 rules 6 and 14). The extended examination sends `view.refetch` only to views that showed the field (AC-29 rule 2). Each frame keeps the check of its topic before send.
- Purges: open editor values and late answers go with a purge, in every tab (AC-29 rules 3 to 5).
- Resource use: the examination adds at most three set-based reads for each examination with a retirement or a restore. The create form reads the field list only after the user opens "More fields".
- Secrets and logs: no change. No new dependency.

## Edge cases

- A stored option ID that the field no longer has shows "(removed option)" on the page (spec 065, packet 086 activity rule).
  - The multi-select editor shows it as a checked "(removed option)" row. The user can clear it.
  - The single-select editor shows it as a "(removed option)" choice. The user can choose "Not set".
  - A save that keeps it sends it. The server then accepts it or refuses it next to the editor.
- A stored number value of another form shows in the number editor as text.
- A stored inactive person shows as inactive in the picker, with a Remove control.
- A checkbox editor saves Yes or No. It does not clear a checkbox value to empty.
- A number with a unit shows the unit after the number.
- A board answer without `card_fields` (an older fixture) shows no card field.
- Two tabs on one task: a purge in one tab closes the editors in both tabs.
- A retirement before the view subscribed sends nothing to that view. Its subscribe snapshot already holds the state after the retirement.

## Test guidance

- AC1, AC2 and AC7 -> `web/src/TaskFields.test.tsx`.
- AC3 -> `web/src/PersonPicker.test.tsx`.
- AC4 -> `web/src/MoreFields.test.tsx`.
- AC5 and AC6 -> `web/src/BoardCardFields.test.tsx`.
- AC8 -> `api/tests/test_field_purge_examination.py`.
- AC9 -> `e2e/tests/task-card-fields.spec.ts`.
- Each test names its AT ID where one applies: AT-55, AT-56, AT-107 or AT-122.

## Decision log

- 2026-12-24: The retirement payload names the field and its "show on cards" flag. The examination reads the tier, the project and the key from its snapshot. The reason is in `log/100-task-card-fields.md`.
- 2026-12-24: A restore uses the retirement rule. A promotion sends no control. Item for the approver.
- 2026-12-24: The field buttons are named "Set" and the label, not "Edit". The browser tests find the task "Edit" button by a name match.
- 2026-12-24: "More fields" reads the field list only after the user opens it.
- 2026-12-24: Cards show only filled values.
