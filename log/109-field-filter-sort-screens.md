# Packet 109: board field filters and sort screens (I3-17)

## 2026-12-24: the address, the request and the page memory

- Spec 065 section f states as C (DEC-29.5, AC-29 rule 10): "Date and number ranges stay in page memory, as the text filter does." The brief asks that the `cf.` parameters stay in the address and the return state "with the same encoding as the API". The option, person and checkbox values follow the brief. The ranges follow spec 065, because a C rule wins.
- The ranges use the text memory of the app shell, under the board key with the suffix `#ranges`, as JSON. So sign-out, an account switch and a session end drop them with the text. A separate memory object needs a change in the app shell, for the same lifetime.
- The board reads the ranges again only on a return, by the rule of the text (packet 024).
- The address keeps the key form of `KEY_PATTERN` and the value bounds of packet 097. A name or value that the board does not read leaves the address at once with a notice. Sending it to the API gives the same refusal, but only after a request that shows an error first.

## 2026-12-24: the offered fields

- The board reads `GET /api/v1/fields?record_type=task&state=active`, with `project_id` on a project board. A team board keeps the organisation fields of the answer, so a wrong answer can never put a project field on a team board.
- The read runs outside the board queue, as the owner read of packet 099 does. In the queue, it waits for each board read and changes the request order that many earlier tests pin.
- The read starts on the first readable answer, not when the filters open, because Sort by needs the sortable fields too. A lazy read on the focus of Sort by misses a mouse user in headless Chromium.
- A purge drops the fields at once, so no label of a removed field stays on screen. The summary then counts the custom field filters and names no field.
- `column.changed {fields}` reads the fields again once for each live window. The server sends it for a "show on cards" change, which also creates or changes the fields of the board.

## 2026-12-24: the removal rules

- Four sources say that a filter or a sort is not available: `field_notice`, a 422 that names a `cf.` parameter or `sort`, `invalid_reference`, and a new field list. One hook (`boardFieldUpkeep.ts`) applies all four, so the notices stay the same for each cause.
- `invalid_reference` names no key. The board compares the selected options with the options of the offered fields. When no option is stale, the old board message stays, because the refusal then belongs to a team, person or project filter (packets 024 and 076).
- A removal replaces the address and loads the board again. The answer already ignored the field, so the second answer is the same. The cost is one request after a rare event.
- A 422 answer shows the error header for one render before the reload. The brief asks for "never a blank board". The board is back after the reload, and the notice stays.

## 2026-12-24: the access examination (spec 065 round 7)

- Spec 065: "Test (I3-15 and I3-17): a sortable field with card display off sends no control before I3-17 and sends one after it." So this packet changes `_shows()` in `api/src/pm/live/field_affected.py`. No API answer changes. The brief puts "any API change" out of scope and names this test in scope, so this reads as no change to the HTTP API.
- Every type except long text is filterable (CF-13) or sortable (CF-15). So the rule is short: long text with card display off is the only type that no board offers.
- The field row now also gives its type. The type does not change before CF-10 (I3-19). I3-19 must check this rule when a conversion changes a type.

## 2026-12-24: items that the brief names and the code does not do

- "its `contributors_only` changes": AC-25 rule 8 gives the mark no read effect on task fields, and spec 065 section f says that such a change affects no view. So nothing is removed and no frame comes. Item for the approver.
- Person filter: the picker refuses a reader without edit or create authority (AC-26 rule 8). Such a reader cannot choose people for the filter, but an address with a person ID still filters. Item for the approver.
- The checkbox filter offers one value. Both values together match every card with a value, which the filters bar does not need.

## 2026-12-24: keyboard and phone

- Every new control is a native checkbox, select, input or button with a label, so Tab, Space, Enter and type-ahead work (AT-31.1). The Playwright journey focuses each control and uses keys, as `bulk-selection.spec.ts` does.
- The filter controls use the existing flex-wrap layout. A long field label in Sort by and the person picker get `max-width: 100%`, so a phone of 375 CSS px gets no horizontal scroll.

## 2026-12-24: e2e run 1

- The range button was "Apply <label>". The at108 specs click `getByRole("button", { name: "Apply" })`, which is a substring match, so a second "Apply" button on the filter bar breaks them. A screen reader user also hears two "Apply" buttons. The range button is now "Set <label> range". The text filter keeps "Apply".
- The API refuses an empty `custom_values` (`too_short`), so the e2e journey leaves the key out for the task with no value.

