# Test Plan: demo-web

Path: `docs/test-plans/013-demo-web.md`

Spec: `docs/specs/013-demo-web.md`

## What changed
- `web/src`: the project list, Create project, the project board, Create task and Move to, on the packet 012 API.
- The URL scheme `/`, `/projects` and `/projects/<project_id>` on the History API.
- `useApiData()`: loads, drops stale answers and refreshes on focus without the marker.
- One stylesheet, `web/src/styles.css`.
- `web/vite.config.ts`: an explicit `appType: "spa"`.
- README: the "Demo walk-through" section.

## How the tests run
- Vitest with jsdom and Testing Library (`npm --prefix web test`). No new dependency.
- `testSupport.stubApi()` replaces `fetch`. It answers each request by "METHOD path". The tests therefore see every API call, its headers and its body.
- The stub records every request without a handler. The shared setup file `web/src/testSetup.ts` fails the test in `afterEach` when that list is not empty. The production code catches a rejected `fetch`, so a throw alone does not fail a test.
- `deferred()` holds a response open, so a test can act while a request waits.
- The pytest files read the configuration and the source as text. `tests/test_proxy_image.py` runs the production proxy image in Docker.
- No test connects to a database. The screens use only the packet 012 API, which its own tests cover.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `route.test.ts` (list paths, board paths, the not-found paths). `App.test.tsx`: "a page load on /projects/<id> opens the board as a user action", "a link opens the board with pushState, and Back returns to the list", "shows Page not found and reads no board" |
| AC2 | `tests/test_proxy_image.py::test_spa_index` (`/projects` and `/projects/<uuid>`), `tests/test_nginx_config.py::test_prod_routes_and_cache`, `tests/test_web_config.py::test_vite_serves_spa_fallback` |
| AC3 | `ProjectList.test.tsx`: the row cells and headers, "says how many are shown", "No projects.", the failed load |
| AC4 | `ProjectForm.test.tsx`: the labels and defaults, "a name only sends name, priority and visibility", "filled optional fields go into the body" |
| AC5 | `useApiData.test.tsx`: the waiting callers, the stalled reload, the unmount. `ProjectForm.test.tsx`: the 422 field and form messages, the pending submit, Cancel during a pending create. `TaskForm.test.tsx`: the 422 title and team messages, Cancel during a pending create, the failed refresh during a pending create. `App.test.tsx`: the late answers after navigation. `fieldErrors.test.ts` |
| AC6 | `Board.test.tsx`: "four labelled columns in the fixed order", "a column with more cards than shown says so" |
| AC7 | `DoneWindowNote.test.ts`: the exact cutoff with seconds, a microsecond fraction, no fraction, `Z`, `+00:00`, other offsets and unparseable values. `Board.test.tsx`: the Done window and Show older Done, "Refresh reads the board again as a user action" |
| AC8 | `TaskForm.test.tsx`: the team select, the single-team preselection, the create body and the reload, the description |
| AC9 | `TaskForm.test.tsx`: "invalid_reference reloads the team list without the old team" |
| AC10 | `Board.test.tsx`: "Move to sends the card's revisions with the CSRF token, then reloads without the marker" |
| AC11 | `Board.test.tsx`: the 409 test, the 403, 404 and 503 cases, "nothing moves on screen before the server answers", the network error |
| AC12 | `ProjectList.test.tsx`: "a Portfolio viewer gets no Create project and no board link". `Board.test.tsx`: "a Portfolio viewer sees no Create task and no Move to", the 403 board message |
| AC13 | `App.test.tsx`: "401 from a screen shows the sign-in link", the focus refresh, and the four late `/me` tests of round 3. `ProjectList.test.tsx` and `Board.test.tsx`: the 401 and focus refresh tests |
| AC14 | `Board.test.tsx`: "a title and a team name with HTML show as text". `tests/test_web_config.py`: `test_web_source_renders_text_only` and its adversarial cases. `tests/test_nginx_config.py::test_csp_matches_architecture`. `make test` runs `check:no-eval` on the build |
| AC15 | The label, `role="alert"`, `role="status"` and button queries in every screen test |
| AC16 | `tests/test_workflow_docs.py::test_readme_demo_walk_through` |

`api.test.ts` also checks the JSON body, the `requestJson()` result for each status and `canWrite()`.

