# Increment 3 atomic acceptance catalogue (TEST-01)

| | |
|---|---|
| **Document** | `docs/acceptance/increment-3-catalogue.md` |
| **Packet** | 115 (`docs/specs/115-i3-atomic-catalogue.md`), build plan row I3-21 of spec 065 |
| **Date** | 2026-12-25 |
| **Commit on main** | `db2de8c` (merge of PR #177, packet 113) |
| **Decision** | DEC-52.16 (C): the approved Increment 3 plan of spec 065, with its row I3-21 |
| **Status** | Catalogue only. Every case is Not run. The Increment 3 acceptance run (I3-23) runs the catalogue and records the results |
| **Revision** | 2026-12-26, packet 127 (`docs/specs/127-i3-catalogue-new-parents.md`), DEC-55.2: section 8 holds the cases of AT-140 to AT-145. Their evidence cites main at `9a86c0d` (merge of PR #188). 2026-12-26, packet 130 (`docs/specs/130-i3-catalogue-dec-56-cases.md`), DEC-56: section 8 adds 41 cases to AT-140, AT-141, AT-143 and AT-144. Six AT-143 cases change from P to C. The added cases cite main at `572d242` (merge of PR #193). 2026-12-26, packet 133 (`docs/specs/133-i3-catalogue-dec-58-cases.md`), DEC-58: section 8 adds five cases to AT-141 and AT-144. They cite main at `a999ba5` (merge of PR #196) |

## 1. Purpose

This catalogue holds the atomic child cases of Increment 3. TEST-01 (C) asks for them. Spec 065, build plan row I3-21, approved by DEC-52.16, asks a docs packet to derive them from 06-delivery-and-acceptance and 03-access-control.

- Feature acceptance (06, section 2.1, C): "An increment is accepted when every atomic child case mapped to it passes (TEST-01)."
- A parent test passes only when every child case passes, including the cases of other increments (TEST-01).
- The Increment 3 acceptance run (I3-23) runs this catalogue and records the result of each case.
- This catalogue changes no requirement, marker, decision or test text. If it disagrees with 06, 03 or 07, those documents decide.
- The Increment 2 catalogue (`docs/acceptance/increment-2-catalogue.md`) keeps the Increment 2 cases. It does not change (DEC-50.13).

## 2. Rules of the catalogue

### 2.1 Which parents are in Increment 3

- 06 and 03 parents: each row of the 06 index (section 5.2) whose planned increment column names 3. DEC-50.1 gives each 03 test its own row in the index. There are 50 such rows.
- AT-31: its index entry is "2 (final in 7)". DEC-47.7 (C) and 06, section 5.6, place its comment journey in Increment 3. This catalogue therefore adds AT-31 as a parent. Open item 1 and question Q1 record the difference.
- AT-95 and AT-130: DEC-50.4 and DEC-50.3 (C) move AT-95.12, AT-95.13, AT-130.11 and AT-130.13 of the Increment 2 catalogue to Increment 3. They keep their IDs. AT-95.14 and AT-130.12 move to Increment 4.
- AT-140 to AT-145: DEC-55.2 (C) adds them as parent aliases with the planned increment 3 (06, section 5.15). Packet 127 derives their cases in section 8.
- Total: 57 parents. Section 9 lists them.

### 2.2 How a parent splits

- Each bullet or sentence of the Increment 3 part gives one or more child cases.
- Each child case has one expected outcome. A case names more than one actor only when each actor gets the same outcome.
- A part that the index, a DEC or the TEST-01 rule places in a later increment gives no case. Section 10 lists each such part with its source.
- A part with a screen outcome gets a screen case (WEB or E2E) as well as an API case.
- 06, 03 and 07 decide each expected outcome. A test that asserts something else gives "Gap. Partial:" or "Gap. Contradicting:". It never changes the outcome.

### 2.3 Fields of a child case

| Field | Content |
|---|---|
| ID | `AT-nn.k`. `AT-nn` is the parent. Refer to section 2.5 for `k` |
| Basis | C or P, with the source that the parent names for that part |
| Setup | A setup code from section 3, with the state before the action |
| Action | The one action that the case does |
| Expected outcome | One outcome that a tester can check |
| Source | The requirement IDs and decisions of the case |
| Planned evidence | An existing test on main, "Manual" or "Gap" |
| State | Not run. This catalogue records no other state |

### 2.4 Planned evidence

- A pytest test on main at `db2de8c`: `file::test`. The cases of section 8 cite main at `9a86c0d` (packet 127). The cases that packet 130 adds cite main at `572d242`. The cases that packet 133 adds cite main at `a999ba5`.
- A Vitest or Playwright test on main: the file and the test title in quotes. A title with `%s`, `%i` or `${...}` is a parametrised test. The case that it covers follows the title in brackets where necessary. A Playwright step follows its test title as "step" and the step title.
- "Manual": a recorded manual session by David. The cell says what David must do. Section 12 lists every manual case.
- "Gap": no test on main proves the case. "Gap. Partial:" or "Gap. Contradicting:" names a test that proves only a part, or that asserts another result. Section 11 lists every gap. This catalogue invents no test.
- Every build packet of spec 065 (I3-01 to I3-22) is on main, so no case waits for an unmerged packet.
- A Playwright case passes only with a recorded `E2E` workflow run on the acceptance commit (DEC-47.11). The acceptance record gives the run identifier.
- An existing test proves the case only on the commit that the acceptance run uses. The run reruns every cited test.

### 2.5 Case IDs

- A parent with no Increment 2 catalogue case: `k` counts from 1, with no hole.
- A parent with Increment 2 catalogue cases: the new cases continue after the highest Increment 2 ID. For example, AT-62 has AT-62.1 to AT-62.20 in Increment 2, so its first Increment 3 case is AT-62.21. The IDs of one parent therefore never collide across increments.
- AT-95.12, AT-95.13, AT-130.11 and AT-130.13 keep their Increment 2 catalogue IDs (DEC-50.3, DEC-50.4). Their setup, action and expected outcome do not change. Only the source and the evidence change.
- A case added in a later round takes the next free `k`, so earlier IDs stay the same.

## 3. Setups

| Code | Setup |
|---|---|
| ACC | The access fixture (`api/src/pm/operator/access_fixture.py`) in the pytest `world` of `api/tests/`, with PostgreSQL 17 in testcontainers, and the rows that the test writes. Synthetic users, for example `owner`, `contributor`, `viewer`, `stranger` and `admin` |
| I3DATA | ACC with the FIX-01 Increment 3 data of packet 112 (`seed_increment3_fixture()` in `api/src/pm/operator/increment3_fixture.py`) |
| PEOPLE21 | ACC with the N-021 person-field fixture of 21 enabled people (`seed_picker_people()` in `api/src/pm/operator/fields_people.py`) |
| LIVE | ACC, with WebSocket connections to the live endpoint for the named users |
| WORKER | ACC, with the Procrastinate job worker of packet 104 that runs the CF-10 job (`api/tests/field_change_worker.py`, `api/tests/worker_support.py`) |
| WEB | Vitest in `web/src/`, with a stubbed API |
| E2E | Playwright (Chromium) on the throwaway e2e stack, with the demo fixture of `dev-seed` and the Dex users |
| MANUAL | A manual browser session by David on the local stack with the demo fixture |
| FIX-02 | The FIX-02 scale profile with the Increment 3 field data of packet 112 |

- Every comment case needs the comment routes on (`PM_COMMENTS_ENABLED=true`, step 2 of the I3-06 deployment). The pytest tests and the e2e stack turn them on. The Compose default is `false`.
- 06, sections 5.10, 5.13 and 5.14, name FIX-01 data. Most cited tests write their own rows on ACC. Question Q5 in section 14 asks David to accept this.

## 4. Core workflow and team board parents (06, sections 5.3, 5.5, 5.6, 5.13 and 5.14)

### AT-04 Project and team board membership

Parent: C. Index: 3. Increment 3 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-04.1 | C (AT-04) | ACC, one project with a task of Platform and a task of Data | Reads the project board | The board shows the task of Platform and the task of Data | KB-02, TK-01 | `api/tests/test_team_board_api.py::test_at04_team_board_membership` | Not run |
| AT-04.2 | C (AT-04) | ACC, the same project, plus one operational task of Platform and one of Data | A Platform member reads the Platform team board | The board holds the Platform project task and the Platform operational task | KB-02, TK-01 | `api/tests/test_team_board_api.py::test_at04_team_board_membership` | Not run |
| AT-04.3 | C (AT-04) | ACC, the same | A Platform member reads the Platform team board | The board holds no task of Data, project or operational | KB-02, TK-01 | `api/tests/test_team_board_api.py::test_at04_team_board_membership` | Not run |
| AT-04.4 | C (AT-04) | ACC, the same | An administrator reads the Data team board | The board holds the Data project task and the Data operational task | KB-02, TK-01 | `api/tests/test_team_board_api.py::test_at04_team_board_membership` | Not run |
| AT-04.5 | C (AT-04) | ACC, the same | An administrator reads the Data team board | The board holds no task of Platform, project or operational | KB-02, TK-01 | `api/tests/test_team_board_api.py::test_at04_team_board_membership` | Not run |
| AT-04.6 | C (AT-04, KB-02) | ACC, a Data task with a Platform member as assignee | The Platform member reads the Platform team board | The Data task is not on the Platform team board | KB-02, TK-01 | `api/tests/test_team_board_api.py::test_assignment_does_not_place_a_card` | Not run |
| AT-04.7 | C (AT-04) | WEB, a team board answer with project and operational cards | Opens the team board | The screen shows the project cards and the operational cards together in the same columns | KB-02, KX-02 | `web/src/TeamBoard.test.tsx` "AT-04, AT-06: the team board shows project and operational cards together in four columns" | Not run |
| AT-04.8 | C (AT-04) | E2E, a Contributor on the Platform team board | Creates an operational task and a project task from the team board | Both cards are on the Platform team board | KB-02, TK-01, KX-06 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-04, AT-06: both cards are on the team board with the team name" | Not run |
| AT-04.9 | C (AT-04) | E2E, a Platform operational task and a former Platform task that is now a Data task | An administrator opens the Data team board | The Data team board shows no Platform task | KB-02, TK-01 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" | Not run |
| AT-04.10 | C (AT-04) | WEB, a project board answer with a card of Platform and a card of Data | Opens the project board | The screen shows the cards of both teams | KB-01, KB-02 | Gap. Partial: `web/src/Board.test.tsx` "four labelled columns in the fixed order, cards with ID, title and team" shows cards of Platform only | Not run |

### AT-06 Four workflow columns

Parent: C. Index: 2 (team board in 3). Increment 3 part: the team board (DEC-47.4).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-06.4 | C (SC-04, KB-01) | ACC, an empty team board | Reads the team board | The columns are To Do, In Progress, Blocked and Done, in this order | SC-04, KB-01, DEC-47.4 | `api/tests/test_team_board_api.py::test_at06_empty_team_board_shape` | Not run |
| AT-06.5 | C (SC-04, KB-01) | ACC, one team task in each workflow state | Reads the team board | Each task is in the column of its state | SC-04, KB-01, DEC-47.4 | `api/tests/test_team_board_api.py::test_at06_each_state_in_its_column` | Not run |
| AT-06.6 | C (SC-04, KB-01) | WEB | Opens a team board | The screen shows the four labelled columns in the fixed order | SC-04, KB-01, DEC-47.4 | `web/src/TeamBoard.test.tsx` "AT-04, AT-06: the team board shows project and operational cards together in four columns" | Not run |
| AT-06.7 | C (KB-03) | ACC, an operational card in To Do and two cards in Blocked on the team board | Drags the card into Blocked on the team board | The task is in the Blocked column of the team board | KB-03, DEC-47.4 | `api/tests/test_team_board_order_api.py::test_at95_operational_drop_on_team_board` | Not run |

### AT-08 Comments, edit and hide

Parent: C. Index: 3. Increment 3 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-08.1 | C (AT-08, AC-09) | ACC, a Contributor who can read a task of an organisation project | Adds a comment | The comment is saved with the Contributor as its author | AC-09, CO-01 | `api/tests/test_comments_api.py::test_at08_contributor_adds` | Not run |
| AT-08.2 | C (AT-08, AC-09) | WEB, a Contributor on the task page | Adds a comment | The new comment shows in the Discussion section | AC-09, CO-01, KX-07 | `web/src/TaskDiscussion.test.tsx` "AT-08: a Contributor adds a comment, and focus returns to the box" | Not run |
| AT-08.3 | C (AT-08, CO-01) | ACC, the author of a comment | Edits the comment with the current revision | The edit succeeds and the comment holds the new body | AC-09, CO-01, DEC-52.3 | `api/tests/test_comments_api.py::test_author_edits` | Not run |
| AT-08.4 | C (AT-08, CO-01) | WEB, the author of a comment on the task page | Edits the comment | The comment shows the new body with the "Edited" marker | CO-01, KX-07 | `web/src/TaskDiscussion.test.tsx` "AT-08: the author edits their own comment, and only their own" | Not run |
| AT-08.5 | C (AT-08, AC-09) | ACC, a comment of a Contributor and another Contributor who owns the project | The other Contributor edits the comment | The request gets 403 | AC-09, CO-01 | `api/tests/test_comments_api.py::test_only_author_edits` | Not run |
| AT-08.6 | C (AT-08, AC-09) | ACC, the same | The other Contributor edits the comment | The stored comment does not change | AC-09, CO-01 | Gap. Partial: `api/tests/test_comments_api.py::test_only_author_edits` asserts the 403 only, not the stored body | Not run |
| AT-08.7 | C (AT-08, AC-09) | WEB, the task page with a comment of another person | Reads the comment | The comment has no Edit control | AC-09, CO-01 | `web/src/TaskDiscussion.test.tsx` "AT-08: the author edits their own comment, and only their own" | Not run |
| AT-08.8 | C (AT-08, AC-09) | ACC, a comment of a Contributor | An administrator hides it | The comment is marked hidden | AC-09, CO-01 | `api/tests/test_comments_api.py::test_at29_hidden_placeholder`, `api/tests/test_comments_api.py::test_at29_hide_and_unhide` | Not run |
| AT-08.9 | C (AT-08, AC-09) | ACC, a comment that an administrator hid | Reads the stored comment | The comment and its body stay retained | AC-09, CO-01 | `api/tests/test_comments_api.py::test_hidden_not_editable`, `api/tests/test_comments_api.py::test_at29_hidden_placeholder` | Not run |
| AT-08.10 | C (AT-08, AC-09) | WEB, an administrator on the task page | Hides a comment | The comment stays in the list with the "Hidden" marker | AC-09, CO-01 | `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" | Not run |
| AT-08.11 | C (AT-08, AC-09) | ACC, a comment, the owner of the project and a Contributor | Each sends a hide request | Each request gets 403 | AC-09 | `api/tests/test_comments_api.py::test_at29_hide_and_unhide` | Not run |
| AT-08.12 | C (AT-08, AC-02) | ACC, a Portfolio viewer who knows a task ID | Sends a comment add directly | The request gets the answer for a missing task | AC-02, AC-09 | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` | Not run |
| AT-08.13 | C (AT-08, AC-02) | ACC, the same | Sends a comment add directly | No comment is stored | AC-02, AC-09 | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` | Not run |
| AT-08.14 | C (AT-08, CO-01) | WEB, a Portfolio viewer and a task page answer with a comment | Reads the Discussion section | The section has no comment box and no comment control | AC-02, CO-01 | `web/src/TaskDiscussion.test.tsx` "CO-01: a Portfolio viewer gets no comment controls" | Not run |
| AT-08.15 | C (AT-08, AC-09) | ACC, a Contributor who cannot read a task of a restricted project | Sends a comment add directly | The request gets the answer for a missing task | AC-09, AC-04, POL-01 | `api/tests/test_comments_api.py::test_at15_unreadable_task_is_missing` | Not run |

### AT-09 Shared task across two boards

Parent: P. Index: 3. Increment 3 part: all (status through a team board and comment).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-09.1 | P (AT-09, D-01) | ACC, a project task on its project board and on the Platform team board | A Contributor moves the task to another column by a drop on the team board | A read of the project board by another user shows the task in the new column | D-01, KB-02, DEC-17 | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` | Not run |
| AT-09.2 | P (AT-09, D-01) | ACC, the same | A Contributor moves the task to another column by a drop on the team board | A read of the team board by another user shows the task in the new column | D-01, KB-02, DEC-17 | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` | Not run |
| AT-09.3 | P (AT-09, D-01) | WEB, a team board | Uses Move to on a card | The team board loads again and shows the card in the new column | D-01, KB-02 | `web/src/TeamBoard.test.tsx` "AT-09: Move to sends the revisions with no drop position and reloads the team board" | Not run |
| AT-09.4 | P (AT-09, D-01) | E2E, a Contributor on the Platform team board | Uses Move to on a card, opens the task, then uses Back to board | The team board shows the card in the new column | D-01, KB-02, KX-07 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", steps "AT-09: Move to changes the status of the task on the team board" and "KX-07: Back to board returns to the team board with its sort and text" | Not run |
| AT-09.5 | P (AT-09, D-01) | ACC, a project task on its project board and on the Platform team board | A Contributor moves the task to another column by a drop on the project board | A read of the team board shows the task in the new column | D-01, KB-02, DEC-17 | Gap. Partial: `api/tests/test_task_drop_api.py::test_drop_between_neighbours` checks the stored team order, not a read of the team board route | Not run |
| AT-09.6 | P (AT-09, D-01) | E2E, the same Contributor | Moves the project task to Blocked on the project board, then goes back to the team board | The team board shows the card in Blocked | D-01, KB-02 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-09: a status change on the project board shows on the team board" | Not run |
| AT-09.7 | P (AT-09, D-01) | E2E, a Contributor added a comment to a task opened from the project board | The owner opens the same task from the Platform team board | The discussion shows the same comment | D-01, CO-01 | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role", step "AT-09: the owner opens the task from the team board and reads the same discussion" | Not run |
| AT-09.8 | P (AT-09, D-01) | E2E, a user added a comment to a task opened from the team board | Another user opens the same task from the project board | The discussion shows the same comment | D-01, CO-01 | Gap. Partial: `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" adds the comment from the project board only | Not run |

### AT-10 Task reassigned between teams

Parent: C / P. Index: 3. Increment 3 part: all (the team board part and the comments unchanged after the team change).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-10.1 | C (TK-01, TK-02) | ACC, a project task of Platform on the Platform team board | Changes the responsible team to Data | A read of the Platform team board does not show the task | TK-01, TK-02, KB-02 | Gap. Partial: `api/tests/test_task_edit_api.py::test_team_change` reads only the stored order of the Data board. `api/tests/test_live_team_board.py::test_at86_team_change_departure` checks the live departure frame, not a read | Not run |
| AT-10.2 | C (TK-01, TK-02) | E2E, a Contributor on the Platform team board | Changes the responsible team of a card to Data, then uses Back to board | The Platform team board does not show the task | TK-01, TK-02, KB-02 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" | Not run |
| AT-10.3 | C (TK-01, TK-02) | ACC, a project task of Platform in Blocked | Changes the responsible team to Data | The task is in the Blocked column of the Data team board | TK-01, TK-02, KB-02, DEC-42.4 | `api/tests/test_task_edit_api.py::test_team_change` | Not run |
| AT-10.4 | P (D-01) | E2E, after AT-10.2 | An administrator opens the Data team board in a new session | The Data team board shows the card in Blocked | D-01, 01-work-management section 5.1 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" | Not run |
| AT-10.5 | C (KX-02 by DEC-03) | ACC, a project task of Platform | Changes the responsible team to Data, then reads the task | The display ID is the same as before the change | KX-02, DEC-03, FND-01 | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` | Not run |
| AT-10.6 | C (KX-02 by DEC-03) | E2E, after AT-10.2 | An administrator reads the card on the Data team board | The card shows the display ID that the task had on the Platform board | KX-02, DEC-03 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" | Not run |
| AT-10.7 | P (D-01) | ACC, a project task of Platform | Changes the responsible team to Data, then reads the project board | The task is still on the board of its project | D-01, 01-work-management section 5.1 | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` | Not run |
| AT-10.8 | P (D-01) | E2E, after AT-10.2 | An administrator reads the card on the Data team board | The card names the same project as before the change | D-01, 01-work-management section 5.1 | `e2e/tests/team-board.spec.ts` "AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", step "AT-10: a team change moves the card from the Platform board to the Data board" | Not run |
| AT-10.9 | P (D-01) | ACC, a project task of Platform with one comment | Changes the responsible team to Data, then reads the discussion | The discussion is the same as before the change | D-01, CO-01 | `api/tests/test_comments_api.py::test_at10_comments_kept_after_team_change` | Not run |

### AT-11 Single counting of a shared task

Parent: C. Index: 3. Increment 3 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-11.1 | C (DB-05 by DEC-10) | ACC, one project task of Platform in To Do with three assignees, on its project board and on the Platform team board | Reads the team board | The To Do total of the team board counts the task once | DB-05, DEC-10 | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` | Not run |
| AT-11.2 | C (DB-05 by DEC-10) | ACC, the same | Reads the project board | The To Do total of the project board counts the task once | DB-05, DEC-10 | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` | Not run |
| AT-11.3 | C (DB-05 by DEC-10) | ACC, the same | Reads the team board | The task is one card with its three assignees | DB-05, DEC-10, KX-02 | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` | Not run |
| AT-11.4 | C (DB-05 by DEC-10) | ACC, the same | Reads the To Do column of the team board through the column route | The page holds the task once and its total is 1 | DB-05, DEC-10 | `api/tests/test_team_board_api.py::test_at11_shared_task_counted_once` | Not run |
| AT-11.5 | C (DB-05 by DEC-10) | ACC, the same | Reads the project list | The To Do count of the project counts the task once | DB-05, DEC-10, PR-03 | Gap | Not run |

### AT-29 Hidden comment placeholder

Parent: C / P. Index: 3. Increment 3 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-29.1 | C (AC-09, CO-01, AC-27 rule 10) | ACC, a comment that an administrator hid | An ordinary reader reads the discussion | The comment is a placeholder with its author, its times and the hidden flag | AC-09, CO-01, DEC-31.4 | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` | Not run |
| AT-29.2 | C (AC-09, CO-01, AC-27 rule 10) | ACC, the same | An ordinary reader reads the discussion | The response holds no body text of the hidden comment | AC-09, AC-27 rule 10 | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` | Not run |
| AT-29.3 | C (AC-09, CO-01, AC-27 rule 10) | ACC, a task with a hidden comment, also after the first 200 comments | The project owner reads the project-link preview | The preview holds the hidden comment without its body | AC-09, AC-15, DEC-37.8 | `api/tests/test_link_preview_api.py::test_at105_preview_content`, `api/tests/test_link_preview_api.py::test_at29_hidden_comment_on_a_later_page` | Not run |
| AT-29.4 | C (AC-09, CO-01, AC-27 rule 10) | ACC, an assignee with a comment notification. An administrator then hides the comment | The assignee reads the inbox | The inbox holds no text of the comment | AC-09, NT-02 | `api/tests/test_task_notifications.py::test_hidden_comment_text_never_in_inbox` | Not run |
| AT-29.5 | C (AC-09, CO-01) | WEB, an ordinary reader on the task page with a hidden comment | Reads the Discussion section | The placeholder shows and no body text shows | AC-09, CO-01 | `web/src/TaskDiscussion.test.tsx` "AT-29: an ordinary reader sees the placeholder of a hidden comment" | Not run |
| AT-29.6 | C (AC-09, CO-01) | ACC, a comment that an administrator hid | An administrator reads the discussion | The answer holds the retained body, marked hidden | AC-09, CO-01 | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` | Not run |
| AT-29.7 | C (AC-09, CO-01) | WEB, an administrator on the task page with a hidden comment | Reads the Discussion section | The retained body shows with the "Hidden" marker | AC-09, CO-01 | `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" | Not run |
| AT-29.8 | P (01 section 5, task comment row) | ACC, a comment that an administrator hid | An administrator reads the discussion | The record names the administrator who hid it | 01 section 5 | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` | Not run |
| AT-29.9 | P (01 section 5, task comment row) | ACC, the same | An administrator reads the discussion | The record holds the time of the hide | 01 section 5 | `api/tests/test_comments_api.py::test_at29_hidden_placeholder` | Not run |
| AT-29.10 | P (01 section 5, task comment row) | WEB, an administrator on the task page with a hidden comment | Reads the comment | The screen names the administrator who hid it | 01 section 5 | `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" | Not run |
| AT-29.11 | P (01 section 5, task comment row) | WEB, the same | Reads the comment | The screen shows the time of the hide | 01 section 5 | Gap. Partial: `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" matches only the start "Hidden by Ada Admin", not the time | Not run |

### AT-31 Responsive and accessible journeys

Parent: C / P. Index: 2 (final in 7). Increment 3 part (DEC-47.7): the comment journey, with keyboard and simple-pointer alternatives. Also the C live-announcement rule and the P manual sessions with live updates, for the comment journey.

DEC-47.7 (07, section 5.26) and 06, section 5.6, line 499, place the comment journey in Increment 3. The 06 index entry does not name Increment 3. Refer to open item 1.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-31.10 | C (DEC-11, SC-08) | MANUAL, keyboard only, a Contributor | Adds a comment to a task, then edits it | The journey completes without a pointer | DEC-11, SC-08, DEC-47.7 | Manual: set `PM_COMMENTS_ENABLED=true` in `~/.config/pm-app/dev.env` and start the dev stack. Sign in as the dev-seed Contributor in Microsoft Edge. Use only Tab, Shift+Tab, Enter and Space. Open a task from a project board, type a comment in "Add a comment" and activate "Add comment". Activate "Edit the comment of ...", change the text and activate "Save comment". Record pass or fail, the commit and the browser version. Partial: `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" adds the comment and opens the edit by keyboard, but clicks "Save comment" | Not run |
| AT-31.11 | C (DEC-11, SC-08) | MANUAL, keyboard only, an administrator | Hides a comment, then unhides it | The journey completes without a pointer | DEC-11, SC-08, DEC-47.7 | Manual: on the stack of AT-31.10, sign in as the dev-seed administrator. Use only the keys of AT-31.10. Open the task of AT-31.10, activate "Hide the comment of ..." and then "Unhide the comment of ...". Record pass or fail. Partial: the Playwright journey clicks Hide and Unhide. `web/src/TaskDiscussion.test.tsx` "AT-08 and AT-29: an administrator hides and unhides, and the record stays" presses Enter in jsdom, not in a browser | Not run |
| AT-31.12 | C (DEC-11, SC-08) | MANUAL, a simple pointer with single clicks and no drag, a Contributor | Adds a comment to a task, then edits it | The journey completes without a drag | DEC-11, SC-08, KX-10 | Manual: on the stack of AT-31.10, sign in as the dev-seed Contributor. Select every control with one click of a mouse or touchpad, with no drag. Type only the comment text with the keyboard. Do the journey of AT-31.10. Record pass or fail | Not run |
| AT-31.13 | C (DEC-11, SC-08) | MANUAL, a simple pointer with single clicks and no drag, an administrator | Hides a comment, then unhides it | The journey completes without a drag | DEC-11, SC-08, KX-10 | Manual: on the stack of AT-31.10, sign in as the dev-seed administrator. Click "Hide the comment of ..." and then "Unhide the comment of ...", each with one click. Record pass or fail. Partial: the Playwright journey of AT-31.10 clicks Hide and Unhide in Chromium | Not run |
| AT-31.14 | C (DEC-11, DEC-17, 04 section 6.1) | WEB, B has a draft and the focus in the comment box. A `comments` change of the task arrives | The client refetches the discussion | The focus of B stays in the comment box | DEC-17, UX-01 | `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" | Not run |
| AT-31.15 | C (DEC-11, DEC-17, 04 section 6.1) | WEB, the same | The client refetches the discussion | The draft of B stays in the comment box | DEC-17, RT-03 | `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" | Not run |
| AT-31.16 | C (DEC-11, DEC-17, 04 section 6.1) | WEB, B has an open edit of an own comment with changed text. Another comment change arrives | The client refetches the discussion | The edit text of B stays | DEC-17, RT-03 | `web/src/TaskDiscussion.test.tsx` "an open edit survives a refetch and closes when its comment is hidden" | Not run |
| AT-31.17 | P (UX-01, R-051) | MANUAL, keyboard, pointer and screen reader, with comment changes from another user | Examines the announcements during the edit of a comment | No session finds an announcement that moves the focus or interrupts the input | UX-01, R-051, DEC-47.7 | Manual: browser A signs in as the dev-seed administrator, browser B as the Contributor, both on the task of AT-31.10. Start NVDA in Microsoft Edge in browser B. In B, open the edit of an own comment and type. In A, add a comment, hide a comment and unhide it. After each change of A, note what NVDA says and where the focus and the typed text are. Repeat with keyboard only and with pointer only in B. Record pass or fail and the screen reader version. Partial: `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" checks the focus and the draft, not the speech | Not run |

### AT-95 Manual reorder and per-board order

Parent: C. Index: 2 (team board, comments and team change in 3, restore in 4). Increment 3 part: every bullet on a team board, the comment case AT-95.12 and the team-change case AT-95.13 (DEC-50.4).

AT-95.12 and AT-95.13 keep their Increment 2 catalogue IDs (DEC-50.4). AT-95.14 (restore) is an Increment 4 case. The DEFERRED table lists it.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-95.12 | C (KX-04) | ACC, a card with a known position | Adds a comment to the task | The position does not change | KX-04, DEC-50.4 | `api/tests/test_comments_api.py::test_at95_revisions_and_ranks` | Not run |
| AT-95.13 | C (KX-04) | ACC, a task that leaves a team board by a team change | Changes the team back | The card is at the bottom of its column on that team board | KX-04, DEC-42.4, DEC-50.4 | Gap. Partial: `api/tests/test_task_edit_api.py::test_team_change` and `api/tests/test_bulk_api.py::test_team_change_cards_at_bottom` check the bottom of the column on the new team board only. `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` changes the team back but checks no position | Not run |
| AT-95.15 | C (KX-04, KX-10) | ACC, a project task that is also on the Platform team board | Reorders it on the team board | The project board order does not change | KX-04, KX-10, DEC-23 | `api/tests/test_team_board_order_api.py::test_at95_team_reorder_keeps_project_order` | Not run |
| AT-95.16 | C (KX-04, KX-10) | WEB, a team board | Drags a card within a team board column | The client sends one reorder for the team board and the column | KX-04, KX-10 | `web/src/TeamBoardOrder.test.tsx` "AT-95: a drag within a team board column reorders on the team board" | Not run |
| AT-95.17 | C (KX-04, KX-10) | E2E, a Contributor on the Platform team board | Drags a card within To Do | The team board shows the card at the new place | KX-04, KX-10 | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-95: a drag within To Do reorders the team board" | Not run |
| AT-95.18 | C (KX-04) | ACC, reordered cards in To Do on the project board and on the Platform team board | Creates a project task of Platform | The card is at the bottom of To Do on the team board | KX-04 | `api/tests/test_gap_order_api.py::test_at95_2_new_task_at_bottom_of_every_board` | Not run |
| AT-95.19 | C (KX-04) | ACC, the same | Creates an operational task of Platform | The card is at the bottom of To Do on the team board | KX-04 | `api/tests/test_gap_order_api.py::test_at95_2_new_task_at_bottom_of_every_board` | Not run |
| AT-95.20 | C (KX-04, DEC-27) | ACC and WEB, a team board | Drags a card to another column between two cards | The card is at the drop position on the team board | KX-04, DEC-27 | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop`, `web/src/TeamBoardOrder.test.tsx` "AT-95: a drop %s of another team board column sends the team drop position" (onto T-12) | Not run |
| AT-95.21 | C (KX-04, DEC-27) | ACC, the same | Drags a card to another column between two cards | The card is at the bottom of the destination column on the project board | KX-04, DEC-27 | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` | Not run |
| AT-95.22 | C (KX-04, DEC-27) | ACC, an operational card and two cards in Blocked on the team board | Drags the operational card into Blocked before the two cards | The card is at the drop position on the team board | KX-04, DEC-27 | `api/tests/test_team_board_order_api.py::test_at95_operational_drop_on_team_board` | Not run |
| AT-95.23 | C (KX-04, DEC-27) | E2E, a Contributor on the Platform team board | Drags a card onto a card of In Progress | The team board shows the card at the drop position | KX-04, DEC-27 | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-95: a drag to a card of In Progress places the card at the drop position" | Not run |
| AT-95.24 | C (KX-04) | ACC, a column reordered on the team board | Another user reloads the team board in a new session | The order is the same | KX-04 | `api/tests/test_team_board_order_api.py::test_at95_team_reorder_keeps_project_order` | Not run |
| AT-95.25 | C (KX-04) | ACC, a card placed by a drop on the team board | Another user reloads the team board in a new session | The order is the same | KX-04 | `api/tests/test_team_board_order_api.py::test_at95_team_drag_places_at_drop` | Not run |
| AT-95.26 | C (KX-04) | E2E, after AT-95.23 | Reloads the page | The team board shows the same order | KX-04 | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-95: a drag to a card of In Progress places the card at the drop position" | Not run |
| AT-95.27 | C (KX-04) | ACC, cards in In Progress on the team board | Uses Move to to put a card in In Progress | The card is at the bottom of In Progress on the team board | KX-04, KX-10 | Gap. Partial: `api/tests/test_task_move_api.py::test_move_goes_to_bottom_on_both_boards` compares the team ranks of the moved cards only, not with cards already in the column | Not run |
| AT-95.28 | C (KX-04) | ACC, a card with a known team board position | Edits the title and the description | The team board position does not change | KX-04 | `api/tests/test_task_edit_api.py::test_edit_title_and_description` | Not run |
| AT-95.29 | C (KX-04) | ACC, a card with a known team board position | Adds two assignees | The team board position does not change | KX-04 | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position` | Not run |
| AT-95.30 | C (KX-04) | ACC, a card with a known team board position and two assignees | Removes the assignees one at a time | The team board position does not change | KX-04 | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position` | Not run |

### AT-139 Reorder actions and cross-column drops while sorted

Parent: C. Index: 2 (team board in 3). Increment 3 part: the team board (bullet 5, "Repeat the test on a team board").

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-139.8 | C (KX-10, KX-11) | WEB, an active Sort by on a team board | Reads the card menu | Move up, Move down, Move to top and Move to bottom are off | KX-10, KX-11 | `web/src/TeamBoardOrder.test.tsx` "AT-139: a sorted team board has no reorder controls and drops send no position" | Not run |
| AT-139.9 | C (KX-10, KX-11) | E2E, an active Sort by on the Platform team board | Reads the cards | No card has the reorder controls | KX-10, KX-11 | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-139: with Sort by the reorder controls are off and a drop goes to the bottom" | Not run |
| AT-139.10 | C (KX-11, DEC-27) | ACC and WEB, an active sort on a team board | Drags a card to another column | The card is at the bottom of the destination column on the team board | KX-04, KX-11 | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom`, `web/src/TeamBoardOrder.test.tsx` "AT-139: a sorted team board has no reorder controls and drops send no position" | Not run |
| AT-139.11 | C (KX-11) | ACC and WEB, an active sort on a team board | Uses Move to to another column | The card is at the bottom of the destination column on the team board | KX-10, KX-11 | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom`, `web/src/TeamBoard.test.tsx` "AT-09: Move to sends the revisions with no drop position and reloads the team board" | Not run |
| AT-139.12 | C (DEC-27) | ACC, an active sort on a team board | Drags a card to another column | The card is at the bottom of the destination column on the project board | KX-04, DEC-27 | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` | Not run |
| AT-139.13 | C (DEC-27) | ACC, an active sort on a team board | Uses Move to to another column | The card is at the bottom of the destination column on the project board | KX-04, KX-10, DEC-27 | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` | Not run |
| AT-139.14 | C (KX-11) | ACC, after AT-139.10 | Clears the sort | The moved card is at the bottom of its new column in the manual order of the team board | KX-11 | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` | Not run |
| AT-139.15 | C (KX-11) | ACC, after AT-139.11 | Clears the sort | The moved card is at the bottom of its new column in the manual order of the team board | KX-11 | `api/tests/test_team_board_order_api.py::test_at139_sorted_team_drop_goes_to_bottom` | Not run |
| AT-139.16 | C (KX-11) | E2E, an active sort on the Platform team board | Drags a card to another column, then chooses Manual order | The moved card is at the bottom of its new column | KX-11 | `e2e/tests/team-board-order.spec.ts` "AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", step "AT-139: with Sort by the reorder controls are off and a drop goes to the bottom" | Not run |
| AT-139.17 | C (KX-11) | WEB, an active sort on a team board | Chooses Manual order in Sort by | The team board shows the manual order of the server | KX-11 | `web/src/TeamBoardOrder.test.tsx` "AT-139: clearing the sort on the team board shows the manual order with the controls" | Not run |

## 5. Real-time parents (06, sections 5.11 and 5.14)

### AT-62 Live board propagation and drag

Parent: C. Index: 2 (team board in 3, project page and archive in 4). Increment 3 part: the team board (spec 065, acceptance mapping, I3-05).

Two signed-in users are on the boards: A writes, and B watches the Platform team board. In the cited tests, A is the owner and B is a Platform Contributor.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-62.21 | C (RT-01, RT-02) | E2E, B has the Platform team board open | A moves a card to In Progress | B sees the card in its new column without a manual refresh | RT-01, RT-02 | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A moves the task: B sees it in In Progress (AT-84 move)"). Time: AT-130.11 | Not run |
| AT-62.22 | C (RT-01, RT-02) | E2E, the same | A creates a task with team Platform | The new card shows on the team board of B without a manual refresh | RT-01, RT-02 | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A creates a task: B's team board counts it, then shows it on top (AT-84, AT-62)") | Not run |
| AT-62.23 | C (RT-01, RT-02) | E2E, the same | A edits the title of a card | The card of B shows the new title without a manual refresh | RT-01, RT-02 | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A edits the title: B sees the new title (AT-84 edit)") | Not run |
| AT-62.24 | C (RT-01, RT-02) | LIVE and WEB, B on the Platform team board | A changes the assignees of a card | The card of B shows the new assignees without a manual refresh | RT-01, RT-02 | Gap | Not run |
| AT-62.25 | C (RT-01, RT-02) | LIVE and WEB, B on the Data team board | A changes the responsible team of a Platform card to Data | The card shows on the Data team board of B without a manual refresh | RT-01, RT-02, AC-27 rule 12 | Gap. Partial: `api/tests/test_live_team_board.py::test_at86_team_change_departure` checks the `column.changed` frame on the Data board of the administrator, not the screen | Not run |
| AT-62.26 | C (DEC-29, AC-27) | LIVE, B on the Platform team board | A creates, edits and moves a card | Each frame that B receives holds only identifiers and a change type | AC-27 rule 6, DEC-29 | `api/tests/test_live_team_board.py::test_at84_create_edit_move` | Not run |
| AT-62.27 | C (DEC-29) | WEB, B on the team board with a stubbed live connection | A `column.changed` frame arrives for To Do | The client reloads the column through the normal API | DEC-29, RT-02 | `web/src/TeamBoardLive.test.tsx` "a team board frame reloads the column once, without the activity marker" | Not run |
| AT-62.28 | C (RT-02) | E2E, B has the Platform team board open | A creates a task with team Platform | The To Do count of B changes in place | RT-02 | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A creates a task: B's team board counts it, then shows it on top (AT-84, AT-62)") | Not run |
| AT-62.29 | C (RT-02) | LIVE and WEB, B drags a card on the team board | A moves that card | The dragged card of B does not move until B drops it | RT-02 | Gap. Partial: `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends" runs on the project board only | Not run |
| AT-62.30 | C (RT-02) | LIVE and WEB, B drags a card on the team board | A moves other cards of the team board | The dragged card of B does not move until B drops it | RT-02 | Gap. Partial: `web/src/BoardLive.test.tsx` "a live reload waits while a drag runs, and runs after the drag ends" runs on the project board only | Not run |
| AT-62.31 | C (CON-01) | LIVE and WEB, after AT-62.29, the workflow revision of the card changed | B drops the card in another column of the team board | The move of B gets the CON-01 conflict answer | RT-02, CON-01 | Gap. Partial: `web/src/TeamBoardOrder.test.tsx` "a team board card that changed during the drag sends nothing and says why" uses Refresh, not a live frame, and sends no request to the server | Not run |
| AT-62.32 | C (CON-01) | LIVE and WEB, the same | B drops the card in another column of the team board | The move of B does not save | RT-02, CON-01 | Gap. Partial: `web/src/TeamBoardOrder.test.tsx` "a team board card that changed during the drag sends nothing and says why" uses Refresh, not a live frame | Not run |
| AT-62.33 | C (CON-01) | LIVE and WEB, after AT-62.30, the workflow revision of the dragged card did not change | B drops the card in another column of the team board | The move of B saves | RT-02, CON-01 | Gap | Not run |
| AT-62.34 | C (RT-02) | LIVE and WEB, B has an active team board filter | A changes a task so that it no longer matches | The task leaves the team board of B | RT-02, KX-05 | Gap. Partial: `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task" runs on the project board only | Not run |
| AT-62.35 | C (RT-02) | LIVE and WEB, the same | A changes a task so that it no longer matches | B sees a short notice that the task left the team board | RT-02, KX-05 | Gap. Partial: `web/src/BoardLive.test.tsx` "a card that leaves a filtered board gives the filter notice, which names no task" runs on the project board only | Not run |
| AT-62.36 | C (RT-02) | E2E, B is connected on the Platform team board | Reads the connection indicator | The indicator shows Live | RT-02 | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "B opens the Platform team board: it shows Live (AT-83)") | Not run |
| AT-62.37 | C (RT-02) | LIVE and WEB, the connection of B on the team board drops | Reads the connection indicator | The indicator shows Reconnecting with the time of the last update received | RT-02 | Gap. Partial: `web/src/BoardLive.test.tsx` "the indicator shows Live, then Reconnecting with the time of the last update" runs on the project board only. `web/src/TeamBoardLive.test.tsx` "a reconnect subscribes to the team board again and loads it without the marker" reads only Live | Not run |

### AT-64 Live notifications and polling fallback

Parent: C. Index: 2 (comment notifications in 3). Increment 3 part: the comment notification (A comments on the task).

AT-64 does not cover the NT-01 status-change notification (DEC-42.3). Refer to open item 3.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-64.14 | C (RT-04, NT-01) | E2E, B has the inbox open. A assigned B to a task | A comments on the task | The notification list of B shows the comment notification without a manual refresh | RT-04, NT-01, DEC-42.3 | `e2e/tests/comment-notifications.spec.ts` "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)" | Not run |
| AT-64.15 | C (RT-04, NT-01) | E2E, the same | A comments on the task | The unread count of B updates without a manual refresh | RT-04, NT-01, DEC-42.3 | Gap. Partial: `e2e/tests/comment-notifications.spec.ts` "comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)" checks the count only after a later move. `api/tests/test_task_notifications.py::test_at64_comment_reaches_open_inbox_live` checks the server count after three events, with no screen | Not run |
| AT-64.16 | C (NT-01) | ACC, a task with B as an assignee | A comments on the task | B has one comment notification for the task | NT-01, NT-02, DEC-42.3 | `api/tests/test_task_notifications.py::test_nt01_at64_comment_notifies_assignees_not_author` | Not run |

### AT-130 Live-update metric

Parent: C. Index: 2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7). Increment 3 part: the team board sample and the two-board sample (DEC-50.3).

DEC-50.3 moves AT-130.11 and AT-130.13 to Increment 3. They keep their Increment 2 catalogue IDs. AT-130.12 (project page sample) is Increment 4.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-130.11 | C (live-update metric) | FIX-02, the sample of AT-130.1 | Reads the change types of the sample | The sample holds team board changes | 04 live update delivery row, DEC-50.3 | Gap. Partial: `e2e/tests/measure/at130.spec.ts` "AT-130: live delivery from the saved acknowledgement in A to the paint in B" (`make measure-at130`) adds a team board subscription of B (packet 081), but measures only project board paints | Not run |
| AT-130.13 | C (live-update metric) | FIX-02, the sample of AT-130.1 | Reads the change types of the sample | The sample holds changes that affect two boards | 04 live update delivery row, DEC-50.3 | Gap. Partial: `e2e/tests/measure/at130.spec.ts` "AT-130: live delivery from the saved acknowledgement in A to the paint in B" measures the paint on one project board only | Not run |

## 6. Custom field parents (06, sections 5.10, 5.13 and 5.14)

### AT-54 Custom field tiers and record types

Parent: C. Index: 3 (projects, risks in 4). Increment 3 part: organisation fields and project custom fields on tasks (spec 065, "Acceptance mapping", AT-54 row: "Tasks").

AT-54 names the administrator and the project owner as the actors that create fields. It names no denial. The deny cases are in 03 (AT-70, AT-71), as 06 section 5.10 states.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-54.1 | C (CF-01, CF-02) | ACC, an administrator | Creates an organisation field on tasks | The system creates an active organisation field with the record type task | CF-01, CF-02 | `api/tests/test_fields_api.py::test_at54_create_organisation_field` | Not run |
| AT-54.2 | C (CF-01, CF-02) | WEB and E2E, an administrator on the Fields screen | Creates an organisation field on tasks | The new field shows in the list of active organisation fields | CF-01, CF-02 | `web/src/AdminFields.test.tsx` "AT-54: Create sends a text field with the CSRF token and no key, then reloads the list", `e2e/tests/field-admin.spec.ts` "AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field" | Not run |
| AT-54.3 | C (CF-02) | ACC, two active organisation task fields, tasks in projects P1 and P2 | Reads the task fields of P1, of P2 and of an operational task | Each active organisation task field appears in all three reads | CF-02, R-047 | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project` | Not run |
| AT-54.4 | C (CF-01, CF-02) | ACC, the owner of P1, a Contributor | Creates a project custom field on tasks of P1 | The system creates a project custom field of P1 with the record type task | CF-01, CF-02, R-047 | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project` | Not run |
| AT-54.5 | C (CF-01, CF-02) | WEB and E2E, the owner of P1 on the board of P1 | Creates a project custom field in the Project fields section | The new field shows in the project fields of P1 | CF-01, CF-02 | `web/src/ProjectFields.test.tsx` "AT-54: the owner creates a project field. The body names the project and has no Show on cards", `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it" | Not run |
| AT-54.6 | C (CF-02) | ACC, a project custom field of P1 on tasks | Reads the fields of a task of P1 | The project custom field appears on the task | CF-02, R-047 | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project`, `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order` | Not run |
| AT-54.7 | C (CF-02) | ACC, a project custom field of P1 on tasks | Reads the fields of a task of another project | The project custom field of P1 does not appear on the task | CF-02, R-047 | `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project`, `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order` | Not run |
| AT-54.8 | C (CF-02) | ACC, the owner of P1 | Creates a project custom field that targets the project record | The system rejects the request and creates no field | CF-02 | `api/tests/test_fields_api.py::test_cf02_record_type_not_available` (project) | Not run |
| AT-54.9 | C (CF-04) | ACC and WEB, an administrator | Creates a field with no key in the request | The field receives a key that the system generates | CF-04 | `api/tests/test_fields_api.py::test_at54_create_organisation_field`, `web/src/AdminFields.test.tsx` "AT-54: Create sends a text field with the CSRF token and no key, then reloads the list" | Not run |
| AT-54.10 | C (CF-04) | ACC, an organisation field with a known key | Changes the label, the help text and the display order | The key of the field does not change | CF-04, CF-09 | `api/tests/test_fields_api.py::test_at54_key_is_immutable` | Not run |
| AT-54.11 | C (CF-04) | ACC, an organisation field with a known key | Sends an edit that changes the key | The system rejects the edit | CF-04 | `api/tests/test_fields_api.py::test_at54_key_is_immutable` | Not run |

### AT-55 Field type validation and value limits

Parent: C / P. Index: 3 (projects, risks in 4). Increment 3 part: values of the nine field types on tasks (spec 065, "Acceptance mapping", AT-55 row: "Tasks").

The no-silent-truncation sentence and the sentence that the error names the field have a P source (01-work-management, section 12.1). Every other bullet is C (DEC-31.4).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-55.1 | C (CF-03, CF-11) | ACC, an organisation text field on tasks | Saves a valid text value on a task | The read gives back the saved value unchanged | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (text) | Not run |
| AT-55.2 | C (CF-03, CF-11) | ACC, a long text field | Saves a valid long text value | The read gives back the saved value unchanged | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (long_text) | Not run |
| AT-55.3 | C (CF-03, CF-11) | ACC, a URL field | Saves a valid URL | The read gives back the saved value unchanged | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (url) | Not run |
| AT-55.4 | C (CF-03, CF-11) | ACC, a number field | Saves a valid number | The read gives back the saved value unchanged | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (number) | Not run |
| AT-55.5 | C (CF-03, CF-11) | ACC, a date field | Saves a valid date | The read gives back the saved value unchanged | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (date) | Not run |
| AT-55.6 | C (CF-03, CF-11) | ACC, a single-select field | Saves one option of the field | The stored value is the option that the request sent | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_cf03_select_values` | Not run |
| AT-55.7 | C (CF-03, CF-11) | ACC, a multi-select field | Saves two options of the field | The stored value holds the two options that the request sent | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_cf03_select_values` | Not run |
| AT-55.8 | C (CF-03, CF-08) | PEOPLE21, a person field with multiple people | Saves 20 enabled people | The stored value holds the 20 people that the request sent | CF-03, CF-08, CF-16 | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` | Not run |
| AT-55.9 | C (CF-03, CF-11) | ACC, a checkbox field | Saves true, then false | The read gives back each saved value unchanged | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (checkbox, True and False) | Not run |
| AT-55.10 | C (CF-03) | WEB and E2E, a task page with a field of each type | Saves a valid value in the editor of each type | The save succeeds and the page shows Saved. | CF-03, CF-11 | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (eight types), `web/src/TaskFields.test.tsx` "AT-122: the person editor picks a person and writes the ID with If-Match", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" | Not run |
| AT-55.11 | C (CF-11) | ACC, a text field | Saves 500 characters | The system accepts the value | CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (text, 500 characters) | Not run |
| AT-55.12 | C (CF-11) | ACC, a text field | Saves 501 characters | The system rejects the value | CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (text, 501 characters) | Not run |
| AT-55.13 | C (CF-11) | ACC, a long text field | Saves 10,000 characters | The system accepts the value | CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (long_text, 10,000 characters) | Not run |
| AT-55.14 | C (CF-11) | ACC, a long text field | Saves 10,001 characters | The system rejects the value | CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (long_text, 10,001 characters) | Not run |
| AT-55.15 | C (CF-11) | ACC, a URL field | Saves an https URL of 2,000 characters | The system accepts the value | CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (url, 2,000 characters) | Not run |
| AT-55.16 | C (CF-11) | ACC, a URL field | Saves an http URL | The system accepts the value | CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (url, `http://example.org/a?b=c`) | Not run |
| AT-55.17 | C (CF-11) | ACC, a URL field | Saves a URL of 2,001 characters | The system rejects the value | CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (url, 2,001 characters) | Not run |
| AT-55.18 | C (CF-11) | ACC, a URL field | Saves a `javascript:` URL | The system rejects the value | CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (url, `javascript:alert(1)`) | Not run |
| AT-55.19 | C (CF-11) | ACC, a URL field | Saves an `ftp:` URL | The system rejects the value | CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (url, `ftp://example.org/file`) | Not run |
| AT-55.20 | C (CF-11) | ACC, a number field | Saves 10^15, then -10^15 | The system accepts each value | CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (number, LIMIT and -LIMIT) | Not run |
| AT-55.21 | C (CF-11) | ACC, a number field | Saves a value with 6 decimal places | The system accepts the value | CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (number, 1.123456) | Not run |
| AT-55.22 | C (CF-11) | ACC, a number field | Saves 10^15 + 1 | The system rejects the value | CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (number, LIMIT + 1) | Not run |
| AT-55.23 | C (CF-11) | ACC, a number field | Saves -10^15 - 1 | The system rejects the value | CF-11 | Gap. Partial: `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` checks LIMIT + 1 only, not a value below -10^15 | Not run |
| AT-55.24 | C (CF-11) | ACC, a number field | Saves a value with 7 decimal places | The system rejects the value | CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (number, 1.1234567) | Not run |
| AT-55.25 | C (CF-03) | ACC, a date field | Saves a valid date | The system accepts the value | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (date, 2027-02-28) | Not run |
| AT-55.26 | C (CF-03) | ACC, a date field | Saves an invalid date | The system rejects the value | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (date, 2027-02-30 and the other date forms) | Not run |
| AT-55.27 | C (CF-03) | ACC, a single-select field | Saves a list in place of one option | The system rejects the value | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (single_select, a list) | Not run |
| AT-55.28 | C (CF-03) | ACC, a single-select field | Saves an option ID that the field does not have | The system rejects the value | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (single_select, opt_zzzzzz) | Not run |
| AT-55.29 | C (CF-03) | ACC, two select fields | Saves an option of the other field in a multi-select | The system rejects the value | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_cf03_select_values` | Not run |
| AT-55.30 | C (CF-03) | ACC, a multi-select field | Saves an option ID that the field does not have | The system rejects the value | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (multi_select, opt_zzzzzz) | Not run |
| AT-55.31 | C (CF-08) | ACC, a person field, a suspended user | Saves the suspended user on a task update and on a task create | The system rejects the value | CF-08, AC-26 | `api/tests/test_person_values_api.py::test_at55_new_selection_needs_enabled_user`, `api/tests/test_person_values_api.py::test_create_checks_enabled_people` | Not run |
| AT-55.32 | C (CF-08) | ACC, a person field, a suspended user | Reads the person picker list of a task and of a new operational task | The list holds enabled users only | CF-08, AC-26 rule 1 | `api/tests/test_people_api.py::test_at80_enabled_users_only`, `api/tests/test_people_operational_api.py::test_operational_search_excludes_inactive` | Not run |
| AT-55.33 | C (CF-08) | WEB, a person field with a stored inactive person | Opens the person picker | The picker does not offer the inactive person | CF-08, CF-16 | `web/src/PersonPicker.test.tsx` "AT-122: a stored inactive person shows as inactive and is never offered again" | Not run |
| AT-55.34 | C (CF-03) | ACC, a checkbox field | Saves the text "true", then the number 1 | The system rejects each value | CF-03, CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` (checkbox, "true" and 1) | Not run |
| AT-55.35 | C (CF-11) | ACC, a text field | Saves a value that contains HTML | The system stores the value as plain text, unchanged | CF-11 | Gap | Not run |
| AT-55.36 | C (CF-11) | WEB, a task with a text value that contains HTML | Opens the task page | The page shows the value as escaped text | CF-11 | `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value" | Not run |
| AT-55.37 | C (CF-11) | WEB, a card with a text value that contains HTML | Opens the project board | The card shows the value as escaped text | CF-11, CF-06 | `web/src/BoardCardFields.test.tsx` "AT-56: a project board card shows its card field values" | Not run |
| AT-55.38 | P (01, section 12.1) | ACC, a field of each type | Saves a value over the limit or of a wrong form | The system stores no part of the value | 01 section 12.1, CF-11 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` | Not run |
| AT-55.39 | P (01, section 12.1) | WEB, a task page editor | Saves a value that the server rejects | The editor keeps the whole value that the user typed | 01 section 12.1 | `web/src/TaskFields.test.tsx` "AT-55: field_value_not_valid shows next to its editor and keeps the draft" | Not run |
| AT-55.40 | P (01, section 12.1) | ACC, a field of each type | Saves a value over the limit or of a wrong form | The error names the field | 01 section 12.1 | `api/tests/test_field_values_api.py::test_at37_value_refused_without_truncation` | Not run |
| AT-55.41 | P (01, section 12.1) | WEB, the task page editor and the create form | Saves a value that the server rejects | The error message names the field | 01 section 12.1 | `web/src/TaskFields.test.tsx` "AT-55: field_value_not_valid shows next to its editor and keeps the draft", `web/src/MoreFields.test.tsx` "AT-55: a value refusal of the create shows next to its field" | Not run |
| AT-55.42 | C (CF-08) | ACC, a task with a stored person value | An administrator suspends that person | The value stays stored | CF-08, AC-26 rule 6 | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` | Not run |
| AT-55.43 | C (CF-08) | ACC and WEB, after AT-55.42 | Reads the task page | The task page shows the person as inactive | CF-08, CF-16 | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive`, `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value" | Not run |
| AT-55.44 | C (CF-08) | ACC, after AT-55.42, the person field shows on cards | Reads the project board and the team board | The card shows the person as inactive | CF-08, CF-16, CF-06 | `api/tests/test_card_values_api.py::test_at55_inactive_person_on_cards` | Not run |

### AT-56 Optional and required fields, display

Parent: C. Index: 3 (required in 4). Increment 3 part: tasks and display (spec 065, "Acceptance mapping", AT-56 row).

DEC-52.11 (C): the named check stays. The create form offers the optional custom fields in a "More fields" section that is closed by default. Bullets 2 to 4 ("required when created") are Increment 4.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-56.1 | C (CF-05, KX-06, DEC-52.11) | ACC, an organisation task field and a project custom field on tasks of P1 | Creates a task in P1 with the KX-06 inputs only | The system creates the task | CF-05, KX-06, DEC-52.11 | `api/tests/test_field_values_api.py::test_at56_create_with_kx06_inputs_only` | Not run |
| AT-56.2 | C (CF-05, KX-06, DEC-52.11) | WEB and E2E, the create form with fields of both tiers | Fills the KX-06 inputs only and selects Create | The system creates the task | CF-05, KX-06, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" | Not run |
| AT-56.3 | C (DEC-52.11) | WEB and E2E, an organisation task field | Opens the create form | The "More fields" section is closed | CF-05, KX-06, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" | Not run |
| AT-56.4 | C (DEC-52.11) | WEB, the create form of a project board with fields of both tiers | Opens "More fields" | The section lists the organisation task fields and the project custom fields of the project | CF-05, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: the opened section offers both tiers and sends only the filled values" | Not run |
| AT-56.5 | C (DEC-52.11) | WEB, the create form of a team board | Selects a project | The section shows the project custom fields of that project | DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: on a team board the project fields follow the project choice" | Not run |
| AT-56.6 | C (DEC-52.11) | ACC, an organisation task field and a project custom field on tasks of P1 | Creates a task in P1 with a value of each field | The task stores both values | CF-05, DEC-52.11 | `api/tests/test_field_values_api.py::test_dec52_11_create_with_values` | Not run |
| AT-56.7 | C (CF-06) | ACC, WEB and E2E, an organisation task field with "show on cards" on, a card with a value | Reads the project board | The card shows the field value | CF-06 | `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (project-board, project-column), `web/src/BoardCardFields.test.tsx` "AT-56: a project board card shows its card field values", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" | Not run |
| AT-56.8 | C (CF-06) | ACC and WEB, the same field and card | Reads the team board | The card shows the field value | CF-06 | `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (team-board, team-column), `web/src/BoardCardFields.test.tsx` "AT-56: a team board card shows the organisation card fields" | Not run |
| AT-56.9 | C (CF-06) | ACC, an organisation task field with "show on cards" off, a card with a value | Reads the project board and the team board | The card does not show the field | CF-06 | `api/tests/test_card_values_api.py::test_at56_show_on_cards_off_and_on` | Not run |
| AT-56.10 | C (CF-06) | ACC and WEB, the owner chose a project custom field for the cards of the project board | Reads the project board | The card shows the chosen project custom field | CF-06, AC-24 rule 2 | `api/tests/test_fields_api.py::test_cf06_card_fields`, `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (project-board, project-column), `web/src/ProjectFields.test.tsx` "CF-06: Save card fields keeps the earlier choices first, then adds new ones in list order" | Not run |
| AT-56.11 | C (CF-06) | ACC, after AT-56.10, a second project custom field that the owner did not choose | Reads the project board | The card does not show the second project custom field | CF-06 | `api/tests/test_card_values_api.py::test_at56_shown_fields_on_every_read` (project-board, project-column) | Not run |
| AT-56.12 | C (CF-06, AC-24 rule 7) | ACC, chosen project custom fields with values on project and operational tasks | Reads the team board | No card shows a project custom field | CF-06, AC-24 rule 7 | `api/tests/test_card_values_api.py::test_project_field_never_on_team_board` | Not run |
| AT-56.13 | C (CF-06) | ACC and WEB, a task of P1, project custom fields of P1 that are not chosen for cards | Opens the task page | The task page shows every active project custom field of P1 | CF-06, KX-07 | `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order`, `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value" | Not run |

### AT-57 Retire and restore

Parent: C. Index: 3. Increment 3 part: forms, cards, values kept and restore, and board filters (spec 065, "Acceptance mapping", AT-57 row). New reports are Increment 5 (spec 065).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-57.1 | C (CF-09) | ACC, an organisation task field with a stored value on a task | Retires the field, then reads the task | The task page does not show the field | CF-09 | `api/tests/test_field_values_api.py::test_at60_retired_field_entry_without_values`, `api/tests/test_field_values_api.py::test_at56_detail_fields_in_order` | Not run |
| AT-57.2 | C (CF-09) | WEB, a task page with an open editor of a field | The field is retired and the page reloads the task | The editor and the field leave the task page | CF-09 | `web/src/TaskFields.test.tsx` "AT-57: a reload without the edited field closes its editor" | Not run |
| AT-57.3 | C (CF-09) | ACC, a project custom field with a stored value | Retires the field, then reads the active task fields for the create form | The list does not hold the retired field | CF-09 | `api/tests/test_fields_api.py::test_at57_retire_and_restore` | Not run |
| AT-57.4 | C (CF-09) | ACC, an organisation card field and a chosen project card field, both with values | Retires both fields, then reads the project board and the team board | The cards do not show the retired fields | CF-09, CF-06 | `api/tests/test_card_values_api.py::test_retired_fields_leave_cards` (four board reads) | Not run |
| AT-57.5 | C (CF-09) | ACC, a select field with values, a board read that filters by it | Retires the field, then reads the board with the same filter | The board does not filter by the retired field | CF-09, CF-13 | `api/tests/test_board_field_filters_api.py::test_at57_retired_field_is_ignored`, `api/tests/test_board_field_reads_api.py::test_at57_notice_on_every_read` | Not run |
| AT-57.6 | C (CF-09) | WEB, a board with a filter on a field | The field is retired and the board reloads its fields | The filter controls do not offer the retired field | CF-09, CF-13 | `web/src/BoardFieldFilters.test.tsx` "AT-107: a retired field loses its options, its filter value and its sort after view.refetch", `web/src/boardFieldFilters.test.ts` "AC-24 rule 7: a team board keeps organisation fields only, and no retired field" | Not run |
| AT-57.7 | C (CF-09) | ACC, a field with a stored value | Retires the field | The stored value stays in the database unchanged | CF-09 | `api/tests/test_fields_api.py::test_at57_retire_and_restore` | Not run |
| AT-57.8 | C (CF-09) | ACC, a field, the runtime database role of the API | Retires the field, then tries to delete the definition row | The definition stays in the database | CF-09 | `api/tests/test_fields_api.py::test_at57_retire_and_restore`, `api/tests/test_field_migration.py::test_runtime_role_limits` | Not run |
| AT-57.9 | C (CF-09) | ACC, a retired field | Restores the field | The field shows again in the active field list | CF-09 | `api/tests/test_fields_api.py::test_at57_retire_and_restore` | Not run |
| AT-57.10 | C (CF-09) | ACC, a retired field with a stored value on a task | Restores the field, then reads the task | The task shows the same value as before the retirement | CF-09 | Gap. Partial: `api/tests/test_fields_api.py::test_at57_retire_and_restore` checks the stored value in the database, not on the task read | Not run |
| AT-57.11 | C (CF-09) | ACC, after AT-57.5 | Restores the field, then reads the board with the same filter | The filter matches the same tasks as before the retirement | CF-09, CF-13 | `api/tests/test_board_field_filters_api.py::test_at57_retired_field_is_ignored` | Not run |
| AT-57.12 | C (CF-09) | ACC, WEB and E2E, an administrator, a retired organisation field | Restores the field | The field is active again | CF-09, CF-01 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited`, `web/src/AdminFields.test.tsx` "AT-57: Restore sends the restore of the retired field", `e2e/tests/field-admin.spec.ts` "AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field" | Not run |
| AT-57.13 | C (CF-09) | ACC and WEB, the project owner, a retired project custom field | Restores the field | The field is active again | CF-09, CF-01 | `api/tests/test_fields_api.py::test_at57_retire_and_restore`, `web/src/ProjectFields.test.tsx` "AT-57: the owner retires and restores a project field" | Not run |

### AT-58 Type changes and option removal mapping

Parent: C. Index: 3. Increment 3 part: the whole test, for task fields (spec 065, "Acceptance mapping", AT-58 row). The CF-10 job of packets 110 and 113 runs the conversions and the option mappings.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-58.1 | C (CF-10) | WORKER, a text field with values on tasks | Converts the field to long text | Every stored value stays the same | CF-10 | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` (text-long-text) | Not run |
| AT-58.2 | C (CF-10) | WORKER, a single-select field with values on tasks | Converts the field to multi-select | Every stored value keeps its option | CF-10 | `api/tests/test_field_change_api.py::test_at58_single_to_multi_select` | Not run |
| AT-58.3 | C (CF-10) | WORKER, a number field with values on tasks | Converts the field to text | Every stored value stays the same number in text form | CF-10 | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` (number-text) | Not run |
| AT-58.4 | C (CF-10) | WORKER, a date field with values on tasks | Converts the field to text | Every stored value stays the same date in text form | CF-10 | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` (date-text) | Not run |
| AT-58.5 | C (CF-10) | ACC, a field of each source type | Requests a type change that CF-10 does not allow | The system rejects the request | CF-10 | `api/tests/test_field_change_api.py::test_at58_other_changes_rejected` (8 pairs) | Not run |
| AT-58.6 | C (CF-10) | ACC, the same | Requests a type change that CF-10 does not allow | The message states that a new field is necessary | CF-10 | `api/tests/test_field_change_api.py::test_at58_other_changes_rejected` (8 pairs) | Not run |
| AT-58.7 | C (CF-10) | ACC, a select option used on tasks | Renames the option | Every place that uses the option shows the new label | CF-10 | Gap. Partial: `api/tests/test_fields_api.py::test_cf10_option_edits` checks the field definition only, not a task, card, filter or activity read | Not run |
| AT-58.8 | C (CF-10) | ACC, a select option used on tasks | Renames the option | The stored values do not change | CF-10 | Gap. Partial: `api/tests/test_fields_api.py::test_cf10_option_edits` checks that the option keeps its ID, but reads no stored task value | Not run |
| AT-58.9 | C (CF-10) | ACC, a select option with values | Removes the option without a mapping | The system rejects the removal | CF-10 | `api/tests/test_fields_api.py::test_cf10_option_edits`, `api/tests/test_field_change_api.py::test_option_removal_requests` | Not run |
| AT-58.10 | C (CF-10) | WORKER, a single-select option with values on several tasks | Removes the option with a mapping to another option, then the worker runs the job | Every affected task holds the target option | CF-10 | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` | Not run |
| AT-58.11 | C (CF-10) | WORKER, a multi-select option with values on several tasks | Removes the option with a mapping to empty, then the worker runs the job | No affected task holds the removed option, and a value with only that option is empty | CF-10 | `api/tests/test_field_change_api.py::test_multi_select_removal` | Not run |
| AT-58.12 | C (CF-10) | WORKER, an option removal request older than 24 hours, an outbox purge before the worker starts | The worker starts | The background job applies the mapping | CF-10, JOB-01 | Gap. Partial: `api/tests/test_outbox_purge_field_change.py::test_late_worker_start_dispatches_pending_change` checks that the relay creates the job, not that the job applies the mapping | Not run |
| AT-58.13 | C (CF-10) | WORKER, an option removal with values on several tasks | The job fails after it changed some tasks | Every task keeps its old value | CF-10, R-027 | Gap. Partial: `api/tests/test_field_change_process.py::test_sigkill_on_every_claim_ends_failed` and `api/tests/test_field_change_recovery.py::test_job_with_disclosure_lock_held` stop the job before it changes a value | Not run |
| AT-58.14 | C (CF-10) | WORKER, an option removal with values on several tasks | Reads the tasks while the job transaction is open | The read shows all old values or all new values, never a mix | CF-10, R-027 | Gap. Partial: `api/tests/test_field_change_recovery.py::test_value_writes_wait_bounded_while_job_holds_locks` holds the job transaction open, but reads no value before the commit | Not run |
| AT-58.15 | C (CF-10, CF-12) | WORKER, a conversion or an option removal with values on several tasks | The worker runs the job | Each changed task gets exactly one activity event | CF-10, CF-12, R-027 | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target`, `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` | Not run |
| AT-58.16 | C (CF-10) | WORKER, after AT-58.10 | Reads every task of the field | No task holds the removed option | CF-10 | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target`, `api/tests/test_field_change_api.py::test_multi_select_removal` | Not run |

### AT-59 Definition limits

Parent: C. Index: 3. Increment 3 part: the whole test, for the task record type and project custom fields on tasks (spec 065, "Acceptance mapping", AT-59 row).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-59.1 | C (CF-11) | ACC and WEB, 50 active organisation task fields | An administrator creates the 51st | The system rejects the field | CF-11 | `api/tests/test_fields_api.py::test_at59_organisation_limit`, `web/src/AdminFields.test.tsx` "AT-59: a create at the active field limit shows the limit next to Create" | Not run |
| AT-59.2 | C (CF-11) | ACC and WEB, 30 active project custom fields of P1 | The owner creates the 31st | The system rejects the field | CF-11 | `api/tests/test_fields_api.py::test_at59_project_limit`, `web/src/ProjectFields.test.tsx` "AT-59: the 31st project field shows the project limit next to Create" | Not run |
| AT-59.3 | C (CF-11) | ACC and WEB, a select field | Creates the field with 101 options, then edits a field of 100 options to add one | The system rejects each request | CF-11 | `api/tests/test_fields_api.py::test_at59_option_limit`, `web/src/AdminFields.test.tsx` "AT-59: the refusal of the 101st option names the option limit next to the options" | Not run |
| AT-59.4 | C (CF-11) | ACC, 49 active and 5 retired organisation task fields | An administrator creates the 50th active field | The system accepts the field | CF-11, CF-09 | `api/tests/test_fields_api.py::test_at59_organisation_limit` | Not run |
| AT-59.5 | C (CF-11) | ACC, 29 active and some retired project custom fields of P1 | The owner creates the 30th active field | The system accepts the field | CF-11, CF-09 | Gap. Partial: `api/tests/test_fields_api.py::test_at59_organisation_limit` checks retired organisation fields only | Not run |
| AT-59.6 | C (CF-11) | ACC and WEB, a retired organisation field, 50 active organisation task fields | An administrator restores the retired field | The system rejects the restore | CF-11, CF-09 | `api/tests/test_fields_api.py::test_at59_restore_at_limit`, `web/src/AdminFields.test.tsx` "AT-57, AT-59: a restore at the limit shows the limit in the Dialog and keeps it open" | Not run |
| AT-59.7 | C (CF-11) | ACC, a retired project custom field of P1, 30 active project custom fields of P1 | The owner restores the retired field | The system rejects the restore | CF-11, CF-09 | Gap. Partial: `api/tests/test_fields_api.py::test_at59_restore_at_limit` checks an organisation field only | Not run |

### AT-60 Custom field activity and audit

Parent: C. Index: 3. Increment 3 part: the whole test for tasks, with the activity entries of the CF-10 job (spec 065, "Acceptance mapping": I3-11, I3-12, I3-19).

The project and risk/issue parts wait for Increment 4 (spec 065, "Cases with no packet in Increment 3"). They are in DEFERRED.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-60.1 | C (CF-12) | ACC, an organisation single-select field "Priority" and a task with the value High | The owner changes the value to Low | Task activity has one entry for the field with the before value High and the after value Low | CF-12, ACT-01 | `api/tests/test_field_values_api.py::test_at79_value_activity` | Not run |
| AT-60.2 | C (CF-12) | ACC, two organisation text fields and a task with a value in one of them | The owner sets the empty field and clears the other field in one update | One activity entry holds both changes, each with its before and after value | CF-12, ACT-01 | `api/tests/test_field_values_api.py::test_set_and_clear_in_one_patch` | Not run |
| AT-60.3 | C (CF-12) | ACC, an organisation long text field and a task | The owner sets a long text value | Task activity has an edit entry for the field that shows no values | CF-12, ACT-01 | `api/tests/test_field_values_api.py::test_at79_value_activity` | Not run |
| AT-60.4 | C (CF-12) | ACC, a task with a stored long text value | The owner changes the long text value | The edit entry and the stored activity row hold no old text | CF-12, ACT-01 | Gap. Partial: `api/tests/test_field_values_api.py::test_at79_value_activity` sets a long text value once, so there is no old text to leave out | Not run |
| AT-60.5 | C (DEC-52.10) | ACC, a task with a value of an organisation text field, then the administrator retires the field | The owner reads the task activity | The entry shows the field label and "changed", with no values | CF-12, CF-09, DEC-52.10, AC-25 rule 22 | `api/tests/test_field_values_api.py::test_at60_retired_field_entry_without_values` | Not run |
| AT-60.6 | C (CF-10, CF-12) | WORKER, a single-select field with Low, Medium and High, two tasks with Low and one task with High | The administrator removes Low with the mapping to Medium, and the job runs | Each of the two changed tasks gets exactly one new activity entry | CF-10, CF-12, AT-58 | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` | Not run |
| AT-60.7 | C (CF-10, CF-12) | WORKER, the same | The same | The task with High gets no new activity entry | CF-10, CF-12, AT-58 | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` | Not run |
| AT-60.8 | C (CF-10, CF-12) | WORKER, a multi-select field and tasks that hold the removed option | The administrator removes the option with the mapping to empty, and the job runs | Each changed task gets exactly one new activity entry | CF-10, CF-12, AT-58 | Gap. Partial: `api/tests/test_field_change_api.py::test_multi_select_removal` checks the stored values only, not the activity entries | Not run |
| AT-60.9 | C (CF-10, CF-12) | WORKER, a text, number or date field with values on tasks | The administrator starts an allowed type conversion, and the job runs | Each task with a value gets exactly one new activity entry | CF-10, CF-12 | `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` | Not run |
| AT-60.10 | C (CF-12, AC-23) | ACC | The administrator creates an organisation task field | The administrator audit has a `field.created` entry for the field | CF-12, AC-23 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-60.11 | C (CF-12, AC-23) | ACC, an organisation task field | The administrator changes its "Contributors only" mark | The administrator audit has a `field.changed` entry with the before and after value | CF-12, AC-23 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-60.12 | C (CF-12, AC-23) | ACC, an active organisation task field | The administrator retires the field | The administrator audit has a `field.retired` entry for the field | CF-12, AC-23 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-60.13 | C (CF-12, AC-23) | ACC, a retired organisation task field | The administrator restores the field | The administrator audit has a `field.restored` entry for the field | CF-12, AC-23 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-60.14 | C (CF-12, CF-14) | ACC, a project custom field of Intranet refresh | The administrator promotes the field | The administrator audit has one `field.promoted` entry that names the field as it was before the promotion | CF-12, CF-14 | `api/tests/test_fields_api.py::test_cf14_promotion` | Not run |
| AT-60.15 | C (CF-12, AC-24) | ACC | The owner of Intranet refresh creates a project custom field on tasks | The administrator audit has an entry for the new field | CF-12, AC-24 | `api/tests/test_field_values_move.py::test_definition_audit_log_without_labels` | Not run |
| AT-60.16 | C (CF-12, AC-24) | ACC, a project custom field of Intranet refresh | The owner changes the label of the field | The administrator audit has a `field.changed` entry for the field | CF-12, AC-24 | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` makes the change but reads no audit entry | Not run |
| AT-60.17 | C (CF-12, AC-24) | ACC, an active project custom field of Intranet refresh | The owner retires the field | The administrator audit has a `field.retired` entry for the field | CF-12, AC-24 | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` makes the change but reads no audit entry | Not run |
| AT-60.18 | C (CF-12, AC-24) | ACC, a retired project custom field of Intranet refresh | The owner restores the field | The administrator audit has a `field.restored` entry for the field | CF-12, AC-24 | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` makes the change but reads no audit entry | Not run |
| AT-60.19 | C (CF-12, CF-10) | WORKER, a single-select field with three options | The administrator removes an option with a mapping | The administrator audit has a `field.option_removed` entry with the removed option and the target option | CF-12, CF-10 | `api/tests/test_field_change_api.py::test_at58_option_removal_maps_to_target` | Not run |
| AT-60.20 | C (CF-12, CF-10) | WORKER, a text, number or date field | The administrator starts an allowed type conversion | The administrator audit has an entry for the type change | CF-12, CF-10 | Gap. Partial: `api/tests/test_field_change_api.py::test_at58_conversions_keep_values` checks the values, the activity and the new type, but no audit entry | Not run |

### AT-61 Board filters, search and promotion

Parent: C. Index: 3 (report filter in 5, CSV in 6). Increment 3 part: board filters, the search regression, the promotion and its preview, and the promoted field in board filters. Spec 065, "Acceptance mapping", gives them to I3-11, I3-14, I3-16 and I3-17.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-61.1 | C (CF-13) | ACC, organisation single-select, multi-select, person and checkbox fields with values on Research tasks | The owner filters the project board and the team board by each field | Each board shows only the cards with a matching value | CF-13, KX-03 | `api/tests/test_board_field_filters_api.py::test_at61_option_filters_on_both_boards` | Not run |
| AT-61.2 | C (CF-13) | ACC, organisation date and number fields with values on Research tasks | The owner filters both boards by a date range and by a number range | Each board shows only the cards with a value inside the range, bounds included | CF-13, KX-03 | `api/tests/test_board_field_filters_api.py::test_at61_ranges_are_inclusive` | Not run |
| AT-61.3 | C (CF-13) | WEB, a project board with organisation fields of the six filterable types | Opens the filters | The filter bar has a control for single-select, multi-select, checkbox, date range, number range and person | CF-13, KX-03 | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" | Not run |
| AT-61.4 | C (CF-13) | E2E, a project with an organisation single-select field, an organisation number field and three tasks | The contributor filters the project board by an option and by a number range | The board shows only the matching task | CF-13, KX-03 | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "AT-61, AT-99: the project board filters by an option and by a number range") | Not run |
| AT-61.5 | C (CF-13) | ACC, organisation text, long text and URL fields with values | The owner filters both boards by each field | Each request gets the validation answer that names the parameter | CF-13 | `api/tests/test_board_field_filters_api.py::test_at61_text_types_refused` | Not run |
| AT-61.6 | C (CF-13) | WEB, a project board with an organisation text field and a long text field | Opens the filters | The filter bar has no control for the text field or the long text field | CF-13 | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" | Not run |
| AT-61.7 | C (CF-13) | WEB, a project board with an organisation URL field | Opens the filters | The filter bar has no control for the URL field | CF-13 | Gap. Partial: `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" has no URL field | Not run |
| AT-61.8 | C (CF-13) | ACC, a single-select project custom field of Research that is not on cards | The owner filters the Research project board by it | The board shows only the matching card, with no field notice | CF-13, KX-11, DEC-27 | `api/tests/test_board_field_filters_api.py::test_at72_project_field_scope` | Not run |
| AT-61.9 | C (CF-13) | WEB, a project board with a project custom field | Opens the filters | The filter bar has a control for the project custom field | CF-13 | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" | Not run |
| AT-61.10 | C (CF-13, AC-24 rule 7) | ACC, the same project custom field | The owner filters the team board by it | The team board ignores the filter as for an unknown key, with the field notice | CF-13, AC-24 | `api/tests/test_board_field_filters_api.py::test_at72_project_field_scope`, `api/tests/test_board_field_reads_api.py::test_at72_project_field_on_every_read` | Not run |
| AT-61.11 | C (CF-13, AC-24 rule 7) | WEB, a team board whose field list holds a project custom field | Opens the filters | The filter bar has no control for the project custom field | CF-13, AC-24 | `web/src/BoardFieldFilters.test.tsx` "AC-24 rule 7: the team board never offers a project field" | Not run |
| AT-61.12 | C (CF-13, AC-24 rule 7) | E2E, a project with a project custom field, and the team board of the contributor | Opens the team board filters | The filter bar has no control for the project custom field | CF-13, AC-24 | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "KX-11, AC-24 rule 7: the team board offers organisation fields only, and filters and sorts") | Not run |
| AT-61.13 | C (KX-01) | ACC, two To Do cards match a single-select filter | The owner reads the project board with the filter and a page size of 1 | The column total is 2, before pagination | KX-01, CF-13 | `api/tests/test_board_field_filters_api.py::test_at61_counts_before_pagination` | Not run |
| AT-61.14 | C (CF-13, FND-01) | ACC, a task whose text "Zanzibar7731" exists only in an organisation text field value | The owner searches for "Zanzibar7731" | The search returns no result | CF-13, FND-01 | `api/tests/test_board_field_filters_api.py::test_at61_search_ignores_custom_values` | Not run |
| AT-61.15 | C (CF-14) | ACC, a project custom field of Intranet refresh with a stored value on a task | The administrator promotes the field | The stored value stays unchanged | CF-14 | `api/tests/test_fields_api.py::test_cf14_promotion` | Not run |
| AT-61.16 | C (AC-24 rule 10) | ACC, a project custom field of Intranet refresh | The administrator reads the promotion preview | The preview states that the field becomes visible across the organisation | CF-14, AC-24 rule 10 | `api/tests/test_fields_api.py::test_cf14_promotion` | Not run |
| AT-61.17 | C (AC-24 rule 10) | WEB, a project custom field with options | The administrator opens the promotion dialog | The dialog states that the field becomes visible across the organisation, with its label and options | CF-14, AC-24 rule 10 | `web/src/ProjectFields.test.tsx` "AT-61: an administrator sees the promotion preview and promotes with the revision of the preview" | Not run |
| AT-61.18 | P (spec 065 section f, DEC-52.16) | ACC and WEB, the field changes after the administrator reads the preview | The administrator confirms the promotion | The promotion does not save, and the administrator gets a new preview | CF-14 | `api/tests/test_fields_api.py::test_cf14_promotion_refusals`, `web/src/ProjectFields.test.tsx` "AT-61: a field change after the preview gives a new preview before the promotion" | Not run |
| AT-61.19 | C (CF-14) | E2E, the owner creates a single-select project custom field | The administrator promotes it through the dialog | The field shows in the active organisation fields | CF-14 | `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it" | Not run |
| AT-61.20 | C (CF-14, RCF-01) | ACC, a single-select project custom field of Research with a value on a card | The administrator promotes it, then the owner filters the team board by it | The team board shows only the matching card, with no field notice | CF-14, CF-13 | `api/tests/test_board_field_filters_api.py::test_at61_promoted_field_in_board_filters` | Not run |
| AT-61.21 | C (CF-14, CF-13) | ACC, a text project custom field of Research with a value, promoted by the administrator | The owner filters the team board by it | The request gets the validation answer that names the parameter | CF-14, CF-13 | `api/tests/test_board_field_filters_api.py::test_at61_promoted_field_in_board_filters` | Not run |
| AT-61.22 | C (CF-14) | ACC, a promoted text field and a task that holds a value in it | The owner reads the task detail | The task detail shows the field with its value | CF-14 | Gap. Partial: `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` reads a promoted text field in the detail of a moved task that holds no value | Not run |

### AT-97 Board Sort by

Parent: C. Index: 2 (custom fields in 3). Increment 3 part: the custom field sort options, the CF-15 type orders, the person sort and empty values last in both directions. Also the team board options (organisation fields only), and no custom field sort in My tasks and search. Spec 065, "Acceptance mapping", gives them to I3-16 and I3-17.

The Increment 2 catalogue has AT-97.1 to AT-97.13 for the standard fields. Its section 10 and open item 1 move these parts to Increment 3. The new cases start at AT-97.14.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-97.14 | C (KX-11, DEC-27) | WEB, a project board with organisation fields of every type and one project custom field, none on cards | Reads the Sort by options | The options are the five standard options, then every sortable field, also the fields that are not on cards | KX-11, CF-15, DEC-27 | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" | Not run |
| AT-97.15 | C (KX-11, DEC-27) | ACC, a number project custom field of Research that is not on cards | The owner sorts the Research project board by it | The column has the order of the field, with no field notice | KX-11, DEC-27 | `api/tests/test_board_field_sort_api.py::test_at97_team_board_offers_organisation_fields_only` | Not run |
| AT-97.16 | C (KX-11) | ACC, the same project custom field | The owner sorts the team board by it | The team board shows the manual order with the field notice | KX-11, AC-24 rule 7 | `api/tests/test_board_field_sort_api.py::test_at97_team_board_offers_organisation_fields_only` | Not run |
| AT-97.17 | C (KX-11) | WEB, a team board whose field list holds a project custom field | Reads the Sort by options | The options hold no project custom field | KX-11, AC-24 rule 7 | `web/src/BoardFieldFilters.test.tsx` "AC-24 rule 7: the team board never offers a project field" | Not run |
| AT-97.18 | C (KX-11) | E2E, a project with a project custom field, and the team board of the contributor | Reads the Sort by options of the team board | The options hold no project custom field | KX-11, AC-24 rule 7 | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "KX-11, AC-24 rule 7: the team board offers organisation fields only, and filters and sorts") | Not run |
| AT-97.19 | C (CF-15) | ACC, an organisation text field with values in mixed letter case | The owner sorts both boards by it, ascending and descending | Each column has the alphabetical order of that direction, and the order ignores letter case | CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts` (text case) | Not run |
| AT-97.20 | C (CF-15) | ACC, an organisation URL field with values in mixed letter case | The owner sorts both boards by it, ascending and descending | Each column has the alphabetical order of that direction, and the order ignores letter case | CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts` (url case) | Not run |
| AT-97.21 | C (CF-15) | ACC, an organisation number field with values such as 9.5, 10 and -1000 | The owner sorts both boards by it, ascending and descending | Each column has the numeric order of that direction | CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_number_and_date_sorts` | Not run |
| AT-97.22 | C (CF-15) | ACC, an organisation date field | The owner sorts both boards by it, ascending and descending | Each column has the date order of that direction | CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_date_sort` | Not run |
| AT-97.23 | C (CF-15) | ACC, an organisation checkbox field with checked, unchecked and empty cards | The owner sorts both boards by it, ascending and descending | Unchecked cards come first in ascending order, and checked cards come first in descending order | CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_checkbox_sort` | Not run |
| AT-97.24 | C (CF-15) | ACC, a single-select field with the option order Zeta, Alpha | The owner sorts both boards by it, ascending and descending | Each column has the option order of the field, not the alphabetical order of the labels | CF-15 | `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order` | Not run |
| AT-97.25 | C (CF-15, DEC-27) | PEOPLE21, an organisation person field with one person on each of several cards | The owner sorts both boards by it, ascending and descending | Each column has the order of the display names of that direction | CF-15, DEC-27 | `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` | Not run |
| AT-97.26 | C (DEC-27) | PEOPLE21, cards with several people in one person value, one card with 20 people | The owner sorts both boards by the person field | Each card sorts by the alphabetically first display name among its people | CF-15, DEC-27 | `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` | Not run |
| AT-97.27 | C (CF-15) | ACC, an organisation long text field | The owner sorts both boards by it | Each request gets the validation answer of `sort` | CF-15 | `api/tests/test_board_field_sort_api.py::test_at99_unsortable_types_refused` (long_text case) | Not run |
| AT-97.28 | C (CF-15) | ACC, an organisation multi-select field | The owner sorts both boards by it | Each request gets the validation answer of `sort` | CF-15 | `api/tests/test_board_field_sort_api.py::test_at99_unsortable_types_refused` (multi_select case) | Not run |
| AT-97.29 | C (CF-15) | WEB, a project board with an organisation long text field | Reads the Sort by options | The options hold no long text field | CF-15 | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" | Not run |
| AT-97.30 | C (CF-15) | WEB, a project board with an organisation multi-select field | Reads the Sort by options | The options hold no multi-select field | CF-15 | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" | Not run |
| AT-97.31 | C (KX-11) | ACC, cards with and without a value for each sortable type | The owner sorts both boards by the field in ascending order | The cards without a value are last | KX-11, CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_number_and_date_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_date_sort`, `api/tests/test_board_field_sort_api.py::test_at97_checkbox_sort`, `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order`, `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` | Not run |
| AT-97.32 | C (KX-11) | ACC, the same | The owner sorts both boards by the field in descending order | The cards without a value are last | KX-11, CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_number_and_date_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_date_sort`, `api/tests/test_board_field_sort_api.py::test_at97_checkbox_sort`, `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order`, `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` | Not run |
| AT-97.33 | C (KX-11) | E2E, a project with a number field and three tasks, one without a value | The contributor sorts the project board by the number field, ascending and then descending | The task without a value is last in both directions | KX-11, CF-15 | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "AT-97: the project board sorts by the number field, empty values last") | Not run |
| AT-97.34 | C (KX-11, R-022) | ACC, unchanged data and more cards than one page | The owner reads every page of a column sorted by a custom field, on both boards | No card is missing or repeated | KX-11 | `api/tests/test_board_field_sort_api.py::test_at97_text_and_url_sorts`, `api/tests/test_board_field_sort_api.py::test_at97_person_sort_first_name` | Not run |
| AT-97.35 | C (KX-11, R-024) | WEB, a project board | Selects a custom field sort | The board says that drag to reorder is off and that cards with no value come last | KX-11 | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" | Not run |
| AT-97.36 | C (KX-11, R-024) | WEB, a project board | Selects a custom field sort | Drag-to-reorder in a column is off | KX-11 | Gap. Partial: `web/src/BoardDrop.test.tsx` "a sorted drop in another column sends no drop position" uses the title sort, not a custom field sort | Not run |
| AT-97.37 | C (KX-11, KX-07) | WEB, a project board | Selects a custom field sort and a direction | The sort and the direction are in the page address | KX-11, KX-07 | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" | Not run |
| AT-97.38 | C (KX-11, KX-07) | E2E, a project board sorted by a custom field, and a task detail opened from it | Selects Back to board | The board keeps the custom field sort | KX-11, KX-07 | `e2e/tests/field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" (step "AT-97: the project board sorts by the number field, empty values last") | Not run |
| AT-97.39 | C (DEC-24) | ACC | The owner reads My tasks with a custom field sort | The request gets the validation answer of `sort` | KX-11, DEC-24 | `api/tests/test_board_field_filters_api.py::test_at97_my_tasks_and_search_refuse_fields` (My tasks `sort` case) | Not run |
| AT-97.40 | C (DEC-24) | ACC | The owner searches with a custom field sort | The request gets the validation answer of `sort` | KX-11, DEC-24 | `api/tests/test_board_field_filters_api.py::test_at97_my_tasks_and_search_refuse_fields` (search `sort` case) | Not run |
| AT-97.41 | C (DEC-24) | WEB, My tasks with organisation fields present | Reads the controls of My tasks | My tasks offers no sort by a custom field | KX-11, DEC-24 | Gap | Not run |
| AT-97.42 | C (DEC-24) | WEB, the search page with organisation fields present | Reads the controls of the search page | The search page offers no sort by a custom field | KX-11, DEC-24 | Gap | Not run |

### AT-99 Custom fields as due date, priority and labels

Parent: C. Index: 3 (flags in 5). Increment 3 part: the whole test, except the attention flags (spec 065, "Acceptance mapping": I3-12, I3-16, I3-17).

The FIX-01 data of packet 112 holds the organisation task fields "Due date" (date), "Priority" (single-select) and "Labels" (multi-select), with past, today and future dates.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-99.1 | C (DEC-21, CF-03) | ACC, an organisation date field and a task | The owner sets a date value | The value is stored and reads back unchanged | DEC-21, CF-03 | `api/tests/test_field_values_api.py::test_at55_value_at_limit_stored` (date case) | Not run |
| AT-99.2 | C (DEC-21, CF-03) | ACC, an organisation single-select field and a task | The owner sets an option | The value is stored and reads back unchanged | DEC-21, CF-03 | `api/tests/test_field_values_api.py::test_cf03_select_values` | Not run |
| AT-99.3 | C (DEC-21, CF-03) | ACC, an organisation multi-select field and a task | The owner sets two options | The value is stored and reads back unchanged | DEC-21, CF-03 | `api/tests/test_field_values_api.py::test_cf03_select_values` | Not run |
| AT-99.4 | C (DEC-21) | WEB, a task page with a date field "Due" | Sets a date in the editor and saves | The client sends the date value with If-Match | DEC-21, KX-07 | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (date case) | Not run |
| AT-99.5 | C (DEC-21) | WEB, a task page with a single-select field "Priority" | Changes the option in the editor and saves | The client sends the new value with If-Match | DEC-21, KX-07 | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (single_select case) | Not run |
| AT-99.6 | C (DEC-21) | WEB, a task page with a multi-select field | Adds an option in the editor and saves | The client sends the option list with If-Match | DEC-21, KX-07 | `web/src/TaskFields.test.tsx` "AT-55: the $type editor writes its value with If-Match" (multi_select case) | Not run |
| AT-99.7 | C (DEC-21, CF-13) | ACC, date, single-select and multi-select fields with values on four Research cards | The owner filters both boards by a date range, a priority option and a label together | Each board shows only the card that matches all three filters | DEC-21, CF-13 | `api/tests/test_board_field_filters_api.py::test_at99_due_date_priority_and_labels` | Not run |
| AT-99.8 | C (DEC-21, CF-13) | I3DATA, the Platform team board | The contributor filters the team board by one "Priority" option | The team board shows only the task with that option, with no field notice | DEC-21, CF-13 | `api/tests/test_increment3_fixture.py::test_team_board_reads_the_data` | Not run |
| AT-99.9 | C (DEC-21, CF-13) | WEB, a project board with a date field, a single-select field and a multi-select field | Opens the filters | The filter bar has a date range control, a single-select control and a multi-select control | DEC-21, CF-13 | `web/src/BoardFieldFilters.test.tsx` "AT-61, AT-99: the six filter controls send their parameters, and the address holds no range" | Not run |
| AT-99.10 | C (DEC-21, CF-15) | ACC, an organisation date field with values on cards | The owner sorts both boards by the date field | Each column has the date order, with empty values last | DEC-21, CF-15 | `api/tests/test_board_field_sort_api.py::test_at97_date_sort` | Not run |
| AT-99.11 | C (DEC-21, CF-15) | I3DATA, the Platform team board | The contributor sorts the team board by "Due date" in ascending order | The two earliest due dates come first | DEC-21, CF-15 | `api/tests/test_increment3_fixture.py::test_team_board_reads_the_data` | Not run |
| AT-99.12 | C (DEC-21, CF-15) | ACC, a single-select field "Priority" with values on cards | The owner sorts both boards by "Priority" | Each column has the option order of the field | DEC-21, CF-15 | `api/tests/test_board_field_sort_api.py::test_at99_single_select_option_order` | Not run |
| AT-99.13 | C (CF-15, R-046) | ACC, a multi-select field | The owner sorts both boards by it | Each request gets the validation answer of `sort` | CF-15 | `api/tests/test_board_field_sort_api.py::test_at99_unsortable_types_refused` (multi_select case) | Not run |
| AT-99.14 | C (CF-15, R-046) | WEB, a project board with a multi-select field | Reads the Sort by options | The options hold no multi-select field | CF-15 | `web/src/BoardFieldFilters.test.tsx` "AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person" | Not run |
| AT-99.15 | C (DEC-21) | I3DATA, tasks with a past, a today and a near "Due date" | The tester reads the system after the dates pass | No deadline reminder exists for any of the tasks | DEC-21, CF-15 note | Gap | Not run |
| AT-99.16 | C (DEC-21) | I3DATA, tasks with assignees and a past, a today and a near "Due date" | The tester reads the notifications of the assignees after the dates pass | No notification refers to these tasks | DEC-21, CF-15 note | Gap. Partial: `api/tests/test_field_values_api.py::test_at99_value_change_notifies_nobody` sets one future date and reads the notifications right after the write | Not run |
| AT-99.17 | C (DEC-21) | ACC, a task with an assignee and a "Priority" single-select field | The owner changes "Priority" | No notification is written | DEC-21 | Gap. Partial: `api/tests/test_field_values_api.py::test_at99_value_change_notifies_nobody` changes a date field only | Not run |
| AT-99.18 | C (DEC-21) | ACC, a task with an assignee and a "Labels" multi-select field | The owner changes "Labels" | No notification is written | DEC-21 | Gap. Partial: `api/tests/test_field_values_api.py::test_at99_value_change_notifies_nobody` changes a date field only | Not run |
| AT-99.19 | C (DEC-21) | I3DATA, tasks with "Due date", "Priority" and "Labels" values | The tester reads the task detail and the board cards | The system shows the values only as custom fields, not as a built-in task due date, priority or labels | DEC-21, CF-15 note | Gap | Not run |

### AT-122 Person-field cardinality and picker

Parent: C / P. Index: 3. Increment 3 part: the whole test (spec 065, "Acceptance mapping": I3-13, I3-15, I3-19).

The 20-person and 21-person cases use the N-021 fixture (06, section 4). The single-to-multiple change runs in the CF-10 job.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-122.1 | C (CF-16, DEC-28.3) | ACC, an organisation person field set to single and a task | The owner saves a value with one person | The value is stored | CF-16, DEC-28.3 | `api/tests/test_person_values_api.py::test_at122_single_field_takes_one_person` | Not run |
| AT-122.2 | C (CF-16, DEC-28.3) | ACC, the same | The owner saves a value with two people | The system rejects the value, and nothing is stored | CF-16, DEC-28.3 | `api/tests/test_person_values_api.py::test_at122_single_field_takes_one_person` | Not run |
| AT-122.3 | C (CF-16, CF-11, DEC-28.3) | PEOPLE21, an organisation person field set to multiple and a task | The owner saves a value with 20 people of the fixture | The value with the 20 people is stored | CF-16, CF-11, N-021 | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` | Not run |
| AT-122.4 | C (CF-16, CF-11, DEC-28.3) | PEOPLE21, the same task with 20 stored people | The owner saves a value with all 21 people of the fixture | The system rejects the value | CF-16, CF-11, N-021 | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` | Not run |
| AT-122.5 | P (01, section 12.1) | PEOPLE21, after AT-122.4 | The owner reads the stored value | The 20 stored people stay, and the rejection names the field key and label | CF-16, AT-55 | `api/tests/test_person_values_api.py::test_at122_twenty_people_stored_twenty_one_refused` | Not run |
| AT-122.6 | C (N-021) | PEOPLE21 | Reads the people that the picker offers | At least 21 enabled people are eligible for the picker | N-021, CF-16 | `api/tests/test_people_api.py::test_n021_fixture_has_21_eligible_people` | Not run |
| AT-122.7 | C (N-021) | I3DATA | Reads the multiple person field "Stakeholders" of the fixture | One task holds 20 people in that field | N-021, FIX-01 | `api/tests/test_increment3_fixture.py::test_person_fixture` | Not run |
| AT-122.8 | C (CF-16, DEC-37.3) | ACC, an organisation person field set to multiple and a task | The owner saves a value with the same person twice, also in another letter case | The system rejects the value | CF-16 | `api/tests/test_person_values_api.py::test_at122_duplicate_person_refused` | Not run |
| AT-122.9 | C (CF-08, DEC-28.3) | PEOPLE21, a person field and a task | The owner searches the picker | The picker answer holds no email address | CF-08, CF-16, DEC-28.3 | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` | Not run |
| AT-122.10 | C (CF-16, DEC-37.3) | PEOPLE21, the same | The owner reads every page of the picker | Each result holds only the user ID, the name and the team names | CF-16, AC-26 rule 9 | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` | Not run |
| AT-122.11 | C (CF-16, DEC-37.3) | PEOPLE21, the same | The owner reads every page of the picker | No result holds a role, an account state or a project membership | CF-16, AC-26 rule 9 | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` | Not run |
| AT-122.12 | C (CF-16, DEC-37.3) | ACC, an organisation person field and no task yet | A Contributor, the owner and the administrator search the picker for a new operational task | Each result holds only the user ID, the name and the team names | CF-16, AC-26 rule 8 | `api/tests/test_people_operational_api.py::test_operational_search_allowed` | Not run |
| AT-122.13 | C (CF-08, DEC-28.3) | ACC, a suspended user, then a second user suspended after the first read | The owner reads every page of the picker | The picker lists no suspended user | CF-08 | `api/tests/test_people_api.py::test_at80_enabled_users_only`, `api/tests/test_people_operational_api.py::test_operational_search_excludes_inactive` | Not run |
| AT-122.14 | C (CF-16) | WEB, a task page with a person field | Searches the picker by name | Each offered person shows the name and the team names only | CF-16, AC-26 rule 9 | `web/src/PersonPicker.test.tsx` "AT-122: the picker searches by name, page by page, and adds people" | Not run |
| AT-122.15 | C (CF-16, DEC-28.3) | WEB or E2E, a task page with a person field | Searches the picker and reads the screen | The screen shows no email address | CF-16, DEC-28.3 | Gap. Partial: `web/src/PersonPicker.test.tsx` "AT-122: the picker searches by name, page by page, and adds people" stubs answers that hold no email, and asserts no absence | Not run |
| AT-122.16 | C (CF-16) | WEB, a single person field with one chosen person | Chooses another person | The new person replaces the old person | CF-16 | `web/src/PersonPicker.test.tsx` "AT-122: a single person field replaces the chosen person" | Not run |
| AT-122.17 | C (CF-16, CF-11) | WEB, a multiple person field with 20 chosen people | Searches the picker | The picker offers no 21st person | CF-16, CF-11 | `web/src/PersonPicker.test.tsx` "AT-122: a multiple field offers no 21st person" | Not run |
| AT-122.18 | C (CF-08) | WEB, a person field with a stored inactive person | Searches the picker | The picker does not offer the inactive person again | CF-08 | `web/src/PersonPicker.test.tsx` "AT-122: a stored inactive person shows as inactive and is never offered again" | Not run |
| AT-122.19 | C (CF-16) | E2E, a task with a person field | The contributor picks a person and saves | The task page shows the chosen person | CF-16 | `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" (step "AT-122: the picker adds a person") | Not run |
| AT-122.20 | C (CF-16, CF-10, DEC-31.4) | WORKER, a single person field with a stored person | The administrator changes the field to multiple, and the job runs | The field is multiple and the stored person stays | CF-16, CF-10 | `api/tests/test_field_change_api.py::test_at122_single_to_multiple_people` | Not run |
| AT-122.21 | C (CF-16, CF-10, DEC-31.4) | WORKER, a multiple person field | The administrator changes the field to single | The system rejects the change, and the field stays multiple | CF-16, CF-10 | `api/tests/test_field_change_api.py::test_at122_single_to_multiple_people` | Not run |
| AT-122.22 | C (CF-16, DEC-37.3) | WORKER, the same | The same | The rejection message states that a new field is necessary | CF-16, CF-10 | `api/tests/test_field_change_api.py::test_at122_single_to_multiple_people` | Not run |

### AT-123 Custom values on a project move

Parent: C. Index: 3. Increment 3 part: the move, the preview, the activity, the audit and the refused combined `PATCH`. Also the board filters and the promotion after the move. Spec 065, "Acceptance mapping", gives them to I3-11, I3-12 and I3-16.

Setup of AT-123.1 to AT-123.15: a task in Intranet refresh (P1) has an organisation text value. It also has a value of a project custom field of P1. The owner moves it to Research (P2), unless the case says otherwise.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-123.1 | C (CF-17, DEC-37.3) | ACC, the task in P1 | The owner reads the move options | The preview names the P1 fields whose values the move removes | CF-17, DEC-37.3 | `api/tests/test_field_values_move.py::test_cf17_preview_names_removed_fields` | Not run |
| AT-123.2 | C (CF-17, DEC-37.3) | WEB, the task in P1 with a P1 field value | The owner starts a move to P2 | The confirmation states that the move removes the values of the named P1 fields | CF-17, DEC-37.3 | Gap | Not run |
| AT-123.3 | C (DEC-28.1, AC-25 rule 23) | ACC, the task in P1 | The owner moves the task to P2 | The task holds no value of a P1 project custom field | CF-17, DEC-28.1 | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` | Not run |
| AT-123.4 | C (DEC-28, 01 section 5.1) | ACC, the same | The same | The organisation field value stays unchanged | CF-17, DEC-28 | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` | Not run |
| AT-123.5 | C (CF-17) | ACC, the task in P1 with a value of a P1 field that is retired | The owner moves the task to P2 | The task holds no value of the retired P1 field | CF-17, CF-09 | `api/tests/test_field_values_move.py::test_cf17_move_removes_retired_field_value` | Not run |
| AT-123.6 | C (CF-17, DEC-37.3) | ACC, after the move | The owner and a Contributor of P2 read the task activity | The activity has an entry that records the removal and names the source project | CF-17, CF-12 | `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` | Not run |
| AT-123.7 | C (DEC-28.1, AC-25 rule 23) | ACC, after the move | The owner and a Contributor of P2 read the task activity | The activity holds no removed value | CF-17, AC-25 rule 23 | `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` | Not run |
| AT-123.8 | C (DEC-28.1, AC-25 rule 23) | ACC, after the move | The owner and a Contributor of P2 read the task detail through the API | The task detail holds no removed value | CF-17, AC-25 rule 23 | `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` | Not run |
| AT-123.9 | C (DEC-28.1, AC-25 rule 23) | WEB, the task page open with the P1 field values and an open field editor | The live hub sends the project move frame | The task page removes the P1 field values and closes the editor | CF-17, AC-25 rule 23 | `web/src/TaskFields.test.tsx` "AT-107: a project move frame removes the project field values and the open editor" | Not run |
| AT-123.10 | C (DEC-28.1, AC-25 rule 23) | ACC, a card in Research with a value of a Research single-select field | The owner moves the task to Intranet refresh, then filters both boards by that value | No board filter finds the moved task by the removed value | CF-17, CF-13 | `api/tests/test_board_field_filters_api.py::test_at123_moved_task_leaves_filters` | Not run |
| AT-123.11 | C (DEC-28.1, AC-25 rule 23) | ACC, after the move | The administrator reads the audit of the task | The audit entry holds the removed values | CF-17, AC-25 rule 23 | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` | Not run |
| AT-123.12 | C (DEC-28.1, CF-14) | ACC, after the move | The administrator promotes the P1 field to an organisation field | The moved task has no value in the promoted field | CF-17, CF-14 | `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` | Not run |
| AT-123.13 | C (DEC-28.1, CF-14) | ACC, after AT-123.12 | The owner and a Contributor read the task detail and the activity | No removed value shows | CF-17, CF-14, AC-25 rule 23 | `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` | Not run |
| AT-123.14 | C (DEC-28.1, AC-25 rule 23) | ACC, after the move | The owner moves the task back to P1 | The task holds no removed value | CF-17 | `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` | Not run |
| AT-123.15 | C (DEC-28.1, AC-25 rule 23) | ACC, the task in P1 | The owner moves the task to no project (operational work) | The task holds no value of a P1 project custom field | CF-17 | `api/tests/test_field_values_move.py::test_cf17_move_to_operational_removes` | Not run |
| AT-123.16 | P (spec 065 round 7, DEC-52.16) | ACC, the task in P1 | The owner sends one task update with `project_id` and `custom_values` | The request gets `422 link_with_detail_change` | CF-17, DEC-54.2 | `api/tests/test_field_values_move.py::test_at123_combined_patch_refused` | Not run |
| AT-123.17 | P (spec 065 round 7, DEC-52.16) | ACC, the same | The same | The project link, the stored values and the revisions do not change | CF-17, DEC-54.2 | `api/tests/test_field_values_move.py::test_at123_combined_patch_refused` | Not run |

