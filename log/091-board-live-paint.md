# Packet 091: faster board paint of live moves

## 2026-12-23: the cause, from the row 7 run

- Run: `make measure-at130` on `85bf841`, 2026-12-22 23:02 UTC, result folder `bf4f2c972f90`. The Playwright folder holds no trace, so the proxy log of `stack.log` gives the timeline.
- The proxy log shows the column reads of B for each normal board change. These are the browser requests of `/board/columns/<status>` with a page of 50 cards (about 19 KB).
- The start of a read is the log time minus the request time.
- The 60 normal moves, from the frame on B:

| Step | Median | Max |
|---|---|---|
| Frame to the start of the To Do read | 304 ms | 571 ms |
| To Do read on the server | 23 ms | 38 ms |
| To Do answer to the start of the In Progress read | 252 ms | 696 ms |
| In Progress read on the server | 24 ms | 41 ms |
| In Progress answer to the paint | 153 ms | 393 ms |

- Example `c2`: frame at 0 ms, To Do read 305-327 ms, In Progress read 499-527 ms, paint 758 ms.
- A reorder (`c7`): one To Do read at 305-329 ms, paint 678 ms.
- The server is fast. About 400 ms of each move is browser time between and after the two answers.
- In the code, the read of In Progress follows the To Do answer in microtasks. So a gap of 250 ms means that the main thread was busy when the To Do answer came.

## 2026-12-23: benchmark in Chromium

- Throwaway harness (not committed): `Board` with a real `LiveClient` on a fake socket and a mocked API. Four columns of 1250 cards, 50 loaded in each, a contributor (Move to and reorder controls on each card), 20 ms for each answer. The paint check is the one of `at130.spec.ts`: a `MutationObserver`, then the next animation frame.
- It runs in a private image built from `e2e/Dockerfile` (`p091-bench-playwright:local`), with no network. CDP CPU throttling emulates a slower host.
- The AT-130 stack serves `web/` through the Vite development server (`web-dev` target), so B runs the React development build with StrictMode. The benchmark therefore uses a development build too. A production build is about 3 times faster.
- Base `8db610c`, development build, no throttling: moves median 715 ms (p95 798), reorders median 609 ms (p95 685). This is close to row 7 (761 ms and 674 ms), so the harness reproduces the problem.
- A Chromium trace (production build, 4x throttling) of one move, from the end of the 300 ms window:
  - 0-74 ms: React renders all 200 cards, because `working` turned on and each card gets the held flags.
  - 74-100 ms: the commit of that render, then 40 ms of style recalculation (1400 `aria-disabled` changes) and 15 ms of paint.
  - 167 ms: the To Do answer renders, 7 ms, then 20 ms of style recalculation.
  - Later, the In Progress answer, then the same full render again when `working` turns off.

## 2026-12-23: the steps of the fix, with numbers

Production build, 4x throttling, 20 moves and 10 reorders, median and p95:

| Variant | Moves | Reorders |
|---|---|---|
| Base | 529, 587 | 450, 516 |
| Memoised cards and equal-card reuse only | 500, 559 | 499, 547 |
| Plus `working` in a transition, and `flushSync` for the column answer | 409, 429 | 347, 355 |
| Plus a boolean `working` that changes only at the start and the end of the work (final) | 391, 399 | 341, 345 |

- Memoised cards alone did not help: the full render of the held flags still came first.
- A transition alone did not help either. React does not let a default update interrupt a transition render (the lane rule in `getNextLanes`). So the To Do answer waited behind the held render. `flushSync` gives the column answer the sync lane, which does interrupt.
- The first version also made the end of the work a transition. 17 Vitest cases failed, most of them drags: the drag stayed off until the transition rendered. The end of the work now renders at once, as before.
- The second version counted the units in the state. In a move, the end of the To Do unit (2 to 1) was then an urgent update. It rendered the held flags before the In Progress answer. A boolean state that changes only at the start and the end fixes this.

