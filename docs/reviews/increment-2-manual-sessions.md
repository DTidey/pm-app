# Increment 2 manual sessions (AT-31, AT-136)

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-manual-sessions.md` |
| **Packet** | 060 (`docs/specs/060-i2-acceptance-run.md`) |
| **Acceptance commit** | `9f15750` |
| **Cases** | AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29 |
| **Status** | Not run. David Tidey runs the sessions |

This script holds the manual cases of `docs/acceptance/increment-2-catalogue.md`. The session IDs M1 to M9 are the same as in `docs/reviews/live-acceptance-measurement.md`, section 8. DEC-47.7 puts the manual results in the packet 033 record.

Use this script as a worksheet. Enter the completed verdicts and evidence in `docs/reviews/live-acceptance-measurement.md`, section 8. The run record `docs/reviews/increment-2-catalogue-run.md` shows these cases as "Manual pending".

## Set-up

1. Start the demo stack on the acceptance commit. Refer to README.md, "Local stack" and "Sign in as each synthetic role". Open `https://pm.localhost:8443`.
2. Use three browsers, or three browser profiles:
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

| Session field | Value |
|---|---|
| Date (YYYY-MM-DD) | |
| Browser and version, browsers A, B and C | |
| Device and operating system | |
| Screen reader and version (M4, M7) | |

## M1. AT-31.1: keyboard only (C, DEC-11, SC-08)

In browser B, do not use the pointer. Use Tab, Shift+Tab, Enter, Space and the arrow keys only. M1 works in a new project, so the board of "Website relaunch" stays in the set-up state.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Go to "Projects". Select "Create project", type the name "Keyboard check", select "Create" | The project shows in the list. The focus is always visible | | |
| 2 | Open the board of "Keyboard check". Select "Create task", type a title, choose the team Platform, select "Create" | "Task T-<n> created." shows. The card is in To Do | | |
| 3 | On the new card, choose "In Progress" under "Move to" | The card moves to In Progress. "T-<n> moved to In Progress." shows. The focus stays visible | | |
| 4 | Open the task page from the title link. Select "Edit", change the title, select "Save" | "Saved." shows, and the page shows the new title | | |

## M2. AT-31.2: simple pointer (C, DEC-11, SC-08, KX-10)

In browser B, use single clicks only. Do not drag. Start with the board of "Website relaunch" in the set-up state.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Do steps 1 to 3 of M1 with clicks, in a new project "Pointer check" | Each step completes without a drag | | |
| 2 | Open the board of "Website relaunch". On "Manual check card", select "Up" | "Manual check card" is second in To Do | | |
| 3 | On "Manual check card", select "Down" | "Manual check card" is third in To Do | | |
| 4 | On "Manual check card", select "Top" | "Manual check card" is first in To Do | | |
| 5 | On "Manual check card", select "Bottom" | "Manual check card" is third in To Do. The board is in the set-up state again | | |

## M3. AT-31.4: narrow phone view with the KX-09 column selector (C, KX-09, DEC-47.8)

Make browser B 375 CSS pixels wide, or use the device mode of the browser. Use the keyboard only. Start with the board of "Website relaunch" in the set-up state.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Open the board of "Website relaunch" | One column shows. The "Column" selector shows "To Do (3)", "In Progress (1)", "Blocked (1)" and the Done count | | |
| 2 | Choose each column with the "Column" selector | The chosen column shows. Its cards match its count | | |
| 3 | Choose To Do. Select "Create task", type the title "Narrow check card", choose the team Platform, select "Create" | "Task T-<n> created." shows. "To Do (4)" shows in the selector | | |
| 4 | Use the filters. Filter on the team Data, then clear the filters | The counts follow the filters. After the clear, "To Do (4)" shows | | |
| 5 | Open "Agree the page list" from its title link | The task page opens | | |
| 6 | Select "Back to board" | The board of "Website relaunch" shows To Do again | | |
| 7 | On "Narrow check card", choose "In Progress" under "Move to" | The card moves. The selector shows "To Do (3)" and "In Progress (2)" | | |
| 8 | Choose In Progress. On "Narrow check card", choose "To Do" under "Move to". Choose To Do | "Narrow check card" is at the bottom of To Do | | |
| 9 | On "Narrow check card", use "Up", "Down", "Top" and "Bottom", in this order | Each reorder works by keyboard. "Narrow check card" ends at the bottom of To Do | | |

## M4. AT-31.7: screen reader with live announcements (P, UX-01, R-051)

Start a screen reader in browser B. Browser A makes the changes. Note what the screen reader says and where the focus is after each change of A.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | B starts a pointer drag of "Write the style guide" and holds it. A moves "Agree the page list" to Blocked. Wait 3 seconds | The board of B does not change. The drag goes on. No announcement interrupts it | | |
| 2 | B drops "Write the style guide" in In Progress | The board of B shows the drop and the move of A. The focus does not jump | | |
| 3 | B moves the focus to "Up" on "Manual check card". A moves "Migrate the news archive" to To Do | The focus stays on "Up" | | |
| 4 | B opens the task page of "Build the page templates", selects "Edit" and types in the title. A changes the status of the same task | The text of B stays. The focus stays in the title field. The "Changed by" notice is announced politely | | |
| 5 | A changes the title of the same task | The same outcome as step 4 | | |
| 6 | B selects "Cancel". A and B return the cards of steps 1 to 3 to the set-up state with "Move to" | The board is in the set-up state again | | |

## M5. AT-136.1: the C items of the UX-01 checklist (C, KX-07, KX-09, DEC-47.7)

