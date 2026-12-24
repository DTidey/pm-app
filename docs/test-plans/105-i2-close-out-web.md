# Test Plan: i2-close-out-web

Path: `docs/test-plans/105-i2-close-out-web.md`

## What changed
- Both boards show a pending state on the card of a held Move to, drag drop or keyboard reorder. The card has `aria-busy="true"` and the chip "Saving.".
- The saved notice or the failure alert ends the pending state.
- During a board request, the Move to and reorder buttons are inactive (`aria-disabled`) and keep the focus. The project form Create, the task form Create and the task editor Save keep the focus during their write.
- Each action of spec 063 item 3 gives the focus to a named control (spec, "Focus targets").
- The task editor adds a new node to its status region for each change of another user.
- After a 409 on Save, the editor form lists the current values.
- A native date field gets the page outline.
- `e2e/tests/feedback-timing.spec.ts` measures AT-136.11.

## Acceptance tests (06)
- Acceptance tests: AT-136 (AT-136.2, AT-136.3, AT-136.11, AT-136.20, AT-136.24) and AT-31 (AT-31.1, AT-31.4, AT-31.7). AT-31.7 and AT-136.9 stay with the screen reader session of David.

| Catalogue case | Tests |
|---|---|
| AT-136.2 | `PendingFeedback.test.tsx` "AT-136.2: a visible pending indicator shows on the board while Move to waits". `BoardPending.test.tsx` "%s board: Move to shows Saving. on the card while it waits, and the saved notice replaces it" (project and team) |
| AT-136.20 | `PendingFeedback.test.tsx` "AT-136.20: ... while a drag drop waits". `BoardPending.test.tsx` "%s board: a drop shows Saving. while it waits, and the 409 alert replaces it" |
| AT-136.24 | `PendingFeedback.test.tsx` "AT-136.24: ... while a reorder waits". `BoardPending.test.tsx` "%s board: a keyboard reorder shows Saving. while it waits, and the 403 alert replaces it" |
| AT-136.3 | `PendingFeedback.test.tsx` "AT-136.3: a failed Move to replaces the pending indicator with the failure state". The 409, 403 and network failure cases of `BoardPending.test.tsx` |
| AT-136.11 | `e2e/tests/feedback-timing.spec.ts`, four tests. Results under "AT-136.11 measurement" |
| AT-31.1 | `e2e/tests/manual-m1-focus.spec.ts` (six cases), `manual-m1-date-outline.spec.ts`, and the main M1 journey |
| AT-31.4 | `manual-m3-focus.spec.ts`, `manual-m4-reorder-focus.spec.ts` (1280 and 375), `manual-m1-focus.spec.ts` "the pending create keeps a visible focus" |
| AT-31.7 (automated part only) | `manual-m4-announce.spec.ts`, `manual-m4-reorder-focus.spec.ts` |
| AT-136.1 (M5 conflicts) | `manual-m5-conflict-values.spec.ts` |

## Acceptance criteria coverage
- AC1: `web/src/PendingFeedback.test.tsx` (the four former `test.fails` cases and the three AT-136.16, AT-136.21 and AT-136.25 cases with empty status regions during the hold). `web/src/BoardPending.test.tsx`, the Move to, drop and reorder cases on both boards.
- AC2: `BoardPending.test.tsx`: the saved notice (Move to), 409 (drop), 403 (reorder) and the network failure (Move to), on both boards. `PendingFeedback.test.tsx` AT-136.3.
- AC3: `BoardPending.test.tsx` "%s board: a press on an inactive control during the write sends nothing". `CloseOutFocus.test.tsx`: the Move to, project form Create, task form Create and editor Save cases check `aria-disabled`, no `disabled` and the focus. `TaskDetail.test.tsx` "the fields are read-only until the save answers". The updated assertions of `Board.test.tsx`, `BoardDrop.test.tsx`, `BoardOrder.test.tsx` and `ProjectForm.test.tsx`.
- AC4: `CloseOutFocus.test.tsx`:
  - "a Move to by keyboard keeps the focus during the write, then gives it to the moved card"
  - "a Move to on the narrow view gives the focus to the column selector"
  - "a keyboard reorder keeps the focus on its button after the card moved"
  - "Clear filters gives the focus to the filter toggle"
  - "the Create button of the task form keeps the focus while the create runs"
  - "the project form takes the focus, and Create project gets it back"
  - "Edit focuses Title, and Edit gets the focus back after Save and after Cancel".
  - In a real browser: `manual-m1-focus.spec.ts`, `manual-m3-focus.spec.ts` and `manual-m4-reorder-focus.spec.ts`.
- AC5: `CloseOutFocus.test.tsx` "a second change of the same user gives a new node in the status region". `manual-m4-announce.spec.ts`.
- AC6:
  - `CloseOutFocus.test.tsx` "a Save conflict keeps the draft and lists the current title in the form"
  - `CloseOutFocus.test.tsx` "the next Save clears the current values of an earlier conflict"
  - `manual-m5-conflict-values.spec.ts`.
