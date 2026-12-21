# Packet 076: the team board screen (I3-02)

## 2026-12-21: design choices inside spec 065, section a

- Navigation: spec 065 says that the navigation lists the team boards in `AppShell.tsx`. A list of team links in the top bar needs `GET /api/v1/team-boards` on every signed-in page. Every App test stubs its requests strictly, so that request breaks the existing App tests, and the brief asks that they pass unchanged. The packet adds one "Team boards" link to the main links instead. It opens `/teams`, a list page. The main links already sit in the narrow Menu (Collapsible). The PR lists this for the approver.
- One screen for both boards: `BoardScreen` takes a `BoardTarget` (`{kind, id}`). `Board` keeps its `projectId` prop, so every existing test renders it unchanged. `TeamBoard` is the second wrapper. The target lives in `useState`, so hooks that depend on it see one stable object.
- Keys: the text memory and the phone column choice of a project board keep the project ID as the key. A team board uses `team:<id>`. A team and a project with the same UUID can therefore never share a stored choice.
- Cards: `TaskCard.project` is optional. Only team board cards have the key, so `BoardColumn` shows the project line only for them, and the project board card stays as before.
- Filters: `projects` and `origin` are optional fields of `BoardFilters`. `parseFilters()` reads them only for a team board, and it drops `team` there. The project board filters, addresses and requests stay byte for byte the same. The existing `toEqual` tests prove this.
- Origin control: one select ("Project and operational work", "Project work", "Operational work"), as on My tasks. The API accepts both origins, which is the same as no origin, so a single value covers every distinct filter.
- Drag and reorder: the team board passes `draggable={false}` and no `onReorder`. `moveTask()` still sends `board: "project"` in a drop, and only a drag sends a drop, so the team board never sends one. I3-03 adds the team board drop and the reorder controls.
- Live: the team board passes a null client to `useLiveBoard()`, so it subscribes to nothing. The hub denies an unknown topic before I3-05. A test checks that the project board still subscribes.

## 2026-12-21: Create task on a team board (KX-06)

- The form takes `projectId` or `teamId` (a union type). With `teamId`, the team is the first choice of the team select, and a "Project or Operational" select is required.
- Without a choice, the form shows a field error and sends nothing. This is a security point: `POST /api/v1/tasks` without `project_id` creates operational work, so a missing choice must never reach the server.
- Project choices: the client has no "can create a task" flag. It reads every page of `GET /api/v1/projects` (unarchived, visible) and keeps Planned, Active and On Hold (AC-06, LIF-01, LIF-02). The server checks again.
- Operational choice: the client has no membership list. `GET /api/v1/team-boards` lists exactly the teams that pass `_team_board()`: a Contributor member of a team that is not retired, or an administrator. That is the AC-17 rule for creating operational work. A change to a team outside the list removes the choice, and the chosen value drops. `selectedTeam()` drops a team in the same way.
- Assignees: a project choice reads the eligible people of the project (packet 045). Operational reads the team board people route, which packet 075 defines as the eligible assignees of the team's operational work.
- Scope changes: `useApiData` keeps the last answer until a new one arrives. After a change of project or origin, the old list still confirms the chosen people for a moment. `useScopedResult()` treats the answer before the change as not loaded. `afterAnswers()` then clears `confirmed`, so no person goes out until the new list confirms them. A mutation check: without that branch, the test "a create during the people read of a new project sends no person of the old list" fails.
- Project board form: the two new lists use loaders that send no request when the form has a fixed project. A test checks that the project board form reads neither list.
- No "More fields" section (DEC-52.11): no custom field exists before I3-11 and I3-12.

## 2026-12-21: first browser run

- The first `make e2e-dev` run: 106 passed, 11 skipped, 1 failed. The failure was the new team board test. The filter controls were open before the test created the first task of its new project. The options load once, so the new project was no choice.
- Fix: after a create on the team board, `filterOptions.reset()` loads the options again. The project choices of a team board come from its cards, so a create can change them. The project board team list does not depend on its cards, so the project board keeps its behaviour.
- `tests/test_design_tokens.py::test_lists_keep_markers_or_role` keeps an inventory of unmarked lists. The team board list is a plain list with markers now, so the inventory stays the same.

