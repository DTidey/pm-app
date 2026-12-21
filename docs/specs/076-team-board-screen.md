# Add the team board screen

**Spec file:** `docs/specs/076-team-board-screen.md`  
**Spec slug:** team-board-screen  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-21

## Problem statement

- Increment 3 is "Daily team working". A team works from one board that holds its project work and its operational work together (KB-02, TK-01).
- Packet 075 (build packet I3-01 of `docs/specs/065-increment-3-design.md`) added the read API of the team boards. No screen uses it yet.
- This packet is the build packet I3-02 of spec 065. DEC-52.16 approves that design and its build plan.
- Goal: the team board screen at `/teams/{id}` on the packet 075 API, the navigation to it and task creation from a team board (KX-06).
- Expected outcome: a Contributor member or an administrator opens a team board, filters it, sorts it, changes a status and creates a task there. The project board keeps its behaviour.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KB-02, KB-02.P | C | `docs/requirements/01-work-management.md` | The screen shows each readable task of the team once, project and operational work together |
| TK-01 | C | `docs/requirements/01-work-management.md` | A team board shows its project tasks and its operational tasks together |
| KX-01 | C | `docs/requirements/01-work-management.md` | Four columns in the fixed order with their totals, the scope label and the filter summary |
| KX-02 | C | `docs/requirements/01-work-management.md` | The card shows the display ID, title, responsible team, assignees and the project name or "Operational". Move to on each card |
| KX-03 | C | `docs/requirements/01-work-management.md` | Team board filters: title or ID text, assignment mode, project and Project/Operational origin. The note that a project filter excludes operational work |
| KX-05 | C | `docs/requirements/01-work-management.md` | The 30-day Done window, as on the project board |
| KX-06 | C | `docs/requirements/01-work-management.md` | On a team board, the form preselects that team and requires a Project or Operational choice |
| KX-07 | C | `docs/requirements/01-work-management.md` | The filters and the sort stay in the page address and in the return state. "Back to board" returns to the team board |
| KX-09 | C | `docs/requirements/01-work-management.md` | The phone layout of the project board: the column selector and one column |
| KX-11 | C | `docs/requirements/01-work-management.md` | The five standard Sort by options in the page address |
| D-06 | C | `docs/requirements/01-work-management.md` | The screen shows the "Unarchived only" board of the API |
| LIF-01, LIF-02 | C | `docs/requirements/01-work-management.md` | The project choice of the create form lists open projects only: Planned, Active or On Hold, not archived |
| AC-02 | C | `docs/requirements/03-access-control.md` | A team board that the API denies shows the same "not found" message as a missing team. A Portfolio viewer gets no navigation link |
| AC-06 | C | `docs/requirements/03-access-control.md` | The project choice lists projects that the actor can view and where the actor can create a task |
| AC-07, AC-17 | C | `docs/requirements/03-access-control.md` | The Operational choice is offered only for a team whose board the actor can open: a member or an administrator |
| AC-18 | C | `docs/requirements/03-access-control.md` | The navigation lists the team boards of `GET /api/v1/team-boards`. The server stays the authority |
| AC-08 | C | `docs/requirements/03-access-control.md` | Move to on the team board uses the existing move route and its revisions |
| DEC-44.9 | C | `docs/requirements/07-decision-register.md` | The screen delivers the team board filters by project and by origin |
| DEC-47.4 | C | `docs/requirements/07-decision-register.md` | The team board part of AT-06 |
| DEC-52.11 | C | `docs/requirements/07-decision-register.md` | No custom field is a required input. The required inputs are the title, the team and, on a team board, the Project or Operational choice |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | Builds I3-02 of the approved plan. Its "New" statements are P, and this spec makes them exact |

Acceptance tests: AT-04, AT-06 (team board), AT-09 (status part, P) and AT-10 (team board part, C / P). AT-41 (team board part) also gets screen evidence.

## Scope

In scope:

- The route `/teams/{id}`: the team board screen on the packet 075 API. It reuses the project board components with a board target.
- The route `/teams`: the list of the team boards that the actor can open. A "Team boards" link in the main navigation opens it.
- Cards with the project name or "Operational".
- The team board filters, the note on operational work, Sort by, the Done window and the phone layout.
- Move to on the team board.
- The return state of the team board and "Back to board" on the task page.
- Create task from a team board (KX-06).
- Vitest tests, one Playwright test file, the README section and the N-017 leak check entry for the new link text.

