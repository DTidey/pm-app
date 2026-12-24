## Summary

- Spec: `docs/specs/105-i2-close-out-web.md`
- Test plan: `docs/test-plans/105-i2-close-out-web.md`
- PR draft: `.ai/pr-description/105-i2-close-out-web.md`
- Step 2 of section 10.5 of `docs/reviews/increment-2-acceptance.md` (David, PM-303 A). It closes the four Fail cases AT-136.2, AT-136.3, AT-136.20 and AT-136.24, and the Gap case AT-136.11.
- The project board and the team board show a pending state on the card of a held Move to, drag drop or keyboard reorder. The saved notice or the failure alert replaces it.
- The packet fixes the spec 063 focus and announcement defects before the screen reader session of David. These are items 1, 3, 4 and 5, and the CSS rule of item 2.
- No API change, no migration and no new dependency.

## Changes

- `web/src/useBoard.ts`: the pending card of a write. It starts at the input and ends with the saved notice or the failure alert.
- `web/src/BoardCard.tsx`, `BoardColumn.tsx`, `Board.tsx`: the card has `aria-busy` and the chip "Saving.". `useCardFocus()` gives the focus back after a Move to or a keyboard reorder.
- `web/src/BoardCard.tsx`, `ReorderControls.tsx`: Move to and reorder buttons are inactive with `aria-disabled` during a board request, not disabled.
- `web/src/ProjectForm.tsx`, `TaskForm.tsx`, `TaskEditForm.tsx`, `TaskDetail.tsx`: Create and Save keep the focus during their write. Edit is inactive, not disabled.
- `web/src/ProjectList.tsx`, `TaskDetail.tsx`, `BoardFilterBar.tsx`: the focus targets of Create project, the project form, Edit, Save, Cancel and Clear filters.
- `web/src/TaskEditForm.tsx`: a new status node for each live change, and the current values after a 409.
- `web/src/components/ui/badge.tsx`: the `pending` variant. `web/src/styles/index.css`: the pending card border and the date field outline.
- Tests: `web/src/BoardPending.test.tsx` and `web/src/CloseOutFocus.test.tsx` (new). The four `test.fails` marks of `PendingFeedback.test.tsx` are gone. Eight existing Vitest tests read `aria-disabled` or `readOnly` in place of `disabled`.
- e2e: `feedback-timing.spec.ts` with the project `feedback-timing`, and `manual-m1-date-outline.spec.ts` (new). The 11 spec 063 checks run with no `test.fixme`. The M5 helpers count `aria-disabled` as off.

## Acceptance criteria

- [x] AC1: On both boards, a held Move to, drag drop or keyboard reorder shows `aria-busy="true"` and the chip "Saving." on its card only. No status region holds text before the answer. The four `test.fails` marks of `web/src/PendingFeedback.test.tsx` are gone, and the cases pass with no change of their checks.
- [x] AC2: A success removes the pending state when the saved notice shows. A 403, a 409 or a network failure removes it when the failure alert shows.
- [x] AC3: While a board request runs, the Move to and reorder buttons have `aria-disabled="true"` and no `disabled` attribute, and a press sends nothing. The project form "Create", the task form "Create" and the editor "Save" keep the focus during their write. The editor Title is read-only during the save.
- [x] AC4: Each action of the focus target table moves the focus to its named target. Focus that the user moved during the write stays.
- [x] AC5: Each new change of another user adds a new node with the "Changed by" text to the status region of the editor. A reload with the same `change_revision` adds none. The focus stays in the field.
- [x] AC6: After a 409 on Save, the editor form lists the current title next to the kept draft. The next Save clears the list.
- [x] AC7: `input[type="date"]:focus-within` has the page outline.
- [x] AC8: The 11 spec 063 checks run with no `test.fixme` mark and pass, with no change of their checks. They are in `manual-m1-focus.spec.ts` (6), `manual-m3-focus.spec.ts` (1), `manual-m4-reorder-focus.spec.ts` (2), `manual-m4-announce.spec.ts` (1) and `manual-m5-conflict-values.spec.ts` (1).
- [x] AC9: `e2e/tests/feedback-timing.spec.ts` times Move to, drag drop, keyboard reorder and the task-detail Save at 1280 and 375 CSS pixels. It fails when a sample is above 100 milliseconds. The test plan records the numbers.

## Security review

