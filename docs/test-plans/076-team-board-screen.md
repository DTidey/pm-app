# Test Plan: team-board-screen

Path: `docs/test-plans/076-team-board-screen.md`

## What changed

- `web/src/Board.tsx`: `BoardScreen` serves the project board and the team board. `TeamBoard` is new.
- `web/src/TeamBoardList.tsx` (new): the list of team boards at `/teams`.
- `web/src/route.ts`, `Link.tsx`, `App.tsx`: the routes `/teams` and `/teams/{id}`, the team board return state and the "Team boards" link.
- `web/src/boardApi.ts`, `useBoard.ts`, `useFilterOptions.ts`: the board target and the team board reads of packet 075.
- `web/src/boardFilters.ts`, `BoardFilterBar.tsx`, `BoardColumn.tsx`: the project and origin filters, the note on operational work and the project line of a card.
- `web/src/TaskForm.tsx`, `TaskCreateNotes.tsx`, `projectsApi.ts`: Create task on a team board (KX-06).
- `web/src/TaskDetail.tsx`: "Back to board" to a team board.
- `e2e/tests/team-board.spec.ts` (new), `e2e/playwright.config.ts`, `e2e/tests/support.ts`, `e2e/tests/leaks.ts` and `tests/test_e2e_runner.py`: the Playwright project `team-board` and the leak check entry for "Team boards".
- `README.md`: the section "Team board screen" and the smoke test list.

## Acceptance tests (06)

- Acceptance tests: AT-04, AT-06 (team board), AT-09 (status part) and AT-10 (team board part). AT-41 (team board part) also gets screen evidence.
- Packet 075 holds the API evidence. This packet adds the screen evidence.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-04 | A team board holds its own project tasks and its operational tasks | Vitest, Playwright | "AT-04, AT-06: the team board shows project and operational cards together in four columns". `team-board.spec.ts`, steps "KX-06: create ..." and "AT-04, AT-06: both cards are on the team board ..." |
| AT-06 | The team board uses To Do, In Progress, Blocked and Done | Vitest, Playwright | The same Vitest test. `team-board.spec.ts`, Move to In Progress and the Blocked column |
| AT-09 (P), status part | A status change through one board gives the same saved task on the other board | Vitest, Playwright | "AT-09: Move to sends the revisions with no drop position and reloads the team board". `team-board.spec.ts`, steps "AT-09: Move to ..." and "AT-09: a status change on the project board shows on the team board" |
| AT-10 (C / P), team board part | A task reassigned from Team A to Team B leaves A's board and appears on B's board with the same ID and project | Playwright | `team-board.spec.ts`, step "AT-10: a team change moves the card from the Platform board to the Data board". `contributor` is no member of Data, so `admin` opens the Data board in a second browser context |
| AT-41, team board part | A Portfolio viewer gets no team board | Vitest, Playwright | "AT-41: a 404 gives %s the not-found message and no board", "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found". `team-board.spec.ts`, "AT-41: a member of a retired team gets the missing-board message", "AT-41: a Portfolio viewer ..." |

## Acceptance criteria coverage