## 7. Access parents (03-access-control, section 5)

### AT-15 Removal of access routes

Parent: P. Index: 1 (tasks in 2, comments in 3). Increment 3 part: the direct comment requests.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-15.8 | P (D-02, AC-04) | ACC, a Contributor with a direct grant and team access to restricted project Research, and an own comment on a Research task | Removes one route, then reads the discussion | The read succeeds | D-02, AC-04, AC-09 | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` | Not run |
| AT-15.9 | P (D-02, AC-04) | ACC, the same | Removes one route, then adds a comment | The add succeeds | D-02, AC-04, AC-09 | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` | Not run |
| AT-15.10 | P (D-02, AC-04) | ACC, the same | Removes one route, then edits the own comment | The edit succeeds | D-02, AC-04, CO-01 | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` | Not run |
| AT-15.11 | P (D-02, AC-04) | ACC, after the last route goes | Reads the discussion directly | The request gets the answer for a missing task | D-02, AC-04, POL-01 | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access`, `api/tests/test_comments_api.py::test_at15_author_loses_access` | Not run |
| AT-15.12 | P (D-02, AC-04) | ACC, after the last route goes | Sends a comment add directly | The request gets the answer for a missing task | D-02, AC-04, POL-01 | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access` | Not run |
| AT-15.13 | P (D-02, AC-04) | ACC, after the last route goes | Sends an edit of the own comment directly | The request gets the answer for a missing task | D-02, AC-04, POL-01 | `api/tests/test_comments_api.py::test_at15_one_route_keeps_access`, `api/tests/test_comments_api.py::test_at15_author_loses_access` | Not run |

### AT-16 Ungranted user and restricted tasks

Parent: C. Index: 1 (My tasks and task create form in 2, team board in 3). Increment 3 part: the team board (spec 065, acceptance mapping, I3-01).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-16.8 | C (AC-03, AC-04, AC-18) | ACC, a Platform task of restricted project Private budget, assigned to a Platform Contributor without a grant | The Contributor reads the Platform team board | The task is absent from the cards | AC-03, AC-04, AC-18, POL-01 | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent` | Not run |
| AT-16.9 | C (AC-03, AC-04, AC-18) | ACC, the same | The Contributor reads the Platform team board | The To Do total does not count the task | AC-03, AC-18, POL-01 | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent` | Not run |
| AT-16.10 | C (AC-03, AC-18) | ACC, the same | The Contributor reads the project choices of the Platform team board | Private budget is absent from the choices | AC-03, AC-18, POL-01 | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent` | Not run |
| AT-16.11 | C (AC-03, AC-18) | ACC, a Platform To Do column with five cards, two of them in Private budget, and a Platform Contributor without a grant | The Contributor pages the column one card at a time | No page holds a Private budget card | AC-03, AC-18, KX-01 | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent_from_paging` | Not run |
| AT-16.12 | C (AC-03, AC-18) | ACC, the same | The Contributor reads each column page | Each page total excludes the Private budget cards | AC-03, AC-18, KX-01 | `api/tests/test_team_board_api.py::test_at16_restricted_task_absent_from_paging` | Not run |
| AT-16.13 | C (AC-03, AC-18) | ACC, a Platform Contributor without a grant to Private budget | Filters the Platform team board by Private budget | The answer is the same as for an unknown project | AC-18, POL-01 | `api/tests/test_team_board_filters_api.py::test_restricted_project_same_as_unknown` | Not run |
| AT-16.14 | C (AC-03, AC-18) | ACC, a Platform Contributor without a grant has loaded the first page of To Do. Then two Private budget tasks enter the column before and after the loaded range | Reads the next page with the cursor | The page answers with no conflict, and its total does not count the hidden tasks | AC-03, AC-18, DEC-40 | `api/tests/test_team_board_filters_api.py::test_hidden_card_gives_no_conflict` | Not run |
| AT-16.15 | C (AC-03, AC-04, AC-18) | E2E, B (a Platform Contributor without a grant) has the Platform team board open | A creates five tasks of a restricted project with team Platform | No card of the restricted project shows on the team board of B | AC-03, AC-18 | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A changes tasks of the restricted project: B sees nothing of them (AT-100)") | Not run |

### AT-18 Permitted project-link change

Parent: C. Index: 2 (comments in 3). Increment 3 part: comments persist after a link change.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-18.7 | C (AC-15) | ACC, a task of restricted project Private budget with a comment. The owner moves it to Research with the preview token | Reads the discussion after the change | The discussion holds the same comment | AC-15, AC-09 | `api/tests/test_link_preview_api.py::test_at18_comments_persist_after_link` | Not run |
| AT-18.8 | C (AC-15, AC-04) | ACC, the same, and a Contributor who reads Research but not Private budget | The Contributor reads the discussion after the change | The read succeeds, because destination visibility applies | AC-15, AC-04 | `api/tests/test_link_preview_api.py::test_at18_comments_persist_after_link` | Not run |

### AT-38 Viewer is read-only

Parent: C. Index: 1 (write attempts and task read in 2, comments in 3, archive, progress updates and risks/issues in 4). Increment 3 part: the comment attempts.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-38.12 | C (AC-02, AC-09) | ACC, a Portfolio viewer who knows a task ID | Sends a comment add directly | The request gets the answer for a missing task | AC-02, AC-09 | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` | Not run |
| AT-38.13 | C (AC-02, AC-09) | ACC, the same | Sends a comment add directly | No comment is stored | AC-02, AC-09 | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` | Not run |
| AT-38.14 | C (AC-02, AC-09) | ACC, a Portfolio viewer who knows the ID of a comment | Sends a comment edit directly | The request is denied | AC-02, AC-09 | Gap | Not run |
| AT-38.15 | C (AC-02, AC-09) | ACC, the same | Sends a hide and an unhide request directly | Each request is denied | AC-02, AC-09 | Gap | Not run |
| AT-38.16 | C (AC-02, CO-01) | WEB, a Portfolio viewer and a task page answer with a comment | Reads the Discussion section | The section offers no comment box and no comment control | AC-02, CO-01 | `web/src/TaskDiscussion.test.tsx` "CO-01: a Portfolio viewer gets no comment controls" | Not run |

### AT-41 Viewer task counts without details

Parent: C. Index: 1 (counts, project board and task routes in 2, team board and discussion in 3). Increment 3 part: the team board and the discussion.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-41.12 | C (AC-02) | ACC, a Portfolio viewer who is a member of team Data, and a viewer with no membership | Reads each team board route of Data (board, column page, people, projects) | Each request gets the answer for a missing record | AC-02, AC-18, POL-01 | `api/tests/test_team_board_api.py::test_at41_viewer_gets_missing_record`, `api/tests/test_team_board_api.py::test_denied_reader_gets_404_before_input_checks` | Not run |
| AT-41.13 | C (AC-02) | WEB, a Portfolio viewer | Reads the navigation | No Team boards link shows | AC-02 | `web/src/teamBoardNav.test.tsx` "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found" | Not run |
| AT-41.14 | C (AC-02) | WEB, a Portfolio viewer | Opens a team board address | The not-found message shows and no board shows | AC-02 | `web/src/teamBoardNav.test.tsx` "AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found", `web/src/TeamBoard.test.tsx` "AT-41: a 404 gives %s the not-found message and no board" (a Portfolio viewer) | Not run |
| AT-41.15 | C (AC-02) | ACC, a Portfolio viewer who knows a task ID | Reads the discussion of the task directly | The request gets the answer for a missing task | AC-02, AC-09, POL-01 | `api/tests/test_comments_api.py::test_at38_at41_viewer_gets_missing_task` | Not run |
| AT-41.16 | C (AC-02) | ACC, a Portfolio viewer who knows a task ID | Reads the project-link options, which hold the discussion | The request gets the answer for a missing task | AC-02, AC-15, POL-01 | `api/tests/test_project_link_options.py::test_unreadable_task` | Not run |
| AT-41.17 | C (AC-02) | ACC, a Portfolio viewer who knows a task ID | Reads a page of the project-link preview comments | The request gets the answer for a missing task | AC-02, AC-15, POL-01 | Gap. Partial: `api/tests/test_link_preview_api.py::test_preview_page_cursor_rules` sends the request as a Contributor without access, not as a Portfolio viewer | Not run |
| AT-41.18 | C (AC-02) | E2E, a Portfolio viewer | Opens the address of a task page | No Discussion section shows | AC-02, CO-01 | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" (step "CO-01: a Portfolio viewer reads no discussion") | Not run |

### AT-70 Organisation custom field administration

Parent: C. Index: "3". Increment 3 part: whole test.

Increment 3 has organisation custom fields on tasks only (CF-02, spec 065 "Acceptance mapping"). The cases use task fields.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-70.1 | C (AC-23) | ACC, an active organisation field and a project custom field of Intranet refresh | A Contributor, a project owner and a Portfolio viewer each send a create, a label change, a retire, a restore and a promote request directly | Every request is denied | AC-23 rules 1, 2, 3, 4 and 8 | `api/tests/test_fields_api.py::test_at70_organisation_field_denied` | Not run |
| AT-70.2 | C (AC-23) | ACC, the same | Each of the three users sends a change of the "Contributors only" mark directly | The request is denied | AC-23 rules 2 and 8 | `api/tests/test_fields_api.py::test_at70_organisation_field_denied` | Not run |
| AT-70.3 | C (AC-23) | ACC, after AT-70.1 and AT-70.2 | Reads the stored field definitions | No definition changed | AC-23 rule 8 | `api/tests/test_fields_api.py::test_at70_organisation_field_denied` | Not run |
| AT-70.4 | C (AC-23) | ACC, a service administrator | Creates, changes the label and the "Contributors only" mark of, retires, restores and promotes fields directly | Each request succeeds | AC-23 rules 1, 2, 3 and 4 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited`, `api/tests/test_fields_api.py::test_audit_route`, `api/tests/test_fields_api.py::test_cf14_promotion` | Not run |
| AT-70.5 | C (AC-23) | ACC, after the create of AT-70.4 | The administrator reads the administrator audit for the field | The audit holds a `field.created` row with the label, type and settings | AC-23 rule 7, CF-12 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-70.6 | C (AC-23) | ACC, after the label changes of AT-70.4 | The administrator reads the administrator audit for the field | The audit holds a `field.changed` row with the label before and after each change | AC-23 rule 7, CF-12 | `api/tests/test_fields_api.py::test_audit_route` | Not run |
| AT-70.7 | C (AC-23) | ACC, after the mark change of AT-70.4 | The administrator reads the administrator audit for the field | The audit holds a `field.changed` row with the mark before and after | AC-23 rules 2 and 7, CF-12 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-70.8 | C (AC-23) | ACC, after the retire of AT-70.4 | The administrator reads the administrator audit for the field | The audit holds a `field.retired` row | AC-23 rules 3 and 7, CF-09, CF-12 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-70.9 | C (AC-23) | ACC, after the restore of AT-70.4 | The administrator reads the administrator audit for the field | The audit holds a `field.restored` row | AC-23 rules 3 and 7, CF-09, CF-12 | `api/tests/test_fields_api.py::test_at70_at60_administrator_changes_are_audited` | Not run |
| AT-70.10 | C (AC-23) | ACC, after the promotion of AT-70.4 | Reads the administrator audit rows | The audit holds one `field.promoted` row that names the field as it was before the promotion | AC-23 rules 4 and 7, CF-12, CF-14 | `api/tests/test_fields_api.py::test_cf14_promotion` | Not run |

