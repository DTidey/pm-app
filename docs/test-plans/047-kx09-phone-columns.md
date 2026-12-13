# Test Plan: kx09-phone-columns

Path: `docs/test-plans/047-kx09-phone-columns.md`

## What changed
- On a viewport of 60rem or less, the project board shows a native select labelled "Column" and only the chosen column. Each option names a column and its count under the active filters.
- The session storage of the tab keeps the choice for each project, as a column key under `pm.board-column.<project ID>`.
- The stylesheet follows the class `board-narrow` instead of a board media query. `NARROW_QUERY` in `web/src/useNarrowView.ts` is the one breakpoint.
- The create form gives focus to its Title field when it opens. Focus goes back to Create task when the form closes.
- No API change, no E2E change and no new dependency.

## Acceptance tests (06)
- AT-31 (C / P), the Increment 2 part (DEC-47.7): "the narrow view with the KX-09 column selector (DEC-47.8)". The Vitest tests below cover the selector, the counts, the kept actions and the focus. Packet 033 runs the manual keyboard, pointer and screen-reader sessions and the screen sizes.
- AT-136 (UX-01 checklist), the C item "Empty, no-match, loading-failure and denied states are distinct (KX-09)": the AC8 tests.
- AT-108 (C, AC-29, DEC-29.5), round 2: "a cold start as account B does not get the stored choice of account A" in `web/src/BoardNarrowAccount.test.tsx`. The Playwright AT-108 cases do not change.
- AT-108 (C, AC-29, DEC-29.5), round 3: the three round 3 cases of review item 1 in the same file. "Round 3" below names them.

## Acceptance criteria coverage
Web tests (Vitest, `web/src/BoardNarrow.test.tsx`). A `matchMedia` stub gives the narrow or the wide answer and can change it.
- AC1:
  - "a narrow viewport shows the column selector with counts and only the chosen column"
- AC2:
  - "a wide viewport shows the four columns and no selector"
  - "a viewport change switches between four columns and the selector"
  - The stub checks that the hook asks for `(max-width: 60rem)`.
- AC3:
  - "the chosen column shows its cards and survives a reload" (unmount and a new render)
  - "the stored choice is the column key under the project ID" (also no history state and no query)
  - "an unknown stored column gives To Do"
  - "a stored column of another project does not apply"
  - "blocked session storage keeps the choice in page memory"
  - "a value that is not a column changes nothing"
- AC4:
  - "the counts follow the active filters" (address with `assignment=me`)
- AC5:
  - "a later board load changes a count and keeps the choice" (window focus load)
- AC6:
  - "Move to on the narrow view announces the move and updates the counts"
  - "a failed move on the narrow view gives an alert"
  - "the narrow view keeps Create, filters, the task link, Move to and reorder by keyboard"
- AC7:
  - "focus goes into the create form and back to Create task" (Cancel)
  - "after a create, focus goes back to Create task and the count grows"
- AC8:
  - "a board answered with 403 on the narrow view has its message and no selector"
  - "a board answered with 500 on the narrow view has its message and no selector"
  - "an empty column and a filtered empty column have different text on the narrow view"
  - "the narrow view says Loading before the first answer"
- AC9:
  - review of the documents
  - `.github/scripts/validate_pr.py` on the PR draft.

The existing board tests (`Board.test.tsx`, `BoardOrder.test.tsx`, `BoardFilters.test.tsx`, `BoardDrop.test.tsx`, `App.test.tsx`) run without a `matchMedia` stub. jsdom has no `matchMedia`, so they cover the wide board unchanged.

## Adversarial cases
Beyond the edge cases of the spec:
1. A stored value with markup (`<b>archived</b>`) gives To Do, and the text does not reach the page.
2. A stored choice under another project ID does not apply to this board.
3. Blocked session storage (`getItem` and `setItem` throw `SecurityError`) does not break the selector. The choice lasts for the page.
4. A forged option value that is not a column changes nothing and stores nothing.
5. A count change of a live-style board load does not reset the chosen column.

## Commands
- `npm --prefix web test`
- `npm --prefix web run typecheck`
- `npm --prefix web run lint`
- `npm --prefix web run build`
- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `UV_NO_SYNC=1 make precommit`

## Not covered by automated tests
- Native key activation of a control. jsdom does not activate a button or a link by a key press. The round 2 helper `pressEnter()` sends the activation click that a browser sends for Enter. The manual AT-31 browser session in packet 033 proves the native key activation.
- Real screen sizes, 320 CSS pixel reflow and 200% zoom. Packet 033 records them (DEC-47.7).
- Screen-reader output of the option text.
- The E2E smoke test does not change. It runs on a wide viewport.

