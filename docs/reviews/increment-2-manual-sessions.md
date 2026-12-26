# Increment 2 manual sessions (AT-31, AT-136)

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-manual-sessions.md` |
| **Packet** | 060 (`docs/specs/060-i2-acceptance-run.md`) |
| **Acceptance commit** | `9f15750` |
| **Cases** | AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29 |
| **Status** | Run by David Tidey on 2026-12-18, on `8eb6ac7`. M1, M2, M3, M5 and M8 pass. M6 and M9 are deferred (DEC-50.8). David Tidey ran M4, the M4 repeat of M7, and M8 again on 2026-12-26, on `a0fbc40`. M4, M7 and M8 pass (DEC-57.1). Refer to "Results" (revised 2026-12-26, DEC-57.1) Superseded by DEC-57.1: "M4 is not run. M7 is not complete." |
| **Rerun** | Packet 128, 2026-12-26: the M4 and M7 steps checked against `web/src/` on `9a86c0d`. Refer to "Screen reader rerun of M4 and of the M4 repeat of M7" |

This script holds the manual cases of `docs/acceptance/increment-2-catalogue.md`. The session IDs M1 to M9 are the same as in `docs/reviews/live-acceptance-measurement.md`, section 8. DEC-47.7 puts the manual results in the packet 033 record.

Use this script as a worksheet. Enter the completed verdicts and evidence in `docs/reviews/live-acceptance-measurement.md`, section 8. The run record `docs/reviews/increment-2-catalogue-run.md` shows these cases as "Manual pending".

Run the sessions in the order M1 to M9. Each session starts from the state that the session before it leaves.

## Set-up

1. Start the demo stack on the acceptance commit. Refer to README.md, "Local stack" and "Sign in as each synthetic role". Open `https://pm.localhost:8443`.
2. Use three browsers, or three browser profiles, each 1280 CSS pixels wide:
   - Browser A: sign in as `owner`.
   - Browser B: sign in as `contributor`.
   - Browser C: sign in as `admin`. Only M5 uses it.
3. In browsers A and B, open the board of the demo project "Website relaunch". Both boards show "Live".
4. In browser A, select "Create task". Type the title "Manual check card", choose the team Platform and select "Create". The board shows "Task T-<n> created.".
5. The set-up state of the board is now:
   - To Do: "Agree the page list", "Write the style guide" and "Manual check card", in this order
   - In Progress: "Build the page templates"
   - Blocked: "Migrate the news archive".
6. Fill in the session fields before each session.
7. Write "Pass" or "Fail" for each step. A Fail gets a short note of the fault. Evidence is, for example, a screenshot name, a screen-reader log or a short note.

Reset R returns the board to the set-up state:
1. With "Move to", return each named card of step 5 to its set-up column.
2. With "Top" and "Bottom", make To Do start with "Agree the page list", "Write the style guide" and "Manual check card", in this order. A card that a session created stays below them.
3. If a session changed the title of "Build the page templates", change it back.

| Session field | Value |
|---|---|
| Date (YYYY-MM-DD) | 2026-12-18 |
| Browser and version, browsers A, B and C | Microsoft Edge and Google Chrome. The versions are not recorded |
| Device and operating system | Windows 11. The device is not recorded |
| Screen reader and version (M4, M7) | None. The session of 2026-12-26 used Windows Narrator, version not recorded (DEC-57.1). Refer to "Results" |

## M1. AT-31.1: keyboard only (C, DEC-11, SC-08)

Start: the set-up state, browser B 1280 CSS pixels wide. In browser B, do not use the pointer. Use Tab, Shift+Tab, Enter, Space and the arrow keys only. M1 works in a new project, so the board of "Website relaunch" stays in the set-up state.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Go to "Projects". Select "Create project", type the name "Keyboard check", select "Create" | "Project P-<n> created: Keyboard check" shows. The project is in the list. The focus is always visible | | |
| 2 | Open the board of "Keyboard check". Select "Create task", type a title, choose the team Platform, select "Create" | "Task T-<n> created." shows. The card is in To Do | | |
| 3 | On the new card, select "In Progress" under "Move to" | The card moves to In Progress. "T-<n> moved to In Progress." shows. The focus stays visible | | |
| 4 | Open the task page from the title link. Select "Edit", change the title, select "Save" | "Saved." shows, and the page shows the new title | | |