Out of scope / non-goals:

- I3-03 onward:
  - drag and drop, the reorder controls and the drop position on the team board
  - the KX-07 usable position
  - live updates (no `team-board` topic subscription)
  - comments, bulk actions, custom fields and the worker.
- The "More fields" section of DEC-52.11. No custom field exists before I3-11 and I3-12.
- API changes. The packet 075 API has every read that this screen needs.
- Migrations and new dependencies.
- Changes to the requirement documents, the register and spec 065.

## Assumptions

- `GET /api/v1/team-boards` lists exactly the teams whose board the actor can open (AC-18, packet 075). A team in this list therefore passes AC-17 for operational work. The actor is a Contributor member or an administrator, and the team is not retired.
- `GET /api/v1/projects` lists the unarchived projects that the actor can view (PR-01, D-06). Its `lifecycle_status` decides LIF-01 and LIF-02.
- `POST /api/v1/tasks` creates an operational task when `project_id` is absent. The server checks AC-06, AC-07, AC-17 and the lifecycle again.

## Proposed behavior / API

### Public interface

- `web/src/route.ts`: the routes `team-boards` (`/teams`) and `team-board` (`/teams/{id}`), `teamBoardPath()`, `TeamBoardReturn`, `ReturnState` and `teamBoardReturn()`.
- `web/src/Board.tsx`: `BoardScreen` serves both boards. `Board` (project board) and `TeamBoard` (new) are thin wrappers.
- `web/src/TeamBoardList.tsx` (new): the team board list.
- `web/src/boardApi.ts`: `BoardTarget`, `TeamBoard`, `ProjectRef`, `getTeamBoardProjects()`, `listTeamBoards()` and `listTeamPeople()`. `getBoard()`, `getColumn()` and `getBoardPeople()` take a board target. `TaskCard.project` is optional.
- `web/src/boardFilters.ts`: `BoardKind`, the optional `projects` and `origin` filters and `PROJECT_FILTER_NOTE`.
- `web/src/BoardFilterBar.tsx`, `BoardColumn.tsx`, `useBoard.ts`, `useFilterOptions.ts`: the board target and the board kind.
- `web/src/TaskForm.tsx`: the team board context. `web/src/TaskCreateNotes.tsx`: `OperationalNotes`.
- `web/src/projectsApi.ts`: `listCreatableProjects()`.
- `web/src/TaskDetail.tsx`: "Back to board" for a task that a team board opened.
- `web/src/App.tsx`: the two routes and the "Team boards" link only.

### Inputs / outputs

- Navigation (AC-18, AC-02):
  - Contributors and administrators get a "Team boards" link in the main navigation. A Portfolio viewer gets none, because the API gives a viewer no team board.
  - `/teams` lists the teams of `GET /api/v1/team-boards` in the API order. Each name opens `/teams/{id}`.
- Team board (KB-02, KX-01):
  - The heading is "`<team name>` team board". The page reads `GET /api/v1/teams/{id}/board` with the Done scope, the sort and the filters.
  - A `404` gives "This team board was not found." with no columns and no Create task. A missing team, a nonmember and a Portfolio viewer therefore see the same page (AT-41).
  - "All team boards" links back to `/teams`.
- Cards (KX-02): the display ID, the title link, "Project: `<name>` (`<display ID>`)" or "Operational", "Team: `<name>`" and the assignees or "Unassigned".
- Filters (KX-03, DEC-44.9):
  - Title or ID text, and the assignment mode with the people of `.../board/people`.
  - The origin: "Project and operational work", "Project work" or "Operational work".
  - The project choices of `.../board/projects`.
  - A team board offers no team filter. A project board offers no project or origin filter.
  - A chosen project shows: "A project filter shows project work only. Operational work is not shown while it is set."
  - The project choices load when the filter controls open. A create on the team board loads them again, because a new task can add a project.
  - The page address holds `project` (repeated) and `origin`. It never holds the text (KX-07). Malformed IDs and an unknown origin are dropped.
