# Faster board paint of live moves

**Spec file:** `docs/specs/091-board-live-paint.md`  
**Spec slug:** board-live-paint  
**Status:** In Progress  
**Owner:** Hermes (Claude)  
**Date:** 2026-12-23

## Problem statement
- The AT-130 row 7 run on `85bf841` (2026-12-22, quiet host, load 0.97) failed the sample check.
- The message was "a delayed-response change did not paint before its acknowledgement".
- The two delayed-response moves reached browser B 40-80 ms after the start. B painted them 750-800 ms after the frame. That is 10-22 ms after the delayed acknowledgement of A (750 ms).
- Frame-to-paint on B, normal mode: board moves median 761 ms (max 919), reorders 674 ms (max 752), task detail edits 331 ms (max 374).
- Goal: the project board paints a live move or reorder much faster, so the delayed-response moves paint before their acknowledgement. The measurement does not change.
- This is the fix packet of DEC-50.18 B: the quiet-host run of DEC-50.21 row 7 also failed.

## Diagnosis
The proxy log of the row 7 run gives the time of each column read of B. For the 60 normal moves, from the frame on B (median, max):

| Step | Median | Max |
|---|---|---|
| Frame to the start of the To Do read (the 300 ms window) | 304 ms | 571 ms |
| To Do read on the server | 23 ms | 38 ms |
| To Do answer to the start of the In Progress read | 252 ms | 696 ms |
| In Progress read on the server | 24 ms | 41 ms |
| In Progress answer to the paint | 153 ms | 393 ms |

- The server answers each read in about 25 ms. The delay is in the browser, between the answers.
- The AT-130 stack serves the web app through the Vite development server. React runs its development build there.
- Each live batch rendered every card of the board several times. Nothing was memoised, so each column answer rendered all cards again.
- The queue state `working` turned on when the live unit started. Every card then rendered again, because its controls change to `aria-disabled` (packet 029, AC10). This render blocked the main thread while the To Do read ran. So the browser handled the To Do answer about 250 ms late.
- A benchmark in Chromium with the development build reproduces the row 7 profile. Refer to `log/091-board-live-paint.md`.
- Packets 073 and 081 did not change this path. Packet 081 only names the live topic of the board. In `useBoard.ts`, packet 073 only passes the reason of a 401 to the app.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| RT-01 | C | docs/requirements/01-work-management.md | Live changes on the project board paint sooner, within about 1 second |
| RT-02 | C | docs/requirements/01-work-management.md | Unchanged: the frame starts a REST refetch of the column, and the cards change after the refetch |
| DEC-31.4 (ARCHITECTURE.md, section 5.3) | C | docs/ARCHITECTURE.md | Unchanged: the 300 ms refetch window, and the refetch of the loaded window of the column from the first page |
| AT-130 | C | docs/requirements/06-delivery-and-acceptance.md | The board samples of the live-update metric paint sooner. The measurement does not change |
| AC-25, AC-27, AC-29 | C | docs/requirements/03-access-control.md | Unchanged: the access checks, the live access checks and the purge rules of the live board |
| DEC-50.18, DEC-50.21 row 7 | C | docs/requirements/07-decision-register.md | The fix packet of DEC-50.18 B, after the quiet-host run failed |

## Scope
In scope:
- `web/src/useBoard.ts`: the board queue and the apply of a column answer.
- `web/src/BoardCard.tsx` (new): one memoised board card.
- `web/src/boardCardActions.ts` (new): the stable card handlers.
- `web/src/BoardColumn.tsx` and `web/src/Board.tsx`: render the cards through `BoardCard`.

Out of scope / non-goals:
- No change in `e2e/tests/measure/at130.spec.ts`, its delay, its sample mix, its thresholds or spec 033.
- No API change, no migration and no dependency.
- No change to the 300 ms window, the column refetch, the order of the queue or the departure checks.
- No change to a requirement, a DEC or spec 065.
- The team board uses the same screen, so it gets the same change. Its live rules do not change.

## Assumptions
- The official row 7 run happens later on a quiet host. A run on the shared host is evidence only.
- The task detail page is fast enough (edits median 331 ms). This packet does not change it.

## Proposed behavior / API
### Public interface
- `useBoard()` returns the same members. `working` is now a state that changes only when the queue starts or ends its work.
- `keepEqual(shown, items)` (exported from `useBoard.ts` for its tests): the cards of a column answer, with the shown object for each equal card.
- `BoardCard`: a memoised card. Its content, controls, labels and drag handlers are the same as before.
- `useCardActions()`: one handler object for the life of the board. Each handler reads the props of the last committed render when the event comes.

### Behaviour
1. A column answer keeps the shown object of each card that is equal to the shown card. The answer still decides the order, the set of cards and each changed card.
2. A card renders again only when its data, its position flags (first, last), the column end or the held flags change.
3. The reload of a column renders its answer at once, with a synchronous render (`flushSync`). Only a caller after an await does this, so it never runs inside a React effect.
   - Round 2: every board answer that removes data renders at once in the same way. These are the denials and refusals of a board, column, Load more or departure read, and a failed board load.
   - Round 2: the purge of `subscription.closed` and `view.refetch` renders at once. Only a live frame starts it.
   - Round 2: the removal of the card of a `task.left_board` frame renders at once. The live unit first waits one microtask, so it never runs inside an effect.
   - The team board denial from a `TaskForm` effect keeps a default render. flushSync must not run inside an effect.