Final variant against the base, development build (the AT-130 stack), median and p95:

| Throttling | Base moves | Fixed moves | Base reorders | Fixed reorders |
|---|---|---|---|---|
| None | 715, 798 | 411, 421 | 609, 685 | 348, 354 |
| 2x | not run | 443, 500 | not run | 368, 388 |
| 4x | 2507, 3576 | 534, 1175 | 1573, 2866 | 409, 1392 |

- The floor is the 300 ms window plus two column reads of about 25 ms. The rest is now two small renders.
- At 4x, the tail comes from the full render when `working` turns off. It comes after the paint, but it can delay the next change. The AT-130 sample waits at least 300 ms between changes.

## 2026-12-23: the ignore rule stays with the rendered flag

- Packet 029 AC10: during background work, the controls show `aria-disabled` and ignore the action. Each handler reads the rendered held flag.
- With the transition, the held flag can show some milliseconds after the work starts. A fast batch can even end before it shows.
- First version: `useBoard()` ignored every user action while the queue held a unit (`active()`).
- `make e2e-dev` then failed AT-96.1 (`manual-m1-keyboard-reorder.spec.ts:16`, step "to bottom"). The test waits until Refresh has no `aria-disabled`, then presses the key. The frame of its own reorder had started a live reload, the flag was not shown yet, and the guard dropped the press.
- So the absence of `aria-disabled` is the contract of an active control, for the tests and for assistive technology. The guard is gone. An action before the held render queues after the reload, as an action in the 300 ms window always did.

## 2026-12-23: packets 073 and 081

- Packet 081 (`dcd5990`) makes the topic of `useLiveBoard()` a parameter, for the team board. The 300 ms window, the queue and the column reload did not change.
- Packet 073 (`0f23ec1`) changed `useBoard.ts` only to pass the reason of a 401 to the app. It did not touch the window, the queue or the column reload.
- So neither packet caused the slow paint. The full render of every card on each queue state change is older than both.

## 2026-12-23: make measure-at130 on the fix

- Run `3c816dec55f4` on `f46f8cb`, shared host under load. `make test` ran at the same time. Evidence only.
- The board phase completed. The delayed-response moves `c12` and `c23` painted 294 ms and 297 ms before their acknowledgement (row 7: 10-22 ms after it).
- Frame-to-paint, normal mode: moves median 476 ms, p95 729 ms. Reorders median 378 ms, p95 455 ms. Edits median 342 ms.
- The task phase failed: B did not confirm the subscription of its second task page within 60 seconds. This packet does not touch that path. A quiet-host run decides.

## 2026-12-23: round 2, the paint priority of removals

- Review finding: only the column answer used `flushSync`. A denial and a purge used a default render. So they were able to wait behind the held render.
- The board now has `ctx.paint()`, an apply with `flushSync`. These paths use it:
  - a board load that answers with a denial, a refusal, a sign-out or a failure, also after the restore of packet 079
  - a column reload, a Load more page and a departure check page that the API denies or refuses
  - the column answer of a live reload, and the removal of the cards of `task.left_board` frames
  - the team board denial of the filter reads (`denyNow`)
- The purge of `subscription.closed` and `view.refetch` runs inside `flushSync` in `Board.tsx`. It removes the cards, the saved-move link, the create form and the filter options in one synchronous render.
- `removeLeft()` can start inside an effect (a drag end). The live unit now waits one microtask first, then it checks its epoch and token again.
- Not changed: the denial that `TaskForm` reports from an effect. It keeps `ctx.apply()`, because flushSync must not run inside an effect.
- Not in the board: a sign-out (`onSignedOut`) goes to the app, and the session-end purge of packet 073 renders nothing before the cache purge. A connection close (`dropLive`) and a view change (`newView`) drop queued work only. They change no rendered state.
- Each new jsdom case fails without its part: the column answer, the column denial and the purge.
