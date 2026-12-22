## Summary

- Spec: `docs/specs/079-team-board-drag-position.md`
- Test plan: `docs/test-plans/079-team-board-drag-position.md`
- PR draft: `.ai/pr-description/079-team-board-drag-position.md`
- Build packets I3-03 and I3-04 of spec 065, "Increment 3 design" (DEC-52.16), in one PR, as the build plan allows.
- I3-03: drag, the drop position and the reorder controls on the team board, through the existing API paths with `board: team` (KX-04, KX-10, KX-11). No API change.
- I3-04: Back to board restores the loaded pages and the scroll position on both boards (KX-07 usable position, DEC-47.17). A session-bound memory store holds the position (DEC-52.15 A). The history state gets only a random key (DEC-29.5).
- No migration and no new dependency.

## Changes

- `web/src/boardApi.ts`, `web/src/useBoard.ts`: `reorderTask()` and `moveTask()` take the board kind, default `project`. A team board sends `board: "team"`. Project board requests stay the same.
- `web/src/Board.tsx`: the team board gets drag and the reorder controls, with the KX-11 rule of the project board. The position of the visit is saved when a task opens, and restored on a return.
- `web/src/boardPosition.ts` (new): `PositionMemory` (at most 20 visits) and the random key of 20 letters. It also holds the capture and the scroll restore.
- `web/src/useBoard.ts`: a full load of the return view extends each column to its saved count. It uses `fetchRange()` (limit up to 200, then pages) and applies once.
- `web/src/route.ts`, `web/src/TaskDetail.tsx`: the optional `position` key of the board return states. Back to board carries it.
- `web/src/BoardColumn.tsx`: `data-card-id` on each card, the anchor of the restore.
- `web/src/App.tsx`: the store sits in `Screen` with the text memory, so the session purge rules drop it.
- `api/tests/test_team_board_order_api.py` (new): ten tests of the `board: team` paths, read through the team board routes.
- `web/src/TeamBoardOrder.test.tsx`, `web/src/BoardPosition.test.tsx` (new), one new test in `web/src/App.test.tsx`.
- `e2e/tests/team-board-order.spec.ts` (new) and the Playwright project `team-board-order`.
- `README.md`: "Team board screen" and the smoke test list.
- Changelog fragment and `log/079-team-board-drag-position.md`.

## Tests

- pytest `api/tests/test_team_board_order_api.py`: AT-95 (team board bullets 1, 3 and 7), AT-139 and AT-92 (C part and P part). It adds two adversarial cases.
- Vitest `TeamBoardOrder.test.tsx`: drag in a column, drop positions, the keyboard controls and the sorted board (AT-139). Also the viewer, the failure answers (AT-92) and three adversarial cases.
- Vitest `BoardPosition.test.tsx`: each KX-07 usable position rule on both boards:
  - the store limit and the key form
  - the restore with the anchor and with the offset
  - counts above 200 and a count of 0
  - a missing entry and the history state content.
- Vitest `App.test.tsx`: "KX-07 usable position: Back restores the loaded pages, and an account switch drops them".
- Playwright `team-board-order.spec.ts`: team board drag, the keyboard reorder controls and the sorted drop. Also Back to board (link and browser Back) with 60 loaded cards and the scroll position.
- Changed existing tests (AC12):
  - In these four tests, the expected return state also holds `position`, 20 letters:
    - `Board.test.tsx` "cards show assignees and open the task through the title"
    - `BoardFilters.test.tsx` "opening a task marks the board entry with the sort and the filter keys"
    - `BoardNarrow.test.tsx` "Enter on a reorder action and on the task link works on the narrow view"
    - `TeamBoard.test.tsx` "a card link carries the team board return state with the sort and filter keys".
  - `TeamBoard.test.tsx` "a team board card is not draggable and has no reorder controls" changes. I3-03 reverses the packet 076 rule. The new name is "a team board card is draggable and has the reorder controls".

## Acceptance criteria

- [x] AC1: a team board drag within a column sends one reorder with `board: team`
- [x] AC2: a team board drag to another column sends the team drop position, an empty column none
- [x] AC3: the keyboard reorder controls on the team board send `board: team`
- [x] AC4: with an active sort, no reorder controls and no drop position (AT-139)
- [x] AC5: a viewer gets no drag or controls, and failure answers reload the column (AT-92)
- [x] AC6: API tests of the `board: team` paths with and without a sort (AT-95, AT-139, AT-92)
- [x] AC7: opening a task saves the position in the store. The history state holds only a key
- [x] AC8: Back to board loads each column up to its count and restores the scroll position
- [x] AC9: a count of 0 or within the first page sends no column request
- [x] AC10: a return with no stored visit opens the board at the top
- [x] AC11: the store follows the session purge rules
- [x] AC12: the project board keeps its behaviour. The changed tests are named above
- [x] AC13: the Playwright test on the throwaway e2e stack

## Items for the approver

- Security review disposition: no server change. The server keeps every authority check (AC-08, AC-18, AC-28). The history state gets one random key of letters, no count and no offset (DEC-29.5). The position lives in page memory and follows the session purge rules (AC-29 rule 7). No new dependency.
- Spec 065, section h, says that the client requests each column with `limit` equal to the count. Here a column request goes out only for a count above the first page of 50. Then `limit` equals the count up to 200. The log explains it.
- The restore stays active for every full load of the return view, not only the first. Without it, the project board load after `subscribed` drops the restored pages at once. A filter, sort or Done change ends it.
- The key is 20 random letters, not a UUID, so it holds no digits.
- The AT-108 history checker (`e2e/tests/browser-state.ts`) allowed only known state keys. It now accepts `position` only as 20 letters with a board return. `leak-check.spec.ts` adds the negative controls. The first e2e run failed 9 AT-108 cases on this key before the change.
- e2e runs: run 2 had one failure in M2 (a click during the own live reload) and run 3 one in walk-through ("Add assignee" on the task page). Both ran while pytest loaded the host. Each passed in the other runs. Run 4 is the final run.

## Not in this PR (Follow-ups)

- I3-05: the live team board, and the live part of AT-92 ("no live event about the reorder").
- ARCHITECTURE.md, section 6.6 "Browser state": the session-bound position store (spec 065 Follow-ups, DEC-52.15). The later docs packet adds it.
- Spec 065, section h: record that the restore applies to each full load of the return view.

## Checks

Round 2 (David PM-250 A): the full checks on `6834b81`, with no other job of this packet in parallel.

- [x] `UV_NO_SYNC=1 make test`:
  - pytest: 4371 passed, no failure. This is the full suite after the locator fix.
  - Vitest: 1120 passed, 1 expected fail, and 1 failure. `scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" timed out at 5 seconds.
  - The host load was 7.0 on 4 cores from other jobs. That suite alone passed twice (6 of 6 each time). No code changed for it.
  - `make` stops at the first failure, so the web build and the no-eval check ran after it on their own. Both pass.
- [x] `make lint`: pass.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev` (round 1, final run 4): 111 passed, 11 skipped. The 3 AT-108 cache cases are `test.fail` cases, as on main. Both `team-board-order` tests pass. No code changed after that run, so round 2 does not run it again.
