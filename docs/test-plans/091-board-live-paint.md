# Test Plan: board-live-paint

Path: `docs/test-plans/091-board-live-paint.md`

## What changed
- `web/src/useBoard.ts`: a column answer keeps the shown object of each equal card (`keepEqual`). The column reload applies its answer with `flushSync`. `working` is a state that turns on in a transition for background work and turns off at once.
- `web/src/BoardCard.tsx` (new): the memoised card. `web/src/boardCardActions.ts` (new): the stable card handlers.
- `web/src/BoardColumn.tsx` and `web/src/Board.tsx`: the cards render through `BoardCard` with the stable handlers.
- New Vitest file `web/src/BoardLivePaint.test.tsx`.
- No change in `e2e/`, `api/` or spec 033.

## Acceptance tests (06)
- AT-130 (C, the live-update metric, section 5.14): the board samples. `make measure-at130` measures them. The measurement does not change.
- AT-62 and AT-96 (live board parts) and AT-108 run unchanged in the existing Vitest and Playwright cases.

## Acceptance criteria coverage
- AC1: `BoardLivePaint.test.tsx`:
  - "an equal card of a column answer keeps the shown object"
  - "a card with a changed revision replaces the shown object", and the same case for the title and the assignees
  - "the answer decides the order and the cards"
- AC2: `BoardLivePaint.test.tsx` "a live reorder renders the moved cards again, not the unchanged cards". A module mock counts the renders of each card. It keeps the memo comparison of `BoardCard`.
- AC3: `BoardLivePaint.test.tsx`:
  - "a reorder action after a live reorder uses the new neighbours"
  - "a title link after a live reorder opens the task with the board return state"
- AC4: `BoardLivePaint.test.tsx` "a click during a live reload before the held render runs after the reload". It also checks that the move does not go out before the reload answers. The full Vitest suite runs unchanged, in particular:
  - `BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" (packet 029, AC10)
  - `BoardLive.test.tsx` "no board control becomes disabled during a %s" (packet 029, AC10)
  - the drag cases of `BoardLive.test.tsx`, `LiveGap.test.tsx`, `LiveGapTabs.test.tsx` and `BoardDrop.test.tsx`
  - the order cases of `BoardOrder.test.tsx` and the purge cases of `AppLive.test.tsx` and `AppFirstRender.test.tsx`
- AC5: the Chromium benchmark of `log/091-board-live-paint.md`, development build, no throttling. Manual.
- AC6: `flock /dev/shm/pm-e2e.lock make measure-at130`. Manual, needs Docker. The PR draft gives the result.
- AC5 (jsdom part): `BoardLivePaint.test.tsx` "a live column answer shows before the held render".
- AC7: `BoardLivePaint.test.tsx`:
  - "a denied live column reload removes the cards before the held render"
  - "a purge during a live reload removes the cards before the held render"

## The timing cases in jsdom
- The timing cases deliver the frame and the answer outside act, and await microtasks only.
- React renders a default or a transition update only in a later task of its scheduler. So a change that shows after microtasks only has rendered at once.
- jsdom cannot show a held render that is already in progress. A render of a few cards takes no time slice. The Chromium benchmark of the log is the only cover of that part.
- Spec behaviour 5 (the end of the work renders at once) has no jsdom timing case. In round 1, a transition for the end made 17 drag and focus cases fail. Those cases are its cover.

## Proof that the tests fail without the fix
- Round 2: with `ctx.apply` for the column answer, "a live column answer shows before the held render" fails. With `ctx.apply` for a denied column reload, the denial case fails. Without `flushSync` in the purge of `Board.tsx`, the purge case fails.
- With `keepEqual` removed from `setColumn()` (each answer card a new object), "a live reorder renders the moved cards again, not the unchanged cards" fails. T-2 then renders once more than the In Progress card.
- `make e2e-dev` found the first version of AC4 wrong: a queue guard ignored a keyboard reorder of AT-96.1 before `aria-disabled` showed. The guard is gone, and `manual-m1-keyboard-reorder.spec.ts` is the browser check of AC4.

## Edge cases
- From spec:
  - A card with a changed field is a new object (AC1).
  - A card that leaves the column goes, and a new card comes in (AC1).
  - A move reloads two columns in one batch. The existing live move cases cover it.
  - A drag that ends in an effect starts the held reloads. The live unit waits one microtask before `removeLeft()`. The drag cases of `BoardLive.test.tsx` cover it.
- Additional adversarial cases:
  - A changed title or assignee list with the same revisions is still a new object (AC1).
  - The stable reorder handler of a card that did not render again uses the new neighbours (AC3).
  - The stable title link of a card that did not render again uses the current return state (AC3).
  - A click on a control while the queue holds a unit, before `aria-disabled` shows, runs after the reload and not before (AC4).

## Notes
- Flaky risks: the render count case compares counts between cards, not fixed numbers. The held flags can render once or twice, and the case still holds.
- Determinism considerations: the case for AC4 uses fake `setTimeout` only, as the debounce case of `BoardLive.test.tsx` does.
- Benchmark numbers depend on the host. The log gives each run with its throttling.

## Commands
- `npm --prefix web test`
- `UV_NO_SYNC=1 make lint`, `UV_NO_SYNC=1 make test`, `UV_NO_SYNC=1 make security`, `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev` and `flock /dev/shm/pm-e2e.lock make measure-at130`