### AT-71 Project custom field administration

Parent: C. Index: "3". Increment 3 part: whole test.

Increment 3 has project custom fields on tasks only (CF-02). The cases use task fields of Intranet refresh, an organisation-visible project.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-71.1 | C (AC-24) | ACC, the owner of Intranet refresh and a service administrator | Each creates a project custom field of Intranet refresh | The create succeeds | AC-24 rule 1 | `api/tests/test_fields_api.py::test_at71_project_field_authority` | Not run |
| AT-71.2 | C (AC-24) | ACC, after AT-71.1 | Each changes the label of the field | The change succeeds | AC-24 rule 1 | `api/tests/test_fields_api.py::test_at71_project_field_authority` | Not run |
| AT-71.3 | C (AC-24) | ACC, after AT-71.2 | Each retires the field | The field is retired | AC-24 rule 1, CF-09 | `api/tests/test_fields_api.py::test_at71_project_field_authority` | Not run |
| AT-71.4 | C (AC-24) | ACC, after AT-71.3 | Each restores the field | The field is active | AC-24 rule 1, CF-09 | `api/tests/test_fields_api.py::test_at71_project_field_authority` | Not run |
| AT-71.5 | C (AC-24) | ACC, a project custom field of Intranet refresh and a non-owner Contributor who reads the project | Sends a create, a change and a retire request directly | Each request is denied | AC-24 rules 1 and 4 | `api/tests/test_fields_api.py::test_at71_project_field_authority` | Not run |
| AT-71.6 | C (AC-24) | ACC, a retired project custom field of Intranet refresh and the same Contributor | Sends a restore request directly | The request is denied | AC-24 rules 1 and 4 | Gap. Partial: `api/tests/test_fields_api.py::test_at71_project_field_authority` sends no restore request for this Contributor | Not run |
| AT-71.7 | C (AC-24, AC-04) | ACC, a project custom field of the owner, then the owner becomes a Portfolio viewer | The former owner sends a create, a change and a retire request directly | Each request is denied | AC-24 rule 3, AC-04 | `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case viewer) | Not run |
| AT-71.8 | C (AC-24, AC-04) | ACC, a retired project custom field, then the owner becomes a Portfolio viewer | The former owner sends a restore request directly | The request is denied | AC-24 rule 3, AC-04 | Gap. Partial: `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case viewer) sends no restore request | Not run |
| AT-71.9 | C (AC-24, AC-04) | ACC, a project custom field of the owner, then the owner is suspended | The suspended owner sends a create, a change and a retire request directly | Each request is denied | AC-24 rule 3, AC-04 | `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case suspended) | Not run |
| AT-71.10 | C (AC-24, AC-04) | ACC, a retired project custom field, then the owner is suspended | The suspended owner sends a restore request directly | The request is denied | AC-24 rule 3, AC-04 | Gap. Partial: `api/tests/test_fields_api.py::test_at71_former_owner_denied` (case suspended) sends no restore request | Not run |

### AT-72 Hidden project custom field definitions

Parent: C. Index: "3 (reports in 5)". Increment 3 part: definitions, filter choices, team board and search. The report assertion is Increment 5.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-72.1 | C (AC-24) | ACC, a single-select project custom field with help text of the restricted project Research pipeline. Stranger, a Contributor, has no access to the project | Lists the field definitions of Research pipeline directly | The answer is the same as for an unknown project | AC-24 rules 5 and 6, AC-03 | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` | Not run |
| AT-72.2 | C (AC-24) | ACC, the same | Reads the field by its ID directly | The answer is the same as for an unknown field ID | AC-24 rule 6, POL-01 | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` | Not run |
| AT-72.3 | C (AC-24) | ACC, the same | Sends a change, a retire, a promotion preview, a create and a card field request for the field or its project directly | Each answer is the same as for an unknown field or project | AC-24 rule 6, POL-01 | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` | Not run |
| AT-72.4 | C (AC-24) | ACC, after AT-72.1 to AT-72.3 | Reads the bodies of these answers | No label, help text or option of the field appears | AC-24 rule 6 | `api/tests/test_fields_api.py::test_at72_hidden_project_definitions` | Not run |
| AT-72.5 | C (AC-24) | ACC, a project custom field of the restricted project Private budget and a Contributor with no access to it | Reads the organisation field list that the team board offers as filter choices | No field of Private budget appears | AC-24 rules 6 and 7, CF-13 | Gap. Partial: `api/tests/test_fields_api.py::test_at54_project_field_only_in_its_project` reads the list as the owner, for a field of an organisation-visible project | Not run |
| AT-72.6 | C (AC-24) | WEB, a team board with a project custom field in the stubbed field answers | Opens the field filter controls of the team board | No project custom field is offered | AC-24 rules 6 and 7, KX-11 | `web/src/BoardFieldFilters.test.tsx` "AC-24 rule 7: the team board never offers a project field" | Not run |
| AT-72.7 | C (AC-24) | ACC, a single-select project custom field of Private budget with a value on a card. A Contributor has no access to Private budget | Reads the team board with a filter and a sort by the field key | The answer is the same as for an unknown key, apart from the echoed key | AC-24 rules 6 and 7, AC-25 rule 17 | `api/tests/test_board_field_filters_api.py::test_at72_restricted_project_field_is_unknown` | Not run |
| AT-72.8 | C (AC-24) | ACC, the same | Reads the body of the team board answer of AT-72.7 | No label or option of the field appears | AC-24 rule 6 | `api/tests/test_board_field_filters_api.py::test_at72_restricted_project_field_is_unknown` | Not run |
| AT-72.9 | C (AC-24) | ACC, the same | Reads a team board column page with a filter and a sort by the field key | The answer is the same as for an unknown key, apart from the echoed key | AC-24 rules 6 and 7 | Gap. Partial: `api/tests/test_board_field_reads_api.py::test_at72_project_field_on_every_read` reads the column page as the owner, who can read the project | Not run |
| AT-72.10 | C (AC-24) | ACC, the same | Sends a search request with a filter or a sort by the field key | The answer is the same as for an unknown key | AC-24 rule 6 | Gap. Partial: `api/tests/test_board_field_filters_api.py::test_at97_my_tasks_and_search_refuse_fields` sends only an unknown key | Not run |
| AT-72.11 | C (AC-24) | ACC, the same | Searches for the label text and the option text of the field | No label, help text or option of the field appears | AC-24 rule 6 | Gap. Partial: `api/tests/test_board_field_filters_api.py::test_at61_search_ignores_custom_values` searches for a value as the owner, not for a label or option | Not run |