- AC1: `TeamBoard.test.tsx` "AT-04, AT-06: ...". `teamBoardNav.test.tsx` "the team board addresses", "%s is not a team board" (3 paths), "the admin team page is not a team board".
- AC2: `teamBoardNav.test.tsx` "the team board list links each team board", "an empty team board list says so, and a failed list says to refresh", "a Contributor opens a team board from the Team boards link".
- AC3: `TeamBoard.test.tsx` "AT-41: a 404 gives %s the not-found message and no board" (Contributor and Portfolio viewer). `teamBoardNav.test.tsx` "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found".
- AC4: `TeamBoard.test.tsx` "AT-04, AT-06: ...", "a Portfolio viewer gets no Create task and no Move to on a team board answer".
- AC5: `TeamBoardCreate.test.tsx` "a create on the team board loads the project choices of the filter again". `TeamBoard.test.tsx` "the project filter reads the team project choices, explains that it excludes operational work", "the origin filter goes to the request and the address, and the text only to the request", "the address gives the team board filters and sort, and bad values are dropped". `teamBoardNav.test.tsx` "a team board address gives the projects and the origin ...", "a project board address ignores the project and origin keys", "adversarial: the team board address %s drops the bad values" (2 cases), "the team board filters go to the address and the API, the text to the API only", "the summary names the projects and the origin".
- AC6: `TeamBoard.test.tsx` "Sort by reads the team board in the chosen order and keeps it in the address", "Show older Done reads the team board with done=all", "a narrow viewport shows the column selector and stores the choice for this team board".
- AC7: `TeamBoard.test.tsx` "a card link carries the team board return state with the sort and filter keys". `teamBoardNav.test.tsx` "the team board return state is read from the history entry", "Back to board with the team board state %j" (2 cases), "a team board state with a bad team ID gives the board of the task project".
- AC8: `TeamBoard.test.tsx` "AT-09: Move to ...", "a team board card is not draggable and has no reorder controls", "the team board subscribes to no live topic, and the project board still does".
- AC9: `TeamBoardCreate.test.tsx` "KX-06: the form preselects the board team and offers Operational and the open projects", "KX-06: Create without a Project or Operational choice shows the error and sends nothing".
- AC10: `TeamBoardCreate.test.tsx` "AC-17: Operational creates a task of the board team with no project, and the board reloads", "AC-06: a project choice sends project_id, with the project notes and the project people", "AC-17: Operational is no choice for a team whose board the actor cannot open", "a person chosen for operational work is not sent after a switch to a project without them", "a create during the people read of a new project sends no person of the old list", "the project choices hold the projects of every page", "a server refusal of operational work names the team, not a project".
- AC11: the existing Vitest files pass unchanged. `TeamBoardCreate.test.tsx` "the project board form has no Project or Operational choice and reads no team board list". The "live topic" test above also checks the project board subscription.
- AC12: `e2e/tests/team-board.spec.ts`, Playwright project `team-board`. It also runs axe-core on the team board at 1280 and 375 CSS pixels.
- AC13: `tests/test_workflow_docs.py::test_readme_team_board_api`, `tests/test_e2e_runner.py::test_signed_in_texts_match_the_app`, `test_leak_check_covers_the_user_bar`.

- AC14: `teamBoardNav.test.tsx` "a downgrade while a team board is open removes the team name, the cards and the choices", "a downgrade while the team board list is open removes the team names".
- AC15: `TeamBoard.test.tsx` "a revoke, then Refresh: the project name goes from the cards, the choices and the summary", "a revoke, then Refresh with no project chosen: the project leaves the choices", "a chosen person that the people choices do not hold leaves the filter", "AT-41: a 404 on the %s clears the board with the not-found message" (2 routes).
- AC16: `TeamBoardCreate.test.tsx` "a denied project read removes the project from the choices and loads the list again", "a switch of project while the create waits in the queue sends nothing", "a team that the team list dropped is not chosen again when the list brings it back", and the switch back in "AC-17: Operational is no choice ...".
- Round 3: AC14 also `teamBoardNav.test.tsx` "an administrator-to-Contributor downgrade drops the old answers of an open team board", "an administrator-to-Contributor downgrade reads the team board list again".
- Round 3: AC15 also `TeamBoard.test.tsx` "a revoke, then a window focus: the project name goes from the choices", "Load more with a revoked project filter drops the cards, the choice and the filter", "a readable project with no team card stays in the filter, the address and the summary", "an accepted person filter stays when the first people answer does not list the person".
- Round 3: AC16 also `TeamBoardCreate.test.tsx` "a first team list without the board team keeps the board team for a later list".
- Round 2, Playwright: after the team change, the moved task is absent from the whole Platform board. The Data board holds no Platform work (AT-04).

## Edge cases

- From spec:
  - A member of a retired team, a nonmember and a viewer: the API gives `404`, covered by the AT-41 tests.
  - Operational, then a team whose board the actor cannot open: "AC-17: Operational is no choice ...".
  - Operational with a person, then a project without that person: "a person chosen for operational work is not sent ...".
  - A project filter with no card: the empty column text of the project board, unchanged.
  - An address with `team`, a malformed `project` and an unknown `origin`: "the address gives the team board filters and sort, and bad values are dropped".
