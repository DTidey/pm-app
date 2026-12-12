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
- Key activation of a native control. jsdom does not activate a button or a select by a key press. The tests prove that each control is native and takes focus. Packet 033 runs the manual keyboard sessions.
- Real screen sizes, 320 CSS pixel reflow and 200% zoom. Packet 033 records them (DEC-47.7).
- Screen-reader output of the option text.
- The E2E smoke test does not change. It runs on a wide viewport.
