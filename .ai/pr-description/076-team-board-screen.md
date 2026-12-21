## Summary

- Spec: `docs/specs/076-team-board-screen.md`
- Test plan: `docs/test-plans/076-team-board-screen.md`
- PR draft: `.ai/pr-description/076-team-board-screen.md`
- Build packet I3-02 of spec 065, "Increment 3 design" (DEC-52.16): the team board screen on the packet 075 API.
- `/teams/{id}` shows one team board with project and operational work together (KB-02, TK-01). A card names its project or shows "Operational" (KX-02).
- A "Team boards" link opens `/teams`, the boards of `GET /api/v1/team-boards` (AC-18). A team board that the API denies shows the same "not found" message as a missing team (AC-02, AT-41).
- Filters by text, assignment, project and origin, with the note that a project filter hides operational work (KX-03, DEC-44.9). Sort by, the Done window, Move to and the phone layout as on the project board.
- Create task on a team board preselects the team and requires a Project or Operational choice (KX-06, DEC-52.11).
- No API change, no migration and no new dependency. The project board keeps its behaviour, and its existing tests pass unchanged.

## Changes

- `web/src/Board.tsx`: `BoardScreen` with a `BoardTarget` serves both boards. `Board` keeps its props. `TeamBoard` is new. The team board has Move to, but no drag, no reorder controls and no live subscription (I3-03, I3-05). It reloads its filter options after its own create, so a new project becomes a choice.
- `web/src/TeamBoardList.tsx` (new): the list at `/teams`.
- `web/src/route.ts`, `Link.tsx`: the two routes, `TeamBoardReturn` and `teamBoardReturn()`.
- `web/src/App.tsx`: the two routes and the "Team boards" link only.
- `web/src/boardApi.ts`, `useBoard.ts`, `useFilterOptions.ts`: the board target, the team board types and the team project, people and list reads.
- `web/src/boardFilters.ts`, `BoardFilterBar.tsx`: the optional `projects` and `origin` filters, read only on a team board, and the note on operational work.
- `web/src/BoardColumn.tsx`: the project line of a team board card.
- `web/src/TaskForm.tsx`, `TaskCreateNotes.tsx`, `projectsApi.ts`: the team board context of Create task and the operational notes.
- `web/src/TaskDetail.tsx`: "Back to board" to the team board that opened the task.
- `e2e/tests/team-board.spec.ts` (new) and the Playwright project `team-board`. "Team boards" in `support.ts`, the N-017 leak check list and `tests/test_e2e_runner.py`.
- `README.md`: the section "Team board screen" and the smoke test list.
- Changelog fragment and `log/076-team-board-screen.md`.

Round 2 (Codex review of `b7ab75f`):

- Finding 1, `App.tsx` (route lines only) and `TeamBoardList.tsx`: a confirmed Portfolio viewer role replaces an open team board or list at once, with no request. The board address shows "This team board was not found.".
- Finding 2, `useFilterOptions.ts`, `useBoard.ts` and `Board.tsx`: the team board loads its choices again after Refresh, a create, a move and an unknown filter reference. A chosen project or person that the choices do not hold leaves the filter and its summary. A `404` on a team filter read clears the board (AT-41).
- Finding 3, `TaskForm.tsx`: a denied read of the chosen project removes the choice and its name at once, and the lists load again.
- Finding 4, `TaskForm.tsx`: a queued create compares the project, the team and the origin with the values at Create, as well as the notes.
- Finding 5, `TaskForm.tsx`: a Project or Operational choice that stops being valid is cleared, so a switch back does not restore it.
- Generalising check: three more places get the same fix. These are a dropped team choice of the form, the selected people of the team board filter and a denied operational team. The log lists the values that stay by design.

Round 3 (Codex review of `bc9ed1a`):

- Finding 1, `App.tsx` (route lines only): the team board and the list have the role in their key. A downgrade from administrator to Contributor remounts them, and the late answers of the old role change nothing.
- Finding 2, `Board.tsx`: a window focus on a team board loads the filter choices again, as Refresh does. The shown choices stay until the answer.
- Finding 3, `columnRange.ts`, `useBoard.ts`: an `invalid_reference` on Load more or on a column reload of a team board is not retried. The board goes to its invalid-filter state, then drops the refused value and loads again.
- Finding 4, `Board.tsx`: a value leaves a filter only in two cases. The server refused it, or a later choices answer dropped a value that an earlier answer offered. A readable project with no task on the board stays in the filter and the address.
- Generalising check: the dropped-team rule of the create form follows the same rule. The other round 2 prunes act on a refusal or on a user action. The log lists each one.
- Optional e2e items: done. The moved task is absent from the whole Platform board, and the Data board holds no Platform task.


