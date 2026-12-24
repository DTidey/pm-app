## Summary

- Spec: `docs/specs/100-task-card-fields.md`
- Test plan: `docs/test-plans/100-task-card-fields.md`
- PR draft: `.ai/pr-description/100-task-card-fields.md`
- Build plan row I3-15 of spec 065: the custom field screens of tasks, on the API of packets 086, 094, 097 and 102.
- The task page shows and edits every field of the task. The person picker chooses people. The create form has "More fields". Board cards show the fields on cards.
- A field retirement or restore sends `view.refetch` only to the views that showed the field (AC-29 rule 2). A purge also closes an open field editor.
- No migration, no new route and no new dependency.

## Changes

- `web/src/TaskFields.tsx` (new): the "Fields" section of the task page and its one-field editor form, with the refusals of packet 086.
- `web/src/FieldEditor.tsx` (new): the editor control of each of the nine types.
- `web/src/PersonPicker.tsx` and `web/src/peopleApi.ts` (new): the person picker and the people search route.
- `web/src/customFields.ts` (new): display text, drafts and the values of `custom_values`.
- `web/src/MoreFields.tsx` (new) and `web/src/TaskForm.tsx`: "More fields" in the create form.
- `web/src/BoardCard.tsx`, `BoardColumn.tsx`, `Board.tsx` and `useBoard.ts`: card display, one stable card field list, and the card fields of a column page.
- `web/src/api.ts`: a 422 field problem keeps its `key`. `field_value_not_valid` is a known field problem.
- `web/src/taskApi.ts`, `web/src/boardApi.ts`: the types of `custom_values`, `card_fields` and `card_values`.
- `web/src/TaskDetail.tsx`: the section after the assignees. `web/src/styles/index.css`: the card and section styles.
- `api/src/pm/live/field_affected.py` (new) and `api/src/pm/live/access.py`: the field pass of the examination.
- `api/src/pm/modules/fields/service.py` and `api/src/pm/live/outbox.py`: the retirement and restore payload holds `field_id` and `show_on_cards`.
- Tests: `web/src/TaskFields.test.tsx`, `PersonPicker.test.tsx`, `MoreFields.test.tsx`, `BoardCardFields.test.tsx`, `api/tests/test_field_purge_examination.py` and `e2e/tests/task-card-fields.spec.ts` with its Playwright project.

## Acceptance criteria

- [x] AC1: The task page lists each field of the task answer with its label, help text and value, after the assignees. An inactive person shows as inactive. Values are plain text. With no field, the section is absent. A reader without the write role gets no Set control.
- [x] AC2: Each of the nine editors sends only its key in `custom_values` with `If-Match`. `field_value_not_valid`, `field_key_not_available`, a revision conflict and a 403 each show next to the editor, and the draft stays. A conflict saves again against the current revision. A number draft becomes a JSON number only when it is a plain decimal that a double holds exactly.
- [x] AC3: The person picker searches with the field and the task, the project or the operational record, page by page. A single field replaces its person. A multiple field offers no 21st person. An inactive stored person shows as inactive and is never offered. A refused search offers nobody.
- [x] AC4: "More fields" is closed by default and reads no field until it opens. It offers organisation fields, then the project fields after the project choice. Operational work offers organisation fields only. The create sends only filled values. Create waits while the fields of the opened section load. A value refusal shows next to its field.
- [x] AC5: Project and team board cards show the filled values of `card_fields` with their labels. A key that the board does not show is absent. A live column reload with equal card fields renders no unchanged card again. A `column.changed {fields}` refetch shows a new card field. A long value shows three lines at most.
- [x] AC6: A board `view.refetch` removes the card values before the reload answers.
- [x] AC7: A field purge closes an open field editor and discards its draft. This holds for a project move frame, a `view.refetch` frame and a purge message of another tab. A write answer or a search answer from before the purge shows nothing. A reload without the edited field closes its editor.
- [x] AC8: A retirement sends `view.refetch` to an open task page and to the boards that showed the field on cards. A team board gets none for a project field. A sortable field with card display off sends no board control. A retired long-text field with card display off sends no frame to any board. A `contributors_only` change sends none.
- [x] AC9: A Playwright test edits a text field on the task page, picks a person and sees the card field on the board.

