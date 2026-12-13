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
- [x] AC1: The narrow view applies when `(max-width: 60rem)` matches. The board then shows a native select labelled "Column". The select has one option for each column, in the order of the board answer. Each option has the text "<column name> (<count>)". The board shows only the chosen column. The board container has the class `board-narrow`.
- [x] AC2: When the query does not match, the board shows the four columns and no selector. A viewport change switches between the two views with no reload. The stylesheet has no board media query.
- [x] AC3: The default choice is To Do. A choice shows that column. The session storage holds the account ID and the column key under `pm.board-column.<project ID>`, and nothing else. The page address and the history state do not change. The choice stays after a reload. An unknown stored value gives To Do. A choice of another project does not apply. A value that is not a column changes nothing. Blocked storage keeps the choice in page memory. An entry of another account or without an owner gives To Do and is removed, also on a cold start as another account (AT-108). Each confirmed `/me` answer removes every choice of another account. With no session, it removes every choice. A failed `/me` check removes nothing.
- [x] AC4: Each count is the `total` of its column in the current board answer, so the counts follow the active filters.
- [x] AC5: A later board load with new totals changes the counts and keeps the chosen column.
- [x] AC6: On the narrow view, Move to moves the card and announces the move. The destination count grows after the reload. A refused move shows its alert. These controls are native controls that take focus: Create task, the filter toggle, the task link, Move to and the reorder actions. None has a negative `tabindex`. Enter on a focused reorder action sends the reorder. Enter on the focused task link opens the task page.
- [x] AC7: The create form gives focus to its Title field when it opens. Focus goes back to Create task after Cancel and after a create. Without Create task, focus goes to Refresh. With Refresh disabled, focus goes to the board heading. When a failed reload removes Create task with the focus, focus moves on in the same way. Focus that the user moved elsewhere stays, also during the save.
- [x] AC8: The narrow view keeps the four distinct states: "No tasks.", "No tasks match the filters.", the failed read alert and the denied alert. The first load and a failed or denied read show no selector.
- [x] AC9: `CHANGELOG.md`, `log/changelog-2026-12-12.md`, `log/changelog-2026-12-13.md`, the test plan and the PR draft describe the packet. The PR draft lists the document changes under "Follow-ups".
- [x] AC10: A viewport change, a column choice or a load that removes the dragged card ends the drag. The status line shows the lost-drag notice. The deferred background load runs once, and the counts show its data. A failed read that removes the columns also shows the notice and keeps its failure alert. A denied read keeps the rule of packet 044: no notice and no deferred load.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - the session storage holds a project ID, an account ID and a column key only. `clearBrowserState()` clears it on sign-out and on an account switch
  - round 2: `readColumn()` gives To Do for an entry of another account or without an owner, and removes it. This also applies on a cold start as another account (AT-108)
  - a stored or selected value that is not a column key gives To Do or no change
  - the narrow view uses the same board read and write routes, so it shows no card that the board read does not return.

## Validation
Round 1 (tip `7154493`):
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

Round 2 (code tip `7c22acf`):
- `make lint`: ruff, ruff format (545 files), mypy (312 files), import-linter (4 contracts kept), tsc and ESLint pass.
- `make test`: pytest 3432 passed, 0 skipped, on PostgreSQL 17 in testcontainers. Vitest 662 passed in 31 files (12 new in round 2). The web build and the no-eval check pass.
- `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- `make precommit`: ruff and ruff-format pass.
- Every target ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`.
- `.github/scripts/validate_pr.py` passes on this draft.

Round 3 (code tip `e84cccb`):
- `make lint`: ruff, ruff format (545 files), mypy (312 files), import-linter (4 contracts kept), tsc and ESLint pass.
- `make test`: pytest 3432 passed, 0 skipped, on PostgreSQL 17 in testcontainers. Vitest 669 passed in 31 files (7 new in round 3). The web build and the no-eval check pass.
- `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- `make precommit`: ruff and ruff-format pass.
- Every target ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`.
- `.github/scripts/validate_pr.py` passes on this draft.

Round 4 (code tip `efa7a2a`, after the merge of `origin/main` at `0a1702a`):
- `make lint`: ruff, ruff format (563 files), mypy (326 files), import-linter (4 contracts kept), tsc and ESLint pass.
- `make test`: pytest 3510 passed, 0 skipped, on PostgreSQL 17 in testcontainers. Vitest 674 passed in 31 files (5 new in round 4). The web build and the no-eval check pass.
- The first `make test` run had one failure: `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello` (WebSocket `403`). This packet changes no API code. The test passed three times alone, and the full rerun passed. We think that it is a timing flake under machine load.
- `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- `make precommit`: ruff and ruff-format pass.
- Every target ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`.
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
- Round 4: the branch merged `origin/main` at `0a1702a`, which adds packet 046. `CHANGELOG.md` and `log/changelog-2026-12-12.md` keep both sides, with the entries of main first.
- Packet 048 changes `web/src/route.ts` and `e2e/tests/browser-state.ts`. This packet changes neither file. The choice is not in the address or the history state, so the AT-108 checker needs no new key.
- Packet 046 changes only the operator.
- The packet that merges second merges `main` and keeps both.

## Open Risks
- Focus after Move to: the focused Move to button leaves with its card, on both viewports. Focus then goes to the page body. The move is announced. A later packet can move focus to the selector or to the next card.
- jsdom does not activate a native control by a key press. The Vitest helper `pressEnter()` sends the activation click that a browser sends, unless a key handler cancels the key. The manual AT-31 session in packet 033 proves the native key activation.
- Between 60rem and 61rem, the wide board is 1rem too narrow and can scroll sideways. Main has the same limit.