Round 4 (Codex review of `50fb8a9`):

- Finding 1, `Board.tsx` and `TaskForm.tsx`: a team board Refresh reads the lists of an open create form again. A window focus already did. A chosen project that the new list does not offer goes, with its notes. The draft title and description stay.
- Finding 2, `TaskForm.tsx`: after a dropped team on a team board, the team stays blank. The form never selects the one team that is left. The scope and the assignees go too. A team board create sends nothing without a team.
- Finding 3, `Board.tsx`: a refusal removes a person who is no people choice. A project that no answer listed is checked with the project read. It stays when the read answers, and it goes on `403` or `404`.
- Generalising check: a failed list reload no longer removes a choice of the form. The form keeps the last ok answer of each list. The log lists each place that changes a selection.

Round 5 (Codex review of `0643970`):

- Finding 1, `TaskDetail.tsx`: a task read that answers `404` or `403` shows the neutral link, not the team board link. No team ID or filter ID shows.
- Finding 2, `TaskForm.tsx`: a team board form preselects its own team only. When that team is not usable, the team stays blank until the user chooses. The round 4 flag `teamDropped` goes, because no reader is left.
- Finding 3, `TaskForm.tsx`: the team list keeps its last ok answer, as the project and team board lists do. A failed reload removes no team and no Operational choice.
- Finding 4, `Board.tsx`: a failed project read records a "failed" verdict. The filter stays, and the read runs again only after a new refusal answer. Refresh and a window focus give one.
- Generalising check: the log lists each retry after a failed answer and each list of the form.

Round 6 (Codex review of `623fc30`):

- Finding 1, `TaskForm.tsx` and `Board.tsx`: a `403` or `404` on the people read of the board's own team calls the board denial. The cards go, and the board shows "This team board was not found.".
- Finding 2, `useTaskPage.ts` and `TaskDetail.tsx`: the task page exposes the kind of the newest task answer. The team board link needs a role that opens team boards and an ok newest answer.
- Finding 3, `Board.tsx`: the project check belongs to each refusal answer. A second refusal checks a project again that the first refusal found readable. The round 5 retry on Refresh and focus goes, because their own refusal answer now checks again.
- Generalising check: the log lists each cached value and the answer that clears it.
## Tests

- Vitest: `web/src/TeamBoard.test.tsx`, `TeamBoardCreate.test.tsx` and `teamBoardNav.test.tsx`.
- AT cases by name:
  - "AT-04, AT-06: the team board shows project and operational cards together in four columns"
  - "AT-09: Move to sends the revisions with no drop position and reloads the team board"
  - "AT-41: a 404 gives %s the not-found message and no board", "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found"
  - Playwright: "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards" "AT-41: a member of a retired team gets the missing-board message" and "AT-41: a Portfolio viewer gets no Team boards link and a missing-board message". AT-10 is the team change step. The card leaves the Platform board, and `admin` sees it on the Data board with the same ID and project.
- Adversarial cases:
  - Create without a choice sends nothing. Without `project_id`, the server creates operational work.
  - Operational is no choice after a change to a team whose board the actor cannot open.
  - A create while the people of a new project load sends no person of the old list (mutation-checked).
  - A team board state with a team ID that is not a UUID gives no team board link.
  - A project board address with `project` and `origin` keeps the project board filters.
- Round 2: 13 new Vitest cases for findings 1 to 5 and the generalising check. Each new guard was turned off once, and a named test failed each time.
- Round 3: 7 new Vitest cases for findings 1 to 4 and the generalising check, with the same mutation check.
- Round 4: 6 new Vitest cases for findings 1 to 3 and the generalising check, with the same mutation check.
- Round 5: 4 new Vitest cases for findings 1 to 4, with the same mutation check.
- Round 6: 4 new Vitest cases for findings 1 to 3, with the same mutation check.
- The project board: every existing Vitest file passes unchanged. A new test checks that its create form reads no team board list.
- Axe-core: the team board at 1280 and at 375 CSS pixels.

## Acceptance criteria