- AC7: `e2e/tests/manual-m1-date-outline.spec.ts` reads the computed outline of each focused date field: solid, 3 pixels. The Vitest environment empties a CSS import, so no Vitest case reads the rule.
- AC8: the 11 spec 063 cases run in `make e2e-dev` with no `test.fixme` mark.
- AC9: `e2e/tests/feedback-timing.spec.ts` in `make e2e-dev`.

## Edge cases
- From spec:
  - A drop by pointer moves no focus: "a Move to started with no focused card button moves no focus".
  - The narrow view: "a Move to on the narrow view gives the focus to the column selector".
  - A failed Move to keeps the card and its focused button: the 403 case of `BoardPending.test.tsx` ends with the card in place.
  - A unit that stops early ends the pending state: the `finally` of `useBoard()`. The network failure case covers a rejected fetch.
  - A reorder that makes the card first: the button is inactive for its position and still focusable. "a keyboard reorder keeps the focus on its button after the card moved" checks it.
- Additional adversarial cases:
  - Only the card of the write is pending. No status region holds text during the hold (`BoardPending.test.tsx`, Move to).
  - A press on an inactive Move to or reorder button of another card during the write sends nothing and starts no second pending state.
  - Focus that the user moved during the write stays: "focus that the user moved during a Move to stays where the user put it".
  - A reload with the same `change_revision` adds no node, so it announces nothing again.
  - The next Save clears the current values of an earlier conflict.
  - A network failure (a rejected fetch) ends the pending state with "The move failed. The board is reloaded.".

## Changed checks of existing tests
- Eight Vitest tests read the native `disabled` property of a card button, the project form Create or the editor Save during a write. They now read `aria-disabled="true"`. The Title check reads `readOnly`. The intent "the control waits" stays.
- `e2e/tests/manual-support.ts` `controlsOf()` and `manual-m5-held.spec.ts` `boardControls()` count `aria-disabled="true"` as off, as well as `disabled`.
- `manual-m1-focus.spec.ts` "the pending create keeps a visible focus": after the release, the test waits for the answer before it removes the route. Create is then no longer inactive. The focus check does not change. Refer to `log/105-i2-close-out-web.md`.
- `manual-m4-reorder-focus.spec.ts`: each step waits for the background reload of its own board frame (`settledPage`), as the M1 to M4 journeys do. The order and focus checks do not change.

## AT-136.11 measurement
- Source: the final `flock /dev/shm/pm-e2e.lock make e2e-dev` run on 2026-12-24, Chromium of the runner image, `feedback-timing` project.
- Each number is the time from the input event to the second animation frame after the feedback showed. So each number is an upper bound of the first frame with the feedback.
- UX-01 target: pending feedback within 100 ms of the input. Five samples for each action and size. Every sample meets the target.

| Action | Size (CSS pixels) | Samples (ms) | Median (ms) | Max (ms) | Target met |
|---|---|---|---|---|---|
| Move to | 1280 | 33.6, 29.2, 26.1, 32.6, 26.7 | 29.2 | 33.6 | Yes |
| Drag drop (to another column) | 1280 | 31.5, 19.0, 27.7, 27.9, 32.1 | 27.9 | 32.1 | Yes |
| Keyboard reorder | 1280 | 27.9, 21.4, 47.0, 23.8, 52.2 | 27.9 | 52.2 | Yes |
| Task-detail Save | 1280 | 33.1, 21.5, 24.0, 31.0, 26.8 | 26.8 | 33.1 | Yes |
| Move to | 375 | 30.4, 25.6, 28.4, 27.2, 16.8 | 27.2 | 30.4 | Yes |
| Drag drop (in the same column) | 375 | 23.2, 27.2, 24.1, 25.4, 29.2 | 25.4 | 29.2 | Yes |
| Keyboard reorder | 375 | 26.9, 29.4, 25.8, 30.1, 22.9 | 26.9 | 30.1 | Yes |
| Task-detail Save | 375 | 31.2, 27.7, 37.3, 23.8, 23.9 | 27.7 | 37.3 | Yes |

- An earlier run of the same spec with `--repeat-each 2` passed both repeats. The second repeat ran while `make lint` and `make security` loaded the host. Its highest sample was 84.8 ms (a task-detail Save at 1280 pixels).
- Not measured: Edge, Firefox, Safari and mobile Safari or Chrome of 04 section 6.2. The runner has Chromium only (DEC-11).

## Commands
- `npm --prefix web test`, `npm --prefix web run typecheck`, `npm --prefix web run lint`
- `make lint`, `make test`, `make security`, `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`

## Notes
- Flaky risks:
  - The timing test runs on a shared host. A 100 ms limit leaves a wide margin over the measured numbers. A failure under load must be run again alone, and both results reported.
  - A board press during the background reload after an own write does nothing (packet 029). The e2e steps wait for that reload with `settleAfterWrite()`.
- Determinism considerations:
  - Each write of the e2e tests is held with `page.route`, so the pending state is stable while the test reads it.
  - jsdom keeps the focus on a disabled button, so the Vitest cases also read the attributes. The browser cases prove the focus.