### AT-73 Custom field values on tasks

Parent: C / P. Index: "3". Increment 3 part: whole test.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-73.1 | C (AC-25, AC-08) | ACC, an organisation text field, a task of team Data in Intranet refresh, and Contributor, who is not a member of Data and not assigned | Sets the organisation field value with a direct `PATCH` | The change succeeds | AC-25 rule 11, AC-08 | Gap. Partial: `api/tests/test_field_values_api.py::test_at73_value_edit_authority` uses a Contributor of the task team Platform. `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes` edits the title only | Not run |
| AT-73.2 | C (AC-25, AC-08) | ACC, a project custom field of Intranet refresh and the same task and Contributor | Sets the project custom field value with a direct `PATCH` | The change succeeds | AC-25 rule 11, AC-08 | Gap. Partial: `api/tests/test_field_values_api.py::test_at73_value_edit_authority` edits an organisation field only, as a member of the task team | Not run |
| AT-73.3 | C (AC-25, AC-08) | ACC, an organisation field and a task of Intranet refresh | A Portfolio viewer sends the organisation field value edit directly | The request is denied | AC-25 rule 15, AC-08 | `api/tests/test_field_values_api.py::test_at73_value_edit_authority` | Not run |
| AT-73.4 | C (AC-25, AC-08) | ACC, a project custom field of Intranet refresh and a task of Intranet refresh | A Portfolio viewer sends the project custom field value edit directly | The request is denied | AC-25 rule 15, AC-08 | Gap | Not run |
| AT-73.5 | P (AT-73 P part) | ACC, an organisation field, a task of the restricted project Private budget and Contributor with no access to it | Sends a value edit directly | The answer is the same as for a missing task | AC-25 rule 1, AC-04, POL-01 | `api/tests/test_field_values_api.py::test_at73_value_edit_authority` | Not run |
| AT-73.6 | P (AT-73 P part) | ACC, a task with custom field values in a restricted project and a Contributor with no access to it | Reads the task directly | The answer is the same as for a missing task | AC-25 rule 1, AC-04, POL-01 | Gap. Partial: `api/tests/test_task_detail_api.py::test_same_404` reads a restricted task that has no custom field values | Not run |

