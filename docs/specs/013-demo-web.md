# Add the demo slice web screens: project list, project form, board and moves

**Spec file:** `docs/specs/013-demo-web.md`  
**Spec slug:** demo-web  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-06

## Problem statement
- Problem: packet 012 delivered the demo slice API (DEC-36). The web page still shows only the signed-in user and Sign out. Nobody can do the slice in a browser.
- Goal: minimal screens, so that a user can do the whole slice in a browser:
  1. sign in
  2. see the projects
  3. create a project
  4. open its board
  5. create a task with a responsible team
  6. change the task status
  7. reload the page and see the change.
- Audience: a small internal group of colleagues, on the development stack with Dex sign-in, around 2026-12-11.
- David's decision: a working flow is enough. No polish and no drag and drop. A status change uses buttons on each card.
- Affected area:
  - `web/src`: the screens, the URL scheme, the API calls and one stylesheet
  - `web/vite.config.ts`: the explicit SPA fallback of the development server
  - `tests/`: the proxy fallback, the source checks and the README check
  - `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-06.md`.
- Expected outcome: a Contributor signs in, creates a project and a task, moves the task, reloads `/projects/<id>` and sees the saved state. A Portfolio viewer sees the project list without any write control.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-36 | C | 07-decision-register.md, section 5.15 | The demo slice screens before GATE-I2. GATE-I2 still applies to the rest of Increment 2 |
| 06 section 2.4 | C | 06-delivery-and-acceptance.md | The first usable slice in a browser, without its live part. Refer to "Follow-ups" |
| PR-01 | C | 01-work-management.md, section 2 | The combined project list of the API, with a new project after its creation |
| PR-02 | C / P | 01-work-management.md, section 2 | C parts that packet 012 accepts: name, description, start and target dates, priority (default Medium) and visibility (default organisation). RAG and custom fields wait |
| PR-03 | C | 01-work-management.md, section 2 | The list shows the status and the task counts for To Do, In Progress, Blocked and Done |
| KB-01 | C | 01-work-management.md, section 3 | One board for each project, with the four columns |
| KX-01 | C | 01-work-management.md, section 9.1 | Part: page title and project context, Create task and Refresh, the scope label "Work you can access" and the four labelled columns in the fixed order. Counts come from the server before the limit. Filters and the connection indicator wait |
| KX-02 | C | 01-work-management.md, section 9.1 | Part: the card shows the display ID, the title and the responsible team, and has a labelled Move to control. Assignees, the task link and the actions menu wait |
| KX-04 | C | 01-work-management.md, section 9.1 | Part: the first 50 cards of each column, with the total ("50 of N shown"). The server decides every position. Load more waits |
| KX-05 | C | 01-work-management.md, section 9.1 | The Done column shows the exact UTC cutoff with the seconds and the fraction from the server, the recent count and the complete count. Show older Done shows every Done task |
| KX-06 | C | 01-work-management.md, section 9.2 | Part: a labelled form with title (required), description (optional) and responsible team (required). The project context is fixed. A team is preselected only when exactly one choice exists. The form keeps the entered text on errors and blocks a second submission while one is pending. Assignees wait |
| KX-08 | C | 01-work-management.md, section 9.2 | Part: Move to sends the destination and the expected workflow and scope revisions. On success the board reloads. On failure the board reloads from the server and the page announces the reason |
| KX-09 | C | 01-work-management.md, section 9.2 | Part: Move to works by keyboard and by click. The page announces successful and failed moves. An empty column, a failed load and denied access give different messages. The board refreshes after the actor's own save and on Refresh. The phone column selector waits |
| D-05 | C | 01-work-management.md, section 4.1 | A stale move gives useful reload feedback: "This task changed. The board is reloaded." |
| AC-02 | C | 03-access-control.md, section 2 | A Portfolio viewer gets no create control, no move control and no board link. The server stays the authority. A direct board address shows the server's denial |
| AC-05, AC-06 | C | 03-access-control.md, section 2 | Contributors and administrators get the create forms. The server checks every write |
| SES-01 item 3 | C | ARCHITECTURE.md 4.3 | Only a direct user action sends `X-PM-Interaction: user`. Reloads after a write, conflict reloads and focus refreshes send no marker |
| DEC-29.5 | C | 07-decision-register.md, ARCHITECTURE.md 6.6 | The page address holds IDs only. The screens write no application data to browser storage. Sign-out stays as in packet 007 |
| CSP-01 | C | ARCHITECTURE.md 9.4 | All user text renders as text. No `dangerouslySetInnerHTML`, no inline script, no inline style. One packaged stylesheet. The CSP does not change |
| Accessibility (04 section 2 and section 6) | C (DEC-11) | 04-non-functional-and-operations.md | Part: keyboard operation, labelled controls, validation messages with `role="alert"` and status changes without dragging. The full WCAG 2.2 AA test waits |

