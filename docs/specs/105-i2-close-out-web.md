# Increment 2 close-out web packet

**Spec file:** `docs/specs/105-i2-close-out-web.md`  
**Spec slug:** i2-close-out-web  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- The Increment 2 acceptance record has four Fail cases and one Gap case of built behaviour (`docs/reviews/increment-2-acceptance.md`, section 8.3, items 2 and 3):
  - AT-136.2, AT-136.20 and AT-136.24: the board shows no visible pending indicator during a held Move to, drag drop or keyboard reorder.
  - AT-136.3: a failed board write has no pending indicator for its failure state to replace.
  - AT-136.11: no measurement of the UX-01 feedback target exists.
- Spec 063, "Questions for David", items 1 to 5, found focus and announcement defects (section 8.3, item 7):
  - Item 1: a write sets `disabled` on the focused button, so Chromium drops the focus.
  - Item 2: a native date field shows the browser highlight, not the page outline.
  - Item 3: the focus goes to the page after six actions.
  - Item 4: a second change of the same user gives no new announcement.
  - Item 5: the editor form shows no current title after a Save conflict.
- Section 10.5, step 2, recommends one web packet for all of them, before the screen reader session of David (step 3).
- Goal: close the five cases and the spec 063 defects with web code and tests only.
- Expected outcome:
  - The four `test.fails` marks of `web/src/PendingFeedback.test.tsx` go, and the cases pass as written.
  - The 11 `test.fixme` cases of spec 063 pass as written.
  - A Playwright measurement times AT-136.11.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KX-07 | C | docs/requirements/01-work-management.md | "Show pending, saved, denied and conflict states": a pending state on the board card. The 409 keeps the current values in the editor form. |
| UX-01 (C part, checklist item KX-07) | C | docs/requirements/01-work-management.md | Every write action shows its pending state. The pending state is not a saved confirmation. |
| UX-01 (feedback target) | P | docs/requirements/01-work-management.md | The AT-136.11 measurement of the 100 ms target in Chromium at two sizes. |
| KX-09 | C | docs/requirements/01-work-management.md | "Restore focus after dialogs": a defined focus target after each action of spec 063 item 3. |
| KX-10 | C | docs/requirements/01-work-management.md | The keyboard reorder keeps the focus on its button. |
| RT-03 | C | docs/requirements/01-work-management.md | Each change of another user gives a new "Changed by" announcement. The focus does not move. |
| 04 section 6.1 | C (DEC-11, DEC-17, DEC-31.1) | docs/requirements/04-non-functional-and-operations.md | Clear focus, keyboard operation and live announcements with no focus move. |
| SC-08 | C | docs/requirements/01-work-management.md | The keyboard journey of AT-31.1 and AT-31.4 keeps a visible focus. |

This packet changes no requirement, no catalogue case and no decision. Packet 106 records DEC-54.

## Scope
In scope:
- Board pending indicator on the project board and the team board, for Move to, drag drop and keyboard reorder.
- The AT-136.11 measurement in `e2e/tests/feedback-timing.spec.ts`, with its Playwright project.
- Spec 063 items 1, 3, 4 and 5. Item 2 only as the one CSS rule that spec 063 recommends.
- The removal of the four `test.fails` marks and the 11 `test.fixme` cases.
- Vitest tests for each pending, success and failure state on both boards, and for each focus target.

Out of scope / non-goals:
- Any API change, migration or new dependency.
- The outcomes of AT-31.7 and AT-136.9. The screen reader session of David decides them.
- The catalogue, the requirements and the decision register. Packet 106 records DEC-54.
- Increment 3 features.
- Refresh and Load more. They are reads, not writes, so they keep `disabled` while a board request runs.

## Assumptions
- The pending state of a card starts at the input and ends when the board reports the result. A success ends it with the saved notice. A failure ends it with the failure alert after the reload.
- The board runs one write at a time (packet 013, review round 3). So one card at most is pending.
- Chromium keeps the focus on an element with `aria-disabled`, and drops it from an element that becomes `disabled`. Playwright `toBeDisabled()` reads both.
- A screen reader announces a node that a live region adds, also when its text is the same as before. The default `aria-relevant` value is "additions text".

## Proposed behavior / API

### Public interface
- No change of the API.
- `useBoard()` returns `pending`, the card ID of the write that waits, or null.
- `BoardCard` gets the prop `pending`. `BoardColumn` gets the prop `pendingId`.
- `Badge` gets the variant `pending`. It uses the colours of the In Progress chip, so its contrast is as spec 064 records.

