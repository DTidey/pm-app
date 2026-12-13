# Project board narrow view: the KX-09 column selector

**Spec file:** `docs/specs/047-kx09-phone-columns.md`  
**Spec slug:** kx09-phone-columns  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-12

## Problem statement
- KX-09 (C) says: "On phones, use a labelled column selector with counts, plus an optional grouped list. Do not squeeze four columns into the viewport."
- 04-non-functional-and-operations (C, SC-08, KX-09) says: "At narrow widths, offer a column selector or grouped task list rather than compressing four columns."
- Main has no column selector. Below 60rem, `web/src/styles.css` stacks the four columns one below the other.
- The Increment 2 acceptance review found the gap (`docs/reviews/increment-2-acceptance.md`, section 8, item 7).
- DEC-47.8 (C) closes it: "A packet builds the labelled column selector with counts for phones (KX-09). It comes before Increment 2 acceptance."
- The Increment 2 part of AT-31 (DEC-47.7) names "the narrow view with the KX-09 column selector (DEC-47.8)".
- Goal: on a narrow viewport, the project board shows one column at a time. A labelled selector names each column with its count.
- Expected outcome: a phone user chooses a column, sees its cards and keeps every board action. The choice stays after a reload and after each board load.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KX-09 | C (DEC-03, DEC-17, DEC-31.1) | 01-work-management.md | The labelled column selector with counts. One column on the viewport, never four squeezed. Create, filters, task detail and Move to stay available by tap and keyboard. Focus comes back after the create form. Moves stay announced. The four empty states stay distinct |
| DEC-47.8, DEC-47.18 | C | 07-decision-register.md | This packet is the "KX-09 column selector for phones (web)" packet of the build plan |
| SC-08 note, section 2 | C (KX-09, DEC-03, DEC-11) | 04-non-functional-and-operations.md | "At narrow widths, offer a column selector or grouped task list rather than compressing four columns." "Preserve every core task action." |
| KX-07 | C (DEC-03, DEC-31.1) | 01-work-management.md | "Narrow screens use a full page." The task link keeps its full page. "The page address and history state hold only IDs and field keys (DEC-29.5)." The choice is not in the address or the history state |
| KX-10, KX-11 | C (DEC-31.4) | 01-work-management.md | The non-drag reorder actions and Sort by stay on the narrow view |
| UX-01 checklist item | C (KX-09, DEC-03) | 01-work-management.md, section 12 | "Empty, no-match, loading-failure and denied states are distinct (KX-09)." |
| DEC-29.5 | C | 07-decision-register.md | "URLs and return state hold IDs only, never names or values." The stored choice is a project ID and a column key. Sign-out and an account switch clear it |
| DEC-17 | C | 07-decision-register.md | The counts come from each board answer. A live board load (RT-02, a later packet) changes them with no extra work |

AT mapping:
- AT-31 (C / P), the Increment 2 part (DEC-47.7): "the narrow view with the KX-09 column selector (DEC-47.8)". This packet builds the view and its Vitest tests. Packet 033 runs the manual keyboard, pointer and screen-reader sessions and the screen sizes.
- AT-136 (UX-01 checklist), the C item for distinct empty states: the narrow view keeps the four states.

## Scope
In scope:
- Web: a narrow-view hook (`web/src/useNarrowView.ts`), the stored column choice (`web/src/columnChoice.ts`) and the selector (`web/src/ColumnSelector.tsx`).
- Web: `web/src/Board.tsx` shows the selector and the chosen column on a narrow viewport. The create form takes focus when it opens and gives it back to Create task when it closes.
- Web: `web/src/styles.css` replaces the 60rem media query of the board with the class `board-narrow`.
- Vitest tests in `web/src/BoardNarrow.test.tsx`.
- Documents: this spec, the test plan, the PR draft, `CHANGELOG.md` and the log.