## Tests

- Vitest: 59 new tests in five files.
  - `TaskFields.test.tsx`: the nine editors and each refusal. Also the direct purge, a write answer after a purge, a reload without the field and three live purge paths. The paths are a project move frame, a `view.refetch` frame and a purge message of another tab.
  - `PersonPicker.test.tsx`: search, pages, single and multiple, the 20-person limit, inactive people, a refused search and a stale answer.
  - `MoreFields.test.tsx`: the closed section, both tiers, a refusal, the team board choice, a failed read, and the hold of Create during a project change.
  - `BoardCardFields.test.tsx`: card display on both boards, the paint rule, a card field change and a board `view.refetch`.
  - `customFields.test.ts`: the number rule, with hex, binary, octal and long decimals.
- pytest: 8 new tests in `api/tests/test_field_purge_examination.py`. They cover the examination cases of spec 065 and three adversarial cases.
- Playwright: `task-card-fields` edits fields on a task page, picks a person and checks a card field.

## Security review

- No new route and no new authority. The server checks every write and every picker search (AC-25, AC-26 rule 8).
- Values render as text, never as HTML (CF-11).
- The new payload keys stay in the internal `access.changed` event. No frame carries a field ID, key, label or value (AC-27 rules 6 and 14).
- `view.refetch` goes only to the views that showed the field (AC-29 rule 2). Open editor values and late answers go with a purge (AC-29 rules 3 to 5).

## Items for the approver

- The `access.changed` payload of a retirement and a restore now holds `field_id` and `show_on_cards`. The event stays internal. The reason is in `log/100-task-card-fields.md`.
- A restore sends `view.refetch` with the retirement rule. A promotion sends no control from the examination. Spec 065 names only the retirement.
- Cards show only filled values. An empty field shows nothing on a card. The task page shows "Not set".
- A stored removed option shows as "(removed option)" in the editor, and the user can clear it. A save that keeps it sends it, and the server decides.
- After a failed field read with a filled value, Create waits. "Try again" and "Discard field values" next to Create lead back to a working Create.
- A long card value shows three lines at most. The server sends each value in full, so the clamp is CSS only.
- The checkbox editor saves Yes or No. It cannot clear a stored checkbox value to empty.
- The field buttons are named "Set" and the label, not "Edit", because the browser tests find the task "Edit" button by a name match.
- "More fields" reads the field list only after the user opens it.

## Not in this PR (Follow-ups)

- I3-17: board filters and Sort by. The eligibility rule of the examination then also counts filterable and sortable fields. The test `test_sortable_field_off_cards_sends_no_board_control` must then change to expect a control.
- I3-19: CF-10 conversion and its pending state on screen.
- A clear control for a checkbox value, if the approver wants one.
- Create form drafts after a field purge. This packet closes only the task page editor. The server refuses a retired key with `field_key_not_available` next to the field.
- The time margin of the lint-config test (`web/scripts/eslint-config.test.mjs`), which is outside this packet.

## Checks

Round 3 ran these checks on the final code.

- `make lint`: passed.
- `make test`: passed. pytest passed 5147 tests. Vitest passed 1473 tests, and 4 failed as expected. The build and the no-eval check passed.
- The full Vitest run of round 3 (`npm --prefix web test`): the 1-minute load was 2.63 at the start. The run passed: 1473 passed and 4 expected fail.
- `make security`: passed.
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`, first run: 123 passed, 1 failed and 11 skipped.
  - The failed test was `AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board`. The drag sent no move request within 90 seconds.
  - Round 3 changes no board or drag code, and the test passed in rounds 1 and 2.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`, second run: 124 passed and 11 skipped (11.6 minutes), with `task-card-fields`.
- `.github/scripts/validate_pr.py` with a local event (base `origin/main`, head `HEAD`): passed.