- Sort and Done window (KX-11, KX-05): the controls of the project board, on the team board routes.
- Phones (KX-09): the column selector and one column. The choice is stored under the key `pm.board-column.team:<team id>`, so it never mixes with a project board choice.
- Return state (KX-07):
  - A card link carries `{teamId, query}` with the sort and filter keys. The board marks its own history entry with it.
  - On the task page, "Back to board" goes to `/teams/{teamId}` with the cleaned keys. The team board brings its text back from page memory.
  - A team ID that is not a UUID gives the project board link, as before.
- Move to (AT-09, AC-08): the existing move route with the card revisions and no drop position. The board then reloads.
- No drag, no reorder controls and no live topic on the team board. The board loads on open, on Refresh, on window focus and after the user's own actions.
- Create task (KX-06, DEC-52.11):
  - The form preselects the board team when the actor can use it.
  - "Project or Operational" is required. Without a choice, the form shows "Choose a project or Operational." and sends nothing. Without `project_id`, the server saves an operational task.
  - The project choices are the projects of `GET /api/v1/projects` (every page) in the status Planned, Active or On Hold (AC-06, LIF-01, LIF-02).
  - "Operational (no project)" is a choice only when the chosen team is in `GET /api/v1/team-boards` (AC-17). A change to another team removes it, and the chosen value drops.
  - A project choice reads the project notes and the eligible people of the project, as on the project board.
  - The Operational choice reads the eligible people of the team from `.../board/people`. Its notes name the team audience.
  - While the people of a new choice load, no earlier person is confirmed. A person stays chosen only when the new list holds that person.
  - The body holds `title`, `team_id`, and `project_id` for a project task. `description` and `assignee_ids` are optional, as before.
  - A `403` for operational work gives "You cannot create operational work for this team."

### Examples

```text
/teams/<team id>?sort=title&dir=asc&project=<project id>&origin=project
GET /api/v1/teams/<team id>/board?done=recent&sort=title&dir=asc&project=<project id>&origin=project&q=docs
POST /api/v1/tasks {"title": "Rota", "team_id": "<team id>"}
```

## Acceptance criteria

- AC1: `/teams/{id}` shows the team board of the packet 075 API: the heading, four columns in the fixed order, the totals and the Done window. Only a UUID path opens a team board.
- AC2: Contributors and administrators get a "Team boards" link. `/teams` lists the boards of `GET /api/v1/team-boards`, and each opens its board. A Portfolio viewer gets no link.
- AC3: A `404` from the team board API shows "This team board was not found." for every role (AC-02, AT-41). The page has no columns and no Create task.
- AC4: A team board card shows the KX-02 fields with the project name or "Operational" (AT-04, AT-06).
- AC5: The team board filters are text, assignment, project and origin. A chosen project shows the note on operational work. The address holds the keys, never the text. A team board has no team filter, and a project board has no project or origin filter.
- AC6: Sort by, the Done window and the phone layout work as on the project board. The phone choice is stored for each team board.
- AC7: A card opens the task with the team board return state. "Back to board" returns to the team board with its sort, its filter keys and its text. The team board link needs a confirmed role that opens team boards and an ok newest task answer. Otherwise the page shows the neutral link, with no team ID and no filter ID (AC-02, AT-41).
- AC8: Move to changes the status of the task on the team board and reloads it (AT-09, status part). The team board has no drag, no reorder controls and no live subscription.
- AC9: Create task on a team board preselects the team and requires a Project or Operational choice. Without it, nothing goes out (KX-06, DEC-52.11).
- AC10: The project choices are open projects that the actor can view. Operational is a choice only for a team whose board the actor can open. An operational create sends no `project_id`. The assignee choices follow the chosen project or team, and no earlier person goes out without the new list (AC-06, AC-17).
- AC11: The project board keeps its behaviour. Its existing tests pass unchanged, and its create form sends no new request.
- AC12: A Playwright test covers the team board (AT-04, AT-06, AT-09, AT-10). It opens the board, creates an operational task and a project task, filters, sorts, moves a status and changes a team. A member of a retired team and a Portfolio viewer get the not-found message (AT-41).
- AC13: The README documents the screen. The N-017 leak check lists the "Team boards" link text.
- AC14: A confirmed Portfolio viewer role removes an open team board or team board list at once, with no request (AC-02, PM-50 A). The board address shows "This team board was not found.", and the list shows no team. Any other confirmed role change remounts them, so the answers of the old role change nothing.
- AC15: On a team board, Refresh, a window focus, a create, a move and an unknown filter reference load the filter choices again. The shown choices stay until the answer arrives.
  - A chosen project or person leaves the filter and its summary only after a rejection of that value. A rejection is one of these:
    - an earlier choices answer offered the value, and a later answer dropped it
    - the server refused the filter, and the value is a person who is no people choice. The API refuses every such person.
    - the project read of a project that no answer listed answers `403` or `404`. The board checks such a project after a refusal.
  - Any other failure of that project read keeps the filter. The board reads the project again only after the next refusal answer. Refresh and a window focus reload the board, so a refusal in that answer checks again.
  - Each refusal answer checks every unlisted project of the filter once. A project that an earlier refusal found readable is checked again.
  - A refusal alone never removes a readable project with no task on this board.
  - A first choices answer alone removes nothing. The API accepts a readable project with no task on the team board. Its filter stays in the address, and the summary names "a project with no task on this board".
  - A `404` on a team board people or project read clears the board with the not-found message (AT-41).
  - Load more and a column reload with a refused filter send no retry with the same filter. The board goes to its invalid-filter state and recovers as above.