## M2. AT-31.2: simple pointer (C, DEC-11, SC-08, KX-10)

Start: the set-up state. In browser B, use single clicks only. Do not drag.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Do steps 1 to 3 of M1 with clicks, in a new project "Pointer check" | Each step completes without a drag | | |
| 2 | Open the board of "Website relaunch". On "Manual check card", select "Up" | "Manual check card" is second in To Do | | |
| 3 | On "Manual check card", select "Down" | "Manual check card" is third in To Do | | |
| 4 | On "Manual check card", select "Top" | "Manual check card" is first in To Do | | |
| 5 | On "Manual check card", select "Bottom" | "Manual check card" is third in To Do. The board is in the set-up state again | | |

## M3. AT-31.4: narrow phone view with the KX-09 column selector (C, KX-09, DEC-47.8)

Start: the set-up state. Make browser B 375 CSS pixels wide, or use the device mode of the browser. Use the keyboard only.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Open the board of "Website relaunch" | One column shows. The "Column" selector shows "To Do (3)", "In Progress (1)", "Blocked (1)" and the Done count | | |
| 2 | Choose each column with the "Column" selector | The chosen column shows. Its cards match its count | | |
| 3 | Choose To Do. Select "Create task", type the title "Narrow check card", choose the team Platform, select "Create" | "Task T-<n> created." shows. "To Do (4)" shows in the selector | | |
| 4 | Filter on the team Data, then clear the filters | The counts follow the filters. After the clear, "To Do (4)" shows | | |
| 5 | Open "Agree the page list" from its title link | The task page opens | | |
| 6 | Select "Back to board" | The board of "Website relaunch" shows To Do again | | |
| 7 | On "Narrow check card", select "In Progress" under "Move to" | The card moves. The selector shows "To Do (3)" and "In Progress (2)" | | |
| 8 | Choose In Progress. On "Narrow check card", select "To Do" under "Move to". Choose To Do | "Narrow check card" is at the bottom of To Do | | |
| 9 | On "Narrow check card", use "Up", then "Down", "Top" and "Bottom" | Each reorder works by keyboard. "Narrow check card" ends at the bottom of To Do | | |
| 10 | Make browser B 1280 CSS pixels wide again | The board shows four columns. To Do holds the three set-up cards and "Narrow check card", in this order | | |

## Screen reader rerun of M4 and of the M4 repeat of M7 (packet 128)

AT-31.7 (M4) and AT-136.9 (the M4 repeat of M7) stay Manual pending on `9a86c0d`. David runs them on the demo with a screen reader. Packet 128 checked each control that M4 names against `web/src/` on `9a86c0d`. Each control exists. No step changes.

Set-up for the rerun:
1. Open `https://pm-demo.tidey.com` and pass Cloudflare Access with your own account. Select "Sign in", and sign in with the Dex login form.
2. The demo must run `9a86c0d` or a later commit of main. Write the commit in the session fields.
3. Browser A: sign in as `owner`. Browser B: sign in as `contributor`, with the screen reader on, for example NVDA on Windows 11. Write the name and version of the screen reader.
4. If M1 to M3 do not run first, make the start state of M4 by hand on the board of "Website relaunch":
   - To Do: "Agree the page list", "Write the style guide", "Manual check card" and "Narrow check card", in this order
   - In Progress: "Build the page templates"
   - Blocked: "Migrate the news archive".
5. Use "Create task" (team Platform) for a missing card, and "Move to", "Top" and "Bottom" for the order. Other cards that earlier sessions left on the demo can stay in other columns. Write them in the notes.