### AT-75 Update with a field key of another project

Parent: C. Index: "3". Increment 3 part: whole test.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-75.1 | C (AC-25) | ACC, an organisation text field, a project custom field "Secret budget line" of Private budget and a task of Intranet refresh by Contributor | Contributor sends one `PATCH` with a value for each key | The whole update is rejected with 422 `field_key_not_available` | AC-25 rules 17 and 18 | `api/tests/test_field_values_api.py::test_at75_key_of_another_project` | Not run |
| AT-75.2 | C (AC-25) | ACC, after AT-75.1 | Reads the stored values and the revisions of the task | No value and no revision changed | AC-25 rule 18 | `api/tests/test_field_values_api.py::test_at75_key_of_another_project` | Not run |
| AT-75.3 | C (AC-25) | ACC, after AT-75.1 | Reads the error body | The body names only the sent key, with no label or project of the other field | AC-25 rule 17 | `api/tests/test_field_values_api.py::test_at75_key_of_another_project`, `api/tests/test_field_values_api.py::test_ac25_unknown_retired_and_other_project_keys` | Not run |
| AT-75.4 | C (AC-25) | ACC, the same fields and task | Sends one `PATCH` with a title change, the valid value and the key of Private budget | The title does not change | AC-25 rule 18 | Gap. Partial: `api/tests/test_field_values_api.py::test_ac25_one_invalid_value_rejects_all` sends a title with an invalid value, not with a key of another project | Not run |

### AT-78 Export downloads after a disclosure change

Parent: C. Index: "3 (archive revision checks in 4, export jobs in 6)". Increment 3 part: the disclosure revision increment of each field trigger, that is the "Contributors only" mark, retire, restore and promotion.

Spec 065 "Acceptance mapping" gives AT-78 "The revision bump of each trigger" to I3-11. Main has no export job and no archive write.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-78.1 | C (AC-25, JOB-04) | ACC, an organisation field | An administrator sets the "Contributors only" mark | The disclosure revision increments by one | AC-25 rule 20, JOB-04 | `api/tests/test_fields_api.py::test_at78_revision_bumps` | Not run |
| AT-78.2 | C (AC-25, JOB-04) | ACC, after AT-78.1 | The administrator clears the "Contributors only" mark | The disclosure revision increments by one | AC-25 rule 20, JOB-04 | `api/tests/test_fields_api.py::test_at78_revision_bumps` | Not run |
| AT-78.3 | C (AC-25, JOB-04) | ACC, an active organisation field | The administrator retires the field | The disclosure revision increments by one | AC-25 rule 20, JOB-04, CF-09 | `api/tests/test_fields_api.py::test_at78_revision_bumps` | Not run |
| AT-78.4 | C (AC-25, JOB-04) | ACC, after AT-78.3 | The administrator restores the field | The disclosure revision increments by one | AC-25 rule 20, JOB-04, CF-09 | `api/tests/test_fields_api.py::test_at78_revision_bumps` | Not run |
| AT-78.5 | C (AC-25, JOB-04) | ACC, a project custom field of Intranet refresh | The administrator promotes the field | The disclosure revision increments by one | AC-25 rule 20, JOB-04, CF-14 | `api/tests/test_fields_api.py::test_at78_revision_bumps` | Not run |

### AT-79 Operational task custom field values

Parent: C. Index: "3 (team CSV in 6)". Increment 3 part: the task, its values and its activity. The team CSV is Increment 6.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-79.1 | C (AC-25, AC-17) | ACC, an operational task of Platform with organisation field values and Stranger, a Contributor who is not a member of Platform | Reads the task directly | The answer is the same as for a missing task | AC-25 rule 1, AC-17, POL-01 | Gap. Partial: `api/tests/test_task_detail_api.py::test_same_404` reads an operational task that has no custom field values | Not run |
| AT-79.2 | C (AC-25, AC-17) | ACC, the same | Sends a value edit directly | The answer is the same as for a missing task | AC-25 rule 11, AC-17, POL-01 | Gap. Partial: `api/tests/test_task_edit_denials.py::test_not_readable` (case stranger, operational, patch) edits the title, not a value | Not run |
| AT-79.3 | C (AC-25, AC-17) | ACC, the same | Reads the task activity directly | The answer is the same as for a missing task | AC-25 rule 22, AC-17, AC-22 | Gap | Not run |
| AT-79.4 | C (AC-25, AC-17) | ACC, the same task and a Contributor who is a member of Platform | Reads the task | The organisation field values appear | AC-25 rule 1, AC-17 | Gap. Partial: `api/tests/test_card_values_api.py::test_project_field_never_on_team_board` shows an operational card value to a Platform member on the team board, not in the task | Not run |
| AT-79.5 | C (AC-25, AC-17) | ACC, the same | The member sets an organisation field value | The change succeeds | AC-25 rule 11, AC-17 | Gap | Not run |
| AT-79.6 | C (AC-25, AC-17) | ACC, the same task and a service administrator | Reads the task | The organisation field values appear | AC-25 rule 1, AC-17 | Gap | Not run |
| AT-79.7 | C (AC-25, AC-17) | ACC, the same | The administrator sets an organisation field value | The change succeeds | AC-25 rule 11, AC-17 | Gap | Not run |

### AT-80 Person field and an ungranted person

Parent: C. Index: "3". Increment 3 part: whole test.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-80.1 | C (AC-26) | ACC, a person field of the restricted project Private budget and a task of it. The owner selects Stranger, a Contributor with no access | Stranger reads the task directly | The answer is the same as for a missing task | AC-26 rule 3, AC-04 | `api/tests/test_person_values_api.py::test_at80_selection_grants_nothing` | Not run |
| AT-80.2 | C (AC-26) | ACC, after the selection of AT-80.1 | Reads the notifications of the task | No notification exists | AC-26 rule 4, NT-01 | `api/tests/test_person_values_api.py::test_at80_selection_grants_nothing` | Not run |
| AT-80.3 | C (AC-26) | ACC, after the selection of AT-80.1 | Stranger reads My tasks | The task is absent | AC-26 rule 4, MY-01 | `api/tests/test_person_values_api.py::test_at80_selection_grants_nothing` | Not run |
| AT-80.4 | C (AC-26) | ACC, an organisation person field, a task and a suspended user | The owner reads every page of the candidate list | The suspended user is absent | AC-26 rule 1, CF-08 | `api/tests/test_people_api.py::test_at80_enabled_users_only` | Not run |
| AT-80.5 | C (AC-26) | PEOPLE21, an organisation person field and a task | The owner reads the candidate list | Each candidate holds only the user ID, the name and the team names, with no project detail | AC-26 rules 2 and 9, CF-16 | `api/tests/test_people_api.py::test_at122_result_holds_id_name_and_teams_only` | Not run |
| AT-80.6 | C (AC-26) | ACC, a person field and a task of Private budget, and a Contributor with no access to it | Requests the candidate list for the task directly | The answer is the same as for a missing record, with no project detail | AC-26 rules 2 and 8 | `api/tests/test_people_api.py::test_at80_denials_answer_missing_record` | Not run |

### AT-81 Person field with a deactivated user

Parent: C. Index: "3". Increment 3 part: whole test.

Main has no separate deactivated state. A deactivation in Okta becomes a suspension (spec 094, line 54). The cases use a suspended user.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-81.1 | C (AC-26) | ACC, a person value on a task that names Contributor, then Contributor is suspended | Reads the stored value | The value still holds Contributor | AC-26 rule 6, CF-08 | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` | Not run |
| AT-81.2 | C (AC-26) | ACC, after AT-81.1 | The owner reads the task | The field shows Contributor with `active` false | AC-26 rule 6, CF-08 | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` | Not run |
| AT-81.3 | C (AC-26) | WEB, a task answer with a person value that holds an inactive person | Opens the task page | The field shows the name with "(inactive)" | AC-26 rule 6, CF-08 | `web/src/TaskFields.test.tsx` "AT-56: the section lists each field with its label, help text and value", `web/src/PersonPicker.test.tsx` "AT-122: a stored inactive person shows as inactive and is never offered again" | Not run |
| AT-81.4 | C (AC-26) | ACC, after AT-81.1 | The owner selects Contributor again on another person field and on another task | Each request is rejected with 422 | AC-26 rule 6, CF-08 | `api/tests/test_person_values_api.py::test_at81_suspended_person_stays_inactive` | Not run |
| AT-81.5 | C (AC-26) | ACC, an organisation person field and a task, then Stranger is suspended | The owner reads every page of the candidate list | Stranger is absent | AC-26 rules 1 and 6 | `api/tests/test_people_api.py::test_at80_enabled_users_only` | Not run |

### AT-82 Project custom fields after a project move

Parent: C. Index: "3". Increment 3 part: whole test.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-82.1 | C (AC-25, AC-22) | ACC, a task with a value of a project custom field of A moved to project B (AC-15). A Contributor reads B but not A | Reads the task directly | No value of a project custom field of A appears | AC-25 rule 23, CF-17, DEC-28 | Gap. Partial: `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` reads as a Contributor who reads both projects | Not run |
| AT-82.2 | C (AC-25, AC-22) | ACC, the same | Reads the task directly | No label of a project custom field of A appears | AC-25 rule 23, CF-17 | Gap. Partial: `api/tests/test_field_values_move.py::test_at82_move_promote_move_back` checks the value text only, as a reader of both projects | Not run |
| AT-82.3 | C (AC-25, AC-22) | ACC, the same | Reads the task activity directly | No value of a project custom field of A appears | AC-25 rules 22 and 23, AC-22 | Gap. Partial: `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` reads as a Contributor who reads both projects | Not run |
| AT-82.4 | C (AC-25, AC-22) | ACC, the same | Reads the task activity directly | No label of a project custom field of A appears | AC-25 rules 22 and 23, AC-22 | Gap. Partial: `api/tests/test_field_values_move.py::test_at123_removal_activity_without_values` checks the entry keys as a reader of both projects | Not run |
| AT-82.5 | C (AC-25, AC-22) | WEB, a task answer after the move, without the fields of A | Opens the task page | No value or label of a project custom field of A appears | AC-25 rule 23 | Gap. Partial: `web/src/TaskFields.test.tsx` "AT-107: a project move frame removes the project field values and the open editor" covers a page that is open during the move | Not run |
| AT-82.6 | C (AC-25, AC-22) | ACC, after the move | An administrator reads the administrator audit for the task | The removed values of the fields of A appear | AC-25 rule 23, CF-17, DEC-28 | `api/tests/test_field_values_move.py::test_at123_move_removes_source_values` | Not run |
| AT-82.7 | C (AC-25, AC-22) | ACC, after the move | The Contributor reads the administrator audit for the task directly | The request is denied | AC-25 rule 23, ACT-01 | Gap. Partial: `api/tests/test_fields_api.py::test_audit_route` denies non-administrators with a field filter, not a task filter | Not run |

### AT-83 Viewer live subscriptions

Parent: C. Index: 2 (team board in 3, project page in 4). Increment 3 part: the team board subscription (spec 065, acceptance mapping, I3-05).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-83.4 | C (AC-27, AC-02) | LIVE, a Portfolio viewer who is a member of Data and knows the Data team board ID | Subscribes to the Data team board | The subscription is denied with the answer for a missing record | AC-27, AC-02, AC-18 | `api/tests/test_live_team_board.py::test_at83_team_board_subscription`, `api/tests/test_live_subscribe.py::test_denial_is_not_found` (the `viewer` and `team-board:{PLATFORM}` case) | Not run |
| AT-83.5 | C (AC-27, AC-02) | LIVE, the same viewer, and a team board ID that does not exist | Subscribes to each team board | The denial of the real team board is the same as the denial of the missing team board | AC-27, POL-01 | `api/tests/test_live_team_board.py::test_at83_team_board_subscription` | Not run |

### AT-84 Team board live events and restricted tasks

Parent: C. Index: 3. Increment 3 part: the whole test. The create, edit and move cases come from I3-05. The comment case comes from I3-08 (spec 065, acceptance mapping).

The watcher W is a Contributor member of Platform with no grant to restricted project R (Private budget in `api/tests/`). The granted watcher G can read R.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-84.1 | C (AC-27, AC-18) | LIVE, W on the Platform team board | Another user creates an R task with team Platform | W receives no event about it, including no column event | AC-27 rule 7, AC-18 | `api/tests/test_live_team_board.py::test_at92_team_reorder` (the "Hidden new" create) | Not run |
| AT-84.2 | C (AC-27, AC-18) | LIVE, W on the Platform team board, three R tasks of team Platform | Another user edits the R tasks 50 times | W receives no event about them, including no column event | AC-27 rule 7, AC-18 | `api/tests/test_live_team_board.py::test_at100_team_run` (the `50` case) | Not run |
| AT-84.3 | C (AC-27, AC-18) | LIVE, W on the Platform team board, an R task of team Platform | Another user comments on the R task | W receives no event about it, including no column event | AC-27 rules 7 and 10, AC-18 | `api/tests/test_live_board_comments.py::test_at84_comment_team_board` | Not run |
| AT-84.4 | C (AC-27, AC-18) | LIVE, W on the Platform team board, an R task of team Platform | Another user moves the R task to another column | W receives no event about it, including no column event | AC-27 rule 7, AC-18 | Gap. Partial: `api/tests/test_live_team_board.py::test_at92_team_reorder` covers reorders inside one column, not a column move | Not run |
| AT-84.5 | C (AC-27, AC-18) | E2E, W (B) has the Platform team board open | Another user creates five R tasks with team Platform | No R card shows on the team board of W | AC-27, AC-18 | `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" (step "A changes tasks of the restricted project: B sees nothing of them (AT-100)") | Not run |
| AT-84.6 | C (AC-27, AC-18) | LIVE, the case of AT-84.3 | W disconnects, reconnects and another user comments on the R task again | W receives no event about it | AC-27 rule 7, RT-07 | `api/tests/test_live_board_comments.py::test_at84_comment_team_board` | Not run |
| AT-84.7 | C (AC-27, AC-18) | E2E, W (B) on the Platform team board after comments on an R task | W reconnects and the team board refetches | The refetch shows no R task | AC-27, AC-18, RT-07 | `e2e/tests/comment-notifications.spec.ts` "a comment on a restricted task reaches only granted board watchers (AT-84 comment case)" (step "B reconnects: the refetch shows no restricted task") | Not run |
| AT-84.8 | C (AC-27, AC-18) | LIVE and WEB, W on the Platform team board, after changes to R tasks of team Platform | W disconnects, reconnects and refetches | The column counts of W do not change | AC-27, AC-18, RT-07 | Gap. Partial: `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" checks the counts with no reconnect. `api/tests/test_live_team_board.py::test_at100_team_run` compares frames, not reads | Not run |
| AT-84.9 | C (AC-27, RT-01) | LIVE, G on the Platform team board | Another user creates an R task with team Platform | G receives an invalidation event within about 1 second | AC-27, RT-01 | Gap. Partial: `api/tests/test_live_team_board.py::test_at84_create_edit_move` times the create of an organisation-project task, not an R task. Its bound is 2 seconds | Not run |
| AT-84.10 | C (AC-27, RT-01) | LIVE, G on the Platform team board, an R task of team Platform | Another user edits the R task | G receives an invalidation event within about 1 second | AC-27, RT-01 | Gap. Partial: `api/tests/test_live_team_board.py::test_at100_team_run` (the `50` case) gives G frames that can merge, with no time check | Not run |
| AT-84.11 | C (AC-27, RT-01) | LIVE, G on the Platform team board, an R task of team Platform | Another user moves the R task to another column | G receives an invalidation event within about 1 second | AC-27, RT-01 | Gap. Partial: `api/tests/test_live_team_board.py::test_at84_create_edit_move` moves an organisation-project task with no time check | Not run |
| AT-84.12 | C (AC-27, RT-01) | LIVE, G on the Platform team board, an R task of team Platform | Another user comments on the R task | G receives an invalidation event within about 1 second | AC-27 rule 10, RT-01 | `api/tests/test_live_board_comments.py::test_at84_comment_team_board` (bound 2 seconds) | Not run |
| AT-84.13 | C (AC-27, DEC-29) | LIVE and WEB, G on the Platform team board | Another user creates, edits and moves an R task, and G refetches after each event | The refetch of G shows each change | AC-27, DEC-29, RT-02 | Gap. Partial: `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" shows the changes of an organisation-project task, not an R task | Not run |
| AT-84.14 | C (AC-27, DEC-29) | LIVE and WEB, G on the Platform team board | Another user comments on an R task, and G refetches after the event | The refetch of G shows the change | AC-27, DEC-29 | Gap. Open item 8 | Not run |
| AT-84.15 | C (AC-27 rule 6) | LIVE, W and G on the Platform team board | Another user creates, edits, moves and comments on tasks of team Platform | No event carries a field value | AC-27 rule 6, DEC-29 | `api/tests/test_live_team_board.py::test_at84_create_edit_move`, `api/tests/test_live_board_comments.py::test_at84_comment_team_board`, `e2e/tests/comment-notifications.spec.ts` "a comment on a restricted task reaches only granted board watchers (AT-84 comment case)" | Not run |

### AT-86 Operational task live events

Parent: C. Index: 2 (team board in 3). Increment 3 part: the team board departure (DEC-45, build-plan condition 4, spec 065 acceptance mapping, I3-05).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-86.4 | C (AC-27, AC-17) | LIVE, a Platform Contributor member watches the Platform team board. A task of team Platform | An administrator changes the responsible team to Data | The member receives `task.left_board` for the task on the Platform team board | AC-27 rule 12, AC-17 | `api/tests/test_live_team_board.py::test_at86_team_change_departure` | Not run |
| AT-86.5 | C (AC-27, AC-17) | LIVE, an operational task of team Platform, a Platform Contributor member on the Platform team board | An administrator changes the responsible team to Data | The member receives `task.left_board` for the task on the Platform team board | AC-27 rule 12, AC-17 | Gap. Partial: `api/tests/test_outbox_access.py::test_operational_team_change` checks the outbox row of the old team board, not the frame. `api/tests/test_live_team_board.py::test_at86_team_change_departure` uses a project task | Not run |
| AT-86.6 | C (AC-27, AC-17) | LIVE, a Platform member whose connection never loaded the card watches the Platform team board | An administrator changes the responsible team of the task to Data | The member receives `task.left_board` for the task | AC-27 rule 12 | `api/tests/test_live_team_board.py::test_at86_team_change_departure` (the watcher makes no board read) | Not run |
| AT-86.7 | C (AC-27) | LIVE, the case of AT-86.4 | Reads the departure frame | The frame carries no destination team label | AC-27 rules 6 and 12 | `api/tests/test_live_team_board.py::test_at86_team_change_departure` | Not run |
| AT-86.8 | C (AC-27) | LIVE, the case of AT-86.4 | Reads the departure frame | The frame carries no field value | AC-27 rule 6, DEC-29 | `api/tests/test_live_team_board.py::test_at86_team_change_departure` | Not run |
| AT-86.9 | C (AC-27, AC-17) | LIVE, a Platform task of restricted project Private budget, a Platform Contributor without a grant on the Platform team board | An administrator changes the responsible team to Data | The Contributor receives no event that names the task | AC-27 rule 12, AC-17, AC-18 | `api/tests/test_live_team_board.py::test_team_change_unreadable_task_no_departure` | Not run |
| AT-86.10 | C (AC-27, AC-17) | LIVE, a Platform Contributor member and an administrator on the Platform team board | The member leaves Platform, then the owner creates an operational task of team Platform | Only the administrator receives the event | AC-27 rule 8, AC-17 | `api/tests/test_live_team_board.py::test_operational_task_recipients`. Open item 22 | Not run |
| AT-86.11 | C (AC-27, RT-02) | WEB, the team board with a stubbed live connection shows two cards | A `task.left_board` frame names one of them | The card leaves the team board | AC-27 rule 12, RT-02 | `web/src/TeamBoardLive.test.tsx` "task.left_board removes the card from the team board" | Not run |

### AT-87 Live events for a hidden comment and a withdrawn update

Parent: C. Index: 3 (progress update and project page in 4). Increment 3 part: the hidden comment, for task page watchers.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-87.1 | C (AC-27 rule 10) | LIVE, an ordinary reader B watches the task page | An administrator hides a comment of the task | B receives one event for the task | AC-27 rule 10, AC-09 | `api/tests/test_live_comment_purge.py::test_at87_hide_frame_and_placeholder` | Not run |
| AT-87.2 | C (AC-27 rule 10) | LIVE, the same | An administrator hides a comment of the task | No event holds retained text or the comment ID | AC-27 rules 6 and 10 | `api/tests/test_live_comment_purge.py::test_at87_hide_frame_and_placeholder`, `api/tests/test_comments_api.py::test_at87_live_events` | Not run |
| AT-87.3 | C (AC-27 rule 10, DEC-29) | LIVE, after AT-87.1 | B refetches the discussion | The hidden comment is a placeholder with no body | AC-27 rule 10, AC-09, DEC-29 | `api/tests/test_live_comment_purge.py::test_at87_hide_frame_and_placeholder` | Not run |
| AT-87.4 | C (AC-27 rule 10, AC-29) | E2E, two ordinary readers have the task page open | An administrator hides a comment | Each page shows the placeholder and no hidden text, without a reload | AC-27 rule 10, AC-29 | `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" (step "AT-29: both ordinary readers get the placeholder with no reload") | Not run |
| AT-87.5 | C (AC-27 rule 10, AC-29) | WEB, B has the task page open with a comment body shown | A `comments` frame arrives and the refetch gives the comment hidden | The body leaves the page and the placeholder shows | AC-27 rule 10, AC-29 | `web/src/TaskDiscussion.test.tsx` "AT-87: a comments frame refetches and keeps the draft and focus" | Not run |

### AT-92 Reorder denial and restricted-board reorder

Parent: C / P. Index: 2 (team board in 3). Increment 3 part: the team board part and its P part (R-005, DEC-37.12, DEC-45.15).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-92.14 | C (AC-08, AC-02) | ACC, a Portfolio viewer, a member of Data, who knows the task and Data team board IDs | Sends Move to top, Move to bottom and a reorder before a card on the team board directly | Each request is denied | AC-08, AC-02, DEC-23 | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` | Not run |
| AT-92.15 | C (AC-08, AC-02) | ACC, the same | Sends Move to top, Move to bottom and a reorder before a card on the team board directly | No team board order changes | AC-08, AC-02, DEC-23 | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` | Not run |
| AT-92.16 | C (AC-08, AC-02) | ACC, the same | Sends a column move with a team board drop position directly | The request is denied | AC-08, AC-02 | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` | Not run |
| AT-92.17 | C (AC-08, AC-02) | ACC, the same | Sends a column move with a team board drop position directly | The card does not move | AC-08, AC-02 | `api/tests/test_team_board_order_api.py::test_at92_viewer_direct_team_requests_denied` | Not run |
| AT-92.18 | C (AC-08, AC-02) | WEB, a Portfolio viewer opens a team board answer | Reads the cards | No card is draggable and no reorder control shows | AC-08, AC-02 | `web/src/TeamBoardOrder.test.tsx` "AT-92: a Portfolio viewer gets no drag and no reorder controls on a team board" | Not run |
| AT-92.19 | C (AC-08) | ACC, a Contributor who can read restricted project Private budget | Reorders Private budget cards on the Platform team board | The reorder succeeds | AC-08, AC-18 | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` | Not run |
| AT-92.20 | C (AC-27) | LIVE, a Platform Contributor without access to Private budget on the Platform team board | Another user reorders Private budget cards on the team board | The Contributor receives no reorder frame | AC-27, DEC-45.15 | `api/tests/test_live_team_board.py::test_at92_team_reorder` | Not run |
| AT-92.21 | C (AC-18, AC-02) | ACC, the same Contributor | Reloads the team board after the reorder | The order in the answer does not change | AC-18, AC-02 | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` | Not run |
| AT-92.22 | C (AC-18, AC-02) | ACC, the same Contributor | Reloads the team board and reads the next page of an earlier cursor | The answers hold no hidden card, position or count | AC-18, AC-02, AC-08 note 13 | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` | Not run |
| AT-92.23 | P (section 2.6, note 12) | ACC, a team board reorder that names a hidden neighbour | Sends the reorder | The answer is the same as for a missing neighbour | AC-08 note 12 | `api/tests/test_team_board_order_api.py::test_at92_hidden_neighbour_same_as_missing` | Not run |
| AT-92.24 | P (section 2.6, note 12) | ACC, a column move with a team board drop position before a hidden card | Sends the move | The answer is the same as for a missing neighbour | AC-08 note 12 | `api/tests/test_team_board_order_api.py::test_at92_hidden_neighbour_same_as_missing` | Not run |
| AT-92.25 | P (section 2.6, note 12) | WEB, a team board reorder gets the 409 answer of a missing neighbour | Reads the screen | The board shows the conflict reason and reloads the column, and nothing names a hidden card | AC-08 note 12 | `web/src/TeamBoardOrder.test.tsx` "AT-92: a team board reorder answered with %i shows its reason and reloads" (the 409 case) | Not run |

### AT-100 No client sequence on live frames

Parent: C. Index: 2 (team board in 3). Increment 3 part: the team board run (R-001, DEC-37.13, DEC-45.15).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-100.4 | C (AC-27 rule 14) | LIVE, a Platform team board watcher who cannot read R. Two runs, the second with 50 changes to R tasks of team Platform | The watcher disconnects and reconnects in both runs | The watcher receives the same frames in both runs | AC-27 rule 14 | `api/tests/test_live_team_board.py::test_at100_team_run` (the `0` and `50` cases) | Not run |
| AT-100.5 | C (AC-27 rule 14) | LIVE, the same | The watcher refetches the team board after the reconnect | The refetches return the same data in both runs | AC-27 rule 14 | Gap. Partial: `api/tests/test_live_team_board.py::test_at100_team_run` compares frames only. `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)" checks the screen with no reconnect and one run | Not run |
| AT-100.6 | C (AC-27 rule 6) | LIVE, the same | Reads every frame | No frame carries a sequence, a resume token, a count, a field value or the disclosure revision | AC-27 rules 6 and 14 | `api/tests/test_live_team_board.py::test_at100_team_run` | Not run |

### AT-101 Task that leaves a team board

Parent: C. Index: 3. Increment 3 part: the whole test, with its project-link case (DEC-45, build-plan condition 3, I3-22, packet 095). The N-005 reconnect case comes with it (DEC-37.12, DEC-45.15).

Task T of restricted project A is on the Platform team board. Watchers 1 to 4 can read T. Watcher 1 loaded T. Watcher 2 has a filter that excludes T. Watcher 3 did not load the page that holds T. Watcher 4 loaded T and then reconnects. Watcher 5 is on the same board and cannot read A. T moves to project B that none of them can read. The pytest cases move T through the link endpoint and through the general update.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-101.1 | C (AC-27 rule 12) | LIVE, watcher 1 | T moves to B | Watcher 1 receives "task T left this board" | AC-27 rule 12 | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) | Not run |
| AT-101.2 | C (AC-27 rule 12) | LIVE, watcher 2 | T moves to B | Watcher 2 receives "task T left this board" | AC-27 rule 12 | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) | Not run |
| AT-101.3 | C (AC-27 rule 12) | LIVE, watcher 3 | T moves to B | Watcher 3 receives "task T left this board" | AC-27 rule 12 | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) | Not run |
| AT-101.4 | C (AC-27 rule 12) | LIVE, watcher 4 | T moves to B | Watcher 4 receives "task T left this board" | AC-27 rule 12 | `api/tests/test_live_at101.py::test_at101_project_link_case` (the `link` and `patch` cases) | Not run |
| AT-101.5 | C (AC-27 rule 12) | E2E, watchers 1 to 4 are four tabs on the Platform team board | The administrator links T to B | Each of the four tabs receives the departure of T | AC-27 rule 12 | `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" | Not run |
| AT-101.6 | C (AC-27 rule 12, RT-02) | WEB, the team board of watcher 3 loaded the first page of To Do only, and the column has a next page | A `task.left_board` frame names the unloaded card | The To Do total drops by one | AC-27 rule 12, RT-02 | `web/src/TeamBoardLive.test.tsx` "AT-101: task.left_board of an unloaded card reloads the column with a next page", `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" | Not run |
| AT-101.7 | C (AC-27 rule 12, N-005) | LIVE, watcher 4 after the departure | Reconnects and subscribes again | Watcher 4 receives no replay | AC-27 rules 12 and 14, RT-07, N-005 | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" | Not run |
| AT-101.8 | C (AC-27 rule 12, N-005) | LIVE, watcher 4 after the reconnect | Refetches the team board | The refetch omits T | AC-27 rule 12, RT-07, N-005 | `api/tests/test_live_at101.py::test_at101_project_link_case` | Not run |
| AT-101.9 | C (AC-27 rule 12, N-005) | LIVE, one user with two tabs on the Platform team board. Tab a loaded T and is disconnected during the move. Tab b has a filter that excludes T | Both tabs reconnect after the move | Neither tab receives a replay | N-005, DEC-37.12, DEC-45.15 | `api/tests/test_live_at101.py::test_at101_n005_reconnect_two_tabs` | Not run |
| AT-101.10 | C (AC-27 rule 12) | LIVE, watcher 5 | T moves to B | Watcher 5 receives no event that names T | AC-27 rule 12, AC-18 | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" | Not run |
| AT-101.11 | C (AC-27 rule 12) | LIVE, all five watchers | T moves to B | No event names the destination | AC-27 rules 6 and 12 | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" | Not run |
| AT-101.12 | C (AC-27 rule 6) | LIVE, all five watchers | T moves to B | No event carries a field value | AC-27 rule 6, DEC-29 | `api/tests/test_live_at101.py::test_at101_project_link_case`, `e2e/tests/at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" | Not run |

### AT-104 Hidden cards in a team board column

Parent: C. Index: 3. Increment 3 part: the whole test (R-005, DEC-37.12, DEC-45.15).