- AC16: The create form keeps no choice that its source dropped:
  - A denied read of the chosen project or operational team removes that choice and its name at once, and the lists load again.
  - A Project or Operational choice or a team that stops being valid is cleared. A later change never brings it back. A team leaves only when an earlier team list offered it.
  - A team board Refresh and a window focus read the lists of an open form again. A chosen project that the new list does not offer goes, with its notes. The title and the description stay.
  - A team board form preselects its own team only. It never selects a single other team, also when its own team is not usable. The user then chooses a team.
  - After a dropped team on a team board, the team stays blank. The Project or Operational choice and the assignees go too.
  - The project board keeps its packet 013 rule: after a drop, it preselects the one team that is left. A test of the project board pins this rule.
  - A team board form sends nothing without a team. It shows "Choose a team.".
  - A `403` or `404` on the people read of the board's own team clears the board with the not-found message (AT-41). Another team or a project keeps the round 2 rule.
  - A failed list reload removes no choice. The form keeps the last ok answer of each list: the teams, the projects and the team boards.
  - A create that waits in the board queue sends nothing when the project, the team or the origin changed.

## Security considerations

- Auth/authz impact:
  - No server change. The packet 075 routes and the task routes stay the authority.
  - The screen hides what a role cannot use. A viewer gets no "Team boards" link. A team whose board the actor cannot open gives no Operational choice. The server checks every request again.
  - A denied team board gives the same message as a missing team (AC-02, AT-41). So the screen does not show whether a team exists or whom it holds.
- Input handling or injection risk:
  - The page address and the history state give IDs and option keys only (DEC-29.5). The filter parser drops malformed IDs and unknown values. A team ID in the history state must be a UUID before "Back to board" uses it.
  - The create form sends no `project_id` only after an explicit Operational choice. So a missing choice can never create operational work by accident.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - The address and the history state never hold the text filter (KX-07).
  - The phone column choice holds the team ID, the account ID and the column key only, as on the project board.
  - The leak check of the Back test now also forbids the "Team boards" link text after sign-out.
- File system access impact: none.
- Network or external service impact: none. The screen calls the existing API only.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check `TeamBoardCreate.test.tsx` (the required choice and the AC-17 case) and the AT-41 tests in `TeamBoard.test.tsx` and `teamBoardNav.test.tsx`.

## Edge cases

- A member of a retired team opens its address. The API gives `404`, and the screen shows the not-found message.
- An administrator opens the board of a retired team. The board shows. The create form offers no usable team for it, because the API refuses a retired team.
- The user chooses Operational, then changes the team to one whose board they cannot open. The Operational choice goes, and Create asks for a choice again.
- The user chooses Operational, adds a person, then chooses a project whose people do not include that person. The person is not sent.
- A project filter names a project with no card on this board. The columns are empty with "No tasks match the filters."
- An address with `team`, a malformed `project` or an unknown `origin` on a team board. These values are dropped.
- The /me re-check confirms a Portfolio viewer while a team board is open. The board goes before its own reload answers.
- A project grant is revoked while its project is the filter. Refresh gives `422`, the choices load again, and the filter drops the project.
- The chosen project of the create form answers `404`. The choice and the name go at once.
- The user switches to another project with the same notes while the create waits. Nothing is sent.