## 2026-12-24: e2e run 2

- All other projects pass, also the at108 specs after the button rename. The journey looked for the checkbox field as a group. Its filter is a labelled select, so the journey now finds it by its label.

## 2026-12-24: e2e run 3

- The screenshot shows the Area select. The accessible name of a select inside its label also holds the chosen option, for example "Area (project field) Any value". So the journey matches the start of the name, as the existing specs match "Assigned to".

## 2026-12-24: round 2 review fixes

- A malformed `cf.` sort in the address fell back to the manual order with no notice. `hasUnreadFieldSort()` now finds a `sort=cf.` value that `parseOrder()` does not keep: a key outside the key form, no key, or a bad direction. The address check at mount then shows the sort notice and replaces the address. A standard unknown sort stays silent, as on main (packet 017).
- `RangeFilter` had `key={JSON.stringify(range)}`. Each apply changed the key, so React remounted the form and the focus fell to the page body. That breaks keyboard-only use (AT-31.1). The form now stays mounted. When the applied range changes, the inputs take the applied values during render (the React pattern for state that follows a prop). A purge still remounts every field control through `fieldRound`.
- The new focus test fails with the old key and passes with the fix. I checked this with a temporary revert.
- Search for the same problems in the new web code of this packet:
  - `key=`: only `key={fieldRound}` changes, and only on a purge, never on a user action. The other keys are field keys, option IDs and sort names, which a user action does not change.
  - Address values that the board drops go through `hasUnreadFieldParams()`, which gives the filter notice.
  - These are bad `cf.` names and keys, values over 40 characters, more than 100 values, more than 10 keys and range bounds. The `cf.` sort and its direction now go through `hasUnreadFieldSort()`. Nothing else of this packet is in the address.
- The reviewer's other three findings are follow-ups in the PR draft.

## 2026-12-24: round 3, function length (AGENTS.md)

- `FieldFilter` had 56 lines. The checkbox branch is now `CheckboxFilter`, and the option branch is `OptionFilter`. The output, the labels and the keyboard use stay the same.
- I measured every function of the packet files with a brace count. These are the results over 40 lines, before and after round 3:
  - `useBoardFields`: 58, now 44. The read is `readFields()`, and the mount flag is `useMounted()`.
  - `SortControl`: 51, now 45. The notice is `SortNotice`.
  - `useLiveBoard`: 94 on main and 102 after round 1, now 66. The 300 ms frame window is `frameWindow()`. The rest of the hook is code of packets 029 and 081, so it stays.
  - `BoardScreen`: 298 on main and 336 after round 2, now 315. The packet 109 state, upkeep and controls are in `useBoardFieldControls`. The hook call, the purge calls and the address check stay in `BoardScreen`.
  - `useTeamFilterUpkeep` (95) and `BoardColumns` (51) in `Board.tsx`: this packet does not change them.
- `field_affected.py`: the longest function is `views_affected` with 28 lines.

## 2026-12-24: round 4, merge of origin/main

- `origin/main` is `b62ef58`. It brings packets 104 to 108.
- Packet 104 moves `procrastinate==3.12.0` into the main dependencies. The shared `.venv` already has 3.12.0, so the merge needs no install and no `uv sync`. Hermes decided to go ahead with the merge.
- Conflicts: only the React import lines of `Board.tsx` and `BoardFilterBar.tsx`. Each file keeps the packet 109 header comment and the union of the imports.
- Checked after the merge:
  - `Board.tsx`: the packet 105 card focus (`useCardFocus`) and the pending card (`pendingId`) stay next to `useBoardFieldControls`.
  - `BoardFilterBar.tsx`: Clear filters gives the focus to the filter toggle (packet 105). It now also clears the custom field filters.
  - `styles/index.css`: the packet 105 date field outline also marks the date range inputs of packet 109.
  - `BoardDrop.test.tsx` and `e2e/playwright.config.ts`: both packets' changes stay.
  - `useBoard.ts` and `TaskDetail.tsx`: the same as `origin/main`, because this packet does not change them.
- `BoardScreen` has 321 lines after the merge. The extra lines are packet 105 code.

## 2026-12-24: round 4, a failed field refresh

- A failed `refresh()` set `fields` to null, so the field controls and the Sort by entries disappeared. The header comment says that the shown fields stay until the answer.
- Now a failed answer keeps the shown fields and sets only `failed`. After a purge, the shown fields are null, so a failed first read still shows the failure note.