A reader R1, a Platform Contributor without a grant to Private budget, watches the To Do column of the Platform team board. The column holds readable cards and hidden Private budget cards.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-104.1 | C (AC-27, AC-08 note 13) | LIVE, R1 on the Platform team board | Another user inserts a hidden card | R1 receives no frame | AC-27, AC-08 note 13 | `api/tests/test_live_team_board.py::test_at92_team_reorder` | Not run |
| AT-104.2 | C (AC-27, AC-08 note 13) | LIVE, the same | Another user reorders a hidden card below a readable card | R1 receives no frame | AC-27, AC-08 note 13 | `api/tests/test_live_team_board.py::test_at92_team_reorder` | Not run |
| AT-104.3 | C (AC-27, AC-08 note 13) | LIVE, the same | Another user moves hidden cards to the top and to the bottom | R1 receives no frame | AC-27, AC-08 note 13 | `api/tests/test_live_team_board.py::test_at92_team_reorder` | Not run |
| AT-104.4 | C (AC-27, AC-08 note 13) | LIVE, the same, with hidden ranks that start a rank repair | A hidden write runs the rank maintenance | R1 receives no frame | AC-27, AC-08 note 13 | Gap. Partial: `api/tests/test_outbox_events.py::test_reorder_repair_without_change` (the `team` case) shows that a repair with no visible change writes no event, with no hidden card and no watcher | Not run |
| AT-104.5 | C (AC-08 note 13) | ACC, R1 has read the team board | Another user moves a hidden card to the top and reorders another hidden card, then R1 refetches | The refetched order of R1 does not change | AC-08 note 13, AC-18 | `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` | Not run |
| AT-104.6 | C (AC-08 note 13) | ACC, R1 has read the team board | Another user inserts a hidden card and moves a hidden card to the bottom, then R1 refetches | The refetched order of R1 does not change | AC-08 note 13, AC-18 | Gap. Partial: `api/tests/test_team_board_order_api.py::test_at92_hidden_reorder_leaves_no_sign` inserts the hidden cards before the first read and has no Move to bottom | Not run |
| AT-104.7 | C (AC-08 note 13) | ACC, R1 has read the team board | The rank maintenance runs on the column, then R1 refetches | The refetched order of R1 does not change | AC-08 note 13 | Gap | Not run |
| AT-104.8 | C (AC-08 note 13, AC-27) | LIVE, the writes of AT-104.1 to AT-104.3 and a readable reorder | Reads every frame | No frame contains a rank value | AC-08 note 13, AC-27 rule 6 | `api/tests/test_live_team_board.py::test_at92_team_reorder`, `api/tests/test_live_team_board.py::test_at84_create_edit_move` | Not run |
| AT-104.9 | C (AC-08 note 13) | ACC, team board reads, column pages, reorder answers, team board drops and their 409 answers | Reads every answer | No answer contains a rank value | AC-08 note 13 | Gap. Partial: `api/tests/test_team_board_api.py::test_cards_name_project_or_operational` checks the board read and `api/tests/test_team_board_order_api.py::test_move_to_top_uses_whole_team_column` checks one reorder answer. No test checks the column pages, the drops or the 409 answers | Not run |
| AT-104.10 | C (KX-10, AC-08 note 13) | ACC, a hidden card is first in the To Do column | R1 sends Move to top for a readable card | The card is first in the whole column, as an administrator sees it | KX-10, AC-08 note 13 | `api/tests/test_team_board_order_api.py::test_move_to_top_uses_whole_team_column` | Not run |

### AT-105 Project-link attach and visibility confirmation

Parent: C. Index: 2 (comments in 3). Increment 3 part: the comments in the confirmation.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-105.5 | C (AC-15, section 2.1, DEC-37.8) | ACC, the owner of restricted project A and organisation-visible project B, and a task of A with comments | Reads the move preview | The preview holds each comment that becomes visible to readers of B | AC-15, section 2.1, 01 section 6.4 | `api/tests/test_link_preview_api.py::test_at105_preview_content` | Not run |
| AT-105.6 | C (AC-15, section 2.1, AC-09) | ACC, the same, with a hidden comment | Reads the move preview | The hidden comment is in the preview without its body | AC-15, AC-09, AC-27 rule 10 | `api/tests/test_link_preview_api.py::test_at105_preview_content` | Not run |
| AT-105.7 | C (AC-15, section 2.1, DEC-37.8) | ACC, the same, with 205 comments | Reads the preview and its next pages | The pages together hold every comment | AC-15, section 2.1 | `api/tests/test_link_preview_api.py::test_at105_every_comment_in_paged_preview` | Not run |
| AT-105.8 | C (AC-15, section 2.1) | WEB, the owner starts a move of a task with comments | Reads the confirmation | The confirmation lists the comments that become visible | AC-15, section 2.1 | `web/src/DiscussionPurge.test.tsx` "AT-105: the preview lists the comments without a hidden body" | Not run |
| AT-105.9 | C (AC-15, section 2.1, AC-09) | WEB, the same, with a hidden comment | Reads the confirmation | The confirmation shows no body of the hidden comment | AC-15, AC-09 | `web/src/DiscussionPurge.test.tsx` "AT-105: the preview lists the comments without a hidden body" | Not run |
| AT-105.10 | C (AC-15, section 2.1) | WEB, a task with more comments than the first preview page | Confirms the move | The move is not sent before every comment shows in the confirmation | AC-15, section 2.1 | `web/src/DiscussionPurge.test.tsx` "AT-105: Move task waits until every preview comment is loaded" | Not run |

### AT-106 Write authority under concurrent revocation

Parent: C. Index: 2 (bulk team change in 3, RAG change in 4). Increment 3 part: the bulk team change of three tasks (DEC-47.2, DEC-45.15). The Increment 2 catalogue holds the project-link move, AT-106.1 to AT-106.12.

In AT-106.13 to AT-106.20, a Contributor of Platform reads three Research tasks through the Platform team grant. The bulk team change moves the three tasks to Data.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-106.13 | C (AC-28) | ACC, controlled pauses, a bulk team change of three tasks and the removal of the Platform grant to Research | The grant removal commits first | The bulk team change is rejected | AC-28, DEC-29.4, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `revocation`) | Not run |
| AT-106.14 | C (AC-28) | ACC, the same | The grant removal commits first | Nothing of the bulk team change commits for any of the three tasks | AC-28, DEC-29.4, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `revocation`) | Not run |
| AT-106.15 | C (AC-28) | ACC, the same | The bulk team change commits first | The team change of the three tasks stays committed | AC-28, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `bulk`) | Not run |
| AT-106.16 | C (AC-28) | ACC, after AT-106.15 | The Contributor sends the next bulk request for the three tasks | The request is denied | AC-28, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (case `bulk`) | Not run |
| AT-106.17 | C (AC-28) | ACC, controlled pauses, a bulk team change of three tasks and a downgrade of the Contributor to Portfolio viewer | The downgrade commits first | The bulk team change is rejected | AC-28, DEC-29.4, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `revocation`) | Not run |
| AT-106.18 | C (AC-28) | ACC, the same | The downgrade commits first | Nothing of the bulk team change commits for any of the three tasks | AC-28, DEC-29.4, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `revocation`) | Not run |
| AT-106.19 | C (AC-28) | ACC, the same | The bulk team change commits first | The team change of the three tasks stays committed | AC-28, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `bulk`) | Not run |
| AT-106.20 | C (AC-28) | ACC, after AT-106.19 | The former Contributor sends the next bulk request for the three tasks | The request is denied | AC-28, DEC-47.2 | `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_downgrade` (case `bulk`) | Not run |
| AT-106.21 | C (AC-28) | ACC, controlled pauses. The owner of a restricted project, with no other access to it, makes a bulk team change of three of its tasks. An owner transfer of the project runs | The owner transfer commits first | The bulk team change is rejected | AC-28, DEC-29.4, DEC-47.2 | Gap | Not run |
| AT-106.22 | C (AC-28) | ACC, the same | The owner transfer commits first | Nothing of the bulk team change commits for any of the three tasks | AC-28, DEC-29.4, DEC-47.2 | Gap | Not run |
| AT-106.23 | C (AC-28) | ACC, the same | The bulk team change commits first | The team change of the three tasks stays committed | AC-28, DEC-47.2 | Gap | Not run |
| AT-106.24 | C (AC-28) | ACC, after AT-106.23 | The former owner sends the next bulk request for the three tasks | The request is denied | AC-28, DEC-47.2 | Gap | Not run |

### AT-107 Client purge on partial access loss

Parent: C. Index: 2 (team board in 3, grant removal and project page in 4). Increment 3 part: the team board part (R-014, DEC-37.11, DEC-45.15).

Main has no grant route, so the cited tests take away project access through a membership removal. The Contributor reads Research pipeline (R) only through the Platform team grant. The Contributor is also a member of Data, so the Data team board stays readable. An administrator removes the Contributor from Platform. Open item 5 asks whether this trigger is valid for the Increment 3 part.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-107.10 | C (AC-29, AC-27) | LIVE, a Contributor with two connections on the Data team board, which holds an R task | An administrator removes the Platform membership | The Data team board subscriptions stay open | AC-29, AC-27 | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` | Not run |
| AT-107.11 | C (AC-29, DEC-37.3) | LIVE, the same | An administrator removes the Platform membership | Each connection receives the purge control | AC-29, AC-27 | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` | Not run |
| AT-107.12 | C (AC-29, DEC-37.3) | LIVE, the same | An administrator removes the Platform membership | The control names only the affected view | AC-29, AC-27 | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` | Not run |
| AT-107.13 | C (AC-29, DEC-37.3) | LIVE, the same | An administrator removes the Platform membership | The control carries no disclosure revision | AC-29, AC-27 | `api/tests/test_live_team_board.py::test_at107_lost_project_refetches` | Not run |
| AT-107.14 | C (AC-29) | WEB, a team board with an R card, with a stubbed live connection | The connection delivers `view.refetch` for the team board | The view removes the R card and keeps only what the reload returns | AC-29, DEC-45.15 | `web/src/TeamBoardLive.test.tsx` "view.refetch purges the team board and keeps only what the reload returns" | Not run |
| AT-107.15 | C (AC-29, DEC-37.3) | E2E, tab one shows the Data team board and tab two shows the editor of an R task | An administrator removes the Platform membership | Both tabs refetch their open views | AC-29, RT-07 | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" | Not run |
| AT-107.16 | C (AC-29) | E2E, the same | Both tabs handle the control | Both tabs remove every R card and value from the views | AC-29 | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" | Not run |
| AT-107.17 | C (AC-29) | LIVE and WEB, the same | Both tabs handle the control | No R card or value stays in the caches or the stored query data | AC-29 | Gap. Partial: `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" checks the screen only | Not run |
| AT-107.18 | C (AC-29) | E2E, the same, with a drag in progress on an R card in tab one | Both tabs handle the control | The drag is cancelled, and the drop moves nothing | AC-29 | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" | Not run |
| AT-107.19 | C (AC-29) | E2E, the same, with the editor open on another R task in tab two | Both tabs handle the control | The editor shows no R data | AC-29 | `e2e/tests/live-team-board.spec.ts` "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" | Not run |
| AT-107.20 | C (AC-29) | LIVE, a Contributor on the Data team board, which holds no R task | An administrator removes the Platform membership | The Contributor receives no purge control | AC-29 rule 2 | `api/tests/test_live_team_board.py::test_unaffected_team_board_no_refetch` | Not run |

## 8. Increment 3 items of DEC-55.2 (06, section 5.15)

DEC-55.2 (C) adds the parent tests AT-140 to AT-145 for the Increment 3 items that no earlier acceptance test named. Packet 127 derives their child cases here. Section 8 keeps its number, so the references to sections 9 to 14 stay valid.

- Each case comes only from the parent text in 06, section 5.15, and from the DEC text that the parent names.
- "Content that the sources do not state (DEC-55.2)" in 07, section 5.34, lists the C rules that the parents do not restate. They give no case here. Open items 33 to 37 record them.
- DEC-56 (C) adds the content of open items 33 to 37 to AT-140, AT-141, AT-143 and AT-144. Packet 130 derives its cases: AT-140.8, AT-141.12 to AT-141.46, AT-143.16 to AT-143.19 and AT-144.12. AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 are C by DEC-56.4.
- DEC-58 (C) answers open items 38 to 40. Packet 133 derives its cases: AT-141.47 to AT-141.50 and AT-144.13.
- The planned evidence of the cases of this section cites tests on main at `9a86c0d` (packet 127). The cases that packet 130 adds cite main at `572d242`. The cases that packet 133 adds cite main at `a999ba5`. The other sections cite `db2de8c`.
- The Increment 3 cases can use the access fixture with the rows of each test (DEC-55.5).

### AT-140 Status-change notifications

Parent: C. Index: 3. Increment 3 part: all. The comment notification part of DEC-42.3 is in AT-64 (AT-64.14 to AT-64.16).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-140.1 | C (DEC-42.3) | ACC, an Intranet refresh task of the owner with `owner`, `contributor` and `admin` as assignees. The owner is also the actor. Open item 33 (D1) covers the actor | The owner moves the task to Blocked | `contributor` gets a status notification of the change | NT-01, DEC-42.3 | `api/tests/test_task_notifications.py::test_nt01_status_notifies_assignees_not_actor` | Not run |
| AT-140.2 | C (DEC-42.3) | ACC, a task with `admin` as assignee. `contributor` was an assignee and was removed before the change | The owner moves the task to another workflow state | `contributor` gets no status notification | NT-01, DEC-42.3 | Gap | Not run |
| AT-140.3 | C (Increment 3 row) | ACC, a Research pipeline task with `contributor` as assignee. `contributor` reads the project only through Platform and then leaves Platform | The owner moves the task to Done | `contributor` gets no status notification | NT-01, 06 section 2.3 (Increment 3 row), DEC-42.3, AC-03 | `api/tests/test_task_notifications.py::test_assignee_without_access_not_notified` | Not run |
| AT-140.4 | C (Increment 3 row) | ACC, an operational Platform task with `contributor` as assignee. `contributor` then leaves Platform | The owner moves the task to In Progress | `contributor` gets no status notification | NT-01, 06 section 2.3 (Increment 3 row), DEC-42.3, AC-17 | `api/tests/test_task_notifications.py::test_operational_member_left_not_notified` | Not run |
| AT-140.5 | C (Increment 3 row) | ACC, a task with `contributor` and `admin` as assignees. `contributor` is then suspended | The owner moves the task to Blocked | `contributor` gets no status notification | NT-01, 06 section 2.3 (Increment 3 row), DEC-42.3, OPS-02 | `api/tests/test_task_notifications.py::test_ineligible_assignee_not_notified` (the `suspended` change) | Not run |
| AT-140.6 | C (DEC-42.3) | WEB, an inbox answer with a status notification to Blocked | Opens the inbox | The inbox lists the status notification | NT-01, DEC-42.3 | `web/src/Inbox.test.tsx` "labels the status and comment kinds (NT-01, AT-64)" | Not run |
| AT-140.7 | C (DEC-42.3) | ACC, the setup of AT-140.1 | The owner moves the task to Blocked | `admin` gets a status notification of the change | NT-01, DEC-42.3 | `api/tests/test_task_notifications.py::test_nt01_status_notifies_assignees_not_actor` | Not run |
| AT-140.8 | C (DEC-56.1) | ACC, the setup of AT-140.1 | The owner moves the task to Blocked | The owner gets no status notification of the change | NT-01, DEC-42.3, DEC-56.1 | `api/tests/test_task_notifications.py::test_nt01_status_notifies_assignees_not_actor` | Not run |

### AT-141 Bulk assignee replacement and team change

Parent: C. Index: 3. Increment 3 part: all. Bulk archive of Done tasks is Increment 4 (section 10). AT-106 holds the bulk team change under a concurrent revocation.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-141.1 | C (DEC-52.6) | ACC, three Intranet refresh tasks of the owner. Two have `contributor` (X) as their only assignee | The owner runs a bulk assignee replacement of X with `stranger` (Y) on the three tasks | Each task that had X now has Y in place of X | BK-01, DEC-52.6 | Gap. Partial: `api/tests/test_bulk_api.py::test_replacement_notifies_new_assignee` checks the activity entry and the notification of Y, but not the stored assignees | Not run |
| AT-141.2 | C (DEC-52.6) | ACC, a task with X and a third person W as assignees | The owner runs a bulk assignee replacement of X with Y on the task | W stays an assignee of the task | BK-01, DEC-52.6 | Gap. Partial: `api/tests/test_bulk_concurrency.py::test_replacement_and_single_assignee_add` keeps a person that a single add gives during the batch. No test has W before the batch | Not run |
| AT-141.3 | C (DEC-52.6) | E2E, two tasks of a new project with `contributor` (X) as their only assignee | The Contributor selects both cards on the project board and runs a bulk removal of X, with no person to add | X is no longer an assignee of the task | BK-01, DEC-52.6 | `e2e/tests/bulk-selection.spec.ts` "BK-01, BK-02, DEC-52.6, ON-03: select mode on the project board removes a person". The board cards read after the write show "Unassigned" | Not run |
| AT-141.4 | C (DEC-52.6) | ACC, a task with X and a third person W as assignees | The owner runs a bulk assignee replacement that removes X, with no Y | W stays an assignee of the task | BK-01, DEC-52.6 | Gap. Partial: `api/tests/test_bulk_api.py::test_replacement_variants` (`y-assigned`) has a second assignee, but it checks only the activity action | Not run |
| AT-141.5 | C (DEC-52.5) | ACC, three Platform tasks of Intranet refresh | The owner runs a bulk team change to Data on the three tasks | The responsible team of each task is Data | BK-01, DEC-52.5 | `api/tests/test_bulk_api.py::test_team_change_of_three_tasks` | Not run |
| AT-141.6 | C (DEC-53.1) | ACC, a Platform task of Board pack after Board pack became Completed, not archived | An administrator runs a bulk team change to Data on the task | The service refuses the team change of the task | LIF-03, DEC-53.1 | `api/tests/test_bulk_api.py::test_bk02_denied_closed_project` | Not run |
| AT-141.7 | C (DEC-53.1) | ACC, a task of a Cancelled project that is not archived | An administrator runs a bulk team change on the task | The service refuses the team change of the task | LIF-03, DEC-53.1 | Gap | Not run |
| AT-141.8 | C (DEC-53.1) | ACC, a Data task of Old pilot, which is Completed and archived | An administrator runs a bulk team change to Platform on the task | The service refuses the team change of the task | LIF-03, DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_open_tasks_still_block` | Not run |
| AT-141.9 | C (DEC-53.1) | ACC, a task of a Completed project that is not archived, which the acting Contributor reads | The Contributor runs a bulk team change on the task | The service refuses the team change of the task | LIF-03, DEC-53.1 | Gap. Partial: `api/tests/test_bulk_api.py::test_bk02_replacement_denied` (`closed-project`) refuses a replacement, not a team change | Not run |
| AT-141.10 | C (DEC-53.1) | ACC, a task of a Cancelled project that is not archived, which the acting Contributor reads | The Contributor runs a bulk team change on the task | The service refuses the team change of the task | LIF-03, DEC-53.1 | Gap | Not run |
| AT-141.11 | C (DEC-53.1) | ACC, a Platform task of Old pilot, which is Completed and archived | The owner runs a bulk team change to Data on the task | The service refuses the team change of the task | LIF-03, DEC-53.1 | `api/tests/test_bulk_api.py::test_bk02_denied_items` | Not run |
| AT-141.12 | C (DEC-56.2) | ACC, 100 Platform tasks of Intranet refresh | The owner runs a bulk team change to Data on the 100 tasks | The service accepts the batch | BK-01, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk01_hundred_ids` | Not run |
| AT-141.13 | C (DEC-56.2) | ACC, 101 task IDs | The owner asks for a bulk team change to Data on the 101 tasks, as a preview and as a write | The service refuses each request | BK-01, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk01_body_refused` (`101-ids`, `101-writes`) | Not run |
| AT-141.14 | C (DEC-56.2) | ACC, one task ID and a board filter in place of explicit task IDs | The owner asks for the preview of a bulk team change with the filter | The service refuses the request | BK-01, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk01_body_refused` (`filter`) | Not run |
| AT-141.15 | C (DEC-56.2) | WEB, a project board with 101 cards in select mode, with 100 cards selected | Selects card 101 | The screen does not let the user select card 101 | BK-01, DEC-56.2 | `web/src/BoardSelect.test.tsx` "bk01 the selection holds at most 100 cards, and leaving select mode clears it" | Not run |
| AT-141.16 | C (DEC-56.2) | ACC, two Platform tasks of Intranet refresh | The owner asks for the preview of a bulk team change to Data on the two tasks | The preview states the action, a team change | BK-01, DEC-56.2 | `api/tests/test_bulk_api.py::test_preview_team_change_changes_nothing` | Not run |
| AT-141.17 | C (DEC-56.2) | ACC, the setup of AT-141.16 | The owner asks for the preview of a bulk team change to Data on the two tasks | The preview gives the selected count, 2 | BK-01, DEC-56.2 | `api/tests/test_bulk_api.py::test_preview_team_change_changes_nothing` | Not run |
| AT-141.18 | C (DEC-56.2) | ACC, the setup of AT-141.16 | The owner asks for the preview of a bulk team change to Data on the two tasks | The preview gives Data as the resulting team of each task | BK-01, DEC-56.2 | `api/tests/test_bulk_api.py::test_preview_team_change_changes_nothing` | Not run |
| AT-141.19 | C (DEC-56.2) | ACC, an Intranet refresh task with `contributor` (X) as its only assignee | The owner asks for the preview of a bulk assignee replacement of X with `stranger` (Y) | The preview gives Y as the resulting assignee of the task | BK-01, DEC-52.6, DEC-56.2 | `api/tests/test_bulk_api.py::test_preview_replacement_shows_assignees` | Not run |
| AT-141.20 | C (DEC-56.2) | WEB, a project board with two selected cards and the action Change team to Data | Selects Preview | The dialog shows the selected count | BK-01, DEC-56.2 | `web/src/BoardSelect.test.tsx` "bk02 preview then confirm sends the selected IDs and the preview revisions" | Not run |
| AT-141.21 | C (DEC-56.2) | WEB, the setup of AT-141.20 | Selects Preview | The dialog shows Data as the resulting team | BK-01, DEC-56.2 | `web/src/BoardSelect.test.tsx` "bk02 preview then confirm sends the selected IDs and the preview revisions" | Not run |
| AT-141.22 | C (DEC-56.2) | WEB, a project board with one selected card that has Ada as assignee, and the action Replace assignee of Ada with Bea | Selects Preview | The dialog shows Bea as the resulting assignee | BK-01, DEC-52.6, DEC-56.2 | `web/src/BoardSelect.test.tsx` "bk02 cancel closes the dialog and sends no write" | Not run |
| AT-141.23 | C (DEC-56.2) | WEB, the setup of AT-141.20 | Selects Preview | The dialog shows the action | BK-01, DEC-56.2 | Gap | Not run |
| AT-141.24 | C (DEC-56.2) | ACC, 99 Platform tasks of Intranet refresh and one Platform task of Private budget, which `contributor` cannot read | `contributor` runs a bulk team change to Data on the 100 tasks | The service refuses the batch | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_last_of_hundred_hidden` | Not run |
| AT-141.25 | C (DEC-56.2) | ACC, an operational Platform task. The owner is not a member of Data | The owner runs a bulk team change to Data on the task | The service refuses the batch | BK-02, AC-17, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_denied_items` | Not run |
| AT-141.26 | C (DEC-56.2) | ACC, a Platform task of Intranet refresh. Legacy is a retired team | An administrator runs a bulk team change to Legacy on the task | The service refuses the batch | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_destination_team_refused` (`retired`) | Not run |
| AT-141.27 | C (DEC-56.2) | ACC, an Intranet refresh task and a Private budget task, each with `admin` (X) as assignee. `contributor` (Y) cannot read Private budget | The owner runs a bulk assignee replacement of X with Y on the two tasks | The service refuses the batch | BK-02, TK-03.P, DEC-56.2 | `api/tests/test_bulk_api.py::test_replacement_ineligible_person` | Not run |
| AT-141.28 | C (DEC-56.2) | ACC, an archived Platform task of Intranet refresh | The owner runs a bulk team change to Data on the task | The service refuses the batch | BK-02, AC-19, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_denied_items` | Not run |
| AT-141.29 | C (DEC-56.2) | ACC, two Platform tasks of Intranet refresh. The owner asks for the preview of a bulk team change to Data, then moves the second task to In Progress | The owner confirms the bulk team change with the revisions of the preview | The service refuses the batch | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_stale_after_preview` | Not run |
| AT-141.30 | C (DEC-56.2) | ACC, the setup of AT-141.29 | The owner confirms the bulk team change with the revisions of the preview | The first task keeps its team | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_stale_after_preview` | Not run |
| AT-141.31 | C (DEC-56.2) | ACC, a Platform task of Intranet refresh, and the tasks of AT-141.25 and AT-141.28 | The owner runs a bulk team change to Data on the three tasks | The Intranet refresh task keeps its team | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_denied_items` | Not run |
| AT-141.32 | C (DEC-56.2) | ACC, the setup of AT-141.27 | The owner runs a bulk assignee replacement of X with Y on the two tasks | The Intranet refresh task keeps X as its assignee | BK-02, TK-03.P, DEC-56.2 | Gap. Partial: `api/tests/test_bulk_api.py::test_replacement_ineligible_person` checks the answer and the notifications, not the stored assignees | Not run |
| AT-141.33 | C (DEC-56.2) | ACC, two Platform tasks of Intranet refresh with `contributor` as assignee. The batch fails after it changed the first task | The owner runs a bulk team change to Data on the two tasks | No selected task changes | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_partial_failure_changes_nothing` (`change_team`) | Not run |
| AT-141.34 | C (DEC-56.2) | ACC, the tasks of AT-141.33. The batch fails after it changed the first task | The owner runs a bulk assignee replacement of `contributor` with `stranger` on the two tasks | No selected task changes | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_partial_failure_changes_nothing` (`replace_assignee`) | Not run |
| AT-141.35 | C (DEC-56.2) | ACC, the setup of AT-141.24 | `contributor` runs the bulk team change to Data on the 100 tasks | The answer names neither the Private budget task nor its project | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_bk02_last_of_hundred_hidden` | Not run |
| AT-141.36 | C (DEC-56.2) | WEB, three selected cards. The preview answer refuses the first card as not found and the third card as denied | Selects Preview | The message does not name the first card | BK-02, DEC-56.2 | `web/src/BoardSelect.test.tsx` "bk02 a rejected preview counts a not_found item and never names it" | Not run |
| AT-141.37 | C (DEC-56.2) | ACC, three Platform tasks of Intranet refresh | The owner runs a bulk team change to Data on the three tasks | Each task has one activity event of the team change | BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_team_change_of_three_tasks` | Not run |
| AT-141.38 | C (DEC-56.2) | ACC, two Intranet refresh tasks with `contributor` (X) as assignee | The owner runs a bulk assignee replacement of X with `stranger` (Y) on the two tasks | Each task has one activity event of the replacement | BK-02, DEC-52.6, DEC-56.2 | Gap. Partial: `api/tests/test_bulk_api.py::test_replacement_notifies_new_assignee` checks the last activity entry of each task, not the number of entries | Not run |
| AT-141.39 | C (DEC-56.2) | ACC, three Platform tasks of Intranet refresh, an organisation project. `stranger` is a Contributor with no team membership and no assignment | `stranger` runs a bulk team change to Data on the three tasks | The responsible team of each task is Data | AC-08, BK-02, DEC-56.2 | Gap | Not run |
| AT-141.40 | C (DEC-56.2) | ACC, three Platform tasks of Research pipeline. `contributor` reads them through the Platform grant and is not an assignee | `contributor` runs a bulk team change to Data on the three tasks | The responsible team of each task is Data | AC-08, BK-02, DEC-56.2 | Gap. Partial: `api/tests/test_bulk_concurrency.py::test_at106_bulk_team_change_grant_removal` (`bulk`) checks this change, with a concurrent grant removal after the write | Not run |
| AT-141.41 | C (DEC-56.2) | ACC, Platform tasks of Intranet refresh, Research pipeline and Private budget | An administrator runs a bulk team change to Data on the three tasks | The service accepts the batch | AC-08, BK-02, DEC-56.2 | `api/tests/test_bulk_live.py::test_departures_only_for_readable_tasks` | Not run |
| AT-141.42 | C (DEC-56.2) | ACC, a To Do and an In Progress operational Data task. `admin` is not a member of Platform | An administrator runs a bulk team change to Platform on the two tasks | The service accepts the batch | AC-17, BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_retirement_checklist` | Not run |
| AT-141.43 | C (DEC-56.2) | ACC, an operational Platform task. `contributor` is a member of Platform and of Data | `contributor` runs a bulk team change to Data on the task | The service accepts the batch | AC-17, BK-02, DEC-56.2 | Gap | Not run |
| AT-141.44 | C (DEC-56.2) | ACC, an operational Platform task with `contributor` (X) as assignee. `stranger` (Y) is not a member of Platform | The owner runs a bulk assignee replacement of X with Y on the task | The service refuses the batch | AC-17, BK-02, DEC-56.2 | Gap | Not run |
| AT-141.45 | C (DEC-56.2) | ACC, the task of AT-141.44. `suspended` (Y) is a suspended member of Platform | The owner runs a bulk assignee replacement of X with Y on the task | The service refuses the batch | AC-17, BK-02, DEC-56.2 | Gap | Not run |
| AT-141.46 | C (DEC-56.2) | ACC | `viewer` asks for a bulk team change and a bulk assignee replacement, each as a preview and as a write | The service refuses each request | AC-02, BK-02, DEC-56.2 | `api/tests/test_bulk_api.py::test_viewer_forbidden` | Not run |
| AT-141.47 | C (DEC-58.1) | ACC, the setup of AT-141.24, and a second batch with a task ID that does not exist in place of the Private budget task | `contributor` runs the bulk team change to Data on each batch | The two batches get the same answer | BK-02, DEC-56.2, DEC-58.1 | Gap. Partial: `api/tests/test_bulk_api.py::test_bk02_last_of_hundred_hidden` checks the answer to the change with the Private budget task (`422`, item reason `not_found`). It compares that answer with the preview of the batch with a missing task ID. It sends no bulk change with a missing task ID | Not run |
| AT-141.48 | C (DEC-58.1) | ACC, an Intranet refresh task and a Private budget task, each with `admin` (X) as assignee. `contributor` cannot read Private budget. A second batch has a task ID that does not exist in place of the Private budget task | `contributor` runs a bulk assignee replacement that removes X, with no Y, on each batch | The two batches get the same answer | BK-02, DEC-56.2, DEC-58.1 | `api/tests/test_bulk_api.py::test_bk02_replacement_hidden` | Not run |
| AT-141.49 | C (DEC-58.3) | ACC, a Platform task of Intranet refresh | The owner runs a bulk team change to Platform on the task | The bulk change writes no activity event for the task | BK-02, DEC-56.2, DEC-58.3 | Gap. Partial: `api/tests/test_bulk_api.py::test_team_change_of_unchanged_task` checks the answer, the task row and the revision. It does not read the activity entries | Not run |
| AT-141.50 | C (DEC-58.3) | ACC, three Intranet refresh tasks. Two have `contributor` (X) as assignee. The third task does not have X | The owner runs a bulk assignee replacement of X with `stranger` (Y) on the three tasks | The bulk change writes no activity event for the third task | BK-02, DEC-56.2, DEC-58.3 | Gap. Partial: `api/tests/test_bulk_api.py::test_replacement_notifies_new_assignee` checks that the row of the third task does not change. It reads the activity entries of the first two tasks only | Not run |

### AT-142 Team retirement checklist