## Round 2
Codex reviewed tip `7154493`. Every new test below ran on that tip first. The tests for findings 1 to 3 failed there. The tests for findings 4 and 5 are test-only changes.

Web tests (Vitest). The viewport stub `stubViewport()` and the key helper `pressEnter()` are in `web/src/testSupport.ts`.
- Finding 1 (AC3, AT-108), `web/src/BoardNarrowAccount.test.tsx`:
  - "a cold start as account B does not get the stored choice of account A". Failed first: "expected 'blocked' to be 'todo'".
  - "the same account keeps its choice after a full page load"
  - "a stored choice without an owner gives To Do and is removed". Failed first: "expected 'blocked' to be 'todo'".
  - "the stored choice holds the account ID and the column key only". Failed first: the value was the bare key, not JSON.
- Finding 2 (AC10), `web/src/BoardNarrow.test.tsx`:
  - "a viewport change during a drag of T-2 (source leaves the view) ends the drag". Failed first: "expected 'Blocked (0)' to be 'Blocked (1)'".
  - "a viewport change during a drag of T-1 (source stays in the view) ends the drag". Failed first with the same message.
  - "a column choice during a drag ends the drag". Failed first: one board read, not two.
  - "a Refresh that removes the dragged card ends the drag". Failed first: two board reads, not three.
- Finding 3 (AC7), `web/src/BoardNarrow.test.tsx`:
  - "Cancel after a failed refresh gives focus to Refresh". Failed first: focus on `<body>`.
  - "Cancel during a pending load after a failure gives focus to the board heading". Failed first: focus on `<body>`.
  - The round 1 test "focus goes into the create form and back to Create task" covers the good board.
- Finding 4 (AC1, AC2, AC3):
  - The viewport stub accepts only the literal `(max-width: 60rem)`. Any other query throws.
  - "a chosen column survives a round trip through the wide view with no board request"
- Finding 5 (AC6, AT-31):
  - "Enter on a reorder action and on the task link works on the narrow view"
- The round 1 storage tests now seed and expect the stamped value.

Adversarial cases of round 2:
1. A stored value of the round 1 format, with no owner, gives To Do and is removed.
2. A drag whose source column stays visible still ends on a viewport change.
3. A Refresh that removes the dragged card ends the drag, with no viewport change.
4. Refresh disabled by a pending load: focus goes to the board heading, not to the body.

## Round 3
Codex reviewed tip `6f10572`. Every new test below ran on that tip first. The tests for review items 1 to 3 failed there, except two guard cases. The guard cases protect rules that the fixes must keep.

Web tests (Vitest):
- Review item 1 (AC3, AT-108), `web/src/BoardNarrowAccount.test.tsx`:
  - "a cold start as account B on the project list removes every choice of account A". Failed first: the entry of account A stayed.
  - "a cold start as account B keeps the choices of B and drops the others". Failed first: the entry without an owner stayed. An unrelated session storage key stays.
  - "a cold start with no session removes every column choice". Failed first: the entry stayed.
- Review item 2 (AC7), `web/src/BoardNarrow.test.tsx`:
  - "a failed reload after a create moves focus from Create task to Refresh". Failed first: focus on `<body>`.
  - "a failed reload after a create keeps focus that the user moved". Guard case: it passed on `6f10572` and passes now.
- Review item 3 (AC10), `web/src/BoardNarrow.test.tsx`:
  - "a failed Refresh during a drag shows the lost-drag notice and keeps the alert". Failed first: the status line was empty. It also checks that the deferred load runs exactly once.
  - "a denied Refresh during a drag shows the denial and no lost-drag notice". Guard case: it passed on `6f10572` and passes now. A denial drops the deferred load (packet 044 round 3), so the board reads twice.

Adversarial cases of round 3:
1. An unrelated session storage key survives the purge.
2. A stored choice without an owner is removed at the first confirmed `/me` answer.
3. A signed-out cold start removes every column choice.
4. Focus that the user moved before the failed reload stays where the user put it.

## Round 4
Codex reviewed tip `4d6a40c`. Every new test below ran on that tip first. The guard cases passed there and pass now.

- B1 (AC3, AT-108), `web/src/BoardNarrowAccount.test.tsx`:
  - "a 503 on the page-load /me check keeps the saved column choice". Failed first: the entry was removed.
  - "a confirmed account change in the session removes the saved column choice". Guard case.
- B2 (AC7), `web/src/BoardNarrow.test.tsx`:
  - "a finished create keeps focus that the user moved during the save". Failed first: focus was on Create task.
- NB3 (AC6, KX-11), `web/src/BoardNarrow.test.tsx`:
  - "a sorted narrow board has no draggable card and keeps Move to". Failed first: the card had `draggable="true"`.
  - "a sorted wide board keeps draggable cards". Guard case for the packet 044 drag to another column.
