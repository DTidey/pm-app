# Field administration screens

**Spec file:** `docs/specs/099-field-admin-screens.md`  
**Spec slug:** field-admin-screens  
**Status:** In Progress  
**Owner:** Hermes (Claude)  
**Date:** 2026-12-24

## Problem statement
- Packets 084, 086 and 094 added the field definition routes. No screen uses them yet.
- An administrator cannot define organisation task fields from the application (01 section 6.1, DEC-15).
- A project owner cannot define the project custom fields of their project or choose the fields on its board cards (CF-01, CF-06).
- Goal: build packet I3-14 of `docs/specs/065-increment-3-design.md`, section f, "Administration screens".
- The screens follow the rules of section f: "Definitions: routes and authority", "Limits", "Retire and restore", "Promotion" and "Person fields and the picker".

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| 01 section 6.1, Administration | C | `docs/requirements/01-work-management.md` | The application screen for organisation field definitions. No framework administration site |
| DEC-15 | C | `docs/requirements/07-decision-register.md` | The screens are part of the application |
| CF-01 | C | `docs/requirements/01-work-management.md` | Organisation fields for administrators. Project custom fields for the project owner or an administrator |
| CF-04 | C | `docs/requirements/01-work-management.md` | The form sets the label, type, help text, type settings and the display and disclosure flags. The key comes from the server |
| CF-06 | C | `docs/requirements/01-work-management.md` | "Show on cards" for organisation task fields. The project chooses its card fields |
| CF-09 | C | `docs/requirements/01-work-management.md` | Retire and restore with a confirmation. The stored values stay. Labels change at any time |
| CF-11 | C | `docs/requirements/01-work-management.md` | Each limit refusal shows next to its control. The screen never cuts a value |
| CF-14 | C | `docs/requirements/01-work-management.md` | An administrator promotes a project field after the server preview |
| CF-16 | C / P | `docs/requirements/01-work-management.md` | The person cardinality, single or multiple, is set on create. The screen does not change it |
| DEC-28.1 | C | `docs/requirements/07-decision-register.md` | Unchanged. A promotion keeps the key and the stored values. The preview says so |
| AC-23, AC-24 | C | `docs/requirements/03-access-control.md` | The screens follow the server answers. Organisation fields through the admin request gate. Project fields for the owner and administrators |
| CSP-01 | C | `docs/ARCHITECTURE.md` | Option colours are palette names. The screens add no inline style and no free CSS |
| KX-09 | C | `docs/requirements/01-work-management.md` | The tables scroll in their own box on a phone. Every control works by tap and keyboard |

Acceptance tests (06): AT-54, AT-57 and AT-59 (screen cases) and AT-61 (promotion preview), as the spec 065 build plan row I3-14 names them.

## Scope
In scope:
- "Fields" in the administration navigation, route `/admin/fields`.
- "Project fields" on the project board.
- One field form for both tiers. Retire, restore and promote with a confirmation Dialog.
- The project card choices (`PUT /api/v1/projects/{project_id}/card-fields`).
- The option palette as theme tokens and Badge variants.
- Vitest, pytest and Playwright tests.

Out of scope / non-goals:
- Field values on the task page and on cards (I3-15). Board filters and the sort screen (I3-17).
- Convert, remove option, the CF-10 pending state and "Applying the change" (I3-19).
- The display order control. The routes accept it, but spec 065 does not name it for this screen.
- Any API change, any migration, any new dependency, any change to the requirements, the register or spec 065.

## Assumptions
- The palette is the `OptionColour` enum of packet 084: grey, red, orange, yellow, green, teal, blue, purple and pink. The theme had no tokens for it, so this packet adds one text token and one soft token for each name.
- The project board answer does not name the project owner. The existing project read `GET /api/v1/projects/{id}` names it, so the packet needs no API change.
- A Contributor's project board reads the owner once on mount. An administrator needs no read. A Portfolio viewer gets no read.
- The read is a display hint. The server decides every field request, and the section keeps its own owner check as a second guard.
- "Required when created" never applies to tasks (CF-05, DEC-52.11). The form does not offer it.
- `field_settings_not_valid` names no setting. The form knows what it sent, so it names the option count, the option label or the unit that breaks a limit of packet 084.

## Proposed behavior / API

### Public interface
- New: `web/src/AdminFields.tsx`, `ProjectFields.tsx`, `FieldManager.tsx`, `FieldTable.tsx`, `FieldForm.tsx`, `FieldTypeSettings.tsx`, `FieldOptions.tsx`, `FieldFlagControls.tsx`, `FieldActionDialog.tsx`, `CardFieldsForm.tsx`, `fieldsApi.ts`, `fieldDraft.ts`, `fieldLabels.ts` and `fieldMessages.ts`.
- New in round 2: `web/src/useFieldAuthority.ts`, the owner check of the board.
- Changed: `route.ts` (route `admin-fields`), `AdminNav.tsx`, `App.tsx`, `Board.tsx`, `api.ts`, `components/ui/badge.tsx` and `styles/theme.css`.
- Test support: `testSupport.ts` answers an unstubbed project read with the test owner. Seven existing tests that pin the board request sequence count the owner read.
- `api.ts`: the result kind `field-refused` for the 422 problem bodies of the field routes, and the request method `PUT`.