This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## Scope
In scope:
- The URL scheme `/`, `/projects` and `/projects/<project_id>` on the History API, without a routing library.
- The project list with a Create project form.
- The project board with a Create task form, Move to buttons on each card, Refresh and Show older Done.
- The role rule for the controls, the 401 rule and the focus refresh.
- An explicit `appType: "spa"` in `web/vite.config.ts`. The production Nginx already serves `index.html` for every path outside `/assets/`, `/api/v1` and `/auth`.
- One stylesheet, `web/src/styles.css`.
- Tests: Vitest and Testing Library for the screens, pytest for the proxy fallback, the source rules and the README.
- README: a "Demo walk-through" section.

Out of scope / non-goals:
- Any API or migration change. Every screen uses the packet 012 API as it is.
- Live updates, notifications, the editor notice and the activity display (Increment 2, behind GATE-I2).
- Assignees, comments, filters, search, My tasks, team boards, manual reorder, drag and drop, Load more and Sort by (Increment 2).
- Task detail, edit and archive screens, grant management and administration screens (Increments 2 and 4).
- Custom fields, dashboards and exports (Increments 3 to 6).
- Tailwind CSS, TanStack Router and TanStack Query. Refer to "Decision log".
- A Playwright end-to-end test. Card `t_a10d0dbf` covers it.
- New dependencies, and Node, TypeScript or React version changes.

## Assumptions
- The role in `GET /api/v1/me` decides which controls show. Contributors and administrators get the create forms and Move to. Portfolio viewers get none. The server checks each request again.
- A viewer cannot read any board (packet 012: 403). The viewer list therefore shows project names as text, not as board links.
- The project list reads one page of at most 200 projects (`limit=200`, the API maximum). The list says "200 of N shown" when the API has more. Load more for projects waits.
- The team select reads one page of at most 200 teams. It leaves out retired teams, because the API refuses a retired team (422). An administrator sees retired teams in `GET /api/v1/teams`.
- A reload after a write, a reload after a failed move and a refresh on window focus are refetches. They send no marker (SES-01 item 3). Opening a screen, Refresh and Show older Done are user actions.
- The 409 body holds the current card. The screen still reloads the whole board, so the columns and the counts agree with the server.
- A 422 body of a create holds `detail` items with `loc` and `msg` (packet 012). `loc` `["body", "<field>"]` belongs to that field. Other items show at the top of the form. The screen removes the Pydantic prefix "Value error, " from a message.

## Proposed behavior / API
### Public interface
New and changed files in `web/src`:

| File | Purpose |
|---|---|
| `api.ts` | `apiFetch()` gains an optional JSON body. `requestJson()` turns a response into an `ApiResult` |
| `labels.ts` | The display names of the workflow states, the project statuses, the priorities and the visibilities |
| `fieldErrors.ts` | Reads a 422 `detail` list into field errors |
| `projectsApi.ts` | `listProjects()` and `createProject()` with their types |
| `boardApi.ts` | `getBoard()`, `createTask()` and `moveTask()` with their types |
| `teamsApi.ts` | `listUsableTeams()` |
| `route.ts` | `parseRoute()`, `projectPath()` and `useRoute()` |
| `Link.tsx` | An in-app link that uses `pushState` for a plain click |
| `useApiData.ts` | Loads data for a screen, ignores stale answers and refreshes on window focus without the marker |
| `useMoveTask.ts` | Move to: one move at a time, the result message and the reload |
| `ProjectList.tsx`, `ProjectForm.tsx` | The project list and the Create project form |
| `Board.tsx`, `BoardColumn.tsx`, `TaskForm.tsx` | The board, one column with its cards, and the Create task form |
| `DoneWindowNote.tsx` | The KX-05 note of the Done column and Show older Done |
| `FieldError.tsx` | One field error with `role="alert"` |
| `App.tsx` | The session, the header and the screen for the current address |
| `styles.css` | The layout. `main.tsx` imports it |

