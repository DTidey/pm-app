# Increment 2 atomic acceptance catalogue (TEST-01)

| | |
|---|---|
| **Document** | `docs/acceptance/increment-2-catalogue.md` |
| **Packet** | 050 (`docs/specs/050-i2-atomic-catalogue.md`) |
| **Date** | 2026-12-13 |
| **Commit on main** | `dfc61a1` (merge of PR #86, packet 048) |
| **Decision** | DEC-47.10 (C) |
| **Status** | Catalogue only. Every case is Not run here. The run on `9f15750` is in `docs/reviews/increment-2-catalogue-run.md` (packet 060) |

## 1. Purpose

This catalogue holds the atomic child cases of Increment 2. TEST-01 (C) asks for them. DEC-47.10 (C) asks a docs packet to derive them from 06-delivery-and-acceptance and 03-access-control.

- Feature acceptance (06, section 2.1, C): "An increment is accepted when every atomic child case mapped to it passes (TEST-01)."
- Increment 2 acceptance records the result of each Increment 2 child case.
- A parent test passes only when every child case passes, including the cases of later increments (TEST-01). For example, AT-06 passes only after its Increment 3 team board case passes.
- Increment 2 acceptance runs this catalogue and records the results (06, sections 2.1 and 2.3, DEC-47.10).
- This catalogue changes no requirement, marker, decision or test text. If it disagrees with 06, 03 or 07, those documents decide.

## 2. Rules of the catalogue

### 2.1 Which parents are in Increment 2

- 06 parents: each row of the 06 index (section 5.2) whose planned increment column names 2. There are 22 rows.
- 03 parents: the 06 index shows "—" for every 03 test, and 03 has no increment column. This catalogue applies the TEST-01 rule: "Each atomic child case is mapped to the first increment that delivers both its feature and its fixture data."
- The 03 tests in scope are the 22 tests of `docs/reviews/increment-2-acceptance.md`, section 6.2, and AT-22 (round 3, spec 018). Each has a source that ties a part of it to Increment 2. Section 9, table 9.2, gives the source of each test. Question Q1 in section 14 asks David to confirm this scope.

### 2.2 How a parent splits

- Each bullet or sentence of the Increment 2 part gives one or more child cases.
- Each child case has one expected outcome. A case names more than one actor only when each actor gets the same outcome.
- A part that the index or a decision places in a later increment gives no case. Section 10 lists each such part.
- A part of a later feature that no decision places in a later increment stays in Increment 2. It gets a case with the evidence "Gap. Pending decision". Section 10.1 lists it.
- A bullet with no Increment 2 input gives no case. Section 13 lists it as an open item.

### 2.3 Fields of a child case

| Field | Content |
|---|---|
| ID | `AT-nn.k`. `AT-nn` is the parent. `k` counts from 1 inside the parent. A case added in a later round takes the next free `k`, so earlier IDs stay the same |
| Basis | C or P, with the source that the parent names for that part |
| Setup | A setup code from section 3, with the state before the action |
| Action | The one action that the case does |
| Expected outcome | One outcome that a tester can check |
| Source | The requirement IDs and decisions of the case |
| Planned evidence | An existing test on main, a packet that is not on main, "Manual" or "Gap" |
| State | Not run. This catalogue records no other state |

### 2.4 Planned evidence

- A pytest test on main at `dfc61a1`: `file::test`.
- A Vitest or Playwright test on main: the file and the test title in quotes. A title with `%s`, `%i`, `%j` or `${...}` is a parametrised test. The case that it covers follows the title in brackets where needed.
- A packet that is not on main. The packets are 029, 030, 032 and 033 (spec 025, "Build plan") and 049 (DEC-47.6, test-only).
- "Manual": a recorded manual session. DEC-47.7 puts the Increment 2 manual sessions in the packet 033 record.
- "Gap": no test on main and no planned packet proves the case. Section 11 lists every gap.
- "Gap. Partial:" or "Gap. Contradicting:" names a test that proves only a part, or that asserts another result. Such a test is not evidence for the case. 06, 03 and 07 decide each expected outcome.
- A Playwright case passes with a recorded `E2E` workflow run on the acceptance commit (DEC-47.11). The acceptance record gives the run identifier.
- An existing test proves the case only on the commit that the acceptance run uses. The run reruns every cited test.

## 3. Setups

| Code | Setup |
|---|---|
| ACC | The access fixture (`api/src/pm/operator/access_fixture.py`) in the pytest `world` of `api/tests/`, with PostgreSQL 17 in testcontainers. Synthetic users, for example `owner`, `contributor`, `viewer`, `stranger` and `admin` |
| IDENTITY | The identity fixture of `api/tests/` (`clean_identity`, `FakeIssuer` and the operator environment), with PostgreSQL 17 in testcontainers |
| LIVE | ACC, with WebSocket connections to the live endpoint for the named users |
| WEB | Vitest in `web/src/`, with a stubbed API |
| E2E | Playwright (Chromium) on the throwaway e2e stack, with the demo fixture of `dev-seed` and the Dex users |
| MANUAL | A manual browser session on the local stack with the demo fixture. The packet 033 record holds the result |
| FIX-02 | The FIX-02 scale profile of packet 046, at the AT-32 workload with 30 mixed active users |

FIX-01, the small profile, is not on main. 06, sections 5.13 and 5.14, name FIX-01 data for AT-95–AT-98 and AT-130–AT-139. This catalogue uses ACC instead. Question Q2 in section 14 asks David to confirm this.

Two signed-in Contributors A and B are on the same board in the AT-62–AT-66 cases, unless a case says otherwise (06, section 5.11).

## 4. Core workflow parents (06, section 5.3)

### AT-01 Project creation and initial owner

Parent: C. Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-01.1 | C (AT-01) | ACC, a Contributor | Creates a project | The new project is in the combined project list | AC-05, PR-01 | `api/tests/test_project_create_api.py::test_contributors_create_projects`, `api/tests/test_project_create_api.py::test_created_project_in_every_list` | Not run |
| AT-01.7 | C (AT-01) | ACC, an administrator | Creates a project, then reads the combined project list | The new project is in the combined project list | AC-05, PR-01 | Gap. Partial: `api/tests/test_project_create_api.py::test_contributors_create_projects` creates as an administrator but reads no list | Not run |
| AT-01.2 | C (AT-01) | ACC, a Contributor | Creates a project | The created project names the creator as its owner | AC-05 | `api/tests/test_project_create_api.py::test_contributors_create_projects` | Not run |
| AT-01.3 | C (AT-01) | ACC, a new project with no tasks | Reads the board of the project | The project has a board with four empty columns | SC-02, KB-01 | Gap. Partial: `api/tests/test_board_api.py::test_empty_board_shape` reads a fixture project, not a new one | Not run |
| AT-01.4 | C (AT-01) | ACC, a Portfolio viewer | Sends a project create request directly | The request is denied | AC-01, AC-05 | `api/tests/test_project_create_api.py::test_viewer_cannot_create` | Not run |
| AT-01.6 | C (AT-01) | ACC, a Portfolio viewer | Sends a project create request directly | No project is created | AC-01, AC-05 | `api/tests/test_project_create_api.py::test_viewer_cannot_create` | Not run |
| AT-01.5 | C (AT-01, section 2.4) | ACC, a new project with a task | Reloads the project list and the board | The project and its task are still there | Section 2.4 (reload) | `api/tests/test_demo_slice.py::test_reload_shows_saved_state` | Not run |

### AT-05 One responsible team, equal assignees

Parent: C. Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-05.1 | C (TK-02) | ACC | Creates a task, then reads it | The task has exactly one responsible team | TK-02 | `api/tests/test_task_detail_api.py::test_detail` | Not run |
| AT-05.8 | C (TK-02) | ACC | Creates a task with no responsible team | The request is rejected | TK-02 | `api/tests/test_task_create_api.py::test_team_required` | Not run |
| AT-05.2 | C (TK-03) | ACC, a task with no assignee | Adds three assignees | The card shows the three assignees | TK-03 | `api/tests/test_task_assignees_api.py::test_cards_show_assignees`, `api/tests/test_task_assignees_api.py::test_add_assignee` | Not run |
| AT-05.3 | C (TK-03, KX-06) | ACC | Creates a task with several assignees | The task holds every selected assignee | TK-03, KX-06 (DEC-47.16) | `api/tests/test_task_create_assignees_api.py::test_create_with_several_assignees` | Not run |
| AT-05.5 | C (TK-03, KX-06) | WEB, the Create task form | Adds three people with the assignee picker and removes one | The create request names the two people that stay chosen | TK-03, KX-06, DEC-47.16 | `web/src/TaskFormAssignees.test.tsx` "the picker adds and removes people, and the body names the chosen ones" | Not run |
| AT-05.6 | C (KX-06, DEC-47.16) | WEB, the Create task form for an organisation project | Chooses a responsible team before save | The notes before save name the project owner, the chosen team and the organisation visibility | KX-06, AC-04, DEC-47.16 | `web/src/TaskFormAssignees.test.tsx` "the notes of an organisation project follow the chosen team" | Not run |
| AT-05.7 | C (KX-06, AC-04, AC-18) | WEB, the Create task form for a restricted project | Chooses a responsible team before save | The notes before save say that only users with access to the project read the task | KX-06, AC-04, AC-18, DEC-47.16 | `web/src/TaskFormAssignees.test.tsx` "the notes of a restricted project say who reads the task" | Not run |
| AT-05.4 | C (TK-03) | ACC, a task of team Data with two Contributor assignees who are not members of Data | Each assignee in turn sends an assignee change at the current revision | The change of each assignee succeeds | TK-03, AC-08, DEC-47.6 | Packet 049 (DEC-47.6), AC1: test_assignees_have_equal_authority in api/tests/test_task_assignees_api.py, not on main | Not run |

### AT-06 Four workflow columns

Parent: C. Index: 2 (team board in 3, DEC-47.4). Increment 2 part: the project board.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-06.1 | C (SC-04, KB-01) | ACC | Reads a project board | The columns are To Do, In Progress, Blocked and Done, in this order | SC-04, KB-01 | `api/tests/test_board_api.py::test_empty_board_shape` | Not run |
| AT-06.2 | C (SC-04, KB-01) | WEB | Opens a project board | The screen shows the four labelled columns in the fixed order | SC-04, KB-01 | `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" | Not run |
| AT-06.3 | C (KB-03) | ACC, a task in In Progress | Moves the card into Blocked | The task is in the Blocked column | KB-03 | `api/tests/test_task_move_api.py::test_any_state_to_any_other` | Not run |

### AT-07 Cross-team editing, viewers cannot write

Parent: C. Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-07.1 | C (AC-08) | ACC, a visible task of team Data with no assignee | A Contributor of team Platform moves its card | The move succeeds | AC-08 | `api/tests/test_task_move_api.py::test_who_moves` | Not run |
| AT-07.2 | C (AC-08) | ACC, a visible task of team Data with no assignee | A Contributor of Platform and not of Data, who stays unassigned, edits the title | The edit succeeds | AC-08, DEC-47.6 | Packet 049 (DEC-47.6), AC2: test_member_of_another_team_writes in api/tests/test_task_edit_denials.py, not on main | Not run |
| AT-07.3 | C (AC-08) | ACC, the same task | A Contributor of no team edits the title | The edit succeeds | AC-08 | `api/tests/test_task_edit_denials.py::test_who_can_write` | Not run |
| AT-07.8 | C (AC-08) | ACC, a visible task with another person assigned | A Contributor who is not an assignee edits the title | The edit succeeds | AC-08 | Gap | Not run |
| AT-07.4 | C (AC-02) | ACC, a Portfolio viewer | Sends an edit, an assign and an unassign request directly | Each request gets 404 | AC-02, AC-08 | `api/tests/test_task_edit_denials.py::test_not_readable` | Not run |
| AT-07.6 | C (AC-02) | ACC, a Portfolio viewer | Sends an edit, an assign and an unassign request directly | The task does not change | AC-02, AC-08 | Gap. Partial: `api/tests/test_task_edit_denials.py::test_not_readable` runs the unassign on a task with no assignee | Not run |
| AT-07.5 | C (AC-02) | ACC, a Portfolio viewer | Sends a column move request directly | The request gets 404 | AC-02, AC-08 | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` | Not run |
| AT-07.7 | C (AC-02) | ACC, a Portfolio viewer | Sends a column move request directly | The card does not move | AC-02, AC-08 | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` | Not run |
| AT-07.9 | C (AC-02) | ACC, a Portfolio viewer | Sends a reorder request directly | The request gets 404 | AC-02, AC-08 | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` | Not run |

### AT-13 New task defaults and transitions

Parent: C (DEC-04). Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-13.1 | C (DEC-04) | ACC | Creates a task | The task is in To Do | DEC-04 | `api/tests/test_task_create_api.py::test_create_project_task` | Not run |
| AT-13.2 | C (DEC-04) | ACC | Creates a task with no assignee | The task saves with no assignee | DEC-04, TK-03 | `api/tests/test_task_create_assignees_api.py::test_create_without_assignees_unchanged` | Not run |
| AT-13.3 | C (DEC-04) | ACC, a task in Done of an active team | Moves it to To Do | The task reopens in To Do | DEC-04, LIF-01 | `api/tests/test_task_move_api.py::test_any_state_to_any_other` | Not run |
| AT-13.4 | C (DEC-04) | ACC, a task in Blocked | Moves it to each other column in turn | Each move succeeds | DEC-04 | `api/tests/test_task_move_api.py::test_any_state_to_any_other` | Not run |

## 5. Lifecycle and additional checks (06, sections 5.5 and 5.6)

### AT-28 Stale write rejection

Parent: C (D-05, CON-01, DEC-05). Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-28.1 | C (D-05, CON-01) | ACC, editors A and B read revision n. A saves | B saves a detail edit with revision n | The write gets a conflict answer with a reload message | D-05, CON-01 | Gap. Partial: `api/tests/test_task_edit_api.py::test_stale_revision` asserts the conflict type, not the reload message | Not run |
| AT-28.2 | C (D-05, CON-01) | ACC, A and B save at the same time with revision n | Both writes run | Exactly one write commits | D-05, CON-01 | `api/tests/test_task_edit_concurrency.py::test_concurrent_edits` | Not run |
| AT-28.7 | C (D-05, CON-01) | ACC, A and B save at the same time with revision n | Both writes run | The committed edit is not overwritten by the other write | D-05, CON-01 | Gap. Partial: `api/tests/test_task_edit_concurrency.py::test_concurrent_edits` reads the answer of the loser, not the stored title | Not run |
| AT-28.3 | C (D-05, CON-01) | ACC, the stale write of AT-28.1 with two changed fields | Reads the task | No field of the stale write is committed | D-05, CON-01 | Gap. Partial: `api/tests/test_task_edit_api.py::test_stale_revision` uses a stale write of one field | Not run |
| AT-28.4 | C (CON-01) | ACC, a move with an old workflow revision | Sends the move | The move gets a conflict answer | CON-01 | `api/tests/test_task_move_api.py::test_stale_workflow_revision` | Not run |
| AT-28.11 | C (CON-01) | ACC, A and B move one task with the same workflow revision at the same time | Both moves run | Exactly one move commits | CON-01, D-05 | `api/tests/test_task_move_api.py::test_adversarial_concurrent_moves` | Not run |
| AT-28.8 | C (CON-01) | ACC, a move with an old workflow revision | Sends the move | The card does not move | CON-01 | `api/tests/test_task_move_api.py::test_stale_workflow_revision` | Not run |
| AT-28.5 | C (CON-01) | WEB, task detail with unsaved text | The save gets a conflict answer | The conflict message shows | CON-01, D-05 | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" | Not run |
| AT-28.9 | C (CON-01) | WEB, task detail with unsaved text | The save gets a conflict answer | The unsaved text stays in the editor | CON-01, D-05 | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" | Not run |
| AT-28.6 | C (CON-01) | WEB, a board move | The move gets a conflict answer | The board shows the conflict message | CON-01 | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" | Not run |
| AT-28.10 | C (CON-01) | WEB, a board move | The move gets a conflict answer | The board reloads from the server | CON-01 | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" | Not run |

### AT-31 Responsive and accessible journeys

Parent: C / P. Index: 2 (final in 7). Increment 2 part (DEC-47.7): the project, task and status journeys with keyboard and simple-pointer alternatives. Also the KX-09 narrow view, the C live-announcement rule and the P manual sessions with live updates.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-31.1 | C (DEC-11, SC-08) | MANUAL, keyboard only | Creates a project, creates a task and changes its status | The journey completes without a pointer | DEC-11, SC-08, DEC-47.7 | Manual, packet 033 record (DEC-47.7) | Not run |
| AT-31.2 | C (DEC-11, SC-08) | MANUAL, a simple pointer with single clicks and no drag | Does the same journey | The journey completes without a drag | DEC-11, SC-08, KX-10 | Manual, packet 033 record (DEC-47.7) | Not run |
| AT-31.3 | C (KX-09, DEC-47.8) | WEB, a narrow viewport | Opens a project board | A labelled column selector with counts shows | KX-09, DEC-47.8 | `web/src/BoardNarrow.test.tsx` "a narrow viewport shows the column selector with counts and only the chosen column" | Not run |
| AT-31.8 | C (KX-09, DEC-47.8) | WEB, a narrow viewport | Opens a project board | Only the chosen column shows | KX-09, DEC-47.8 | `web/src/BoardNarrow.test.tsx` "a narrow viewport shows the column selector with counts and only the chosen column" | Not run |
| AT-31.4 | C (KX-09) | WEB, a narrow viewport | Uses Create, the filters, the task link, Move to and reorder by keyboard | Each control works | KX-09, DEC-47.7 | Manual, packet 033 record (native key activation, test plan 047). Partial: `web/src/BoardNarrow.test.tsx` "the narrow view keeps Create, filters, the task link, Move to and reorder by keyboard" checks focus and attributes, with a click for the activation | Not run |
| AT-31.5 | C (DEC-11, DEC-17, 04 section 6.1) | LIVE and WEB, B has focus on a board control | A moves a card on the board of B | The announcement does not move the focus of B | DEC-17, UX-01 | Packet 029 | Not run |
| AT-31.9 | C (DEC-11, DEC-17, 04 section 6.1) | LIVE and WEB, B drags a card | A changes the same board | The drag of B is not interrupted | DEC-17, UX-01 | Packet 029 | Not run |
| AT-31.6 | C (DEC-11, DEC-17, 04 section 6.1) | LIVE and WEB, B types in the task editor | A changes the same task | The input of B is not interrupted | DEC-17, RT-03 | Packet 030 | Not run |
| AT-31.7 | P (UX-01, R-051) | MANUAL, keyboard, pointer and screen reader, with live updates from another user | Examines the announcements during a drag and during an edit | No session finds an announcement that moves the focus or interrupts the input | UX-01, R-051, DEC-47.7 | Manual, packet 033 record | Not run |

### AT-37 Field boundaries and pagination

Parent: C / P. Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-37.1 | P (01, section 12.1) | ACC | Creates a task with the longest title, in non-ASCII Unicode | The title reads back unchanged | 01 section 12.1 | `api/tests/test_task_create_api.py::test_longest_title` | Not run |
| AT-37.2 | P (01, section 12.1) | ACC | Sends a task edit with a value over its limit | The request is rejected | 01 section 12.1 | `api/tests/test_task_edit_api.py::test_invalid_body` | Not run |
| AT-37.8 | P (01, section 12.1) | ACC | Sends a task edit with a value over its limit | The stored value does not change, so no truncated text is stored | 01 section 12.1 | `api/tests/test_task_edit_api.py::test_invalid_body` | Not run |
| AT-37.3 | P (01, section 12.1) | ACC | Sends a project create with a value over its limit | The request is rejected | 01 section 12.1 | `api/tests/test_project_create_api.py::test_validation` | Not run |
| AT-37.10 | P (01, section 12.1) | ACC | Sends a task create with a title or a description over its limit | The request is rejected | 01 section 12.1 | `api/tests/test_task_create_api.py::test_validation` | Not run |
| AT-37.9 | P (01, section 12.1) | ACC | Sends a project create with a value over its limit | No project is created | 01 section 12.1 | `api/tests/test_project_create_api.py::test_validation` | Not run |
| AT-37.4 | P (01, section 12.1) | ACC | Sends each client text field with a NUL character | Each request is rejected | 01 section 12.1 | Gap. Partial: `api/tests/test_storable_text.py::test_project_text_with_nul` and `api/tests/test_storable_text.py::test_task_text_with_nul` cover the create routes, not a task edit | Not run |
| AT-37.5 | C (KX-01, DEC-03) | ACC, a column with more cards than one page | Reads every page | Each card appears exactly once | KX-01 | `api/tests/test_board_paging_api.py::test_each_card_once` | Not run |
| AT-37.6 | C (KX-01, DEC-03) | ACC, a list with more rows than one page | Reads the first page | The complete count is the total before paging | KX-01 | `api/tests/test_projects_api.py::test_adversarial_total_before_pagination` | Not run |
| AT-37.7 | C (POL-01, DEC-07) | ACC, a column page request by a user without access | Sends the request | Hidden cards stay hidden | POL-01 | `api/tests/test_board_paging_api.py::test_column_page_access` | Not run |
| AT-37.11 | C (POL-01, DEC-07) | ACC, a Portfolio viewer and restricted projects after the cursor position | Reads the next page of the project list | No page holds a hidden project | POL-01, KX-01 | `api/tests/test_projects_api.py::test_adversarial_forged_cursor_stays_filtered` | Not run |

## 6. Real-time parents (06, section 5.11)

### AT-62 Live board propagation and drag

Parent: C. Index: 2 (team board in 3, project page and archive in 4). Increment 2 part: the project board and the open task detail (DEC-45.14).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-62.1 | C (RT-01, RT-02) | LIVE and WEB, A and B on one project board | A moves a card | B sees the card in its new column without a manual refresh | RT-01, RT-02 | Packet 029. Time: AT-130 (packet 033) | Not run |
| AT-62.2 | C (RT-01, RT-02) | The same | A creates a task | The new card shows on the board of B without a manual refresh | RT-01, RT-02 | Packet 029 | Not run |
| AT-62.3 | C (RT-01, RT-02) | The same | A edits the title of a card | The card of B shows the new title without a manual refresh | RT-01, RT-02 | Packet 029 | Not run |
| AT-62.4 | C (RT-01, RT-02) | The same | A changes the assignees of a card | The card of B shows the new assignees without a manual refresh | RT-01, RT-02 | Packet 029 | Not run |
| AT-62.18 | C (RT-01, RT-02) | LIVE and WEB, A and B on one project board | A changes the responsible team of a card | The card of B shows the new team without a manual refresh | RT-01, RT-02 | Packet 029 | Not run |
| AT-62.5 | C (RT-01) | LIVE and WEB, B has the task detail open | A changes the task | The task detail of B shows the new value without a manual refresh | RT-01, DEC-45.14 | Packet 030 | Not run |
| AT-62.19 | C (RT-01) | LIVE and WEB, B has the task detail open | A moves the task to another column | The task detail of B shows the new status without a manual refresh | RT-01, DEC-45.14 | Packet 030 | Not run |
| AT-62.20 | C (RT-01) | LIVE and WEB, B has the task detail open | A changes the assignees of the task | The task detail of B shows the new assignees without a manual refresh | RT-01, DEC-45.14 | Packet 030 | Not run |
| AT-62.6 | C (DEC-29, AC-27) | LIVE, B on the board | A moves a card | The frame that B receives holds only identifiers and a change type | AC-27 rule 6, DEC-29 | `api/tests/test_live_frames.py::test_create_and_move_frames` | Not run |
| AT-62.7 | C (DEC-29) | LIVE and WEB, B on the board | A moves a card | The client of B refetches the card through the normal API | DEC-29, RT-02 | Packet 029 | Not run |
| AT-62.8 | C (RT-02) | LIVE and WEB, B on the board | A moves a card | The column counts of B change in place | RT-02 | Packet 029 | Not run |
| AT-62.9 | C (RT-02) | LIVE and WEB, B drags a card | A moves that card | The dragged card of B does not move until B drops it | RT-02 | Packet 029 | Not run |
| AT-62.14 | C (RT-02) | LIVE and WEB, B drags a card | A moves other cards of the board | The dragged card of B does not move until B drops it | RT-02 | Packet 029 | Not run |
| AT-62.10 | C (CON-01) | LIVE and WEB, after AT-62.9, the workflow revision of the card changed | B drops the card in another column | The move of B gets the CON-01 conflict answer | RT-02, CON-01 | Packet 029. Partial (server, no live drag): `api/tests/test_task_drop_api.py::test_stale_revision_with_drop` | Not run |
| AT-62.17 | C (CON-01) | LIVE and WEB, after AT-62.9, the workflow revision of the card changed | B drops the card in another column | The move of B does not save | RT-02, CON-01 | Packet 029 | Not run |
| AT-62.15 | C (CON-01) | LIVE and WEB, after AT-62.14, the workflow revision of the dragged card did not change | B drops the card in another column | The move of B saves | RT-02, CON-01 | Packet 029 | Not run |
| AT-62.11 | C (RT-02) | LIVE and WEB, B has an active board filter | A changes a task so that it no longer matches | The task leaves the board of B | RT-02, KX-05 | Packet 029 | Not run |
| AT-62.16 | C (RT-02) | LIVE and WEB, B has an active board filter | A changes a task so that it no longer matches | B sees a short notice that the task left the board | RT-02, KX-05 | Packet 029 | Not run |
| AT-62.12 | C (RT-02) | LIVE and WEB, B is connected | Reads the connection indicator | The indicator shows Live | RT-02, KX-01 | Packet 029 | Not run |
| AT-62.13 | C (RT-02) | LIVE and WEB, the connection of B drops | Reads the connection indicator | The indicator shows Reconnecting with the time of the last update received | RT-02 | Packet 029 | Not run |

### AT-63 Open editor change notice

Parent: C. Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-63.1 | C (RT-03) | LIVE and WEB, B has the task in an editor with unsaved text | A changes the same task | B sees "Changed by A" | RT-03 | Packet 030 | Not run |
| AT-63.2 | C (RT-03) | The same | A changes the same task | B sees the new values | RT-03 | Packet 030 | Not run |
| AT-63.3 | C (RT-03) | The same | A changes the same task | The unsaved text of B stays | RT-03 | Packet 030 | Not run |
| AT-63.4 | C (RT-03 exceptions, AC-29, DEC-37.3) | The same | B loses read access to the task | The client purge of AC-29 removes the task data from the editor | RT-03, AC-29 | Packet 030 | Not run |
| AT-63.7 | C (RT-03 exceptions, AC-29, DEC-37.3) | LIVE and WEB, B has unsaved text in the editor | B loses read access to the task | The editor closes with a notice that discloses nothing of the task | RT-03, AC-29 | Packet 030 | Not run |
| AT-63.5 | C (CON-01) | LIVE and WEB, after AT-63.1 | B saves with the old revision | The save gets the CON-01 conflict answer | RT-03, CON-01 | Packet 030 | Not run |
| AT-63.6 | C (CON-01) | After AT-63.5 | B reads the editor | The unsaved text of B is still available | RT-03, CON-01 | Packet 030. Partial: `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" has no live change before the stale save | Not run |

### AT-64 Live notifications and polling fallback

Parent: C. Index: 2 (comment notifications in 3). Increment 2 part: the assignment notification.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-64.1 | C (RT-04, NT-01) | LIVE and WEB, B is signed in | A assigns B to a task | The notification list of B updates without a manual refresh | RT-04, NT-01 | Packet 032 | Not run |
| AT-64.2 | C (RT-04, NT-01) | The same | A assigns B to a task | The unread count of B updates without a manual refresh | RT-04, NT-01 | Packet 032 | Not run |
| AT-64.3 | C (RT-04) | WEB, the live connection of B is blocked | Waits | The client polls for notifications at most every 60 seconds | RT-04 | Packet 032 | Not run |
| AT-64.4 | C (RT-04) | The same | A assigns B to a task | The notification shows for B within one polling interval | RT-04 | Packet 032 | Not run |
| AT-64.5 | C (RT-04) | The same | The live connection returns | Live delivery resumes | RT-04 | Packet 032 | Not run |
| AT-64.6 | C (RT-04, DEC-29) | The same | The live connection returns | The client refetches the notification list | RT-04, DEC-29 | Packet 032 | Not run |
| AT-64.9 | C (RT-04, DEC-29) | The same | The live connection returns | The client refetches the unread count | RT-04, DEC-29 | Packet 032 | Not run |
| AT-64.7 | C (RT-04) | After AT-64.6 | Reads the notification list | No notification shows twice | RT-04 | Packet 032 | Not run |
| AT-64.11 | C (DEC-45 condition 1) | ACC, B loaded the inbox. A notification of B commits late, below the bottom of the loaded range | B refreshes the inbox from the top | The refresh holds the late notification | NT-01, DEC-45 condition 1 | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_bottom_cutoff` | Not run |
| AT-64.12 | C (DEC-45 condition 1) | ACC, B loaded the inbox. A notification of B commits late, below the newest loaded row | B refreshes the inbox from the top | The refresh holds the late notification | NT-01, DEC-45 condition 1 | `api/tests/test_inbox_late_commit.py::test_late_commit_below_the_top_cutoff` | Not run |
| AT-64.13 | C (DEC-45 condition 1, RT-04) | LIVE and WEB, B has the inbox open. A notification of B commits late, below the loaded cutoff | The live event or the poll makes the client refresh | The open inbox shows the late notification | RT-04, NT-01, DEC-45 condition 1 | Packet 032 | Not run |
| AT-64.8 | C (DEC-45 condition 2, DEC-47.15) | LIVE, B has a connected inbox | The 90-day purge deletes a notification of B | B receives the invalidation of the purged row | NT-03, DEC-45 condition 2, DEC-47.15 | `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` (server). Packet 032 (client) | Not run |
| AT-64.10 | C (DEC-45 condition 2, DEC-47.15) | LIVE, B has a connected inbox | The 90-day purge deletes a notification of B | A purged row of a task that B cannot read sends no frame to B | NT-03, DEC-45 condition 2, DEC-47.15 | `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` (server). Packet 032 (client) | Not run |

### AT-65 Reconnect refetch

Parent: C. Index: 2. Increment 2 part: the project board and the task detail.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-65.1 | C (RT-07, DEC-29) | LIVE and WEB, the board of B loses its connection. A makes changes | The connection returns | After the refetch, the board matches the saved state | RT-07 | Packet 029 | Not run |
| AT-65.2 | C (RT-07, DEC-29) | LIVE and WEB, B has a task detail open. The connection drops. A changes the task | The connection returns | After the refetch, the task detail matches the saved state | RT-07 | Packet 030 | Not run |
| AT-65.3 | C (RT-07) | As AT-65.1, with a long outage | The connection returns | The board matches the saved state | RT-07 | Packet 029 | Not run |
| AT-65.4 | C (RT-07) | As AT-65.1, with many changes | The connection returns | The board matches the saved state | RT-07 | Packet 029 | Not run |
| AT-65.7 | C (RT-07) | As AT-65.2, with a long outage | The connection returns | After the refetch, the task detail matches the saved state | RT-07 | Packet 030 | Not run |
| AT-65.8 | C (RT-07) | As AT-65.2, with many changes | The connection returns | After the refetch, the task detail matches the saved state | RT-07 | Packet 030 | Not run |
| AT-65.9 | C (RT-07, DEC-29) | LIVE and WEB, B has the board and the task detail open together. The connection drops. A makes changes | The connection returns | After the refetch, both open views match the saved state | RT-07 | Packet 030 (with packet 029) | Not run |
| AT-65.5 | C (RT-07, DEC-29) | LIVE, events commit while a subscription is not open | The client subscribes again | The server replays no missed event | RT-07, DEC-29 | `api/tests/test_live_cutoff.py::test_late_event_is_not_replayed` | Not run |
| AT-65.6 | C (RT-07) | WEB, two users on one board | Reads the board | No presence ("who is viewing") shows | RT-07 | Gap | Not run |

### AT-66 Live traffic, idle session and dashboards

Parent: C. Index: 2 (dashboards in 5). Increment 2 part: the live traffic and the idle clock.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-66.1 | C (RT-05, SES-01) | LIVE, B opens a connection with no user action | Sends the handshake, `hello`, heartbeats and a client message | The idle clock of B does not change | RT-05, SES-01, AC-27 rule 23 | `api/tests/test_live_activity.py::test_live_traffic_is_not_activity` | Not run |
| AT-66.2 | C (RT-05) | LIVE, B has a live board open with no user action | A makes changes that B receives | The received event frames do not change the idle clock of B | RT-05, SES-01 | Gap | Not run |
| AT-66.3 | C (RT-05, DEC-29) | LIVE and WEB, B receives a live event | The client refetches the changed data | The refetch does not change the idle clock | RT-05, DEC-29 | Packet 029 | Not run |
| AT-66.7 | C (RT-05, DEC-29) | LIVE and WEB, the connection of B returns | The client refetches its open views | The refetch does not change the idle clock | RT-05, DEC-29 | Packet 029 | Not run |
| AT-66.4 | C (RT-05) | WEB, notification polling runs | The client polls | The poll does not change the idle clock | RT-05, RT-04 | Packet 032 | Not run |
| AT-66.5 | C (SES-01) | LIVE, B is idle until the deadline | Waits for the idle deadline | The server closes the live connection at the deadline | SES-01, RT-05 | `api/tests/test_live_deadlines.py::test_idle_deadline` | Not run |
| AT-66.6 | C (SES-01) | ACC, a session after its idle deadline | Sends the next protected request | The request is rejected | SES-01 | `api/tests/test_sessions.py::test_idle_deadline_with_tolerance` | Not run |

## 7. Card order, sort, display ID and section 5.14 parents (06, sections 5.13 and 5.14)

### AT-95 Manual reorder and per-board order

Parent: C. Index: 2 (team board in 3). Increment 2 part: the project board actions.

Pending decision, Q4: bullet 5 (comments) and bullet 6 (a team change and a restore) have the cases AT-95.12 to AT-95.14. No decision places them in a later increment, so they stay in Increment 2. Section 10.1 lists them.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-95.1 | C (KX-04, KX-10) | ACC, a project task that is also in a team order | Reorders it on the project board | The team board order does not change | KX-04, KX-10, DEC-23 | `api/tests/test_task_reorder_api.py::test_other_board_keeps_order` | Not run |
| AT-95.2 | C (KX-04) | ACC | Creates a task | The card is at the bottom of To Do on every board where it appears | KX-04 | Gap. Partial: `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` checks the project board only | Not run |
| AT-95.3 | C (KX-04, DEC-27) | ACC and WEB, a project board | Drags a card to another column between two cards | The card is at the drop position on the project board | KX-04, DEC-27, DEC-47.3 | `api/tests/test_task_drop_api.py::test_drop_between_neighbours`, `web/src/BoardDrop.test.tsx` "a drop of %s sends the move with its drop position" | Not run |
| AT-95.4 | C (KX-04, DEC-27) | The same | Drags a card to another column | The card is at the bottom of the destination column in the team order | KX-04, DEC-27 | `api/tests/test_task_drop_api.py::test_drop_between_neighbours` | Not run |
| AT-95.5 | C (KX-04) | ACC | Uses Move to to another column | The card is at the bottom of the destination column | KX-04, KX-10 | `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` | Not run |
| AT-95.6 | C (KX-04) | ACC, a card with a known position | Edits the title and the description | The position does not change | KX-04 | `api/tests/test_task_edit_api.py::test_edit_title_and_description` | Not run |
| AT-95.7 | C (KX-04) | ACC, a card with a known position | Adds assignees | The position does not change | KX-04 | Gap. Partial: `api/tests/test_task_assignees_api.py::test_cards_show_assignees` checks the order of two cards on the project board only | Not run |
| AT-95.8 | C (KX-04) | ACC, a card with a known position | Removes an assignee | The position does not change | KX-04, DEC-47.6 | Packet 049 (DEC-47.6) | Not run |
| AT-95.9 | C (KX-04) | ACC, a task that leaves a project board by a project-link change | Links it back to the project | The card is at the bottom of its column on that board | KX-04, AC-15, DEC-47.1 | `api/tests/test_project_link_api.py::test_leave_and_return_goes_to_bottom` | Not run |
| AT-95.10 | C (KX-04) | ACC, a reordered column | Another user reloads the board in a new session | The order is the same | KX-04 | `api/tests/test_task_reorder_api.py::test_order_survives_reload` | Not run |
| AT-95.11 | C (KX-04) | ACC, a card placed by a drop | Another user reloads the board in a new session | The order is the same | KX-04 | `api/tests/test_task_drop_api.py::test_drop_survives_reload` | Not run |
| AT-95.12 | C (KX-04) | ACC, a card with a known position | Adds a comment to the task | The position does not change | KX-04 | Gap. Pending decision, Q4 | Not run |
| AT-95.13 | C (KX-04) | ACC, a task that leaves a team board by a team change | Changes the team back | The card is at the bottom of its column on that team board | KX-04 | Gap. Pending decision, Q4. Partial: `api/tests/test_task_edit_api.py::test_team_change` checks the bottom of the column on the new team board | Not run |
| AT-95.14 | C (KX-04) | ACC, a task that leaves the project board by an archive | Restores the task | The card is at the bottom of its column on that board | KX-04, LIF-02 | Gap. Pending decision, Q4 | Not run |

### AT-96 Non-drag reorder, concurrent reorders and live propagation

Parent: C. Index: 2. Increment 2 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-96.1 | C (KX-10) | A browser, keyboard only | Activates Move up, Move down, Move to top and Move to bottom with keys alone | Each action moves the card | KX-10 | Gap | Not run |
| AT-96.2 | C (KX-10) | WEB | Activates each card menu action with a simple click | Each action sends the right request | KX-10 | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" | Not run |
| AT-96.3 | C (KX-10) | ACC, a column with cards that are not loaded | Uses Move to top and Move to bottom | The card goes to the top or the bottom of the whole column | KX-10 | `api/tests/test_task_reorder_api.py::test_top_and_bottom_whole_column` | Not run |
| AT-96.4 | C (KX-10) | ACC, A and B reorder in one column at the same moment | Both requests run | Both requests succeed | KX-10 | `api/tests/test_task_reorder_api.py::test_concurrent_reorders_both_succeed` | Not run |
| AT-96.11 | C (KX-10) | ACC, A and B reorder in one column at the same moment | Both requests run | The last write sets the final position | KX-10 | Gap. Partial: `api/tests/test_task_reorder_api.py::test_concurrent_reorders_both_succeed` accepts either final order | Not run |
| AT-96.5 | C (KX-10, R-021) | ACC, a detail edit of the same task | Reorders the task | The reorder does not conflict with the detail edit | KX-10, CON-01 | Gap. Partial: `api/tests/test_task_reorder_api.py::test_narrow_operation` changes no revision, but runs no detail edit at the same time | Not run |
| AT-96.6 | C (KX-10, R-021) | ACC | Reorders a task | No task activity event is written | KX-10, ACT-01 | `api/tests/test_task_reorder_api.py::test_narrow_operation` | Not run |
| AT-96.7 | C (KX-10, R-021) | ACC, B moved the task to another column first | A sends a reorder that names the old column | The reorder is rejected | KX-10 | `api/tests/test_task_reorder_api.py::test_intended_column`, `api/tests/test_task_reorder_api.py::test_reorder_races_move` | Not run |
| AT-96.13 | C (KX-10, R-021) | WEB | Activates a reorder action | The request names the board and the column that the user saw | KX-10 | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" | Not run |
| AT-96.12 | C (KX-10, R-021) | ACC, B moved the task to another column first | A sends a reorder that names the old column | No other column changes | KX-10 | `api/tests/test_task_reorder_api.py::test_intended_column`, `api/tests/test_task_reorder_api.py::test_reorder_races_move` | Not run |
| AT-96.8 | C (KX-10, R-021) | WEB, after AT-96.7 | A reads the board | A sees a reload notice | KX-10 | `web/src/BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" | Not run |
| AT-96.9 | C (RT-01) | LIVE and WEB, B views the board | A reorders a card | The new order shows for B without a manual refresh | RT-01, KX-10 | Packet 029. Time: packet 033 | Not run |
| AT-96.10 | C (KX-10, DEC-44.5) | ACC, an active board filter | Reorders a card between two visible cards | The card is placed relative to its visible neighbours | KX-10, DEC-44.5, DEC-47.6 | Packet 049 (DEC-47.6) | Not run |

### AT-97 Board Sort by

Parent: C. Index: 2 (custom fields in 3). Increment 2 part: the standard fields on the project board.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-97.1 | C (KX-11) | ACC and WEB | Reads the Sort by options | The options are manual order (default), task ID, title, time in the current column and last updated | KX-11, DEC-24 | Gap. Partial: `api/tests/test_board_sort_api.py::test_sort_options` sorts by each option, but does not read the list of options | Not run |
| AT-97.2 | C (KX-11) | ACC | Sorts by each standard option, ascending and descending | Each column has the order of that option and direction | KX-11 | `api/tests/test_board_sort_api.py::test_sort_options` | Not run |
| AT-97.3 | C (KX-11, CF-15) | ACC | Sorts by title | The order ignores letter case | KX-11, CF-15 | `api/tests/test_board_sort_api.py::test_title_is_case_insensitive` | Not run |
| AT-97.4 | C (KX-11, R-022) | ACC, unchanged data and more cards than one page | Reads every page of a sorted column | No card is missing or repeated | KX-11 | `api/tests/test_board_paging_api.py::test_each_card_once` | Not run |
| AT-97.5 | C (KX-11, R-024) | WEB | Selects a sort | Drag-to-reorder in a column is off | KX-11 | `web/src/BoardDrop.test.tsx` "a sorted drop in another column sends no drop position" | Not run |
| AT-97.12 | C (KX-11, R-024) | WEB | Selects a sort | The board says that the sort turns reordering off | KX-11 | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" | Not run |
| AT-97.6 | C (KX-11, R-024) | ACC, an active sort | Moves a card to another column | The move succeeds | KX-11 | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` | Not run |
| AT-97.13 | C (KX-11, R-024) | WEB, an active sort | Reads a card | Move to to another column is still offered | KX-11 | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" | Not run |
| AT-97.7 | C (KX-11) | ACC, a sorted board | Clears the sort | The manual order shows unchanged | KX-11 | `api/tests/test_board_sort_api.py::test_default_and_cleared_sort` | Not run |
| AT-97.8 | C (KX-11, KX-07) | WEB | Selects a sort | The sort is in the page address | KX-11, KX-07 | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" | Not run |
| AT-97.9 | C (KX-11, KX-07) | WEB, a board address with a sort | Opens the address | The board loads with that sort | KX-11, KX-07 | `web/src/BoardOrder.test.tsx` "a board address with a sort loads the sorted board" | Not run |
| AT-97.10 | C (KX-11, KX-07) | WEB, a sorted board and a task detail | Selects Back to board | The board keeps the sort | KX-11, KX-07 | `web/src/TaskDetail.test.tsx` "Back to board with state %j" | Not run |
| AT-97.11 | C (KX-11) | ACC, a user sorted a board before | Opens the board with no sort in the address | The manual order shows | KX-11 | Gap. Partial: `api/tests/test_board_sort_api.py::test_default_and_cleared_sort` reads the board without a sort as another user | Not run |

### AT-98 Display IDs

Parent: C (DEC-26). Index: 2 (risks/issues in 4). Increment 2 part: tasks and projects.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-98.1 | C (KX-02, DEC-26) | ACC | Creates a task | The task has a display ID of the form `T-n` | KX-02, DEC-26 | `api/tests/test_task_create_api.py::test_create_project_task` | Not run |
| AT-98.2 | C (KX-02, DEC-26) | ACC | Creates several tasks | The display IDs are unique | KX-02, DEC-26 | `api/tests/test_task_create_api.py::test_display_numbers_increase` | Not run |
| AT-98.12 | C (KX-02, DEC-26) | ACC | Creates several tasks | The display numbers increase in creation order | KX-02, DEC-26 | `api/tests/test_task_create_api.py::test_display_numbers_increase` | Not run |
| AT-98.3 | C (KX-02) | ACC, a task with a display ID | Changes its responsible team | The display ID does not change | KX-02, DEC-47.6 | Packet 049 (DEC-47.6) | Not run |
| AT-98.4 | C (KX-02) | ACC, a task with a display ID | Changes its project link | The display ID does not change | KX-02, AC-15, DEC-47.1 | `api/tests/test_project_link_api.py::test_identity_and_history_kept` | Not run |
| AT-98.5 | C (KX-02) | WEB | Opens a project board | Each card shows its display ID | KX-02 | `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" | Not run |
| AT-98.6 | C (KX-02) | ACC | Reads a task detail | The detail holds the display ID | KX-02 | `api/tests/test_task_detail_api.py::test_detail` | Not run |
| AT-98.14 | C (KX-02) | WEB | Opens a task detail | The page shows the display ID | KX-02, KX-07 | `web/src/TaskDetail.test.tsx` "shows the KX-07 items in order" | Not run |
| AT-98.7 | C (FND-01) | ACC | Searches for the exact display ID of a new task | The result holds that task | FND-01 | `api/tests/test_search_api.py::test_exact_display_id_of_new_task` | Not run |
| AT-98.8 | C (FND-01) | ACC | Searches for a display ID prefix | The result holds the matching tasks | FND-01 | `api/tests/test_search_api.py::test_task_id_prefix` | Not run |
| AT-98.9 | C (FND-01, AC-21) | ACC, a task that the user cannot read | Searches for its display ID | The result is the same as for a display ID that does not exist | FND-01, AC-21 | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` | Not run |
| AT-98.15 | C (FND-01, AC-21) | ACC, a prefix that also matches tasks the user cannot read | Searches for the prefix | The result holds no task that the user cannot read | FND-01, AC-21 | `api/tests/test_search_api.py::test_task_id_prefix` | Not run |
| AT-98.10 | C (DEC-27) | ACC | Creates a project | The project has a display ID with the prefix `P-` | KX-02, DEC-27 | `api/tests/test_project_create_api.py::test_contributors_create_projects` | Not run |
| AT-98.11 | C (DEC-27) | ACC | Creates several projects | The project display IDs are unique | KX-02, DEC-27 | Gap. Partial: `api/tests/test_access_migration.py::test_project_defaults_and_display_numbers` inserts projects with SQL, not through the API | Not run |
| AT-98.13 | C (DEC-27) | ACC | Creates several projects | The project display numbers increase in creation order | KX-02, DEC-27 | Gap. Partial: `api/tests/test_access_migration.py::test_project_defaults_and_display_numbers` inserts projects with SQL, not through the API | Not run |

### AT-130 Live-update metric

Parent: C. Index: 2 (export running in 6, final in 7). Increment 2 part: the measurement without an export.

Pending decision, Q3: the samples on team boards and project pages, and the changes that affect two boards, have the cases AT-130.11 to AT-130.13. DEC-47.5 moves only "with an export running", so they stay in Increment 2. Section 10.1 lists them.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-130.1 | C (live-update metric, DEC-37.3) | FIX-02 at the AT-32 workload, A and B in two browsers, the whole mixed sample | Applies the threshold once to all measured intervals | The 95th percentile of the intervals is at most one second | RT-01, DEC-17, 04 live update delivery row | Packet 033 | Not run |
| AT-130.2 | C (live-update metric) | The sample of AT-130.1 | Reads the change types of the sample | The sample holds project board changes | 04 live update delivery row | Packet 033 | Not run |
| AT-130.3 | C (live-update metric) | The sample of AT-130.1 | Reads the change types of the sample | The sample holds task detail changes | 04 live update delivery row | Packet 033 | Not run |
| AT-130.11 | C (live-update metric) | The sample of AT-130.1 | Reads the change types of the sample | The sample holds team board changes | 04 live update delivery row | Gap. Pending decision, Q3 | Not run |
| AT-130.12 | C (live-update metric) | The sample of AT-130.1 | Reads the change types of the sample | The sample holds project page changes | 04 live update delivery row | Gap. Pending decision, Q3 | Not run |
| AT-130.13 | C (live-update metric) | The sample of AT-130.1 | Reads the change types of the sample | The sample holds changes that affect two boards | 04 live update delivery row | Gap. Pending decision, Q3 | Not run |
| AT-130.7 | C (live-update metric) | The sample of AT-130.1 | Reads the run log | The sample holds changes made during client reconnects | 04 live update delivery row, RT-07 | Packet 033 | Not run |
| AT-130.8 | C (live-update metric) | The run of AT-130.1 | Compares the changes made with the changes in the sample | Every change that must appear is in the sample | 04 live update delivery row | Packet 033 | Not run |
| AT-130.9 | C (live-update metric) | The run of AT-130.1 | Reads the start and end of each interval | Each interval runs from the saved acknowledgement in the acting browser to the paint in the other browser | 04 live update delivery row | Packet 033 | Not run |
| AT-130.10 | C (live-update metric) | The run of AT-130.1, with a delayed save | Measures the change | The delayed save does not shorten the interval | 04 live update delivery row, N-011 | Packet 033 | Not run |
| AT-130.14 | C (live-update metric) | The run of AT-130.1 | Records the time of each save | The record measures the save against the write response target, apart from the live interval | DEC-11, 04 write response row | Packet 033 | Not run |
| AT-130.4 | C (live-update metric) | The run of AT-130.1 | A change never appears for B | The record counts it as a miss over one second | RT-01 | Packet 033 | Not run |
| AT-130.5 | C (live-update metric, N-011) | The run of AT-130.1 | B paints the change before the acknowledgement of A | The record counts it as 0 ms | RT-01 | Packet 033 | Not run |
| AT-130.6 | C (live-update metric) | The run of AT-130.1 | Records component timings, for example commit to send | The record shows them as diagnostics only, not as a pass criterion | RT-01 | Packet 033 | Not run |

### AT-133 Start-up catch-up after a restart

Parent: C / P. Index: 2 (export file expiry in 6, DEC-47.5). Increment 2 part: the outbox and session-purge catch-up.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-133.1 | C (DEC-45.10) | ACC, overdue outbox rows | Starts the API process | The outbox purge runs at start-up | OPS-01 note, DEC-45.10 | `api/tests/test_outbox_purge.py::test_timer_runs_at_start_and_repeats`, `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks` | Not run |
| AT-133.2 | C (DEC-45.10) | ACC, a running API process | Waits one period | The catch-up runs again every hour | DEC-45.10 | Gap. Partial: `api/tests/test_outbox_purge.py::test_timer_runs_at_start_and_repeats` proves the repeat with a short interval, not the one-hour period | Not run |
| AT-133.3 | C (DEC-45.17) | ACC, outbox rows on both sides of 24 hours | Runs the outbox purge | Only rows older than 24 hours are deleted | DEC-45.17 | `api/tests/test_outbox_purge.py::test_purge_boundary` | Not run |
| AT-133.4 | C (DEC-45.10) | ACC | Starts the API process | The session purge timer runs | OPS-01 note, DEC-45.10 | Gap. Partial: `api/tests/test_session_purge.py::test_timer_runs_session_purge` calls the purge directly, and `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks` proves the start-up through the outbox only | Not run |
| AT-133.6 | C (DEC-45.10) | ACC, a running API process | Waits one hour | The session purge runs again | DEC-45.10 | Gap. Partial: `api/tests/test_session_purge.py::test_timer_runs_session_purge` shows a repeat only | Not run |
| AT-133.5 | P (OPS-01 note) | ACC, ended and active sessions | Runs the session purge | Only the ended sessions are deleted | OPS-01 note | `api/tests/test_session_purge.py::test_purge_ended_sessions` | Not run |

### AT-136 Usability checklist and optimistic feedback

Parent: C / P. Index: 2 (final in 7). Increment 2 part (DEC-47.7): the checklist items for the first usable slice and the board journeys, in the packet 033 record.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-136.1 | C (KX-07, KX-09, DEC-47.7) | MANUAL | Completes the C items of the UX-01 checklist for the first usable slice and the board journeys, and writes the record | The record holds a verdict, passed or failed, and evidence for each C item | UX-01, KX-07, KX-09, DEC-47.7 | Manual, packet 033 record | Not run |
| AT-136.2 | C (KX-07, DEC-03) | WEB, a Move to before the server answers | Reads the board | A visible pending indicator shows on the board | KX-07, UX-01 | Gap. Partial: `web/src/Board.test.tsx` "nothing moves on screen before the server answers, and the buttons wait" shows only that the card stays and the buttons wait | Not run |
| AT-136.12 | C (KX-07, DEC-03) | WEB, a task-detail Save before the server answers | Reads the form | The form shows the pending text Saving. | KX-07, UX-01 | `web/src/TaskDetail.test.tsx` "pending save" | Not run |
| AT-136.13 | C (KX-07, DEC-03) | WEB, a task-detail Save that the server accepts | Reads the form | The form shows Saved. only after the server answers | KX-07, UX-01 | `web/src/TaskDetail.test.tsx` "pending save" | Not run |
| AT-136.14 | C (KX-07, DEC-03) | WEB, a task-detail Save that the server denies (403) | Reads the form | The form shows the denied message | KX-07, UX-01 | `web/src/TaskDetail.test.tsx` "denied save keeps the text" | Not run |
| AT-136.15 | C (KX-07, DEC-03) | WEB, a task-detail Save that the server answers with a conflict (409) | Reads the form | The form shows the conflict state with the current values | KX-07, UX-01 | `web/src/TaskDetail.test.tsx` "conflict keeps the unsaved text and shows the current state" | Not run |
| AT-136.16 | C (KX-07, DEC-03) | WEB, a Move to that the server accepts | Reads the board | The saved message shows only after the server answers | KX-07, UX-01 | `web/src/Board.test.tsx` "Move to sends the card's revisions with the CSRF token, then reloads without the marker" | Not run |
| AT-136.17 | C (KX-07, DEC-03) | WEB, a Move to that the server denies (403) | Reads the board | The board shows the denied message | KX-07, UX-01 | `web/src/Board.test.tsx` "a move answered with %i shows its reason and reloads the board" (403) | Not run |
| AT-136.18 | C (KX-07, DEC-03) | WEB, a Move to that the server answers with a conflict (409) | Reads the board | The board shows the conflict message | KX-07, UX-01 | `web/src/Board.test.tsx` "409 shows the message, reloads, and the next move uses the new revision" | Not run |
| AT-136.20 | C (KX-07, DEC-03) | WEB, a drag drop before the server answers | Reads the screen | A visible pending indicator shows on the board | KX-07, UX-01 | Gap. Partial: `web/src/BoardDrop.test.tsx` "a pending drop keeps the board still and blocks other drops" shows no pending indicator | Not run |
| AT-136.21 | C (KX-07, DEC-03) | WEB, a drag drop that the server accepts | Reads the screen | The saved message shows only after the server answers | KX-07, UX-01 | `web/src/BoardDrop.test.tsx` "a pending drop keeps the board still and blocks other drops" | Not run |
| AT-136.22 | C (KX-07, DEC-03) | WEB, a drag drop that the server denies (403) | Reads the screen | The board shows the denied message | KX-07, UX-01 | `web/src/BoardDrop.test.tsx` "a drop answered with %i %s restores the board" (403) | Not run |
| AT-136.23 | C (KX-07, DEC-03) | WEB, a drag drop that the server answers with a conflict (409) | Reads the screen | The board shows the conflict message | KX-07, UX-01 | `web/src/BoardDrop.test.tsx` "a drop answered with %i %s restores the board" (409) | Not run |
| AT-136.24 | C (KX-07, DEC-03) | WEB, a reorder before the server answers | Reads the screen | A visible pending indicator shows on the board | KX-07, UX-01 | Gap. Partial: `web/src/BoardOrder.test.tsx` "a pending reorder disables the other reorder and Move to buttons" shows no pending indicator | Not run |
| AT-136.25 | C (KX-07, DEC-03) | WEB, a reorder that the server accepts | Reads the screen | The saved message shows only after the server answers | KX-07, UX-01 | `web/src/BoardOrder.test.tsx` "%s by keyboard sends the right body" | Not run |
| AT-136.26 | C (KX-07, DEC-03) | WEB, a reorder that the server denies (403) | Reads the screen | The board shows the denied message | KX-07, UX-01 | `web/src/BoardOrder.test.tsx` "a reorder answered with %i shows its reason and reloads the column" (403) | Not run |
| AT-136.27 | C (KX-07, DEC-03) | WEB, a reorder that the server answers with a conflict (409) | Reads the screen | The board shows the conflict message | KX-07, UX-01 | `web/src/BoardOrder.test.tsx` "a 409 shows the reload notice and reloads the column" | Not run |
| AT-136.28 | C (KX-07, DEC-03) | WEB, a task-detail Save that fails (403 or 409) | Reads the screen | The pending text Saving. no longer shows | KX-07, UX-01 | Gap. Partial: `web/src/TaskDetail.test.tsx` "denied save keeps the text" shows the alert only | Not run |
| AT-136.3 | C (UX-01) | WEB, a write that fails after its pending state | Reads the screen | The failure state replaces the pending feedback | UX-01 | Gap. Partial: `web/src/BoardNarrow.test.tsx` "a failed move on the narrow view gives an alert" shows the alert only | Not run |
| AT-136.4 | C (KX-09) | WEB, an empty column | Reads the column | The column shows the empty-column text | KX-09 | `web/src/BoardNarrow.test.tsx` "an empty column and a filtered empty column have different text on the narrow view" | Not run |
| AT-136.19 | C (KX-09, DEC-03) | WEB, a column that is empty because of a filter | Reads the column | The column shows a no-match text that differs from the empty-column text | KX-09 | `web/src/BoardNarrow.test.tsx` "an empty column and a filtered empty column have different text on the narrow view" | Not run |
| AT-136.5 | C (KX-09) | WEB, a board answered with 403 | Reads the screen | The denied message shows | KX-09 | `web/src/BoardNarrow.test.tsx` "a board answered with %i on the narrow view has its message and no selector" (403) | Not run |
| AT-136.6 | C (KX-09) | WEB, a board answered with 500 | Reads the screen | The loading-failure message shows | KX-09 | `web/src/BoardNarrow.test.tsx` "a board answered with %i on the narrow view has its message and no selector" (500) | Not run |
| AT-136.7 | C (KX-09) | WEB, a failed search | Reads the screen | The failure offers Try again | KX-09, FND-01 | `web/src/Search.test.tsx` "a failure offers Try again" | Not run |
| AT-136.8 | P (UX-01, R-051) | MANUAL | Runs the moderated core journeys | Each moderated core journey completes without help | UX-01, DEC-47.7 | Manual, packet 033 record | Not run |
| AT-136.9 | P (UX-01, R-051) | MANUAL, with live updates from another user | Runs the accessibility sessions | No session finds a blocking accessibility fault with live updates | UX-01, DEC-47.7 | Manual, packet 033 record | Not run |
| AT-136.10 | P (UX-01, R-051) | MANUAL | Examines the design-system item | The screens of the journeys follow the design-system item | UX-01, DEC-47.7 | Manual, packet 033 record | Not run |
| AT-136.29 | P (UX-01, R-051) | MANUAL | Writes the review record | The record states the number of participants | UX-01, DEC-47.7 | Manual, packet 033 record | Not run |
| AT-136.11 | P (UX-01, R-051) | MANUAL, the actions and devices that UX-01 names | Measures the optimistic feedback time | The result meets the optimistic feedback target | UX-01 | Gap | Not run |

### AT-137 Display-ID lookup and CSV identifier

Parent: C / P. Index: 2 (CSV in 6). Increment 2 part: search. FND-01 says that a lookup is a search for a display ID.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-137.1 | C (FND-01) | ACC | Searches for `T-1042` and `t-1042` | The results hold task display IDs only | FND-01, DEC-28 | `api/tests/test_search_api.py::test_task_prefix_scope` | Not run |
| AT-137.10 | C (FND-01) | ACC | Searches for `T-1042` and `t-1042` | The exact match is first | FND-01, DEC-28 | `api/tests/test_search_api.py::test_task_prefix_scope` | Not run |
| AT-137.2 | C (FND-01) | ACC | Searches for `T-104` | The results hold the tasks whose display ID starts with it | FND-01 | `api/tests/test_search_api.py::test_task_id_prefix` | Not run |
| AT-137.3 | C (FND-01) | ACC | Searches for a `P-` term | The results hold projects only | FND-01 | `api/tests/test_search_api.py::test_project_prefix_scope` | Not run |
| AT-137.13 | C (FND-01) | ACC | Searches for a `P-` display ID in upper and lower case | The exact match is first | FND-01 | `api/tests/test_search_api.py::test_project_prefix_scope` | Not run |
| AT-137.4 | C (FND-01) | ACC | Searches for a number alone | The results hold the task and project numbers and the title or name matches | FND-01 | `api/tests/test_search_api.py::test_number_alone_order` | Not run |
| AT-137.11 | C (FND-01) | ACC | Searches for a number alone | The results are in the FND-01 order | FND-01 | `api/tests/test_search_api.py::test_number_alone_order` | Not run |
| AT-137.5 | C (FND-01) | ACC, a risk/issue display ID | Searches for an `RI-` term | Records whose title holds the term as text match | FND-01 | `api/tests/test_search_api.py::test_text_and_ri_terms` | Not run |
| AT-137.12 | C (FND-01) | ACC, a risk/issue display ID | Searches for an `RI-` term | No risk/issue is in the results | FND-01 | Gap. Partial: `api/tests/test_search_api.py::test_text_and_ri_terms` shows the text matches, but main has no risk/issue record to leave out | Not run |
| AT-137.6 | C (FND-01) | ACC | Searches for a canonical ID | The canonical ID matches nothing | FND-01 | `api/tests/test_search_api.py::test_canonical_id_not_a_term`, `api/tests/test_search_terms.py::test_uuid_term_matches_nothing` | Not run |
| AT-137.7 | C (FND-01, AR-01) | ACC | Searches for a missing display ID and for an unreadable one | The two responses are the same | FND-01, AC-21 | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` | Not run |
| AT-137.8 | C (FND-01, AR-01) | ACC, a result of one page | Reads every field of the response | No field shows a sequence position or how many numbers were issued | FND-01, AR-01 | `api/tests/test_search_api.py::test_no_sequence_disclosure` | Not run |
| AT-137.9 | C (FND-01, AR-01) | ACC, a result of more than one page | Reads the content of the next-page cursor | The cursor shows no sequence position and no count of issued numbers | FND-01, AR-01 | Gap | Not run |

### AT-139 Reorder actions and cross-column drops while sorted

Parent: C. Index: 2 (team board in 3). Increment 2 part: the project board.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-139.1 | C (KX-10, KX-11) | WEB, an active Sort by on a project board | Reads the card menu | Move up, Move down, Move to top and Move to bottom are off | KX-10, KX-11 | `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" | Not run |
| AT-139.2 | C (KX-11, DEC-27) | ACC and WEB, an active sort | Drags a card to another column | The card is at the bottom of the destination column on that board | KX-04, KX-11, DEC-47.3 | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom`, `web/src/BoardDrop.test.tsx` "a sorted drop in another column sends no drop position" | Not run |
| AT-139.3 | C (KX-11) | ACC, an active sort | Uses Move to to another column | The card is at the bottom of the destination column on that board | KX-10, KX-11, DEC-47.6 | Packet 049 (DEC-47.6) | Not run |
| AT-139.7 | C (DEC-27) | ACC, an active sort on the project board | Uses Move to to another column | The card is at the bottom of the destination column in the team order | KX-04, KX-10, DEC-27 | Packet 049 (DEC-47.6). Partial: `api/tests/test_task_move_api.py::test_move_goes_to_bottom_on_both_boards` runs without a sort | Not run |
| AT-139.4 | C (DEC-27) | ACC, an active sort on the project board | Drags a card to another column | The card is at the bottom of the destination column in the team order | KX-04, DEC-27 | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` | Not run |
| AT-139.5 | C (KX-11) | ACC, after AT-139.2 | Clears the sort | The moved card is at the bottom of its new column in the manual order | KX-11 | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` | Not run |
| AT-139.6 | C (KX-11) | ACC, after AT-139.3 | Clears the sort | The moved card is at the bottom of its new column in the manual order | KX-11, DEC-47.6 | Packet 049 (DEC-47.6) | Not run |

## 8. Access parents (03-access-control, section 5)

### AT-15 Removal of access routes

Parent: P. Increment 2 part: the task case of test plan 008 ("Tasks and comments wait for Increment 2").

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-15.1 | P (D-02, AC-04) | ACC, a user with two routes to a restricted project | Removes one route | The project stays readable | D-02, AC-04 | `api/tests/test_access_changes.py::test_removing_routes` | Not run |
| AT-15.2 | P (D-02, AC-04) | ACC, after AT-15.1 | Removes the last route | The next project read is denied | D-02, AC-04 | `api/tests/test_access_changes.py::test_removing_routes` | Not run |
| AT-15.7 | P (D-02, AC-04) | ACC, after AT-15.2 | Reads the project list | The project is absent | D-02, AC-04 | `api/tests/test_access_changes.py::test_removing_routes` | Not run |
| AT-15.3 | P (D-02, AC-04) | ACC, a user with two routes to the project of a task | Removes one route, then reads and edits the task | The task stays readable | D-02, AC-04, AC-08 | Gap | Not run |
| AT-15.6 | P (D-02, AC-04) | ACC, a user with two routes to the project of a task | Removes one route, then reads and edits the task | The task stays writable | D-02, AC-04, AC-08 | Gap | Not run |
| AT-15.4 | P (D-02, AC-04) | ACC, after the last route goes | Reads the task directly | The read gets 404 | D-02, AC-04, POL-01 | `api/tests/test_project_link_access.py::test_at106_grant_removal` | Not run |
| AT-15.5 | P (D-02, AC-04) | ACC, after the last route goes | Moves the task directly | The move gets 404 | D-02, AC-04, POL-01 | `api/tests/test_task_move_api.py::test_access_loss_applies_next_request` | Not run |

### AT-16 Ungranted user and restricted tasks

Parent: C. Increment 2 part: My tasks (spec 024) and the task create form (spec 045).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-16.1 | C (AC-03, AC-04, AC-18) | ACC, an ungranted user assigned to a task of a restricted project, with the task in the team of the user | Reads My tasks, its options and its counts | The task is absent from each of them | AC-03, AC-04, MY-01 | `api/tests/test_my_tasks_api.py::test_scope` | Not run |
| AT-16.2 | C (AC-04) | ACC, a user who loses access to an assigned task | Reads My tasks | The task is absent | AC-04, MY-01 | `api/tests/test_my_tasks_api.py::test_lost_access` | Not run |
| AT-16.3 | C (AC-04) | ACC, a task of a restricted project created with an assignee who then had a grant. The grant is then removed | The assignee reads the task | The read is denied | AC-04, KX-06 | `api/tests/test_task_create_assignees_api.py::test_create_assignment_gives_no_access` | Not run |
| AT-16.7 | C (AC-03) | ACC, a Platform task of a restricted project and a Platform member without a grant | Searches for its display ID | The result is the same as for a missing display ID | AC-03, FND-01 | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` | Not run |
| AT-16.6 | C (AC-04, AC-18) | ACC, a Platform task of a restricted project and a Platform member without a grant | Sends `GET /api/v1/tasks/{id}` | The read gets the missing-task answer | AC-04, AC-18, POL-01 | `api/tests/test_project_link_api.py::test_destination_visibility_applies` | Not run |
| AT-16.5 | C (AC-03, AC-04) | ACC, a restricted project with no grant to a Platform member | The owner reads the eligible people | The Platform member is absent from the list | AC-04, KX-06 | `api/tests/test_board_filters_api.py::test_people_list` | Not run |
| AT-16.4 | C (AC-04, KX-06) | ACC, the owner of a restricted project and a Contributor without access | Creates a task with that Contributor as assignee | The request gets 422 `invalid_reference` | AC-04, KX-06 | `api/tests/test_task_create_assignees_api.py::test_create_ineligible_assignee` | Not run |

### AT-17 Task project-link authority

Parent: C. Increment 2 part: all (DEC-42.2, DEC-47.1, packet 043).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-17.1 | C (AC-15) | ACC, an operational task and a Contributor who does not own target project P | Attaches the task to P | The change is denied | AC-15 | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` | Not run |
| AT-17.2 | C (AC-15) | ACC, the owner of target project P | Attaches an operational task to P | The change succeeds | AC-15 | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` | Not run |
| AT-17.3 | C (AC-15) | ACC, the owner of source project A | Detaches a task of A to operational work | The change succeeds | AC-15 | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` | Not run |
| AT-17.4 | C (AC-15) | ACC, a user who owns only one of projects A and B | Moves a task from A to B | The change is denied | AC-15 | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` | Not run |
| AT-17.5 | C (AC-15) | ACC, the owner of A and B, and an administrator | Each moves a task from A to B | The change succeeds | AC-15 | `api/tests/test_project_link_api.py::test_at17_ownership_matrix` | Not run |

### AT-18 Permitted project-link change

Parent: C (AC-15, section 2.1, DEC-37.8). Increment 2 part: all except comments (packet 043).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-18.1 | C (AC-15) | ACC, a permitted project-link change | Reads the task after the change | The task keeps its identity, that is the same ID and display ID | AC-15, ACT-01 | `api/tests/test_project_link_api.py::test_identity_and_history_kept` | Not run |
| AT-18.5 | C (AC-15) | ACC, a permitted project-link change | Reads the task after the change | The task keeps its activity | AC-15, ACT-01 | `api/tests/test_project_link_api.py::test_identity_and_history_kept` | Not run |
| AT-18.2 | C (AC-15) | ACC, a user who can read the source but not the destination | Reads the task after the change | The read is denied, because destination visibility applies | AC-15, AC-04 | `api/tests/test_project_link_api.py::test_destination_visibility_applies` | Not run |
| AT-18.6 | C (AC-15) | ACC, a user who cannot read the source but can read the destination | Reads the task after the change | The read succeeds | AC-15, AC-04 | `api/tests/test_project_link_api.py::test_destination_visibility_applies` | Not run |
| AT-18.3 | C (AC-15, section 2.1) | ACC | Sends the link change inside a general task update | The same authorisation answers as the link endpoint apply | AC-15, section 2.1 | `api/tests/test_project_link_api.py::test_general_update_same_answers` | Not run |
| AT-18.4 | C (AC-15) | ACC | Sends a text change and a link change in one general task update | The link check applies to the whole update | AC-15 | `api/tests/test_project_link_api.py::test_text_and_link_in_one_update` | Not run |

### AT-22 Viewer at first admission

Parent: C. Increment 2 part: the local grant of Contributor access (spec 018). The first-admission parts belong to Increment 1 (packet 007). AT-110.1 and AT-111.3 prove them again.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-22.1 | C (AC-01, AC-16) | ACC, a Portfolio viewer | An administrator changes the role to Contributor, then the user creates a project | The create succeeds | AC-01, AC-16 | `api/tests/test_users_api.py::test_role_change_grants_contributor` | Not run |
| AT-22.2 | C (AC-01, AC-12, AC-16, DEC-37.4) | ACC, after AT-22.1 | Reads the team memberships of the user | The memberships are the same as before the promotion | AC-01, DEC-37.4 | Gap | Not run |
| AT-22.3 | C (AC-01, AC-12, AC-16, DEC-37.4) | ACC, after AT-22.1, a restricted project with no grant to the user | Reads the project directly | The read gets 404 | AC-12, AC-03 | Gap | Not run |
| AT-22.4 | C (AC-01, AC-12, AC-16, DEC-37.4) | ACC, after AT-22.1 | Sends administration requests directly | Each request is denied | AC-16 | Gap. Partial: `api/tests/test_admin_denials.py::test_non_administrators_denied` uses a fixture Contributor, not a promoted viewer | Not run |
| AT-22.5 | C (AC-16) | WEB, a Portfolio viewer in the user list | The administrator saves the role Contributor | The screen confirms the new role | AC-16 | Gap. Partial: `web/src/AdminUsers.test.tsx` changes the role of an administrator, not of a viewer | Not run |

### AT-24 Local permission changes and suspension

Parent: C / P. Increment 2 part: membership and role changes and suspension (spec 018).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-24.1 | C (AC-04, DEC-37.4) | ACC, a Portfolio viewer who cannot read Research pipeline | An administrator adds a team membership | The next check uses the new membership | AC-04, AC-16 | `api/tests/test_memberships_api.py::test_member_viewer_stays_viewer` | Not run |
| AT-24.2 | C (AC-04, DEC-37.4) | ACC | An administrator removes a team membership | The next check denies the access that it gave | AC-04, AC-16 | `api/tests/test_memberships_api.py::test_remove_member` | Not run |
| AT-24.3 | C (AC-04, DEC-37.4) | ACC | An administrator changes a role | The next request uses the new role | AC-01, AC-16 | `api/tests/test_users_api.py::test_role_change` | Not run |
| AT-24.9 | C (AC-04, DEC-37.4) | ACC, a Contributor whose only route to a project is a grant to team Platform | An administrator retires Platform, and the user reads the project | The read gets 404 | AC-04, AC-16, DEC-32.1 | `api/tests/test_team_writes_api.py::test_retire_team` | Not run |
| AT-24.4 | C (AC-04, AC-18) | ACC, a user assigned to a task, whose access to its project then goes | Reads the task directly | The read gets 404, because the assignment does not restore access | AC-04 | `api/tests/test_task_create_assignees_api.py::test_create_assignment_gives_no_access` | Not run |
| AT-24.8 | C (AC-04, AC-18) | ACC, the same user | Reads My tasks | The task is absent | AC-04, MY-01 | `api/tests/test_my_tasks_api.py::test_lost_access` | Not run |
| AT-24.5 | C (OPS-02, DEC-09) | ACC, a user with a session | An administrator suspends the user, and the user sends a protected request | The request is denied | OPS-02, SES-01 | `api/tests/test_users_api.py::test_suspend` | Not run |
| AT-24.6 | P (OPS-02) | IDENTITY, a suspended user | Signs in through the identity provider | No session is established | OPS-02 | `api/tests/test_sign_in.py::test_suspended_user_refused_without_session` | Not run |
| AT-24.7 | P (OPS-02) | IDENTITY, a suspended user | Signs in through the identity provider | The profile stays suspended | OPS-02 | `api/tests/test_sign_in.py::test_suspended_user_refused_without_session` | Not run |

### AT-38 Viewer is read-only

Parent: C. Increment 2 part: the create, move, edit, assignment, reorder and administration attempts, and the task read (specs 012, 017, 018, 019).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-38.1 | C (AC-02) | ACC, a Portfolio viewer | Reads a permitted project detail | The read succeeds | AC-02 | `api/tests/test_projects_api.py::test_viewer_reads_project_detail` | Not run |
| AT-38.2 | C (AC-02, AC-05) | ACC, a Portfolio viewer | Sends a project create request directly | The request is denied | AC-02, AC-05 | `api/tests/test_project_create_api.py::test_viewer_cannot_create` | Not run |
| AT-38.3 | C (AC-02, AC-06) | ACC, a Portfolio viewer | Sends a task create request directly | The request is denied | AC-02, AC-06 | `api/tests/test_task_create_api.py::test_viewer_cannot_create` | Not run |
| AT-38.4 | C (AC-02, AC-08) | ACC, a Portfolio viewer | Sends edit, assign, unassign and candidate requests directly | Each request gets 404 | AC-02, AC-08 | `api/tests/test_task_edit_denials.py::test_not_readable` | Not run |
| AT-38.5 | C (AC-02, AC-08) | ACC, a Portfolio viewer | Sends a column move directly | The request gets 404 | AC-02, AC-08 | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` | Not run |
| AT-38.8 | C (AC-02, AC-08) | ACC, a Portfolio viewer | Sends Move to top directly | The request gets 404 | AC-02, AC-08 | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` | Not run |
| AT-38.9 | C (AC-02) | ACC, a Portfolio viewer and a task of an organisation project | Sends a drop with a position directly | The request gets 404 | AC-02, KX-04 | `api/tests/test_task_drop_api.py::test_denied_drop_is_not_found` | Not run |
| AT-38.10 | C (AC-02, AC-15) | ACC, a Portfolio viewer and a task of an organisation project | Sends a project-link change through the link endpoint and the general update | Each request gets the missing-task answer | AC-02, AC-15 | `api/tests/test_project_link_denials.py::test_denials_match_missing_task` | Not run |
| AT-38.11 | C (AC-02) | ACC, a Portfolio viewer and a task of an organisation project | Sends a team change directly | The request gets 404 | AC-02, AC-08 | Gap | Not run |
| AT-38.6 | C (AC-02, AC-16) | ACC, a Portfolio viewer | Sends administration requests directly | Each request is denied | AC-02, AC-16 | `api/tests/test_admin_denials.py::test_non_administrators_denied` | Not run |
| AT-38.7 | C (AC-02) | ACC, a Portfolio viewer and a task of a project that the viewer can read | Sends `GET /api/v1/tasks/{id}` | The request gets 404 | AC-02, POL-01 | Gap | Not run |

### AT-39 Grants do not confer Contributor

Parent: C / P. Increment 2 part: membership and downgrade (spec 018).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-39.1 | C (AC-01) | ACC, a Portfolio viewer | An administrator adds the viewer to a team | The user stays a Portfolio viewer | AC-01 | `api/tests/test_memberships_api.py::test_member_viewer_stays_viewer` | Not run |
| AT-39.2 | C (AC-01, AC-02) | ACC, a Portfolio viewer with a person grant and a team grant | Opens the project board | The request is denied | AC-01, AC-02 | `api/tests/test_board_api.py::test_viewer_board_denied` | Not run |
| AT-39.4 | C (AC-01) | ACC, a Portfolio viewer with a person grant to a project | Sends a task create in that project | The request gets 403 | AC-01, AC-02 | `api/tests/test_task_create_api.py::test_viewer_cannot_create` | Not run |
| AT-39.5 | C (AC-01) | ACC, the same viewer and a task of that project | Sends a column move | The request gets 404 | AC-01, AC-08 | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` | Not run |
| AT-39.3 | P (AT-39 P part) | ACC, a Contributor | An administrator downgrades the user to Portfolio viewer, and the user writes | The next write is denied | AC-01, AC-16 | `api/tests/test_users_api.py::test_role_change`, `api/tests/test_project_create_api.py::test_downgraded_owner_cannot_create` | Not run |

### AT-41 Viewer task counts without details

Parent: C. Increment 2 part: counts, the project board and the task routes (specs 012, 019).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-41.1 | C (D-03.C) | ACC, a Portfolio viewer | Reads the project list | The task counts of each column are correct | D-03.C, AC-02 | `api/tests/test_task_counts.py::test_viewer_reads_counts` | Not run |
| AT-41.2 | C (D-03.C) | ACC, a Portfolio viewer | Reads the project list | The answer holds no task display ID | D-03.C, AC-02 | `api/tests/test_task_counts.py::test_viewer_reads_counts` | Not run |
| AT-41.3 | C (AC-02) | ACC, a Portfolio viewer | Opens a project board | The request is denied | AC-02 | `api/tests/test_board_api.py::test_viewer_board_denied` | Not run |
| AT-41.4 | C (AC-02) | ACC, a Portfolio viewer and a task of a project that the viewer can read | Sends `GET /api/v1/tasks/{id}` | The request gets 404 | AC-02 | Gap | Not run |
| AT-41.5 | C (AC-02) | ACC, the same | Reads the task activity | The request is denied | AC-02, AC-22 | `api/tests/test_task_activity_api.py::test_activity_not_readable` | Not run |
| AT-41.6 | C (AC-03) | ACC, a Portfolio viewer without a grant to a restricted project | Reads the project list | The restricted project is absent from the list | AC-03, AC-02 | `api/tests/test_task_counts.py::test_viewer_reads_counts`, `api/tests/test_task_selectors.py::test_counted_project_tasks` | Not run |
| AT-41.7 | C (AC-03) | ACC, a Portfolio viewer without a grant to a restricted project | Reads the project list | The counts hold nothing of the restricted project | AC-03, AC-02 | `api/tests/test_task_counts.py::test_viewer_reads_counts`, `api/tests/test_task_selectors.py::test_counted_project_tasks` | Not run |
| AT-41.8 | C (AC-03, POL-01) | ACC, a Portfolio viewer and a restricted project without a grant | Requests the project detail directly | The answer is the same as for a missing project | AC-03, AC-02, POL-01 | `api/tests/test_projects_api.py::test_invisible_project_same_as_missing` | Not run |
| AT-41.9 | C (AC-02, AC-21) | ACC, a Portfolio viewer | Reads My tasks and its options | The request gets 403 | AC-02, AC-21 | `api/tests/test_my_tasks_api.py::test_viewer_forbidden` | Not run |
| AT-41.10 | C (AC-02) | ACC, a Portfolio viewer and a task of a project that the viewer can read | Searches for its display ID | The result is empty | AC-02, FND-01 | `api/tests/test_search_api.py::test_missing_and_hidden_same_body` | Not run |
| AT-41.11 | C (AC-03) | ACC, a Portfolio viewer and a restricted project with no grant | Searches for `P-` | The project is absent from the results | AC-03, FND-01 | `api/tests/test_search_api.py::test_empty_suffix_lists_the_type` | Not run |

### AT-83 Viewer live subscriptions

Parent: C. Increment 2 part: the board and task parts (spec 025, packet 028).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-83.1 | C (AC-27, AC-02) | LIVE, a Portfolio viewer who knows a project board ID | Subscribes to the project board | The subscription is denied with the answer for a missing record | AC-27, AC-02 | `api/tests/test_live_subscribe.py::test_denial_is_not_found` | Not run |
| AT-83.2 | C (AC-27, AC-02) | LIVE, a Portfolio viewer who knows a task ID | Subscribes to the task | The subscription is denied with the answer for a missing record | AC-27, AC-02 | `api/tests/test_live_subscribe.py::test_denial_is_not_found` | Not run |
| AT-83.3 | C (AC-27) | LIVE, a hidden task and a missing task | Subscribes to each | The two denials are the same bytes | AC-27, POL-01 | `api/tests/test_live_subscribe.py::test_hidden_equals_missing` | Not run |

### AT-86 Operational task live events

Parent: C. Increment 2 part: the task topic (DEC-45, build-plan condition 4, packet 028).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-86.1 | C (AC-27, AC-17) | LIVE, an operational task and watchers of its task topic | Another user changes the task | Only Contributor members of the responsible team and administrators receive the event | AC-27, AC-17 | `api/tests/test_live_access_change.py::test_operational_task_recipients` | Not run |
| AT-86.2 | C (AC-27, AC-17) | LIVE, the task moves to another team, and a Contributor is in neither team | Reads the frames of a Contributor who cannot read it in the old or the new team | No frame names the task | AC-27 rule 12, AC-17 | `api/tests/test_live_access_change.py::test_operational_task_recipients` | Not run |
| AT-86.3 | C (AC-27) | LIVE | Reads every event of the move | No event carries a team label or a field value | AC-27 rule 6 | `api/tests/test_live_access_change.py::test_team_change` | Not run |

### AT-88 Subscription closure on access loss

Parent: C / P. Increment 2 part: membership removal, downgrade, suspension and the remaining route (packet 028).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-88.1 | C (AC-27) | LIVE, a user subscribed to a restricted project board through one team | An administrator removes the membership | The server closes the subscription | AC-27, D-02 | `api/tests/test_live_access_change.py::test_membership_removal_closes` | Not run |
| AT-88.2 | C (AC-27) | LIVE, the same | An administrator downgrades the user to Portfolio viewer | The server closes the subscription | AC-27 | Gap. Partial: `api/tests/test_live_access_change.py::test_downgrade_closes` uses an organisation-visible board, not a restricted one | Not run |
| AT-88.3 | C (AC-27) | LIVE, the same | An administrator suspends the user | The server closes the connection | AC-27, OPS-02 | Gap. Partial: `api/tests/test_live_access_change.py::test_suspension_closes_connection` uses an organisation-visible board, not a restricted one | Not run |
| AT-88.4 | P (the 5-second value of AC-27) | LIVE, the case of AT-88.1 | Measures the time from the commit to the closure | The closure comes within 5 seconds | AC-27 | `api/tests/test_live_access_change.py::test_membership_removal_closes` | Not run |
| AT-88.8 | P (the 5-second value of AC-27) | LIVE, the case of AT-88.2 | Measures the time from the commit to the closure | The closure comes within 5 seconds | AC-27 | Gap. Partial: `api/tests/test_live_access_change.py::test_downgrade_closes` uses an organisation-visible board | Not run |
| AT-88.9 | P (the 5-second value of AC-27) | LIVE, the case of AT-88.3 | Measures the time from the commit to the closure | The closure comes within 5 seconds | AC-27, OPS-02 | Gap. Partial: `api/tests/test_live_session_end.py::test_suspension_closes` uses no board subscription | Not run |
| AT-88.5 | C (AC-27, N-001) | LIVE, a revocation commits before the hand-off | Reads the frames after the commit | No frame checked under the old authority arrives | AC-27 rules 5 and 18 | `api/tests/test_live_at102.py::test_point1_revocation_first` | Not run |
| AT-88.6 | C (AC-27) | LIVE and WEB, after a closure | Reads the screen | The client shows a non-disclosing message | AC-27, AC-29 | Packet 029 | Not run |
| AT-88.7 | C (AC-27, AT-15) | LIVE, a user with two routes | Removes one route | The subscription stays open | AC-27, D-02 | `api/tests/test_live_access_change.py::test_remaining_route_keeps` | Not run |

### AT-89 Live connection and session deadlines

Parent: C. Increment 2 part: all (spec 025, packet 027).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-89.1 | C (AC-27, SES-01, RT-05) | LIVE, heartbeats continue | The session reaches its idle deadline | The server closes the connection at the deadline | AC-27, SES-01, RT-05 | `api/tests/test_live_deadlines.py::test_idle_deadline` | Not run |
| AT-89.2 | C (AC-27, SES-01, RT-05) | LIVE, event frames continue | The session reaches its idle deadline | The server closes the connection at the deadline | AC-27, SES-01, RT-05 | Gap | Not run |
| AT-89.3 | C (AC-27, SES-01) | LIVE | The session reaches its absolute deadline | The server closes the connection | AC-27, SES-01 | `api/tests/test_live_deadlines.py::test_absolute_deadline` | Not run |
| AT-89.6 | C (AC-27, SES-01) | LIVE, event frames continue | The session reaches its absolute deadline | The server closes the connection at the deadline | AC-27, SES-01 | Gap | Not run |
| AT-89.4 | C (AC-27, SES-01) | LIVE | The user signs out locally | The server closes the connection | AC-27, SES-01 | `api/tests/test_live_session_end.py::test_sign_out_closes` | Not run |
| AT-89.7 | C (AC-27, SES-01) | LIVE, an event frame waits for its hand-off | The user signs out locally | The server closes the connection with `session_ended` | AC-27, SES-01 | `api/tests/test_live_at102.py::test_sign_out_first_stops_frame` | Not run |
| AT-89.5 | C (AC-27, OPS-02) | LIVE | An administrator suspends the user | The server closes the connection | AC-27, OPS-02 | `api/tests/test_live_session_end.py::test_suspension_closes` | Not run |
| AT-89.8 | C (AC-27, OPS-02) | LIVE, event frames continue | An administrator suspends the user | The server closes the connection | AC-27, OPS-02 | Gap | Not run |

### AT-90 No replay after access loss

Parent: C. Increment 2 part: the server part (packet 028) and the client part (packet 029).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-90.1 | C (AC-27, RT-07) | LIVE, a client disconnects and loses access to a project | Reconnects | The server replays no event | AC-27, RT-07 | `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` | Not run |
| AT-90.2 | C (AC-27) | LIVE, the same | Subscribes again to the lost view | The answer is the non-disclosing not-found answer | AC-27, POL-01 | `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` | Not run |
| AT-90.5 | C (AC-27, RT-07) | ACC, the case of AT-90.1 | Reads the lost board through the API | The answer is the 404 not-found answer | AC-27, RT-07, POL-01 | `api/tests/test_live_subscribe.py::test_no_replay_after_access_loss` | Not run |
| AT-90.3 | C (RT-07) | LIVE and WEB, the same | Reconnects | The client refetches its open views | RT-07 | Packet 029 | Not run |
| AT-90.4 | C (AC-29) | LIVE and WEB, the same | Reads the views after the refetch | No data of that project shows | AC-29 | Packet 029 | Not run |

### AT-92 Reorder denial and restricted-board reorder

Parent: C / P. Increment 2 part: the viewer and project-board parts (R-005, DEC-45.15).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-92.1 | C (AC-08, AC-02) | ACC, a Portfolio viewer who knows the IDs | Sends Move to top directly | The request is denied | AC-08, AC-02, DEC-23 | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` | Not run |
| AT-92.9 | C (AC-08, AC-02) | ACC, a Portfolio viewer who knows the IDs | Sends Move to top directly | No order changes | AC-08, AC-02, DEC-23 | `api/tests/test_task_reorder_api.py::test_viewer_reorder_is_not_found` | Not run |
| AT-92.2 | C (AC-08, AC-02) | The same | Sends Move to bottom, Move up and Move down directly | Each request is denied | AC-08, AC-02 | `api/tests/test_live_at92.py::test_viewer_reorder_moves` | Not run |
| AT-92.10 | C (AC-08, AC-02) | The same | Sends Move to bottom, Move up and Move down directly | No order changes | AC-08, AC-02 | `api/tests/test_live_at92.py::test_viewer_reorder_moves` | Not run |
| AT-92.3 | C (AC-08, AC-02) | The same | Sends a column move directly | The request is denied | AC-08, AC-02 | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` | Not run |
| AT-92.11 | C (AC-08, AC-02) | The same | Sends a column move directly | The card does not move | AC-08, AC-02 | `api/tests/test_task_move_api.py::test_viewer_move_is_not_found` | Not run |
| AT-92.4 | C (AC-08) | ACC, a granted Contributor and a restricted project | Reorders cards on the project board | The reorder succeeds | AC-08, AC-18 | `api/tests/test_task_reorder_api.py::test_who_reorders` | Not run |
| AT-92.5 | C (AC-27) | LIVE, a Contributor without access to the project | Watches while a granted user reorders | The Contributor receives no reorder frame | AC-27, DEC-45.15 | `api/tests/test_live_frames.py::test_reorder_frame_and_hidden_reorder` | Not run |
| AT-92.6 | C (AC-18, AC-02) | ACC, the same Contributor | Reloads after the reorder | The order in the answer does not change | AC-18, AC-02 | `api/tests/test_live_at92.py::test_ungranted_reads_unchanged` | Not run |
| AT-92.12 | C (AC-18, AC-02) | ACC, the same Contributor | Reloads after the reorder | The answer holds no hidden card, position or count | AC-18, AC-02 | Gap. Partial: `api/tests/test_live_at92.py::test_ungranted_reads_unchanged` compares two reads, but does not assert that hidden cards, positions or counts are absent | Not run |
| AT-92.13 | C (AC-27, DEC-45.15) | LIVE, a Contributor without access to a restricted project | Subscribes to its project board directly | The subscription is denied with the answer for a missing record | AC-27, AC-18, DEC-45.15 | `api/tests/test_live_subscribe.py::test_denial_is_not_found` (the `contributor` and `board(PRIVATE)` case) | Not run |
| AT-92.7 | C (R-005, DEC-45.15) | LIVE, a reorder | Reads the reorder frame and every answer | No frame or answer holds a rank value | AC-27, DEC-45.15 | `api/tests/test_live_frames.py::test_reorder_frame_and_hidden_reorder`, `api/tests/test_demo_slice.py::test_no_rank_in_any_response` | Not run |
| AT-92.8 | P (section 2.6, note 12) | ACC, a project board reorder that names a hidden neighbour | Sends the reorder | The answer is the same as for a missing neighbour | AC-08 note 12 | Gap | Not run |

### AT-100 No client sequence on live frames

Parent: C. Increment 2 part: the project-board and task-page runs (R-001, DEC-45.15, packet 028).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-100.1 | C (AC-27 rule 14) | LIVE, a project-board and a task-page watcher of P who cannot read R. Two runs, the second with 50 changes to R tasks | The watchers disconnect and reconnect in both runs | The watchers receive the same frames in both runs | AC-27 rule 14 | `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` | Not run |
| AT-100.2 | C (AC-27 rule 14) | The same | The watchers refetch after the reconnect | The refetches return the same data in both runs | AC-27 rule 14 | `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` | Not run |
| AT-100.3 | C (AC-27 rule 6) | The same | Reads every frame | No frame carries a sequence, a resume token, a count, a field value or the disclosure revision | AC-27 rules 6 and 14 | `api/tests/test_live_at100.py::test_hidden_changes_are_invisible` | Not run |

### AT-102 Revocation during hand-off

Parent: C / P. Increment 2 part: the three points with membership removal (packet 028). Main has no grant route, so a membership removal takes the place of the grant removal (test plan 028).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-102.1 | C (AC-27 rules 5 and 18) | LIVE, a revocation commits after the first access check and before the hand-off | Reads the frames after the commit | No event under the old authority is handed over | AC-27 rules 5, 18 and 24 | Gap. Partial: `api/tests/test_live_at102.py::test_point1_revocation_first` holds the hand-off before the first access check, not after it | Not run |
| AT-102.2 | C (AC-27 rules 5 and 18) | LIVE, the hand-off comes before the commit | Reads the frames | Only the frame handed over before the commit arrives | AC-27 rules 5 and 18 | `api/tests/test_live_at102.py::test_point1_hand_off_first` | Not run |
| AT-102.3 | C (AC-27 rule 18) | LIVE, the revocation commits while events are queued | Reads the frames after the commit | No queued event under the old authority is handed over | AC-27 rule 18 | `api/tests/test_live_at102.py::test_point2_queued_events` | Not run |
| AT-102.11 | C (AC-27 rule 18) | LIVE, frames queued under the revision before the commit | The revocation commits | No queued frame leaves on the strength of its earlier revision | AC-27 rule 18 | Gap. Partial: `api/tests/test_live_at102.py::test_point2_queued_events` implies it, but does not isolate the revision | Not run |
| AT-102.4 | C (AC-27 rule 24) | LIVE, the revocation commits while the fan-out is stopped | Reads the frames after the commit | No event under the old authority is handed over | AC-27 rule 24 | Gap. Partial: `api/tests/test_live_at102.py::test_point3_fan_out_stopped` creates no event while the fan-out is stopped | Not run |
| AT-102.5 | C (AC-27) | LIVE, a sign-out commits first while read access stays | Reads the frames | The frame is not handed over | AC-27, SES-01 | `api/tests/test_live_at102.py::test_sign_out_first_stops_frame` | Not run |
| AT-102.6 | C (AC-27) | LIVE, the hand-off starts first | The sign-out runs | The sign-out waits for the hand-off | AC-27, SES-01 | `api/tests/test_live_at102.py::test_hand_off_first_sign_out_waits` | Not run |
| AT-102.7 | P (the 5-second closure deadline) | LIVE, a membership removal commits while the access examination stalls | Measures the time from the commit to the closure | The closure comes within 5 seconds | AC-27 | `api/tests/test_live_watch_order.py::test_stalled_examination_closes_within_deadline` | Not run |
| AT-102.8 | P (the 5-second closure deadline) | LIVE, the revocation of AT-102.1 (point 1) | Measures the time from the commit to the closure | The closure comes within 5 seconds | AC-27 | Gap. Partial: `api/tests/test_live_at102.py::test_point1_revocation_first` holds the hand-off before the first access check | Not run |
| AT-102.9 | P (the 5-second closure deadline) | LIVE, the revocation of AT-102.3 (point 2, events queued) | Measures the time from the commit to the closure | The closure comes within 5 seconds | AC-27 | `api/tests/test_live_at102.py::test_point2_queued_events` | Not run |
| AT-102.10 | P (the 5-second closure deadline) | LIVE, the revocation of AT-102.4 (point 3, fan-out stopped) | Measures the time from the commit to the closure | The closure comes within 5 seconds | AC-27 | `api/tests/test_live_at102.py::test_point3_fan_out_stopped` | Not run |

### AT-105 Project-link attach and visibility confirmation

Parent: C. Increment 2 part: all except comments (R-008, DEC-37.8, DEC-47.1, packet 043).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-105.1 | C (AC-15, AC-17, section 2.1) | ACC, an operational task of team X and the owner of P who is not a member of X | Attaches the task to P through the link endpoint | The request gets the answer for a missing task | AC-15, AC-17, DEC-37.8 | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` | Not run |
| AT-105.2 | C (AC-15, AC-17, section 2.1) | ACC, the same | Attaches the task through a general task update | The request gets the answer for a missing task | AC-15, AC-17, DEC-37.8 | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` | Not run |
| AT-105.3 | C (AC-15) | ACC, the same task | An administrator attaches the task to P | The change succeeds | AC-15 | `api/tests/test_project_link_denials.py::test_at105_owner_not_member` | Not run |
| AT-105.4 | C (AC-15, section 2.1) | ACC and WEB, the owner of restricted project A and organisation-visible project B | Starts a move of a task from A to B | The confirmation shows the description that becomes visible to readers of B | AC-15, section 2.1 | `api/tests/test_project_link_options.py::test_restricted_to_organisation_choice`, `web/src/TaskProjectLink.test.tsx` "the confirmation shows what becomes visible" | Not run |

### AT-106 Write authority under concurrent revocation

Parent: C (AC-28, DEC-37.3). Increment 2 part: the project-link move (DEC-47.2, packet 043).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-106.1 | C (AC-28) | ACC, controlled pauses, a project-link move and a downgrade to Portfolio viewer | The downgrade commits first | The move is rejected | AC-28, DEC-29.4 | `api/tests/test_project_link_access.py::test_at106_downgrade` | Not run |
| AT-106.10 | C (AC-28) | ACC, controlled pauses, a project-link move and a downgrade to Portfolio viewer | The downgrade commits first | Nothing of the move commits | AC-28, DEC-29.4 | `api/tests/test_project_link_access.py::test_at106_downgrade` | Not run |
| AT-106.2 | C (AC-28) | ACC, the same | The move commits first | The move stays committed | AC-28 | `api/tests/test_project_link_access.py::test_at106_downgrade` | Not run |
| AT-106.3 | C (AC-28) | ACC, after AT-106.2 | The user sends the next request | The request is denied | AC-28 | `api/tests/test_project_link_access.py::test_at106_downgrade` | Not run |
| AT-106.4 | C (AC-28) | ACC, controlled pauses, a project-link move and an owner transfer | The transfer commits first | The move is rejected | AC-28 | `api/tests/test_project_link_access.py::test_at106_owner_transfer` | Not run |
| AT-106.11 | C (AC-28) | ACC, controlled pauses, a project-link move and an owner transfer | The transfer commits first | Nothing of the move commits | AC-28 | `api/tests/test_project_link_access.py::test_at106_owner_transfer` | Not run |
| AT-106.5 | C (AC-28) | ACC, the same | The move commits first | The move stays committed | AC-28 | `api/tests/test_project_link_access.py::test_at106_owner_transfer` | Not run |
| AT-106.6 | C (AC-28) | ACC, after AT-106.5 | The former owner sends the next owner-only request | The request is denied | AC-28 | `api/tests/test_project_link_access.py::test_at106_owner_transfer` | Not run |
| AT-106.7 | C (AC-28) | ACC, controlled pauses, a project-link move by the owner and the removal of the Platform team grant to Research | The grant removal commits first | The move is rejected | AC-28 | Gap, pending Q6. Contradicting: `api/tests/test_project_link_access.py::test_at106_grant_removal` asserts that the move commits in this order. It is supplementary evidence for the commit order and the read denial (AT-106.9) only | Not run |
| AT-106.12 | C (AC-28) | ACC, controlled pauses, a project-link move by the owner and the removal of the Platform team grant to Research | The grant removal commits first | Nothing of the move commits | AC-28 | Gap, pending Q6. Contradicting: `api/tests/test_project_link_access.py::test_at106_grant_removal` asserts that the move commits in this order. It is supplementary evidence for the commit order and the read denial (AT-106.9) only | Not run |
| AT-106.8 | C (AC-28) | ACC, the same | The move commits first | The move commits | AC-28 | `api/tests/test_project_link_access.py::test_at106_grant_removal` | Not run |
| AT-106.9 | C (AC-28) | ACC, after AT-106.7 or AT-106.8, a second task that stayed in Research | The former grantee, a Platform member, reads that task | The read gets 404 | AC-28 | `api/tests/test_project_link_access.py::test_at106_grant_removal` | Not run |

Main has no grant route. AT-106.7 and AT-106.12 keep the outcome of 03 AT-106: the move is rejected, and nothing of it commits. `test_at106_grant_removal` (packet 043) asserts that the move commits in this order. So it contradicts these two cases, and they are gaps pending Q6. The test is supplementary evidence for the commit order and the read denial of AT-106.9 only. `test_at106_membership_removal` is additional evidence.

### AT-107 Client purge on partial access loss

Parent: C. Increment 2 part (R-014, DEC-37.11, DEC-45.15): the purge on `subscription.closed` after a membership removal, the drag cancel and the editor purge (packet 029).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-107.1 | C (AC-29, DEC-37.3) | LIVE and WEB, a Contributor with two tabs on the project board of R through one team | An administrator removes the membership | The control names only the affected view | AC-29, AC-27 | `api/tests/test_live_access_change.py::test_membership_removal_closes` (server). Packet 029 (client) | Not run |
| AT-107.6 | C (AC-29, DEC-37.3) | LIVE and WEB, a Contributor with two tabs on the project board of R through one team | An administrator removes the membership | The control carries no disclosure revision | AC-29, AC-27 | `api/tests/test_live_access_change.py::test_membership_removal_closes` (server). Packet 029 (client) | Not run |
| AT-107.8 | C (AC-29, DEC-37.3) | LIVE, two connections of one user on the project board of R | An administrator removes the membership | Each connection receives the purge control | AC-29, AC-27 | Gap. Partial: `api/tests/test_live_access_change.py::test_membership_removal_closes` uses one connection | Not run |
| AT-107.2 | C (AC-29) | The same | Both tabs handle the control | Both tabs remove every R card and value from views, caches and stored query data | AC-29 | Packet 029 | Not run |
| AT-107.9 | C (AC-29, DEC-37.3) | LIVE and WEB, the case of AT-107.1 | Both tabs handle the control | Both tabs refetch their open views | AC-29 | Packet 029 | Not run |
| AT-107.3 | C (AC-29) | The same, with a drag in progress on an R task | Both tabs handle the control | The drag is cancelled | AC-29 | Packet 029 | Not run |
| AT-107.4 | C (AC-29) | The same, with an editor open on another R task | Both tabs handle the control | The editor shows no R data | AC-29 | Packet 029 | Not run |
| AT-107.5 | C (AC-29) | LIVE, a user with no affected view open | An access change that leaves every view readable commits | The user receives no purge control | AC-29 | `api/tests/test_live_access_change.py::test_no_refetch_without_difference` | Not run |
| AT-107.7 | C (AC-29, DEC-45.15) | WEB, a tab that shows R cards, with a stubbed live connection | The connection delivers `view.refetch` for the open view | After the refetch, the view holds no R card or value | AC-29, AC-27, DEC-45.15 | Packet 029 | Not run |

### AT-108 Browser state after sign-out and account switch

Parent: C (AC-29). Increment 2 part: all browser cases (N-017, DEC-37.13).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-108.1 | C (AC-29) | E2E, user A with two tabs | A signs out in one tab | Tab one clears the signed-in state before it renders | AC-29, DEC-29.5 | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" | Not run |
| AT-108.14 | C (AC-29) | E2E, after AT-108.1 | Tab two gets the focus | Tab two clears its session storage | AC-29, DEC-29.5 | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" | Not run |
| AT-108.16 | C (AC-29) | E2E, after AT-108.1 | Tab two gets the focus | Tab two shows the signed-out view | AC-29, DEC-29.5 | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" | Not run |
| AT-108.17 | C (AC-29) | E2E, after AT-108.1 | Tab two gets the focus | Tab two holds no board return state of A | AC-29, DEC-29.5 | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" | Not run |
| AT-108.18 | C (AC-29) | E2E, after AT-108.1, before tab two gets the focus | Reads the shared storage of tab two | Local storage and Cache Storage hold no entry of A | AC-29, DEC-29.5 | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" | Not run |
| AT-108.19 | C (AC-29) | LIVE and E2E, A with two tabs, tab two in the background | A signs out in tab one | The history state of each background tab holds no data of A before its first frame | AC-29, DEC-29.5, PM-23 A | Packet 029 | Not run |
| AT-108.20 | C (AC-29) | LIVE and E2E, A with two tabs, tab two in the background | A signs out in tab one | No cached page or Cache Storage entry of A reaches a frame of a background tab | AC-29, PM-23 A | Packet 029 | Not run |
| AT-108.21 | C (AC-29) | LIVE and E2E, A with two tabs in the background (account switch) | B signs in in a third tab | The history state of each background tab holds no data of A before its first frame | AC-29, DEC-29.5, PM-23 A | Packet 029 | Not run |
| AT-108.22 | C (AC-29) | LIVE and E2E, A with two tabs in the background (account switch) | B signs in in a third tab | No cached page or Cache Storage entry of A reaches a frame of a background tab | AC-29, PM-23 A | Packet 029 | Not run |
| AT-108.23 | C (AC-29) | LIVE and E2E, A with two tabs in the background (account switch) | B signs in in a third tab | No frame of a background tab shows stored query data of A | AC-29, PM-23 A | Packet 029 | Not run |
| AT-108.24 | C (AC-29, DEC-37.3) | LIVE and E2E, A with two tabs and a short idle limit (session expiry) | The session expires | The history state of each background tab holds no data of A before its first frame | AC-29, DEC-29.5, PM-23 A | Packet 029 | Not run |
| AT-108.25 | C (AC-29, DEC-37.3) | LIVE and E2E, A with two tabs and a short idle limit (session expiry) | The session expires | No cached page or Cache Storage entry of A reaches a frame of a background tab | AC-29, PM-23 A | Packet 029 | Not run |
| AT-108.26 | C (AC-29, DEC-37.3) | LIVE and E2E, A with two tabs and a short idle limit (session expiry) | The session expires | No frame of a background tab shows stored query data of A | AC-29, PM-23 A | Packet 029 | Not run |
| AT-108.35 | C (AC-29) | LIVE and E2E, A with two tabs, tab two in the background | A signs out in tab one | Each background tab clears its cached pages before it renders anything | AC-29, DEC-29.5 | Gap. Contradicting: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" observes that tab two keeps its session storage until its focus | Not run |
| AT-108.36 | C (AC-29) | LIVE and E2E, A with two tabs, tab two in the background | A signs out in tab one | Each background tab clears its stored query data before it renders anything | AC-29, DEC-29.5 | Gap. Contradicting: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" observes that tab two keeps its session storage until its focus | Not run |
| AT-108.37 | C (AC-29) | LIVE and E2E, A with two tabs in the background (account switch) | B signs in in a third tab | Each background tab clears its cached pages before it renders anything | AC-29, DEC-29.5 | Gap. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" accepts the focus frame of tabs one and two | Not run |
| AT-108.38 | C (AC-29) | LIVE and E2E, A with two tabs in the background (account switch) | B signs in in a third tab | Each background tab clears its stored query data before it renders anything | AC-29, DEC-29.5 | Gap. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" accepts the focus frame of tabs one and two | Not run |
| AT-108.39 | C (AC-29, DEC-37.3) | LIVE and E2E, A with two tabs and a short idle limit (session expiry) | The session expires | Each background tab clears its cached pages before it renders anything | AC-29, DEC-29.5 | Gap. Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" accepts the focus frame of tabs one and two | Not run |
| AT-108.40 | C (AC-29, DEC-37.3) | LIVE and E2E, A with two tabs and a short idle limit (session expiry) | The session expires | Each background tab clears its stored query data before it renders anything | AC-29, DEC-29.5 | Gap. Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" accepts the focus frame of tabs one and two | Not run |
| AT-108.15 | C (AC-29) | LIVE and E2E, after AT-108.1, before tab two gets the focus | Tab two renders before its session check | No frame of tab two shows data of A | AC-29, PM-23 A | Packet 029 | Not run |
| AT-108.2 | C (AC-29) | E2E, B signs in after A signed out | B uses Back and Forward | No data of A shows | AC-29 | `e2e/tests/at108-back-forward.spec.ts` "Back and Forward after sign-out, and for the next user, show no data of A (AT-108)" | Not run |
| AT-108.3 | C (AC-29) | E2E, the same | B opens a tab restored from the back-forward cache | No data of A shows | AC-29 | `e2e/tests/at108-restored-tab.spec.ts` "a tab restored from the back-forward cache shows no data of A (AT-108)" | Not run |
| AT-108.4 | C (AC-29) | WEB, a suspended tab resumes and finds user B | Renders | Only the fresh screen of B shows | AC-29 | `web/src/App.test.tsx` "a resumed tab that finds another user shows only the fresh screen of that user" | Not run |
| AT-108.31 | C (AC-29) | WEB, a suspended tab resumes and finds no session | Renders | The sign-in link shows | AC-29 | `web/src/App.test.tsx` "a resumed tab that finds no session shows the sign-in link and empty storage" | Not run |
| AT-108.34 | C (AC-29) | WEB, a suspended tab resumes and finds no session | Renders | The browser storage is empty | AC-29 | `web/src/App.test.tsx` "a resumed tab that finds no session shows the sign-in link and empty storage" | Not run |
| AT-108.32 | C (AC-29) | E2E, B signs in after A signed out | Reads the storage at the first view of B | No seeded entry of A remains | AC-29 | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" | Not run |
| AT-108.33 | C (AC-29) | E2E, A signed in, then B signs in in a new tab | Reads the shared storage | No entry of A remains | AC-29 | Gap. Accepted for now by PM-34 A (test plan 034, Known gaps) | Not run |
| AT-108.5 | C (AC-29, DEC-29.5) | E2E, each case | Reads every URL and history entry | No URL or history entry holds a name, title or field value | DEC-29.5 | `e2e/tests/at108-back-forward.spec.ts` "Back and Forward after sign-out, and for the next user, show no data of A (AT-108)" | Not run |
| AT-108.6 | C (AC-29) | E2E, every AT-108 case | Reads the headers of every `/api/v1/` answer | Each answer carries `Cache-Control: no-store` | AC-29 | `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" (the API caching record) | Not run |
| AT-108.7 | C (AC-29) | E2E, A signed in | Switches to account B in the same browser | No data of A shows | AC-29 | Packet 029. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" accepts the focus frame of tabs one and two | Not run |
| AT-108.27 | C (AC-29) | E2E, after the switch to B | B uses Back and Forward in tab one | No data of A shows | AC-29 | Packet 029. Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" accepts the focus frame | Not run |
| AT-108.28 | C (AC-29) | E2E, after the switch to B | Tab three restores the board of A from the back-forward cache | No frame shows data of A | AC-29 | `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" | Not run |
| AT-108.8 | C (AC-29, DEC-37.3) | E2E, a short idle limit | The session expires | No signed-in data shows | AC-29 | Packet 029. Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" accepts the focus frame of tabs one and two | Not run |
| AT-108.13 | C (AC-29, DEC-37.3) | E2E, a short idle limit | The session expires | The next action signs in again | AC-29 | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" | Not run |
| AT-108.29 | C (AC-29, DEC-37.3) | E2E, B signed in after the expiry | B uses Back and Forward | No data of A shows | AC-29 | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" | Not run |
| AT-108.30 | C (AC-29, DEC-37.3) | E2E, B signed in after the expiry | Tab three restores the task page of A from the back-forward cache | No frame shows data of A | AC-29 | `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" | Not run |
| AT-108.9 | C (AC-29) | E2E, a screen 401 and a `/me` 401, in both orders | The page handles the 401 | The purge clears the same state in both orders | AC-29 | `e2e/tests/at108-screen-signed-out.spec.ts` "a screen 401 and the /me 401 purge the same state: ${order.name} (AT-108)" | Not run |
| AT-108.10 | C (AC-29, DEC-29.5) | WEB, a stored column choice of A | A cold start runs as B | B does not get the stored choice of A | AC-29, KX-09 | `web/src/BoardNarrowAccount.test.tsx` "a cold start as account B does not get the stored choice of account A" | Not run |
| AT-108.11 | C (AC-29) | WEB, stored column choices of A | A cold start runs as B on the project list | Every stored choice of A is removed | AC-29 | `web/src/BoardNarrowAccount.test.tsx` "a cold start as account B on the project list removes every choice of account A" | Not run |
| AT-108.12 | C (AC-29) | LIVE and WEB, A with two tabs and live connections | A signs out in one tab | No queued refetch runs after the session ends | AC-29, RT-07 | Packet 029 | Not run |

### AT-110 Administrator bootstrap

Parent: C / P. Increment 2 part: the bootstrap command (spec 038).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-110.1 | C (section 2.7, AC-01) | IDENTITY, a new installation with no administrator | The first person signs in | The person is a Portfolio viewer only | AC-01, section 2.7 | `api/tests/test_operator.py::test_first_sign_in_without_admin_is_viewer` | Not run |
| AT-110.2 | C (section 2.7) | IDENTITY | The operator runs the bootstrap command with the issuer and subject of a person | The person is an administrator | Section 2.7, AC-16 | `api/tests/test_operator.py::test_bootstrap_creates_administrator` | Not run |
| AT-110.3 | C (section 2.7) | IDENTITY, after AT-110.2 | Reads the administrator audit | The audit records the run | Section 2.7 | `api/tests/test_operator.py::test_bootstrap_creates_administrator` | Not run |
| AT-110.4 | C (section 2.7) | IDENTITY, after AT-110.2 | The operator runs the command again | No second profile is created | Section 2.7 | `api/tests/test_operator.py::test_bootstrap_rerun_changes_nothing` | Not run |
| AT-110.5 | C (section 2.7) | IDENTITY, after AT-110.2, with a second profile | The operator runs the command again | The second profile does not change | Section 2.7 | Gap | Not run |
| AT-110.6 | P (AT-110 P part) | IDENTITY | The operator runs the command with an issuer other than the configured issuer | The command is rejected | Section 2.7, ID-01 | `api/tests/test_operator.py::test_bootstrap_refuses_other_issuer` | Not run |

### AT-111 Last-administrator recovery

Parent: C / P. Increment 2 part: suspension, the refused downgrade and the recovery command (spec 018, DEC-41.2).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-111.1 | C (AC-16) | ACC, administrators A and B | A suspends B | The suspension succeeds at once, with no transfer step | AC-16, section 2.7 | `api/tests/test_users_api.py::test_suspend_administrators` | Not run |
| AT-111.2 | C (DEC-41.2) | ACC, after AT-111.1 | A tries to downgrade their own role | The service refuses with `409 last_administrator` | AC-16, DEC-41.2 | `api/tests/test_users_api.py::test_suspended_administrator_does_not_count` | Not run |
| AT-111.3 | C (section 2.7) | IDENTITY, no enabled administrator | A new person signs in for the first time | The person is a Portfolio viewer only | AC-01, section 2.7 | `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended` | Not run |
| AT-111.4 | P (AT-111 P part) | IDENTITY, the suspended profile of B | The operator runs the command for B | The command refuses the profile | Section 2.7 | `api/tests/test_operator.py::test_bootstrap_refuses_suspended_profile` | Not run |
| AT-111.5 | C (section 2.7) | IDENTITY, no enabled administrator | The operator runs the command for another named person | That person is an administrator | Section 2.7 | `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended` | Not run |
| AT-111.6 | C (section 2.7) | IDENTITY, after AT-111.5 | Reads the administrator audit | The audit records the command run | Section 2.7 | Gap. Partial: `api/tests/test_operator.py::test_bootstrap_creates_administrator` checks the audit of a first bootstrap, not of the recovery run | Not run |
| AT-111.7 | P (AT-111 P part) | ACC, after AT-111.1 | Reads the administrator audit | The audit records the suspension of B | Section 2.7, AC-16 | Gap | Not run |
| AT-111.8 | P (AT-111 P part) | ACC, after AT-111.2 | Reads the administrator audit | The audit records the downgrade of A | Section 2.7, AC-16 | Gap. Pending decision, Q5 | Not run |

## 9. Coverage tables

### 9.1 Parents of the 06 index (planned increment names 2)

| Parent | Basis | Index | Child cases | Count |
|---|---|---|---|---|
| AT-01 | C | 2 | AT-01.1–AT-01.7 | 7 |
| AT-05 | C | 2 | AT-05.1–AT-05.8 | 8 |
| AT-06 | C | 2 (team board in 3) | AT-06.1–AT-06.3 | 3 |
| AT-07 | C | 2 | AT-07.1–AT-07.9 | 9 |
| AT-13 | C | 2 | AT-13.1–AT-13.4 | 4 |
| AT-28 | C | 2 | AT-28.1–AT-28.11 | 11 |
| AT-31 | C / P | 2 (final in 7) | AT-31.1–AT-31.9 | 9 |
| AT-37 | C / P | 2 | AT-37.1–AT-37.11 | 11 |
| AT-62 | C | 2 (team board in 3, project page and archive in 4) | AT-62.1–AT-62.20 | 20 |
| AT-63 | C | 2 | AT-63.1–AT-63.7 | 7 |
| AT-64 | C | 2 (comment notifications in 3) | AT-64.1–AT-64.13 | 13 |
| AT-65 | C | 2 | AT-65.1–AT-65.9 | 9 |
| AT-66 | C | 2 (dashboards in 5) | AT-66.1–AT-66.7 | 7 |
| AT-95 | C | 2 (team board in 3) | AT-95.1–AT-95.14 | 14 |
| AT-96 | C | 2 | AT-96.1–AT-96.13 | 13 |
| AT-97 | C | 2 (custom fields in 3) | AT-97.1–AT-97.13 | 13 |
| AT-98 | C | 2 (risks/issues in 4) | AT-98.1–AT-98.15 | 15 |
| AT-130 | C | 2 (export running in 6, final in 7) | AT-130.1–AT-130.14 | 14 |
| AT-133 | C / P | 2 (export file expiry in 6) | AT-133.1–AT-133.6 | 6 |
| AT-136 | C / P | 2 (final in 7) | AT-136.1–AT-136.29 | 29 |
| AT-137 | C / P | 2 (CSV in 6) | AT-137.1–AT-137.13 | 13 |
| AT-139 | C | 2 (team board in 3) | AT-139.1–AT-139.7 | 7 |
| **Total** | | **22 parents** | | **242** |

### 9.2 Access parents of 03 (rule of section 2.1)

| Parent | Basis | Source that ties a part to Increment 2 | Child cases | Count |
|---|---|---|---|---|
| AT-15 | P | Test plan 008 ("Tasks and comments wait for Increment 2") | AT-15.1–AT-15.7 | 7 |
| AT-16 | C | Specs 024 and 045 | AT-16.1–AT-16.7 | 7 |
| AT-17 | C | DEC-42.2, DEC-47.1, packet 043 | AT-17.1–AT-17.5 | 5 |
| AT-18 | C | DEC-42.2, DEC-47.1, packet 043 | AT-18.1–AT-18.6 | 6 |
| AT-22 | C | Spec 018 (local grant of Contributor). Not in the review record, section 6.2. Refer to Q1 | AT-22.1–AT-22.5 | 5 |
| AT-24 | C / P | Spec 018 | AT-24.1–AT-24.9 | 9 |
| AT-38 | C | Specs 012, 017, 018 and 019 | AT-38.1–AT-38.11 | 11 |
| AT-39 | C / P | Spec 018 | AT-39.1–AT-39.5 | 5 |
| AT-41 | C | Specs 012 and 019 | AT-41.1–AT-41.11 | 11 |
| AT-83 | C | Spec 025, packet 028 | AT-83.1–AT-83.3 | 3 |
| AT-86 | C | DEC-45, build-plan condition 4, packet 028 | AT-86.1–AT-86.3 | 3 |
| AT-88 | C / P | Spec 025, packet 028 | AT-88.1–AT-88.9 | 9 |
| AT-89 | C | Spec 025, packet 027 | AT-89.1–AT-89.8 | 8 |
| AT-90 | C | Spec 025, packets 028 and 029. N-005 (DEC-37.12) | AT-90.1–AT-90.5 | 5 |
| AT-92 | C / P | R-005, DEC-37.12, DEC-45.15 | AT-92.1–AT-92.13 | 13 |
| AT-100 | C | R-001, DEC-37.13, DEC-45.15 | AT-100.1–AT-100.3 | 3 |
| AT-102 | C / P | DEC-37.14, packet 028 | AT-102.1–AT-102.11 | 11 |
| AT-105 | C | R-008, DEC-37.8, DEC-47.1 | AT-105.1–AT-105.4 | 4 |
| AT-106 | C | R-009, DEC-37.9 as revised by DEC-47.2 | AT-106.1–AT-106.12 | 12 |
| AT-107 | C | R-014, DEC-37.11, DEC-45.15 | AT-107.1–AT-107.9 | 9 |
| AT-108 | C | N-017, DEC-37.13 | AT-108.1–AT-108.40 | 40 |
| AT-110 | C / P | Spec 038 | AT-110.1–AT-110.6 | 6 |
| AT-111 | C / P | Spec 018, DEC-41.2 | AT-111.1–AT-111.8 | 8 |
| **Total** | | **23 parents** | | **200** |

Total: 45 parents and 442 child cases. Every case has the state Not run.

### 9.3 Planned evidence by kind

| Kind | Count |
|---|---|
| A test on main | 268 |
| Packet 029 (not on main) | 47 |
| Packet 030 (not on main) | 15 |
| Packet 032 (not on main) | 12 |
| Packet 033 (not on main): 11 measurement cases and 9 manual record cases | 20 |
| Packet 049 (not on main, DEC-47.6) | 8 |
| Gap | 72 |
| **Total** | **442** |

These 10 cases name a test on main and a packet together. The table counts each of them once, under its packet:

- AT-62.10
- AT-63.6
- AT-64.8
- AT-64.10
- AT-139.7
- AT-107.1
- AT-107.6
- AT-108.7
- AT-108.27
- AT-108.8

A tester can check the counts with the commands in `docs/test-plans/050-i2-atomic-catalogue.md`.

## 10. Parts that a later increment or decision covers

These parts give no Increment 2 case. Each row names its later increment and the decision or rule that decides it.

- For a 06 parent, the deciding source is the planned increment column of the 06 index (C, TEST-01) or a DEC.
- For a 03 parent, the 06 index gives no increment. The deciding rule is TEST-01 (C): a case maps to the first increment that delivers its feature. The Increment row of 06, section 2.3, names that increment.

| Parent | Part | Later increment | Source |
|---|---|---|---|
| AT-06 | Team board | 3 | DEC-47.4, 06 index |
| AT-31 | Supported screen sizes and the WCAG 2.2 A and AA evaluation | 7 | DEC-47.7, 06 index |
| AT-31 | Comment journey | 3 | DEC-47.7 |
| AT-62 | Team board | 3 | 06 index |
| AT-62 | Project page and archive | 4 | 06 index |
| AT-62 | The "about 1 second" pass measure | Measured by AT-130 | AT-62 bullet 3 (C, DEC-37.3) |
| AT-64 | Comment notification (A comments on the task) | 3 | 06 index, DEC-42.3 |
| AT-66 | Dashboard and report bullets (no live change, no hint, Refresh) | 5 | 06 index |
| AT-95 | Team board reorder and team board drag | 3 | 06 index |
| AT-97 | Custom field sort options, the CF-15 type orders and the person sort | 3 | 06 index, DEC-24 |
| AT-97 | Team board options (organisation fields only) | 3 | 06 index |
| AT-97 | No custom field sort in reports, dashboards, My tasks and search | 3 (custom fields), 5 (reports) | 06 index, Increment 5 row |
| AT-98 | Risk/issue display IDs (`RI-`) | 4 | 06 index |
| AT-130 | "With an export running" | 6 | DEC-47.5 |
| AT-130 | Final measurement | 7 | 06 index |
| AT-133 | Overdue export file expiry at start-up | 6 | DEC-47.5 |
| AT-136 | Final checklist | 7 | 06 index |
| AT-137 | CSV `task_id` and `task_display_id`, and the viewer denial of `task_display_id` | 6 | 06 index |
| AT-139 | Repeat on a team board | 3 | 06 index |
| AT-15 | Comments | 3 | TEST-01, Increment 3 row (comments) |
| AT-16 | Team board | 3 | TEST-01, Increment 3 row (mixed team boards) |
| AT-18 | Comments persist after a link change | 3 | TEST-01, Increment 3 row (comments) |
| AT-24 | Grant change | 4 | TEST-01, Increment 4 row (grant management) |
| AT-38 | Comments | 3 | TEST-01, Increment 3 row (comments) |
| AT-38 | Archive, progress updates and risks/issues | 4 | TEST-01, Increment 4 row |
| AT-39 | P part: ownership transfer and historical references | 4 | TEST-01, Increment 4 row (owner management) |
| AT-41 | Team board and discussion | 3 | TEST-01, Increment 3 row (team boards, comments) |
| AT-83 | Team board subscription | 3 | Test plan 028, DEC-45.15 |
| AT-83 | Project page subscription succeeds | 4 | TEST-01, 06 index of AT-62 (project page in 4) |
| AT-86 | Team board departure ("task left this board") | 3 | TEST-01, Increment 3 row (mixed team boards) |
| AT-88 | Grant removal | 4 | TEST-01, Increment 4 row (grant management) |
| AT-92 | Team board part | 3 | DEC-45.15 |
| AT-92 | P part on a team board | 3 | DEC-45.15 |
| AT-100 | Team board run | 3 | DEC-45.15 |
| AT-102 | Grant removal at the three points | 4 | TEST-01, Increment 4 row (grant management) |
| AT-105 | Comments in the confirmation | 3 | TEST-01, Increment 3 row (comments) |
| AT-106 | Bulk team change | 3 | DEC-47.2 |
| AT-106 | Owner-only RAG change | 4 | DEC-47.2 |
| AT-107 | Team board part | 3 | DEC-45.15 |
| AT-107 | Grant removal and the viewer project page part | 4 | DEC-45.15 |
| AT-101 | Whole test, with its project-link case and the N-005 reconnect case | Later validation packet after the Increment 3 live team board | DEC-45.15, build-plan condition 3 |
| AT-104 | Whole test | 3 | DEC-45.15 |

### 10.1 Parts that wait for a decision

Each of these parts has a case with the evidence "Gap. Pending decision". No decision places them in a later increment, so they stay in Increment 2. They are an Increment 2 acceptance dependency until David answers.

| Parent | Part | Case | Question |
|---|---|---|---|
| AT-95 | Bullet 5: comments do not change a card's position | AT-95.12 | Q4 |
| AT-95 | Bullet 6: return after a team change (a team board) | AT-95.13 | Q4 |
| AT-95 | Bullet 6: return after a restore | AT-95.14 | Q4 |
| AT-130 | Samples on team boards | AT-130.11 | Q3 |
| AT-130 | Samples on project pages | AT-130.12 | Q3 |
| AT-130 | Samples of changes that affect two boards | AT-130.13 | Q3 |

## 11. Child cases with no planned evidence (gaps)

The catalogue invents no test for these cases. A later packet or a decision closes each one.

| Case | What is missing | Note |
|---|---|---|
| AT-01.3 | The project has a board with four empty columns | Partial: `api/tests/test_board_api.py::test_empty_board_shape` reads a fixture project, not a new one |
| AT-01.7 | The new project is in the combined project list | Partial: `api/tests/test_project_create_api.py::test_contributors_create_projects` creates as an administrator but reads no list |
| AT-07.6 | The task does not change | Partial: `api/tests/test_task_edit_denials.py::test_not_readable` runs the unassign on a task with no assignee |
| AT-07.8 | The edit succeeds | No test and no planned packet |
| AT-15.3 | Two routes to the project of a task, one removed, then a task read and write | Review record, section 7.2 |
| AT-15.6 | The same task stays writable after one route goes | One test can serve AT-15.3 and AT-15.6 |
| AT-22.2 | The memberships are the same as before the promotion | No test and no planned packet |
| AT-22.3 | The read gets 404 | No test and no planned packet |
| AT-22.4 | Each request is denied | Partial: `api/tests/test_admin_denials.py::test_non_administrators_denied` uses a fixture Contributor, not a promoted viewer |
| AT-22.5 | The screen confirms the new role | Partial: `web/src/AdminUsers.test.tsx` changes the role of an administrator, not of a viewer |
| AT-28.1 | The write gets a conflict answer with a reload message | Partial: `api/tests/test_task_edit_api.py::test_stale_revision` asserts the conflict type, not the reload message |
| AT-28.3 | No field of the stale write is committed | Partial: `api/tests/test_task_edit_api.py::test_stale_revision` uses a stale write of one field |
| AT-28.7 | The committed edit is not overwritten by the other write | Partial: `api/tests/test_task_edit_concurrency.py::test_concurrent_edits` reads the answer of the loser, not the stored title |
| AT-37.4 | Each request is rejected | Partial: `api/tests/test_storable_text.py::test_project_text_with_nul` and `api/tests/test_storable_text.py::test_task_text_with_nul` cover the create routes, not a task edit |
| AT-38.7 | A viewer `GET /api/v1/tasks/{id}` on a readable project | `test_same_404` uses a restricted project |
| AT-38.11 | The request gets 404 | No test and no planned packet |
| AT-41.4 | The same request as AT-38.7 | One test can serve both cases |
| AT-65.6 | No presence indicator | Spec 025 gives no packet for it |
| AT-66.2 | Event frames do not change the idle clock | `test_live_traffic_is_not_activity` sends no event frame |
| AT-88.2 | The server closes the subscription | Partial: `api/tests/test_live_access_change.py::test_downgrade_closes` uses an organisation-visible board, not a restricted one |
| AT-88.3 | The server closes the connection | Partial: `api/tests/test_live_access_change.py::test_suspension_closes_connection` uses an organisation-visible board, not a restricted one |
| AT-88.8 | The closure comes within 5 seconds | Partial: `api/tests/test_live_access_change.py::test_downgrade_closes` uses an organisation-visible board |
| AT-88.9 | The closure comes within 5 seconds | Partial: `api/tests/test_live_session_end.py::test_suspension_closes` uses no board subscription |
| AT-89.2 | The idle deadline closes a connection that receives event frames | The deadline tests send heartbeats only |
| AT-89.6 | The server closes the connection at the deadline | No test and no planned packet |
| AT-89.8 | The server closes the connection | No test and no planned packet |
| AT-92.8 | A project board reorder that names a hidden neighbour | `test_unreadable_neighbour_counts_as_left` uses a team board |
| AT-92.12 | The answer holds no hidden card, position or count | Partial: `api/tests/test_live_at92.py::test_ungranted_reads_unchanged` compares two reads, but does not assert that hidden cards, positions or counts are absent |
| AT-95.2 | The card is at the bottom of To Do on every board where it appears | Partial: `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` checks the project board only |
| AT-95.7 | The position does not change | Partial: `api/tests/test_task_assignees_api.py::test_cards_show_assignees` checks the order of two cards on the project board only |
| AT-95.12 | The position does not change | Pending decision, Q4 |
| AT-95.13 | The card is at the bottom of its column on that team board | Pending decision, Q4. Partial: `api/tests/test_task_edit_api.py::test_team_change` checks the bottom of the column on the new team board |
| AT-95.14 | The card is at the bottom of its column on that board | Pending decision, Q4 |
| AT-96.1 | Keyboard activation alone of the four card menu actions | DEC-47, "Not changed by DEC-47" |
| AT-96.5 | The reorder does not conflict with the detail edit | Partial: `api/tests/test_task_reorder_api.py::test_narrow_operation` changes no revision, but runs no detail edit at the same time |
| AT-96.11 | The last write sets the final position | Partial: `api/tests/test_task_reorder_api.py::test_concurrent_reorders_both_succeed` accepts either final order |
| AT-97.1 | The options are manual order (default), task ID, title, time in the current column and last updated | Partial: `api/tests/test_board_sort_api.py::test_sort_options` sorts by each option, but does not read the list of options |
| AT-97.11 | The manual order shows | Partial: `api/tests/test_board_sort_api.py::test_default_and_cleared_sort` reads the board without a sort as another user |
| AT-98.11 | The project display IDs are unique | Partial: `api/tests/test_access_migration.py::test_project_defaults_and_display_numbers` inserts projects with SQL, not through the API |
| AT-98.13 | The project display numbers increase in creation order | Partial: `api/tests/test_access_migration.py::test_project_defaults_and_display_numbers` inserts projects with SQL, not through the API |
| AT-102.1 | No event under the old authority is handed over | Partial: `api/tests/test_live_at102.py::test_point1_revocation_first` holds the hand-off before the first access check, not after it |
| AT-102.4 | No event under the old authority is handed over | Partial: `api/tests/test_live_at102.py::test_point3_fan_out_stopped` creates no event while the fan-out is stopped |
| AT-102.8 | The closure comes within 5 seconds | Partial: `api/tests/test_live_at102.py::test_point1_revocation_first` holds the hand-off before the first access check |
| AT-102.11 | No queued frame leaves on the strength of its earlier revision | Partial: `api/tests/test_live_at102.py::test_point2_queued_events` implies it, but does not isolate the revision |
| AT-106.7 | The move is rejected | Pending Q6. Contradicting: `api/tests/test_project_link_access.py::test_at106_grant_removal` asserts that the move commits in this order. It is supplementary evidence for the commit order and the read denial (AT-106.9) only |
| AT-106.12 | Nothing of the move commits | Pending Q6. Contradicting: `api/tests/test_project_link_access.py::test_at106_grant_removal` asserts that the move commits in this order. It is supplementary evidence for the commit order and the read denial (AT-106.9) only |
| AT-107.8 | Each connection receives the purge control | Partial: `api/tests/test_live_access_change.py::test_membership_removal_closes` uses one connection |
| AT-108.33 | No entry of A remains | Accepted for now by PM-34 A (test plan 034, Known gaps) |
| AT-108.35 | Each background tab clears its cached pages before it renders anything | Contradicting: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" observes that tab two keeps its session storage until its focus |
| AT-108.36 | Each background tab clears its stored query data before it renders anything | Contradicting: `e2e/tests/at108-two-tabs.spec.ts` "sign-out in one tab clears the signed-in state in both tabs (AT-108)" observes that tab two keeps its session storage until its focus |
| AT-108.37 | Each background tab clears its cached pages before it renders anything | Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" accepts the focus frame of tabs one and two |
| AT-108.38 | Each background tab clears its stored query data before it renders anything | Partial: `e2e/tests/at108-account-switch.spec.ts` "an account switch in the same browser shows none of the data of A (AT-108)" accepts the focus frame of tabs one and two |
| AT-108.39 | Each background tab clears its cached pages before it renders anything | Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" accepts the focus frame of tabs one and two |
| AT-108.40 | Each background tab clears its stored query data before it renders anything | Partial: `e2e/tests/at108-session-expiry.spec.ts` "an expired session shows no signed-in data, and the next action signs in again (AT-108)" accepts the focus frame of tabs one and two |
| AT-110.5 | A rerun with a second profile | Review record, section 6.2 |
| AT-111.6 | The audit records the command run | Partial: `api/tests/test_operator.py::test_bootstrap_creates_administrator` checks the audit of a first bootstrap, not of the recovery run |
| AT-111.7 | The audit of an administrator suspension | Review record, section 6.2 |
| AT-111.8 | The audit records the downgrade of A | Pending decision, Q5 |
| AT-130.11 | The sample holds team board changes | Pending decision, Q3 |
| AT-130.12 | The sample holds project page changes | Pending decision, Q3 |
| AT-130.13 | The sample holds changes that affect two boards | Pending decision, Q3 |
| AT-133.2 | The catch-up runs again every hour | Partial: `api/tests/test_outbox_purge.py::test_timer_runs_at_start_and_repeats` proves the repeat with a short interval, not the one-hour period |
| AT-133.4 | The session purge timer runs | Partial: `api/tests/test_session_purge.py::test_timer_runs_session_purge` calls the purge directly, and `api/tests/test_live_runtime.py::test_lifespan_runs_live_tasks` proves the start-up through the outbox only |
| AT-133.6 | The session purge runs again | Partial: `api/tests/test_session_purge.py::test_timer_runs_session_purge` shows a repeat only |
| AT-136.2 | A visible pending indicator shows on the board | Partial: `web/src/Board.test.tsx` "nothing moves on screen before the server answers, and the buttons wait" shows only that the card stays and the buttons wait |
| AT-136.3 | The failure state replaces the pending feedback | Partial: `web/src/BoardNarrow.test.tsx` "a failed move on the narrow view gives an alert" shows the alert only |
| AT-136.11 | The optimistic feedback time | No packet planned |
| AT-136.20 | A visible pending indicator shows on the board | Partial: `web/src/BoardDrop.test.tsx` "a pending drop keeps the board still and blocks other drops" shows no pending indicator |
| AT-136.24 | A visible pending indicator shows on the board | Partial: `web/src/BoardOrder.test.tsx` "a pending reorder disables the other reorder and Move to buttons" shows no pending indicator |
| AT-136.28 | The pending text Saving. no longer shows | Partial: `web/src/TaskDetail.test.tsx` "denied save keeps the text" shows the alert only |
| AT-137.9 | The content of a next-page cursor | DEC-47, "Not changed by DEC-47" |
| AT-137.12 | No risk/issue is in the results | Partial: `api/tests/test_search_api.py::test_text_and_ri_terms` shows the text matches, but main has no risk/issue record to leave out |

Gap count: 72 child cases.

## 12. Child cases that wait for an unmerged packet

| Packet | Child cases | Count |
|---|---|---|
| 029 Live project board (web) | AT-31.5, AT-31.9, AT-62.1–AT-62.4, AT-62.7–AT-62.18, AT-65.1, AT-65.3, AT-65.4, AT-66.3, AT-66.7, AT-88.6, AT-90.3, AT-90.4, AT-96.9, AT-107.1–AT-107.4, AT-107.6, AT-107.7, AT-107.9, AT-108.7, AT-108.8, AT-108.12, AT-108.15, AT-108.19–AT-108.27 | 47 |
| 030 Live task page and the open-editor notice | AT-31.6, AT-62.5, AT-62.19, AT-62.20, AT-63.1–AT-63.7, AT-65.2, AT-65.7–AT-65.9 | 15 |
| 032 Live notifications and the polling fallback | AT-64.1–AT-64.10, AT-64.13, AT-66.4 | 12 |
| 033 Live acceptance measurement (test and manual record) | AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-130.1–AT-130.10, AT-130.14, AT-136.1, AT-136.8–AT-136.10, AT-136.29 | 20 |
| 049 Tests for built behaviour (DEC-47.6) | AT-05.4, AT-07.2, AT-95.8, AT-96.10, AT-98.3, AT-139.3, AT-139.6, AT-139.7 | 8 |

AT-62.1 and AT-96.9 also need the time measure of packet 033 (AT-130).

## 13. Open items

These items are not inconsistencies between documents. The acceptance run handles them.

1. AT-97, "Empty values must always be last, in both directions": the standard sort options cannot be empty, so the bullet has no Increment 2 input. Test plan 017 records the `NULLS LAST` order. The custom field cases of Increment 3 test it.
2. AT-137, "a search or direct lookup": FND-01 says "There is no separate direct lookup by display ID. A 'lookup' in these rules is a search for a display ID." So AT-137.7 tests the search only.
3. AT-13 and DEC-43: a move out of Done is refused for a task of a retired team. AT-13.3 uses an active team.
4. AT-106: main has no grant route. AT-106.7 and AT-106.12 expect the rejection that 03 requires. `test_at106_grant_removal` asserts a commit, so both cases are gaps pending Q6.
5. AT-108: test plan 034 records a focus-frame gap until packet 029. The failed purge that leaves the page on "Loading." (PM-37 A) is not a bullet of AT-108, so it has no case here.
6. The evidence column cites tests on main at `dfc61a1`. Packets 029 and 049 run in parallel with this packet. When they merge, the acceptance run replaces the packet number with their test names.
7. A Playwright case passes only with a recorded `E2E` run on the acceptance commit (DEC-47.11). `make test` does not run Playwright.
8. Pending decision, Q3: AT-130.11 to AT-130.13 (section 10.1). Increment 2 acceptance waits for the answer.
9. Pending decision, Q4: AT-95.12 to AT-95.14 (section 10.1). Increment 2 acceptance waits for the answer.
10. AT-108.15: tab two holds its session storage until it gets the focus. The Playwright test logs the frames of tab two before its session check, as a known gap until packet 029 (PM-23 A).
11. The strict before-render cases of AT-108 cite packet 029. Spec 025 gives packet 029 "the AC-29 purge on ... `connection.closed`", and test plan 034 says "Packet 029 closes the gap". The "AT:" line of packet 029 names only the queued refetch. If packet 029 does not take these cases, they become gaps.
12. The setup code IDENTITY marks the cases whose tests use the identity fixture, not the access fixture (round 3).
13. The Codex review of the catalogue completeness is best-effort. The Increment 2 acceptance run is the real control. Findings of the same kind after round 4 become catalogue open items.
14. AT-22.5 names `web/src/AdminUsers.test.tsx` without a test title. The catalogue check therefore does not verify that partial evidence (round 4).
15. AT-05.4 and AT-07.2 name the planned tests of packet 049 without backticks, because the tests are not on main. When packet 049 merges, the acceptance run checks them (round 4).
16. AT-108.17 to AT-108.26 check what reaches a frame (packet 029). AT-108.35 to AT-108.40 check the purge before render. The acceptance run needs both groups (round 4).

## 14. Questions for David

Each question names a real inconsistency in 06 or 03. This catalogue does not answer them. A later DEC packet records the answers.

- **Q1. The 03 access tests have no planned increment.**
  - Facts: TEST-01 says "Each atomic child case is mapped to the first increment that delivers both its feature and its fixture data." The 06 index shows "—" for every 03 test, and 03 has no increment column.
  - Facts: this catalogue derives 23 access parents from replacement gates, DEC-45, spec 025 and merged test plans (section 9.2).
  - Facts: AT-22 is not in the scope of the review record, section 6.2. Spec 018 delivers its local grant of Contributor in Increment 2, so the catalogue adds it.
  - Options: A. a DEC adds the planned increment of each 03 test to the 06 index. B. a DEC accepts the derivation of section 2.1 for Increment 2.
  - Recommendation: A, because the index is the C source of the planned increment (06, section 5.2).
- **Q2. FIX-01 is not on main.**
  - Facts: 06, sections 5.13 and 5.14, say "Use the FIX-01 ... data" and "Use the FIX-01 data unless a test names FIX-02". Main has the access fixture, the demo fixture and FIX-02 (packet 046). No packet plans FIX-01.
  - Options: A. a DEC accepts the access and demo fixtures for the Increment 2 cases. B. plan a FIX-01 generator packet before Increment 2 acceptance.
  - Recommendation: A for Increment 2, because the Increment 2 cases need no custom field, RAG or archive data. FIX-01 then comes before Increment 3.
- **Q3. AT-130 names samples of later increments.**
  - Facts: AT-130 says "The sample must include changes on project boards, team boards, task detail and project pages, and changes that affect two boards."
  - Facts: the index gives "2 (export running in 6, final in 7)". Team boards come in Increment 3, and project pages in Increment 4.
  - Options: A. a DEC places the team board, two-board and project page samples in Increments 3 and 4, as DEC-47.4 did for AT-06. B. keep the entry. Increment 2 acceptance then waits for team boards and project pages.
  - Recommendation: A.
- **Q4. AT-95 bullets 5 and 6 name features of later increments.**
  - Facts: bullet 5 names comments (Increment 3). Bullet 6 names a team change (a team board, Increment 3) and a restore (Increment 4).
  - Facts: the index gives "2 (team board in 3)" only.
  - Options: A. a DEC revises the AT-95 entry to show the comment and team-change parts in 3 and the restore part in 4. B. keep the entry.
  - Recommendation: A, by the reason of DEC-47.4.
- **Q5. AT-111 asks for an audit of a downgrade that DEC-41.2 refuses.**
  - Facts: AT-111 (P) says "The administrator audit also records the suspension and the downgrade." DEC-41.2 makes the service refuse the downgrade with `409 last_administrator`.
  - Facts: `api/tests/test_users_api.py::test_last_administrator` checks that the refusal writes no audit row. The review record, section 9, item 8, names this.
  - Options: A. a DEC revises the P sentence to "the suspension" only. B. a DEC adds an audit row for the refused downgrade.
  - Recommendation: A. This catalogue keeps AT-111.7 for the suspension only.
- **Q6. AT-106 expects a rejection after a grant removal, but a grant gives no project-link authority.**
  - Facts: AT-106 (C) says "When the revocation commits first, the write is rejected and nothing commits". Its revocations include a grant removal.
  - Facts: AC-15 gives the project-link authority to project owners and administrators only. A grant gives no such authority.
  - Facts: `api/tests/test_project_link_access.py::test_at106_grant_removal` shows that the move of the owner commits in both orders. The grantee loses read access (David, 2026-12-11, test plan 043).
  - Options: A. a DEC states that the grant-removal scenario proves the commit order and the lost read access only. B. a DEC pairs the grant removal with a write that depends on the grant, for example a task edit by the grantee.
  - Recommendation: B, because it tests the AC-28 rule that AT-106 is for. Until then, AT-106.7 and AT-106.12 stay gaps.