### Board pending indicator (KX-07, AT-136.2, AT-136.20, AT-136.24)
- While a Move to, a drop or a reorder of a card waits for its answer, the card has `aria-busy="true"`.
- The card shows the chip "Saving." under its display ID, with the class `card-pending`. Its border takes the In Progress colour.
- The card stays in its place. Nothing moves before the server answers (packet 013).
- A success removes the chip when the saved notice shows.
- A failure (403, 404, 409 or a network failure) removes the chip when the failure alert shows (AT-136.3).
- The status region gets no pending text. The result shows in the status region or the alert once, as before.

### Focus during a write (spec 063 item 1)
- While a board request runs, the Move to and reorder buttons of every card are inactive.
  - They have `aria-disabled="true"` and no `disabled` attribute.
  - Their handlers ignore an action. Packet 029 uses the same rule for background work.
- During its own write, each of these buttons is inactive with `aria-disabled` and keeps the focus:
  - "Create" of the project form and of the task create form
  - "Save" of the task editor.
- The submit of each form ignores a second press, as before.
- During a save, the Title field of the task editor is read-only. Enter in it saves, so it keeps the focus.
- "Edit" on the task page is inactive with `aria-disabled` while a write of the page runs.

### Focus targets (spec 063 item 3, KX-09)

| Action | Focus target |
|---|---|
| "Create project" opens the form | The "Name" field of the form |
| "Create" of the project form, then the form closes | "Create project" |
| "Cancel" of the project form | "Create project" |
| A "Move to" that moves the card to another column | The title link of the moved card in its new column |
| The same, when the board does not show the card | The column selector of the narrow view, else the board heading |
| A keyboard reorder (Up, Down, Top or Bottom) | The same reorder button of the moved card |
| "Save" of the task editor, then the editor closes | "Edit" |
| "Cancel" of the task editor | "Edit" |
| "Edit" on the task page | The "Title" field of the editor |
| "Clear filters" | The filter toggle ("Show filters" or "Hide filters") |
| "Create" of the task create form during the create | The same "Create" button. After the create, "Create task" (KX-09, unchanged) |

- A focus move happens only when the focus is on the page. Focus that the user moved to another control stays.
- A Move to or a reorder moves the focus only when a card button had the focus at the input. A drop by pointer moves no focus.
- A live purge closes a form with no focus move, as before (packets 029 and 030).

### Announcement of each live change (spec 063 item 4)
- The status region of the task editor holds the "Changed by <name>." text in a child node. The key of the node is the `change_revision` of the task.
- Each new change of another user replaces the node, also when the text is the same. A reload with the same `change_revision` keeps the node.
- The focus does not move.

### Current values after a conflict (spec 063 item 5)
- After a 409 on Save, the form keeps the list "Current values". It holds each field of the current task that differs from the old base of the form.
- A live change after the conflict shows its own list, as before (packet 030).
- The next Save clears the list.

### Native date field (spec 063 item 2)
- `input[type="date"]:focus-within` gets the outline of `:focus-visible`: 3 pixels, solid, in the ring colour.

### AT-136.11 measurement
- `e2e/tests/feedback-timing.spec.ts` runs in the Playwright project `feedback-timing`, so `make e2e-dev` runs it.
- Sizes: 1280 by 900 and 375 by 812 CSS pixels in Chromium. The runner has Chromium only (DEC-11).
- Actions: Move to, drag drop, keyboard reorder and the task-detail Save. Five samples for each action and size.
- Each write is held, so the feedback cannot be a saved state.
- Start: the `timeStamp` of the input event (keydown of Enter, or drop).
- End: a MutationObserver sees the feedback. The test reads the time in the second animation frame after that. So the time is an upper bound of the first frame that shows the feedback.
- Each sample must be 100 milliseconds or less. The test prints one `[feedback]` line for each action and size.