### URL scheme
- `/` and `/projects`: the project list.
- `/projects/<project_id>`: the board of that project. `<project_id>` must be a UUID.
- Any other path shows "Page not found." with a link to the projects. A board path with an ID that is not a UUID does the same. It sends no API request for the board.
- A link click uses `history.pushState()`. Back and Forward use `popstate`. A modified click (Ctrl, Meta, Shift or a middle click) keeps the browser default, so a new tab opens.
- On a reload, the screen comes from `window.location.pathname`.

### API calls

| Screen | Call | Marker |
|---|---|---|
| Every screen | `GET /api/v1/me` (packet 007) | `user` on page load, none on focus |
| Project list | `GET /api/v1/projects?limit=200` | `user` on open and Refresh, none on a reload after a create and on focus |
| Create project | `POST /api/v1/projects` with `X-PM-CSRF-Token` | `user` |
| Board | `GET /api/v1/projects/<id>/board?done=recent` or `?done=all` | `user` on open, Refresh and Show older Done. None on a reload after a write and on focus |
| Create task | `GET /api/v1/teams?limit=200`, then `POST /api/v1/tasks` with `X-PM-CSRF-Token` | `user` for the form open and the create. None for the team reload after a 422 and on focus |
| Move to | `POST /api/v1/tasks/<task_id>/move` with `X-PM-CSRF-Token` | `user` |

Request bodies:
- Create project: `name`, `priority` and `visibility` always. `description`, `start_date` and `target_date` only when the field is not empty.
- Create task: `title`, `project_id` (the open board) and `team_id` when a team is chosen. `description` only when the field is not empty.
- Move: `status`, `expected_workflow_revision` and `expected_scope_revision`, from the card as the board showed it.

### Results and messages

| Answer | Project list or board read | Create project or create task | Move |
|---|---|---|---|
| 200 or 201 | Shows the data | Closes or clears the form, reloads without the marker, shows a status message | Reloads the board without the marker. Status message "T-n moved to <state>." |
| 401 | The page shows the sign-in link | Same | Same |
| 403 | Board: "You do not have access to this board." | "You cannot create a project." or "You cannot create a task in this project." in the form | Alert "You cannot move this task. The board is reloaded." Reload |
| 404 | Board: "This project was not found." | Not used | Alert "This task is no longer available. The board is reloaded." Reload |
| 409 | Not used | Not used | Alert "This task changed. The board is reloaded." Reload |
| 422 `detail` | Not used | The messages at their fields. The entered text stays | Alert "The move failed. The board is reloaded." Reload |
| 422 `invalid_reference` | Not used | Task: "The team or the project is not available. The team list is reloaded." The team list reloads | Not used |
| Other status or network error | "The projects could not be loaded. Try Refresh." or "The board could not be loaded. Try Refresh." | "The request failed. Try again." | Alert "The move failed. The board is reloaded." Reload |

- Nothing changes on screen before the server answers. There is no optimistic local state.
- While a create waits for its answer, its Create and Cancel buttons are disabled. While a move waits, the move buttons are disabled.
- A late answer of an unmounted screen changes no newer screen and sends no reload.
- A move waits for the newest board answer, not for its own reload. A stalled older reload never keeps the move buttons disabled.
- After a 401 or a sign-out, no `/me` answer of a read that was sent earlier can sign the user in again.
- A server value that the screen cannot format shows unchanged. A malformed 422 item shows a form-level message.

### Examples
```text
GET  /projects/0190...           -> index.html, then GET /api/v1/projects/0190.../board?done=recent (X-PM-Interaction: user)
Move "T-12" to Blocked            -> POST /api/v1/tasks/<id>/move {"status": "blocked", "expected_workflow_revision": 1, "expected_scope_revision": 1}
409 on that move                  -> alert "This task changed. The board is reloaded.", GET .../board?done=recent (no marker)
Viewer opens /projects             -> list without "Create project", names as text
Viewer opens /projects/<id>        -> "You do not have access to this board."
```

