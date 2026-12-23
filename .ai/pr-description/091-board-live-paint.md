## Summary
- Spec: `docs/specs/091-board-live-paint.md`
- Test plan: `docs/test-plans/091-board-live-paint.md`
- PR draft path: `.ai/pr-description/091-board-live-paint.md`
- Requirements covered: RT-01 (C), RT-02 (C, unchanged), DEC-31.4 (C, the 300 ms window, unchanged), AT-130 (C), AC-25, AC-27 and AC-29 (C, unchanged). This is the fix packet of DEC-50.18 B, after the quiet-host run of DEC-50.21 row 7 failed.
- Cause: on each live batch, the project board rendered every card again, several times. When the live unit started, the queue state `working` turned on, and all 200 cards rendered for their `aria-disabled` controls. That render blocked the main thread while the To Do read ran.
  - Row 7, 60 normal moves, median: 304 ms window, 23 ms To Do read and 252 ms gap.
  - Then 24 ms In Progress read and 153 ms to the paint. The server answers in about 25 ms.
- Fix, in the web client only:
  - Memoised cards with stable handlers, and reuse of equal card objects.
  - The column answer, every denial and the purge render at once (`flushSync`).
  - The start of `working` renders in a transition.
- Benchmark with a development build in Chromium, no throttling. The AT-130 stack also uses the Vite development server.
  - Moves: median 715 ms to 411 ms, p95 798 ms to 421 ms.
  - Reorders: median 609 ms to 348 ms, p95 685 ms to 354 ms.

## Changes
- `web/src/useBoard.ts`:
  - `keepEqual()`: a column answer keeps the shown object of each equal card.
  - `setColumn(..., now)`: the column reload applies its answer with `flushSync`. Only callers after an await set it.
  - `useSerialQueue()`: `working` is a boolean state. It turns on in a transition for background work and turns off at once.
- `web/src/BoardCard.tsx` (new): the memoised card, with the Move to control from `BoardColumn.tsx`. The content and the controls are unchanged.
- `web/src/boardCardActions.ts` (new): one handler object for the life of the board. Each handler reads the props of the last committed render.
- `web/src/BoardColumn.tsx` and `web/src/Board.tsx`: the cards render through `BoardCard`.
- `web/src/BoardLivePaint.test.tsx` (new): 9 Vitest cases.
- The packet files: spec, test plan, this draft, `docs/changelog/unreleased/091-board-live-paint.md` and `log/091-board-live-paint.md`.
- No change in `e2e/`, `api/`, spec 033, the measurement, a requirement, a DEC or spec 065.

## Tests
- [x] AC1: A live column answer keeps the shown object of each equal card. A card with a changed field is a new object. The answer decides the order and the set of cards.
- [x] AC2: After a live reorder, only the cards whose data or position flags changed render again. Unchanged cards and the cards of other columns render only for the held flags.
- [x] AC3: The card handlers act on the cards of the last render. After a live reorder, a reorder action uses the new neighbours. A title link opens the task with the return state of the board.
- [x] AC4: The live board keeps its rules. During background work, the controls show `aria-disabled`, are not disabled, keep the focus and ignore the action (packet 029, AC10). An action before that render is not lost: it runs after the reload. Every existing Vitest case of the board, the live board, drag, order and purge passes unchanged.
- [x] AC5: The benchmark uses a development build of the board in Chromium, with 4 columns of 50 loaded cards. There, the median frame-to-paint of a live move and a live reorder is at most 450 ms. The base code takes more than 600 ms. In jsdom, a live column answer shows before the held render.
- [x] AC6: Partial. On the shared host under load, the board samples of `make measure-at130` were verified: the delayed-response moves painted before their acknowledgement. The full run is pending the quiet-host row 7 run.
- [x] AC7: A denial and a purge remove the cards from the DOM at once, also while the held render waits (AC-27, AC-29).
- The render count case fails without `keepEqual`. Refer to the test plan.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The board sends the same requests in the same order. The purge, denial and session-end paths are unchanged.
  - Reused card objects come only from the shown answer of the same view. A purge clears that answer.

## Items for the approver
- The held state of the controls (`aria-disabled`, packet 029 AC10) now renders in a transition, after the column answer. In a fast batch, it can end before that render, so the controls never show `aria-disabled`. An action in that time queues after the reload, as an action in the 300 ms window does. We recommend this trade: the held render of 200 cards was the main cost of the paint.
- The target of the brief was a frame-to-paint p95 well under 400 ms. The floor is the 300 ms window (C, DEC-31.4) plus two column reads of about 25 ms. The benchmark gives 421 ms p95 for moves on an unloaded host. Below that needs a change to the window or to the serial queue, which this packet does not make.
- The team board uses the same screen, so it gets the same change.
- A click on Move to or a reorder action before the held render queues after the live reload. It uses the card revisions that the user saw. When the reload changed that card, the server refuses the write with a conflict, and the board shows the conflict message.
- The `measure-at130` run on this code (`3c816dec55f4`) did not pass. The task phase failed: B did not confirm `subscribed task:<id>` within 60 seconds. So the sample has 40 of 90 planned edits. This packet does not change the task page or the live client.
- The team board denial that `TaskForm` reports from an effect keeps a default render. flushSync must not run inside an effect. It is not on the live path.

## Not in this PR (Follow-ups)
- The end of the work still renders every card (the held flags turn off). It comes after the paint, but under heavy load it can delay the next change. A later packet can move the held flags out of the card render, for example with a context that only the controls read.
- The AT-130 stack serves the development build of React. The live-update metric therefore measures a slower client than production. Whether the row 7 run must use a production build is a question for David. It needs a change to the measurement, which this packet does not make.
- The official row 7 run on a quiet host (DEC-50.18, DEC-50.21 row 7).
- A test that a stale move after a live change of the same card ends in the conflict message.

## Checks
Round 2, on the final code. Results:
- [x] `UV_NO_SYNC=1 make lint`: pass. import-linter keeps 4 contracts.
- [ ] `UV_NO_SYNC=1 make test`, after the e2e run (load average 4.08 at the start):
  - pytest: 4883 passed.
  - Vitest: 1328 passed, 4 expected fail, 1 failed.
  - The failure is `scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error". It took 5186 ms, over its 5-second limit.
  - That file alone afterwards: 6 of 6 passed. This is the known timeout under load.
- [x] `UV_NO_SYNC=1 make security`: no known vulnerabilities in pip-audit, npm audit of `web/` and `e2e/`.
- [x] `make changelog-check`: 24 fragments pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 114 passed, 11 skipped, 1 failed (12.0 minutes).
  - The load average at the start was 2.09.
  - The one failure is `live-team-board.spec.ts:55` (428 `preview_token_required`). It is pre-existing on `main`, and packet 090 fixes it.
  - `manual-m1-keyboard-reorder.spec.ts:16` (AT-96.1) passes. In round 1 it failed on the first version with the queue guard.
  - The run cleanup reported that nothing of the run remains.
- [ ] `flock /dev/shm/pm-e2e.lock make measure-at130` (round 1, run `3c816dec55f4`, shared host under load). Evidence only, and not run again in round 2:
  - The board phase completed. The two delayed-response moves painted 294 ms and 297 ms before their acknowledgement.
  - Frame-to-paint, normal mode: moves median 476 ms, p95 729 ms. Reorders median 378 ms, p95 455 ms. Edits median 342 ms.
  - The task phase failed. Refer to "Items for the approver".
- [x] `.github/scripts/validate_pr.py` (fake event, `base.sha` = `origin/main`, `head.sha` = `HEAD`): passes.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