4. The start of background work shows `working` in a React transition. The column answer therefore does not wait for the render of the held flags.
5. The end of the work renders `working` at once, as before. So the controls and the drag come back as soon as the work ends.
6. While `aria-disabled` shows, each control ignores its action, as before (packet 029, AC10). Before the transition renders, a control looks active. Its action then queues after the unit, as an action in the 300 ms window already does.

### Error handling
- No new error path. Every failure, denial, purge and conflict path of the board is unchanged.

## Acceptance criteria
- AC1: A live column answer keeps the shown object of each equal card. A card with a changed field is a new object. The answer decides the order and the set of cards.
- AC2: After a live reorder, only the cards whose data or position flags changed render again. Unchanged cards and the cards of other columns render only for the held flags.
- AC3: The card handlers act on the cards of the last render. After a live reorder, a reorder action uses the new neighbours. A title link opens the task with the return state of the board.
- AC4: The live board keeps its rules. During background work, the controls show `aria-disabled`, are not disabled, keep the focus and ignore the action (packet 029, AC10). An action before that render is not lost: it runs after the reload. Every existing Vitest case of the board, the live board, drag, order and purge passes unchanged.
- AC5: The benchmark uses a development build of the board in Chromium, with 4 columns of 50 loaded cards. There, the median frame-to-paint of a live move and a live reorder is at most 450 ms. The base code takes more than 600 ms. In jsdom, a live column answer shows before the held render.
- AC6: Partial. On the shared host under load, the board samples of `make measure-at130` were verified: the delayed-response moves painted before their acknowledgement. The full run is pending the quiet-host row 7 run.
- AC7: A denial and a purge remove the cards from the DOM at once, also while the held render waits (AC-27, AC-29).

## Security considerations
- Auth/authz impact: none. The board reads the same API routes with the same session and the same access checks (AC-25, AC-27).
- Input handling or injection risk: none. The card content renders as before, as React text.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The purge rules of AC-29 are unchanged. A purge, a denial and a departed card render at once with `flushSync`, so they never wait behind the held render. The reused card objects come only from the shown answer of the same view, and a purge clears that answer.
- File system access impact: none.
- Network or external service impact: none. The board sends the same requests in the same order.
- Dependency or supply-chain impact: none. `startTransition` and `flushSync` are part of React 19.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- A card changes in the answer (revision, title, assignees, team): it is a new object.
  - The card then renders again, and a drag uses the new revisions.
- A card leaves the column: the answer drops it. A card comes in: it renders for the first time.
- Several units in one batch (a move reloads two columns): `working` turns on once and off once. The end of the first unit renders nothing.
- A fast batch can end before the transition renders. The controls then never show `aria-disabled`. An action in that time queues after the batch.
- A drag ends inside an effect and starts the held reloads: the live unit waits one microtask, then `removeLeft()` renders at once.
- A purge, a denial or a session end during the work: unchanged. The queue and the tokens decide as before.

## Test guidance
- AC1 -> `BoardLivePaint.test.tsx`:
  - "an equal card of a column answer keeps the shown object"
  - "a card with a changed %s replaces the shown object"
  - "the answer decides the order and the cards"
- AC2 -> `BoardLivePaint.test.tsx`: "a live reorder renders the moved cards again, not the unchanged cards"
- AC3 -> `BoardLivePaint.test.tsx`:
  - "a reorder action after a live reorder uses the new neighbours"
  - "a title link after a live reorder opens the task with the board return state"
- AC4 -> `BoardLivePaint.test.tsx`: "a click during a live reload before the held render runs after the reload". The full Vitest suite, in particular `BoardLive.test.tsx`, `LiveGap.test.tsx`, `BoardOrder.test.tsx`, `BoardDrop.test.tsx` and `Board.test.tsx`
- AC5 -> the Chromium benchmark in `log/091-board-live-paint.md` (manual), and `BoardLivePaint.test.tsx` "a live column answer shows before the held render"
- AC6 -> `make measure-at130` (manual, needs Docker)
- AC7 -> `BoardLivePaint.test.tsx`:
  - "a denied live column reload removes the cards before the held render"
  - "a purge during a live reload removes the cards before the held render"

## Decision log
- 2026-12-23: keep the 300 ms window and the column refetch. They are C (DEC-31.4). The paint gets faster only in the browser.
- 2026-12-23: keep `aria-disabled` during background work (packet 029, AC10). Its render goes into a transition instead, and the column answer renders at once.
- 2026-12-23: no queue guard for user actions. A first version ignored every action while a unit ran. The `make e2e-dev` case AT-96.1 then lost a keyboard reorder: `aria-disabled` was not shown yet, so the control looked active. A control that looks active must act.
- 2026-12-23: reuse equal card objects in the column apply, not in the full board load. The live path needs it, and a full load is rare.