Parent: C. Index: 3. Increment 3 part: all. "Open project" means a project that is not archived and is Planned, Active or On Hold (DEC-53.1).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-142.1 | C (DEC-41.1) | ACC, Data with a To Do and an In Progress operational task, a Done task and an archived task | An administrator retires Data | The service refuses the retirement (`409 team_has_outstanding_work`) | DEC-41.1, DEC-53.1 | `api/tests/test_bulk_api.py::test_retirement_checklist` | Not run |
| AT-142.2 | C (DEC-53.1) | ACC, Data with a To Do task of Board pack, which is On Hold and not archived | An administrator reads the outstanding tasks of Data | The list holds the Board pack task | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_open_tasks_still_block` | Not run |
| AT-142.3 | C (DEC-53.1) | ACC, Data with a To Do task of Intranet refresh, which is Active and not archived | An administrator reads the outstanding tasks of Data | The list holds the Intranet refresh task | DEC-53.1 | `api/tests/test_bulk_api.py::test_outstanding_tasks_project_item` | Not run |
| AT-142.4 | C (DEC-53.1) | ACC, Data with a To Do task of a Planned project that is not archived | An administrator reads the outstanding tasks of Data | The list holds the task of the Planned project | DEC-53.1 | Gap | Not run |
| AT-142.5 | C (DEC-41.1, DEC-53.1) | ACC, Data with a To Do task and a Done task of Intranet refresh | An administrator reads the outstanding tasks of Data | The list does not hold the Done task | DEC-41.1, DEC-53.1 | `api/tests/test_bulk_api.py::test_outstanding_tasks_project_item` | Not run |
| AT-142.6 | C (DEC-41.1, DEC-53.1) | ACC, Data with two open operational tasks, a Done task and an archived task | An administrator reads the outstanding tasks of Data | The list does not hold the archived task | DEC-41.1, DEC-53.1 | `api/tests/test_bulk_api.py::test_outstanding_tasks_paged` | Not run |
| AT-142.7 | C (DEC-41.1, DEC-53.1) | ACC, Data with a Done task and an archived task of Board pack, and a task of Old pilot | An administrator retires Data | The retirement succeeds | DEC-41.1, DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_done_and_archived_with_closed` | Not run |
| AT-142.8 | C (DEC-41.1, DEC-53.1) | ACC, the setup of AT-142.1 after the refusal | The administrator moves the listed tasks to Platform with the bulk team change, then retires Data | The retirement succeeds | DEC-41.1, DEC-53.1, BK-02 | `api/tests/test_bulk_api.py::test_retirement_checklist` | Not run |
| AT-142.9 | C (DEC-41.1) | ACC, the setup of AT-142.1 after the refusal | The administrator moves each listed task to Done, then retires Data | The retirement succeeds | DEC-41.1 | Gap | Not run |
| AT-142.10 | C (DEC-53.1) | ACC, Data with an operational task, a task of Board pack (On Hold) and a task of Old pilot (Completed, archived) | An administrator reads the outstanding tasks of Data | The list does not hold the Old pilot task | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_open_tasks_still_block` | Not run |
| AT-142.11 | C (DEC-41.1, DEC-53.1) | WEB and E2E, a team with outstanding tasks | Opens the retirement checklist, moves every listed task to another team, then selects Retire team | The screen shows that the team is retired | DEC-41.1, DEC-53.1, BK-02 | `web/src/AdminRetireTeam.test.tsx` "dec41.1 the checklist moves the selected tasks to another team, repeats, then retires", `e2e/tests/bulk-selection.spec.ts` "DEC-41.1, BK-02: the retirement checklist moves the outstanding tasks and retires the team" | Not run |
| AT-142.12 | C (DEC-53.1) | ACC, Data with one To Do task of Board pack after Board pack became Completed | An administrator retires Data | The retirement succeeds | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` (`completed`) | Not run |
| AT-142.13 | C (DEC-53.1) | ACC, Data with one To Do task of Board pack after Board pack became Cancelled | An administrator retires Data | The retirement succeeds | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` (`cancelled`) | Not run |
| AT-142.14 | C (DEC-53.1) | ACC, Data with one To Do task of Board pack after Board pack was archived | An administrator retires Data | The retirement succeeds | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` (`archived-open-status`) | Not run |
| AT-142.15 | C (DEC-53.1) | ACC, the setup of AT-142.12 | An administrator retires Data | The responsible team of the task stays Data | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` (`completed`) | Not run |
| AT-142.16 | C (DEC-53.1) | ACC, Data retired with one To Do task of Board pack, which was Completed at the retirement | Board pack becomes Active, then an administrator reads the outstanding tasks of Data | The list holds the Board pack task | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_reopened_project_after_retirement` | Not run |
| AT-142.17 | C (DEC-53.1) | ACC, the setup of AT-142.12 | An administrator retires Data | The retirement does not change the task | DEC-53.1 | `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` (`completed`) | Not run |
| AT-142.18 | C (DEC-53.1) | ACC, an open operational task of Platform and no task of Data | An administrator retires Data | The retirement succeeds | DEC-53.1 | Gap | Not run |

### AT-143 Owner and assignee handover support

Parent: C. Index: 3. Increment 3 part: all, except owner transfer (section 10). The condition of the flag comes from ON-03: state not Done and no stored assignee currently eligible. Bullet 1 of the parent, "Inactive ownership/assignment cases pass", gives no case of its own (DEC-56.3). DEC-56.4 makes the eligibility sentence of ON-02 C, so every case of AT-143 is C.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-143.1 | C (DEC-56.4) | ACC, a To Do task of Intranet refresh whose only assignee is suspended | The owner reads the project board | The card of the task shows the `needs_active_assignee` flag | ON-02, ON-03, DEC-52.9 | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` | Not run |
| AT-143.2 | C (DEC-52.9) | ACC, a To Do task of Intranet refresh with no assignee | The owner reads the project board | The card of the task shows the `needs_active_assignee` flag | ON-03, DEC-52.9 | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` | Not run |
| AT-143.3 | C (DEC-56.4) | ACC, a To Do task of Intranet refresh with a suspended assignee and `contributor` as assignees | The owner reads the project board | The card of the task does not show the flag | ON-02, ON-03, DEC-52.9 | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` | Not run |
| AT-143.4 | C (DEC-52.9) | ACC, a Done task of Intranet refresh with no assignee | The owner reads the project board with Done set to all | The card of the task does not show the flag | ON-03, DEC-52.9 | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` | Not run |
| AT-143.5 | C (DEC-56.4) | ACC, an operational Platform task whose only assignee is `stranger`, who is not a member of Platform | The owner reads the operational cards of the Platform team board | The card of the task shows the `needs_active_assignee` flag | ON-02, ON-03, DEC-52.9, AC-17 | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_operational_needs_membership` | Not run |
| AT-143.6 | C (DEC-52.9) | WEB, a board answer with one flagged card and one card without the flag. The screen shows the flag as "Needs an active assignee" | Opens the board | The flagged card shows the `needs_active_assignee` flag | ON-03, DEC-52.9 | `web/src/BoardSelect.test.tsx` "on03 the card shows the handover flag" | Not run |
| AT-143.7 | C (DEC-56.4) | ACC, the tasks of AT-143.1 to AT-143.4 and a task with an eligible assignee | The owner reads the project board with the filter value `needs_active` | The board holds only the cards with the flag | ON-02, ON-03, DEC-52.9 | `api/tests/test_needs_active_assignee.py::test_on02_filter_needs_active_on_project_board` | Not run |
| AT-143.8 | C (DEC-56.4) | ACC, the same tasks, and an operational Platform task with `contributor` as assignee | `contributor` reads the Platform team board with the filter value `needs_active` | The board holds the flagged cards | ON-02, ON-03, DEC-52.9 | `api/tests/test_needs_active_assignee.py::test_on02_filter_needs_active_on_team_board` | Not run |
| AT-143.9 | C (DEC-52.9) | WEB, a project board | Opens the filters and selects the filter value "Needs an active assignee" (option `needs_active`) | The board shows only the flagged card | ON-03, DEC-52.9 | `web/src/BoardSelect.test.tsx` "on02 the filter value goes to the API and to the address". The test mocks the filtered answer. AT-143.7 proves the server filter | Not run |
| AT-143.10 | C (DEC-52.9) | ACC, Intranet refresh and Old pilot owned by a suspended Contributor | An administrator reads the list of projects with an inactive owner | The list holds both projects of the suspended owner | ON-02, DEC-52.9 | `api/tests/test_inactive_owner_projects.py::test_on02_list_names_suspended_and_viewer_owners` | Not run |
| AT-143.11 | C (DEC-52.9) | ACC, every project owned by an enabled Contributor or an administrator | An administrator reads the list of projects with an inactive owner | The list is empty | ON-02, DEC-52.9, AC-04 | `api/tests/test_inactive_owner_projects.py::test_on02_list_excludes_enabled_contributor_owners` | Not run |
| AT-143.12 | C (DEC-52.9) | WEB, a users page answer with two projects that have an inactive owner | An administrator opens the projects with an inactive owner | The screen lists both projects | ON-02, DEC-52.9 | `web/src/AdminRetireTeam.test.tsx` "on02 the users page lists the projects with an inactive owner, read-only" | Not run |
| AT-143.13 | C (DEC-52.9) | WEB, the list of AT-143.12 | Looks for a control on the list | The list offers no control that changes a project or its owner | ON-02, DEC-52.9 | Gap. Partial: `web/src/AdminRetireTeam.test.tsx` "on02 the users page lists the projects with an inactive owner, read-only" checks the rows and that no transfer button exists, but no other change control | Not run |
| AT-143.14 | C (DEC-52.9) | WEB, the setup of AT-143.6 | Opens the board | The card without the flag does not show the `needs_active_assignee` flag | ON-03, DEC-52.9 | `web/src/BoardSelect.test.tsx` "on03 the card shows the handover flag" | Not run |
| AT-143.15 | C (DEC-56.4) | ACC, the setup of AT-143.8 | `contributor` reads the Platform team board with the filter value `needs_active` | The board holds no card of a task with an eligible assignee | ON-02, ON-03, DEC-52.9 | `api/tests/test_needs_active_assignee.py::test_on02_filter_needs_active_on_team_board` | Not run |
| AT-143.16 | C (DEC-56.3) | ACC, Intranet refresh owned by a suspended Contributor | `owner`, `contributor` and `viewer` each read the list of projects with an inactive owner | The service refuses each read | ON-02, DEC-52.9, DEC-56.3 | `api/tests/test_inactive_owner_projects.py::test_on02_list_for_administrators_only` | Not run |
| AT-143.17 | C (DEC-56.4) | ACC, a To Do task of Intranet refresh whose only assignee is `viewer`, a Portfolio viewer | The owner reads the project board | The card of the task shows the `needs_active_assignee` flag | ON-02, ON-03, DEC-52.9, DEC-56.4 | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_on_project_board` | Not run |
| AT-143.18 | C (DEC-56.4) | ACC, Research pipeline owned by `outsider`, an enabled Portfolio viewer | An administrator reads the list of projects with an inactive owner | The list holds Research pipeline | ON-02, DEC-52.9, DEC-56.4 | `api/tests/test_inactive_owner_projects.py::test_on02_list_names_suspended_and_viewer_owners` | Not run |
| AT-143.19 | C (DEC-56.4) | ACC, a To Do task of Private budget whose only assignee is `contributor`, who cannot read Private budget | The owner reads the project board | The card of the task shows the `needs_active_assignee` flag | ON-02, ON-03, DEC-52.9, DEC-56.4 | `api/tests/test_needs_active_assignee.py::test_on03_card_flag_follows_project_access` | Not run |

### AT-144 KX-07 usable position on Back to board

Parent: C. Index: 3. Increment 3 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-144.1 | C (DEC-47.17) | WEB, a project board visit with a stored position of 120 loaded To Do cards | Returns to the board with Back to board | The To Do column loads 120 cards | KX-07, DEC-47.17, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor" (project board) | Not run |
| AT-144.2 | C (DEC-47.17) | WEB and E2E, a team board visit with more loaded cards than the first page | Returns to the board with Back to board | The column loads the same number of cards as before | KX-07, DEC-47.17, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor" (team board), `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position", step "Back to board link: 60 cards and the same place of card 55" | Not run |
| AT-144.3 | C (DEC-47.17) | WEB, the setup of AT-144.1, with an anchor card 40 px below the top of the viewport | Returns to the board with Back to board | The page scrolls the anchor card back to 40 px below the top | KX-07, DEC-47.17, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor" (project board) | Not run |
| AT-144.4 | C (DEC-47.17) | WEB and E2E, the setup of AT-144.2, with the page scrolled to an anchor card | Returns to the board with Back to board | The anchor card is at the same place in the viewport as before | KX-07, DEC-47.17, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor" (team board), `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position", step "Back to board link: 60 cards and the same place of card 55" | Not run |
| AT-144.5 | C (DEC-52.15) | WEB, a project board and a team board with 100 loaded To Do cards, scrolled to 2000 px | Opens a task from the board | The session-bound memory store holds the loaded count of each column | KX-07, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" (project board, team board) | Not run |
| AT-144.6 | C (DEC-52.15) | WEB, the setup of AT-144.5 | Opens a task from the board | The history state holds no name or field value | KX-07, DEC-52.15, DEC-29.5, AC-29 rule 10 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" (project board, team board) | Not run |
| AT-144.7 | C (DEC-52.15) | WEB and E2E, a team board return after a reload, so the memory store is empty | Opens the board with the return state | The board shows only its first page of cards | KX-07, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: %s opens the board at the top" (an empty store), `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position", step "a reload loses the position: the board opens at the top with one page" | Not run |
| AT-144.8 | C (DEC-52.15) | WEB, the setup of AT-144.5 | Opens a task from the board | The session-bound memory store holds the anchor card ID | KX-07, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" (project board, team board) | Not run |
| AT-144.9 | C (DEC-52.15) | WEB, the setup of AT-144.5 | Opens a task from the board | The session-bound memory store holds the scroll offset | KX-07, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" (project board, team board) | Not run |
| AT-144.10 | C (DEC-52.15) | WEB and E2E, the setup of AT-144.5 | Opens a task from the board | The history state holds no task title | KX-07, DEC-52.15, DEC-29.5, AC-29 rule 10 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: opening a task from the %s stores the position, not in the history state" (project board, team board), `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position", step "Back to board link: 60 cards and the same place of card 55" | Not run |
| AT-144.11 | C (DEC-52.15) | WEB and E2E, the setup of AT-144.7 | Opens the board with the return state | The page does not scroll to the stored offset | KX-07, DEC-52.15 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: %s opens the board at the top" (an empty store), `e2e/tests/team-board-order.spec.ts` "KX-07 usable position: Back to board restores the loaded pages and the scroll position", step "a reload loses the position: the board opens at the top with one page" | Not run |
| AT-144.12 | C (DEC-56.5) | WEB, a project board visit with a stored scroll offset of 1234 px and a stored anchor card that is no longer on the board | Returns to the board with Back to board | The page scrolls to the stored scroll offset of 1234 px | KX-07, DEC-52.15, DEC-56.5 | `web/src/BoardPosition.test.tsx` "KX-07 usable position: an anchor that left the board gives the stored offset" | Not run |
| AT-144.13 | C (DEC-58.2) | WEB, a team board visit with a stored scroll offset of 1234 px and a stored anchor card that is no longer on the board | Returns to the board with Back to board | The page scrolls to the stored scroll offset of 1234 px | KX-07, DEC-52.15, DEC-56.5, DEC-58.2 | Gap | Not run |

### AT-145 Custom fields in the task create form

Parent: C. Index: 3. Increment 3 part: all. AT-56.1 to AT-56.6 test the same DEC-52.11 form from the custom field side. The AT-56 named check stays in AT-56.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-145.1 | C (DEC-52.11) | WEB, the create form of a project board with organisation task fields and project custom fields | Opens "More fields" | The section lists the custom fields of tasks | KX-06, CF-05, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: the opened section offers both tiers and sends only the filled values" | Not run |
| AT-145.2 | C (DEC-52.11) | WEB and E2E, the same form | Opens the create form | The "More fields" section is closed | KX-06, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" | Not run |
| AT-145.3 | C (DEC-52.11) | ACC, an organisation task field and a project custom field on tasks of P1 | Creates a task in P1 with the KX-06 inputs only | The system creates the task | KX-06, CF-05, DEC-52.11 | `api/tests/test_field_values_api.py::test_at56_create_with_kx06_inputs_only` | Not run |
| AT-145.4 | C (DEC-52.11) | WEB and E2E, the create form with custom fields | Fills the KX-06 inputs only and selects Create | The system creates the task | KX-06, CF-05, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: More fields is closed by default and quick creation sends no value", `e2e/tests/task-card-fields.spec.ts` "AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field" | Not run |
| AT-145.5 | C (DEC-52.11) | ACC | The owner creates a task in Intranet refresh with a blank title | The service refuses the create | KX-06, DEC-52.11 | `api/tests/test_task_create_api.py::test_validation` (`blank`) | Not run |
| AT-145.6 | C (DEC-52.11) | ACC | The owner creates a task in Intranet refresh with no responsible team | The service refuses the create | KX-06, TK-02, DEC-52.11 | `api/tests/test_task_create_api.py::test_team_required` | Not run |
| AT-145.7 | C (DEC-52.11) | WEB, the create form of a team board | Selects Create with no Project or Operational choice | The form shows an error for the missing Project or Operational choice | KX-06, DEC-52.11 | `web/src/TeamBoardCreate.test.tsx` "KX-06: Create without a Project or Operational choice shows the error and sends nothing" | Not run |
| AT-145.8 | C (DEC-52.11) | WEB, a creator who can write some task fields and cannot write others | Opens "More fields" | The section shows only the task fields that the creator can write | KX-06, DEC-52.11 | Gap | Not run |
| AT-145.9 | C (DEC-52.11) | WEB, the create form of a team board, an organisation task field and a project custom field of a project | Opens "More fields" before any Project or Operational choice | The section shows no project custom field | KX-06, CF-07, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: on a team board the project fields follow the project choice" | Not run |
| AT-145.10 | C (DEC-52.11) | WEB, the same form | Selects the project | The section shows the project custom field of that project | KX-06, DEC-52.11 | `web/src/MoreFields.test.tsx` "AT-56: on a team board the project fields follow the project choice" | Not run |
| AT-145.11 | C (DEC-52.11) | ACC | The owner creates a task in Intranet refresh with a blank title | The service stores no task | KX-06, DEC-52.11 | `api/tests/test_task_create_api.py::test_validation` (`blank`) | Not run |
| AT-145.12 | C (DEC-52.11) | ACC | The owner creates a task in Intranet refresh with no responsible team | The service stores no task | KX-06, TK-02, DEC-52.11 | `api/tests/test_task_create_api.py::test_team_required` | Not run |
| AT-145.13 | C (DEC-52.11) | WEB, the create form of a team board | Selects Create with no Project or Operational choice | The form does not create the task | KX-06, DEC-52.11 | `web/src/TeamBoardCreate.test.tsx` "KX-06: Create without a Project or Operational choice shows the error and sends nothing" | Not run |

## 9. Coverage tables

### 9.1 Parents of the 06 tests

| Parent | Basis | Index | Child cases | Count |
|---|---|---|---|---|
| AT-04 | C | 3 | AT-04.1–AT-04.10 | 10 |
| AT-06 | C | 2 (team board in 3) | AT-06.4–AT-06.7 | 4 |
| AT-08 | C | 3 | AT-08.1–AT-08.15 | 15 |
| AT-09 | P | 3 | AT-09.1–AT-09.8 | 8 |
| AT-10 | C / P | 3 | AT-10.1–AT-10.9 | 9 |
| AT-11 | C | 3 | AT-11.1–AT-11.5 | 5 |
| AT-29 | C / P | 3 | AT-29.1–AT-29.11 | 11 |
| AT-31 | C / P | 2 (final in 7) | AT-31.10–AT-31.17 | 8 |
| AT-54 | C | 3 (projects, risks in 4) | AT-54.1–AT-54.11 | 11 |
| AT-55 | C / P | 3 (projects, risks in 4) | AT-55.1–AT-55.44 | 44 |
| AT-56 | C | 3 (required in 4) | AT-56.1–AT-56.13 | 13 |
| AT-57 | C | 3 | AT-57.1–AT-57.13 | 13 |
| AT-58 | C | 3 | AT-58.1–AT-58.16 | 16 |
| AT-59 | C | 3 | AT-59.1–AT-59.7 | 7 |
| AT-60 | C | 3 | AT-60.1–AT-60.20 | 20 |
| AT-61 | C | 3 (report filter in 5, CSV in 6) | AT-61.1–AT-61.22 | 22 |
| AT-62 | C | 2 (team board in 3, project page and archive in 4) | AT-62.21–AT-62.37 | 17 |
| AT-64 | C | 2 (comment notifications in 3) | AT-64.14–AT-64.16 | 3 |
| AT-95 | C | 2 (team board, comments and team change in 3, restore in 4) | AT-95.12–AT-95.13, AT-95.15–AT-95.30 | 18 |
| AT-97 | C | 2 (custom fields in 3) | AT-97.14–AT-97.42 | 29 |
| AT-99 | C | 3 (flags in 5) | AT-99.1–AT-99.19 | 19 |
| AT-122 | C / P | 3 | AT-122.1–AT-122.22 | 22 |
| AT-123 | C | 3 | AT-123.1–AT-123.17 | 17 |
| AT-130 | C | 2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7) | AT-130.11, AT-130.13 | 2 |
| AT-139 | C | 2 (team board in 3) | AT-139.8–AT-139.17 | 10 |
| AT-140 | C | 3 | AT-140.1–AT-140.8 | 8 |
| AT-141 | C | 3 | AT-141.1–AT-141.50 | 50 |
| AT-142 | C | 3 | AT-142.1–AT-142.18 | 18 |
| AT-143 | C | 3 | AT-143.1–AT-143.19 | 19 |
| AT-144 | C | 3 | AT-144.1–AT-144.13 | 13 |
| AT-145 | C | 3 | AT-145.1–AT-145.13 | 13 |
| **Total** | | **31 parents** | | **474** |

### 9.2 Parents of the 03 access tests

| Parent | Basis | Index | Child cases | Count |
|---|---|---|---|---|
| AT-15 | P | 1 (tasks in 2, comments in 3) | AT-15.8–AT-15.13 | 6 |
| AT-16 | C | 1 (My tasks and task create form in 2, team board in 3) | AT-16.8–AT-16.15 | 8 |
| AT-18 | C | 2 (comments in 3) | AT-18.7–AT-18.8 | 2 |
| AT-38 | C | 1 (write attempts and task read in 2, comments in 3, archive, progress updates and risks/issues in 4) | AT-38.12–AT-38.16 | 5 |
| AT-41 | C | 1 (counts, project board and task routes in 2, team board and discussion in 3) | AT-41.12–AT-41.18 | 7 |
| AT-70 | C | "3" | AT-70.1–AT-70.10 | 10 |
| AT-71 | C | "3" | AT-71.1–AT-71.10 | 10 |
| AT-72 | C | "3 (reports in 5)" | AT-72.1–AT-72.11 | 11 |
| AT-73 | C / P | "3" | AT-73.1–AT-73.6 | 6 |
| AT-75 | C | "3" | AT-75.1–AT-75.4 | 4 |
| AT-78 | C | "3 (archive revision checks in 4, export jobs in 6)" | AT-78.1–AT-78.5 | 5 |
| AT-79 | C | "3 (team CSV in 6)" | AT-79.1–AT-79.7 | 7 |
| AT-80 | C | "3" | AT-80.1–AT-80.6 | 6 |
| AT-81 | C | "3" | AT-81.1–AT-81.5 | 5 |
| AT-82 | C | "3" | AT-82.1–AT-82.7 | 7 |
| AT-83 | C | 2 (team board in 3, project page in 4) | AT-83.4–AT-83.5 | 2 |
| AT-84 | C | 3 | AT-84.1–AT-84.15 | 15 |
| AT-86 | C | 2 (team board in 3) | AT-86.4–AT-86.11 | 8 |
| AT-87 | C | 3 (progress update and project page in 4) | AT-87.1–AT-87.5 | 5 |
| AT-92 | C / P | 2 (team board in 3) | AT-92.14–AT-92.25 | 12 |
| AT-100 | C | 2 (team board in 3) | AT-100.4–AT-100.6 | 3 |
| AT-101 | C | 3 | AT-101.1–AT-101.12 | 12 |
| AT-104 | C | 3 | AT-104.1–AT-104.10 | 10 |
| AT-105 | C | 2 (comments in 3) | AT-105.5–AT-105.10 | 6 |
| AT-106 | C | 2 (bulk team change in 3, RAG change in 4) | AT-106.13–AT-106.24 | 12 |
| AT-107 | C | 2 (team board in 3, grant removal and project page in 4) | AT-107.10–AT-107.20 | 11 |
| **Total** | | **26 parents** | | **195** |

Total: 57 parents and 669 child cases. Every parent maps to at least one child case. Every case has the state Not run.

### 9.3 Basis and planned evidence

| Kind | Count |
|---|---|
| Basis C | 633 |
| Basis P | 36 |
| Evidence: a test on main | 544 |
| Evidence: Manual (section 12) | 5 |
| Evidence: Gap (section 11) | 120 |
| **Total** | **669** |

A tester can check the counts with the commands in `docs/test-plans/115-i3-atomic-catalogue.md`. `docs/test-plans/133-i3-catalogue-dec-58-cases.md` gives the check for the 57 parents. Packet 127 added 75 cases to section 8: 69 C, 6 P, 63 with a test on main and 12 gaps. Packet 130 adds 41 cases: 41 C, 33 with a test on main and 8 gaps. It also changes six cases from P to C (DEC-56.4). Packet 133 adds five cases (DEC-58): five C, one with a test on main and four gaps. Section 8 now holds 121 cases: 121 C, 97 with a test on main and 24 gaps.

## 10. Parts that a later increment covers

These parts give no Increment 3 case. Each row names its later increment and the deciding source.

- The planned increment column of the 06 index (C, TEST-01) or a DEC decides most rows.
- Some rows have no later part in the index. There the deciding rule is TEST-01 (C): a case maps to the first increment that delivers its feature. The Increment row of 06, section 2.3, names that increment. Question Q1 asks David to confirm these rows.

| Parent | Part | Later increment | Source |
|---|---|---|---|
| AT-31 | Supported screen sizes and the WCAG 2.2 A and AA evaluation, also for the comment journey (this includes the narrow screen) | 7 | 06 index "2 (final in 7)", DEC-47.7, DEC-50.14 |
| AT-38 | Archive, progress updates and risks/issues | 4 | 06 index "1 (write attempts and task read in 2, comments in 3, archive, progress updates and risks/issues in 4)" |
| AT-54 | Bullet 1: organisation fields on projects and on risks/issues | 4 | 06 index: "3 (projects, risks in 4)" |
| AT-54 | Bullet 2, second sentence: an organisation field does not appear on records of another type (project or risk/issue records with custom fields) | 4 | 06 index: "3 (projects, risks in 4)". 06 section 2.3, Increment 4 row |
| AT-54 | Bullet 3 and bullet 4: the project custom field on risks/issues of P1 | 4 | 06 index: "3 (projects, risks in 4)" |
| AT-55 | Value validation on projects and on risks/issues | 4 | 06 index: "3 (projects, risks in 4)" |
| AT-56 | Bullet 2: "required when created" on an organisation project field and on a risk/issue field | 4 | 06 index: "3 (required in 4)". CF-05. DEC-52.11 |
| AT-56 | Bullet 3: projects created before the field became required stay valid and readable | 4 | 06 index: "3 (required in 4)". CF-05 |
| AT-56 | Bullet 4: the next edit of such a project requires a value | 4 | 06 index: "3 (required in 4)". CF-05 |
| AT-57 | Bullet 1: a retired field leaves new reports | 5 | TEST-01 (06 section 2.3: reports come in the Increment 5 row). Spec 065, "Acceptance mapping", AT-57 row (P, DEC-52.16) |
| AT-57 | Retire and restore on projects and risks/issues | 4 | TEST-01. 06 section 2.3, Increment 4 row: "AT-54–AT-58 pass for projects and risks/issues" |
| AT-58 | Type changes and option mapping on project and risk/issue fields | 4 | TEST-01. 06 section 2.3, Increment 4 row: "AT-54–AT-58 pass for projects and risks/issues" |
| AT-59 | The definition limits of the project and risk/issue record types | 4 | TEST-01. 06 section 2.3: the Increment 4 row delivers custom fields on projects and risks/issues |
| AT-60 | Project and risk/issue value activity, and the definition audit of project and risk/issue fields | 4 | TEST-01. 06 section 2.3: the Increment 3 row has custom fields on tasks, the Increment 4 row on projects and risks/issues. Spec 065, "Cases with no packet in Increment 3" |
| AT-61 | A promoted single-select task field in the Team work report filters (RCF-07, AT-67, AT-124) | 5 | 06 index: "3 (report filter in 5, CSV in 6)". 06 Increment 5 row |
| AT-61 | A promoted text task field is not offered in report filters | 5 | 06 index: "3 (report filter in 5, CSV in 6)" |
| AT-61 | A promoted text task field is a `cf_` column in the Team work CSV | 6 | 06 index: "3 (report filter in 5, CSV in 6)". 06 Increment 6 row |
| AT-62 | The project page and the archive | 4 | 06 index: "2 (team board in 3, project page and archive in 4)" |
| AT-70 | Organisation fields of the project and risk/issue record types | 4 | TEST-01. 06 section 2.3, Increment 4 row |
| AT-71 | Project custom fields on risks/issues | 4 | TEST-01. 06 section 2.3, Increment 4 row |
| AT-72 | The report assertion: reports show no label, help text or option of the field, and a known key gets the answer of an unknown key | 5 | 06 index "3 (reports in 5)". Spec 065, "Cases with no packet in Increment 3" |
| AT-78 | The disclosure revision checks for a task archive, a project archive with its effect on child tasks, and a bulk archive | 4 | 06 index "3 (archive revision checks in 4, export jobs in 6)". DEC-52.5 (bulk archive in Increment 4) |
| AT-78 | The refusal of the CSV and PDF downloads with an invitation to regenerate. The queued, running and completed job cases. No publication under the old revision | 6 | 06 index "3 (archive revision checks in 4, export jobs in 6)". Spec 065, "Cases with no packet in Increment 3" |
| AT-79 | The team CSV request by the Contributor who is not a member of the responsible team | 6 | 06 index "3 (team CSV in 6)" |
| AT-83 | The project page subscription of the Portfolio viewer succeeds | 4 | 06 index: "2 (team board in 3, project page in 4)" |
| AT-87 | Withdrawn progress update, and the project page watchers | 4 | 06 index "3 (progress update and project page in 4)" |
| AT-95 | Bullet 6, the restore part: AT-95.14, a task that leaves the project board by an archive and is restored | 4 | 06 index "2 (team board, comments and team change in 3, restore in 4)", DEC-50.4 |
| AT-97 | Report tables and dashboards offer no sorting by custom fields | 5 | TEST-01 (06 section 2.3, Increment 5 row: reports and dashboards). Spec 065, "Cases with no packet in Increment 3". Increment 2 catalogue, section 10 |
| AT-99 | A past, today or near "Due date" creates no attention flag | 5 | 06 index: "3 (flags in 5)". 06 Increment 5 row (RCF-05, RCF-06) |
| AT-99 | Reports do not count the fields as target dates (RCF-05) | 5 | TEST-01 (06 section 2.3, Increment 5 row, RCF-05) |
| AT-106 | The owner-only RAG change against each revocation, in both orders | 4 | 06 index "2 (bulk team change in 3, RAG change in 4)", DEC-47.2 |
| AT-107 | The trigger "an administrator removes the user's grant to R" | 4 | 06 index: "2 (team board in 3, grant removal and project page in 4)", DEC-45.15 |
| AT-107 | The repeat with a Portfolio viewer on a project page when a field becomes "Contributors only" | 4 | 06 index: "2 (team board in 3, grant removal and project page in 4)", DEC-45.15 |
| AT-123 | CSV output does not show the removed values to a reader of P2 | 6 | TEST-01 (06 section 2.3, Increment 6 row: CSV). Spec 065, "Acceptance mapping" |
| AT-123 | PDF output does not show the removed values to a reader of P2 | 6 | TEST-01 (06 section 2.3, Increment 6 row: PDFs). Spec 065, "Acceptance mapping" |
| AT-130 | The project page sample (AT-130.12) | 4 | 06 index, DEC-50.3 |
| AT-130 | The run "with an export running" | 6 | 06 index, DEC-47.5 |
| AT-130 | The final measurement | 7 | 06 index |
| AT-141 | Bulk archive of Done tasks | 4 | DEC-52.5, 06 section 5.15 (AT-141) |
| AT-143 | Owner transfer | 4 | DEC-52.9, AT-19, 06 section 5.15 (AT-143) |