Out of scope / non-goals:
- The optional grouped list of KX-09. "Follow-ups" lists it.
- The team board narrow view. The web has no team board yet (Increment 3).
- Touch drag. A drag between columns needs two visible columns. Move to is the non-drag alternative (04 section 6).
- API changes. The board read already returns every column with its total.
- Focus after a Move to. The moved card leaves the view on both viewports. "Open risks" describes it.
- Documents under `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs and `.github/`. "Follow-ups" lists the proposed changes.
- The E2E tests. The AT-108 address checker (`e2e/tests/browser-state.ts`) does not change, because the choice is not in the address or the history state.
- No new dependency.

## Assumptions
- The board read answers the four columns in the fixed order, each with `total` (packet 013). With filters, `total` counts the matching tasks (packet 024). For Done, `total` follows the Done scope (packet 013).
- Every supported browser has `window.matchMedia` (04 section 2). Without it, the board shows the wide view.
- `clearBrowserState()` in `web/src/api.ts` clears the session storage on sign-out and on an account switch (packet 034).

## Proposed behavior / API
### Public interface
- `web/src/useNarrowView.ts`: `NARROW_QUERY = "(max-width: 60rem)"` and `useNarrowView(): boolean`. The hook uses `useSyncExternalStore` with the `change` event of the media query list.
- `web/src/columnChoice.ts` (revised in rounds 2 and 3):
  - `readColumn(projectId, account): WorkflowState`
  - `saveColumn(projectId, account, status)`
  - `dropForeignColumns(account)`, where `account` is the account ID or null. `web/src/App.tsx` calls it at each confirmed `/me` answer.
- `web/src/ColumnSelector.tsx`: `ColumnSelector({ columns, chosen, onChoose })`.
- No new route, no new query key, no new history state key and no migration.

### Breakpoint
- The narrow view applies when the media query `(max-width: 60rem)` matches. With the default font size, 60rem is 960 CSS pixels.
- Reason: the wide board needs four columns of at least 14rem, three gaps of 1rem and the page padding of 2rem. That is 61rem. Below 60rem, four columns do not fit, so KX-09 forbids them.
- Phones (320 to 430 CSS pixels) and tablets in portrait get the narrow view. 04 section 2 allows the selector "at narrow widths".
- 200% zoom on a 1280-pixel screen gives 640 CSS pixels, so it also gets the narrow view. A larger user font size moves the breakpoint with it, because the query uses `rem`.
- Main used the same 60rem breakpoint to stack the columns. The stylesheet now follows the class `board-narrow` and has no media query of its own. So the hook is the one source of the breakpoint.

### Narrow view
- Above the board, a native select with the visible label "Column".
- One option for each column, in the order of the board answer. The option text is "<column name> (<count>)", for example "In Progress (2)".
- The count is the `total` of the column in the current board answer. So the count follows the active filters, the text term and the Done scope. It is the number in the column heading.
- The board shows only the chosen column, at the full width. The other three columns are not rendered.
- The chosen column keeps its heading "<name> (<count>)", its "<n> of <total> shown" line, Load more, and for Done the Done window note.
- A viewport change between narrow and wide switches the view at once, with no reload. The chosen column stays.
- The selector shows only with a board answer. During the first load and with a failed or denied board read, there is no selector.

### The choice
- The default is To Do.
- A choice saves an entry in the session storage of the tab. The key is `pm.board-column.<project ID>`.
- Round 2: the value is the JSON object `{"account": <account ID>, "column": <column key>}`. The column key is `todo`, `in_progress`, `blocked` or `done`. The entry holds no name and no task data.
- Round 2 (AT-108, AC-29): the board reads the entry only with the account of the confirmed `/me` answer. The board renders only after that answer, so no read comes before it.
- Round 2: an entry of another account, an entry without an owner and an entry that is not valid give To Do. The board then removes the entry. This rule follows the history entries of `route.ts` (PM-33 A).
- Round 4: a failed `/me` check, for example a 503, confirms no account. It removes no entry. The history purge of PM-33 A does not change.
- Round 3: each confirmed `/me` answer removes every entry that the confirmed account did not write, before any screen renders. With no session, it removes every entry. So the choices of another account do not stay for projects that the new account does not open.
- So the choice stays after a reload and after a return from the task page. A choice for one project does not apply to another project.
- The page address and the history state do not change. The AT-108 address checker therefore needs no new query key.
- An unknown stored value gives To Do. A select value that is not a column of the board answer changes nothing.
- When the browser blocks the storage, the choice stays in page memory for the current page.
- Every board load keeps the choice. Examples are Refresh, a window focus load, the reload after a move or a create, and a filter or sort change. A later live load (DEC-17) also keeps it.
- Sign-out and an account switch clear the session storage (DEC-29.5, `clearBrowserState()`).

### Actions on the narrow view (KX-09, KX-07, KX-10, KX-11)
- These controls stay as on the wide board, as native buttons, links and selects:
  - Create task, Refresh and Sort by
  - the filters
  - the task title link
  - Move to
  - the reorder actions: Move up, Move down, Move to top and Move to bottom
  - Load more.
- The task link opens the task page. KX-07 asks for a full page on narrow screens, and the task page is a full page.
- Move to announces the result in the status line or the alert line, as now (packets 013 and 044). The moved card leaves the chosen column. The destination count in the selector grows after the reload.
- Drag inside the chosen column still works with a pointer. A drag to another column is not possible, because only one column shows.
- Round 4: a sort turns the reorder off (KX-11). So on a sorted narrow board, a card is not draggable. Move to stays.
- Round 2 (RT-02): a drag ends when the layout changes or when its card is no longer rendered in its start column. Examples are a viewport change, a column choice and a load that removes or moves the card. The status line then says "The board view changed during the drag. Drag the card again." A background load that waited for the drag then runs once.

### Focus after the create form (KX-09 "Restore focus after dialogs")
- The create form opens in place of the Create task button. Focus goes to its Title field.
- When the form closes, by Cancel or after a create, focus goes back to the Create task button.
- Round 2: after a failed board read, Create task is not rendered. Focus then goes to Refresh. While a board request runs, Refresh is disabled. Focus then goes to the board heading, which has `tabindex="-1"`. Focus never falls to the page body.
- This applies on both viewports. The form is the only dialog of the board.

### Empty states (KX-09, UX-01)
The narrow view keeps the four distinct states of packets 013 and 024:
- a genuinely empty column: "No tasks."
- an empty column under filters: "No tasks match the filters."
- a failed board read: "The board could not be loaded. Try Refresh."
- a denied board read: "You do not have access to this board."
- The first load shows "Loading." with no selector.

### Inputs / outputs
- Input: the viewport width, the select value and the stored column key.
- Output: the rendered column and the stored column key. No request changes.

### Examples
```text
Viewport 390 CSS pixels, filter "Assigned to: Me":

