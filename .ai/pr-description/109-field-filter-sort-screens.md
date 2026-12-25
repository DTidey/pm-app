## Summary

- Spec: `docs/specs/109-field-filter-sort-screens.md`
- Test plan: `docs/test-plans/109-field-filter-sort-screens.md`
- PR draft: `.ai/pr-description/109-field-filter-sort-screens.md`
- Build plan row I3-17 of spec 065: the board screens for custom field filters and Sort by, on the API of packet 097 (PM-312 A).
- Both boards offer a filter control for each filterable field and a Sort by entry for each sortable field. A team board offers organisation fields only (CF-13, KX-11, AC-24 rule 7).
- The address and Back to board keep the `cf.` values and the sort. Date and number ranges stay in page memory (DEC-29.5).
- A filter or sort that is no longer available leaves with a notice. A removed sort returns the manual order (AC-29 rule 3, ARCHITECTURE.md 5.3).
- The access examination now sends `view.refetch` to a board that offers a retired field in its filters or Sort by (spec 065 round 7).
- No migration, no new route, no API answer change and no new dependency.

## Changes

- `web/src/boardFieldFilters.ts` (new): the types, the address and request parts, the removal rules, the summary and the page memory form.
- `web/src/BoardFieldFilters.tsx` (new): the controls of the six filterable types. The person filter uses `PersonPicker`.
- `web/src/useBoardFields.ts` (new): the offered fields of a board, with a purge reset and a reread. A failed reread keeps the shown fields (round 4).
- `web/src/useBoardFieldControls.tsx` (new, round 3): the custom field part of `BoardScreen`, moved out with no change of behaviour.
- Round 3: `FieldFilter`, `useBoardFields`, `SortControl` and `useLiveBoard` split into smaller functions (AGENTS.md, functions of 50 lines or fewer).
- `web/src/boardFieldUpkeep.ts` (new): the removal of an unavailable filter or sort after a field notice, a 422, an `invalid_reference` or a new field list.
- `web/src/boardSort.ts`, `boardFilters.ts`: the `cf.` sort, values, ranges and summary.
- `web/src/SortControl.tsx`: the "Custom fields" group and the empty values notice.
- `web/src/BoardFilterBar.tsx`, `Board.tsx`: the field controls, the purge and the range memory.
- `web/src/useLiveBoard.ts`: a `column.changed {fields}` frame reads the offered fields again.
- `web/src/boardApi.ts`: the `field_notice` type. `web/src/styles/index.css`: the phone width rule.
- `api/src/pm/live/field_affected.py`: every type except long text is eligible on a board that offers the field.
- Tests: `web/src/BoardFieldFilters.test.tsx`, `web/src/boardFieldFilters.test.ts`, `api/tests/test_field_purge_examination.py`, `e2e/tests/field-filter-sort.spec.ts` with its Playwright project. `web/src/testSupport.ts` answers the field read by default. `BoardDrop.test.tsx` and `BoardLive.test.tsx` leave the field read out of their request lists.

## Acceptance criteria

- [x] AC1: Each of the six filterable types has its control on the project board. The request holds the `cf.` values and the range bounds. The address holds the values and never a range. Text, long-text and URL fields have no filter control.
- [x] AC2: Sort by offers the five standard options and every sortable field of the board, also the person field and fields that are not on cards. Long text and multi-select are absent. A custom field sort goes to the API and the address, and the notice says that empty values come last.
- [x] AC3: A team board offers organisation fields only, in the filters and in Sort by. A project field key in a team board address leaves with a notice. The team board person filter searches as for a new operational task.
- [x] AC4: The address, the request and the return state use the API encoding. A return restores the values, the sort and the ranges. A new visit restores the values and the sort but no range.
- [x] AC5: Each of these causes removes only the affected filter or sort, with a notice. The board then loads, and no blank board stays.
  - a field notice
  - a 422 refusal of a filter or of the sort
  - an `invalid_reference` of a removed option
  - a malformed `cf.` parameter in the address
  - a malformed `cf.` sort in the address, that is a key outside the key form or a bad direction. The board shows the manual order.