AT-101 is whole in Increment 3. DEC-45, build-plan condition 3, gives it to the validation packet I3-22 after the live team board. Packet 095 is that packet, so AT-101 has cases here.

## 11. Child cases with no planned evidence (gaps)

The catalogue invents no test for these cases. A later test packet or a decision closes each one, before or during the Increment 3 acceptance run.

| Case | What is missing | Note |
|---|---|---|
| AT-04.10 | A screen test of a project board with cards of two teams | `Board.test.tsx` uses Platform cards only. The API part is AT-04.1 |
| AT-08.6 | A check that the stored comment does not change after the denied edit of another Contributor | `test_only_author_edits` asserts the 403 only |
| AT-09.5 | A read of the team board route after a drop on the project board | `test_drop_between_neighbours` reads the stored team order. The E2E case AT-09.6 covers the screen |
| AT-09.8 | A comment added from the team board and read from the project board | `comments.spec.ts` covers the other direction only (AT-09.7) |
| AT-10.1 | A read of the old team board after a team change | `test_team_change` reads the new board. `test_at86_team_change_departure` checks a live frame. The E2E case AT-10.2 covers the screen |
| AT-11.5 | A project list count of a task with three assignees | No test reads `task_counts` for a task with several assignees. Refer to open item 32 |
| AT-29.11 | A screen check of the time of the hide | The Vitest test matches only "Hidden by Ada Admin" |
| AT-38.14 | A Portfolio viewer request to the comment edit route | `test_viewer_team_exposure.py`, lines 152 and 153, say "Viewers get 404 (test_comments_api.py)", but that file has no such request |
| AT-38.15 | Portfolio viewer requests to the hide and unhide routes | The same comment in `test_viewer_team_exposure.py` |
| AT-41.17 | A Portfolio viewer request to `GET /api/v1/tasks/{task_id}/project-link-comments` | `test_preview_page_cursor_rules` uses `stranger`. `test_viewer_route_walk` uses an unknown task ID and checks keys only |
| AT-55.23 | A value below -10^15 for a number field | The refusal test covers LIMIT + 1 only |
| AT-55.35 | An API test that saves a text value with HTML and reads it back unchanged as plain text | The screen escaping has WEB evidence (AT-55.36, AT-55.37) |
| AT-57.10 | A task read after a restore that shows the same value | The test reads the database only. AT-57.11 shows the same filter matches after a restore |
| AT-58.7 | A read of a task, a card, a board filter or an activity entry after an option rename | The rename test checks the definition only |
| AT-58.8 | A read of the stored task value after an option rename | Values store the option ID, and the rename keeps the ID. No test reads the stored value |
| AT-58.12 | Proof that the job applies the mapping after a late worker start and a purge | The packet 113 test stops at the dispatch. `test_rollback_to_this_image_then_forward` shows a late start without a purge |
| AT-58.13 | A job that fails after it changed some tasks, with every task still at its old value | All stop tests stop the job before it changes a value |
| AT-58.14 | A read of the affected tasks while the job transaction is open | The lock test reads values only after the commit |
| AT-59.5 | Retired project custom fields do not count toward the limit of 30 | Only the organisation limit test has retired fields |
| AT-59.7 | A restore of a project custom field at the limit of 30 | Only an organisation field is tested |
| AT-60.4 | A long text edit over a stored long text value, with a check that the entry holds no old text | `test_at79_value_activity` sets the first value only |
| AT-60.8 | The activity count of a multi-select option removal | `test_multi_select_removal` reads the values only |
| AT-60.16 | The audit entry of a project custom field change by the owner | `test_at71_project_field_authority` reads no audit entry |
| AT-60.17 | The audit entry of a project custom field retirement by the owner | The same |
| AT-60.18 | The audit entry of a project custom field restore by the owner | The same |
| AT-60.20 | The audit entry of a CF-10 type conversion | The code writes `field.converted` (`api/src/pm/modules/fields/enums.py`), but no test reads it |
| AT-61.7 | A screen check that a URL field has no filter control | The Vitest fixture has no URL field |
| AT-61.22 | A promoted text field with a value in the task detail | `test_at82_move_promote_move_back` reads a task with no value |
| AT-62.24 | A live assignee change on a team board, API and screen | No team board test changes assignees |
| AT-62.25 | The screen of the new team board after a team change | The pytest checks the administrator frame only |
| AT-62.29 | A team board drag held during a live move of the same card | Project board test only |
| AT-62.30 | A team board drag held during live moves of other cards | Project board test only |
| AT-62.31 | The CON-01 answer to a team board drop after a live change | The Vitest case uses Refresh and sends nothing |
| AT-62.32 | The unsaved move after a live change during a team board drag | The Vitest case uses Refresh |
| AT-62.33 | A team board drop that saves after live moves of other cards | No test |
| AT-62.34 | A filtered team board loses a task that no longer matches | Project board test only |
| AT-62.35 | The filter notice on a team board | Project board test only |
| AT-62.37 | The Reconnecting indicator on a team board | Project board test only |
| AT-64.15 | A screen check of the unread count right after the comment, before any other event | The Playwright test reads the count after a later move |
| AT-71.6 | A restore request by a non-owner Contributor who reads the project | `test_at71_project_field_authority` sends create, change and retire only |
| AT-71.8 | A restore request by a former owner who is now a Portfolio viewer | `test_at71_former_owner_denied` sends create, change and retire only |
| AT-71.10 | A restore request by a suspended owner | `test_at71_former_owner_denied` sends create, change and retire only |
| AT-72.5 | The organisation field list read by a Contributor with no access to a restricted project that has a project custom field | `test_at54_project_field_only_in_its_project` reads as the owner, with an organisation-visible project |
| AT-72.9 | A team board column page read by a Contributor with no access to the project of the field | `test_at72_project_field_on_every_read` reads as the owner |
| AT-72.10 | A search request with a filter or sort by a known key of a restricted project, compared with an unknown key | `test_at97_my_tasks_and_search_refuse_fields` sends only `f_aaaaaa` |
| AT-72.11 | A search for the label or option text of a restricted project custom field | `test_at61_search_ignores_custom_values` searches for a value as the owner |
| AT-73.1 | An organisation value edit by an unassigned Contributor who is not a member of the task team | The fixture Contributor is a member of Platform, the team of the test task |
| AT-73.2 | A project custom field value edit by an unassigned Contributor who is not a member of the task team | No test edits a project custom field value as a non-owner Contributor |
| AT-73.4 | A project custom field value edit by a Portfolio viewer | `test_at73_value_edit_authority` sends an organisation field edit only |
| AT-73.6 | A task read with custom field values by a Contributor with no access to the restricted project | `test_same_404` uses a task with no values |
| AT-75.4 | A general update with a title, a valid value and a key of another project | `test_ac25_one_invalid_value_rejects_all` uses an invalid value |
| AT-79.1 | An operational task read with organisation values by a non-member | `test_same_404` uses an operational task with no values |
| AT-79.2 | A value edit on an operational task by a non-member | `test_not_readable` edits the title |
| AT-79.3 | An activity read of an operational task by a non-member | `test_activity_not_readable` has no operational case |
| AT-79.4 | A task read of operational values by a team member | Only the team board card shows such a value |
| AT-79.5 | A value edit on an operational task by a team member | All value tests use project tasks |
| AT-79.6 | A task read of operational values by an administrator | The administrator is not a member of Platform in the fixture |
| AT-79.7 | A value edit on an operational task by an administrator | All value tests use project tasks |
| AT-82.1 | A task read after the move by a Contributor who reads B but not A | In the fixture, every Contributor reads Intranet refresh. A restricted source, for example Private budget, with Research pipeline as B, gives the setup |
| AT-82.2 | A label check in the task read by a Contributor who reads B but not A | The tests check the value text only |
| AT-82.3 | An activity read after the move by a Contributor who reads B but not A | The tests read as a reader of both projects |
| AT-82.4 | A label check in the activity by a Contributor who reads B but not A | The tests read as a reader of both projects |
| AT-82.5 | A task page opened after the move | The Vitest case covers a page that is open during the move |
| AT-82.7 | An audit read with a task filter by a non-administrator | `test_audit_route` denies only with a field filter |
| AT-84.4 | A column move of an R task with no event to W | Only reorders inside a column |
| AT-84.8 | Unchanged counts after a reconnect | No read after the reconnect |
| AT-84.9 | Time of a create event for a granted watcher of R | The timed create is of an organisation project |
| AT-84.10 | Time of an edit event for a granted watcher of R | No time check, frames can merge |
| AT-84.11 | Time of a move event for a granted watcher of R | The move is of an organisation project, no time check |
| AT-84.13 | The refetch of a granted watcher of R shows the change | The screen test uses an organisation project |
| AT-84.14 | The refetch after a comment shows the change | Open item 8 |
| AT-86.5 | The live departure of an operational task on the old team board | Outbox row only |
| AT-95.13 | A team change back to the first team, with the position on the first team board | `test_display_id_stays_after_team_change` changes the team back but checks no rank or order |
| AT-95.27 | A Move to into a column that already holds cards on the team board | `test_move_goes_to_bottom_on_both_boards` compares the moved cards only |
| AT-97.36 | Drag-to-reorder off with a custom field sort | The Increment 2 drop test uses the title sort |
| AT-97.41 | A screen check that My tasks offers no custom field sort | `web/src/MyTasks.tsx` has no sort control, and no test states it |
| AT-97.42 | A screen check that search offers no custom field sort | `web/src/Search.tsx` has no sort control, and no test states it |
| AT-99.15 | Any check that a due date creates no deadline reminder | Main has no reminder feature. The case can only check absence |
| AT-99.16 | Past, today and near due dates, with a notification read after the dates | `test_at99_value_change_notifies_nobody` uses one future date at write time |
| AT-99.17 | A "Priority" change with no notification | The test changes a date field only |
| AT-99.18 | A "Labels" change with no notification | The test changes a date field only |
| AT-99.19 | A check that the fields are not a built-in due date, priority or labels | Main has no built-in task due date, priority or labels (open item 17) |
| AT-100.5 | Equal refetches after the reconnect in the two runs | Frames only |
| AT-104.4 | No frame for a rank maintenance of hidden cards | The repair test has no hidden card and no watcher |
| AT-104.6 | Unchanged refetched order after a hidden insert and a hidden Move to bottom | The test inserts before the first read |
| AT-104.7 | Unchanged refetched order after the rank maintenance | No test |
| AT-104.9 | No rank in any team board answer | Board read and one reorder answer only |
| AT-106.21 | The bulk team change against an owner transfer, transfer first, rejection | Packet 087 tests the grant removal and the downgrade only. Refer to open item 4 |
| AT-106.22 | The same, transfer first, nothing commits | The same |
| AT-106.23 | The same, write first, the change stays | The same |
| AT-106.24 | The same, write first, the next request is denied | The same |
| AT-107.17 | The purge of caches and stored query data on a team board | Screen only |
| AT-122.15 | A screen check that the picker shows no email | The Vitest stubs hold no email. The Playwright step does not check it |
| AT-123.2 | A screen check of the CF-17 sentence in the move confirmation | `web/src/TaskProjectLink.tsx` renders it. The Vitest fixtures send `removed_fields: []` |
| AT-130.11 | A measured sample of team board paints | Open item 7 |
| AT-130.13 | A measured sample of changes that affect two boards | Open item 7 |
| AT-140.2 | A status change after an assignee removal, with no row for the former assignee | Each test assigns the people for the change and removes nobody |
| AT-141.1 | A read of the stored assignees after a bulk replacement of X with Y | `test_replacement_notifies_new_assignee` checks the activity entry and the notification only |
| AT-141.2 | A bulk replacement on a task with a third assignee W before the batch | `test_replacement_and_single_assignee_add` adds the third person during the batch |
| AT-141.4 | A bulk removal of X with a check that W stays | `test_replacement_variants` (`y-assigned`) checks the activity action only |
| AT-141.7 | A bulk team change of a task of a Cancelled project, by an administrator | The bulk tests use Completed projects only |
| AT-141.9 | A bulk team change of a task of a Completed project, by a Contributor | `test_bk02_replacement_denied` (`closed-project`) sends a replacement |
| AT-141.10 | A bulk team change of a task of a Cancelled project, by a Contributor | No test |
| AT-141.23 | A screen check that the confirmation dialog shows the action | `web/src/BulkDialog.tsx` shows the action as the dialog title. No test reads it |
| AT-141.32 | A read of the stored assignees of the other task after a batch with an invalid new assignee | `test_replacement_ineligible_person` checks the answer and the notifications only |
| AT-141.38 | The number of activity entries of each task after a bulk replacement | `test_replacement_notifies_new_assignee` checks the last entry of each task only |
| AT-141.39 | A bulk team change by a Contributor with no team membership and no assignment | The bulk write tests act as the owner, `contributor` or the administrator. The owner and `contributor` are members of Platform |
| AT-141.40 | A bulk team change by a Contributor who is not an assignee, with no concurrent change | `test_at106_bulk_team_change_grant_removal` (`bulk`) removes the grant after the write |
| AT-141.43 | A bulk team change of an operational task by a Contributor who is a member of the new team | `test_bk02_denied_items` covers the refusal of a non-member only |
| AT-141.44 | A bulk replacement on an operational task with a new assignee who is not a member of the team | `test_replacement_ineligible_person` uses a project task that the new assignee cannot read |
| AT-141.45 | A bulk replacement on an operational task with a suspended member of the team as the new assignee | No bulk test has a suspended new assignee |
| AT-141.47 | A bulk team change with a missing task ID, compared with the same change with a task that the actor cannot read | `test_bk02_last_of_hundred_hidden` compares the write with the hidden task against a preview with a missing task ID |
| AT-141.49 | A read of the activity entries of a selected task after a bulk team change that does not change it | `test_team_change_of_unchanged_task` reads the task row and the revision only |
| AT-141.50 | A read of the activity entries of the selected task without X after a bulk replacement | `test_replacement_notifies_new_assignee` reads the row of that task only |
| AT-142.4 | An outstanding-tasks read with a task of a Planned project | No test reads it. Finance review and Private budget are Planned in the access fixture |
| AT-142.9 | A retirement after the administrator moved the listed tasks to Done | The tests insert Done tasks with SQL or move the tasks to another team |
| AT-142.18 | A retirement of Data while only Platform has an open task | `test_other_team_closed_project` keeps an open Data task, so the retirement is refused |
| AT-143.13 | A check that the inactive-owner list offers no change control | The Vitest test checks the rows and that no transfer button exists, but no other change control |
| AT-144.13 | A Back to board return on a team board with a stored anchor card that left the board | The anchor test of `web/src/BoardPosition.test.tsx` uses the project board only |
| AT-145.8 | A create form check that "More fields" shows only the task fields that the creator can write | Open item 14 |

## 12. Manual cases

David runs these cases on the local stack and records the result. Every manual case needs the comment routes on: set `PM_COMMENTS_ENABLED=true` in `~/.config/pm-app/dev.env`.

| Case | What David must do |
|---|---|
| AT-31.10 | Set `PM_COMMENTS_ENABLED=true` in `~/.config/pm-app/dev.env` and start the dev stack. Sign in as the dev-seed Contributor in Microsoft Edge. Use only Tab, Shift+Tab, Enter and Space. Add a comment to a task, then edit it with "Edit the comment of ..." and "Save comment". Record pass or fail, the commit and the browser version |
| AT-31.11 | Sign in as the dev-seed administrator. With the keyboard only, hide and then unhide the comment of AT-31.10. Record pass or fail |
| AT-31.12 | Sign in as the dev-seed Contributor. Select every control with one click, with no drag, and type only the comment text. Add a comment, then edit it. Record pass or fail |
| AT-31.13 | Sign in as the dev-seed administrator. Hide and then unhide a comment, each with one click. Record pass or fail |
| AT-31.17 | Browser A as the administrator, browser B as the Contributor, on one task. Start NVDA in Microsoft Edge in B. In B, edit an own comment and type. In A, add, hide and unhide comments. After each change, note the speech, the focus and the typed text in B. Repeat in B with keyboard only and with pointer only. Record pass or fail and the screen reader version |

## 13. Open items

These items are not answered here. The acceptance run (I3-23) or a later packet handles them. Items 1 to 8 also have a question in section 14.

1. AT-31: the 06 index entry is "2 (final in 7)". 06, section 5.6, and DEC-47.7 place the comment journey in Increment 3. This catalogue follows DEC-47.7 (Q1).
2. Index entries without a later part: AT-57, AT-58, AT-59, AT-60, AT-70, AT-71 and AT-123 show "3" only. AT-97 shows "2 (custom fields in 3)" and AT-99 shows "3 (flags in 5)". Section 10 defers their project, risk/issue, report, CSV and PDF parts by TEST-01 (Q1).
3. The Increment 3 row names status notifications, bulk assignee replacement, handover support and the retirement checklist. DEC-47.17 names the KX-07 usable position. No parent test names them (section 8, Q2). DEC-55.2 (C) answers Q2 with the parents AT-140 to AT-145. Packet 127 derives their cases in section 8.
4. AT-106: 03 names an owner transfer as one of the three revocations of every write. Main has no owner transfer route before Increment 4. Test plan 087 tests the grant removal and the downgrade only. No DEC defers the owner transfer part of the bulk team change, so AT-106.21 to AT-106.24 are gaps (Q3).
5. AT-107: 03 names "An administrator removes the user's grant to R". DEC-45.15 places the grant removal in Increment 4. The team board tests remove a membership that carries the team grant instead (Q4).
6. FIX-01 data: 06, sections 5.10, 5.13 and 5.14, name FIX-01 data. Most cited tests write their own rows on ACC. `api/tests/test_increment3_fixture.py` checks the FIX-01 Increment 3 data itself (Q5).
7. AT-130.11 and AT-130.13: no measurement on main samples a team board paint or a change that affects two boards. `e2e/tests/measure/at130.spec.ts` adds a team board subscription, but its frames do not reach the page. DEC-50.3 names no build packet. No document says whether AT-130.1 runs again with these samples (Q6).
8. AT-84: 03 says that a granted watcher's refetch shows the comment change. A board card has no comment field, so a board refetch shows no visible change (Q7).
9. AT-106.16 and AT-106.20, "the next request is denied": after the grant removal, the next bulk request gets `422` with the item reason `not_found`. After the downgrade it gets `403`. The acceptance run must confirm that both answers are a denial in the sense of 03.
10. "Within about 1 second": the pytest live tests use a 2-second bound (`RT01_SECONDS`). AT-130 is the time measure of RT-01. The live cases check the delivery, not the time.
11. AT-29 and AT-105: the project-link preview gives an administrator a hidden comment without its body. AT-29 says that the retained original is available to administrators. The discussion route meets that (AT-29.6). Spec 065, section b, says that the preview lists comments "without hidden bodies".
12. AT-87: 03 says the watchers "receive a placeholder and a removal". Under DEC-29 the event names only the task, and the placeholder comes from the refetch. AT-87.1 to AT-87.3 follow DEC-29.
13. AT-64: bullets 2 to 4 (the polling fallback, the reconnect refetch and no duplicate) speak of "a new notification". The Increment 2 catalogue tested them with an assignment notification. This catalogue gives them no comment case.
14. DEC-52.11 says that the "More fields" section of the create form shows only the task fields that the creator can write. AT-56 does not name this rule, so it has no case. No test on main names it. AT-145 names the rule (DEC-55.2), so AT-145.8 is its case. The case is a gap.
15. AT-58: "every other type change" is refused. `api/tests/test_field_change_api.py::test_at58_other_changes_rejected` samples 8 type pairs against the allow list of the server. The acceptance run decides whether the sample proves "every". Spec 110 has no screen to start a conversion or an option removal, so Increment 3 does them through the API only.
16. AT-54, bullet 5: main refuses every field of the project record type with `record_type_not_available`. The refusal does not show the CF-02 rule itself. Increment 4 tests it again.
17. AT-99: main has no reminder feature and no built-in task due date, priority or labels. The cases of these bullets check absence only.
18. AT-123: spec 065 lists the refused combined `PATCH` with `custom_values` as part of AT-123. The 06 text has no such bullet. DEC-54.2 covers the combined update for AT-18.4 only. The cases are P (spec 065, DEC-52.16).
19. AT-72: 03 names search. The index defers only reports. AT-72.10 and AT-72.11 are search cases. Main has no separate filter-choice route. The team board takes its choices from the field list.
20. AT-78: the Increment 3 part proves the disclosure revision increment only. The subject, "Export downloads after a disclosure change", is proved in Increment 6. AT-78 also takes the clear of the mark from AC-25 rule 20.
21. AT-80 and AT-81 name a deactivated user. Main has the suspended state only. Spec 094 (P) reads "inactive" as suspended.
22. AT-86: DEC-45, build-plan condition 4, names only the team board departure. This catalogue adds AT-86.10, the AC-27 rule 8 recipient limit on the new team board topic. `test_at86_team_change_departure` uses a project task, and only the outbox test covers an operational task.
23. AT-97: the custom field cases repeat the notice, the address, the return state and the drag rule. The Increment 2 cases AT-97.5 to AT-97.13 prove the shared clear, move and no-saved-sort mechanism with standard fields.
24. AT-97 and CF-15: the person sort uses the display name. Neither CF-15 nor DEC-27 says whether a suspended person counts. The test counts the name.
25. AT-61: the API refuses a text, long text or URL filter with `422`. It ignores a project custom field on a team board with a notice. 06 says "must not offer" for both and states neither answer.
26. Test-plan mappings that do not match the setup of 03: test plan 086 maps AT-73, AT-79 and AT-82 to tests with another actor or record. Test plan 081 maps the AT-84 move case to a test that moves no restricted task to another column. Spec 065, "Acceptance mapping", repeats the AT-84 mapping. These cases are gaps here.
27. `api/tests/test_viewer_team_exposure.py` says that `test_comments_api.py` proves a `404` for a viewer on the comment edit, hide and unhide routes. That file has no such test (AT-38.14, AT-38.15).
28. Test plan 076 cites two Vitest titles that packets 079 and 081 renamed. The catalogue cites the titles on main.
29. AT-139.11, AT-139.13 and AT-139.15 cite `test_at139_sorted_team_drop_goes_to_bottom`. A sorted drag and Move to send the same request with no drop position, so one test proves both.
30. A Playwright case passes only with a recorded `E2E` run on the acceptance commit (DEC-47.11). `make test` does not run Playwright.
31. The evidence column cites tests on main at `db2de8c`. A packet that merges before the acceptance run can close a gap. The run then cites its test.
32. AT-11: 06 says that the "project and relevant team totals" count the task once. It does not say which project total it means. It can be the column total of the project board or the task counts of the project list (AT-03, PR-03). Spec 065, section a, reads it as the column total. AT-11.2 and AT-11.5 give a case for each.
33. AT-140: NT-01 omits the actor from the notification. DEC-42.3 and the Increment 3 row do not state it, so AT-140 gives no case for it (DEC-55.2). `test_nt01_status_notifies_assignees_not_actor` checks it. Question D1 of spec 127 asks David whether a case follows. DEC-56.1 (C) answers D1 with option A. AT-140 states the omission, and a later catalogue round adds the case. Closed by DEC-56.1 and packet 130: AT-140.8 is the case.
34. AT-141: BK-01 and BK-02 hold the limit of 100 selected IDs and the summary before confirmation. They also hold the recheck in one atomic transaction, the non-disclosing errors and one activity event for each changed task. AT-141 does not restate them, and it does not name the roles that can run a bulk action (DEC-55.2). AT-141.6 to AT-141.11 assume the administrator and the Contributor. A DEC answer to D2 can change the set. Tests on main cover them, for example `test_bk01_hundred_ids` and `test_bk02_partial_failure_changes_nothing`. Question D2 of spec 127 asks David whether cases follow. DEC-56.2 (C) answers D2 with option A. AT-141 states these rules and the roles, and a later catalogue round adds the cases. Closed by DEC-56.2 and packet 130: AT-141.12 to AT-141.46 are the cases. The roles are the Contributor and the administrator who can view the task (AC-08), so the set of AT-141.6 to AT-141.11 does not change. AT-141.46 refuses a Portfolio viewer (AC-02). Open items 38 and 40 record the points that DEC-56.2 does not state.
35. AT-143: bullet 1, "Inactive ownership/assignment cases pass", names no case content of its own. Bullets 2 to 4 give the cases. AT-143 also does not say who other than an administrator can read the inactive-owner list. `test_on02_list_for_administrators_only` refuses the other roles. Question D3 of spec 127 asks David about both points. DEC-56.3 (C) answers D3 with option A. Bullets 2 to 4 are the whole of bullet 1, and only an administrator can read the list. Closed by DEC-56.3 and packet 130: AT-143.16 is the case of the administrator-only read. Bullet 1 gives no case.
36. AT-143: the cases use a suspended assignee, no assignee and a non-member of the team of an operational task. A Portfolio viewer assignee or owner counts as inactive only by the P eligibility sentence of ON-02, so it gives no C case. AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 also rest on that sentence, so they are P. `api/tests/test_needs_active_assignee.py` calls it P too. TK-03.P (C) states the eligibility of a new assignee only. Question D4 of spec 127 asks David about it. DEC-56.4 (C) answers D4 with option A. The eligibility sentence of ON-02 is C. A later catalogue round makes the six cases C and adds a Portfolio viewer case. Closed by DEC-56.4 and packet 130: the six cases are C. AT-143.17 is the Portfolio viewer assignee case, and AT-143.18 is the Portfolio viewer owner case. AT-143.19 is the case of an assignee who cannot read the task.
37. AT-144: an anchor card that left the board. DEC-47.17 and DEC-52.15 do not state it, so AT-144 gives no case (DEC-55.2). `web/src/BoardPosition.test.tsx` "KX-07 usable position: an anchor that left the board gives the stored offset" covers it. Question D5 of spec 127 asks David whether a case follows. DEC-56.5 (C) answers D5 with option A. AT-144 states the outcome, and a later catalogue round adds the case. Closed by DEC-56.5 and packet 130: AT-144.12 is the case, on the project board. Open item 39 records the team board.
38. AT-141: DEC-56.2 states that the errors are non-disclosing. It does not state what a non-disclosing answer is. AT-141.35 and AT-141.36 check only that the answer does not name the hidden task. `test_bk02_last_of_hundred_hidden` also checks that a hidden task gets the same answer as a missing task ID. That rule is the P sentence of 01, section 6.3: "Use consistent, non-disclosing responses for missing/inaccessible records." Question E1 of spec 130 asks David whether a case follows. DEC-58.1 (C) answers E1 with option A. In a bulk change, a task that the user cannot read gets the same answer as a task ID that does not exist. A later catalogue round adds the case. Closed by DEC-58.1 and packet 133: AT-141.47 is the bulk team change case, and AT-141.48 is the bulk assignee replacement case. A preview case waits for the answer to item 1 of the approver items of packet 132.
39. AT-144: DEC-56.5 does not name a board. The test on main uses the project board only, so AT-144.12 is a project board case. Question E2 of spec 130 asks David whether a team board case follows. DEC-58.2 (C) answers E2 with option A. DEC-56.5 applies to the project board and to the team board. A later catalogue round adds the team board case. Closed by DEC-58.2 and packet 133: AT-144.13 is the team board case. It is a gap.
40. AT-141: BK-02 commits "one activity event per changed task". It does not state that a selected task that does not change gets no activity event. `test_team_change_of_unchanged_task` reads the task row only. Question E3 of spec 130 asks David whether a case follows. DEC-58.3 (C) answers E3 with option A. A selected task that does not change gets no activity event. A later catalogue round adds the case. Closed by DEC-58.3 and packet 133: AT-141.49 is the bulk team change case, and AT-141.50 is the bulk assignee replacement case. Both are gaps.

## 14. Questions for David

Each question names a real inconsistency or an open rule in 06, 03 or 07. This catalogue does not answer them. A later DEC packet records the answers.

- **Q1. Index entries that do not name a later or an earlier part.**
  - Facts: TEST-01 says "Each atomic child case is mapped to the first increment that delivers both its feature and its fixture data." The 06 index is the C source of the planned increment (06, section 5.2).
  - Facts: AT-31 shows "2 (final in 7)". DEC-47.7 places its comment journey in Increment 3.
  - Facts: AT-57, AT-58, AT-59, AT-60, AT-70, AT-71 and AT-123 show "3" only, but they have project, risk/issue, report, CSV or PDF parts. AT-97 and AT-99 do not name their report parts (section 10).
  - Options: A. a DEC revises these index entries, as DEC-50.3 and DEC-50.4 did. B. a DEC accepts the TEST-01 derivation of section 10.
  - Recommendation: A, because the index is the C source.
- **Q2. Increment 3 items without a parent test.**
  - Facts: the Increment 3 row says "Inactive ownership/assignment and bulk cases pass" and names status notifications. DEC-47.17 names the KX-07 usable position. No AT-nn names them (section 8).
  - Facts: feature acceptance counts child cases only (06, section 2.1). These items therefore do not count toward Increment 3 acceptance.
  - Options: A. a DEC adds parent tests for these items, and a later catalogue round derives their cases. B. a DEC accepts the packet tests of section 8 as their evidence, outside the catalogue.
  - Recommendation: A, because only child cases count toward acceptance.
  - Answer (2026-12-25): A, DEC-55.2. Packet 127 derives the cases of AT-140 to AT-145 in section 8.
- **Q3. AT-106 owner transfer in the bulk team change.**
  - Facts: 03 names the owner transfer as one of the three revocations of every AT-106 write. The index places the bulk team change in Increment 3. Owner transfer comes in Increment 4 (DEC-52.9, AT-19).
  - Facts: the Increment 2 project-link tests run the owner transfer with SQL. The bulk tests of packet 087 do not run it.
  - Options: A. a test-only packet adds the owner transfer scenario with SQL, as the Increment 2 tests did. B. a DEC defers the owner transfer part with the four DEC-37.2 fields to Increment 4.
  - Recommendation: A, because the protected-write rule (AC-28) is the same, and the SQL setup exists.
- **Q4. AT-107 trigger in Increment 3.**
  - Facts: 03 names a grant removal. DEC-45.15 places the grant removal in Increment 4 and the team board part in Increment 3. Main has no grant route.
  - Facts: the tests remove a team membership that carries the grant to the project.
  - Options: A. a DEC states that the membership removal is the Increment 3 trigger, and the grant removal stays in Increment 4. B. the team board part waits for the grant route in Increment 4.
  - Recommendation: A, because the client purge does not depend on the kind of revocation.
- **Q5. Fixture data of the Increment 3 cases.**
  - Facts: 06, sections 5.10, 5.13 and 5.14, say to use FIX-01 data. DEC-50.2 accepted the access and demo fixtures for the Increment 2 cases and says "FIX-01 comes before Increment 3".
  - Facts: packet 112 added the FIX-01 Increment 3 data. Most cited tests write their own rows on the access fixture.
  - Options: A. a DEC accepts the access fixture with the rows of each test for the Increment 3 cases. The FIX-01 data has its own tests. B. the acceptance run repeats the cases on the FIX-01 Increment 3 data.
  - Recommendation: A, because each test states its rows, and B needs new tests for every case.
- **Q6. AT-130 team board and two-board samples.**
  - Facts: DEC-50.3 places these samples in Increment 3 but names no packet. No measurement on main samples them (open item 7).
  - Options: A. a measurement packet makes the AT-130 tool paint team board changes and two-board changes, and the acceptance run measures AT-130.1 again with them. B. a DEC defers the samples with the four DEC-37.2 fields.
  - Recommendation: A, because RT-01 is C for team boards.
- **Q7. AT-84 comment case on a board.**
  - Facts: 03 says that the refetch of a granted watcher shows the comment change. A board card shows no comment, so the board shows no change.
  - Options: A. a DEC states that the column invalidation and the refetch are the board outcome, and the task page shows the comment. B. the card shows a comment count, which is a new feature.
  - Recommendation: A, because KX-02 lists the card content and names no comment count.
