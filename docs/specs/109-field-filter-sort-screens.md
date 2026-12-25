# Add custom field filters and sort to the board screens

**Spec file:** `docs/specs/109-field-filter-sort-screens.md`  
**Spec slug:** field-filter-sort-screens  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-24

## Problem statement

- Packet 097 (I3-16) lets the board API filter and sort by custom fields. The board screens do not offer these filters and sorts yet.
- This packet is the build packet I3-17 of `docs/specs/065-increment-3-design.md`, "Board field filters and sort screen". DEC-52.16 approves that design and its build plan. David asked for it in PM-312 (answer A).
- Goal: both board screens offer the custom field filters and Sort by. The address, the return state, the purges and the phone layout follow spec 065 section a, "Filters (KX-03, DEC-44.9)" and "Sort by (KX-11)", and section f.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-13 | C | `docs/requirements/01-work-management.md` | Filter controls for single-select, multi-select, person, checkbox, date range and number range. A project board also offers its project fields |
| CF-15 | C | `docs/requirements/01-work-management.md` | Sort by offers text, URL, number, date, checkbox, single-select and person fields. Not long text or multi-select. The notice says that empty values come last |
| DEC-27 | C | `docs/requirements/07-decision-register.md` | The person sort is offered. Fields that are not on cards are offered |
| KX-03 | C | `docs/requirements/01-work-management.md` | Options of one field combine with OR, different fields with AND |
| KX-07 | C | `docs/requirements/01-work-management.md` | The return state holds the `cf.` values and the sort. The ranges come back from page memory on a return |
| KX-10, KX-11 | C | `docs/requirements/01-work-management.md` | A team board offers organisation fields only. A project board also offers its project fields. A sorted board has no reorder |
| AC-24 rule 7 | C | `docs/requirements/03-access-control.md` | A team board never offers a project custom field |
| AC-26 rule 8 | C | `docs/requirements/03-access-control.md` | The person filter uses the picker of packets 094 and 102 |
| AC-29 rules 2 and 3 | C | `docs/requirements/03-access-control.md` | A purge removes the field options, a selected filter value and a sort by a removed field. The access examination counts filters and Sort by from I3-17 on |
| DEC-29.5, AC-29 rule 10 | C | `docs/requirements/03-access-control.md` | The page address holds keys, option IDs, user IDs and `true` or `false` only. Ranges stay in page memory |
| ARCHITECTURE.md 5.3 | P | `docs/ARCHITECTURE.md` | A retired or unavailable field in the address falls back with a notice. A removed sort returns the manual order with a notice |
| Decision 13 | P | `docs/specs/065-increment-3-design.md` | At most 10 custom field filters |
| KX-09 | C | `docs/requirements/01-work-management.md` | The new controls fit a phone of 375 CSS px |
| AT-61, AT-97, AT-99, AT-107, AT-31.1 | C | `docs/requirements/06-delivery-and-acceptance.md`, `docs/requirements/03-access-control.md` | The screen cases named in the test plan |

## Scope

In scope:

- The custom field filter controls in `BoardFilterBar` and the custom field options in `SortControl`, on both boards.
- The `cf.` part of the page address, of the API request and of the KX-07 return state. The range part of the page memory.
- The removal of an unavailable filter or sort, with a notice, after a field notice, a refusal, a changed field list or a purge.
- The reread of the offered fields after a `column.changed {fields}` frame.
- The board eligibility rule of the access examination in `api/src/pm/live/field_affected.py`. Spec 065 says that it changes with I3-17.
- Vitest, pytest and Playwright tests.

Out of scope:

- Any change to the board API, a route, a migration or a dependency.
- CF-10 conversion (I3-19), FIX-01 and FIX-02 data (I3-20) and the catalogue (I3-21).
- Report filters (Increment 5) and flags in AT-99 (Increment 5).

## Assumptions

- The field list is `GET /api/v1/fields?record_type=task&state=active`. A project board adds `project_id`. The answer holds active fields that the actor reads. A team board keeps the organisation fields of the answer only.
- The person filter searches with the picker route of packets 094 and 102. A project board names its project. A team board searches as for a new operational task. A reader without that authority gets the picker refusal, so that reader cannot choose people for the filter.
- A `contributors_only` change has no read effect on task fields (AC-25 rule 8). It removes no filter and no sort, and the server sends no control frame for it (spec 065 section f).
- The checkbox filter offers Any value, Yes or No. Packet 097 matches the stored value only.