## Acceptance criteria
- AC1: The URL scheme works. `/` and `/projects` show the project list, and `/projects/<uuid>` shows its board, also on a fresh page load. A link click uses `pushState`, and Back returns to the previous screen. An unknown path or a non-UUID board ID shows "Page not found." and sends no board request. The page address holds IDs only.
- AC2: The production proxy serves `index.html` with the CSP-01 header for `/projects` and `/projects/<uuid>`. `web/vite.config.ts` sets `appType: "spa"`, so the development server serves `index.html` for these paths too.
- AC3: The project list reads `GET /api/v1/projects?limit=200` and shows the display ID, the name, the status and the four task counts of each project. It says "N of M shown." when the API total is larger than the page. It says "No projects." for an empty list. "Refresh" reads the list again with the marker.
- AC4: A Contributor or administrator opens Create project. The form shows labelled fields for name, description, start date, target date, priority (default Medium) and visibility (default Organisation). Submit sends the body of "Request bodies" with the CSRF token and the marker. A 201 closes the form, reloads the list without the marker and announces the new project.
- AC5: A 422 answer of a create shows each message next to its field with `role="alert"`, linked with `aria-describedby`. A message without a known field shows at the top of the form. The entered values stay. A second submit is impossible while one is pending. Cancel is disabled while a create is pending.
- AC6: The board reads `GET /api/v1/projects/<id>/board`. It shows the project name and display ID and the scope label "Work you can access". It shows four labelled columns in the order To Do, In Progress, Blocked, Done. Each column shows its total. A card shows the display ID, the title and the team name. A column with more cards than shown says "50 of N shown". An empty column says "No tasks.".
- AC7: The Done column shows the exact UTC cutoff, the recent count and the complete count. The cutoff keeps the seconds and the fraction from the server, for example `2026-11-06 09:30:15.123456 UTC`. A value that does not parse shows unchanged. "Show older Done" reads the board with `done=all`, and "Show recent Done" goes back. "Refresh" reads the board again with the marker.
- AC8: A Contributor or administrator gets a Create task form on the board. The team select lists the non-retired teams of `GET /api/v1/teams`. It preselects the team when exactly one exists. Submit sends the body of "Request bodies" with the CSRF token and the marker. A 201 clears the form and reloads the board without the marker. The new task shows where the server puts it.
- AC9: A 422 `invalid_reference` answer of Create task shows its message and reloads the team list. A team that the API no longer returns is no longer in the select.
- AC10: Each card of a Contributor or administrator has a "Move to" group with one button for each other state. A click sends the move body with the card's revisions, the CSRF token and the marker. Success announces the move and reloads the board without the marker.
- AC11: A failed move changes nothing on screen before the server answer. 409, 403, 404 and every other failure show the alert of "Results and messages" and reload the board without the marker. A later move uses the revisions of the reloaded card.
- AC12: A Portfolio viewer sees no Create project button, no Create task form and no Move to buttons. Project names are text, not board links. A viewer who opens a board address sees "You do not have access to this board.".
- AC13: A 401 answer on any screen request shows the sign-in link. A window focus refresh reloads the open screen without the marker. The screens write nothing to `localStorage` or `sessionStorage`.
- AC14: All user text renders as text. A title that holds HTML shows the HTML characters and adds no element. The source has no `dangerouslySetInnerHTML`, no `innerHTML` and no `style` attribute. The layout comes from one imported stylesheet. The build passes `check:no-eval`. The CSP text does not change.
- AC15: Every form field has a label. Every action is a `<button>` or a link. Error messages use `role="alert"`, and success messages use `role="status"`. Move to works by keyboard, because it is a set of buttons.
- AC16: `README.md` has a "Demo walk-through" with the steps, the synthetic users and what each one can do, and the `dev-seed` command. `CHANGELOG.md` and `log/changelog-2026-12-06.md` record the packet.

## Security considerations
- Auth/authz impact:
  - The screens hide controls by the role from `/me`. This is convenience only. The server checks every request (POL-01, POL-02), as packet 012 tests.
  - A direct board address as a viewer shows the server's 403 answer.
  - No new route, no change to sign-in, sessions or CSRF.
- Input handling or injection risk:
  - React renders every user string as text. A test renders a title with HTML. Source checks forbid `dangerouslySetInnerHTML`, `innerHTML` and `style` attributes.
  - The board path accepts a UUID only. Other paths make no API request.
  - The client sends JSON bodies with `Content-Type: application/json`. The server validates every field.
- Secrets or credential handling:
  - The CSRF token stays in memory, as in packet 007. Every `POST` sends it in `X-PM-CSRF-Token`. The token never goes into the page address or browser storage.