## Test guidance

- AC1 -> `web/src/TeamBoard.test.tsx`: "AT-04, AT-06: the team board shows project and operational cards together in four columns". `web/src/teamBoardNav.test.tsx`: "the team board addresses", "%s is not a team board", "the admin team page is not a team board".
- AC2 -> `teamBoardNav.test.tsx`: "the team board list links each team board", "an empty team board list says so, and a failed list says to refresh", "a Contributor opens a team board from the Team boards link".
- AC3 -> `TeamBoard.test.tsx`: "AT-41: a 404 gives %s the not-found message and no board". `teamBoardNav.test.tsx`: "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found".
- AC4 -> `TeamBoard.test.tsx`: "AT-04, AT-06: ...", "a Portfolio viewer gets no Create task and no Move to on a team board answer".
- AC5 -> `TeamBoardCreate.test.tsx`: "a create on the team board loads the project choices of the filter again". `TeamBoard.test.tsx`: "the project filter reads the team project choices, explains that it excludes operational work", "the origin filter goes to the request and the address, and the text only to the request", "the address gives the team board filters and sort, and bad values are dropped". `teamBoardNav.test.tsx`: the `parseFilters` and summary tests.
- AC6 -> `TeamBoard.test.tsx`: "Sort by reads the team board ...", "Show older Done reads the team board with done=all", "a narrow viewport shows the column selector and stores the choice for this team board".
- AC7 -> `TeamBoard.test.tsx`: "a card link carries the team board return state ...". `teamBoardNav.test.tsx`: "Back to board with the team board state %j", "a team board state with a bad team ID gives the board of the task project", "a denied task read shows no team board link and no filter IDs". Round 6: "a 403 reload after an ok read shows no team board link and no filter IDs", "a downgrade to Portfolio viewer with the task reload pending shows no team board link".
- AC8 -> `TeamBoard.test.tsx`: "AT-09: Move to sends the revisions with no drop position and reloads the team board", "a team board card is not draggable and has no reorder controls", "the team board subscribes to no live topic, and the project board still does".
- AC9 -> `web/src/TeamBoardCreate.test.tsx`: "KX-06: the form preselects the board team ...", "KX-06: Create without a Project or Operational choice shows the error and sends nothing".
- AC10 -> `TeamBoardCreate.test.tsx`: "AC-17: Operational creates a task of the board team with no project ...", "AC-06: a project choice sends project_id ...", "AC-17: Operational is no choice for a team whose board the actor cannot open", the two person cases, "the project choices hold the projects of every page", "a server refusal of operational work names the team, not a project".
- AC11 -> the existing Vitest files, unchanged. `TeamBoardCreate.test.tsx`: "the project board form has no Project or Operational choice and reads no team board list".
- AC12 -> `e2e/tests/team-board.spec.ts` (Playwright project `team-board`).
- AC13 -> `tests/test_workflow_docs.py::test_readme_team_board_api`, `tests/test_e2e_runner.py::test_signed_in_texts_match_the_app` and `test_leak_check_covers_the_user_bar`.
- AC14 -> `teamBoardNav.test.tsx`: "a downgrade while a team board is open removes the team name, the cards and the choices", "a downgrade while the team board list is open removes the team names".
- AC14 -> `teamBoardNav.test.tsx`: "an administrator-to-Contributor downgrade drops the old answers of an open team board", "an administrator-to-Contributor downgrade reads the team board list again".
- AC15 -> `TeamBoard.test.tsx`: "a refusal with a person and a %s project with no card here" (2 cases), "a revoke, then a window focus: the project name goes from the choices", "Load more with a revoked project filter drops the cards, the choice and the filter", "a readable project with no team card stays in the filter, the address and the summary", "an accepted person filter stays when the first people answer does not list the person", "a revoke, then Refresh: the project name goes from the cards, the choices and the summary", "a revoke, then Refresh with no project chosen: the project leaves the choices", "a chosen person that the people choices do not hold leaves the filter", "AT-41: a 404 on the %s clears the board with the not-found message". Round 5: "a failed project check runs once, keeps the filter, and runs again only after Refresh". Round 6: "a second refusal checks a readable project again, and a lost project leaves the filter".
- AC16 -> `TeamBoardCreate.test.tsx`: "a Refresh after a revoke removes the chosen project and its notes, and keeps the draft", "a dropped board team leaves the team, the scope and the people blank, and Create waits", "a dropped board team also clears a chosen project", "a failed reload of the team board list keeps the Operational choice", "a denied project read removes the project from the choices and loads the list again", "a switch of project while the create waits in the queue sends nothing", "a team that the team list dropped is not chosen again when the list brings it back", "a first team list without the board team keeps the board team for a later list", and the switch back in "AC-17: Operational is no choice for a team whose board the actor cannot open". Round 5: "a team board whose team is not usable preselects no other team", "a failed reload of the team list keeps the team and the Operational choice". Round 6: "a denied people read of the board team clears the board with the not-found message".