Controlled set-up of the states:
- Pending: in browser B, set the network throttling of the browser tools to "Slow 3G" before the action.
- Stale page for "denied" and "conflict": the live updates of B refresh the page before B acts. So block them first. In browser B, open the browser tools, then Network, then "Request blocking". Block the pattern `*/api/v1/live*` and reload the page. The board shows "Reconnecting". If it still shows "Live", the block failed, and a live refresh can update B first.
- Denied: in browser C, go to the administration users list. Set "Role for" the Contributor user to "Portfolio viewer" and select "Save role". Browser B keeps its stale page and then does the action. Afterwards, set the role back to "Contributor".
- Conflict: browser A changes the same card or task first. Browser B keeps its stale page and then does the action.
- Remove the request block and the throttling after M5. Return the board to the set-up state.

| Action | State | Steps in browser B | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|---|
| Task page "Save" | Pending | Open "Build the page templates", select "Edit", change the title, select "Save" | "Saving." shows before the answer. "Save" and "Cancel" are off | | |
| Task page "Save" | Saved | The same, without throttling | "Saved." shows only after the answer | | |
| Task page "Save" | Denied | Open the editor, then C downgrades B, then select "Save" | "This task is no longer available." replaces the pending state. The editor keeps the text | | |
| Task page "Save" | Conflict | Open the editor and type a title. A saves another title of the same task. Then select "Save" | "This task changed while you edited it." shows with the current values. The text of B stays | | |
| "Move to" | Pending | Choose "Blocked" under "Move to" on "Manual check card" | A pending state shows before the answer. The card stays and the "Move to" buttons are off | | |
| "Move to" | Saved | The same, without throttling | "The move is saved." then "T-<n> moved to Blocked." show only after the answer | | |
| "Move to" | Denied | C downgrades B. Then choose "In Progress" under "Move to" on a card | "This task is no longer available. The board is reloaded." replaces the pending state | | |
| "Move to" | Conflict | A moves "Manual check card" to Done. Then B chooses "In Progress" under "Move to" on its stale card | "This task changed. The board is reloaded." shows. The board shows the card in Done | | |
| Drag to another column | Pending | Drag "Manual check card" to In Progress | A pending state shows before the answer. The board stays still and other drops wait | | |
| Drag to another column | Saved | The same, without throttling | "The move is saved." shows only after the answer | | |
| Drag to another column | Denied | C downgrades B. Then drag a card to another column | "This task is no longer available. The board is reloaded." replaces the pending state | | |
| Drag to another column | Conflict | A moves "Manual check card" to Done. Then B drags its stale card to Blocked | "This task changed. The board is reloaded." shows | | |
| "Up", "Down", "Top", "Bottom" | Pending | Select "Top" on "Manual check card" | A pending state shows before the answer. The other reorder and "Move to" buttons are off | | |
| "Up", "Down", "Top", "Bottom" | Saved | The same, without throttling | "T-<n> moved to the top." shows only after the answer | | |
| "Up", "Down", "Top", "Bottom" | Denied | C downgrades B. Then select "Top" on a card | "This task is no longer available." shows, with the reload result | | |
| "Up", "Down", "Top", "Bottom" | Conflict | A moves "Manual check card" to Blocked. Then B selects "Top" on its stale card | "This card moved." shows, with the reload result | | |
| "Create task" | Pending | Select "Create task", type a title, choose a team, select "Create" | A pending state shows before the answer. "Create" and "Cancel" are off | | |
| "Create task" | Saved | The same, without throttling | "Task T-<n> created." shows only after the answer | | |
| "Create task" | Denied | Open the form. C downgrades B. Then select "Create" | "You cannot create a task in this project." shows. The form keeps its values | | |
| "Create project" | Pending | Select "Create project", type a name, select "Create" | A pending state shows before the answer. The form buttons are off | | |
| "Create project" | Saved | The same, without throttling | The project shows in the list only after the answer | | |
| "Create project" | Denied | Open the form. C downgrades B. Then select "Create" | "You cannot create a project." shows | | |

Board and search states:

| State | Steps in browser B | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| Empty | Open the board of "Keyboard check" (M1). Read the Blocked column | "No tasks." shows in the empty column | | |
| No match | On "Website relaunch", filter on a team that has no card in a column | "No tasks match the filters." shows. It differs from "No tasks." | | |
| Loading failure | Stop the API container, then open a board | "The board could not be loaded. Try Refresh." shows | | |
| Denied | As `viewer`, open the address of the board of "Website relaunch" | "You do not have access to this board." shows | | |
| Search failure | Stop the API container, then search | The failure message offers "Try again" | | |

The pending rows check AT-136 as written: pending feedback must look different from a saved confirmation. The web tests show that the board keeps the card and turns the buttons off. No board test shows a separate pending indicator (AT-136.2, AT-136.20 and AT-136.24 are Gap). Record what the screen shows.

## M6 to M9. The P items of the UX-01 checklist (P, UX-01, R-051)

| ID | Case | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|---|
| M6 | AT-136.8 | First-time Contributors each create a task, move a card, reorder a card and find a task by display ID, alone and without help | Each journey completes without help | | |
| M7 | AT-136.9 | Repeat M1, M2 and M4 while browser A changes the same board and task | No session finds a blocking accessibility fault | | |
| M8 | AT-136.10 | Compare the project list, project form, board, task page, My tasks, search and the inbox with the shared components | The screens use the shared design-system components | | |

M6 needs participants other than David. If no participant is available, write "Not run" and the reason.

| ID | Case | Number of participants | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|---|
| M9 | AT-136.29 | | The record states the number of participants of M6 | | |

## After the sessions

- Enter the verdicts and evidence in `docs/reviews/live-acceptance-measurement.md`, section 8.
- Report each Fail to the development team as a candidate fix packet.
- A later docs packet changes the state of a case to Pass or Fail only when its session ran. A case whose session did not run stays "Manual pending".