The board controls of M4, as `web/src/BoardCard.tsx` and `web/src/ReorderControls.tsx` name them:

| Control | Visible text (pointer) | Accessible name (screen reader) |
|---|---|---|
| Move to | "To Do", "In Progress", "Blocked" or "Done" after "Move to:" | The button text, in the group "Move T-<n> to" |
| Reorder | "Up", "Down", "Top" and "Bottom" after "Order:" | "Move T-<n> up", "Move T-<n> down", "Move T-<n> to top" and "Move T-<n> to bottom" |
| Live state | "Live" or "Reconnecting." | Plain text, not a live region |

On a wide screen with a pointer, the card tools show on hover and on focus within the card. They stay in the Tab order.

Packet 105 (PR #170) changed the board after the sessions of 2026-12-18. Note what the screen reader says for each change:
- While a Move to, a drop or a reorder waits, the card shows the chip "Saving." and has `aria-busy="true"`. The status region gets no pending text.
- During that wait, the Move to and reorder buttons are inactive with `aria-disabled="true"`. The focused button keeps the focus. A screen reader can say "unavailable" or "dimmed".
- After a keyboard reorder, the focus stays on the same reorder button. In step 4, that is "Down" of "Manual check card".
- Each change of another user gives a new "Changed by <name>." node in the editor. Step 6 expects a new announcement.

Write the results in the result fields of M4 and M7. If no screen reader is available, write "Not run" and the reason.

Answer (2026-12-26, DEC-57.1): David Tidey ran the session on 2026-12-26, on `a0fbc40`. M4, the M4 repeat of M7 and M8 pass. "Results" gives the session data.

## M4. AT-31.7: screen reader with live announcements (P, UX-01, R-051)

Start: the state that M3 leaves, with browser B 1280 CSS pixels wide, so that a drag between columns works. To Do reads "Agree the page list", "Write the style guide", "Manual check card" and "Narrow check card". Start a screen reader in browser B. Browser A makes the changes. Note what the screen reader says and where the focus is after each change of A.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | B starts a pointer drag of "Write the style guide" and holds it. A selects "Blocked" under "Move to" on "Agree the page list". Wait 3 seconds | The board of B does not change yet. The drag goes on. No announcement interrupts it | | |
| 2 | B drops "Write the style guide" in In Progress | The board of B shows the drop and the move of A. To Do reads "Manual check card", "Narrow check card". The focus does not jump | | |
| 3 | B moves the focus to "Down" on "Manual check card" by keyboard. A selects "To Do" under "Move to" on "Migrate the news archive" | When the board of B shows "Migrate the news archive" at the bottom of To Do, the focus is still on "Down" of "Manual check card" | | |
| 4 | B presses Enter on "Down" | To Do reads "Narrow check card", "Manual check card", "Migrate the news archive". "T-<n> moved down." is announced. The focus stays on a reorder control of "Manual check card" | | |
| 5 | B opens the task page of "Build the page templates", selects "Edit" and types in the title. A selects "Blocked" under "Move to" on the same task | The text of B stays. The focus stays in the title field. The "Changed by" notice is announced politely | | |
| 6 | A changes the title of the same task on its task page | The same outcome as step 5 | | |
| 7 | B selects "Cancel". A and B do reset R | The board is in the set-up state, with "Narrow check card" below it in To Do | | |

Result (2026-12-26, DEC-57.1): Pass.
- Run by David Tidey on 2026-12-26, on the demo `https://pm-demo.tidey.com`. The demo runs commit `a0fbc40`.
- Screen reader: Windows Narrator, the screen reader built into Windows 11. Its version is not recorded.
- Browser: Microsoft Edge. Its version is not recorded. Operating system: Windows 11.
- The session found no blocking accessibility fault.
- The result gives one verdict for the session. It gives no result for each step. So the step table stays blank.

## M5. AT-136.1: the C items of the UX-01 checklist (C, KX-07, KX-09, DEC-47.7)

Start: the state that M4 leaves. Browser B is 1280 CSS pixels wide. After each row, do reset R before the next row.

### Held requests: pending, no early confirmation, confirmation

Hold each request for 10 seconds:
1. In browser B, open the browser tools, then the network throttling list. Add a custom profile "Held 10 s" with a latency of 10,000 ms.
2. Select "Held 10 s" before the action. Watch the screen for the 10 seconds of the hold.
3. Select "No throttling" after the confirmation shows.

| Action | Steps in browser B | During the hold, expected | After the hold, expected | Result: pending state | Result: no confirmation during the hold | Result: confirmation | Evidence or notes |
|---|---|---|---|---|---|---|---|
| Task page "Save" | Open "Build the page templates", select "Edit", type the title "Held save", select "Save" | "Saving." shows. "Save" and "Cancel" are off. "Saved." does not show | "Saved." shows, and the title is "Held save". Change the title back afterwards | | | | |
| "Move to" | On "Manual check card", select "Blocked" under "Move to" | A visible pending state shows. The card stays in To Do, and its "Move to" buttons are off. No move message shows | "The move is saved." then "T-<n> moved to Blocked." show. The card is in Blocked | | | | |
| Drag to another column | Drag "Manual check card" from To Do to In Progress | A visible pending state shows. The board stays still, and other drops wait. No move message shows | "The move is saved." then "T-<n> moved to In Progress." show | | | | |
| "Top" | On "Manual check card" (third in To Do), select "Top" | A visible pending state shows. The other reorder and "Move to" buttons are off. No reorder message shows | "T-<n> moved to the top." shows. The card is first in To Do | | | | |
| "Create task" | Open the board of "Keyboard check" (M1), so that "Website relaunch" keeps its cards. Select "Create task", type the title "Held create", choose the team Platform, select "Create" | A visible pending state shows. "Create" and "Cancel" are off. No "created" message shows | "Task T-<n> created." shows | | | | |
| "Create project" | On "Projects", select "Create project", type the name "Held project", select "Create" | A visible pending state shows. The form buttons are off. No "created" message shows | "Project P-<n> created: Held project" shows | | | | |

The web tests show that the board keeps the card and turns the buttons off. No board test shows a separate pending indicator (AT-136.2, AT-136.20 and AT-136.24 are Gap). Record what the screen shows. AT-136 asks that pending feedback looks different from a saved confirmation.

### Denied writes (403)

No manual path on the demo stack reaches a 403 for these writes while the read access stays:
- On `9f15750`, a move, an edit, a drop or a reorder of a project task gets 403 only in two cases. The project is Completed, Cancelled or archived, or the task is archived.
- Refer to `api/tests/test_task_move_api.py:220`, `api/tests/test_task_edit_denials.py:103`, `api/tests/test_task_reorder_api.py:193` and `api/tests/test_task_drop_api.py:313`.
- The demo data has no task in a project in that state. Increment 2 has no screen that changes the state of a project or archives a task.
- A team board reorder by a member gets 403, but Increment 2 has no team board screen.
- A Portfolio viewer gets 404, not 403, and has no write controls.

So the denied state of task page "Save", "Move to", the drag, the reorder, "Create task" and "Create project" is not reachable on the demo stack. The cells below say so. The web tests of AT-136.14, AT-136.17, AT-136.22 and AT-136.26 show the 403 messages with a stubbed answer. `docs/reviews/increment-2-acceptance.md`, section 8, item 15, asks for a test setup that reaches these cells.

| Action | Denied (403) result | Evidence or notes |
|---|---|---|
| Task page "Save" | Not reachable on the demo stack | |
| "Move to" | Not reachable on the demo stack | |
| Drag to another column | Not reachable on the demo stack | |
| Reorder | Not reachable on the demo stack | |
| "Create task" | Not reachable on the demo stack | |
| "Create project" | Not reachable through the form on the demo stack | `docs/reviews/increment-2-acceptance.md`, section 8, item 15, option D, gives a controlled browser check of the API answer. Write its result here if David chooses it |

### Access loss

These rows check real access loss. They are not the denied state of the checklist. A Portfolio viewer gets 403 for the board read and 404 for a task write.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | In browser C, go to the administration users list. Set "Role for" the Contributor user to "Portfolio viewer" and select "Save role" | The role shows "Portfolio viewer" | | |
| 2 | Look at browser B, which shows the board of "Website relaunch" | The board of B closes at once and shows "You do not have access to this board.". No "Move to" or reorder control stays | | |
| 3 | In browser C, set the role back to "Contributor". In browser B, reload the board | The board shows again with its write controls | | |

The API tests `api/tests/test_board_api.py::test_viewer_board_denied` (403) and `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` (404) show the two answers.

### Conflicts (409)

For the board actions, B needs a stale card when it acts. Two things refresh the board of B before that, so stop both:
1. Live updates. In browser B, open the browser tools, then Network, then "Request blocking". Block the pattern `*/api/v1/live*` and reload the page. The board shows "Reconnecting". If it still shows "Live", the block failed.
2. Window focus. Each window focus reloads the board (`web/src/useBoard.ts:996`). So run browser A on a second computer, the client. Then a change in A does not take the focus from B.

Set up the client as README.md, "Browser on another computer", describes:
1. The development proxy listens on `127.0.0.1:8443` of the stack host only. On the client, run `ssh -L 8443:127.0.0.1:8443 <user>@<stack-host>` and keep the session open.
2. Copy only `.dev-certs/rootCA.pem` from the stack host to the client. Never copy `rootCA-key.pem`.
3. Add `rootCA.pem` to the trust store of the client with the command for its system in that README section. Firefox and Chrome on Linux need their own stores, as the README says.
4. On the client, open `https://pm.localhost:8443` and sign in as `owner`. This is browser A for the conflict rows.
5. After the session, remove the root from the client with the command of the README. If you imported the root in Firefox, also delete it there: Settings, Privacy & Security, Certificates, View Certificates, Authorities. Then close the SSH session.

Do each board row in this exact order:
1. Click once into the window of B. Do not leave it until the row ends.
2. In browser B, select the "Held 10 s" throttling profile.
3. On the second device, A makes its change.
4. B acts on its stale card by keyboard or pointer, inside its window.
5. During the hold, check the pending state. After the hold, check that the conflict message replaces the pending state and that the buttons are on again.
6. Select "No throttling". If B left its window before step 4, a focus refresh made the card current, and the attempt does not count. Do step 7, then start the row again at step 1.
7. Do reset R. With the live updates blocked, browser B does not see the reset. Reload the page in browser B and check that "Manual check card" is third in To Do before the next row.

Remove the block after the conflict rows.

| Action | Steps | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| Task page "Save" | B opens "Build the page templates", selects "Edit" and types a title. A saves another title of the same task. B selects "Held 10 s", then "Save". No block is needed: the editor keeps the text of B | "Saving." shows first. Then "This task changed while you edited it. The current values are shown. Your changes are kept." replaces it. The text of B stays | | |
| "Move to" | A moves "Manual check card" to Done. Then B selects "In Progress" under "Move to" on its stale card | The pending state shows first. Then "This task changed. The board is reloaded." replaces it. The board shows the card in Done | | |
| Drag to another column | A moves "Manual check card" to Done. Then B drags its stale card to Blocked | The pending state shows first. Then "This task changed. The board is reloaded." replaces it | | |
| Reorder | A moves "Manual check card" to Blocked. Then B selects "Top" on its stale card | The pending state shows first. Then "This card moved. The column is reloaded." replaces it | | |
| "Create task" and "Create project" | No conflict state exists | Write "n/a" | | |

### Board and search states

| State | Steps in browser B | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| Empty | Open the board of "Keyboard check" (M1). Read the Blocked column | "No tasks." shows in the empty column | | |
| No match | On "Website relaunch", filter on the team Data | A column with no Data card shows "No tasks match the filters.". It differs from "No tasks." | | |
| Loading failure | Stop the API container, then open a board | "The board could not be loaded. Try Refresh." shows. Start the API container again afterwards | | |
| Denied | Sign in as `viewer` in browser B. Open the address of the board of "Website relaunch". Sign in as `contributor` again afterwards | "You do not have access to this board." shows | | |
| Search failure | Stop the API container, then search. Start it again afterwards | The failure message offers "Try again" | | |

End of M5: remove the throttling profile and the request block. Do reset R.

## M6 to M9. The P items of the UX-01 checklist (P, UX-01, R-051)

Start: the state that M5 leaves. Before M6, browser A creates the project "Usability check" with the tasks "First task", "Second task" and "Third task" in To Do. The M6 participants work only in "Usability check", so "Website relaunch" keeps the start state of M7.

| ID | Case | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|---|
| M6 | AT-136.8 | Each first-time Contributor works alone in "Usability check". Each one creates a task, moves a card, reorders a card and finds a task by display ID | Each journey completes without help | Not run | No first-time Contributors were available as participants. Deferred with the four DEC-37.2 fields (DEC-50.8). 2026-12-18 |
| M7 | AT-136.9 | Repeat M1, M2 and M4 while browser A changes the same board and task. Do reset R before each one. Use the project names "Keyboard check 2" and "Pointer check 2". To Do also holds "Narrow check card" (M3), below the set-up cards. So in M2 step 5, "Bottom" puts "Manual check card" fourth. Select "Up" once to return it to third | No session finds a blocking accessibility fault | Pass | The M1 and M2 repeats pass. David Tidey, 2026-12-18, on `8eb6ac7`. Microsoft Edge and Google Chrome (versions not recorded), Windows 11, no screen reader. The M4 repeat passes. David Tidey, 2026-12-26, on `a0fbc40`, the demo `https://pm-demo.tidey.com`. Windows Narrator (version not recorded), Microsoft Edge (version not recorded), Windows 11. No blocking accessibility fault (DEC-57.1). (revised 2026-12-26, DEC-57.1) Superseded by DEC-57.1: result "Not complete", note "The M4 repeat is not run, because no screen reader was available. The case stays Manual pending." |
| M8 | AT-136.10 | Compare the project list, project form, board, task page, My tasks, search and the inbox with the shared components | The screens use the shared design-system components | Pass | David Tidey, 2026-12-18, on `8eb6ac7`. Microsoft Edge and Google Chrome (versions not recorded), Windows 11, no screen reader. Pass again: David Tidey, 2026-12-26, on `a0fbc40`, the demo `https://pm-demo.tidey.com`. Windows Narrator (version not recorded), Microsoft Edge (version not recorded), Windows 11 (DEC-57.1) |

M6 needs participants other than David. If no participant is available, write "Not run" and the reason.

| ID | Case | Number of participants | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|---|
| M9 | AT-136.29 | None. M6 is not run | The record states the number of participants of M6 | Not run | M6 has no participants. Deferred with the four DEC-37.2 fields (DEC-50.8). 2026-12-18 |

## Results (2026-12-18, DEC-50.8)

Source: David Tidey, 2026-12-18. DEC-50.8 records the results.

- Commit under test: `8eb6ac7`, the demo stack. That commit holds the acceptance commit `9f15750` and the merges of packets 058, 059 and 060.
- Browsers: Microsoft Edge and Google Chrome. The versions are not recorded.
- Operating system: Windows 11.
- Screen reader: none.
- The results give one verdict for each session. They give no result for each step. So the step tables of M1 to M5 stay blank.

| Session | Case | Result | Notes |
|---|---|---|---|
| M1 | AT-31.1 | Pass | |
| M2 | AT-31.2 | Pass | |
| M3 | AT-31.4 | Pass | |
| M4 | AT-31.7 | Pass | Run on 2026-12-26 (DEC-57.1). Refer to the session data after this table. (revised 2026-12-26, DEC-57.1) Superseded by DEC-57.1: result "Not run", note "No screen reader was available. The case stays Manual pending" |
| M5 | AT-136.1 | Pass | The denied (403) rows are "Not reachable on the demo stack". DEC-50.20 plans the work that reaches them |
| M6 | AT-136.8 | Not run | No first-time Contributors were available as participants. Deferred with the four DEC-37.2 fields (DEC-50.8) |
| M7 | AT-136.9 | Pass | The M1 and M2 repeats pass (2026-12-18). The M4 repeat passes (2026-12-26, DEC-57.1). (revised 2026-12-26, DEC-57.1) Superseded by DEC-57.1: result "Not complete", note "The M1 and M2 repeats pass. The M4 repeat is not run, so the case stays Manual pending" |
| M8 | AT-136.10 | Pass | Pass again on 2026-12-26 (DEC-57.1) |
| M9 | AT-136.29 | Not run | M6 has no participants. Deferred with the four DEC-37.2 fields (DEC-50.8) |

Session of 2026-12-26 (DEC-57.1): (added 2026-12-26, DEC-57.1)
- David Tidey ran M4, the M4 repeat of M7, and M8 again.
- Place: the demo `https://pm-demo.tidey.com`. The demo runs commit `a0fbc40`.
- Screen reader: Windows Narrator, the screen reader built into Windows 11. Its version is not recorded.
- Browser: Microsoft Edge. Its version is not recorded. Operating system: Windows 11.
- Result: M4, the M4 repeat of M7 and M8 pass. The session found no blocking accessibility fault.
- So AT-31.7 and AT-136.9 are Pass. AT-136.10 stays Pass.
- Set-up step 2 of the screen reader rerun asks for `9a86c0d` or a later commit. `a0fbc40` is an ancestor of `9a86c0d`. The packets between them (120 to 125) change tests and documents only. They change no screen or control of M4 or M7.
- The result gives one verdict for each session, not one for each step.

The automated tests of packet 063 (`e2e/tests/manual-*.spec.ts`) do not replace the screen reader of M4 and M7 or the participants of M6 and M9. A later docs packet copies these results to `docs/reviews/live-acceptance-measurement.md`, section 8 (DEC-47.7).

Packet 131 does not copy the M4, M7 and M8 results to that section 8. `tests/test_live_measurement_record.py` keeps its result fields empty. This record holds the results. (added 2026-12-26, DEC-57.1)

## Automated coverage (packet 063)

Packet 063 (`docs/specs/063-manual-sessions-e2e.md`) runs the checks of M1 to M5 and M7 in Playwright on every `make e2e-dev` and in the `E2E` workflow. The Playwright project is `manual-sessions`. Each test builds its own project, so it does not use the set-up state or reset R.

The automated tests are repeatable evidence. They do not replace this manual record, and they change no verdict.

| Session | Test file in `e2e/tests/` | What stays manual |
|---|---|---|
| M1 (AT-31.1) | `manual-m1-keyboard.spec.ts`, test "M1 (AT-31.1)" | Nothing. Six known focus losses are `test.fixme` cases in `manual-m1-focus.spec.ts` (gaps, refer to the list that follows) |
| M2 (AT-31.2) | `manual-m2-pointer.spec.ts`, test "M2 (AT-31.2)" | The choice of the team in the native select by pointer. The test chooses it with `selectOption()`, because headless Chromium draws no option list |
| M3 (AT-31.4) | `manual-m3-narrow.spec.ts` | Nothing. The focus after a keyboard reorder, after the create and after "Clear filters" are gaps, refer to the list that follows |
| M4 (AT-31.7) | `manual-m4-live.spec.ts` | The screen reader. The test checks the polite live regions, the focus and the typed text, not the speech. It checks a new announcement after step 4 and after the first change of A in step 5. The second announcement in step 6 and the focus after Down in step 4 are gaps, refer to the list that follows |
| M5 held requests (AT-136.1) | `manual-m5-held.spec.ts` | The hold takes 3 seconds, not 10 seconds. During the hold, the test reads the visible screen text and all four columns of the board. The buttons that the step names are visible and off |
| M5 denied writes (AT-136.1) | `manual-m5-denied.spec.ts` | A real denial. The test uses a stubbed 403 in the browser, as in option D of `docs/reviews/increment-2-acceptance.md`, section 8, item 15 |
| M5 access loss (AT-136.1) | `manual-m5-access.spec.ts` | Nothing. Two cards make sure that a reorder control is on before the downgrade and after the reload |
| M5 conflicts (AT-136.1) | `manual-m5-conflict.spec.ts` | Nothing. The test closes the live socket of B, and A and B are separate browser contexts, so no focus refresh runs. The current title in the editor form after a Save conflict is a gap, refer to the list that follows |
| M5 board and search states (AT-136.1) | `manual-m5-states.spec.ts` | Nothing. The failures come from an aborted request, not from a stopped container |
| M6 (AT-136.8) | None | The whole session. It needs first-time participants |
| M7 (AT-136.9) | the "M7 (AT-136.9)" tests of `manual-m1-keyboard.spec.ts` and `manual-m2-pointer.spec.ts`, and `manual-m4-live.spec.ts` | The screen reader |
| M8 (AT-136.10) | None | The whole session. It needs design judgement |
| M9 (AT-136.29) | None | The whole session. It counts the participants of M6 |

The axe-core scans of the Playwright project `axe` (`axe-scan.spec.ts`) check the screens of M8 against WCAG 2.2 A and AA. They do not replace the comparison of M8 with the shared design-system components.

The packet 063 runs found these gaps. Each one needs an application change. A `test.fixme` case holds each check until a fix packet removes the fixme. Spec 063, "Questions for David", gives the details:

| Gap | Manual step | `test.fixme` case in `e2e/tests/` |
|---|---|---|
| After a keyboard reorder (Up, Down, Top or Bottom), the focus goes to the page, at 1280 and at 375 CSS pixels | M3 step 9, M4 step 4 | `manual-m4-reorder-focus.spec.ts`, one case for each width |
| The second change of the same user gives no new announcement in the editor | M4 step 6 | `manual-m4-announce.spec.ts` |
| After a Save conflict, the editor form does not show the current title of A. The page heading shows it | M5 conflicts, task page "Save" | `manual-m5-conflict-values.spec.ts` |
| "Create project" opens the form, and the focus goes to the page | M1 step 1 | `manual-m1-focus.spec.ts` |
| After "Create" of the project form, the focus goes to the page | M1 step 1 | `manual-m1-focus.spec.ts` |
| After a "Move to" that moves the card to another column, the focus goes to the page | M1 step 3 | `manual-m1-focus.spec.ts` |
| After "Save" of the task editor, the focus goes to the page | M1 step 4 | `manual-m1-focus.spec.ts` |
| "Edit" opens the task editor, and the focus goes to the page | M1 step 4 | `manual-m1-focus.spec.ts` |
| While the create of a task runs, the focused "Create" button is off, and the focus goes to the page | M1 step 2, M3 step 3 | `manual-m1-focus.spec.ts` |
| "Clear filters" removes its own button, and the focus goes to the page | M3 step 4 | `manual-m3-focus.spec.ts` |

A native date field of the project form shows the segment highlight of the browser, not the focus outline of the page. The M1 test records it and does not fail on it.

## After the sessions

- Enter the verdicts and evidence in `docs/reviews/live-acceptance-measurement.md`, section 8.
- Report each Fail to the development team as a candidate fix packet.
- A later docs packet changes the state of a case to Pass or Fail only when its session ran. A case whose session did not run stays "Manual pending".