- Additional adversarial cases:
  - Create without a choice sends nothing. Without `project_id`, the server creates operational work: "KX-06: Create without a Project or Operational choice ...".
  - A create while the people of the new project still load sends no person of the old list: "a create during the people read of a new project sends no person of the old list". Mutation check: without the `people === null` branch in `afterAnswers()`, this test fails.
  - A history state with a team ID that is not a UUID gives no team board link: "a team board state with a bad team ID gives the board of the task project".
  - Path tricks such as `/teams/../admin` and `/teams/<id>/board` are no team board: "%s is not a team board".
  - A project board address with `project` and `origin` keeps the project board filters: "a project board address ignores the project and origin keys".
  - A team board card does not drag: "a team board card is not draggable and has no reorder controls".

- Round 2 mutation checks: each new guard was turned off once, and at least one named test failed each time:
  - the role gate in `App.tsx`: both downgrade tests
  - the filter pruning: the revoke test with a chosen project and the person test
  - the choice reload after a board action: the revoke test with no chosen project
  - the denial of a team filter read: both AT-41 `404` tests
  - the scope check of a queued create: the queue test
  - the removal of a denied project: the denied project test
  - the clearing of a stale origin: the AC-17 test with its switch back
  - the clearing of a dropped team: the team list test.

- Round 3 mutation checks: each guard was turned off once, and a named test failed each time:
  - the role keys in `App.tsx`: both downgrade tests of round 3
  - the focus listener: the window focus test
  - the Load more path: the Load more test
  - the first-answer rule of the filter: the readable project test and the person test
  - the first-answer rule of the team: the team list test.

- Round 4: AC15 also `TeamBoard.test.tsx` "a refusal with a person and a %s project with no card here" (2 cases). AC16 also `TeamBoardCreate.test.tsx` "a Refresh after a revoke removes the chosen project and its notes, and keeps the draft", "a dropped board team leaves the team, the scope and the people blank, and Create waits", "a dropped board team also clears a chosen project", "a failed reload of the team board list keeps the Operational choice".
- Round 4 mutation checks: each guard was turned off once, and a named test failed each time:
  - the form refresh on a team board Refresh: the Refresh test
  - the stop of the single-team choice and the blank option: the dropped team test
  - the scope clear on a drop: the chosen project test
  - the project read rule: the readable project case
  - the last ok list: the failed reload test.

- Round 5: AC7 also `teamBoardNav.test.tsx` "a denied task read shows no team board link and no filter IDs". AC15 also `TeamBoard.test.tsx` "a failed project check runs once, keeps the filter, and runs again only after Refresh". AC16 also `TeamBoardCreate.test.tsx` "a team board whose team is not usable preselects no other team", "a failed reload of the team list keeps the team and the Operational choice".
- Round 5 mutation checks: each guard was turned off once, and a named test failed each time:
  - the denied back link: the denied task read test
  - no single-team choice on a team board: the not usable team test and both dropped team tests
  - the last ok team list: the failed team list test
  - the "failed" verdict: the failed project check test.

- Round 6: AC7 also `teamBoardNav.test.tsx` "a 403 reload after an ok read shows no team board link and no filter IDs", "a downgrade to Portfolio viewer with the task reload pending shows no team board link". AC15 also `TeamBoard.test.tsx` "a second refusal checks a readable project again, and a lost project leaves the filter". AC16 also `TeamBoardCreate.test.tsx` "a denied people read of the board team clears the board with the not-found message".
- Round 6 mutation checks: each guard was turned off once, and a named test failed each time:
  - the board denial on the people read of the board team: the denied people read test
  - the role in the team board link: the downgrade test
  - the newest task answer in the team board link: the 403 reload test
  - the check for each refusal answer: the second refusal test and the failed project check test.

## Notes

- Flaky risks: `scripts/eslint-config.test.mjs` has a 5-second limit and times out under host load. It is not part of this packet. The PR reports each run.
- The Playwright test filters the board by a unique stamp, because other tests of the same run add cards to the Platform board.
- Determinism considerations: the Vitest tests stub every request. The stub fails a test on any request without a handler, so the request lists are exact.