## 2026-12-21: later runs of the Playwright project `team-board`

- Run 2: every step up to AT-10 passed. `contributor` is a member of Platform only (`access_fixture.py`: Data holds `viewer`, and Legacy is retired). So `contributor` has no Data board. The step now opens the Data board as `admin` in a second browser context (AC-18).
- New case: `contributor` is a member of the retired team Legacy. Its address gives the not-found message (AC-04, DEC-32.1, AT-41).
- Run 3: the Move to click on the project board did nothing. The project board is live, and its load after "subscribed" holds the controls (packet 029). A click in that time is ignored by design. The step waits for "Live" and clicks again only while the card has not moved. This is project board behaviour, and this packet does not change it.
- Run 4: `getByLabel("Column")` also matched "Sort by", which offers "Time entered the column". The step uses an exact label.
- Run 5: 7 passed, axe-core clean at 1280 and 375 CSS pixels.

## 2026-12-21: round 2, Codex review of b7ab75f

- Finding 1: `Screen` keeps its key across a role change, so an open team board stayed mounted. The two team routes now check `canWrite(me.role)` first, as the inbox does. A viewer gets static screens with the API answer for a viewer: no boards, or "This team board was not found.". They send no request.
- Finding 2: `useFilterOptions` has `refresh()`, which keeps the shown choices until the answer. The team board calls it after Refresh, a create, a move and an `invalid-reference` answer. `useTeamFilterUpkeep()` removes a chosen project or person that the loaded choices do not hold, through the normal filter change. A `404` on the people or project read calls `deny()` of `useBoard`, which applies the board denial at once. The project board passes no denial callback and never calls `refresh()`.
- Finding 3: a `403` or `404` on the read of the chosen project or operational team adds it to a `denied` list of the form. The choice clears in the same render, so no frame shows the name. The project and team board lists load again. A stale list that still names the project does not bring it back.
- Finding 4: `shown` now holds the notes, the project ID, the team ID and the operational flag. The queued work compares all four.
- Finding 5: a Project or Operational choice that stops being valid is cleared once the lists answer.
- Generalising check, what it found:
  - `chosenTeam` kept a team that the reloaded team list dropped, and a later list brought it back silently. Fixed in the same way.
  - The selected people of a team board filter can name a person who is no longer a choice. The upkeep removes them, and "Selected people" with nobody left becomes "Anyone".
  - The operational team of the form can answer `404` on its people read. It joins the `denied` list as `operational:<team id>`.
  - Kept as is: a queued create sends the assignees that the current list confirms. A reload can remove a person but never add one. A packet 045 test pins this.
  - Kept as is: the title and the description are the values at the time of Create.
  - Checked, no change: `TeamBoardList` replaces its names with the alert when a refresh fails. A board denial already clears the saved link, the create form and the options.
- Optional e2e items: done. After the team change, the moved task is absent from the whole Platform board. The Data board holds no Platform task.

## 2026-12-21: round 3, Codex review of bc9ed1a