- Data exposure or privacy impact:
  - The page address holds IDs only (DEC-29.5). Titles and names stay in memory.
  - The screens write nothing to browser storage. Sign-out clears the memory and storage as in packet 007.
  - A 422 message comes from the server and never echoes client input (packet 012 AC21).
- File system access impact: none.
- Network or external service impact: same-origin requests only, with `credentials: "same-origin"` and `cache: "no-store"`.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers:
  - Check that no write updates the screen before the server answers.
  - Check that reloads after a write and focus refreshes send no `X-PM-Interaction` header.
  - Check that the CSP header text in `deploy/nginx/templates/security-headers.inc.template` does not change.

## Edge cases
- A project with no tasks: four columns with "No tasks.".
- A column with more than 50 cards: "50 of N shown".
- An empty project list.
- A whitespace-only project name: the server's 422 message at the name field.
- A target date before the start date: the server's 422 message at the top of the form.
- A team list with one team: the team is preselected.
- A team list with no usable team: the select has only the placeholder, and the server refuses the create.
- A board address with a non-UUID ID, for example `/projects/abc`.
- A move while another move is pending: the buttons are disabled.
- Two moves of the same card with the same revision in two tabs: the second gets 409.
- A session that expires while the board is open: the next request gets 401 and the sign-in link shows.

## Test guidance
- AC1 -> `web/src/route.test.ts`, and the three routing tests in `web/src/App.test.tsx`
- AC2 -> `tests/test_proxy_image.py::test_spa_index`, `tests/test_nginx_config.py::test_prod_routes_and_cache`, `tests/test_web_config.py::test_vite_serves_spa_fallback`
- AC3 -> `web/src/ProjectList.test.tsx`
- AC4 -> `web/src/ProjectForm.test.tsx`
- AC5 -> `web/src/ProjectForm.test.tsx`, `web/src/TaskForm.test.tsx`, `web/src/fieldErrors.test.ts`
- AC6 -> `web/src/Board.test.tsx`
- AC7 -> `web/src/Board.test.tsx`
- AC8 -> `web/src/TaskForm.test.tsx`
- AC9 -> `web/src/TaskForm.test.tsx`
- AC10 -> `web/src/Board.test.tsx`
- AC11 -> `web/src/Board.test.tsx`
- AC12 -> `web/src/ProjectList.test.tsx`, `web/src/Board.test.tsx`
- AC13 -> `web/src/App.test.tsx`, `web/src/Board.test.tsx`, `web/src/ProjectList.test.tsx`
- AC14 -> `web/src/Board.test.tsx` (the HTML title), `tests/test_web_config.py::test_web_source_renders_text_only`, `tests/test_nginx_config.py::test_csp_matches_architecture`, `make test` (`check:no-eval`)
- AC15 -> the label and role queries in every screen test
- AC16 -> `tests/test_workflow_docs.py::test_readme_demo_walk_through`

## Follow-ups
C rules that the screens do not meet yet. Each waits for the named increment:
- 06 section 2.4, the DEC-17 sentence (C): a second user sees the move within about 1 second. RT-01, RT-02 and RT-07 (Increment 2, behind GATE-I2).
- KX-01 (C): filters and the connection indicator (Increment 2).
- KX-02 (C): assignees and Unassigned, the task link through the title and the task actions menu (Increment 2).
- KX-03 (C): board filters (Increment 2).
- KX-04 (C): Load more for each column and for the project list (Increment 2, with the encrypted cursor).
- KX-06 (C): assignees in the form, and the owner and visibility notes before save (Increment 2). Server-side duplicate protection with `Idempotency-Key` is P (ARCHITECTURE.md 10.2).
- KX-07 (C): the task detail page with a stable address (Increment 2).
- KX-09 (C): the phone column selector, focus restore after dialogs, and live changes under RT-02 and RT-03 (Increment 2).
- KX-10 and KX-11 (C): manual reorder, drag and drop and Sort by (Increment 2).
- ACT-01 and AC-22 (C): the activity display (Increment 2, behind GATE-I2).
- 04 accessibility (C, DEC-11): the full WCAG 2.2 AA test with contrast and screen-reader checks (before the pilot).
- CSP-01 (C): "verify every interactive screen with the policy enforced" needs a browser test through the production proxy. Card `t_a10d0dbf` adds the Playwright smoke test.
- Edit, archive and restore screens for projects and tasks, grant management and administration screens: AC-10, AC-12, AC-13, AC-14 and AC-16 (Increments 2 and 4).

