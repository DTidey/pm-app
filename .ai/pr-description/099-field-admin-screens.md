## Summary
- Spec: `docs/specs/099-field-admin-screens.md`
- Test plan: `docs/test-plans/099-field-admin-screens.md`
- PR draft path: `.ai/pr-description/099-field-admin-screens.md`
- Requirements covered: 01 section 6.1 (Administration), DEC-15, CF-01, CF-04, CF-06, CF-09, CF-11, CF-14, CF-16 (C part), DEC-28.1, AC-23, AC-24, CSP-01 and KX-09 (all C).
- Build packet I3-14 of `docs/specs/065-increment-3-design.md`, section f, "Administration screens".
- Behaviour change:
  - "Fields" in the administration navigation, at `/admin/fields`, for the organisation task fields.
  - "Project fields" on the project board, for the project owner and administrators, with the card field choices.
  - One field form for both tiers, and retire, restore and promote with a confirmation Dialog.

## Changes
- Web, new:
  - `web/src/AdminFields.tsx` (screen) and `ProjectFields.tsx` (board section).
  - `web/src/FieldManager.tsx`, `FieldTable.tsx`, `FieldForm.tsx`, `FieldTypeSettings.tsx`, `FieldOptions.tsx`, `FieldFlagControls.tsx`, `FieldActionDialog.tsx` and `CardFieldsForm.tsx`.
  - `web/src/fieldsApi.ts`, `fieldDraft.ts`, `fieldLabels.ts` and `fieldMessages.ts`.
- Web, changed:
  - `web/src/route.ts`, `AdminNav.tsx` and `App.tsx`: the route `admin-fields`, administrators only.
  - `web/src/Board.tsx` and `useFieldAuthority.ts` (new): the closed "Project fields" section for the project owner and administrators. A Contributor's board reads the owner once through the existing project read.
  - `web/src/api.ts`: the result kind `field-refused` for the four 422 problem types of the field routes, and the method `PUT`.
  - `web/src/styles/theme.css` and `components/ui/badge.tsx`: nine option colour token pairs and Badge variants.
- Existing tests: `testSupport.ts` answers an unstubbed project read with the test owner. Seven tests that pin the board request sequence now count the owner read: `AppLive.test.tsx` (3 cases), `BoardDrop.test.tsx`, `BoardLive.test.tsx`, `TaskForm.test.tsx` and `TaskFormAssignees.test.tsx`.
- Tests: `web/src/route.test.ts` (the field route), `web/src/AdminFields.test.tsx`, `web/src/ProjectFields.test.tsx`, `web/src/fieldTestSupport.ts`, `tests/test_field_option_palette.py` and `e2e/tests/field-admin.spec.ts` with its project in `e2e/playwright.config.ts`. `tests/test_design_tokens.py` registers the new tokens and list classes.
- The packet files: spec, test plan, this draft, `docs/changelog/unreleased/099-field-admin-screens.md` and `log/099-field-admin-screens.md`.
- No API change, no migration, no new dependency, no change to a requirement, the register or spec 065.

## Tests
- [x] AC1: The administration navigation has "Fields" (`/admin/fields`). The screen lists the active and the retired organisation task fields with label, key, type, state and flags. A user who is not an administrator gets "Page not found", no "Fields" entry and no field request.
- [x] AC2: The project board shows a closed "Project fields" section to the project owner and to service administrators only. Other Contributors and Portfolio viewers see no control. Opening it lists the active and retired project fields of the project. The section keeps its owner check as a second guard.
- [x] AC3: One field form serves both tiers. It sets the label, type, help text, options with a palette colour, number decimal places and unit, person cardinality and flags. The type and the cardinality are fixed in an edit. A saved option has no Remove control. "Show on cards" is offered for organisation fields only.
- [x] AC4: Create sends the packet 084 body with no key. Edit sends only the changed attributes with `If-Match`. Each save reloads the list.
- [x] AC5: Each refusal shows next to its control with `aria-describedby`, and the value stays as typed. This covers label, help text, option count, option label, unit, the active field limit, a revision conflict and a 403.
- [x] AC6: Retire and restore open a confirmation Dialog. Cancel sends nothing and returns the focus. A restore at the limit shows the limit in the Dialog.
- [x] AC7: An administrator promotes a project field from a Dialog with the server preview. It shows the statement, the label, the options and the count of active organisation fields. At the limit, Promote is disabled. The request sends the preview revision. A revision conflict loads a new preview. A refusal names the organisation limit and the promotion authority.
- [x] AC8: The owner or an administrator saves the card choices. Earlier choices keep their order, and new ones follow in list order. A refused key shows next to the choices.
- [x] AC9: The UI sends one of the nine API palette names only. Each name has a theme token pair with 4.5:1 or more and a Badge variant. The field screen sources hold no inline style and no colour value.
- [x] AC10: Every control has a label. Row actions name their field. Tables sit in the KX-09 scroll box. Lists keep `role="list"`.
- [x] AC11: Playwright: an administrator creates, edits, retires and restores an organisation field. The owner creates a project field, and an administrator promotes it. The page reports no CSP violation.

Security review disposition: no server change. The server decides every request. Admin requests go through the packet 018 gate. User text renders as text, and colours are palette names (CSP-01). No new package.

## Items for the approver
- The nine palette colours are new theme tokens. Each pair has 4.5:1 or more. Please check the hues against the Studio look.
- "Contributors only" and "Show in summary" are in the form for task fields, because CF-04 lets the defining authority set them. "Contributors only" has no read effect on task fields (AC-25 rule 8).

## Not in this PR (Follow-ups)
- Field values on the task page and on cards (I3-15). Board filters and the sort screen (I3-17).
- Convert, remove option, the CF-10 pending state and "Applying the change" (I3-19).
- A display order control. The routes accept `display_order`, but spec 065 does not name it for this screen.

## Checks
Final run of round 2, on 2026-12-24, with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`:
- `make lint`: pass. Ruff, mypy, import-linter, tsc and ESLint report no error.
- `make test`: pass. Pytest: 5079 passed. Vitest: 65 files, 1405 passed and 4 expected failures. The web build and the no-eval check pass.
- `make security`: pass. Bandit, pip-audit and both npm audits report no vulnerability.
- `make changelog-check`: pass. 33 fragment files and the Unreleased section pass.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 122 passed and 11 skipped. Both `field-admin` journeys pass. The cleanup leaves nothing of the run.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): pass.