- [x] AC1: `/teams/{id}` shows the team board: heading, four columns, totals and the Done window. Only a UUID path opens it.
- [x] AC2: Contributors and administrators get "Team boards". `/teams` lists the boards of the API. A viewer gets no link.
- [x] AC3: A `404` shows "This team board was not found." with no columns and no Create task, for every role.
- [x] AC4: Cards show the KX-02 fields with the project name or "Operational".
- [x] AC5: Text, assignment, project and origin filters, the note on operational work, and the keys in the address without the text.
- [x] AC6: Sort by, the Done window and the phone layout as on the project board. The phone choice is stored for each team board.
- [x] AC7: The team board return state and "Back to board" with the sort, the filter keys and the text.
- [x] AC8: Move to changes the status and reloads. No drag, no reorder controls and no live subscription.
- [x] AC9: Create task preselects the team and requires a Project or Operational choice.
- [x] AC10: Open visible projects, Operational only for an openable team board, no `project_id` for operational work, and assignee choices that follow the scope.
- [x] AC11: The project board keeps its behaviour and its requests.
- [x] AC12: The Playwright test covers open, create, filter, sort, status change, team change, a retired-team member and the viewer.
- [x] AC13: The README documents the screen. The leak check lists "Team boards".
- [x] AC14: A confirmed Portfolio viewer role removes an open team board or list at once, with no request. Any other role change remounts them.
- [x] AC15: The team board choices reload after the user's board actions and a window focus. Only a rejection of a value removes it. A first answer alone never does. A `404` on a filter read clears the board.
- [x] AC16: The create form keeps no dropped or denied choice, and a queued create sends nothing after a scope change. A Refresh revalidates an open form, and a dropped team is never replaced.

## Items for the approver

- Navigation: spec 065 says that the navigation lists the team boards in `AppShell.tsx`. This packet adds one "Team boards" link to a list page at `/teams` instead. A list in the top bar needs a request on every signed-in page and breaks the strict request lists of the App tests. The link sits in the main links, which the narrow Menu already holds. Alternative: the team links in the top bar, in a later packet.
- The Operational choice relies on `GET /api/v1/team-boards` as the membership check. It lists the teams that pass `_team_board()`, which matches the AC-17 create rule. The server checks again.
- The project choices filter `GET /api/v1/projects` by lifecycle status in the client (AC-06, LIF-01, LIF-02). The API has no "can create a task" flag.
- The team board reloads its filter options after its own create. The project board does not, as before.
- AT-09 is P in 06. This packet covers its status part only. Comments come with I3-07.
- Round 4: on the project board, the create form still preselects the one team that is left after a drop. The test "invalid_reference reloads the team list without the old team" pins this packet 013 rule, and the brief keeps project board tests unchanged. This differs from the team board rule of finding 2. A later packet can align the project board if you want the same rule there.
- Security review: done in the spec. No server change. The screen hides what a role cannot use, and the create form never sends a create without an explicit Project or Operational choice. No secrets, dependency, file or network change.

## Not in this PR (Follow-ups)

- I3-03: drag, the drop position and the reorder controls on the team board.
- Round 3, not changed on purpose (Codex 4): an Operational create that the server refuses with `403` keeps Operational chosen. The API refuses the write, and no restricted data shows.
- Round 3, not changed on purpose (Codex 6): a team changed and changed back while a create waits. The create goes to the scope that the user sees at Create and at dispatch.
- Round 3, non-blocking (Codex 7): the denial state of operational people after a team change.
- Round 3, non-blocking (Codex 8): the text memory for each navigation entry, not for each board.
- Round 3, non-blocking (Codex 9): a browser test for two teams in one project.
- Round 4, non-blocking (Codex 4): the project choices of the filter wait for every people page before the screen shows them.
- Round 4, non-blocking (Codex 5): a browser test with a restricted project of Platform and an ungranted member, for both pickers.
- Round 5, non-blocking (Codex 6): a browser AT-04 case with tasks of two teams on the same project board.
- Round 5, not changed on purpose (Codex 3): a queued create sends a person once the new list confirms that person. Spec 076 AC10 allows it, and the server checks eligibility.
- I3-04: the KX-07 usable position for both boards.
- I3-05: the live team board (`team-board` topic) and its subscription in the screen.
- I3-12 and I3-15: the "More fields" section of DEC-52.11.
- I3-16 and I3-17: custom field filters and sorts on the team board.
- A later docs packet can record the navigation form (a list page) in spec 065, section a, if David accepts it. No change to the requirement documents or the register is needed.

## Checks

- [x] `make lint`: pass.
- [x] `make test`: pass, in parts. The host load average was near 6.
  - The full run passed 4361 pytest. Vitest passed 1088 tests and 1 expected fail.
  - Its one failure was `scripts/eslint-config.test.mjs`, at 5046 ms against its 5-second limit.
  - That suite alone passed (6 tests, 4.0 s). The steps that the failure skipped then passed: the build and the no-eval check.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 108 passed, 11 skipped, no resource left after the run. The 3 AT-108 cache cases are `test.fail` cases, as on main. The 3 team board cases pass.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).
