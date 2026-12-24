# Test Plan: field-admin-screens

Path: `docs/test-plans/099-field-admin-screens.md`

## What changed
- Web: the "Fields" admin screen and the "Project fields" section of the project board.
- Web: one field form, the retire, restore and promote Dialogs and the card choices.
- Web: the option palette as theme tokens and Badge variants. The result kind `field-refused` and the `PUT` method in `api.ts`.
- New tests: 2 Vitest files, 1 pytest file and 1 Playwright file. `tests/test_design_tokens.py` registers the new tokens and list classes.

## Acceptance tests (06)
- AT-54 (screen cases): create an organisation field and a project field. The key comes from the server. An edit sends no key.
- AT-57 (screen cases): retire and restore with a confirmation. The stored values stay on the server, so the screen checks the state change only.
- AT-59 (screen cases): the refusals of the active field limits, the option limit and the length limits show next to their controls.
- AT-61 (promotion preview): the preview, the limit and the revision of the preview.

## Acceptance criteria coverage
- AC1: `web/src/AdminFields.test.tsx`:
  - "AT-54: the Fields screen lists the organisation task fields with label, key, type, state and flags"
  - "an administrator finds Fields in the administration navigation"
  - "a non-administrator gets Page not found at /admin/fields, no Fields entry and no field request"
  - "an admin 403 on the field list reports the loss of admin access"
  - `web/src/route.test.ts`: "%s is the field screen" and "%s is not the field screen"
- AC2: `web/src/ProjectFields.test.tsx`:
  - "the section is closed and reads nothing until the owner opens it"
  - "a Contributor who does not own the project gets a message, no form and no field request" (the second guard)
  - "the project owner sees the Project fields control on the board"
  - "an administrator sees the Project fields control with no owner read"
  - "a Contributor who does not own the project sees no Project fields control on the board"
  - "a failed owner read shows no Project fields control"
  - "a Portfolio viewer gets no Project fields control and no owner read"
- AC3, AC4: `AdminFields.test.tsx`:
  - "AT-54: Create sends a text field with the CSRF token and no key, then reloads the list"
  - "AT-54: a %s field has no settings and no required flag (CF-05)", for long text, date, checkbox and URL
  - "AT-54: a select field sends its options in order with palette names only (CSP-01)"
  - "AT-54: a number field sends its decimal places and unit, and a person field its cardinality"
  - "AT-54: Edit sends only the changed attributes with If-Match. Type and saved options stay"
  - "AT-54: a person field keeps its cardinality in an edit (CF-16)"
  - `ProjectFields.test.tsx`: "AT-54: the owner creates a project field. The body names the project and has no Show on cards"
- AC5:
  - `AdminFields.test.tsx`:
    - "AT-59: a create at the active field limit shows the limit next to Create"
    - "AT-59: the refusal of the 101st option names the option limit next to the options"
    - "AT-59: a label over the limit shows the server message next to Label and keeps every character"
    - "AT-59: a help text refusal shows next to Help text"
    - "AT-59: refused option labels and units name the setting that breaks the limit"
    - "a revision conflict on edit asks the administrator to open the field again"
  - `ProjectFields.test.tsx`:
    - "AT-59: the 31st project field shows the project limit next to Create"
    - "a refused project write (an archived project) names the authority rule, and no admin loss is reported"
- AC6:
  - `AdminFields.test.tsx`:
    - "AT-57: Retire asks for confirmation, then sends the retire and reloads"
    - "AT-57: Cancel in the retire Dialog sends nothing and returns the focus to Retire"
    - "AT-57: Restore sends the restore of the retired field"
    - "AT-57, AT-59: a restore at the limit shows the limit in the Dialog and keeps it open"
  - `ProjectFields.test.tsx`: "AT-57: the owner retires and restores a project field"
- AC7: `ProjectFields.test.tsx`:
  - "AT-61: an administrator sees the promotion preview and promotes with the revision of the preview"
  - "AT-61: a promotion at the organisation limit is blocked in the preview"
  - "AT-61: a field change after the preview gives a new preview before the promotion"
  - "AT-61, AT-59: a promotion refused at the organisation limit names the organisation limit"
  - "AT-61: a promotion refused with 403 names the promotion authority, not the project owner rule"
- AC8: `ProjectFields.test.tsx`:
  - "CF-06: Save card fields keeps the earlier choices first, then adds new ones in list order"
  - "CF-06: a refused card key shows next to the card choices"
- AC9: `tests/test_field_option_palette.py`:
  - `test_web_palette_is_the_api_palette_in_order`
  - `test_each_palette_name_has_a_readable_token_pair` (9 cases)
  - `test_each_palette_name_has_a_badge_variant` (9 cases)
  - `test_the_palette_has_no_other_token`
  - `test_the_field_screens_send_no_css`
- AC10: the role and label queries of both Vitest files. `tests/test_design_tokens.py::test_lists_keep_markers_or_role` and `test_ui_components_present_and_themed[badge]`.
- AC11: `e2e/tests/field-admin.spec.ts`:
  - "AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field"
  - "AT-54, AT-61: the owner creates a project field and an administrator promotes it"

## Adversarial cases
- A label of 101 characters keeps every character in the input, and the input has no `maxlength`.
- A 101st option is allowed in the form. Only the server refuses it.
- A click on a disabled Promote at the limit sends no request.
- A project 403 does not report an admin loss, so the admin screens stay open in another tab.
- The organisation fields in the project list answer do not show in the project section.
- A failed owner read on the board shows no "Project fields" control.
- A promotion that passes the preview but meets the limit at the server names the organisation limit.

## Commands
- `npm --prefix web test -- src/AdminFields.test.tsx src/ProjectFields.test.tsx`
- `UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest tests/test_field_option_palette.py tests/test_design_tokens.py -q`
- `make lint`, `make test`, `make security`, `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