- Finding 1: the round 2 gate covers the viewer role only. An administrator who becomes a Contributor kept the mounted board, with its cards, its choices and its pending reads. The team board key is now `<team id>:<role>`, and the list key is the role. A remount closes `useBoard`, so a late answer of the old role applies nothing (`BoardClosed`). `useApiData` drops the late list answer after the unmount.
- Finding 2: `useTeamFilterUpkeep()` adds a window focus listener on a team board. It calls `refresh()`, which keeps the shown choices until the answer. The project board adds no listener.
- Finding 3: `attempt()` in `columnRange.ts` returns a `failed` result with `rejected` for `invalid-reference`. It does not retry. On a team board, `reloadColumn()` and `loadMore()` apply `invalid-reference` to the board. The board message, the choice reload and the filter rule of finding 4 then recover. The project board keeps its old path, so its tests stay unchanged.
- Finding 4: round 2 removed a chosen value that the current choices did not hold. The project choices list only projects with a task on this board, but the API accepts any readable project. So a first answer removed a valid filter. The rule now: a value leaves after a refusal (`invalid-reference`), or when a later answer drops a value that an earlier answer offered. `offered` collects the IDs of every answer on this board.
- Summary text: a kept project that the choices do not list reads "a project with no task on this board". The client knows only that the API accepted it.
- Generalising check, each prune of round 2:
  - Team board project and people filter: changed to the rule above.
  - Create form team: it cleared a team that the first list did not hold. Changed: only a team that an earlier ok list offered leaves. A new test shows that a first list without the board team keeps the preselection for a later list.
  - Create form Project or Operational choice: the user chooses it from a loaded list. It clears when a list drops it, or after a user change of team. No first-answer case exists.
  - Create form `denied` list: it acts on a `403` or `404` only, that is a refusal.
  - Team filter read `404`: a refusal, so the board denial stays.
- Mutation checks: each round 3 guard was turned off once, and a named test failed each time. The guards are the role keys, the focus listener and the Load more path. They also include the first-answer rules of the filter and of the team.
- Not changed, by the review decision: Codex 4 and 6. Listed as follow-ups with Codex 7, 8 and 9.

## 2026-12-21: round 4, Codex review of 50fb8a9

- Finding 1: `TaskForm` takes a `refresh` count. The team board adds 1 at each Refresh, and the form then reads its four lists and the chosen project again. A window focus already reloaded them through `useApiData`. The round 2 rule then clears a chosen project that the new list does not offer, and its notes go with the scope.
- Finding 2: a dropped team set the team to blank, and `selectedTeam()` then chose the only team left. `teamDropped` now stops that single-team choice until the user chooses a team. The select also shows "Choose a team" while the team is blank, so the screen never shows a team that the form does not send. On a team board, the drop also clears the scope and the assignees. A team board create without a team shows "Choose a team." and sends nothing.
- Finding 3: `invalid_reference` does not name the refused value. Round 3 then removed every unlisted value, also a readable project with no task here. Now a refusal removes a person who is no people choice, because the API refuses each such person. A project that no answer listed gets the project read once for each refusal. A `403` or `404` removes it. A readable project stays.
- Generalising check, each place that changes a selection after a reload or an error:
  - Team board project filter: drop after an offer, or a project read refusal. Never a replacement.
  - Team board person filter: drop after an offer, or a refusal while the person is no choice. "Selected people" with nobody left becomes "Anyone", which is the empty filter, not another person.
  - Form team: drop only after an earlier ok list offered it. On a team board, no replacement after a drop (finding 2). The project board keeps its packet 013 single-team rule.
  - Form Project or Operational choice: clears when the last ok list stops offering it, after a team drop or after a user team change. A failed reload changed it before this round. Now the form keeps the last ok answer, so a failed reload removes nothing.
  - Form assignees: the people of a new scope confirm them, as in round 2. A reload can remove a person but never add one.
  - Form `denied` list: a `403` or `404` of that project or team only.
  - Board denial on a `404` of a team filter read: a refusal of the board itself.
- Mutation checks: each round 4 guard was turned off once, and a named test failed each time. The guards are the form refresh, the single-team stop and the blank option. They also include the scope clear on a drop, the project read rule and the last ok list.
- The first full `make test` of round 4 failed the project board test "invalid_reference reloads the team list without the old team". It pins the packet 013 rule: after a drop, the project board preselects the one team that is left. The no-replacement rule of finding 2 now applies on a team board only. The PR draft lists the difference for the approver.
- The first full e2e run of round 4 failed `at108-back-forward.spec.ts` once. The proxy answered `POST /auth/logout` with `502` in 0.000 s, and the API log holds no such request. The next full run passed every case.
- Not done in this round: Codex 4 and 5, listed as follow-ups.

## 2026-12-21: round 5, Codex review of 0643970

