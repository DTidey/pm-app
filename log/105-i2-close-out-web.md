# Packet 105: Increment 2 close-out web packet

## 2026-12-24: the pending state and its end
- The pending card ID lives in `useBoard()`. The `move` and `reorder` callers set it at the input, before the unit runs. So the chip shows in the render of the input, also when the unit waits in the queue.
- The state ends when the board reports the result, not when the write answers:
  - Success: with the first saved notice ("The move is saved." or the reorder notice).
  - Failure: with the failure alert after the reload. So the failure state replaces the pending state with no empty gap (AT-136.3).
  - A `finally` on the unit ends it for every early stop: a denial, a closed board, a session end or a stale unit. `settle()` clears only its own card, so a late `finally` cannot clear a newer write.
- One write runs at a time, so one card ID is enough.

## 2026-12-24: no pending text in the status region
- The brief asks for the pending and the result in the board status region, once.
- `PendingFeedback.test.tsx` cases AT-136.16, AT-136.21 and AT-136.25 pass on main. During the hold, they check that every `role="status"` region is empty. The brief also says not to change what the cases check.
- A pending text in the status region fails these three cases. So the pending state has `aria-busy="true"` on the card and the visible chip "Saving.", and no status text. The result shows once, as before.
- This is an item for the approver. A later packet can change the three checks to "no saved message" and announce the pending state politely.
- `aria-busy` is the indicator that `pendingIndicators()` of packet 080 accepts. The chip is the visible part (DEC-50.7: disabled buttons alone do not count).

## 2026-12-24: aria-disabled for every card control
- Spec 063 recommends `aria-disabled` "for the focused control". The board now uses it for every Move to and reorder button while a board request runs.
- Reason: one rule with packet 029 (background work). A per-button rule needs the focused element in the render, which is not pure.
- Effect on the tests:
  - Eight Vitest tests read the native `disabled` property during a write. They now read `aria-disabled`, and the Title check of the editor reads `readOnly`. The intent "the buttons wait" stays. A press on an inactive button sends nothing (`BoardPending.test.tsx`).
  - The e2e helpers `controlsOf()` (`manual-support.ts`) and `boardControls()` (`manual-m5-held.spec.ts`) read only the native property. They now also count `aria-disabled="true"` as off.
  - Playwright `toBeDisabled()` and `toBeEnabled()` already read `aria-disabled`.
- Refresh and Load more keep `disabled`. They are reads, and the brief scopes the rule to writes.

## 2026-12-24: the focus after a keyboard reorder
- With `aria-disabled`, the button keeps the focus during the write. React then moves the card node in the list, and the browser drops the focus of a moved node.
- `useCardFocus()` in `Board.tsx` remembers the focused card button at the input. After each render, when the focus is on the page, it focuses the same button again. When the button has gone (a Move to), it focuses the title link of the card in its new column. With no such card, it uses the column selector or the board heading when the board is idle.
- It acts only when the focus is on the page, so focus that the user moved stays.

## 2026-12-24: the announcement of each change
- The brief offers two ways: name the change, or clear the region and set it on the next frame.
- `TaskLive.test.tsx` (packet 030) reads the "Changed by" text at once after the reload. A frame delay breaks these checks.
- So the region keeps its element, and the text sits in a child `span` with the key `change_revision`. Each change replaces the child node. The `aria-relevant` default "additions text" announces an added node.
- The e2e recorder of packet 063 counts an added node in a region as an announcement, so `manual-m4-announce.spec.ts` passes as written.

## 2026-12-24: the current values after a conflict
- After a 409, the form takes the current task as its base. The page reloads the task, so `changed` is false, and the live list was empty.
- The form now keeps `conflictValues`: `currentValues(old base, current)`. A live change after it shows its own list, as before. The next Save clears it.

## 2026-12-24: the date field outline
- `input[type="date"]:focus-within` gets the outline of `:focus-visible` in the base layer of `index.css`.
- The Vitest environment empties a CSS import, also with `?raw`. So the test is a Playwright check: `manual-m1-date-outline.spec.ts` reads the computed outline of each focused date field.

## 2026-12-24: the pending create check of spec 063
- With the fix, `manual-m1-focus.spec.ts` "the pending create keeps a visible focus" passed its focus check. Then it failed with `route.continue: Route is already handled!`.
- Cause: the test released the held create and removed the route at once. The held handler then continued a route of a removed handler.
- `manual-m5-held.spec.ts` waits for the answer after the release. The test now does the same before `held.stop()`. The focus check does not change.
- The form of the test names no team, so the server refuses the create with 422. So the wait is for any answer: Create is no longer inactive. A first version waited for "Task T-n created." and failed.

## 2026-12-24: the reorder focus check at 375 pixels
- With the fix, the focus check passed for three steps. The fourth press did nothing, and the order poll timed out.
- Cause: the own board frame of each reorder starts a background reload 300 ms later. A press during it does nothing (packet 029). `waitIdle()` can pass before the frame arrives.
- Before this packet, the lost focus made a long Tab walk from the start of the page, which hid the race.
- Each step now waits for that reload with `settledPage()` and `settle(since)`, as the M1 to M4 journeys do. The checks do not change.

## 2026-12-24: the AT-136.11 measurement
- Input: the `timeStamp` of the keydown of Enter or of the drop. A `focus()` before the input is no input event.
- End: a MutationObserver sees the feedback. The time is read in the second animation frame after that. The first frame with the feedback is presented by then, so the number is an upper bound.
- The runner has Chromium only (DEC-11). The other browsers of 04 section 6.2 are not timed. The two sizes are those of the manual sessions.
- The phone board shows one column, so its drag drop is a reorder by drag in the same column.
- Each board sample waits for the background reload of its own write (`settleAfterWrite()`), so the next press is not ignored.
- The drag starts on the card ID text, as `team-board-order.spec.ts` does. On the wide board, the centre of a card can be on its Move to row, and a press on a button starts no drag. A first run hung there, because it waited for the held write with no limit. The test now polls the held count with the expect limit.
