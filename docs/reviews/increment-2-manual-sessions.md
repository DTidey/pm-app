# Increment 2 manual sessions (AT-31, AT-136)

| | |
|---|---|
| **Document** | `docs/reviews/increment-2-manual-sessions.md` |
| **Packet** | 060 (`docs/specs/060-i2-acceptance-run.md`) |
| **Acceptance commit** | `9f15750` |
| **Cases** | AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29 |
| **Status** | Not run. David Tidey runs the sessions and fills in the result fields |

This script holds the manual cases of `docs/acceptance/increment-2-catalogue.md`. The session IDs M1 to M9 and the result fields are the same as in `docs/reviews/live-acceptance-measurement.md`, section 8 (DEC-47.7). Write the results here or in that record. The run record `docs/reviews/increment-2-catalogue-run.md` shows these cases as "Manual pending".

## Set-up

1. Start the demo stack on the acceptance commit. Refer to README.md, "Local stack" and "Sign in as each synthetic role". Open `https://pm.localhost:8443`.
2. Use two browsers, or two browser profiles:
   - Browser A: sign in as `owner`.
   - Browser B: sign in as `contributor`.
3. In both browsers, open the board of the demo project "Website relaunch". Both boards show "Live".
4. Fill in the session fields before each session.
5. Write "Pass" or "Fail" for each step. A Fail gets a short note of the fault. Evidence is, for example, a screenshot name, a screen-reader log or a short note.

| Session field | Value |
|---|---|
| Date (YYYY-MM-DD) | |
| Browser and version, browser A | |
| Browser and version, browser B | |
| Device and operating system | |
| Screen reader and version (M4, M7) | |

## M1. AT-31.1: keyboard only (C, DEC-11, SC-08)

In browser B, do not use the pointer. Use Tab, Shift+Tab, Enter, Space and the arrow keys only.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Go to "Projects". Select "Create project", type a name, select "Create" | The project shows in the list. The focus is always visible | | |
| 2 | Open the board of the new project. Select "Create task", type a title, choose a team, select "Create" | The task shows at the bottom of To Do | | |
| 3 | On the new card, choose "In Progress" under "Move to" | The card moves to In Progress. The focus stays visible | | |
| 4 | Open the task page from the title link. Edit the title and select "Save" | The new title shows after the save | | |

## M2. AT-31.2: simple pointer (C, DEC-11, SC-08, KX-10)

In browser B, use single clicks only. Do not drag.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Do steps 1 to 3 of M1 with clicks | Each step completes without a drag | | |
| 2 | On a card in a column with three or more cards, select "Up", then "Down" | The card moves one place each time | | |
| 3 | Select "Top", then "Bottom" | The card moves to the top, then to the bottom | | |

## M3. AT-31.4: narrow phone view with the KX-09 column selector (C, KX-09, DEC-47.8)

Make browser B 375 CSS pixels wide, or use the device mode of the browser. Use the keyboard only.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Open the board of "Website relaunch" | One column shows. The "Column" selector names each column with its count | | |
| 2 | Choose each column with the "Column" selector | The chosen column shows. The counts match the cards | | |
| 3 | Use "Create task" | The form opens and saves by keyboard | | |
| 4 | Use the filters | The filters work by keyboard. The counts follow the filters | | |
| 5 | Open a task from its title link | The task page opens | | |
| 6 | Use "Move to" on a card | The card moves. The counts change | | |
| 7 | Use "Up", "Down", "Top" and "Bottom" | Each reorder works by keyboard | | |

## M4. AT-31.7: screen reader with live announcements (P, UX-01, R-051)

Start a screen reader in browser B. Browser A makes the changes. Note what the screen reader says and where the focus is after each change of A.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | B starts a pointer drag of a card and holds it. A moves another card. Wait 3 seconds | The board of B does not change. The drag goes on. No announcement interrupts it | | |
| 2 | B drops the card in another column | The board shows the drop of B and the change of A. The focus does not jump | | |
| 3 | B moves the focus to "Up" on a card. A moves another card | The focus stays on "Up" | | |
| 4 | B opens a task page, opens the editor and types in the title. A changes the status of the same task | The text of B stays. The focus stays in the title field. The "Changed by" notice is announced politely | | |
| 5 | A changes the title of the same task | The same outcome as step 4 | | |

## M5. AT-136.1: the C items of the UX-01 checklist (C, KX-07, KX-09, DEC-47.7)

Use the network throttling of the browser tools for "pending". For "denied", an administrator removes the access of `contributor` in another browser first, or use the `viewer` user. For "conflict", browser A changes the same task first. Write Pass or Fail in each cell. Write "n/a" where the item has no such state.

| Action | Pending shows before the answer | Saved shows only after the answer | Denied message replaces the pending state | Conflict keeps the unsaved text | Evidence or notes |
|---|---|---|---|---|---|
| Task page "Save" | | | | | |
| "Move to" | | | | | |
| Drag to another column | | | | | |
| "Up", "Down", "Top", "Bottom" | | | | | |
| "Create task" | | | | n/a | |
| "Create project" | | | | n/a | |

| Board and search state | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| Empty | Open a board with an empty column | The empty-column text shows | | |
| No match | Filter a column to no result | The no-match text differs from the empty-column text | | |
| Loading failure | Stop the API, then open a board | The loading-failure message shows | | |
| Denied | Open a board that the user cannot read | The denied message shows | | |
| Search failure | Search while the API is stopped | The failure offers "Try again" | | |

## M6 to M9. The P items of the UX-01 checklist (P, UX-01, R-051)

| ID | Case | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|---|
| M6 | AT-136.8 | First-time Contributors each create a task, move a card, reorder a card and find a task by display ID, alone and without help | Each journey completes without help | | |
| M7 | AT-136.9 | Repeat M1, M2 and M4 while browser A changes the same board and task | No session finds a blocking accessibility fault | | |
| M8 | AT-136.10 | Compare the project list, project form, board, task page, My tasks, search and the inbox with the shared components | The screens use the shared design-system components | | |
| M9 | AT-136.29 | Count the participants of M6 | The record states the number of participants | | |

M6 needs participants other than David. If no participant is available, write "Not run" and the reason.

## After the sessions

- Report each Fail to the development team as a candidate fix packet.
- A later docs packet copies the results into the run record and changes the state of each case from "Manual pending" to Pass or Fail.