- Finding 1: `backLink()` takes `denied`. A task read that answers `404` or `403` skips the team board link. The page then shows the link that it shows without a board return state: "All projects".
- Finding 2: `selectedTeam()` gets `single = !onTeamBoard`. A team board never selects a single other team. The round 4 flag `teamDropped` had no reader left, so it goes. The project board keeps its packet 013 preselection.
- Finding 3: `teams` comes from `useLastOk()`. A failed reload shows the alert and keeps the shown teams. The drop rule reads ok answers only, so a failure drops nothing.
- Finding 4: a project read that fails with another status sets the verdict "failed". The check effect skips a project with any verdict, so it sends no second read. Refresh and a window focus called `retryChecks()`, which removed the "failed" verdicts once (removed in round 6). A new refusal clears every verdict, as in round 4.
- Generalising check, each run after a failed answer:
  - Project read check of the team board: fixed by finding 4.
  - Choice reload after a refusal: it runs when the board answer turns into `invalid-reference`, not again while it stays so.
  - Filter change after a drop: it runs once for each new drop, and the next answer has no dropped value.
  - Form reload after a denied project: it runs once for each new denied entry.
  - Form people reload after an access loss: it runs once, when the project read answers ok again (round 3 of packet 045).
  - Form reload on a team board Refresh: it runs only on a Refresh.
  - No effect retries a failed list read by itself. `useApiData` reloads on a window focus or a call only.
- Generalising check, each list of the create form and its failed reload:
  - Teams: last ok answer (finding 3).
  - Creatable projects and team boards: last ok answer (round 4).
  - People: a failed answer keeps the confirmed people of the last ok answer (`afterAnswers()`).
  - Project notes: a failed read hides the notes and holds Create with "Try again". The choice stays.
- Mutation checks: each round 5 guard was turned off once, and a named test failed each time.
- Not changed: Codex 3, by the review decision. Codex 6 is a follow-up.

## 2026-12-21: round 6, Codex review of 623fc30

- Finding 1: the round 2 `denied` path cleared Operational only. When the denied read is the people read of the board's own team, `TaskForm` now sets `boardLost`, and an effect calls `onBoardDenied`. The board passes `board.deny`, the path of a denied board read. The cards, the form and the choices go.
- Finding 2: `useTaskPage` keeps an earlier ok task after a failed or denied reload. It now also exposes `latestTask`, the kind of the newest task answer. `TaskDetail` shows the team board link only when `canWrite(me.role)` and `latestTask` is ok. The project board link keeps its rule.
- Finding 3: the verdicts were cleared only when the refusal flag turned true. The board now keys the check to the refusal answer object, so each new `invalid_reference` checks again. A read in flight is kept, so a project is never read twice at once.
- Round 5 retry: Refresh and a window focus reload the board. With finding 3, the refusal in that answer checks again. The round 5 `retryChecks()` then read the project a second time, so it goes. A failed read still waits for the next refusal answer.
- Generalising check, each cached value that decides what shows after an access change, and the answer that clears it:
  - Project verdicts of the team board: each refusal answer (finding 3).
  - Offered choice IDs: kept, as only a later answer that drops a value uses them.
  - Filter choices: a board denial resets them. Refresh, a focus, a create, a move and a refusal reload them.
  - Board cards: a denied board read, a denied column read, a denied filter read and now a denied people read of the board team (finding 1).
  - Last ok lists of the create form: a new ok answer. A denial of a project or team adds it to `denied`, which no stale list can undo.
  - History state of a task page: read again at each render. The link needs the confirmed role and an ok newest answer (finding 2).
  - Confirmed role: the `/me` answer. A role change remounts the team screens (round 3).
- Mutation checks: each round 6 guard was turned off once, and a named test failed each time.

## 2026-12-21: tests and AT naming

- AT-10 is a team change, not a create. The Vitest create test is named after KX-06 and AC-17. The Playwright test covers AT-10. A team change on the task page takes the card off the Platform board. The Data board shows it with the same display ID and project.
- The ESLint configuration test (`scripts/eslint-config.test.mjs`) has a 5-second limit. It timed out under host load (load average above 7) in the first Vitest run and in one run alone. It passed in the final `make test`.