- [x] AC6: At 10 custom field filters, the other field controls are disabled with a note.
- [x] AC7: After `view.refetch`, the board drops the offered fields at once. After the reload, a removed field loses its options, its selected filter value and its sort. A removed sort returns the manual order with a notice. A `column.changed {fields}` frame reads the offered fields again once.
- [x] AC8: The new controls are labelled native controls that work with the keyboard alone (AT-31.1). After a range applies, the focus stays in the range form. At 375 CSS px, the page has no horizontal scroll and the axe scan passes.
- [x] AC9: A retired sortable or filterable field with "show on cards" off sends `view.refetch` to the boards that offer it. A retired long-text field with "show on cards" off still sends none to a board. A team board never gets one for a project field.
- [x] AC10: A Playwright journey on each board filters by a custom field and sorts by a custom field with the keyboard.

## Tests

- Vitest: 27 new tests.
  - `BoardFieldFilters.test.tsx` (19): the six controls, Sort by, the team board rule and the address and return round trip.
  - It also covers each removal source, the 10-filter limit, the live purge, the fields frame and the keyboard controls.
  - Round 2 adds four cases of a malformed `cf.` sort in the address and the focus of a range apply.
  - `boardFieldFilters.test.ts` (8): parsing, the canonical address, the range rule, malformed input and the limit.
  - It also covers the board kind rule, the removal rules, the summary and the page memory.
- pytest: `api/tests/test_field_purge_examination.py` has two changed tests and two new tests for the I3-17 eligibility rule.
- Playwright: `field-filter-sort` runs one journey on the project board and one on the team board, by keyboard, with a phone check and an axe scan.

## Security review

- No new route and no new authority. The server checks every filter, sort, field read and picker search. The screen only hides choices.
- The address and the return state hold keys and IDs only. Ranges stay in page memory, which sign-out and an account switch drop (DEC-29.5, AC-29 rule 10).
- Labels, options and names render as React text. Address values pass the key form and length bounds before a request.
- After a purge, the offered fields drop at once, and the summary names no field (AC-29 rule 3).
- The examination sends more `view.refetch` frames to boards. A frame holds no field data (AC-27 rule 6).

## Items for the approver

- Ranges stay in page memory, not in the address. Spec 065 section f states this as C (DEC-29.5, AC-29 rule 10). The brief asks for the `cf.` parameters in the address. The values follow the brief.
- The access examination change in `api/src/pm/live/field_affected.py` is server code. Spec 065 round 7 ties it to I3-17, and the brief names its test. No HTTP answer changes.
- A `contributors_only` change removes no filter or sort. AC-25 rule 8 gives the mark no read effect on task fields, and the server sends no control for it.
- The person filter uses the picker rule of packets 094 and 102. A reader without edit or create authority cannot choose people for the filter.
- The checkbox filter offers Any value, Yes or No, not both values together.

## Not in this PR (Follow-ups)

- A 422 refusal of a `cf.` filter or sort shows the "could not be loaded" alert for one render. Then the upkeep removes the filter or sort and the board loads.
- No Vitest covers the field purge after a lost access (`notes.denied` or `subscription.closed`). The `view.refetch` path has a test.
- The board checks `invalid_reference` against the field list only when the answer arrives. A field list that loads first is not checked again against a later `invalid_reference`. I3-19 (CF-10 conversion) makes this case reachable.
- A checkbox filter with both values in the address shows "Any value" while the filter is active. Only Clear filters clears it.
- `PersonPicker` renders a `role="status"` region for each person field, next to the board notice.
- No test covers the live purge of a person filter or a person sort.
- The 375 px scroll check and the axe scan in Playwright cover the team board only.

- I3-19 (CF-10 conversion): a type change can change the board eligibility rule. That packet must check `_shows()`.
- A new field without "show on cards" sends no frame, so an open board shows it after Refresh or the next visit.
- The catalogue rerun of AT-61, AT-97 and AT-99 (I3-21).

## Checks

Round 4, after the merge of `origin/main` (`b62ef58`) and the field refresh fix:

- `make lint`: pass.
- `make test`: pass. pytest 5225 passed. Vitest 74 files and 1527 tests passed. The build and the no-eval check pass.
- `make security`: pass (Bandit, pip-audit, npm audit in `web/` and `e2e/`).
- `make changelog-check`: pass.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 142 passed, also `field-filter-sort`.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): pass.
- `git merge-tree --write-tree origin/main HEAD`: no conflict.