- [x] Security considerations were reviewed and updated in the linked spec.
- [x] No meaningful security impact. The server checks every write as before. No new request, route or package.
- Reviewer focus: an inactive control (`aria-disabled`) is not blocked by the browser. Each handler checks the state, and the Vitest cases press inactive controls and expect no request.

## Tests

- Vitest: 22 new tests in `BoardPending.test.tsx` (10) and `CloseOutFocus.test.tsx` (12). The four former `test.fails` cases pass.
- Playwright: `feedback-timing.spec.ts` (4 tests) and `manual-m1-date-outline.spec.ts` (1 test) are new. The 11 spec 063 cases run.
- AT-136.11 numbers: refer to the test plan, "AT-136.11 measurement".

## Items for the approver

- The pending state has no text in the board status region. The brief asks for it there.
  - Reason: the unchanged cases AT-136.16, AT-136.21 and AT-136.25 of `PendingFeedback.test.tsx` require every status region to be empty during the hold. The brief says not to change what the cases check.
  - The card has `aria-busy="true"` and the visible chip "Saving.". The result shows once, as before.
  - Options: A. accept the chip and `aria-busy` as the pending state. B. a later packet changes the three checks to "no saved message" and announces the pending state politely. Recommendation: A for Increment 2. The screen reader session can show whether B is needed.
- Every Move to and reorder button of the board is inactive with `aria-disabled` during a board request, not only the focused one. Spec 063 recommended it "for the focused control". One rule with packet 029 is simpler and keeps the focus in each case.
  - So eight Vitest tests and the M5 e2e helpers `controlsOf()` and `boardControls()` now count `aria-disabled` as off. They read only the native `disabled` before.
- Two spec 063 cases needed a change of their set-up, not of their checks:
  - `manual-m1-focus.spec.ts` "the pending create keeps a visible focus": its focus check passed, then it failed with `route.continue: Route is already handled!`. The test removed the route while the held create still ran. It now waits for the answer first, as `manual-m5-held.spec.ts` does. The form names no team, so the answer is a 422.
  - `manual-m4-reorder-focus.spec.ts` at 375 pixels: the focus check passed for three steps. The fourth press came during the background reload of the own board frame, and the board ignored it (packet 029). Before this packet, the lost focus made a long Tab walk that hid the race. Each step now waits for that reload with `settledPage()`, as the M1 to M4 journeys do.
- AT-136.11 is a Chromium measurement at two sizes. The runner has Chromium only (DEC-11). Edge, Firefox and Safari of 04 section 6.2 are not timed. Each number is an upper bound (the second frame after the change). The catalogue lists AT-136.11 as MANUAL. The rerun of section 10.5, step 4, decides whether this automated record is the evidence.
- The announcement fix replaces a child node of the status region for each change, keyed by `change_revision`. It does not clear the region for a frame. Packet 030 tests read the text at once, and a frame delay breaks them. The screen reader session can confirm that NVDA announces the replaced node.

## Not in this PR (Follow-ups)

- The outcomes of AT-31.7 and AT-136.9. David's screen reader session decides them (section 10.5, step 3).
- The catalogue, the run record and the decision register. Packet 106 records DEC-54. The rerun of section 10.5, step 4, records the new results.
- Refresh and Load more keep `disabled` while a board request runs. A focused Refresh or Load more can still lose the focus. They are reads, not writes, so the brief left them out.

## Checks

All checks ran on the final branch. The branch starts at `1382616` (origin/main).

- `make lint`: passed (ruff, ruff format, mypy, import-linter, tsc and ESLint).
- `make test`: pytest 5160 passed (34 minutes, host load average 3 to 13). Vitest 1497 passed and 2 failed, in 72 files. Each failure is a known timing flake under load:
  - `src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it". At line 679, `aria-disabled` was still null (the background transition of packet 029). Packet 101 lists it as a load flake. Alone: passed 3 times out of 3. The whole file: 72 passed.
  - `scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error": a 5-second timeout. Alone: 6 passed.
  - `make` stopped after Vitest, so the two last steps ran alone: `npm --prefix web run build` passed, and `npm --prefix web run check:no-eval` passed.
- `make security`: passed. Bandit found nothing. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and in `e2e/`.
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 141 passed in 15.7 minutes, none skipped. The axe scans found 0 violations. The cleanup left no container, network, volume, image tag or folder of the run.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