## Adversarial cases
Beyond the spec edge cases:
1. A title and a team name that hold HTML and a script tag show as text. No `img`, `b` or `script` element appears (`Board.test.tsx`).
2. A 409 on a move, then a second move of the same card. The second move sends the revision of the reloaded card (`Board.test.tsx`).
3. The chosen team retires before the create. The 422 `invalid_reference` answer reloads the team list. The old team is gone, and the next create cannot send it (`TaskForm.test.tsx`).
4. A double submit of Create project sends one request (`ProjectForm.test.tsx`).
5. A board path that is not a UUID, including an encoded `../api/v1/me`, makes no API request (`route.test.ts`, `App.test.tsx`).
6. "Show older Done" while a move is pending. The reload after the move keeps the all scope (`Board.test.tsx`, review round 1).
7. A focus refresh during the reload after a move. The move buttons stay disabled until the newest board answer arrives (`Board.test.tsx`, review round 1).
8. Cancel during a pending Create project or Create task does nothing. The text stays, and a second submit sends no second request (`ProjectForm.test.tsx`, `TaskForm.test.tsx`, Codex round 2).
9. A failed focus refresh during a pending Create task keeps the form and its pending guard (`TaskForm.test.tsx`, Codex round 2).
10. A create or a move that answers after navigation changes nothing on the newer screen and sends no reload (`App.test.tsx`, Codex round 2).
11. A cutoff in another offset converts to UTC and keeps every fraction digit. A cutoff with month 13 shows unchanged (`DoneWindowNote.test.ts`, Codex round 2).
12. The reload after a move stalls, and a focus refresh answers OK. The board shows the refresh, and the move buttons work again (`Board.test.tsx`, Codex round 3).
13. A newer reload fails while the older one stays pending. The waiting caller still resolves, and the failure shows (`useApiData.test.tsx`, Codex round 3).
14. A focus `/me` or the initial `/me` answers OK after a screen 401. The sign-in link stays, and the screen does not mount again (`App.test.tsx`, Codex round 3).
15. A `/me` answers OK after a sign-out, or after a newer `/me` answer 401. The user stays signed out (`App.test.tsx`, round 3 generalising check).
16. A cutoff with the offset `+25:00`, `-24:00` or `+05:60` shows unchanged and does not throw (`DoneWindowNote.test.ts`, Codex round 3).
17. A 422 item without `loc` or `msg` ends as a normal failure. A task ID with an unpaired surrogate does the same (`fieldErrors.test.ts`, `Board.test.tsx`, round 3 generalising check).
18. Round 4 (DEC-29.5, AC-29), in `App.test.tsx`:
    - A focus check returns user B while user A has a draft and a board. Nothing of A remains, and B writes with the CSRF token of B. A late board answer of A changes nothing.
    - A focus check returns user A again. The draft and the board stay.
    - A focus check returns signed out. Nothing of A remains, and browser storage is empty.
    - A page restored from the back-forward cache hides all content until `/me` answers.
19. Round 5 (Codex review), in `App.test.tsx`:
    - A 401 arrives while the switch clears the browser state. The sign-in link shows, and nothing of A or B shows.
    - After a background switch, the first board or project read of B has no marker. A later navigation sends it again.
    - A page restored from the back-forward cache mounts the screen of B as a user action.
    - A resumed tab hides the content until `/me` answers. The same user gets the same draft back without a new read.
    - A resumed tab that finds B or no session shows only the fresh screen of B or the sign-in link.
    - A focus after a hidden period also hides the content. A plain focus hides nothing.
    - A 401 during a resume wins over the later `/me` answer of that resume.
    - A failed page-load `/me` shows the sign-in link. A failed resume check keeps the content hidden until a later check.
20. Round 6 (Codex review), in `App.test.tsx`, with two pending `/me` reads:
    - An older answer A after a resume keeps the content hidden. The new answer B shows only the fresh screen of B.
    - An older answer after a resume, then the new answer A, gives the draft back without a mount.
    - An older answer A after a restore shows nothing of A. The new answer B wins.
    - An older restore read that fails after a resume changes nothing.
    - An older answer B after a resume starts no switch and clears nothing.
    - A resume during a switch that waits on the clearing stops that switch.
    - Round 7 (Codex review), the session epoch:
      - A 401 of a move by user A that answers after the switch to user B keeps B signed in.
      - A failed sign-out of user A that answers after the switch to user B shows no error to B.
      - A 401 of user B after the switch from user A ends the session of B.
21. Each forbidden source form (`dangerouslySetInnerHTML`, `innerHTML`, `insertAdjacentHTML`, a `style` attribute, a `<style>` element, a second stylesheet) is detected (`tests/test_web_config.py`).

## Acceptance tests (06 and 03-access-control)
The packet 012 tests cover the server side of each test. This packet adds the browser part.
- AT-01 (C), screen part: a Contributor creates a project and finds it in the list. A viewer gets no Create project (`ProjectForm.test.tsx`, `ProjectList.test.tsx`).
- AT-03 (C), screen part: the list shows the manual status and the four counts (`ProjectList.test.tsx`).
- AT-06 (C), screen part: the board shows the four columns, and a card moves into Blocked (`Board.test.tsx`).
- AT-09 (P), project board part: after a move, a reload shows the saved state. `App.test.tsx` opens the board from its address. The packet 012 test `test_demo_slice.py::test_reload_shows_saved_state` checks the saved state.
- AT-13 (C), screen part: a new task appears in To Do (`TaskForm.test.tsx`).
- AT-28 (C), move part: a stale move shows the reload message and the current board (`Board.test.tsx`).
- AT-31 (C / P), part: the project, task and status journey works by keyboard and by simple click. Every action is a button or a link. The WCAG 2.2 evaluation and the screen sizes wait.
- AT-38 (C), screen part: a viewer gets no create and no move control. A direct board address shows the server's 403 (`Board.test.tsx`).
- AT-41 (C), screen part: a viewer sees the four task counts and no board link (`ProjectList.test.tsx`).
- AT-98 (C), part: the `P-` and `T-` display IDs show on the list and on the cards.

These wait for later increments:
- AT-62 to AT-65 and the DEC-17 sentence of section 2.4 (live updates): Increment 2, behind GATE-I2.
- AT-92 and AT-95 to AT-97, AT-139 (reorder, Sort by, non-drag reorder actions): Increment 2.
- AT-31, the full WCAG 2.2 A and AA evaluation on every supported screen size: before the pilot.

## Not covered by automated tests
- A sign-in and the slice in a real browser on the development stack. It needs Dex with a mkcert certificate and David's development database. Card `t_a10d0dbf` adds the Playwright smoke test.
- The CSP with the screens in a real browser (CSP-01 "verify every interactive screen"). The build has no inline script and no inline style. The source checks and `check:no-eval` hold this until the Playwright test exists.
- Visual layout: the four columns side by side on a wide screen. jsdom does not apply CSS.