## Decision log

- 2026-12-21: The navigation is a "Team boards" link to a list page at `/teams`, not one link for each team in the top bar. Spec 065 says that the navigation lists the team boards in `AppShell.tsx`. A list in the top bar adds a request to every signed-in page and changes every App test. The link sits in the main links, which the narrow Menu (Collapsible) already holds. The PR lists this for the approver.
- 2026-12-21: One `BoardScreen` serves both boards with a board target. Rejected: a copy of the board for teams, because spec 065 rejects a second component tree.
- 2026-12-21: `TaskCard.project` is optional. A project board card has no such key, so the project board renders as before. Rejected: a separate card type in every board hook.
- 2026-12-21: The Operational choice uses `GET /api/v1/team-boards`. The client has no team membership list, and this route lists exactly the teams that pass AC-17 for the actor. Rejected: always offering Operational, because the server refusal comes only after the user saves.
- 2026-12-21: The project choices filter the project list by lifecycle status in the client. The project list has no "can create a task" flag. The server stays the authority, so a stale list gives a server refusal, not a wrong task.
- 2026-12-21: The team board loads its filter options again after its own create. The first browser run showed that a new project of the board was no filter choice. The project board keeps its options, as before.
- 2026-12-21 (round 2): The team routes follow the confirmed role, as the inbox does (PM-50 A). The screen for a viewer shows what the API answers a viewer, and sends no request.
- 2026-12-21 (round 2): The team board choices reload after the user's own board actions, not on a timer or a live event. They keep the shown choices until the answer arrives, so a checkbox never disappears under the pointer.
- 2026-12-21 (round 2): A queued create compares the project, the team and the origin as well as the notes. Two projects can have the same name, owner and visibility. The queued create still sends the confirmed assignees when it starts, so a reload can remove a person but never add one (packet 045 test).
- 2026-12-21 (round 3): The team screens use the role in their key. A downgrade from administrator to Contributor otherwise keeps answers that the old role read.
- 2026-12-21 (round 3): A filter value leaves only after a refusal of the server, or after a later choices answer drops a value that an earlier answer offered. The API accepts a readable project with no task on the board, so a first answer proves nothing.
- 2026-12-21 (round 4): A refusal of the server names no value. So the board removes a person outside the choices, which the API always refuses. It checks an unlisted project with the existing project read, with no API change.
- 2026-12-21 (round 4): After a dropped team, the form never selects a single remaining team. A silent new team gives the task another audience.
- 2026-12-21 (round 6): The project check belongs to each refusal answer, not to a flag. Two refusals in a row are two answers, and access can change between them.
- 2026-12-21 (round 6): A `403` or `404` on the people read of the board team in the create form is a loss of the board. The board applies its own denial.
- 2026-12-21 (round 5): A failed project read waits for a user action or a new refusal. An automatic retry repeats a failing read without end and holds the board queue.
- 2026-12-21: The team board subscribes to no live topic. The `team-board` topic does not exist before I3-05. The hub denies a subscription to an unknown topic (`parse_topic()` in `api/src/pm/live/topics.py`).