## Proposed behavior / API

### Public interface

- `web/src/boardFieldFilters.ts` (new): the types, the address and request parts, the removal rules, the summary and the page memory form of the custom field filters.
- `web/src/BoardFieldFilters.tsx` (new): one filter control for each filterable field.
- `web/src/useBoardFields.ts` (new): the offered fields of a board.
- `web/src/useBoardFieldControls.tsx` (new, round 3): the custom field part of the board screen. It holds the offered fields, the names and the field round, and it runs the upkeep.
- `web/src/boardFieldUpkeep.ts` (new): the removal of an unavailable filter or sort, with a notice.
- `web/src/boardSort.ts`, `boardFilters.ts`, `SortControl.tsx`, `BoardFilterBar.tsx`, `Board.tsx`, `useLiveBoard.ts` and `boardApi.ts`: the integration.
- `api/src/pm/live/field_affected.py`: the board eligibility rule.

### Inputs / outputs

- Address: `cf.<key>` repeats for each option ID, user ID, or `true` and `false`. `sort=cf.<key>` with `dir`. The address never holds a range.
- API request: the address part, then `cf.<key>.from` and `cf.<key>.to` for each range.
- Return state: the address query, as for the standard filters (packet 024). The ranges come back from page memory on a return, with the text.
- Notices, in the board status line:
  - "A custom field filter is not available and was removed."
  - "The sort field is not available. The board shows the manual order."
  - "The board refused a custom field filter (<refusal>). The filter was removed."
  - "The board refused the sort (<refusal>). The board shows the manual order."
  - "A custom field filter option is not available and was removed."
  - "A custom field filter in the page address is not valid and was removed."

### Filter controls (CF-13, KX-03)

- Single-select and multi-select: one checkbox for each option, in the option order.
- Checkbox: a select with Any value, Yes and No.
- Date and number: From and To. They apply together with "Set <label> range" or Enter. The form stays mounted, so the focus stays in it. Clear filters and a removal empty the inputs. The button name does not hold "Apply", because the text filter has that name.
- Person: the person picker. The chosen people are a filter with OR, also for a single-person field.
- At 10 custom field filters, the other fields are disabled with a note (Decision 13).
- A project custom field has the suffix "(project field)", so a label that an organisation field also has stays distinct.

### Sort by (KX-11, CF-15, DEC-27)

- The five standard options, then the group "Custom fields" with every active sortable field that the board offers.
- A custom field sort says "Cards with no value come last." next to the reorder notice.

### Removal rules (AC-29 rule 3, ARCHITECTURE.md 5.3)

- A board answer with `field_notice` removes the named filters. With `sort_reset`, the sort returns to the manual order.
- A 422 answer that names `cf.<key>`, `cf.<key>.from`, `cf.<key>.to` or `sort` removes that filter or that sort. The notice repeats the refusal.
- An `invalid_reference` answer removes the selected options that their field no longer has.
- A new field list removes a filter or a sort of a field that the list does not offer for it.
- A `view.refetch` or `subscription.closed` frame drops the offered fields, the chosen names and the open pickers at once. The fields load again after the board reload. The rules above then remove the filter and the sort of the removed field.
- A `column.changed {fields}` frame reads the offered fields again, once for each live window.
- An address with a `cf.` sort that the board does not read gives the manual order. The board shows the sort notice. A standard sort that the board does not know stays silent, as in packet 017.
- Each removal replaces the address and loads the board again.

### Access examination (spec 065 section f, round 7)

- From I3-17 on, a board offers a field in its filters or in Sort by. Every type except long text is filterable or sortable.
- So a retired organisation field affects every board, unless it is a long-text field with "show on cards" off.
- A retired project custom field affects its project board, unless it is a long-text field that `card_field_keys` does not hold. It never affects a team board.

## Acceptance criteria

