# Packet 122: Increment 3 Gap tests, part C

## 2026-12-25: scope
- Group C of `docs/reviews/increment-3-acceptance.md`, section 8: 24 cases.
- David chose answer A of Q7 on 2026-12-25. So AT-84.14 joins group C, and the packet holds 25 cases.
- New test files only, except one added assertion in the AT-64 Playwright test. No existing assertion changes.

## 2026-12-25: actors of the AT-84 tests
- The access fixture gives Private budget (R) to the owner only. The administrator reads every project.
- So the administrator writes, the owner is the granted watcher G, and the contributor is W.
- W and G watch the same Platform team board in each test.

## 2026-12-25: AT-84.14 after answer A of Q7
- The board outcome is the `comments` invalidation and the refetch of the column. The card has no comment field, so the test checks that the refetch holds the card.
- The task page outcome is the discussion read of G, which holds the comment body.
- The Vitest test checks that the card text does not change and shows no comment count.

## 2026-12-25: AT-64.15 in the existing Playwright test
- The run record says that the test reads the count only after a later move. The case is a missing assertion, so the packet adds it to the first step.
- The assertion reads the server count after the assignment, then waits for that count plus one after the comment. The page mark shows that no reload happened.

## 2026-12-25: AT-84.8 has no Vitest test
- The setup names LIVE and WEB. The column totals on the screen come from the board read (`TeamBoard.test.tsx` checks the "To Do (2)" region name).
- A Vitest stub returns the totals that the test gives it. So the proof is the API read of W after the reconnect, against the changed totals of G.

## 2026-12-25: AT-104 rank repair
- Main has no scheduled rank maintenance. The rank repair of ARCHITECTURE.md 5.3 runs inside a placement when a key is longer than `RANK_REPAIR_LENGTH`.
- The test sets a long key on a hidden card with SQL before the first read of R1. A hidden Move to top then runs the repair on the whole column.
- The new keys of the readable cards prove that the repair ran.

## 2026-12-25: AT-104.9 rank check
- The rank keys are short strings, for example `a0`. A text search can match a part of an ID.
- So the test walks each JSON answer. It reports a key that names a rank and a string value that equals a stored rank. The column cursors are sealed, so they hold no plain rank.

## 2026-12-25: AT-107.17 stored query data
- The app keeps its query data in the states of `useBoard`, `useFilterOptions` and `useTaskPage`. It has no other query cache.
- The test holds every reload after the removal. So the check "at once" sees only what the tabs keep from before.
- The test reads no hook state directly. The proof is the rendered DOM of both tabs before any reload answers.
- The app writes only the column choice to the browser storage. The test records every storage write of the run, as packet 080 did for AT-107.2.
- The test also records every `caches.open` call. That assertion cannot fail, because the app never calls `caches.open`. It only guards against a later change.

## 2026-12-25: round 2, reruns of failed tests
- The review asked for a rerun alone of each test that failed under host load.
- The `e2e-dev` target forwards no arguments. So the reruns used its command, `e2e/run_e2e.py`, with Playwright arguments after `--`. The Makefile did not change.
- `--project manual-sessions` with a space made Playwright read the file path as a project name. `--project=manual-sessions` fixed it.
- Both Playwright specs passed alone, so no comparison run on `origin/main` was necessary.
- `make e2e-clean` ran inside the shared lock, so no other job ran an e2e stack at the same time.

## 2026-12-25: round 2, AT-107.17 wording
- The `caches.open` assertion cannot fail, because the app never calls `caches.open`. The documents now say that the rendered DOM of both tabs is the proof.