### Inputs / outputs
- The admin screen sends every request through `adminRequest()`. A 401 or 403 closes the admin screens, as on the other admin screens.
- The project section sends through `requestJson()`. A 403 shows the authority rule and closes nothing.
- Create: `POST /api/v1/fields` with `record_type: "task"`, the project ID for a project field, the label, the help text, the type, the settings and the flags.
- Edit: `PATCH /api/v1/fields/{id}` with `If-Match` and the changed attributes only.
- Retire, restore: `POST .../retire`, `POST .../restore`.
- Promote: `GET .../promotion`, then `POST .../promote` with `If-Match` of the preview revision.
- Card choices: `PUT /api/v1/projects/{id}/card-fields` with the keys.

### Error handling
- A FastAPI `detail` item shows under the control of its `loc`: label, help text or type. Other items show at the top of the form.
- `422 field_settings_not_valid` and `option_removal_not_allowed` show under the settings of the type.
- `409 field_limit_reached` shows next to Create, or in the restore or promotion Dialog.
- `409 revision_conflict` asks the user to open the field again. In the promotion Dialog it loads a new preview.
- `422 field_key_not_available` shows next to the card choices.

## Acceptance criteria
- AC1: The administration navigation has "Fields" (`/admin/fields`). The screen lists the active and the retired organisation task fields with label, key, type, state and flags. A user who is not an administrator gets "Page not found", no "Fields" entry and no field request.
- AC2: The project board shows a closed "Project fields" section to the project owner and to service administrators only. Other Contributors and Portfolio viewers see no control. Opening it lists the active and retired project fields of the project. The section keeps its owner check as a second guard.
- AC3: One field form serves both tiers. It sets the label, type, help text, options with a palette colour, number decimal places and unit, person cardinality and flags. The type and the cardinality are fixed in an edit. A saved option has no Remove control. "Show on cards" is offered for organisation fields only.
- AC4: Create sends the packet 084 body with no key. Edit sends only the changed attributes with `If-Match`. Each save reloads the list.
- AC5: Each refusal shows next to its control with `aria-describedby`, and the value stays as typed. This covers label, help text, option count, option label, unit, the active field limit, a revision conflict and a 403.
- AC6: Retire and restore open a confirmation Dialog. Cancel sends nothing and returns the focus. A restore at the limit shows the limit in the Dialog.
- AC7: An administrator promotes a project field from a Dialog with the server preview. It shows the statement, the label, the options and the count of active organisation fields. At the limit, Promote is disabled. The request sends the preview revision. A revision conflict loads a new preview. A refusal names the organisation limit and the promotion authority.
- AC8: The owner or an administrator saves the card choices. Earlier choices keep their order, and new ones follow in list order. A refused key shows next to the choices.
- AC9: The UI sends one of the nine API palette names only. Each name has a theme token pair with 4.5:1 or more and a Badge variant. The field screen sources hold no inline style and no colour value.
- AC10: Every control has a label. Row actions name their field. Tables sit in the KX-09 scroll box. Lists keep `role="list"`.
- AC11: Playwright: an administrator creates, edits, retires and restores an organisation field. The owner creates a project field, and an administrator promotes it. The page reports no CSP violation.

## Security considerations
- Auth/authz impact: none on the server. The screens show controls by role, but the server decides every request (AC-23, AC-24). Admin requests go through the packet 018 gate, so a 403 closes the admin screens at once.
- Input handling or injection risk: labels, help text and option labels render as React text. No `dangerouslySetInnerHTML`. Colours are palette names, never CSS (CSP-01).
- Secrets or credential handling: none. Writes send the session CSRF token, as before.
- Data exposure or privacy impact: the project section reads the project owner ID only after a user opens it. The project read is the existing packet 012 read, open to every project reader.
- File system access impact: none.
- Network or external service impact: no new route. The existing packet 084 routes only.
- Dependency or supply-chain impact: no new package.
- Security notes for reviewers/testers: check that a non-administrator gets no field request on `/admin/fields`, and that a project 403 does not report an admin loss.

## Edge cases
- A label longer than 100 characters stays in the input. The server message shows under it.
- A 101st option shows the option limit. The form does not stop the user from adding it.
- A promotion preview at the limit disables Promote, and a click sends nothing.
- A promoted field leaves the project list after the reload, and shows on the admin list.
- A Contributor who is not the owner sees no "Project fields" control. A failed owner read also shows no control.
- A promotion at the organisation limit names the organisation limit of 50, not the project limit.

## Test guidance
- AC1 -> `web/src/AdminFields.test.tsx`: the list, the navigation and the access tests.
- AC2 -> `web/src/ProjectFields.test.tsx`: the closed section, the second guard and the board tests of each role.
- AC3, AC4 -> `AdminFields.test.tsx` and `ProjectFields.test.tsx`: the create test of each type and the edit tests.
- AC5 -> the AT-59 tests and the conflict and 403 tests.
- AC6 -> the AT-57 tests.
- AC7 -> the AT-61 tests in `ProjectFields.test.tsx`.
- AC8 -> the CF-06 tests in `ProjectFields.test.tsx`.
- AC9 -> `tests/test_field_option_palette.py` and the select test.
- AC10 -> the role and label queries of the Vitest tests, `tests/test_design_tokens.py`.
- AC11 -> `e2e/tests/field-admin.spec.ts`.

## Decision log
- 2026-12-24: "Project fields" is a closed section that reads nothing until it opens.
- 2026-12-24 (round 2): the board shows the section only to the owner and administrators. The owner comes from the existing project read, once on mount.
- 2026-12-24 (round 2): a promotion refusal uses the organisation limit and its own authority text, because the server checks the organisation set (CF-11, CF-14).
- 2026-12-24: the palette gets nine token pairs in `theme.css` and nine Badge variants. The theme had no tokens for these names.
- 2026-12-24: `api.ts` gets the result kind `field-refused` for the four 422 problem types of the field routes only. Other 422 problem bodies keep the result `failed`.
