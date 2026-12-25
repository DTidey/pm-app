# Test Plan: live-timing-flakes

Path: `docs/test-plans/119-live-timing-flakes.md`

## What changed
- `web/src/Board.tsx`, `useCardFocus()`: a keep acts only after a render that saw its write (`started`). An effect of an older render leaves the keep alone.
- `web/src/CloseOutFocus.test.tsx`:
  - the new helper `pressInCommitOf()` presses Enter in the microtask after the commit that shows a text, before React runs the effects of that commit
  - a new test for a key press before the effects of the board answer, for the `wide` and the `narrow` view.
  - Tests 1 and 2 do not change.
- `web/src/BoardLive.test.tsx`, test 3: a `waitFor` on `aria-disabled="true"` replaces the check at once. The focus check runs before and after the wait.
- `web/src/DiscussionPurge.test.tsx`, test 4: a `findByText` of the hidden-comment text comes before the check of the form text.
- No retry, `skip`, `todo`, `test.fails` or longer timeout is added.

## Acceptance tests (06)
- AT-31 (C / P): keyboard focus during a write and during background work (KX-09, KX-10).
- AT-87 (C): no preview before `subscribed`.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-31 | A Move to by keyboard keeps the focus, then gives it to the moved card | Vitest, jsdom | `CloseOutFocus.test.tsx` "a Move to by keyboard keeps the focus during the write, then gives it to the moved card" (not changed) |
| AT-31 | The narrow view gives the focus to the column selector | Vitest, jsdom | `CloseOutFocus.test.tsx` "a Move to on the narrow view gives the focus to the column selector" (not changed) |
| AT-31 | The same, with the key press before the effects of the board commit | Vitest, jsdom | `CloseOutFocus.test.tsx` "a Move to pressed before the effects of the board answer still moves the focus" (`wide`, `narrow`) |
| AT-31 | A focused button keeps the focus during a live reload | Vitest, jsdom | `BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" |
| AT-87 | No preview before `subscribed`, the preview after it | Vitest, jsdom | `DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed" |

## Acceptance criteria coverage
- AC1: the new test, two cases:
  - `wide`: the focus stays on the Blocked button during the held write. Then it goes to the title link of T-1 in the Blocked column.
  - `narrow`: the focus stays on the Done button during the held write. Then it goes to the column selector `board-column-choice`.
  - The board answer commits outside `act`, as a fetch answer does in the browser. A `MutationObserver` sees the commit and presses Enter in its callback.
- AC2: test 3, `aria-disabled="true"` by `waitFor`. Then the focus, `disabled` false, the click, the reload, the focus again, `aria-disabled` null and no `POST`.
- AC3: test 4, `findByText(SECRET)` in the form. The checks before `subscribed` do not change.
- AC4: the diff adds no timeout option, retry, `skip`, `todo` or `test.fails`. Each focus check names one element.
- AC5: repeat runs below.

## Adversarial cases
- The key press comes in the microtask after the board commit, the earliest point that a user can act (AC1, both views).
- The held write of AC1: the focus check runs during the write and after it, so a keep that acts too early also fails.
- The `narrow` case of AC1: the moved card is not shown, so only the column selector is a right target. `<body>` and the board heading fail.
- Test 3 checks the focus before and after the wait for the transition. A focus loss during the start of the background work fails.

## Negative checks
- The new AC1 test on the code before this packet (`Board.tsx` of `c702e18`): 5 of 5 runs failed, both cases:
  - `wide`: `expected <body><div>…(1)</div></body> to be <a …(1)></a>`
  - `narrow`: `expected <body><div>…(1)</div></body> to be <select …(4)>…(4)</select>`.
- Test 3: an uncommitted probe file held 40 copies of the old test. Under 4 busy CPU loops, it failed 9 of 40 at `expect(button().getAttribute("aria-disabled")).toBe("true")` with `expected null to be 'true'`. With the wait of this packet, the same probe passed 40 of 40.
- Test 4: an uncommitted probe held the second options answer. After `openPreview()`, the form text was `Move toChoose a destinationIntranet refresh (P-2)The choices are being refreshed.Move taskCancel`. This is the received text of the packet 118 failure. After the answer, the form showed the comment.

## Evidence of each cause
- Tests 1 and 2: the whole `CloseOutFocus.test.tsx` file failed 4 of 12 runs on `c702e18`. Test 1 failed in all 4, test 2 in 1 of them.
- An uncommitted probe logged each run of the effect of `useCardFocus()`, with the time of its render. In a failed run under 4 busy CPU loops:
  - the keep was set at 1938.6 milliseconds
  - an effect ran at 1939.4 milliseconds with `busy` false and the button focused. Its render was at 1900.3 milliseconds. It cleared the keep
  - the render of the write (`busy` true) came at 1940.4 milliseconds. Its effect found no keep.
- Test 3: the logs of packets 109 and 118 fail at line 683, `expected null to be 'true'`.
- Test 4: the log of packet 118 fails at line 336 with the text above. In 120 runs of the old test alone, under 4 busy CPU loops, it passed 120 of 120. So the window is short, and the probe forced it.

## Repeat runs
- `vitest --repeat` is not used. A shell loop ran 20 separate Vitest runs of each changed file under 4 busy CPU loops (`python3 -I -c 'while True: pass'`, 6 cores).
- `CloseOutFocus.test.tsx` (tests 1 and 2 and the new AC1 test): 20 of 20 passed (load 6.8 at the end).
- `BoardLive.test.tsx` (test 3): 20 of 20 passed (load 10.0).
- `DiscussionPurge.test.tsx` (test 4): 20 of 20 passed (load 8.7).
- The whole Vitest suite: 3 of 3 runs passed, 1535 tests each, at load 8.9 to 9.7.

## Timeouts
- No timeout, delay or limit was raised. The new waits use the default limit of Testing Library.