Column: [ In Progress (4) v ]
          To Do (0)
          In Progress (4)
          Blocked (0)
          Done (1)

In Progress (4)
  T-2  Draft the plan ...
```

## Acceptance criteria
- AC1: The narrow view applies when `(max-width: 60rem)` matches. The board then shows a native select labelled "Column". The select has one option for each column, in the order of the board answer. Each option has the text "<column name> (<count>)". The board shows only the chosen column. The board container has the class `board-narrow`.
- AC2: When the query does not match, the board shows the four columns and no selector. A viewport change switches between the two views with no reload. The stylesheet has no board media query.
- AC3: The default choice is To Do. A choice shows that column. The session storage holds the account ID and the column key under `pm.board-column.<project ID>`, and nothing else. The page address and the history state do not change. The choice stays after a reload. An unknown stored value gives To Do. A choice of another project does not apply. A value that is not a column changes nothing. Blocked storage keeps the choice in page memory. An entry of another account or without an owner gives To Do and is removed, also on a cold start as another account (AT-108). Each confirmed `/me` answer removes every choice of another account. With no session, it removes every choice. A failed `/me` check removes nothing.
- AC4: Each count is the `total` of its column in the current board answer, so the counts follow the active filters.
- AC5: A later board load with new totals changes the counts and keeps the chosen column.
- AC6: On the narrow view, Move to moves the card and announces the move. The destination count grows after the reload. A refused move shows its alert. These controls are native controls that take focus: Create task, the filter toggle, the task link, Move to and the reorder actions. None has a negative `tabindex`. Enter on a focused reorder action sends the reorder. Enter on the focused task link opens the task page.
- AC7: The create form gives focus to its Title field when it opens. Focus goes back to Create task after Cancel and after a create. Without Create task, focus goes to Refresh. With Refresh disabled, focus goes to the board heading. When a failed reload removes Create task with the focus, focus moves on in the same way. Focus that the user moved elsewhere stays, also during the save.
- AC8: The narrow view keeps the four distinct states: "No tasks.", "No tasks match the filters.", the failed read alert and the denied alert. The first load and a failed or denied read show no selector.
- AC9: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, `log/changelog-2026-12-13.md`, the test plan and the PR draft describe the packet. The PR draft lists the document changes under "Follow-ups".
- AC10: A viewport change, a column choice or a load that removes the dragged card ends the drag. The status line shows the lost-drag notice. The deferred background load runs once, and the counts show its data. A failed read that removes the columns also shows the notice and keeps its failure alert. A denied read keeps the rule of packet 044: no notice and no deferred load.

## Security considerations
- Auth/authz impact: none. The narrow view uses the same board read and the same write routes. It shows no card that the board read does not return.
- Input handling or injection risk: the stored value and the select value must be one of the four column keys. Any other value gives To Do or no change. React renders the option text as text.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the session storage holds a project ID, an account ID and a column key only. It holds no name or value (DEC-29.5). Sign-out and an account switch clear it. Round 2: a cold start as another account gets To Do and removes the entry, so one account never sees the choice of another. The page address and the history state do not change.
- File system access impact: none.
- Network or external service impact: none. No new request.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: the AT-108 storage check runs after sign-out, when `clearBrowserState()` already cleared the stored choice.

## Edge cases
- A browser without `matchMedia`: the wide board.
- A column with no card: its option says "(0)", and the column says "No tasks." or "No tasks match the filters.".
- A Portfolio viewer gets a `403` board read, so the denied alert shows and no selector.
- The chosen column has more cards than shown: "<n> of <total> shown" and Load more, as on the wide board.
- A move of the last card out of the chosen column: the column shows "No tasks.".
- Done chosen with the recent scope: the Done window note shows, and the count follows the scope.

## Test guidance
- AC1 -> "a narrow viewport shows the column selector with counts and only the chosen column"
- AC2 -> "a wide viewport shows the four columns and no selector", "a viewport change switches between four columns and the selector"
- AC3 -> "the chosen column shows its cards and survives a reload", "the stored choice is the column key under the project ID", and the adversarial cases
- AC4 -> "the counts follow the active filters"
- AC5 -> "a later board load changes a count and keeps the choice"
- AC6 -> "Move to on the narrow view announces the move and updates the counts", "a failed move on the narrow view gives an alert", "the narrow view keeps Create, filters, the task link, Move to and reorder by keyboard"
- AC7 -> "focus goes into the create form and back to Create task", "after a create, focus goes back to Create task and the count grows"
- AC8 -> the two empty-state tests and "the narrow view says Loading before the first answer"
- AC9 -> review of the documents, `validate_pr.py`
- AC10 -> "a viewport change during a drag of %s (source %s) ends the drag", "a column choice during a drag ends the drag", "a Refresh that removes the dragged card ends the drag"
- Round 2 additions to AC2, AC3, AC6 and AC7: the test plan lists them.
- Adversarial cases beyond the edge cases. The test plan describes them.
  - A stored value with markup gives To Do and does not reach the page.
  - A stored choice of another project does not apply.
  - Blocked session storage keeps the choice in page memory.
  - A forged select value changes nothing and stores nothing.

## Follow-ups
- KX-09 "plus an optional grouped list": no packet. We recommend that David decides in the decision register if the grouped list is needed. Line 109 of 01-work-management already says that it is a fixed layout, not a view type.
- Team board narrow view (Increment 3): the team board can reuse `useNarrowView()`, `ColumnSelector` and `columnChoice.ts` with the team ID.
- 06-delivery-and-acceptance.md, the Increment 2 part of AT-31: we recommend the note "narrow view: packet 047".
- `docs/reviews/increment-2-acceptance.md`, section 7.2, the row "Use keyboard/narrow view": the KX-09 part can change to built when this packet merges.
- Packet 033: the manual sessions of AT-31 check the selector by keyboard, pointer and screen reader. We recommend the widths 320, 390 and 768 CSS pixels and 200% zoom.

## Open risks
- Focus after Move to: the focused Move to button leaves with its card, on both viewports. Focus then goes to the page body. The move is announced. A later packet can move focus to the selector or to the next card.
- jsdom does not activate a native control by a key press. The Vitest helper `pressEnter()` sends the activation click that a browser sends, unless a key handler cancels the key. The manual AT-31 session in packet 033 proves the native key activation.
- Between 60rem and 61rem, the wide board is 1rem too narrow and can scroll sideways. Main has the same limit.

## Decision log
- 2026-12-12: a native select, not a tab list. A select works by tap and by keyboard with no custom key handling, and screen readers announce the option text with the count.
- 2026-12-12: the session storage, not the page address, holds the choice. The address checker of AT-108 has no `column` key, and packet 048 changes that checker in parallel.
- 2026-12-12: the breakpoint stays at 60rem, the value of main, and the hook is its one source.
- 2026-12-12: the other columns are not rendered on the narrow view, so the Vitest tests can prove that only one column shows.
- 2026-12-12, round 2: the stored choice names its account, as the history entries do. A full page load as another account runs no purge, so only an owner check protects the entry.
- 2026-12-12, round 2: a lost drag ends with a notice. A silent end leaves a later drop with no effect and no reason.
- 2026-12-12, round 2: the focus order after the create form is Create task, Refresh, then the board heading. The heading exists in every board state.

## Round 2
Codex reviewed tip `7154493`. Each fix has a test that failed on that tip first.

1. Finding 1 (blocking, AC3, DEC-29.5, AT-108): the stored choice crossed accounts on a cold start.
   - Fix: `columnChoice.ts` stores `{account, column}`. `readColumn()` takes the account of the confirmed session. An entry of another account or without an owner gives To Do and is removed.
   - Failing-first evidence: "a cold start as account B does not get the stored choice of account A" failed with "expected 'blocked' to be 'todo'". "the stored choice holds the account ID and the column key only" failed because the value was the bare key.
2. Finding 2 (blocking, AC2, AC5, RT-02): a viewport change during a drag removed the source card. Its dragend never reached React, so background loads stayed deferred.
   - Fix: `useBoardDrag()` takes the rendered columns and a layout key. The drag ends when the layout changes or its card is no longer rendered in its start column.
   - Failing-first evidence: both viewport cases failed with "expected 'Blocked (0)' to be 'Blocked (1)'". The column choice case and the Refresh case failed with one board read fewer than expected.
3. Finding 3 (blocking, AC7): Cancel after a failed refresh sent focus to the page body.
   - Fix: the focus goes to Create task, then to an enabled Refresh, then to the board heading.
   - Failing-first evidence: both focus cases failed with focus on `<body>`.
4. Finding 4: the viewport stub now accepts only the literal `(max-width: 60rem)`. A new test round-trips Blocked through narrow, wide and narrow, with no extra board read. This is a test change only.
5. Finding 5: a new test presses Enter on "Move T-1 down" and on the task link. It checks the reorder request and the task route. This is a test change only. The manual AT-31 session proves the native key activation.

Generalising checks:
- Storage writes of this packet: `saveColumn()` is the only write, and it stamps the account. `readColumn()` removes foreign entries. `clearBrowserState()` still clears the whole session storage.
- Paths that can remove a dragged card: a viewport change and a column choice end the drag by the layout key. A filter, sort or Done scope load and a Refresh end it when the card leaves its start column. Load more keeps the card node. A failed or denied read unmounts the columns, and the unmount cleanup of packet 044 ends the drag.
- Focus targets: the selector keeps its own focus after a change, and it exists with every board answer. The create form close uses the chain above, and the heading exists in every board state. This packet adds no focus change after a move or a task return.

## Round 3
Codex reviewed tip `6f10572`. Each fix for items 1 to 3 has a test that failed on that tip first.

1. Review item 1 (blocking, AC3, DEC-29.5, AT-108): `readColumn()` removed a foreign entry only for the project that the new account opened. The entries of other projects stayed.
   - Fix: the new `dropForeignColumns(account)` removes every `pm.board-column.*` entry of another account, without an owner or not valid. `App.tsx` calls it at each confirmed `/me` answer, next to `dropForeignEntry()`. With no session, it removes every entry. `readColumn()` keeps its owner check. `clearBrowserState()` still clears the storage.
   - Failing-first evidence: the entry of account A stayed. The failing test was "a cold start as account B on the project list removes every choice of account A". The other two new cases failed in the same way.
2. Review item 2 (blocking, AC7): after a create, focus went to Create task. A failed reload then removed Create task, and focus fell to the page body.
   - Fix: the board remembers the Create task button that got focus at the form close. When that button goes away and focus is on the body, focus moves to Refresh or the board heading. Focus that the user moved elsewhere stays.
   - Failing-first evidence: "a failed reload after a create moves focus from Create task to Refresh" failed with focus on `<body>`.
3. Review item 3 (blocking, AC10): a failed Refresh during a drag removed the columns. The unmount cleanup released the drag gate but showed no notice.
   - Fix: the board, which stays mounted, wraps the drag state. When a drag ends because a failed read removed the columns, it sets the lost-drag notice. It does not touch the failure alert. A denial keeps the packet 044 rule: the notice clears, and the deferred load drops.
   - Failing-first evidence: "a failed Refresh during a drag shows the lost-drag notice and keeps the alert" failed with an empty status line.
4. Review item 4: "Public interface" now lists the current signatures. AC1 and AC6 have shorter sentences.

Generalising check:
- `pm.board-column.<project ID>` is the only storage key that this packet writes (`saveColumn()`). `dropForeignColumns()` removes it at the first confirmed `/me` answer of another account, before any screen reads it. The removal does not wait for a board read.

## Round 4
Codex reviewed tip `4d6a40c`. David decided that this round is the final round. Each fix has a test that failed on `4d6a40c` first. The branch first merged `origin/main` at `0a1702a` (packet 046).

1. B1 (AC3): a failed `/me` check on page load removed the saved column choices.
   - Fix: `apply()` in `App.tsx` takes a `confirmed` flag. A failed check passes false, so `dropForeignColumns()` does not run. A confirmed account change or a sign-out still removes the choices.
   - Failing-first evidence: "a 503 on the page-load /me check keeps the saved column choice" found no entry.
2. B2 (AC7): a finished create took focus back from a control that the user chose during the save.
   - Fix: the form close moves focus to Create task only when focus is on the page body. Focus that was in the removed form is on the body.
   - Failing-first evidence: "a finished create keeps focus that the user moved during the save" found focus on Create task.
3. NB3: a sorted narrow board started a native drag that can do nothing.
   - Fix: with one column shown and no reorder action, a card is not draggable. Move to stays.
   - Failing-first evidence: "a sorted narrow board has no draggable card and keeps Move to" found `draggable="true"`.
