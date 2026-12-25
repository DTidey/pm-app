# Packet 119: Vitest focus and live timing flakes

## 2026-12-25: tests 1 and 2, why the fix is in the application

- The whole `CloseOutFocus.test.tsx` file failed 4 of 12 runs on `c702e18` with no extra load. The narrow test failed in each of the 4. The wide keyboard test failed in 1. Each failure was a `waitFor` that ran out on `<body>`, so the focus never came.
- An uncommitted probe logged each run of the effect of `useCardFocus()` and each keep. A failed run showed an effect after the keep with `busy` false and the button still focused. That effect belonged to a render 39 milliseconds older. It cleared the keep, so nothing moved the focus when the button left with the card.
- Why the effect runs late: React runs the passive effects of a commit outside a discrete event in a later task. In Node, that task uses `setImmediate`. Before React renders a new update, it runs the effects that still wait. Testing Library ends each `findBy` with a `setTimeout(0)`. Its order against the `setImmediate` of React depends on the loop phase and the time, so the window opens more often under load.
- The browser has the same window: a key press just after a board answer renders. So the focus can really fall to the page body. This is a KX-09 defect, not only a test race.
- Options:
  - Wait in the test for the effects, for example an `act()` after `findByText`. It hides the defect. Rejected.
  - A ref with the current `busy`, set in the render. The old render still had `busy` false, so it does not help.
  - A render counter: the keep records it, and an effect of an older render does nothing. It needs a side effect in the render.
  - `started`: the keep acts only after a render that saw `busy` true. Chosen. Each keep comes right before `board.move()` or `board.reorder()`, and both set `busy` in the same event. So the render of the write always sees `busy` true.
- The new test presses Enter inside a `MutationObserver` callback, the microtask after the commit of the board answer. That commit runs outside `act` because the `asyncWrapper` of Testing Library sets the act environment to false. The callback sets it to true around `pressEnter()`, so the key press runs in `act` as in the other tests.
- On the old `Board.tsx`, the new test failed 5 of 5 for both views, with the messages of CI.

## 2026-12-25: test 3, why the test waits

- The two full-run failures (packets 109 and 118) both stop at line 683: `aria-disabled` was `null`, not `"true"`.
- `useSerialQueue()` sets `working` in a transition when background work starts (packet 091). The fetch of the column reload starts at once. So the test can see the read before the commit of `working`.
- A probe file with 40 copies of the old test failed 9 of 40 at that line under 4 busy CPU loops. With a `waitFor` on `aria-disabled`, it passed 40 of 40.
- The click before the transition is also a race: the handler then sees `working` false and sends the move. The wait puts the click after the commit, which is the state that the test describes.
- The check after the reload (`aria-disabled` null after "Renamed") did not fail in the probe or in a log. The live column answer paints with `flushSync`, and `working` ends a few microtasks later. That check stays as it was, to keep the change small. Refer to "Not in this PR" in the PR draft.

## 2026-12-25: test 4, why the test waits

- The packet 118 failure received the form text with "The choices are being refreshed." and no comment.
- `subscribed` reloads the task (RT-07). The choices reload after each task load (`usePreviewLoad`). The form shows the preview only for the options answer of the current task load. Between the two answers, the form opens with the refresh status.
- `openPreview()` waits only for the Change project button, which the first answer shows.
- A probe that held the second options answer gave exactly the text of the failure.
- The fix waits for the comment text in the form. The checks before `subscribed` stay.
- The test "AT-87: a task opened while the socket waits after 4003 loads no preview" has the same pattern. It is outside the brief, so it does not change here.

## 2026-12-25: the e2e failure of the first run

- The first `flock /dev/shm/pm-e2e.lock make e2e-dev` failed 1 of 142: `manual-m1-keyboard-reorder.spec.ts`, "the board after to bottom". The board kept the "to top" order.
- The change of this packet acts on the same keep for a reorder, so the trace was read first:
  - three reorder requests went out (down, up, to top). The fourth press, Space on "Move T-123 to bottom", sent nothing
  - the page snapshot shows that button with the focus, and the status "T-123 moved to the top."
  - the Space came about 0.41 seconds after the "to top" Enter, that is about 46.565 seconds on the network clock. The own-write live column reload ran from 46.530 to 46.589 seconds.
- During background work the board controls stay focusable and ignore the action (packet 029). So the press reached the right button and the board ignored it by design.
- `waitIdle()` passed in the gap between the follow-up board read (ended about 46.408 seconds) and the live reload. Packet 105 met the same race in other e2e tests and added `settleAfterWrite()`. This test does not use it.
- The keep of this packet changes nothing in that window: the focus was where packet 105 puts it. The `e2e/` files are outside this packet, so the follow-up goes to the PR draft. The suite ran again.
