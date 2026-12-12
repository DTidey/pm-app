## Summary
- Closes DEC-47.8 (C): "A packet builds the labelled column selector with counts for phones (KX-09). It comes before Increment 2 acceptance."
- Closes `docs/reviews/increment-2-acceptance.md`, section 8, item 7, and builds "the narrow view with the KX-09 column selector (DEC-47.8)" of the Increment 2 part of AT-31.
- Breakpoint: the media query `(max-width: 60rem)`, 960 CSS pixels with the default font size. Four 14rem columns, three gaps and the page padding need 61rem, so they do not fit below 60rem. Main stacked the columns at the same width.
- Selector: a native select labelled "Column", above the board. Each option is "<column name> (<count>)". The board renders only the chosen column, at the full width.
- Counts rule: each count is the `total` of its column in the current board answer. So it follows the filters, the text term and the Done scope, and it is the number in the column heading.
- Choice: To Do by default. The session storage of the tab holds the column key under `pm.board-column.<project ID>`. A reload, a return from the task page and every board load keep it. The page address and the history state do not change. Sign-out and an account switch clear it (DEC-29.5).
- Actions: Create task, Refresh, Sort by, the filters, the task link, Move to, the reorder actions and Load more stay on the narrow view. Moves stay announced.
- Focus: the create form gives focus to its Title field when it opens. Focus goes back to Create task after Cancel and after a create, on both viewports.
- Empty states: "No tasks.", "No tasks match the filters.", the failed read alert and the denied alert stay distinct. No selector shows without a board answer.
- The stylesheet follows the class `board-narrow`. `web/src/useNarrowView.ts` holds the one board breakpoint.
- No API change, no E2E change, no migration and no new dependency.

## Spec
- Spec: `docs/specs/047-kx09-phone-columns.md`
- Test plan: `docs/test-plans/047-kx09-phone-columns.md`
- PR draft path: `.ai/pr-description/047-kx09-phone-columns.md`
- Requirements covered:
  - KX-09 (C): the labelled column selector with counts, the kept actions, focus after the create form, announced moves and the four empty states
  - DEC-47.8 and DEC-47.18 (C)
  - the SC-08 note of 04-non-functional-and-operations, section 2 (C)
  - KX-07, KX-10 and KX-11 (C): the full task page, the reorder actions and Sort by on the narrow view
  - the UX-01 checklist item for distinct empty states (C)
  - DEC-29.5 and DEC-17 (C).

## Acceptance Criteria
- [x] AC1: When `(max-width: 60rem)` matches, the board shows a native select labelled "Column". It has one option for each column in the order of the board answer, with the text "<column name> (<count>)". The board shows only the chosen column. The board container has the class `board-narrow`.
- [x] AC2: When the query does not match, the board shows the four columns and no selector. A viewport change switches between the two views with no reload. The stylesheet has no board media query.
- [x] AC3: The default choice is To Do. A choice shows that column. The session storage holds the column key under `pm.board-column.<project ID>`, and nothing else. The page address and the history state do not change. The choice stays after a reload. An unknown stored value gives To Do. A choice of another project does not apply. A value that is not a column changes nothing. Blocked storage keeps the choice in page memory.
- [x] AC4: Each count is the `total` of its column in the current board answer, so the counts follow the active filters.
- [x] AC5: A later board load with new totals changes the counts and keeps the chosen column.
- [x] AC6: On the narrow view, Move to moves the card and announces the move. The destination count grows after the reload. A refused move shows its alert. Create task, the filter toggle, the task link, Move to and the reorder actions are native controls that take focus and have no negative `tabindex`.
- [x] AC7: The create form gives focus to its Title field when it opens. Focus goes back to Create task after Cancel and after a create.
- [x] AC8: The narrow view keeps the four distinct states: "No tasks.", "No tasks match the filters.", the failed read alert and the denied alert. The first load and a failed or denied read show no selector.
- [x] AC9: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft lists the document changes under "Follow-ups".

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - the session storage holds a project ID and a column key only, and `clearBrowserState()` clears it on sign-out and on an account switch
  - a stored or selected value that is not a column key gives To Do or no change
  - the narrow view uses the same board read and write routes, so it shows no card that the board read does not return.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results:
  - `make lint`: ruff, ruff format (545 files), mypy (312 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3432 passed, 0 skipped. The Docker tests ran on PostgreSQL 17 in testcontainers. Vitest 650 passed in 30 files (20 new in `BoardNarrow.test.tsx`). The web build and the no-eval check pass.
  - Every target ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. A first run without `PYTHONPATH` loaded the `pm` package of the main checkout through the shared `.venv`. `test_every_operator_command_is_dispatched` then failed on a `fixture-scale` command of that checkout. This branch has no such command.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - `.github/scripts/validate_pr.py` passes on this draft.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Follow-ups
- KX-09 "plus an optional grouped list": no packet. We recommend that David decides in the decision register if the grouped list is needed.
- Team board narrow view (Increment 3): the team board can reuse `useNarrowView()`, `ColumnSelector` and `columnChoice.ts` with the team ID.
- 06-delivery-and-acceptance.md, the Increment 2 part of AT-31: we recommend the note "narrow view: packet 047".
- `docs/reviews/increment-2-acceptance.md`, section 7.2, the row "Use keyboard/narrow view": the KX-09 part can change to built when this packet merges.
- Packet 033: the manual sessions of AT-31 check the selector by keyboard, pointer and screen reader. We recommend the widths 320, 390 and 768 CSS pixels and 200% zoom.

## Parallel packets
- Packet 048 changes `web/src/route.ts` and `e2e/tests/browser-state.ts`. This packet changes neither file. The choice is not in the address or the history state, so the AT-108 checker needs no new key.
- Packet 046 changes only the operator.
- The packet that merges second merges `main` and keeps both.

## Open Risks
- Focus after Move to: the focused Move to button leaves with its card, on both viewports. Focus then goes to the page body. The move is announced. A later packet can move focus to the selector or to the next card.
- jsdom does not activate a native control by a key press. The Vitest tests prove that each control is native and takes focus. Packet 033 proves the key activation in the manual sessions.
- Between 60rem and 61rem, the wide board is 1rem too narrow and can scroll sideways. Main has the same limit.