## Round 2
Codex reviewed tip `7154493`. Each fix has a test that failed on that tip first. The test plan lists each failure message.

1. Finding 1 (blocking, AC3, DEC-29.5, AT-108): the stored choice crossed accounts on a cold start in the same tab.
   - Fix: the entry is `{"account": <account ID>, "column": <column key>}`. `readColumn()` takes the account of the confirmed `/me` answer. An entry of another account or without an owner gives To Do and is removed.
   - Failing first: "a cold start as account B does not get the stored choice of account A" gave "expected 'blocked' to be 'todo'".
2. Finding 2 (blocking, AC2, AC5, RT-02): a viewport change during a drag removed the source card, so the drag gate stayed active.
   - Fix: `useBoardDrag()` ends the drag when the layout changes or its card leaves its start column. The status line says why, and the deferred load runs once.
   - Failing first: both viewport cases gave "expected 'Blocked (0)' to be 'Blocked (1)'". The column choice and Refresh cases read the board once too few.
3. Finding 3 (blocking, AC7): Cancel after a failed refresh sent focus to the page body.
   - Fix: focus goes to Create task, then to an enabled Refresh, then to the board heading (`tabindex="-1"`).
   - Failing first: both cases had focus on `<body>`.
4. Finding 4: the viewport stub accepts only the literal `(max-width: 60rem)`. A new test round-trips Blocked through narrow, wide and narrow, with no extra board read.
5. Finding 5: a new test presses Enter on a reorder action and on the task link. The manual AT-31 session proves the native key activation.

Generalising checks:
- Storage writes that this packet adds (`grep` of `web/src` for `sessionStorage` and `localStorage`, tests excluded):
  - `web/src/columnChoice.ts`, `saveColumn()`: `setItem`, stamped with the account ID
  - `web/src/columnChoice.ts`, `readColumn()`: `removeItem` of a foreign or invalid entry
  - `web/src/api.ts`, `clearBrowserState()`: the existing `clear()`, unchanged.
- Paths that can unmount a dragged card or its column:
  - viewport change: the layout key ends the drag (test)
  - column choice: the layout key ends the drag (test)
  - Refresh, and a filter, sort or Done scope load: the drag ends when the card leaves its start column (Refresh test)
  - Load more: it appends cards, so the card node stays
  - failed or denied read: the columns unmount, and the packet 044 unmount cleanup ends the drag.
- Focus restore paths:
  - selector change: focus stays on the select, which exists with every board answer
  - create form close: Create task, Refresh, then the heading. The heading exists in the ok, failed, empty and filtered states
  - Move to and task return: this packet adds no focus change. "Open Risks" keeps the Move to case.

## Round 3
Codex reviewed tip `6f10572`. Each fix for items 1 to 3 has a test that failed on that tip first. The test plan lists each failure.

1. Review item 1 (blocking, AC3, DEC-29.5, AT-108): a cold start as account B left the choices of account A in the session storage. These were the choices for other projects.
   - Fix: `dropForeignColumns(account)` in `columnChoice.ts`. `App.tsx` calls it at each confirmed `/me` answer, next to `dropForeignEntry()`. It removes every column choice of another account, or every choice when signed out.
   - Failing first: the entries of account A stayed after a cold start as account B on the project list.
2. Review item 2 (blocking, AC7): a failed reload after a create removed Create task while it had the focus.
   - Fix: focus then moves to Refresh or the board heading. Focus that the user moved elsewhere stays.
   - Failing first: focus was on `<body>`.
3. Review item 3 (blocking, AC10): a failed Refresh during a drag removed the columns and showed no lost-drag notice.
   - Fix: the board wraps the drag state and shows the notice. The failure alert stays, and the deferred load runs once. A denial keeps the packet 044 rule.
   - Failing first: the status line was empty.
4. Review item 4: the spec lists the current `columnChoice.ts` signatures, and AC1 and AC6 have shorter sentences.

Generalising check:
- The only storage key of this packet is `pm.board-column.<project ID>`, written by `saveColumn()`. `dropForeignColumns()` removes it at the first confirmed `/me` answer of another account, not only when a board reads it.

## Round 4
Codex reviewed tip `4d6a40c`. David decided that this round is the final round. Each fix has a test that failed on that tip first.

1. B1 (AC3): a failed `/me` check on page load, for example a 503, removed the saved column choices.
   - Fix: the column purge runs only for a confirmed answer: another account or a sign-out. The history purge (PM-33 A) does not change.
   - Failing first: the 503 case found no entry.
2. B2 (AC7): a finished create took focus back from a control that the user chose during the save.
   - Fix: focus moves to Create task only when it is on the page body, which is where focus in the removed form goes.
   - Failing first: focus was on Create task, not on the filter toggle.
3. NB3: a sorted narrow board started a native drag that can do nothing.
   - Fix: a sorted board with one column shown has no draggable card. Move to stays. The wide sorted board keeps its drag.
   - Failing first: the card had `draggable="true"`.

Follow-ups from round 4 (not fixed in this round):
- Focus after a save when the user clicked an area that cannot take focus: the browser puts focus on the body. The board then moves focus to Create task.
- After a failed `/me` check, the column choices of the last account stay until the next confirmed answer. The sign-in view reads none of them.
- `test_deadline_passed_during_hello` failed once under machine load and then passed. We recommend a check of its timing margin in a later packet.