Document changes for a separate packet. This packet must not edit these documents:
- ARCHITECTURE.md 3.3: the demo screens use the History API, plain `fetch` and one plain stylesheet. TanStack Router, TanStack Query (P) and Tailwind CSS v4 (C, DEC-15) come with the first full screen packet of Increment 2.
- ARCHITECTURE.md 9.1 (frontend structure, P): the demo files are flat in `web/src`, not in `app/`, `api/` and `styles/`.
- ARCHITECTURE.md 12.8: record that the development server uses `appType: "spa"` for the same SPA fallback as the production `try_files`.
- 06-delivery-and-acceptance, section 2.4: note that the screens of packet 013 complete the slice without its live part.

## Decision log
- 2026-12-06: no routing library. Two screens need only `pushState` and `popstate`. TanStack Router (P) comes with the board filters of Increment 2.
- 2026-12-06: no TanStack Query. Every write reloads the affected data from the server, so the screens need no cache. One small hook ignores stale answers.
- 2026-12-06: a plain stylesheet, not Tailwind CSS. David asked for no new dependencies and a stylesheet. Tailwind CSS v4 is C (DEC-15) and stays the styling choice. The demo stylesheet is small, so the Tailwind packet replaces it.
- 2026-12-06: Move to is a set of buttons on each card, not a select. A button is one keyboard action and one click. A select that sends on change fires on arrow keys in some browsers.
- 2026-12-06: the project list shows names of viewers as text. The API denies every board to a viewer (AC-02), so a link only leads to a denial.
- 2026-12-06: the team select leaves out retired teams. The API refuses them with 422, and 01-work-management section 5.1 (P) blocks new assignments to a retired team.
- 2026-12-06: reloads after a write and after a failed move send no marker. They are refetches (SES-01 item 3). The user action that caused them already sent the marker.
- 2026-12-06 (review round 1): `reload()` always uses the current loader and resolves only when the newest request has its answer. A pending move kept an old `reload`, so it reloaded the wrong Done scope. A focus refresh during the reload enabled the move buttons too early.
- 2026-12-06 (review round 1): the board heading renders while it loads, and Refresh clears an old move message.
- 2026-12-06 (Codex review, round 2): Cancel is disabled while a create is pending. A late answer of a cancelled form closed a reopened form, and a second create was possible.
- 2026-12-06 (Codex review, round 2): the task form stays mounted when a board refresh fails. A failed focus refresh unmounted the form and lost its pending guard.
- 2026-12-06 (Codex review, round 2): `reload()` sends nothing after its screen unmounts. A move or create that answered after navigation sent a needless request.
- 2026-12-06 (Codex review, round 3): every caller of `reload()` joins one waiting list. The newest answer releases the list, also when it fails. A stalled older reload kept the move buttons disabled.
- 2026-12-06 (Codex review, round 3): `/me` reads are numbered. An answer applies only when it is newer than the last applied answer. A 401 or a sign-out marks every earlier read as stale.
- 2026-12-06 (Codex review, round 3): a cutoff with an invalid offset, for example `+25:00`, shows unchanged. The converted date was invalid, and `toISOString()` threw during render.
- 2026-12-06 (Codex review, round 3): the test stub records every request without a handler. A shared `afterEach` fails the test when the list is not empty.
- 2026-12-06 (round 3 generalising check): a malformed 422 item and a task ID that `encodeURIComponent` cannot encode now end as a normal failure. Both threw before.
- 2026-12-06 (round 4, DEC-29.5): a `/me` check that returns another user or no user hides the screen and clears the browser state before it renders. A page restored from the back-forward cache shows nothing until `/me` confirms the session.
- 2026-12-06 (Codex review, round 5): a session generation counter stops a switch that a 401 overtakes. A screen that mounts after a background check loads without the marker. A resumed tab hides its mounted content until `/me` answers.
- 2026-12-06 (Codex review, round 6): a resume or a restore marks every earlier `/me` read as applied. Only a later read can reveal content or set the session.
- 2026-12-06 (Codex review, round 2): the Done cutoff shows the exact server value in UTC. The minute form showed an earlier boundary than the server filter uses. The fraction stays as text, because `Date` keeps milliseconds only.
- 2026-12-06: `appType: "spa"` is the Vite default. The config sets it explicitly, so a test can see it and a later change cannot remove the fallback by accident.