## Acceptance criteria
- AC1: On both boards, a held Move to, drag drop or keyboard reorder shows `aria-busy="true"` and the chip "Saving." on its card only. No status region holds text before the answer. The four `test.fails` marks of `web/src/PendingFeedback.test.tsx` are gone, and the cases pass with no change of their checks.
- AC2: A success removes the pending state when the saved notice shows. A 403, a 409 or a network failure removes it when the failure alert shows.
- AC3: While a board request runs, the Move to and reorder buttons have `aria-disabled="true"` and no `disabled` attribute, and a press sends nothing. The project form "Create", the task form "Create" and the editor "Save" keep the focus during their write. The editor Title is read-only during the save.
- AC4: Each action of the focus target table moves the focus to its named target. Focus that the user moved during the write stays.
- AC5: Each new change of another user adds a new node with the "Changed by" text to the status region of the editor. A reload with the same `change_revision` adds none. The focus stays in the field.
- AC6: After a 409 on Save, the editor form lists the current title next to the kept draft. The next Save clears the list.
- AC7: `input[type="date"]:focus-within` has the page outline.
- AC8: The 11 spec 063 checks run with no `test.fixme` mark and pass, with no change of their checks. They are in `manual-m1-focus.spec.ts` (6), `manual-m3-focus.spec.ts` (1), `manual-m4-reorder-focus.spec.ts` (2), `manual-m4-announce.spec.ts` (1) and `manual-m5-conflict-values.spec.ts` (1).
- AC9: `e2e/tests/feedback-timing.spec.ts` times Move to, drag drop, keyboard reorder and the task-detail Save at 1280 and 375 CSS pixels. It fails when a sample is above 100 milliseconds. The test plan records the numbers.

## Security considerations
- Auth/authz impact: none. The server checks every write as before. The screens change only the focus, the pending state and the announcement.
- Input handling or injection risk: none. The chip and the announcement are fixed texts. A task title shows as React text, as before.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The "Current values" list after a 409 shows the `current` task of the 409 answer. The page shows the same values in its heading after its reload. The list goes with the form.
- File system access impact: none.
- Network or external service impact: none. No new request. The measurement holds a write in the test only.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: an inactive control (`aria-disabled`) is not blocked by the browser. Each handler checks the state itself, and the Vitest cases press inactive controls and expect no request.

## Edge cases
- A drop by pointer: no card button has the focus, so no focus move follows.
- A Move to on the narrow view: the new column is not shown, so the column selector gets the focus.
- A failed Move to: the card stays in its column, and its button keeps the focus.
- A unit that stops early (a denial, a session end or a closed board) still ends the pending state.
- A keyboard reorder that makes the card first: Up is inactive for its position, and it keeps the focus.
- The user moves the focus during the write: the focus stays where the user put it.

## Test guidance
- AC1 -> `web/src/PendingFeedback.test.tsx` (AT-136.2, AT-136.20, AT-136.24), `web/src/BoardPending.test.tsx`
- AC2 -> `web/src/PendingFeedback.test.tsx` (AT-136.3), `web/src/BoardPending.test.tsx`
- AC3 -> `web/src/BoardPending.test.tsx`, `web/src/CloseOutFocus.test.tsx`, the updated assertions of `Board.test.tsx`, `BoardDrop.test.tsx`, `BoardOrder.test.tsx`, `ProjectForm.test.tsx` and `TaskDetail.test.tsx`
- AC4 -> `web/src/CloseOutFocus.test.tsx`, `e2e/tests/manual-m1-focus.spec.ts`, `manual-m3-focus.spec.ts`, `manual-m4-reorder-focus.spec.ts`
- AC5 -> `web/src/CloseOutFocus.test.tsx`, `e2e/tests/manual-m4-announce.spec.ts`
- AC6 -> `web/src/CloseOutFocus.test.tsx`, `e2e/tests/manual-m5-conflict-values.spec.ts`
- AC7 -> `web/src/styles/index.css` (review), the axe scans of `e2e/tests/axe-scan.spec.ts`
- AC8 -> the five e2e files above in `make e2e-dev`
- AC9 -> `e2e/tests/feedback-timing.spec.ts` in `make e2e-dev`

## Decision log
- 2026-12-24: the pending state has no text in the status region. The unchanged AT-136.16, AT-136.21 and AT-136.25 cases of `PendingFeedback.test.tsx` require empty status regions during the hold. The card has `aria-busy` and the visible chip. Refer to the PR draft, "Items for the approver".
- 2026-12-24: every card control of the board is inactive with `aria-disabled` during a board request, not only the focused one. It is one rule with packet 029 and keeps the focus. The e2e helpers of M5 count `aria-disabled` as off.
- 2026-12-24: the announcement uses a new child node for each change. It needs no frame delay, so the text is present at once, as packet 030 tests expect.