- AC1: Each of the six filterable types has its control on the project board. The request holds the `cf.` values and the range bounds. The address holds the values and never a range. Text, long-text and URL fields have no filter control.
- AC2: Sort by offers the five standard options and every sortable field of the board, also the person field and fields that are not on cards. Long text and multi-select are absent. A custom field sort goes to the API and the address, and the notice says that empty values come last.
- AC3: A team board offers organisation fields only, in the filters and in Sort by. A project field key in a team board address leaves with a notice. The team board person filter searches as for a new operational task.
- AC4: The address, the request and the return state use the API encoding. A return restores the values, the sort and the ranges. A new visit restores the values and the sort but no range.
- AC5: Each of these causes removes only the affected filter or sort, with a notice. The board then loads, and no blank board stays.
  - a field notice
  - a 422 refusal of a filter or of the sort
  - an `invalid_reference` of a removed option
  - a malformed `cf.` parameter in the address
  - a malformed `cf.` sort in the address, that is a key outside the key form or a bad direction. The board shows the manual order.
- AC6: At 10 custom field filters, the other field controls are disabled with a note.
- AC7: After `view.refetch`, the board drops the offered fields at once. After the reload, a removed field loses its options, its selected filter value and its sort. A removed sort returns the manual order with a notice. A `column.changed {fields}` frame reads the offered fields again once.
- AC8: The new controls are labelled native controls that work with the keyboard alone (AT-31.1). After a range applies, the focus stays in the range form. At 375 CSS px, the page has no horizontal scroll and the axe scan passes.
- AC9: A retired sortable or filterable field with "show on cards" off sends `view.refetch` to the boards that offer it. A retired long-text field with "show on cards" off still sends none to a board. A team board never gets one for a project field.
- AC10: A Playwright journey on each board filters by a custom field and sorts by a custom field with the keyboard.

## Security considerations

- Auth and authz impact: no new route and no new authority. The server checks every filter, sort, field read and picker search (packet 097, packet 084, AC-26 rule 8). The screen only hides choices.
- Input handling or injection risk: address values pass a key form and length check before a request. All values go through `URLSearchParams`. Labels and names render as React text.
- Secrets or credential handling: no change.
- Data exposure or privacy impact: the address and the return state hold keys and IDs only (DEC-29.5, AC-29 rule 10). Ranges stay in page memory, which sign-out and an account switch drop. After a purge, the summary counts the filters and names no field.
- File system access impact: none.
- Network or external service impact: one more read of the field list for each board visit. It is a background read.
- Dependency or supply-chain impact: none.
- Security notes for reviewers and testers: the access examination now sends more `view.refetch` frames to boards. Each frame holds no field data (AC-27 rule 6).

## Edge cases

- A filter and a sort by the same retired field: one combined notice, and the manual order.
- A refused sort with no field filter: only the sort notice.
- An address with eleven `cf.` keys: the board reads the first ten in key order.
- A person ID from the address: the summary counts the person until the user chooses names in this visit.
- A range filter on a select field in page memory: the field list removes it.
- A field list that fails: no filter and no sort is removed, and the filter bar says that the custom field filters did not load.
- `sort=cf.` with no key, or `sort=cf.<key>&dir=sideways`: the manual order and the sort notice.

## Test guidance

- AC1 to AC8 -> `web/src/BoardFieldFilters.test.tsx` and `web/src/boardFieldFilters.test.ts`.
- AC9 -> `api/tests/test_field_purge_examination.py`.
- AC10 and AC8 (phone) -> `e2e/tests/field-filter-sort.spec.ts`.

## Decision log

- 2026-12-24: The ranges stay in page memory, not in the address. Spec 065 section f states this as C (DEC-29.5, AC-29 rule 10). The brief asks for the `cf.` parameters in the address with the API encoding. The values follow that rule, and the ranges follow spec 065.
- 2026-12-24: The access examination change is in this packet. Spec 065 round 7 ties it to I3-17. It changes no API answer.
- 2026-12-24: A `contributors_only` change removes nothing. AC-25 rule 8 gives the mark no read effect on task fields. This is an item for the approver, because the brief names it.
- 2026-12-24 (round 2): A malformed `cf.` sort in the address gives the sort notice. A range apply keeps the form mounted, so a keyboard user keeps the focus.
- 2026-12-24 (round 3): The field filter control splits into one component for each kind of control, so each function stays within 50 lines (AGENTS.md). The behaviour does not change.
- 2026-12-24: The person filter keeps the picker rule. A reader without the picker authority cannot choose people. This is an item for the approver.
