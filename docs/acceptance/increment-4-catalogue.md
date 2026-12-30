# Increment 4 atomic acceptance catalogue (TEST-01)

| | |
|---|---|
| **Document** | `docs/acceptance/increment-4-catalogue.md` |
| **Packet** | 149 (`docs/specs/149-i4-atomic-catalogue.md`), build plan row I4-18 of spec 147 |
| **Date** | 2026-12-30 |
| **Commit on main** | `17d294d` (merge of PR #224, packet 150). DEC-62 merged with PR #214 at `a903751` |
| **Decision** | DEC-62.18 (C): the approved Increment 4 plan of spec 147, with its row I4-18 |
| **Status** | Catalogue only. Every case is Not run. The Increment 4 acceptance run (I4-19) runs the catalogue and records the results |

## 1. Purpose

This catalogue holds the atomic child cases of Increment 4. TEST-01 (C) asks for them. Spec 147, build plan row I4-18, approved by DEC-62.18, asks a docs packet to derive them from 06-delivery-and-acceptance and 03-access-control.

- Feature acceptance (06, section 2.1, C): "An increment is accepted when every atomic child case mapped to it passes (TEST-01)."
- A parent test passes only when every child case passes, including the cases of other increments (TEST-01).
- The Increment 4 acceptance run (I4-19) runs this catalogue and records the result of each case.
- This catalogue changes no requirement, marker, decision or test text. If it disagrees with 06, 03 or 07, those documents decide.
- The Increment 2 and Increment 3 catalogues keep their cases. They do not change.

## 2. Rules of the catalogue

### 2.1 Which parents are in Increment 4

- 06 and 03 parents: each row of the 06 index (section 5.2) whose planned increment column names 4. There are 41 such rows, 21 of 06 and 20 of 03.
- Parents that a DEC moves into Increment 4:
  - AT-137: DEC-54.1 defers AT-137.12 to the Increment 4 packet that adds risk/issue records.
  - AT-141: DEC-52.5 places bulk archive of Done tasks in Increment 4. Increment 3 catalogue, section 10, defers it.
  - AT-143: DEC-52.9 keeps owner transfer in Increment 4. Increment 3 catalogue, section 10, defers it.
- AT-95.14 and AT-130.12 move to Increment 4 by DEC-50.4 and DEC-50.3. They keep their Increment 2 catalogue IDs.
- Regression parents: the acceptance mapping of spec 147 names regression rows for AT-01, AT-15, AT-28, AT-37 and AT-45 sentence 3. DEC-61.2 makes note 12 of 03, section 2.6, C, so AT-92 gets a regression row too. Section 10 holds them, and question Q1 asks how they count.
- Total: 50 parents. 41 come from the index, 3 from DECs and 6 are regression parents. Section 11 lists them.

### 2.2 How a parent splits

- Each bullet or sentence of the Increment 4 part gives one or more child cases.
- Each child case has one expected outcome. A case names more than one actor only when each actor gets the same outcome. In the same way, a case names more than one lifecycle state only when each state gets the same outcome. The case passes only when it passes for each named actor and state.
- A part that the index, a DEC or the TEST-01 rule places in a later increment gives no case. Section 12 lists each such part with its source.
- A part with a screen outcome gets a screen case (WEB) as well as an API case.
- 06, 03 and 07 decide each expected outcome. A design detail of spec 147 that no C rule decides gives a P case with the source "spec 147, DEC-62.18".
- AT-120 gives one case for each allowed pair of LIF-03. Each denied pair gives three cases: the API refusal, the unchanged data and the missing control.

### 2.3 Fields of a child case

| Field | Content |
|---|---|
| ID | `AT-nn.k`. `AT-nn` is the parent. Refer to section 2.5 for `k` |
| Basis | C or P, with the source that decides the case |
| Setup | A setup code from section 3, with the state before the action |
| Action | The one action that the case does |
| Expected outcome | One outcome that a tester can check |
| Source | The requirement IDs and decisions of the case |
| Planned evidence | An existing test on main at `17d294d`, an Increment 4 build packet label of spec 147 or "Manual" |
| State | Not run. This catalogue records no other state |

### 2.4 Planned evidence

- A test on main at `17d294d`: `file::test` for pytest, or the file and the test title in quotes for Vitest. Only a case whose outcome a test on main already proves cites a test. The cell names the build packet that reruns it.
- A build packet label, I4-01 to I4-17: the packet of the spec 147 build plan that adds the test. The labels are placeholders (DEC-62.18). Hermes gives each build packet its number when it starts. Packet 150 (I4-01) is on main at `17d294d`. Its cases still cite the label I4-01, and the acceptance run maps each one to a packet 150 test or records a gap. No other build packet is merged.
- "Manual": a recorded manual session by David. The cell says what David must do. Section 13 lists every manual case.
- The acceptance run (I4-19) replaces each label with the test that the build packet added, or records a gap.
- An existing test proves a case only on the commit that the acceptance run uses. The run reruns every cited test.

### 2.5 Case IDs

- A parent with no earlier catalogue case: `k` counts from 1, with no hole.
- A parent with Increment 2 or Increment 3 catalogue cases: the new cases continue after the highest earlier ID. For example, AT-62 ends at AT-62.37 in Increment 3, so its first Increment 4 case is AT-62.38.
- AT-95.14, AT-130.12 and AT-137.12 keep their Increment 2 catalogue IDs (DEC-50.3, DEC-50.4, DEC-54.1). Their setup, action and expected outcome do not change. Only the source and the evidence change.
- The IDs of this catalogue are final when packet 149 merges. After that, a new case takes the next free `k`, so the merged IDs stay the same.

### 2.6 Items of the Increment 4 row

The Increment 4 row of 06, section 2.3, names these items. Each one maps to parents of this catalogue:

| Row item | Parents |
|---|---|
| Project overview, dates/status/counts | AT-02, AT-03, AT-38, AT-51 |
| Risks/issues and written updates | AT-02, AT-12, AT-38, AT-98, AT-137 |
| Correction/withdrawal policy | AT-12 (PUB-01, PUB-02, PUB-03). Refer to open item 3 |
| Owner/grant management | AT-14, AT-19, AT-24, AT-39, AT-143 |
| Approved archive/closed-project rules | AT-25, AT-26, AT-27, AT-95, AT-120, AT-121, AT-141 |
| Custom fields on projects and risks/issues, "required when created", "Contributors only" | AT-54–AT-60, AT-70, AT-71, AT-74, AT-76, AT-77, AT-85, AT-107 |
| Owner/responsible-person boundaries | AT-02, AT-74 |
| Visible/withdrawn content | AT-12, AT-38, AT-87, AT-137 |
| Correction does not inadvertently refresh progress age | AT-12 (PUB-02), AT-45 (sentence 3) |
| Manual RAG rating with reason and history | AT-91, AT-93, AT-103, AT-106 |
| The action-by-state matrix and the D-06 truth table | AT-120, AT-121 |
| The risk/issue part of AT-98 | AT-98 |
| Bulk archive of Done tasks | AT-141, AT-78, AT-120 |

## 3. Setups

| Code | Setup |
|---|---|
| ACC | The access fixture (`api/src/pm/operator/access_fixture.py`) in the pytest `world` of `api/tests/`, with PostgreSQL 17 in testcontainers, and the rows that the test writes. Synthetic users, for example `owner`, `contributor`, `viewer`, `stranger` and `admin` |
| I4-17 fixture (planned) | The FIX-01 Increment 4 data that build packet I4-17 adds. No such fixture exists on main. FIX-01 (06, section 4) asks for every D-06 combination of archive flags in each lifecycle status. It also asks for RAG ratings with history, risks/issues, updates, and project and risk/issue fields |
| LIVE | ACC, with WebSocket connections to the live endpoint for the named users |
| WORKER | ACC, with the Procrastinate job worker that runs the CF-10 job (`api/tests/field_change_worker.py`, `api/tests/worker_support.py`) |
| WEB | Vitest in `web/src/`, with a stubbed API |
| MANUAL | A manual browser session by David on the local stack |
| FIX-02 | The FIX-02 scale profile with the Increment 4 data of I4-17 (planned) |

- The FIX-01 Increment 3 data of packet 112 (`seed_increment3_fixture()` in `api/src/pm/operator/increment3_fixture.py`) holds no Increment 4 record. I4-17 adds the Increment 4 data.
- DEC-55.5 accepts the access fixture with the rows of each test for the Increment 3 cases only. Question Q2 asks David to extend it to Increment 4.

## 4. Project overview parents (06, section 5.3)

### AT-02 Owner manages project records

Parent: C. Index: 4. Increment 4 part: all. AT-02 names dates, priority, status, updates and risks/issues. The PR-02 name, description and date order cases AT-02.55 to AT-02.60 are here too, because no parent names them. Refer to question Q3.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-02.1 | C (AT-02, AC-10) | ACC, the owner of an Active project | Changes the start date and the target date with the current revision | The project holds the new dates | PR-02, AC-10 | I4-01 | Not run |
| AT-02.2 | C (AT-02, AC-10) | ACC, the owner of an Active project | Changes the priority with the current revision | The project holds the new priority | PR-02, AC-10 | I4-01 | Not run |
| AT-02.3 | C (AT-02, AC-10) | ACC, the owner of an Active project | Changes the lifecycle status to On Hold with the current revision | The project holds the status On Hold | PR-02, PR-03, AC-10 | I4-01 | Not run |
| AT-02.4 | C (AT-02, AC-10) | ACC, the owner of an Active project | Publishes a progress update | The update list holds the update with the owner as its author | 01 section 2.2, AC-10 | I4-05 | Not run |
| AT-02.5 | C (AT-02, AC-11) | ACC, the owner of an Active project | Creates a risk/issue with a kind and a title | The risk/issue exists with the status Open | 01 section 2.1, RI-01, AC-11, DEC-10 | I4-07 | Not run |
| AT-02.6 | C (AT-02, AC-10) | ACC, a Contributor with access to the project who is not its owner | Sends a project edit of the dates, the priority and the status directly | The request is denied | AC-10 | I4-01 | Not run |
| AT-02.7 | C (AT-02, AC-10) | ACC, a Contributor with access to the project who is not its owner | Sends a project edit of the dates, the priority and the status directly | The project does not change | AC-10 | I4-01 | Not run |
| AT-02.8 | C (AT-02, AC-10) | ACC, a Contributor with access to the project who is not its owner | Publishes a progress update directly | The request is denied | AC-10 | I4-05 | Not run |
| AT-02.9 | C (AT-02, AC-10) | ACC, a Contributor with access to the project who is not its owner | Publishes a progress update directly | No update is stored | AC-10 | I4-05 | Not run |
| AT-02.10 | C (AT-02, AC-11) | ACC, a Contributor with access to the project who is not its owner | Creates a risk/issue directly | The request is denied | AC-11 | I4-07 | Not run |
| AT-02.11 | C (AT-02, AC-11) | ACC, a Contributor with access to the project who is not its owner | Creates a risk/issue directly | No risk/issue is stored | AC-11 | I4-07 | Not run |
| AT-02.12 | C (AT-02, AC-11, DEC-12) | ACC, a risk/issue whose responsible person is a Contributor who is not the owner | The responsible person changes the status of the risk/issue directly | The request is denied | AC-11, DEC-10, DEC-12 (OPT-01 not adopted) | I4-07 | Not run |
| AT-02.13 | C (AT-02, AC-11, DEC-12) | ACC, the same | The responsible person changes the status of the risk/issue directly | The status does not change | AC-11, DEC-10 | I4-07 | Not run |
| AT-02.14 | C (DEC-10, DEC-62.10) | ACC, the owner and a Portfolio viewer who can read the project | The owner names the viewer as the responsible person of a risk/issue | The risk/issue names the viewer as its responsible person | DEC-10, DEC-62.10 | I4-07 | Not run |
| AT-02.15 | C (DEC-10) | ACC, the owner and a suspended user | The owner names the suspended user as the responsible person | The request is refused | DEC-10 | I4-07 | Not run |
| AT-02.16 | C (DEC-10) | ACC, the owner and a suspended user | The owner names the suspended user as the responsible person | The risk/issue does not change | DEC-10 | I4-07 | Not run |
| AT-02.17 | C (DEC-10) | ACC, the owner of a restricted project and a Contributor who cannot read it | The owner names that Contributor as the responsible person | The request is refused | DEC-10, AC-04 | I4-07 | Not run |
| AT-02.18 | C (DEC-10) | ACC, the owner of a restricted project and a Contributor who cannot read it | The owner names that Contributor as the responsible person | The risk/issue does not change | DEC-10, AC-04 | I4-07 | Not run |
| AT-02.19 | C (AT-02, AC-10) | WEB, the owner on the project page | Changes the dates, the priority and the status in the edit form and saves | The page shows the saved values | PR-02, AC-10, DEC-62.1 | I4-02 | Not run |
| AT-02.20 | C (AT-02, AC-10) | WEB, a non-owner Contributor on the project page | Reads the standard fields section | The section offers no edit control | AC-10 | I4-02 | Not run |
| AT-02.21 | C (AT-02, AC-10) | WEB, the owner on the project page | Publishes a progress update | The update shows as the latest written update | 01 section 2.2, PUB-02 | I4-06 | Not run |
| AT-02.22 | C (AT-02, AC-10) | WEB, a non-owner Contributor on the project page | Reads the updates section | The section offers no publish control | AC-10 | I4-06 | Not run |
| AT-02.23 | C (AT-02, AC-11) | WEB, the owner on the project page | Creates a risk/issue in the register | The register shows the new risk/issue | 01 section 2.1, AC-11 | I4-08 | Not run |
| AT-02.24 | C (AT-02, AC-11) | WEB, a non-owner Contributor on the project page | Reads the register | The register offers no create control | AC-11 | I4-08 | Not run |
| AT-02.25 | C (AT-02, AC-11) | WEB, a non-owner Contributor on the project page | Reads the register | The register offers no edit control | AC-11 | I4-08 | Not run |
| AT-02.26 | C (AT-02, AC-10, AC-20) | ACC, a Contributor with access to the project who is not its owner, and a published update | Corrects the update with a reason directly | The request is denied | AC-10, AC-20, PUB-01 | I4-05 | Not run |
| AT-02.27 | C (AT-02, AC-10, AC-20) | ACC, a Contributor with access to the project who is not its owner, and a published update | Corrects the update with a reason directly | The body does not change | AC-10, AC-20, PUB-01 | I4-05 | Not run |
| AT-02.28 | C (AT-02, AC-10, AC-20) | ACC, a Contributor with access to the project who is not its owner, and a published update | Withdraws the update with a reason directly | The request is denied | AC-10, AC-20, PUB-01 | I4-05 | Not run |
| AT-02.29 | C (AT-02, AC-10, AC-20) | ACC, a Contributor with access to the project who is not its owner, and a published update | Withdraws the update with a reason directly | The update stays published | AC-10, AC-20, PUB-01 | I4-05 | Not run |
| AT-02.30 | C (AT-02, AC-11, DEC-62.2) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Changes the title of the risk/issue with a reason directly | The request is denied | AC-11, PUB-01, DEC-62.2 | I4-07 | Not run |
| AT-02.31 | C (AT-02, AC-11, DEC-62.2) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Changes the title of the risk/issue with a reason directly | The title does not change | AC-11, PUB-01, DEC-62.2 | I4-07 | Not run |
| AT-02.32 | C (AT-02, AC-11) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Changes the kind of the risk/issue directly | The request is denied | AC-11, DEC-62.2 | I4-07 | Not run |
| AT-02.33 | C (AT-02, AC-11) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Changes the kind of the risk/issue directly | The kind does not change | AC-11, DEC-62.2 | I4-07 | Not run |
| AT-02.34 | C (AT-02, AC-11) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Changes the status of the risk/issue directly | The request is denied | AC-11 | I4-07 | Not run |
| AT-02.35 | C (AT-02, AC-11) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Changes the status of the risk/issue directly | The status does not change | AC-11 | I4-07 | Not run |
| AT-02.36 | C (AT-02, AC-11, AC-20) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Withdraws the risk/issue with a reason directly | The request is denied | AC-11, AC-20, PUB-01 | I4-07 | Not run |
| AT-02.37 | C (AT-02, AC-11, AC-20) | ACC, a Contributor with access to the project who is not its owner, and a risk/issue | Withdraws the risk/issue with a reason directly | The risk/issue stays in the register | AC-11, AC-20, PUB-01 | I4-07 | Not run |
| AT-02.38 | C (AC-20) | ACC, a Contributor with access to the project who is not its owner, and a withdrawn update | Restores the update directly | The request is denied | AC-20, PUB-01 | I4-05 | Not run |
| AT-02.39 | C (AC-20) | ACC, a Contributor with access to the project who is not its owner, and a withdrawn update | Restores the update directly | The update stays withdrawn | AC-20, PUB-01 | I4-05 | Not run |
| AT-02.40 | C (AC-20) | ACC, a Contributor with access to the project who is not its owner, and a withdrawn risk/issue | Restores the risk/issue directly | The request is denied | AC-20, PUB-01 | I4-07 | Not run |
| AT-02.41 | C (AC-20) | ACC, a Contributor with access to the project who is not its owner, and a withdrawn risk/issue | Restores the risk/issue directly | The risk/issue stays withdrawn | AC-20, PUB-01 | I4-07 | Not run |
| AT-02.42 | C (AC-20) | ACC, a Contributor with access to the project who is not its owner, and an update that the owner corrected | Reads the revisions of the update directly | The request is denied | AC-20, PUB-01 | I4-05 | Not run |
| AT-02.43 | C (AT-02, AC-11, DEC-12) | ACC, the responsible person of a risk/issue, a Contributor who is not the owner | Changes the title of the risk/issue with a reason directly | The request is denied | AC-11, DEC-12, DEC-62.2 | I4-07 | Not run |
| AT-02.44 | C (AT-02, AC-11, DEC-12) | ACC, the responsible person of a risk/issue, a Contributor who is not the owner | Changes the title of the risk/issue with a reason directly | The title does not change | AC-11, DEC-12, DEC-62.2 | I4-07 | Not run |
| AT-02.45 | C (AT-02, AC-11, DEC-12) | ACC, the responsible person of a risk/issue, a Contributor who is not the owner | Withdraws the risk/issue with a reason directly | The request is denied | AC-11, DEC-12, PUB-01 | I4-07 | Not run |
| AT-02.46 | C (AT-02, AC-11, DEC-12) | ACC, the responsible person of a risk/issue, a Contributor who is not the owner | Withdraws the risk/issue with a reason directly | The risk/issue stays in the register | AC-11, DEC-12, PUB-01 | I4-07 | Not run |
| AT-02.47 | C (PUB-01, AC-20) | ACC, an administrator without a grant to a restricted project with a published update | Corrects the update with a reason | The update holds the new body | PUB-01, AC-20, AC-10 | I4-05 | Not run |
| AT-02.48 | C (PUB-01, AC-20) | ACC, an administrator without a grant to a restricted project with a published update | Withdraws the update with a reason | The update list of an ordinary reader does not hold the update | PUB-01, AC-20 | I4-05 | Not run |
| AT-02.49 | C (PUB-01, DEC-62.2) | ACC, an administrator without a grant to a restricted project with a risk/issue | Changes the title of the risk/issue with a reason | The risk/issue holds the new title | PUB-01, AC-20, AC-11, DEC-62.2 | I4-07 | Not run |
| AT-02.50 | C (PUB-01, AC-20) | ACC, an administrator without a grant to a restricted project with a risk/issue | Withdraws the risk/issue with a reason | The register of an ordinary reader does not hold the risk/issue | PUB-01, AC-20 | I4-07 | Not run |
| AT-02.51 | C (AC-10) | ACC, an administrator without a grant to a restricted project | Changes the start date and the target date with the current revision | The project holds the new dates | AC-10, PR-02 | I4-01 | Not run |
| AT-02.52 | C (AC-10) | ACC, an administrator without a grant to a restricted project | Publishes a progress update | The update list holds the update with the administrator as its author | AC-10 | I4-05 | Not run |
| AT-02.53 | C (AC-11) | ACC, an administrator without a grant to a restricted project | Creates a risk/issue with a kind and a title | The risk/issue exists with the status Open | AC-11, DEC-10 | I4-07 | Not run |
| AT-02.54 | C (AC-11) | ACC, an administrator without a grant to a restricted project with a risk/issue | Changes the status of the risk/issue | The risk/issue holds the new status | AC-11 | I4-07 | Not run |
| AT-02.55 | C (PR-02, DEC-04) | ACC, the owner of an Active project | Changes the name with the current revision | The project holds the new name | PR-02, DEC-04, AC-10 | I4-01 | Not run |
| AT-02.56 | C (PR-02, DEC-10) | ACC, the owner of an Active project | Changes the description with the current revision | The project holds the new description | PR-02, DEC-10, AC-10 | I4-01 | Not run |
| AT-02.57 | C (PR-02, DEC-04) | ACC, the owner of an Active project | Changes the name to a blank name | The request is refused | PR-02, DEC-04 | I4-01 | Not run |
| AT-02.58 | C (PR-02, DEC-04) | ACC, the owner of an Active project | Changes the name to a blank name | The project does not change | PR-02, DEC-04 | I4-01 | Not run |
| AT-02.59 | C (PR-02, DEC-04, DEC-10) | ACC, the owner of a project with a start date | Sets a target date before the start date | The request is refused | PR-02, DEC-04, DEC-10 | I4-01 | Not run |
| AT-02.60 | C (PR-02, DEC-04, DEC-10) | ACC, the owner of a project with a start date | Sets a target date before the start date | The project does not change | PR-02, DEC-04, DEC-10 | I4-01 | Not run |

### AT-03 Project list status and column counts

Parent: C. Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-03.1 | C (AT-03, PR-03) | ACC, a project with tasks in every column | Reads the project list | The row of the project shows its manual status | PR-03 | I4-01 | Not run |
| AT-03.2 | C (AT-03, PR-03) | ACC, the same | Reads the project list | The row shows the counts of To Do, In Progress, Blocked and Done | PR-03, D-03.C | I4-01 | Not run |
| AT-03.3 | C (AT-03, PR-03) | ACC, the same | Reads the project list | Each count equals the number of tasks in its column | PR-03, D-03.C | I4-01 | Not run |
| AT-03.4 | C (AT-03, PR-03) | ACC, the owner of the same project | Changes the status to On Hold, then reads the project list | The row shows On Hold | PR-03, PR-02, AC-10 | I4-01 | Not run |
| AT-03.5 | C (AT-03, PR-03, LIF-01) | ACC, the same project with the status Active | A Contributor moves every task to Done, then reads the project list | The row still shows the status Active | PR-03, LIF-01 | I4-01 | Not run |
| AT-03.6 | C (AT-03, PR-03) | WEB, a project list answer with a status and four counts | Opens the project list | The row shows the status | PR-03 | `web/src/ProjectList.test.tsx` "shows display ID, name, status and the four task counts. Opening is a user action" (I4-02 reruns it) | Not run |
| AT-03.7 | C (AT-03, PR-03) | WEB, a project list answer with a status and four counts | Opens the project list | The row shows the four counts | PR-03 | `web/src/ProjectList.test.tsx` "shows display ID, name, status and the four task counts. Opening is a user action" (I4-02 reruns it) | Not run |
| AT-03.8 | C (AT-03, PR-03, DEC-62.7) | WEB, a project page answer of an unarchived project with tasks in every column | Opens the project page | The page shows the status of the project list row | PR-03, D-06, DEC-62.1, DEC-62.7 | I4-02 | Not run |
| AT-03.9 | C (AT-03, PR-03, DEC-62.7) | WEB, a project page answer of an unarchived project with tasks in every column | Opens the project page | The page shows the four counts of the project list row | PR-03, D-06, DEC-62.1, DEC-62.7 | I4-02 | Not run |
| AT-03.10 | C (AT-03, PR-03) | WEB, the owner on the project page | Changes the status to Completed and saves | The page shows the status Completed | PR-03, PR-02 | I4-02 | Not run |

### AT-12 Risks/issues separate from tasks

Parent: C. Index: 4. Increment 4 part: all. The source of AT-12 names PUB-01 (DEC-02), so the PUB-01, PUB-02 and PUB-03 cases are here. Refer to open item 3.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-12.1 | C (AT-12, DEC-10) | ACC, a project with a risk/issue and tasks in every column | The owner changes the status of the risk/issue to In Progress | No task changes its column | DEC-10, 01 section 2.1 | I4-07 | Not run |
| AT-12.2 | C (AT-12, DEC-10) | ACC, the same | The owner changes the status of the risk/issue to Closed | The task counts of the project do not change | DEC-10, PR-03 | I4-07 | Not run |
| AT-12.3 | C (AT-12, DEC-10) | ACC, the same | Reads the project board | The board holds no risk/issue card | DEC-10, KB-01 | I4-07 | Not run |
| AT-12.4 | C (AT-12, D-05, CON-01) | ACC, a risk/issue that another editor changed after revision n | The owner sends a status change with revision n | The request gets the conflict answer | D-05, CON-01 | I4-07 | Not run |
| AT-12.5 | C (AT-12, D-05, CON-01) | ACC, the same | The owner sends a status change with revision n | The status does not change | D-05, CON-01 | I4-07 | Not run |
| AT-12.6 | C (AT-12, 01 section 2.2) | ACC, a project with two published updates | The owner publishes a third update | The first two updates keep their bodies and publication times | 01 section 2.2, PUB-02 | I4-05 | Not run |
| AT-12.7 | C (AT-12, 01 section 2.2) | ACC, the same | Reads the update list | The list holds three updates, the newest first | 01 section 2.2, PUB-02 | I4-05 | Not run |
| AT-12.8 | P (01 section 2.2) | ACC, a project with a status, a priority and dates | The owner publishes an update | The status, the priority and the dates do not change | 01 section 2.2 | I4-05 | Not run |
| AT-12.9 | C (PUB-01) | ACC, a project with a published progress update | The owner corrects the update with a reason | The update holds the new body | PUB-01 | I4-05 | Not run |
| AT-12.10 | C (PUB-01) | ACC, a project with a published progress update | The owner corrects the update without a reason | The request is refused | PUB-01 | I4-05 | Not run |
| AT-12.11 | C (PUB-01) | ACC, a project with a published progress update | The owner corrects the update without a reason | The body does not change | PUB-01 | I4-05 | Not run |
| AT-12.12 | C (PUB-02) | ACC, a project with a published progress update | The owner corrects the update with a reason | The update keeps its publication time | PUB-02, M-05 | I4-05 | Not run |
| AT-12.13 | C (PUB-01) | ACC, a corrected update | A Portfolio viewer reads the update list | The update shows the current body with the edited marker | PUB-01, AC-02 | I4-05 | Not run |
| AT-12.14 | C (PUB-01) | WEB, a reader on the project page with a corrected update | Reads the updates section | The update shows the "Edited" marker | PUB-01 | I4-06 | Not run |
| AT-12.15 | C (PUB-01) | ACC, a project with a published progress update | The owner withdraws the update with a reason | The update list of an ordinary reader does not hold the update | PUB-01, PUB-03 | I4-05 | Not run |
| AT-12.16 | C (PUB-01) | ACC, a project with a published progress update | The owner withdraws the update without a reason | The request is refused | PUB-01 | I4-05 | Not run |
| AT-12.17 | C (PUB-01) | ACC, a project with a published progress update | The owner withdraws the update without a reason | The update stays published | PUB-01 | I4-05 | Not run |
| AT-12.18 | C (PUB-01) | ACC, a withdrawn update | An ordinary reader reads the update directly | The answer holds no withdrawn content | PUB-01, POL-01 | I4-05 | Not run |
| AT-12.19 | C (PUB-02) | ACC, a project with two updates. The owner withdraws the newer one | Reads the latest update of the project | The latest update is the older update | PUB-02 | I4-05 | Not run |
| AT-12.20 | C (PUB-02) | WEB, a project whose only update is withdrawn | Opens the project page | The page shows "No written update" | PUB-02 | I4-06 | Not run |
| AT-12.21 | C (PUB-01) | ACC, a withdrawn update | An administrator restores the update with a reason | The update list of an ordinary reader holds the update again | PUB-01, AC-20 | I4-05 | Not run |
| AT-12.22 | C (PUB-01) | ACC, the same | An administrator restores the update with a reason | The update keeps its original publication time | PUB-01, PUB-02 | I4-05 | Not run |
| AT-12.23 | C (AC-20) | ACC, a withdrawn update | The owner restores the update directly | The request is denied | AC-20, PUB-01 | I4-05 | Not run |
| AT-12.24 | C (PUB-01, AC-20) | ACC, an update that the owner corrected once | An administrator reads its revisions | The revisions hold the original body and the corrected body, each with its actor, time and reason | PUB-01, AC-20 | I4-05 | Not run |
| AT-12.25 | C (AC-20) | ACC, the same | The owner reads the revisions directly | The request is denied | AC-20 | I4-05 | Not run |
| AT-12.26 | C (AC-20) | WEB, an administrator on the project page with a withdrawn update | Opens the administrator list of updates | The list shows the withdrawn update | AC-20, PUB-01 | I4-06 | Not run |
| AT-12.27 | C (AC-25 rule 20) | ACC, a project with a published progress update | The owner corrects the update | The disclosure revision increments | AC-25 rule 20, PUB-03 | I4-05 | Not run |
| AT-12.28 | C (AC-25 rule 20) | ACC, a project with a published progress update | The owner withdraws the update with a reason | The disclosure revision increments | AC-25 rule 20, PUB-01 | I4-05 | Not run |
| AT-12.29 | C (AC-25 rule 20) | ACC, a withdrawn update | An administrator restores the update with a reason | The disclosure revision increments | AC-25 rule 20, PUB-01, AC-20 | I4-05 | Not run |
| AT-12.30 | C (AC-25 rule 20, DEC-62.2) | ACC, a risk/issue | The owner changes its title with a reason | The disclosure revision increments | AC-25 rule 20, PUB-01, DEC-62.2 | I4-07 | Not run |
| AT-12.31 | C (AC-25 rule 20) | ACC, a project with an Open risk/issue | The owner withdraws the risk/issue with a reason | The disclosure revision increments | AC-25 rule 20, PUB-01 | I4-07 | Not run |
| AT-12.32 | C (AC-25 rule 20) | ACC, a withdrawn risk/issue | An administrator restores it with a reason | The disclosure revision increments | AC-25 rule 20, PUB-01, AC-20 | I4-07 | Not run |
| AT-12.33 | P (spec 147, DEC-62.18) | ACC, a project | The owner publishes a new update | The disclosure revision does not change | AC-25 rule 20 | I4-05 | Not run |
| AT-12.34 | C (DEC-62.2, PUB-01) | ACC, a risk/issue | The owner changes its title without a reason | The request is refused | PUB-01, DEC-62.2 | I4-07 | Not run |
| AT-12.35 | C (DEC-62.2, PUB-01) | ACC, a risk/issue | The owner changes its title without a reason | The title does not change | PUB-01, DEC-62.2 | I4-07 | Not run |
| AT-12.36 | C (DEC-62.2, PUB-01) | ACC, the same | The owner changes its description with a reason | An ordinary reader reads the new description with the edited marker | PUB-01, DEC-62.2 | I4-07 | Not run |
| AT-12.37 | C (DEC-62.2) | ACC, the same | The owner changes its status without a reason | The change succeeds | AC-11, DEC-62.2 | I4-07 | Not run |
| AT-12.38 | C (DEC-62.2, AC-20) | ACC, a risk/issue whose action notes the owner corrected | An administrator reads its revisions | The revisions hold the old action notes | PUB-01, AC-20, DEC-62.2 | I4-07 | Not run |
| AT-12.39 | C (PUB-03) | ACC, a project with one Open risk and one Open issue | The owner withdraws the risk with a reason | The unresolved risk count of the project is zero | PUB-03 | I4-07 | Not run |
| AT-12.40 | C (PUB-03) | ACC, the same | An ordinary reader reads the register | The register does not hold the withdrawn risk | PUB-03, PUB-01 | I4-07 | Not run |
| AT-12.41 | C (PUB-01) | ACC, a withdrawn risk/issue | An administrator restores it with a reason | The register of an ordinary reader holds it again | PUB-01, AC-20 | I4-07 | Not run |
| AT-12.42 | C (AT-12, DEC-10) | WEB, the owner on the project page with a risk/issue | Changes its status in the register | The task counts on the page do not change | DEC-10, PR-03 | I4-08 | Not run |
| AT-12.43 | C (PUB-01) | WEB, the owner on the project page | Withdraws a risk/issue with a reason in the withdrawal dialog | The register no longer shows it | PUB-01, PUB-03 | I4-08 | Not run |
| AT-12.44 | C (PUB-01) | ACC, a withdrawn risk/issue | An ordinary reader reads the risk/issue directly | The answer holds no withdrawn content | PUB-01, PUB-03 | I4-07 | Not run |
| AT-12.45 | C (AC-20, DEC-62.2) | ACC, a risk/issue whose title the owner corrected | The owner reads the revisions of the risk/issue directly | The request is denied | AC-20, DEC-62.2 | I4-07 | Not run |
| AT-12.46 | C (AC-20) | ACC, a withdrawn risk/issue | The owner restores the risk/issue directly | The request is denied | AC-20, PUB-01 | I4-07 | Not run |
| AT-12.47 | C (AC-20) | ACC, a withdrawn risk/issue | The owner restores the risk/issue directly | The risk/issue stays withdrawn | AC-20, PUB-01 | I4-07 | Not run |
| AT-12.48 | C (AC-20, DEC-62.2) | ACC, a risk/issue whose title the owner corrected, and a Portfolio viewer who can read the project | The viewer reads the revisions of the risk/issue directly | The request is denied | AC-20, AC-02 | I4-07 | Not run |
| AT-12.49 | C (AC-20, DEC-62.2) | ACC, a risk/issue whose title the owner corrected, and a non-owner Contributor with access to the project | The Contributor reads the revisions of the risk/issue directly | The request is denied | AC-20, AC-11 | I4-07 | Not run |

### AT-51 Five manual lifecycle labels

Parent: C. Index: 4. Increment 4 part: the labels and task completion. The attention indicators come in Increment 5 (section 10).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-51.1 | C (AT-51, PR-02) | ACC, the owner of a project | Sets each of Planned, Active, On Hold, Completed and Cancelled in turn | Each change succeeds | PR-02 | I4-01 | Not run |
| AT-51.2 | C (AT-51, PR-02) | ACC, the same | Sets a status that is not one of the five labels | The request is refused | PR-02 | I4-01 | Not run |
| AT-51.3 | C (AT-51, PR-02) | ACC, the same | Sets a status that is not one of the five labels | The status does not change | PR-02 | I4-01 | Not run |
| AT-51.4 | C (AT-51, DEC-04) | ACC, a Contributor | Creates a project without a status | The project has the status Planned | PR-02, DEC-04 | `api/tests/test_project_create_api.py::test_contributors_create_projects` (I4-01 reruns it) | Not run |
| AT-51.5 | C (AT-51, LIF-01) | ACC, an Active project with tasks | A Contributor moves every task to Done | The project status stays Active | PR-03, LIF-01 | I4-01 | Not run |
| AT-51.6 | C (AT-51, PR-02) | WEB, the owner on the project page | Opens the status choice of the edit form | The choice offers exactly the five labels | PR-02 | I4-02 | Not run |

## 5. Archive and lifecycle parents (06, sections 5.5, 5.13, 5.14 and 5.15)

### AT-25 Project archive and task flags

Parent: C / P. Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-25.1 | P (D-04, the archive-a-project row) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project, then reads the project board | The board holds no task of the project | D-04, D-06, KB-01 | I4-12b | Not run |
| AT-25.2 | P (D-04, the archive-a-project row) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project. A member reads the team board | The team board holds no task of the project | D-04, D-06, KB-02 | I4-12b | Not run |
| AT-25.3 | P (D-04, the archive-a-project row) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project. A member reads the team board | The column totals of the team board count no task of the project | D-04, D-06 | I4-12b | Not run |
| AT-25.4 | C (D-06, DEC-62.7) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project, then reads the project page with the default scope | Each of the four counts is zero | D-06, PR-03, DEC-62.7 | I4-13 | Not run |
| AT-25.5 | C (D-04, LIF-02) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project | Each task keeps its workflow state | D-04, LIF-02 | I4-12b | Not run |
| AT-25.6 | C (D-04, LIF-02) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project | The individually archived task keeps its own archive flag | D-04, LIF-02 | I4-12b | Not run |
| AT-25.7 | C (D-04, LIF-02) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project | The active tasks keep a clear own archive flag | D-04, LIF-02, D-06 | I4-12b | Not run |
| AT-25.8 | C (D-04) | ACC, a project with active tasks in several columns and one individually archived task | The owner archives the project | The project keeps its lifecycle status | D-04, D-06 | I4-12b | Not run |
| AT-25.9 | C (DEC-62.7) | WEB, the page of an archived project | Opens the project page | The page shows the notice "Project archived" | DEC-62.7, D-06 | I4-13 | Not run |
| AT-25.10 | C (DEC-62.7) | WEB, the page of an archived project | Opens the project page | The page shows a scope choice | DEC-62.7, D-06 | I4-13 | Not run |

### AT-26 Restore rules for archived work

Parent: C. Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-26.1 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | A Contributor restores task B alone | Task B has a clear own archive flag | LIF-02, D-04 | I4-12a | Not run |
| AT-26.2 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | A Contributor restores task B alone, then reads the project board | The board holds no task | LIF-02, D-04 | I4-12a | Not run |
| AT-26.3 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | A Contributor restores task B alone. A member reads the team board | The team board does not hold task B | LIF-02, D-04 | I4-12a | Not run |
| AT-26.4 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project, then reads the project board | The board holds task A | LIF-02, D-04 | I4-12b | Not run |
| AT-26.5 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project. A member reads the team board | The team board holds task A | LIF-02, D-04 | I4-12b | Not run |
| AT-26.6 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project, then reads the project board | The board does not hold task B | LIF-02, D-04 | I4-12b | Not run |
| AT-26.7 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project | Task B keeps its own archive flag | LIF-02, D-04 | I4-12b | Not run |
| AT-26.8 | C (LIF-02) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project | The lifecycle status of the project does not change | LIF-02 | I4-12b | Not run |
| AT-26.9 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project, then reads the project list | The counts of the project count task A | D-04, PR-03 | I4-12b | Not run |
| AT-26.10 | C (LIF-02, D-04) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project, then reads the project list | The counts of the project do not count task B | D-04, PR-03 | I4-12b | Not run |
| AT-26.11 | C (LIF-02) | ACC, an archived project with task A (own flag clear) and task B (own flag set) | The owner restores the project | Task A keeps its workflow state | LIF-02, AT-46 | I4-12b | Not run |

### AT-27 Archive and restore authority

Parent: C. Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-27.1 | C (AC-13) | ACC, the owner of an Active project | Archives the project | The project is archived | AC-13, D-04 | I4-12b | Not run |
| AT-27.2 | C (AC-13) | ACC, an administrator without a grant to a restricted project | Archives the project | The project is archived | AC-13, AC-12 | I4-12b | Not run |
| AT-27.3 | C (AC-13) | ACC, the owner of an archived project | Restores the project | The project is not archived | AC-13, D-04 | I4-12b | Not run |
| AT-27.4 | C (AC-13) | ACC, an administrator and an archived project | Restores the project | The project is not archived | AC-13 | I4-12b | Not run |
| AT-27.5 | C (AC-13) | ACC, a non-owner Contributor with access to an archived project | Restores the project directly | The request is denied | AC-13 | I4-12b | Not run |
| AT-27.6 | C (AC-13) | ACC, the same | Restores the project directly | The project stays archived | AC-13 | I4-12b | Not run |
| AT-27.7 | C (AC-14) | ACC, a Contributor who can read a task and is not assigned to it | Archives the task | The task is archived | AC-14, AC-08 | I4-12a | Not run |
| AT-27.8 | C (AC-14) | ACC, a Contributor who can read an archived task | Restores the task | The task has a clear own archive flag | AC-14 | I4-12a | Not run |
| AT-27.9 | C (AC-14) | ACC, an administrator and an archived task | Restores the task | The task has a clear own archive flag | AC-14 | I4-12a | Not run |
| AT-27.10 | C (AC-02, AC-14) | ACC, a Portfolio viewer who knows the ID of an archived task | Restores the task directly | The request gets the answer for a missing task | AC-02, AC-14, POL-01 | I4-12a | Not run |
| AT-27.11 | C (AC-02, AC-13) | ACC, a Portfolio viewer who can read an archived project | Restores the project directly | The request is denied | AC-02, AC-13 | I4-12b | Not run |
| AT-27.12 | C (AC-02, AC-13) | ACC, a Portfolio viewer who can read an archived project | Restores the project directly | The project stays archived | AC-02, AC-13 | I4-12b | Not run |
| AT-27.13 | C (AT-27, AC-04) | ACC, a Contributor without access to a restricted project with an archived task | Restores the task directly | The request gets the answer for a missing task | AC-04, AC-14, POL-01 | I4-12a | Not run |
| AT-27.14 | C (AT-27, AC-04) | ACC, the same | Reads the archived task list of the project | The request gets the answer for a missing project | AC-04, D-04, DEC-62.6 | I4-13 | Not run |
| AT-27.15 | C (AT-27, AC-04) | ACC, the same | Searches with Include archived for the title of the archived task | The results do not hold the task | AC-04, FND-01, DEC-62.5 | I4-13 | Not run |
| AT-27.16 | C (AT-27, AC-04) | ACC, a member of a team with an archived task of a restricted project that the member cannot read | Reads the archived task list of the team | The list does not hold the task | AC-04, AC-21, DEC-62.6 | I4-13 | Not run |
| AT-27.17 | C (AC-14, DEC-62.6) | WEB, a Contributor on the page of an archived task | Reads the page | The page offers Restore | AC-14, D-04, DEC-62.6 | I4-12a | Not run |
| AT-27.18 | C (AC-14, DEC-62.6) | WEB, a Contributor on the page of an archived task | Reads the page | The page offers no other write control | AC-14, D-04, DEC-62.6 | I4-12a | Not run |
| AT-27.19 | C (AC-02, AC-13) | WEB, a Portfolio viewer on the page of an archived project | Reads the page | The page offers no Archive control | AC-02, AC-13 | I4-12b | Not run |
| AT-27.20 | C (AC-02, AC-13) | WEB, a Portfolio viewer on the page of an archived project | Reads the page | The page offers no Restore control | AC-02, AC-13 | I4-12b | Not run |
| AT-27.21 | C (AC-02, AC-14) | ACC, a Portfolio viewer who knows the ID of an archived task | Restores the task directly | The task stays archived | AC-02, AC-14 | I4-12a | Not run |
| AT-27.22 | C (AT-27, AC-04) | ACC, a Contributor without access to a restricted project with an archived task | Restores the task directly | The task stays archived | AC-04, AC-14 | I4-12a | Not run |

### AT-95 Manual reorder and per-board order

Parent: C. Index: 2 (team board, comments and team change in 3, restore in 4). Increment 4 part: bullet 6, the restore part (DEC-50.4).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-95.14 | C (KX-04) | ACC, a task that leaves the project board by an archive | Restores the task | The card is at the bottom of its column on that board | KX-04, LIF-02, DEC-50.4 | I4-12a | Not run |
| AT-95.31 | C (KX-04) | ACC, a project task that leaves the Platform team board by an archive | Restores the task | The card is at the bottom of its column on the team board | KX-04, LIF-02, DEC-50.4 | I4-12a | Not run |
| AT-95.32 | C (KX-04) | ACC, an operational task that leaves its team board by an archive | Restores the task | The card is at the bottom of its column on the team board | KX-04, LIF-02, DEC-50.4 | I4-12a | Not run |
| AT-95.33 | C (KX-04) | ACC, an archived project with tasks A and B in To Do, and other cards in To Do of the team board | The owner restores the project | A and B are at the bottom of To Do on the team board | KX-04, D-04, DEC-50.4, DEC-62.13 | I4-12b | Not run |
| AT-95.34 | P (spec 147, DEC-62.18) | ACC, the same, A above B before the archive | The owner restores the project | A stays above B on each board | KX-04, DEC-62.13 | I4-12b | Not run |
| AT-95.35 | P (spec 147, DEC-62.18) | ACC, a task restored inside an archived project | Reads the ranks of the task | The ranks do not change until the project restore | LIF-02, KX-04 | I4-12a | Not run |

### AT-120 Action-by-state matrix

Parent: C. Index: 4. Increment 4 part: all. One case is one pair of an action of a LIF-03 row and a state column. A row that names several actions gives the cases for each action. The Open and Closed setups name every state of their column, and the case runs once for each state. Each pair that LIF-03 denies gives three cases: the API refusal, the unchanged data and the missing control.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-120.1 | C (LIF-03, row "Create task", Open) | ACC, a Contributor who can read the project. The project is in Planned, Active or On Hold. The case runs once for each state | Creates a task in the project | The action succeeds | LIF-01, AC-08, AC-19 | I4-12c | Not run |
| AT-120.2 | C (LIF-03, row "Create task", Closed) | ACC, a Contributor who can read the project. The project is in Completed or Cancelled. The case runs once for each state | Creates a task in the project directly | The request is refused | LIF-01, AC-08, AC-19 | I4-12c | Not run |
| AT-120.3 | C (LIF-03, row "Create task", Closed) | ACC, a Contributor who can read the project. The project is in Completed or Cancelled. The case runs once for each state | Creates a task in the project directly | The data does not change | LIF-01, AC-08, AC-19 | I4-12c | Not run |
| AT-120.4 | C (LIF-03, row "Create task", Closed) | WEB, a Contributor who can read the project. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the Create task control) | LIF-01, AC-08, AC-19 | I4-12c | Not run |
| AT-120.5 | C (LIF-03, row "Create task", Archived project) | ACC, a Contributor who can read the project. The project is archived | Creates a task in the project directly | The request is refused | LIF-01, AC-08, AC-19 | I4-12c | Not run |
| AT-120.6 | C (LIF-03, row "Create task", Archived project) | ACC, a Contributor who can read the project. The project is archived | Creates a task in the project directly | The data does not change | LIF-01, AC-08, AC-19 | I4-12c | Not run |
| AT-120.7 | C (LIF-03, row "Create task", Archived project) | WEB, a Contributor who can read the project. The project is archived | Opens the screen of the record | The screen offers no control for the action (the Create task control) | LIF-01, AC-08, AC-19 | I4-12c | Not run |
| AT-120.8 | C (LIF-03, row "Edit task details", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Edits the title of a task | The action succeeds | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.9 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Edits the title of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.10 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Edits the title of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.11 | C (LIF-03, row "Edit task details", Closed) | WEB, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the edit controls of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.12 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Edits the title of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.13 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Edits the title of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.14 | C (LIF-03, row "Edit task details", Archived project) | WEB, a Contributor who can read the task. The project is archived | Opens the screen of the record | The screen offers no control for the action (the edit controls of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.15 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Edits the title of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.16 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Edits the title of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.17 | C (LIF-03, row "Edit task details", Archived task) | WEB, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (the edit controls of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.18 | C (LIF-03, row "Edit task details", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Changes the assignees of a task | The action succeeds | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.19 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Changes the assignees of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.20 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Changes the assignees of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.21 | C (LIF-03, row "Edit task details", Closed) | WEB, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the assignee control of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.22 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Changes the assignees of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.23 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Changes the assignees of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.24 | C (LIF-03, row "Edit task details", Archived project) | WEB, a Contributor who can read the task. The project is archived | Opens the screen of the record | The screen offers no control for the action (the assignee control of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.25 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Changes the assignees of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.26 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Changes the assignees of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.27 | C (LIF-03, row "Edit task details", Archived task) | WEB, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (the assignee control of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.28 | C (LIF-03, row "Edit task details", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold. The case runs once for each state | Changes the responsible team of a task | The action succeeds | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.29 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Changes the responsible team of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.30 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Changes the responsible team of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.31 | C (LIF-03, row "Edit task details", Closed) | WEB, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the team control of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.32 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Changes the responsible team of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.33 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Changes the responsible team of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.34 | C (LIF-03, row "Edit task details", Archived project) | WEB, a Contributor who can read the task. The project is archived | Opens the screen of the record | The screen offers no control for the action (the team control of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.35 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Changes the responsible team of a task directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.36 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Changes the responsible team of a task directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.37 | C (LIF-03, row "Edit task details", Archived task) | WEB, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (the team control of the task page) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.38 | C (LIF-03, row "Edit task details", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Sets a task custom field value of a task | The action succeeds | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.39 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Sets a task custom field value of a task directly | The request is refused | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.40 | C (LIF-03, row "Edit task details", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Sets a task custom field value of a task directly | The data does not change | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.41 | C (LIF-03, row "Edit task details", Closed) | WEB, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the value controls of the task page) | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.42 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Sets a task custom field value of a task directly | The request is refused | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.43 | C (LIF-03, row "Edit task details", Archived project) | ACC, a Contributor who can read the task. The project is archived | Sets a task custom field value of a task directly | The data does not change | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.44 | C (LIF-03, row "Edit task details", Archived project) | WEB, a Contributor who can read the task. The project is archived | Opens the screen of the record | The screen offers no control for the action (the value controls of the task page) | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.45 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Sets a task custom field value of a task directly | The request is refused | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.46 | C (LIF-03, row "Edit task details", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Sets a task custom field value of a task directly | The data does not change | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.47 | C (LIF-03, row "Edit task details", Archived task) | WEB, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (the value controls of the task page) | LIF-01, LIF-02, AC-08, CF-07, AC-19 | I4-12c | Not run |
| AT-120.48 | C (LIF-03, row "Change workflow state", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Moves a task to another column with Move to | The action succeeds | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.49 | C (LIF-03, row "Change workflow state", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Moves a task to another column with Move to directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.50 | C (LIF-03, row "Change workflow state", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Moves a task to another column with Move to directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.51 | C (LIF-03, row "Change workflow state", Closed) | WEB, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (Move to and the drag of the card) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.52 | C (LIF-03, row "Change workflow state", Archived project) | ACC, a Contributor who can read the task. The project is archived | Moves a task to another column with Move to directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.53 | C (LIF-03, row "Change workflow state", Archived project) | ACC, a Contributor who can read the task. The project is archived | Moves a task to another column with Move to directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.54 | C (LIF-03, row "Change workflow state", Archived project) | WEB, a Contributor who can read the task. The project is archived | Opens the screen of the record | The screen offers no control for the action (Move to and the drag of the card) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.55 | C (LIF-03, row "Change workflow state", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Moves a task to another column with Move to directly | The request is refused | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.56 | C (LIF-03, row "Change workflow state", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Moves a task to another column with Move to directly | The data does not change | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.57 | C (LIF-03, row "Change workflow state", Archived task) | WEB, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (Move to and the drag of the card) | LIF-01, LIF-02, AC-08, AC-19 | I4-12c | Not run |
| AT-120.58 | C (LIF-03, row "Manual reorder", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Moves a card up in its column | The action succeeds | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.59 | C (LIF-03, row "Manual reorder", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Moves a card up in its column directly | The request is refused | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.60 | C (LIF-03, row "Manual reorder", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Moves a card up in its column directly | The data does not change | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.61 | C (LIF-03, row "Manual reorder", Closed) | WEB, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (Move up, Move down, Move to top and Move to bottom) | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.62 | C (LIF-03, row "Manual reorder", Archived project) | ACC, a Contributor who can read the task. The project is archived | Moves a card up in its column directly | The request is refused | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.63 | C (LIF-03, row "Manual reorder", Archived project) | ACC, a Contributor who can read the task. The project is archived | Moves a card up in its column directly | The data does not change | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.64 | C (LIF-03, row "Manual reorder", Archived project) | WEB, a Contributor who can read the task. The project is archived | Opens the screen of the record | The screen offers no control for the action (Move up, Move down, Move to top and Move to bottom) | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.65 | C (LIF-03, row "Manual reorder", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Moves a card up in its column directly | The request is refused | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.66 | C (LIF-03, row "Manual reorder", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Moves a card up in its column directly | The data does not change | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.67 | C (LIF-03, row "Manual reorder", Archived task) | WEB, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (Move up, Move down, Move to top and Move to bottom) | LIF-03, KX-10, AC-18, AC-19 | I4-12c | Not run |
| AT-120.68 | C (LIF-03, row "Change project link", Open) | ACC, a Contributor who owns both projects. The task is in a project in Planned, Active or On Hold. The case runs once for each state | Moves a task out of its project to another project | The action succeeds | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.69 | C (LIF-03, row "Change project link", Closed) | ACC, a Contributor who owns both projects. The project is in Completed or Cancelled. The case runs once for each state | Moves a task out of its project to another project directly | The request is refused | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.70 | C (LIF-03, row "Change project link", Closed) | ACC, a Contributor who owns both projects. The project is in Completed or Cancelled. The case runs once for each state | Moves a task out of its project to another project directly | The data does not change | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.71 | C (LIF-03, row "Change project link", Closed) | WEB, a Contributor who owns both projects. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the project link control) | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.72 | C (LIF-03, row "Change project link", Archived project) | ACC, a Contributor who owns both projects. The project is archived | Moves a task out of its project to another project directly | The request is refused | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.73 | C (LIF-03, row "Change project link", Archived project) | ACC, a Contributor who owns both projects. The project is archived | Moves a task out of its project to another project directly | The data does not change | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.74 | C (LIF-03, row "Change project link", Archived project) | WEB, a Contributor who owns both projects. The project is archived | Opens the screen of the record | The screen offers no control for the action (the project link control) | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.75 | C (LIF-03, row "Change project link", Archived task) | ACC, a Contributor who owns both projects. The task is archived. Its project is not archived | Moves a task out of its project to another project directly | The request is refused | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.76 | C (LIF-03, row "Change project link", Archived task) | ACC, a Contributor who owns both projects. The task is archived. Its project is not archived | Moves a task out of its project to another project directly | The data does not change | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.77 | C (LIF-03, row "Change project link", Archived task) | WEB, a Contributor who owns both projects. The task is archived. Its project is not archived | Opens the screen of the record | The screen offers no control for the action (the project link control) | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.78 | C (LIF-03, row "Add a comment", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Adds a comment to a task | The action succeeds | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.79 | C (LIF-03, row "Add a comment", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Adds a comment to a task directly | The request is refused | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.80 | C (LIF-03, row "Add a comment", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Adds a comment to a task directly | The data does not change | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.81 | C (LIF-03, row "Add a comment", Closed) | WEB, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the comment box) | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.82 | C (LIF-03, row "Add a comment", Archived project) | ACC, a Contributor who can read the task. The project is archived | Adds a comment to a task directly | The request is refused | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.83 | C (LIF-03, row "Add a comment", Archived project) | ACC, a Contributor who can read the task. The project is archived | Adds a comment to a task directly | The data does not change | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.84 | C (LIF-03, row "Add a comment", Archived project) | WEB, a Contributor who can read the task. The project is archived | Opens the screen of the record | The screen offers no control for the action (the comment box) | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.85 | C (LIF-03, row "Add a comment", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Adds a comment to a task directly | The request is refused | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.86 | C (LIF-03, row "Add a comment", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Adds a comment to a task directly | The data does not change | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.87 | C (LIF-03, row "Add a comment", Archived task) | WEB, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (the comment box) | LIF-01, AC-09, AC-19 | I4-12c | Not run |
| AT-120.88 | C (LIF-03, row "Edit own comment", Open) | ACC, the author of a comment. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Edits the own comment | The action succeeds | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.89 | C (LIF-03, row "Edit own comment", Closed) | ACC, the author of a comment. The project is in Completed or Cancelled. The case runs once for each state | Edits the own comment directly | The request is refused | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.90 | C (LIF-03, row "Edit own comment", Closed) | ACC, the author of a comment. The project is in Completed or Cancelled. The case runs once for each state | Edits the own comment directly | The data does not change | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.91 | C (LIF-03, row "Edit own comment", Closed) | WEB, the author of a comment. The project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the Edit control of the comment) | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.92 | C (LIF-03, row "Edit own comment", Archived project) | ACC, the author of a comment. The project is archived | Edits the own comment directly | The request is refused | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.93 | C (LIF-03, row "Edit own comment", Archived project) | ACC, the author of a comment. The project is archived | Edits the own comment directly | The data does not change | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.94 | C (LIF-03, row "Edit own comment", Archived project) | WEB, the author of a comment. The project is archived | Opens the screen of the record | The screen offers no control for the action (the Edit control of the comment) | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.95 | C (LIF-03, row "Edit own comment", Archived task) | ACC, the author of a comment. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Edits the own comment directly | The request is refused | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.96 | C (LIF-03, row "Edit own comment", Archived task) | ACC, the author of a comment. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Edits the own comment directly | The data does not change | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.97 | C (LIF-03, row "Edit own comment", Archived task) | WEB, the author of a comment. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Opens the screen of the record | The screen offers no control for the action (the Edit control of the comment) | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.98 | C (LIF-03, row "Hide a comment", Open) | ACC, an administrator. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Hides a comment of a task | The action succeeds | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.99 | C (LIF-03, row "Hide a comment", Closed) | ACC, an administrator. The project is in Completed or Cancelled. The case runs once for each state | Hides a comment of a task | The action succeeds | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.100 | C (LIF-03, row "Hide a comment", Archived project) | ACC, an administrator. The project is archived | Hides a comment of a task | The action succeeds | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.101 | C (LIF-03, row "Hide a comment", Archived task) | ACC, an administrator. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Hides a comment of a task | The action succeeds | LIF-03, AC-09, CO-01, AC-19 | I4-12c | Not run |
| AT-120.102 | C (LIF-03, row "Archive or restore a task", Open) | ACC, a Contributor who can read the task. The task is in a project in Planned, Active or On Hold, or it is an operational task. The case runs once for each state and for the operational task | Archives the task, or restores it when it is archived | The action succeeds | LIF-02, AC-14, AC-19 | I4-12c | Not run |
| AT-120.103 | C (LIF-03, row "Archive or restore a task", Closed) | ACC, a Contributor who can read the task. The project is in Completed or Cancelled. The case runs once for each state | Archives the task, or restores it when it is archived | The action succeeds | LIF-02, AC-14, AC-19 | I4-12c | Not run |
| AT-120.104 | C (LIF-03, row "Archive or restore a task", Archived project) | ACC, a Contributor who can read the task. The project is archived | Archives the task, or restores it when it is archived | The action succeeds | LIF-02, AC-14, AC-19 | I4-12c | Not run |
| AT-120.105 | C (LIF-03, row "Archive or restore a task", Archived task) | ACC, a Contributor who can read the task. The task is archived. Its project is not archived, or it is an operational task. The case runs for both | Archives the task, or restores it when it is archived | The action succeeds | LIF-02, AC-14, AC-19 | I4-12c | Not run |
| AT-120.106 | C (LIF-03, row "Edit project information", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Changes the target date of the project | The action succeeds | LIF-01, LIF-02, AC-10, PR-02, AC-19 | I4-12c | Not run |
| AT-120.107 | C (LIF-03, row "Edit project information", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Changes the target date of the project | The action succeeds | LIF-01, LIF-02, AC-10, PR-02, AC-19 | I4-12c | Not run |
| AT-120.108 | C (LIF-03, row "Edit project information", Archived project) | ACC, the owner. The project is archived | Changes the target date of the project directly | The request is refused | LIF-01, LIF-02, AC-10, PR-02, AC-19 | I4-12c | Not run |
| AT-120.109 | C (LIF-03, row "Edit project information", Archived project) | ACC, the owner. The project is archived | Changes the target date of the project directly | The data does not change | LIF-01, LIF-02, AC-10, PR-02, AC-19 | I4-12c | Not run |
| AT-120.110 | C (LIF-03, row "Edit project information", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the edit control of the standard fields) | LIF-01, LIF-02, AC-10, PR-02, AC-19 | I4-12c | Not run |
| AT-120.111 | C (LIF-03, row "Organisation custom field values on the project", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Sets the value of an organisation project field | The action succeeds | LIF-03, CF-07, AC-25, AC-19 | I4-12c | Not run |
| AT-120.112 | C (LIF-03, row "Organisation custom field values on the project", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Sets the value of an organisation project field | The action succeeds | LIF-03, CF-07, AC-25, AC-19 | I4-12c | Not run |
| AT-120.113 | C (LIF-03, row "Organisation custom field values on the project", Archived project) | ACC, the owner. The project is archived | Sets the value of an organisation project field directly | The request is refused | LIF-03, CF-07, AC-25, AC-19 | I4-12c | Not run |
| AT-120.114 | C (LIF-03, row "Organisation custom field values on the project", Archived project) | ACC, the owner. The project is archived | Sets the value of an organisation project field directly | The data does not change | LIF-03, CF-07, AC-25, AC-19 | I4-12c | Not run |
| AT-120.115 | C (LIF-03, row "Organisation custom field values on the project", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the value controls of the project fields) | LIF-03, CF-07, AC-25, AC-19 | I4-12c | Not run |
| AT-120.116 | C (LIF-03, row "Set RAG rating", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Sets the RAG rating with a reason | The action succeeds | PR-05, AC-10, DEC-27, AC-19 | I4-12c | Not run |
| AT-120.117 | C (LIF-03, row "Set RAG rating", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Sets the RAG rating with a reason | The action succeeds | PR-05, AC-10, DEC-27, AC-19 | I4-12c | Not run |
| AT-120.118 | C (LIF-03, row "Set RAG rating", Archived project) | ACC, the owner. The project is archived | Sets the RAG rating with a reason directly | The request is refused | PR-05, AC-10, DEC-27, AC-19 | I4-12c | Not run |
| AT-120.119 | C (LIF-03, row "Set RAG rating", Archived project) | ACC, the owner. The project is archived | Sets the RAG rating with a reason directly | The data does not change | PR-05, AC-10, DEC-27, AC-19 | I4-12c | Not run |
| AT-120.120 | C (LIF-03, row "Set RAG rating", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the RAG control) | PR-05, AC-10, DEC-27, AC-19 | I4-12c | Not run |
| AT-120.121 | C (LIF-03, row "Add a progress update", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Publishes a progress update | The action succeeds | LIF-03, AC-10, AC-19 | I4-12c | Not run |
| AT-120.122 | C (LIF-03, row "Add a progress update", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Publishes a progress update | The action succeeds | LIF-03, AC-10, AC-19 | I4-12c | Not run |
| AT-120.123 | C (LIF-03, row "Add a progress update", Archived project) | ACC, the owner. The project is archived | Publishes a progress update directly | The request is refused | LIF-03, AC-10, AC-19 | I4-12c | Not run |
| AT-120.124 | C (LIF-03, row "Add a progress update", Archived project) | ACC, the owner. The project is archived | Publishes a progress update directly | The data does not change | LIF-03, AC-10, AC-19 | I4-12c | Not run |
| AT-120.125 | C (LIF-03, row "Add a progress update", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the publish control) | LIF-03, AC-10, AC-19 | I4-12c | Not run |
| AT-120.126 | C (LIF-03, row "Correct, withdraw or restore published text", Open) | ACC, the owner and a published progress update. The project is in Planned, Active or On Hold. The case runs once for each state | Corrects the update with a reason | The action succeeds | LIF-02, PUB-01, AC-10, AC-19 | I4-12c | Not run |
| AT-120.127 | C (LIF-03, row "Correct, withdraw or restore published text", Closed) | ACC, the owner and a published progress update. The project is in Completed or Cancelled. The case runs once for each state | Corrects the update with a reason | The action succeeds | LIF-02, PUB-01, AC-10, AC-19 | I4-12c | Not run |
| AT-120.128 | C (LIF-03, row "Correct, withdraw or restore published text", Archived project) | ACC, the owner and a published progress update. The project is archived | Corrects the update with a reason | The action succeeds | LIF-02, PUB-01, AC-10, AC-19 | I4-12c | Not run |
| AT-120.129 | C (LIF-03, row "Correct, withdraw or restore published text", Open) | ACC, the owner and a published progress update. The project is in Planned, Active or On Hold. The case runs once for each state | Withdraws the update with a reason | The action succeeds | LIF-02, PUB-01, AC-10, AC-19 | I4-12c | Not run |
| AT-120.130 | C (LIF-03, row "Correct, withdraw or restore published text", Closed) | ACC, the owner and a published progress update. The project is in Completed or Cancelled. The case runs once for each state | Withdraws the update with a reason | The action succeeds | LIF-02, PUB-01, AC-10, AC-19 | I4-12c | Not run |
| AT-120.131 | C (LIF-03, row "Correct, withdraw or restore published text", Archived project) | ACC, the owner and a published progress update. The project is archived | Withdraws the update with a reason | The action succeeds | LIF-02, PUB-01, AC-10, AC-19 | I4-12c | Not run |
| AT-120.132 | C (LIF-03, row "Correct, withdraw or restore published text", Open) | ACC, an administrator and a withdrawn progress update. The project is in Planned, Active or On Hold. The case runs once for each state | Restores the update with a reason | The action succeeds | LIF-02, PUB-01, AC-20, AC-19 | I4-12c | Not run |
| AT-120.133 | C (LIF-03, row "Correct, withdraw or restore published text", Closed) | ACC, an administrator and a withdrawn progress update. The project is in Completed or Cancelled. The case runs once for each state | Restores the update with a reason | The action succeeds | LIF-02, PUB-01, AC-20, AC-19 | I4-12c | Not run |
| AT-120.134 | C (LIF-03, row "Correct, withdraw or restore published text", Archived project) | ACC, an administrator and a withdrawn progress update. The project is archived | Restores the update with a reason | The action succeeds | LIF-02, PUB-01, AC-20, AC-19 | I4-12c | Not run |
| AT-120.135 | C (LIF-03, row "Create or edit a risk/issue", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Creates a risk/issue | The action succeeds | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.136 | C (LIF-03, row "Create or edit a risk/issue", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Creates a risk/issue | The action succeeds | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.137 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | ACC, the owner. The project is archived | Creates a risk/issue directly | The request is refused | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.138 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | ACC, the owner. The project is archived | Creates a risk/issue directly | The data does not change | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.139 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the create control of the register) | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.140 | C (LIF-03, row "Create or edit a risk/issue", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Changes the status of a risk/issue | The action succeeds | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.141 | C (LIF-03, row "Create or edit a risk/issue", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Changes the status of a risk/issue | The action succeeds | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.142 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | ACC, the owner. The project is archived | Changes the status of a risk/issue directly | The request is refused | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.143 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | ACC, the owner. The project is archived | Changes the status of a risk/issue directly | The data does not change | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.144 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the edit controls of the register) | LIF-03, AC-11, AC-19 | I4-12c | Not run |
| AT-120.145 | C (LIF-03, row "Create or edit a risk/issue", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Sets the value of an organisation risk/issue field on a risk/issue | The action succeeds | LIF-03, AC-11, CF-07, AC-19 | I4-12c | Not run |
| AT-120.146 | C (LIF-03, row "Create or edit a risk/issue", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Sets the value of an organisation risk/issue field on a risk/issue | The action succeeds | LIF-03, AC-11, CF-07, AC-19 | I4-12c | Not run |
| AT-120.147 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | ACC, the owner. The project is archived | Sets the value of an organisation risk/issue field on a risk/issue directly | The request is refused | LIF-03, AC-11, CF-07, AC-19 | I4-12c | Not run |
| AT-120.148 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | ACC, the owner. The project is archived | Sets the value of an organisation risk/issue field on a risk/issue directly | The data does not change | LIF-03, AC-11, CF-07, AC-19 | I4-12c | Not run |
| AT-120.149 | C (LIF-03, row "Create or edit a risk/issue", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the value controls of the risk/issue) | LIF-03, AC-11, CF-07, AC-19 | I4-12c | Not run |
| AT-120.150 | C (LIF-03, row "Project custom field definitions", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Creates a project custom field on tasks | The action succeeds | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.151 | C (LIF-03, row "Project custom field definitions", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Creates a project custom field on tasks | The action succeeds | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.152 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner. The project is archived | Creates a project custom field on tasks directly | The request is refused | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.153 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner. The project is archived | Creates a project custom field on tasks directly | The data does not change | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.154 | C (LIF-03, row "Project custom field definitions", Archived project) | WEB, the owner. The project is archived | Opens the screen of the record | The screen offers no control for the action (the controls of the Project fields section) | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.155 | C (LIF-03, row "Project custom field definitions", Open) | ACC, the owner and a project custom field. The project is in Planned, Active or On Hold. The case runs once for each state | Changes the label of the field | The action succeeds | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.156 | C (LIF-03, row "Project custom field definitions", Closed) | ACC, the owner and a project custom field. The project is in Completed or Cancelled. The case runs once for each state | Changes the label of the field | The action succeeds | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.157 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a project custom field. The project is archived | Changes the label of the field directly | The request is refused | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.158 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a project custom field. The project is archived | Changes the label of the field directly | The data does not change | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.159 | C (LIF-03, row "Project custom field definitions", Archived project) | WEB, the owner and a project custom field. The project is archived | Opens the screen of the record | The screen offers no control for the action (the controls of the Project fields section) | LIF-03, AC-24, AC-19 | I4-12c | Not run |
| AT-120.160 | C (LIF-03, row "Project custom field definitions", Open) | ACC, the owner and a project custom field. The project is in Planned, Active or On Hold. The case runs once for each state | Retires the field | The action succeeds | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.161 | C (LIF-03, row "Project custom field definitions", Closed) | ACC, the owner and a project custom field. The project is in Completed or Cancelled. The case runs once for each state | Retires the field | The action succeeds | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.162 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a project custom field. The project is archived | Retires the field directly | The request is refused | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.163 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a project custom field. The project is archived | Retires the field directly | The data does not change | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.164 | C (LIF-03, row "Project custom field definitions", Archived project) | WEB, the owner and a project custom field. The project is archived | Opens the screen of the record | The screen offers no control for the action (the controls of the Project fields section) | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.165 | C (LIF-03, row "Project custom field definitions", Open) | ACC, the owner and a retired project custom field. The project is in Planned, Active or On Hold. The case runs once for each state | Restores the field | The action succeeds | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.166 | C (LIF-03, row "Project custom field definitions", Closed) | ACC, the owner and a retired project custom field. The project is in Completed or Cancelled. The case runs once for each state | Restores the field | The action succeeds | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.167 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a retired project custom field. The project is archived | Restores the field directly | The request is refused | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.168 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a retired project custom field. The project is archived | Restores the field directly | The data does not change | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.169 | C (LIF-03, row "Project custom field definitions", Archived project) | WEB, the owner and a retired project custom field. The project is archived | Opens the screen of the record | The screen offers no control for the action (the controls of the Project fields section) | LIF-03, AC-24, CF-09, AC-19 | I4-12c | Not run |
| AT-120.170 | C (LIF-03, row "Project custom field definitions", Open) | ACC, an administrator and a project custom field on tasks. The project is in Planned, Active or On Hold. The case runs once for each state | Promotes the field to an organisation field | The action succeeds | LIF-03, AC-23, CF-14, AC-19 | I4-12c | Not run |
| AT-120.171 | C (LIF-03, row "Project custom field definitions", Closed) | ACC, an administrator and a project custom field on tasks. The project is in Completed or Cancelled. The case runs once for each state | Promotes the field to an organisation field | The action succeeds | LIF-03, AC-23, CF-14, AC-19 | I4-12c | Not run |
| AT-120.172 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, an administrator and a project custom field on tasks. The project is archived | Promotes the field to an organisation field directly | The request is refused | LIF-03, AC-23, CF-14, AC-19 | I4-12c | Not run |
| AT-120.173 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, an administrator and a project custom field on tasks. The project is archived | Promotes the field to an organisation field directly | The data does not change | LIF-03, AC-23, CF-14, AC-19 | I4-12c | Not run |
| AT-120.174 | C (LIF-03, row "Project custom field definitions", Archived project) | WEB, an administrator and a project custom field on tasks. The project is archived | Opens the screen of the record | The screen offers no control for the action (the promote control of the administrator fields page) | LIF-03, AC-23, CF-14, AC-19 | I4-12c | Not run |
| AT-120.175 | C (LIF-03, row "Project custom field definitions", Open) | ACC, the owner and a project custom field on tasks. The project is in Planned, Active or On Hold. The case runs once for each state | Chooses the field to show on cards | The action succeeds | LIF-03, AC-24, CF-06, AC-19 | I4-12c | Not run |
| AT-120.176 | C (LIF-03, row "Project custom field definitions", Closed) | ACC, the owner and a project custom field on tasks. The project is in Completed or Cancelled. The case runs once for each state | Chooses the field to show on cards | The action succeeds | LIF-03, AC-24, CF-06, AC-19 | I4-12c | Not run |
| AT-120.177 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a project custom field on tasks. The project is archived | Chooses the field to show on cards directly | The request is refused | LIF-03, AC-24, CF-06, AC-19 | I4-12c | Not run |
| AT-120.178 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner and a project custom field on tasks. The project is archived | Chooses the field to show on cards directly | The data does not change | LIF-03, AC-24, CF-06, AC-19 | I4-12c | Not run |
| AT-120.179 | C (LIF-03, row "Project custom field definitions", Archived project) | WEB, the owner and a project custom field on tasks. The project is archived | Opens the screen of the record | The screen offers no control for the action (the card choice of the Project fields section) | LIF-03, AC-24, CF-06, AC-19 | I4-12c | Not run |
| AT-120.180 | C (LIF-03, row "Access and ownership management", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Adds a user grant | The action succeeds | LIF-02, AC-12, DEC-62.4, AC-19 | I4-12c | Not run |
| AT-120.181 | C (LIF-03, row "Access and ownership management", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Adds a user grant | The action succeeds | LIF-02, AC-12, DEC-62.4, AC-19 | I4-12c | Not run |
| AT-120.182 | C (LIF-03, row "Access and ownership management", Archived project) | ACC, the owner. The project is archived | Adds a user grant | The action succeeds | LIF-02, AC-12, DEC-62.4, AC-19 | I4-12c | Not run |
| AT-120.183 | C (LIF-03, row "Access and ownership management", Open) | ACC, the owner and a user grant. The project is in Planned, Active or On Hold. The case runs once for each state | Removes the user grant | The action succeeds | LIF-02, AC-12, AC-19 | I4-12c | Not run |
| AT-120.184 | C (LIF-03, row "Access and ownership management", Closed) | ACC, the owner and a user grant. The project is in Completed or Cancelled. The case runs once for each state | Removes the user grant | The action succeeds | LIF-02, AC-12, AC-19 | I4-12c | Not run |
| AT-120.185 | C (LIF-03, row "Access and ownership management", Archived project) | ACC, the owner and a user grant. The project is archived | Removes the user grant | The action succeeds | LIF-02, AC-12, AC-19 | I4-12c | Not run |
| AT-120.186 | C (LIF-03, row "Access and ownership management", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Changes the visibility to restricted | The action succeeds | LIF-02, AC-12, DEC-62.4, AC-19 | I4-12c | Not run |
| AT-120.187 | C (LIF-03, row "Access and ownership management", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Changes the visibility to restricted | The action succeeds | LIF-02, AC-12, DEC-62.4, AC-19 | I4-12c | Not run |
| AT-120.188 | C (LIF-03, row "Access and ownership management", Archived project) | ACC, the owner. The project is archived | Changes the visibility to restricted | The action succeeds | LIF-02, AC-12, DEC-62.4, AC-19 | I4-12c | Not run |
| AT-120.189 | C (LIF-03, row "Access and ownership management", Open) | ACC, the owner and an active Contributor. The project is in Planned, Active or On Hold. The case runs once for each state | Transfers the ownership to the Contributor | The action succeeds | LIF-02, AC-12, DEC-62.3, AC-19 | I4-12c | Not run |
| AT-120.190 | C (LIF-03, row "Access and ownership management", Closed) | ACC, the owner and an active Contributor. The project is in Completed or Cancelled. The case runs once for each state | Transfers the ownership to the Contributor | The action succeeds | LIF-02, AC-12, DEC-62.3, AC-19 | I4-12c | Not run |
| AT-120.191 | C (LIF-03, row "Access and ownership management", Archived project) | ACC, the owner and an active Contributor. The project is archived | Transfers the ownership to the Contributor | The action succeeds | LIF-02, AC-12, DEC-62.3, AC-19 | I4-12c | Not run |
| AT-120.192 | C (LIF-03, row "Archive or restore the project", Open) | ACC, the owner. The project is in Planned, Active or On Hold. The case runs once for each state | Archives the project, or restores it when it is archived | The action succeeds | LIF-02, AC-13, AC-19 | I4-12c | Not run |
| AT-120.193 | C (LIF-03, row "Archive or restore the project", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Archives the project, or restores it when it is archived | The action succeeds | LIF-02, AC-13, AC-19 | I4-12c | Not run |
| AT-120.194 | C (LIF-03, row "Archive or restore the project", Archived project) | ACC, the owner. The project is archived | Archives the project, or restores it when it is archived | The action succeeds | LIF-02, AC-13, AC-19 | I4-12c | Not run |
| AT-120.195 | C (LIF-03, row "Change project link", Open) | ACC, a Contributor who owns both projects. The task is a task of another project in Planned, Active or On Hold. The target project is in Planned, Active or On Hold | Moves the task into the target project | The action succeeds | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.196 | C (LIF-03, row "Change project link", Closed) | ACC, a Contributor who owns both projects. The task is a task of another project in Planned, Active or On Hold. The target project is in Completed or Cancelled. The case runs once for each state | Moves the task into the target project directly | The request is refused | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.197 | C (LIF-03, row "Change project link", Closed) | ACC, a Contributor who owns both projects. The task is a task of another project in Planned, Active or On Hold. The target project is in Completed or Cancelled. The case runs once for each state | Moves the task into the target project directly | The data does not change | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.198 | C (LIF-03, row "Change project link", Closed) | WEB, the same Contributor. The target project is in Completed or Cancelled. The case runs once for each state | Opens the screen of the record | The screen offers no control for the action (the project link control) | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.199 | C (LIF-03, row "Change project link", Archived project) | ACC, a Contributor who owns both projects. The task is a task of another project in Planned, Active or On Hold. The target project is archived | Moves the task into the target project directly | The request is refused | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.200 | C (LIF-03, row "Change project link", Archived project) | ACC, a Contributor who owns both projects. The task is a task of another project in Planned, Active or On Hold. The target project is archived | Moves the task into the target project directly | The data does not change | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.201 | C (LIF-03, row "Change project link", Archived project) | WEB, the same Contributor. The target project is archived | Opens the screen of the record | The screen offers no control for the action (the project link control) | LIF-01, AC-15, AC-19 | I4-12c | Not run |
| AT-120.202 | C (LIF-03, row "Change project link", Open) | ACC, a Contributor who owns the target project and is a member of team X, or an administrator. The task is an operational task of team X. The target project is in Planned, Active or On Hold | Moves the operational task into the target project | The action succeeds | LIF-01, AC-15, AC-17, AC-19 | I4-12c | Not run |
| AT-120.203 | C (AT-105, AC-15, AC-17) | ACC, the owner of the target project, who is not a member of team X and is not an administrator. The task is an operational task of team X | Moves the operational task into the target project directly | The request gets the answer for a missing task | AC-15, AC-17, AT-105, DEC-37.8 | I4-12c | Not run |
| AT-120.204 | C (AT-105, AC-15, AC-17) | ACC, the same. The task is an operational task of team X | Moves the operational task into the target project directly | The task stays operational | AC-15, AC-17, AT-105 | I4-12c | Not run |
| AT-120.205 | C (LIF-03, row "Change project link", Archived task) | ACC, a Contributor who owns the target project and is a member of team X. The task is an archived operational task of team X | Moves the operational task into the target project directly | The request is refused | LIF-01, AC-15, AC-17, AC-19 | I4-12c | Not run |
| AT-120.206 | C (LIF-03, row "Change project link", Archived task) | ACC, a Contributor who owns the target project and is a member of team X. The task is an archived operational task of team X | Moves the operational task into the target project directly | The data does not change | LIF-01, AC-15, AC-17, AC-19 | I4-12c | Not run |
| AT-120.207 | C (LIF-03, row "Change project link", Archived task) | WEB, the same Contributor. The task is an archived operational task of team X | Opens the screen of the record | The screen offers no control for the action (the project link control) | LIF-01, AC-15, AC-17, AC-19 | I4-12c | Not run |
| AT-120.208 | C (LIF-03, row "Edit task details", Open) | ACC, a Contributor who is a member of team X and of team Y, or an administrator. The task is an operational task of team X | Changes the responsible team of the task to team Y | The action succeeds | LIF-01, AC-08, AC-17, AC-19 | I4-12c | Not run |
| AT-120.209 | C (AC-17) | ACC, a member of team X who is not a member of team Y and is not an administrator. The task is an operational task of team X | Changes the responsible team of the task to team Y directly | The request is refused | AC-17 | I4-12c | Not run |
| AT-120.210 | C (AC-17) | ACC, the same. The task is an operational task of team X | Changes the responsible team of the task to team Y directly | The responsible team stays team X | AC-17 | I4-12c | Not run |
| AT-120.211 | C (LIF-03, row "Edit project information", Closed) | ACC, the owner. The project is in Completed or Cancelled. The case runs once for each state | Reopens the project with the lifecycle status Active | The action succeeds | LIF-01, LIF-02, LIF-03, AC-10, PR-02, AC-19 | I4-12c | Not run |
| AT-120.212 | C (LIF-03, CF-10) | WORKER, an organisation task field with an option removal mapping, and tasks with the option in a Completed project and in an archived project | The CF-10 job runs | The job maps the values of the tasks in both projects | LIF-03, CF-10 | I4-12c | Not run |
| AT-120.213 | C (LIF-03, CF-10) | WORKER, the same with an organisation project field and an archived project | The CF-10 job runs | The job maps the value of the archived project | LIF-03, CF-10 | I4-15b | Not run |
| AT-120.214 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner of an archived project with a project custom field on risks/issues | Sends an option removal with a mapping directly | The request is refused | LIF-03, CF-10, AC-19 | I4-12c | Not run |
| AT-120.215 | C (LIF-03, row "Project custom field definitions", Archived project) | ACC, the owner of an archived project with a project custom field on risks/issues | Sends an option removal with a mapping directly | No job starts | LIF-03, CF-10, AC-19 | I4-12c | Not run |
| AT-120.216 | C (LIF-03, BK-02) | ACC, a Contributor and a Done task of a Completed project | Archives the task with the bulk archive | The task is archived | LIF-03, BK-01, BK-02 | I4-14 | Not run |
| AT-120.217 | C (LIF-03, BK-02) | ACC, a Contributor and an archived task of an unarchived project | Sends a bulk team change that selects the task | The whole batch is refused | LIF-03, BK-02 | I4-12c | Not run |
| AT-120.218 | C (LIF-03, BK-02) | ACC, a Contributor and an archived task of an unarchived project | Sends a bulk team change that selects the task | No task changes | LIF-03, BK-02 | I4-12c | Not run |

### AT-121 Parent/child archive truth table

Parent: C / P. Index: 4 (reports in 5, exports in 6). Increment 4 part: active boards, the archived view, My tasks, search, the project list and project page counts, and the labels. Rows R1 to R6 are the rows of the D-06 table in order.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-121.1 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | A reader reads the project board of the task | The board holds the task | D-06, AT-121, KB-01 | I4-12c | Not run |
| AT-121.2 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | A reader reads the project board of the task | The board does not hold the task | D-06, AT-121, KB-01 | I4-12c | Not run |
| AT-121.3 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | A reader reads the project board of the task | The board does not hold the task | D-06, AT-121, KB-01 | I4-12c | Not run |
| AT-121.4 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | A reader reads the project board of the task | The board does not hold the task | D-06, AT-121, KB-01 | I4-12c | Not run |
| AT-121.5 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | A member reads the team board of the task | The board holds the task | D-06, AT-121, KB-02 | I4-12c | Not run |
| AT-121.6 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | A member reads the team board of the task | The board does not hold the task | D-06, AT-121, KB-02 | I4-12c | Not run |
| AT-121.7 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | A member reads the team board of the task | The board does not hold the task | D-06, AT-121, KB-02 | I4-12c | Not run |
| AT-121.8 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | A member reads the team board of the task | The board does not hold the task | D-06, AT-121, KB-02 | I4-12c | Not run |
| AT-121.9 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 5: an operational task, own flag clear | A member reads the team board of the task | The board holds the task | D-06, AT-121, KB-02 | I4-12c | Not run |
| AT-121.10 | C (D-06, active boards) | I4-17 fixture (planned), D-06 row 6: an operational task, own flag set | A member reads the team board of the task | The board does not hold the task | D-06, AT-121, KB-02 | I4-12c | Not run |
| AT-121.11 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | A Contributor reads the archived task list of the project | The list does not hold the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.12 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | A Contributor reads the archived task list of the project | The list holds the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.13 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | A Contributor reads the archived task list of the project | The list holds the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.14 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | A Contributor reads the archived task list of the project | The list holds the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.15 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | A member reads the archived task list of the team | The list does not hold the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.16 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | A member reads the archived task list of the team | The list holds the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.17 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | A member reads the archived task list of the team | The list holds the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.18 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | A member reads the archived task list of the team | The list holds the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.19 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 5: an operational task, own flag clear | A member reads the archived task list of the team | The list does not hold the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.20 | C (D-06, archived view) | I4-17 fixture (planned), D-06 row 6: an operational task, own flag set | A member reads the archived task list of the team | The list holds the task | D-06, AT-121, D-04, DEC-62.6 | I4-13 | Not run |
| AT-121.21 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | The assignee reads My tasks with the scope Unarchived only | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.22 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | The assignee reads My tasks with the scope Unarchived only | The list does not hold the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.23 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | The assignee reads My tasks with the scope Unarchived only | The list does not hold the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.24 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | The assignee reads My tasks with the scope Unarchived only | The list does not hold the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.25 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 5: an operational task, own flag clear | The assignee reads My tasks with the scope Unarchived only | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.26 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 6: an operational task, own flag set | The assignee reads My tasks with the scope Unarchived only | The list does not hold the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.27 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | The assignee reads My tasks with the scope Include archived | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.28 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | The assignee reads My tasks with the scope Include archived | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.29 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | The assignee reads My tasks with the scope Include archived | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.30 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | The assignee reads My tasks with the scope Include archived | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.31 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 5: an operational task, own flag clear | The assignee reads My tasks with the scope Include archived | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.32 | C (D-06, My tasks) | I4-17 fixture (planned), D-06 row 6: an operational task, own flag set | The assignee reads My tasks with the scope Include archived | The list holds the task | D-06, AT-121, MY-01, DEC-44.9, DEC-62.5 | I4-13 | Not run |
| AT-121.33 | C (D-06, search) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | A reader searches for the title of the task with the scope Unarchived only | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.34 | C (D-06, search) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | A reader searches for the title of the task with the scope Unarchived only | The results do not hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.35 | C (D-06, search) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | A reader searches for the title of the task with the scope Unarchived only | The results do not hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.36 | C (D-06, search) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | A reader searches for the title of the task with the scope Unarchived only | The results do not hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.37 | C (D-06, search) | I4-17 fixture (planned), D-06 row 5: an operational task, own flag clear | A reader searches for the title of the task with the scope Unarchived only | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.38 | C (D-06, search) | I4-17 fixture (planned), D-06 row 6: an operational task, own flag set | A reader searches for the title of the task with the scope Unarchived only | The results do not hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.39 | C (D-06, search) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | A reader searches for the title of the task with the scope Include archived | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.40 | C (D-06, search) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | A reader searches for the title of the task with the scope Include archived | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.41 | C (D-06, search) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | A reader searches for the title of the task with the scope Include archived | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.42 | C (D-06, search) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | A reader searches for the title of the task with the scope Include archived | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.43 | C (D-06, search) | I4-17 fixture (planned), D-06 row 5: an operational task, own flag clear | A reader searches for the title of the task with the scope Include archived | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.44 | C (D-06, search) | I4-17 fixture (planned), D-06 row 6: an operational task, own flag set | A reader searches for the title of the task with the scope Include archived | The results hold the task | D-06, AT-121, FND-01, DEC-46.4, DEC-62.5 | I4-13 | Not run |
| AT-121.45 | C (D-06, project rows) | ACC, an archived project | A reader reads the project list with no scope parameter, so the default Unarchived only applies | The project list does not hold the project | D-06, AT-121, PR-01 | `api/tests/test_projects_api.py::test_fixture_visibility_per_user` (I4-13 reruns it) | Not run |
| AT-121.46 | C (D-06, project rows) | ACC, an archived project | A reader reads the project list with the scope Include archived | The project list holds the project | D-06, AT-121, PR-01 | `api/tests/test_projects_api.py::test_archive_scopes` (I4-13 reruns it) | Not run |
| AT-121.47 | C (D-06, project rows) | ACC, an archived project | A reader reads the project list with the scope Archived only | The project list holds the project | D-06, AT-121, PR-01 | `api/tests/test_projects_api.py::test_archive_scopes` (I4-13 reruns it) | Not run |
| AT-121.48 | C (D-06, project rows) | ACC, an unarchived project | A reader reads the project list with the scope Archived only | The project list does not hold the project | D-06, AT-121, PR-01 | `api/tests/test_projects_api.py::test_archive_scopes` (I4-13 reruns it) | Not run |
| AT-121.49 | C (D-06, DEC-62.7) | I4-17 fixture (planned), an unarchived project with tasks of D-06 rows 1 and 2 | A reader reads the project list with the scope Unarchived only | The counts count only the tasks of row 1 | D-06, AT-121, PR-03, DEC-62.7 | I4-13 | Not run |
| AT-121.50 | C (D-06, DEC-62.7) | I4-17 fixture (planned), an unarchived project with tasks of D-06 rows 1 and 2 | A reader reads the project list with the scope Include archived | The counts count the tasks of rows 1 and 2 | D-06, AT-121, PR-03, DEC-62.7 | I4-13 | Not run |
| AT-121.51 | C (D-06, DEC-62.7) | I4-17 fixture (planned), an unarchived project with tasks of D-06 rows 1 and 2 | A reader reads the project page with the scope Archived only | The page counts count only the tasks of row 2 | D-06, AT-121, PR-03, DEC-62.7 | I4-13 | Not run |
| AT-121.52 | C (D-06, DEC-62.7) | I4-17 fixture (planned), an archived project with tasks of D-06 rows 3 and 4 | A reader reads the project list with the scope Include archived | The counts count the tasks of rows 3 and 4 | D-06, AT-121, PR-03, DEC-62.7 | I4-13 | Not run |
| AT-121.53 | C (D-06, DEC-62.7) | I4-17 fixture (planned), an archived project with tasks of D-06 rows 3 and 4 | A reader reads the project list with the scope Archived only | The counts count the tasks of rows 3 and 4 | D-06, AT-121, PR-03, DEC-62.7 | I4-13 | Not run |
| AT-121.54 | C (D-06, DEC-62.7) | I4-17 fixture (planned), an archived project with tasks of D-06 rows 3 and 4 | A reader reads the project page with the scope Include archived | The page counts count the tasks of rows 3 and 4 | D-06, AT-121, PR-03, DEC-62.7 | I4-13 | Not run |
| AT-121.55 | C (D-06, FL-01) | I4-17 fixture (planned), an archived project with tasks of D-06 rows 3 and 4 | A Contributor reads the archived task list of the project | The total of the list equals the number of its rows | D-06, AT-121, FL-01 | I4-13 | Not run |
| AT-121.56 | C (D-06, labels) | I4-17 fixture (planned), D-06 row 1: a task of an unarchived project, own flag clear | A Contributor reads the task | The task holds no archive label | D-06, AT-121 | I4-12a | Not run |
| AT-121.57 | C (D-06, labels) | I4-17 fixture (planned), D-06 row 2: a task of an unarchived project, own flag set | A Contributor reads the task | The task holds the label Archived | D-06, AT-121 | I4-12a | Not run |
| AT-121.58 | C (D-06, labels) | I4-17 fixture (planned), D-06 row 3: a task of an archived project, own flag clear | A Contributor reads the task | The task holds the label Project archived | D-06, AT-121 | I4-12a | Not run |
| AT-121.59 | C (D-06, labels) | I4-17 fixture (planned), D-06 row 4: a task of an archived project, own flag set | A Contributor reads the task | The task holds the label Archived, project archived | D-06, AT-121 | I4-12a | Not run |
| AT-121.60 | C (D-06, labels) | I4-17 fixture (planned), D-06 row 6: an operational task, own flag set | A Contributor reads the task | The task holds the label Archived | D-06, AT-121 | I4-12a | Not run |
| AT-121.61 | C (D-06, labels) | WEB, the task page of a task of D-06 row 2 | Opens the task page | The page shows "Archived" | D-06, AT-121 | I4-12a | Not run |
| AT-121.62 | C (D-06, labels) | WEB, the task page of a task of D-06 row 3 | Opens the task page | The page shows "Project archived" | D-06, AT-121 | I4-12a | Not run |
| AT-121.63 | C (D-06, labels) | WEB, the task page of a task of D-06 row 4 | Opens the task page | The page shows "Archived" | D-06, AT-121 | I4-12a | Not run |
| AT-121.64 | C (D-06, labels) | WEB, the task page of a task of D-06 row 4 | Opens the task page | The page shows "Project archived" | D-06, AT-121 | I4-12a | Not run |
| AT-121.65 | C (D-06, labels) | WEB, an archived task list with tasks of D-06 rows 2, 3 and 4 | Opens the list | Each row shows the label of its D-06 row | D-06, AT-121, DEC-62.6 | I4-13 | Not run |
| AT-121.66 | C (02-reporting, archived field mapping) | I4-17 fixture (planned), an archived Completed project | A reader reads the project list with the scope Include archived | The row shows the status Completed | D-06, AT-121, DEC-10 | I4-13 | Not run |
| AT-121.67 | C (LIF-02, AT-46) | ACC, a task in In Progress | A Contributor archives the task, then restores it | The task is in In Progress | LIF-02, AT-46 | I4-12a | Not run |
| AT-121.68 | C (D-06, labels) | I4-17 fixture (planned), D-06 row 5: an operational task, own flag clear | A Contributor reads the task | The task holds no archive label | D-06, AT-121 | I4-12a | Not run |

### AT-141 Bulk assignee replacement and team change

Parent: C. Index: 3. Increment 4 part: bulk archive of Done tasks (DEC-52.5, Increment 3 catalogue section 10). The parent text excludes bulk archive. Refer to question Q5.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-141.53 | C (BK-01, DEC-52.5) | ACC, a Contributor and three Done tasks that the Contributor can read | Archives the three tasks with the bulk archive | Each task is archived | BK-01, BK-02, DEC-52.5 | I4-14 | Not run |
| AT-141.54 | C (BK-01) | ACC, a Contributor, two Done tasks and one In Progress task | Archives the three tasks with the bulk archive | No task is archived | BK-01, BK-02 | I4-14 | Not run |
| AT-141.55 | P (spec 147, DEC-62.18) | ACC, the same | Sends the preview | The preview gives the reason class `invalid` for the task that is not Done | BK-01, BK-02 | I4-14 | Not run |
| AT-141.56 | C (BK-01, DEC-56.2) | ACC, a Contributor and 101 task IDs | Sends the bulk archive | The request is refused | BK-01 | I4-14 | Not run |
| AT-141.57 | C (BK-01, DEC-56.2) | ACC, a Contributor and 101 task IDs | Sends the bulk archive | No task is archived | BK-01 | I4-14 | Not run |
| AT-141.58 | C (BK-01, DEC-56.2) | ACC, a Contributor and 100 Done tasks | Sends the bulk archive | All 100 tasks are archived | BK-01 | I4-14 | Not run |
| AT-141.59 | C (BK-01, DEC-56.2) | ACC, a Contributor and three Done tasks that the Contributor can read | Sends the preview | The preview names the action archive | BK-01 | I4-14 | Not run |
| AT-141.60 | C (BK-01, DEC-56.2) | ACC, a Contributor and three Done tasks that the Contributor can read | Sends the preview | The preview gives the selected count 3 | BK-01 | I4-14 | Not run |
| AT-141.61 | C (BK-02, DEC-56.2) | ACC, three Done tasks, one of them changed after the revision that the request names | Sends the bulk archive | No task is archived | BK-02, CON-01 | I4-14 | Not run |
| AT-141.62 | C (BK-02, DEC-58.1) | ACC, two readable Done tasks and one task of a restricted project that the Contributor cannot read | Sends the bulk archive | The answer is the same as for a task ID that does not exist | BK-02, POL-01, DEC-58.1 | I4-14 | Not run |
| AT-141.63 | C (BK-02, DEC-59.3) | ACC, the same | Sends the preview | The answer is the same as for a task ID that does not exist | BK-01, BK-02, DEC-59.3 | I4-14 | Not run |
| AT-141.64 | C (BK-02, DEC-56.2) | ACC, a Contributor and three Done tasks that the Contributor can read | Archives the three tasks with the bulk archive | Each task has one `task.archived` activity event | BK-02, ACT-01 | I4-14 | Not run |
| AT-141.65 | C (BK-02, DEC-58.3) | ACC, two Done tasks and one Done task that is already archived | Archives the three tasks with the bulk archive | The task that was already archived gets no activity event | BK-02, DEC-58.3 | I4-14 | Not run |
| AT-141.66 | P (spec 147, DEC-62.18) | ACC, the same | Archives the three tasks with the bulk archive | The two other tasks are archived | BK-02, DEC-58.3 | I4-14 | Not run |
| AT-141.67 | C (AC-02, DEC-56.2) | ACC, a Portfolio viewer and three Done task IDs | Sends the bulk archive | The whole batch is refused | AC-02, BK-02 | I4-14 | Not run |
| AT-141.68 | C (AC-02, DEC-56.2) | ACC, a Portfolio viewer and three Done task IDs | Sends the bulk archive | No task is archived | AC-02, BK-02 | I4-14 | Not run |
| AT-141.69 | C (BK-01) | WEB, a Contributor with three Done cards selected on a board | Opens the bulk dialog and chooses Archive | The preview shows the action before confirmation | BK-01 | I4-14 | Not run |
| AT-141.70 | C (BK-01) | WEB, a Contributor with three Done cards selected on a board | Opens the bulk dialog and chooses Archive | The preview shows the count before confirmation | BK-01 | I4-14 | Not run |
| AT-141.71 | C (BK-01, AC-17) | ACC, a Contributor who is a member of the responsible team of three Done operational tasks | Archives the three tasks with the bulk archive | Each task is archived | BK-01, BK-02, AC-17, DEC-52.5 | I4-14 | Not run |

### AT-143 Owner and assignee handover support

Parent: C. Index: 3. Increment 4 part: owner transfer (DEC-52.9, AT-19, Increment 3 catalogue section 10).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-143.20 | C (ON-02, DEC-52.9) | ACC, an administrator and a project whose owner is suspended | Transfers the ownership to an active Contributor | The Contributor is the owner of the project | ON-02, D-02, AC-12, DEC-62.3 | I4-10 | Not run |
| AT-143.21 | C (ON-02, DEC-52.9) | ACC, the same | Transfers the ownership, then reads the list of projects with an inactive owner | The list does not hold the project | ON-02, DEC-52.9 | I4-10 | Not run |
| AT-143.22 | C (ON-02, DEC-56.4) | ACC, an administrator and a project whose owner is a Portfolio viewer | Transfers the ownership to an active Contributor, then reads the list | The list does not hold the project | ON-02, DEC-56.4, DEC-62.3 | I4-10 | Not run |
| AT-143.23 | C (D-02, DEC-62.3) | ACC, an administrator and a project whose owner is suspended | Transfers the ownership to a Portfolio viewer | The request is refused | D-02, DEC-62.3 | I4-10 | Not run |
| AT-143.24 | C (D-02, DEC-62.3) | ACC, an administrator and a project whose owner is suspended | Transfers the ownership to a Portfolio viewer | The owner does not change | D-02, DEC-62.3 | I4-10 | Not run |
| AT-143.25 | P (spec 147, DEC-62.18) | WEB, an administrator on the list of projects with an inactive owner | Reads a row | The row offers the action "Transfer owner" | ON-02, DEC-52.9 | I4-11 | Not run |
| AT-143.26 | P (spec 147, DEC-62.18) | WEB, the same | Activates "Transfer owner" | The access section of the project page opens | ON-02, DEC-62.1 | I4-11 | Not run |

## 6. Custom field parents (06, section 5.10)

Each case on a project or risk/issue field uses the Increment 3 field model with the record adapters of spec 147, section f.

### AT-54 Custom field tiers and record types

Parent: C. Index: 3 (projects, risks in 4). Increment 4 part: organisation fields on projects and risks/issues, and project custom fields on risks/issues.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-54.12 | C (CF-01, CF-02) | ACC, an administrator | Creates an organisation field on projects | The system creates an active organisation field with the record type project | CF-01, CF-02 | I4-15a | Not run |
| AT-54.13 | C (CF-01, CF-02) | ACC, an administrator | Creates an organisation field on risks/issues | The system creates an active organisation field with the record type risk/issue | CF-01, CF-02 | I4-15a | Not run |
| AT-54.14 | C (CF-01, CF-02) | WEB, an administrator on the Fields screen | Creates an organisation field on projects | The new field shows in the list of active organisation project fields | CF-01, CF-02 | I4-16b | Not run |
| AT-54.15 | C (CF-01, CF-02) | WEB, the same | Creates an organisation field on risks/issues | The new field shows in the list of active organisation risk/issue fields | CF-01, CF-02 | I4-16b | Not run |
| AT-54.16 | C (CF-02) | ACC, an active organisation project field, projects P1 and P2 | Reads the field values of P1 and of P2 | The field appears on both projects | CF-02, R-047 | I4-15b | Not run |
| AT-54.17 | C (CF-02) | ACC, an active organisation risk/issue field, a risk/issue in P1 and one in P2 | Reads the field values of both risks/issues | The field appears on both risks/issues | CF-02, R-047 | I4-15b | Not run |
| AT-54.18 | C (CF-02) | ACC, an active organisation project field | Reads the field values of a task and of a risk/issue | The project field appears on neither record | CF-02, R-047 | I4-15b | Not run |
| AT-54.19 | C (CF-02) | ACC, an active organisation risk/issue field | Reads the field values of a project and of a task | The risk/issue field appears on neither record | CF-02, R-047 | I4-15b | Not run |
| AT-54.20 | C (CF-02) | ACC, an active organisation task field | Reads the field values of a project and of a risk/issue | The task field appears on neither record | CF-02, R-047 | I4-15b | Not run |
| AT-54.21 | C (CF-01, CF-02) | ACC, the owner of project P1, a Contributor | Creates a project custom field on risks/issues of P1 | The system creates a project custom field of P1 with the record type risk/issue | CF-01, CF-02, R-047 | I4-15a | Not run |
| AT-54.22 | C (CF-01, CF-02) | WEB, the owner of P1 on the board of P1 | Creates a project custom field on risks/issues in the Project fields section | The new field shows in the project fields of P1 | CF-01, CF-02 | I4-16b | Not run |
| AT-54.23 | C (CF-02) | ACC, a project custom field of P1 on risks/issues | Reads the field values of a risk/issue of P1 | The field appears on the risk/issue | CF-02, R-047 | I4-15b | Not run |
| AT-54.24 | C (CF-02) | ACC, the same | Reads the field values of a risk/issue of P2 | The field does not appear | CF-02, R-047 | I4-15b | Not run |
| AT-54.25 | C (CF-02) | ACC, the same | Reads the field values of a task of P1 | The field does not appear | CF-02, R-047 | I4-15b | Not run |
| AT-54.26 | C (CF-02) | ACC, the owner of project P1, a Contributor | Creates a project custom field that targets the project record | The system rejects the request | CF-02 | I4-15a | Not run |
| AT-54.27 | C (CF-02) | ACC, the owner of project P1, a Contributor | Creates a project custom field that targets the project record | No field is created | CF-02 | I4-15a | Not run |
| AT-54.28 | C (CF-04) | ACC, an administrator | Creates an organisation risk/issue field with no key in the request | The field receives a key that the system generates | CF-04 | I4-15a | Not run |
| AT-54.29 | C (CF-04) | ACC, an organisation project field with a known key | Changes the label, the help text and the display order | The key does not change | CF-04, CF-09 | I4-15a | Not run |
| AT-54.30 | C (CF-04) | ACC, a project custom field on risks/issues with a known key | Sends an edit that changes the key | The system rejects the edit | CF-04 | I4-15a | Not run |

### AT-55 Field type validation and value limits

Parent: C / P. Index: 3 (projects, risks in 4). Increment 4 part: values of the nine field types on projects and risks/issues. The type registry is shared with tasks (spec 147, section f).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-55.45 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type text | Saves a text of 500 characters, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.46 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type long text | Saves a long text of 10,000 characters, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.47 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves a number with 6 decimal places, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.48 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type date | Saves a valid date, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.49 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type single-select | Saves one active option, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.50 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type multi-select | Saves two active options, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.51 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type person | Saves one enabled user, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.52 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type checkbox | Saves true, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.53 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves an https URL of 2,000 characters, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.54 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type text | Saves a text of 501 characters | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.55 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type text | Saves a text of 501 characters | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.56 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type long text | Saves a long text of 10,001 characters | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.57 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type long text | Saves a long text of 10,001 characters | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.58 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves a URL of 2,001 characters | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.59 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves a URL of 2,001 characters | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.60 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves a `javascript:` URL | The system rejects the value | CF-03, CF-11 | I4-15b | Not run |
| AT-55.61 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves a `javascript:` URL | The stored value does not change | CF-03, CF-11 | I4-15b | Not run |
| AT-55.62 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves the number 1000000000000001 | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.63 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves the number 1000000000000001 | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.64 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves a number with 7 decimal places | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.65 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves a number with 7 decimal places | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.66 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type date | Saves an invalid date | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.67 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type date | Saves an invalid date | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.68 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type single-select | Saves a retired option | The system rejects the value | CF-03, CF-10 | I4-15b | Not run |
| AT-55.69 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type single-select | Saves a retired option | The stored value does not change | CF-03, CF-10 | I4-15b | Not run |
| AT-55.70 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type multi-select | Saves an option of another field | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.71 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type multi-select | Saves an option of another field | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.72 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type person | Saves a suspended user | The system rejects the value | CF-16 | I4-15b | Not run |
| AT-55.73 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type person | Saves a suspended user | The stored value does not change | CF-16 | I4-15b | Not run |
| AT-55.74 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type checkbox | Saves the text "yes" | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.75 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type checkbox | Saves the text "yes" | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.76 | C (CF-08) | ACC, the owner of a project, an organisation project text field | Saves a text with HTML tags, then reads the project | The value reads back as the same plain text | CF-08 | I4-15b | Not run |
| AT-55.77 | P (01 section 12.1) | ACC, the owner of a project, an organisation project text field | Saves a text of 501 characters | The error names the field | 01 section 12.1, CF-11 | I4-15b | Not run |
| AT-55.78 | C (CF-16) | ACC, a project with a person value of a user whom an administrator then suspends | Reads the project | The value is still stored | CF-16, AT-81 | I4-15b | Not run |
| AT-55.79 | C (CF-16) | ACC, a project with a person value of a user whom an administrator then suspends | Reads the project | The value shows the person as inactive | CF-16, AT-81 | I4-15b | Not run |
| AT-55.80 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type text | Saves a text of 500 characters, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.81 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type long text | Saves a long text of 10,000 characters, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.82 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves a number with 6 decimal places, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.83 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type date | Saves a valid date, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.84 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type single-select | Saves one active option, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.85 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type multi-select | Saves two active options, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.86 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type person | Saves one enabled user, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.87 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type checkbox | Saves true, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.88 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves an https URL of 2,000 characters, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.89 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type text | Saves a text of 501 characters | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.90 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type text | Saves a text of 501 characters | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.91 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type long text | Saves a long text of 10,001 characters | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.92 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type long text | Saves a long text of 10,001 characters | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.93 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves a URL of 2,001 characters | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.94 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves a URL of 2,001 characters | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.95 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves a `javascript:` URL | The system rejects the value | CF-03, CF-11 | I4-15b | Not run |
| AT-55.96 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves a `javascript:` URL | The stored value does not change | CF-03, CF-11 | I4-15b | Not run |
| AT-55.97 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves the number 1000000000000001 | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.98 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves the number 1000000000000001 | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.99 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves a number with 7 decimal places | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.100 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves a number with 7 decimal places | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.101 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type date | Saves an invalid date | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.102 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type date | Saves an invalid date | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.103 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type single-select | Saves a retired option | The system rejects the value | CF-03, CF-10 | I4-15b | Not run |
| AT-55.104 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type single-select | Saves a retired option | The stored value does not change | CF-03, CF-10 | I4-15b | Not run |
| AT-55.105 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type multi-select | Saves an option of another field | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.106 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type multi-select | Saves an option of another field | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.107 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type person | Saves a suspended user | The system rejects the value | CF-16 | I4-15b | Not run |
| AT-55.108 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type person | Saves a suspended user | The stored value does not change | CF-16 | I4-15b | Not run |
| AT-55.109 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type checkbox | Saves the text "yes" | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.110 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type checkbox | Saves the text "yes" | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.111 | C (CF-08) | ACC, the owner of the project of a risk/issue, an organisation risk/issue text field | Saves a text with HTML tags, then reads the risk/issue | The value reads back as the same plain text | CF-08 | I4-15b | Not run |
| AT-55.112 | P (01 section 12.1) | ACC, the owner of the project of a risk/issue, an organisation risk/issue text field | Saves a text of 501 characters | The error names the field | 01 section 12.1, CF-11 | I4-15b | Not run |
| AT-55.113 | C (CF-16) | ACC, a risk/issue with a person value of a user whom an administrator then suspends | Reads the risk/issue | The value is still stored | CF-16, AT-81 | I4-15b | Not run |
| AT-55.114 | C (CF-16) | ACC, a risk/issue with a person value of a user whom an administrator then suspends | Reads the risk/issue | The value shows the person as inactive | CF-16, AT-81 | I4-15b | Not run |
| AT-55.115 | C (CF-08) | WEB, a project page answer with a text value that holds HTML tags | Opens the project page | The page shows the tags as text, not as markup | CF-08 | I4-16b | Not run |
| AT-55.116 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves 1000000000000000, then -1000000000000000, and reads the project after each | Each saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.117 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves an http URL of 2,000 characters, then reads the project | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.118 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves the number -1000000000000001 | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.119 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type number | Saves the number -1000000000000001 | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.120 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves an `ftp:` URL | The system rejects the value | CF-03, CF-11 | I4-15b | Not run |
| AT-55.121 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type URL | Saves an `ftp:` URL | The stored value does not change | CF-03, CF-11 | I4-15b | Not run |
| AT-55.122 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type single-select | Saves two active options | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.123 | C (CF-03, CF-11) | ACC, the owner of a project, an organisation project field of type single-select | Saves two active options | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.124 | C (CF-03, CF-16) | WEB, the owner of a project, an organisation project person field, an enabled user and a suspended user | Opens the person picker of the field | The picker lists only the enabled user | CF-03, CF-16 | I4-16b | Not run |
| AT-55.125 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves 1000000000000000, then -1000000000000000, and reads the risk/issue after each | Each saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.126 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves an http URL of 2,000 characters, then reads the risk/issue | The saved value reads back unchanged | CF-03, CF-11 | I4-15b | Not run |
| AT-55.127 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves the number -1000000000000001 | The system rejects the value | CF-11 | I4-15b | Not run |
| AT-55.128 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type number | Saves the number -1000000000000001 | The stored value does not change | CF-11 | I4-15b | Not run |
| AT-55.129 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves an `ftp:` URL | The system rejects the value | CF-03, CF-11 | I4-15b | Not run |
| AT-55.130 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type URL | Saves an `ftp:` URL | The stored value does not change | CF-03, CF-11 | I4-15b | Not run |
| AT-55.131 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type single-select | Saves two active options | The system rejects the value | CF-03 | I4-15b | Not run |
| AT-55.132 | C (CF-03, CF-11) | ACC, the owner of the project of a risk/issue, an organisation risk/issue field of type single-select | Saves two active options | The stored value does not change | CF-03 | I4-15b | Not run |
| AT-55.133 | C (CF-03, CF-16) | WEB, the owner of the project of a risk/issue, an organisation risk/issue person field, an enabled user and a suspended user | Opens the person picker of the field | The picker lists only the enabled user | CF-03, CF-16 | I4-16b | Not run |
| AT-55.134 | C (CF-08) | WEB, a risk/issue answer with a text value that holds HTML tags | Opens the risk/issue in the register | The register shows the tags as text, not as markup | CF-08 | I4-16b | Not run |

### AT-56 Optional and required fields, display

Parent: C. Index: 3 (required in 4). Increment 4 part: bullets 2, 3 and 4, with the exemptions of CF-05.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-56.14 | C (CF-05) | ACC, an administrator | Marks an organisation project field "required when created" | The field holds the mark | CF-05 | I4-15a | Not run |
| AT-56.15 | C (CF-05) | ACC, an administrator | Marks an organisation risk/issue field "required when created" | The field holds the mark | CF-05 | I4-15a | Not run |
| AT-56.16 | C (CF-05, DEC-52.11) | ACC, the owner of P1 | Marks a project custom field on risks/issues "required when created" | The system rejects the mark | CF-05, DEC-52.11 | I4-15a | Not run |
| AT-56.17 | C (CF-05) | ACC, an active organisation project field marked "required when created", a Contributor | Creates a project without a value for the field | The system rejects the request | CF-05 | I4-15b | Not run |
| AT-56.18 | C (CF-05) | ACC, an active organisation project field marked "required when created", a Contributor | Creates a project without a value for the field | No project is created | CF-05 | I4-15b | Not run |
| AT-56.19 | C (CF-05) | ACC, an active organisation project field marked "required when created", a Contributor | Creates a project with a value for the field | The project is created with the value | CF-05 | I4-15b | Not run |
| AT-56.20 | C (CF-05) | ACC, an active organisation risk/issue field marked "required when created", the owner of a project | Creates a risk/issue without a value for the field | The system rejects the request | CF-05 | I4-15b | Not run |
| AT-56.21 | C (CF-05) | ACC, an active organisation risk/issue field marked "required when created", the owner of a project | Creates a risk/issue without a value for the field | No risk/issue is created | CF-05 | I4-15b | Not run |
| AT-56.22 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | A reader reads the project | The read succeeds | CF-05 | I4-15b | Not run |
| AT-56.23 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | A reader reads the project list | The list holds the project | CF-05 | I4-15b | Not run |
| AT-56.24 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | The owner edits the target date without a value for the field | The system rejects the edit | CF-05 | I4-15b | Not run |
| AT-56.25 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | The owner edits the target date with a value for the field | The edit succeeds | CF-05 | I4-15b | Not run |
| AT-56.26 | C (CF-05) | ACC, a risk/issue created before its organisation risk/issue field became required, with no value | The owner changes its status without a value for the field | The system rejects the edit | CF-05 | I4-15b | Not run |
| AT-56.27 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | The owner archives the project | The archive succeeds | CF-05, LIF-02 | I4-15b | Not run |
| AT-56.28 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | The owner transfers the ownership | The transfer succeeds | CF-05, AC-12 | I4-15b | Not run |
| AT-56.29 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value, and a published update | The owner corrects the update with a reason | The correction succeeds | CF-05, PUB-01 | I4-15b | Not run |
| AT-56.30 | C (DEC-62.14) | ACC, a project created before its organisation project field became required, with no value | The owner sets the RAG rating with a reason | The change succeeds | CF-05, DEC-62.14 | I4-15b | Not run |
| AT-56.31 | C (CF-05) | WEB, the create project form with a required organisation project field | Opens the form | The form marks the field as required | CF-05 | I4-16b | Not run |
| AT-56.32 | C (CF-05) | WEB, an administrator on the Fields screen | Opens the flag controls of an organisation project field | The controls offer "Required when created" | CF-05 | I4-16b | Not run |
| AT-56.33 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value. The project is archived | The owner restores the project | The restore succeeds | CF-05, LIF-02 | I4-15b | Not run |
| AT-56.34 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | The owner adds a user grant | The grant is added | CF-05, AC-12 | I4-15b | Not run |
| AT-56.35 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value. The project has a user grant | The owner removes the grant | The grant is removed | CF-05, AC-12 | I4-15b | Not run |
| AT-56.36 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value | The owner changes the visibility to restricted | The visibility change succeeds | CF-05, AC-12, DEC-62.4 | I4-15b | Not run |
| AT-56.37 | C (CF-05) | ACC, a project created before its organisation project field became required, with no value. The project has a published update | The owner withdraws the update with a reason | The withdrawal succeeds | CF-05, PUB-01 | I4-15b | Not run |
| AT-56.38 | C (CF-05) | ACC, a risk/issue created before its organisation risk/issue field became required, with no value | The owner corrects its title with a reason | The correction succeeds | CF-05, PUB-01, DEC-62.2 | I4-15b | Not run |
| AT-56.39 | C (CF-05) | ACC, a risk/issue created before its organisation risk/issue field became required, with no value | The owner withdraws it with a reason | The withdrawal succeeds | CF-05, PUB-01 | I4-15b | Not run |

### AT-57 Retire and restore

Parent: C. Index: 3 (projects, risks in 4, reports in 5). Increment 4 part: retire and restore on projects and risks/issues. Bullet 1, new reports, is Increment 5.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-57.14 | C (CF-09) | ACC, an organisation project field with stored values | An administrator retires the field, then reads the active project fields | The list does not hold the field | CF-09 | I4-15a | Not run |
| AT-57.15 | C (CF-09) | WEB, the project page after the retirement of an organisation project field | Opens the edit form | The form does not show the field | CF-09 | I4-16b | Not run |
| AT-57.16 | C (CF-09) | ACC, the same | Reads the stored values of the projects | The stored values are unchanged | CF-09 | I4-15b | Not run |
| AT-57.17 | C (CF-09) | ACC, the same | An administrator restores the field, then reads a project | The field shows again with the same value | CF-09 | I4-15b | Not run |
| AT-57.18 | C (CF-09) | ACC, a project custom field on risks/issues with stored values | The owner retires the field | The stored values of the risks/issues are unchanged | CF-09 | I4-15b | Not run |
| AT-57.19 | C (CF-09) | WEB, the risk/issue form after the retirement of a project custom field on risks/issues | Opens the form | The form does not show the field | CF-09 | I4-16b | Not run |
| AT-57.20 | C (CF-09) | ACC, the same | The owner restores the field, then reads a risk/issue | The field shows again with the same value | CF-09 | I4-15b | Not run |
| AT-57.21 | C (CF-09) | ACC, an organisation risk/issue field | Sends a delete request for the definition | The definition still exists | CF-09 | I4-15a | Not run |
| AT-57.22 | C (CF-09) | WEB, the risk/issue form after the retirement of an organisation risk/issue field | Opens the form | The form does not show the field | CF-09 | I4-16b | Not run |
| AT-57.23 | C (CF-09) | ACC, an organisation project field | Sends a delete request for the definition | The definition still exists | CF-09 | I4-15a | Not run |

### AT-58 Type changes and option removal mapping

Parent: C. Index: 3 (projects, risks in 4). Increment 4 part: type changes and option mapping on project and risk/issue fields.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-58.17 | C (CF-10) | ACC, an organisation project text field with values | An administrator converts it to long text | Every stored value stays the same | CF-10 | I4-15b | Not run |
| AT-58.18 | C (CF-10) | ACC, a project custom field on risks/issues of type single-select with values | The owner converts it to multi-select | Every stored value stays selected | CF-10 | I4-15b | Not run |
| AT-58.19 | C (CF-10) | ACC, an organisation project number field with values | An administrator converts it to text | Every stored value stays the same as text | CF-10 | I4-15b | Not run |
| AT-58.20 | C (CF-10) | ACC, an organisation risk/issue date field with values | An administrator converts it to text | Every stored value stays the same as text | CF-10 | I4-15b | Not run |
| AT-58.21 | C (CF-10) | ACC, an organisation project date field | An administrator converts it to number | The system rejects the change with a message that a new field is necessary | CF-10 | I4-15a | Not run |
| AT-58.22 | C (CF-10) | ACC, an organisation project single-select field with a used option | An administrator renames the option, then reads a project | The project shows the new label | CF-10 | I4-15b | Not run |
| AT-58.23 | C (CF-10) | ACC, the same | An administrator renames the option | The stored values do not change | CF-10 | I4-15b | Not run |
| AT-58.24 | C (CF-10) | ACC, a risk/issue single-select field with an option in use | Removes the option without a mapping | The system rejects the removal | CF-10 | I4-15b | Not run |
| AT-58.25 | C (CF-10) | WORKER, an organisation project single-select field, an option in use on several projects | Removes the option with a mapping, and reads the projects during the job | Each read shows all old values or all new values, never a mix | CF-10, R-027 | I4-15b | Not run |
| AT-58.26 | C (CF-10) | WORKER, the same | Removes the option with a mapping | Each changed project gets exactly one project history entry | CF-10, CF-12 | I4-15b | Not run |
| AT-58.27 | C (CF-10) | WORKER, a risk/issue single-select field, an option in use on several risks/issues | Removes the option with a mapping | Each changed risk/issue gets exactly one entry in its history | CF-10, CF-12 | I4-15b | Not run |
| AT-58.28 | C (CF-10) | WORKER, after the job of a project field | Reads the projects | No project holds the removed option | CF-10 | I4-15b | Not run |
| AT-58.29 | C (CF-10) | WORKER, after the job of a risk/issue field | Reads the risks/issues | No risk/issue holds the removed option | CF-10 | I4-15b | Not run |
| AT-58.30 | C (CF-10) | ACC, an organisation risk/issue text field with values | An administrator converts it to long text | Every stored value stays the same | CF-10 | I4-15b | Not run |
| AT-58.31 | C (CF-10) | ACC, an organisation project single-select field with values | An administrator converts it to multi-select | Every stored value stays selected | CF-10 | I4-15b | Not run |
| AT-58.32 | C (CF-10) | ACC, an organisation risk/issue number field with values | An administrator converts it to text | Every stored value stays the same as text | CF-10 | I4-15b | Not run |
| AT-58.33 | C (CF-10) | ACC, an organisation project date field with values | An administrator converts it to text | Every stored value stays the same as text | CF-10 | I4-15b | Not run |
| AT-58.34 | C (CF-10) | ACC, an organisation risk/issue date field | An administrator converts it to number | The system rejects the change with a message that a new field is necessary | CF-10 | I4-15b | Not run |
| AT-58.35 | C (CF-10) | ACC, an organisation risk/issue single-select field with a used option | An administrator renames the option, then reads a risk/issue | The risk/issue shows the new label | CF-10 | I4-15b | Not run |
| AT-58.36 | C (CF-10) | ACC, the same | An administrator renames the option | The stored values do not change | CF-10 | I4-15b | Not run |
| AT-58.37 | C (CF-10) | ACC, an organisation project single-select field with an option in use | Removes the option without a mapping | The system rejects the removal | CF-10 | I4-15b | Not run |

### AT-59 Definition limits

Parent: C. Index: 3 (projects, risks in 4). Increment 4 part: the limits of the project and risk/issue record types.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-59.8 | C (CF-11) | ACC, 50 active organisation project fields | An administrator creates the 51st | The system rejects it | CF-11 | I4-15a | Not run |
| AT-59.9 | C (CF-11) | ACC, 50 active organisation risk/issue fields | An administrator creates the 51st | The system rejects it | CF-11 | I4-15a | Not run |
| AT-59.10 | C (CF-11, DEC-62.9) | ACC, 50 active organisation task fields | An administrator creates an organisation project field | The field is created | CF-11, DEC-62.9 | I4-15a | Not run |
| AT-59.11 | C (CF-11, DEC-62.9) | ACC, a project with 20 active project custom fields on tasks and 10 on risks/issues | The owner creates a project custom field on risks/issues | The system rejects it | CF-11, DEC-62.9 | I4-15a | Not run |
| AT-59.12 | C (CF-11, DEC-62.9) | ACC, a project with 29 active project custom fields and one retired project custom field on risks/issues | The owner creates a project custom field on risks/issues | The field is created | CF-11, DEC-62.9 | I4-15a | Not run |
| AT-59.13 | C (CF-11, DEC-62.9) | ACC, a project with 30 active project custom fields and one retired project custom field on risks/issues | The owner creates a project custom field on risks/issues | The system rejects it | CF-11, DEC-62.9 | I4-15a | Not run |
| AT-59.14 | C (CF-11) | ACC, 49 active and one retired organisation risk/issue field | An administrator creates an organisation risk/issue field | The field is created | CF-11 | I4-15a | Not run |
| AT-59.15 | C (CF-11) | ACC, 50 active and one retired organisation project field | An administrator restores the retired field | The system rejects the restore | CF-11 | I4-15a | Not run |
| AT-59.16 | C (CF-11) | ACC, a risk/issue single-select field with 100 options | Adds the 101st option | The system rejects it | CF-11 | I4-15a | Not run |

### AT-60 Custom field activity and audit

Parent: C. Index: 3 (projects, risks in 4). Increment 4 part: value history of projects and risks/issues, and the definition audit of their fields.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-60.21 | C (CF-12) | ACC, the owner of a project with an organisation project text field | Changes the value | The project history gets one entry with the field key and the before and after values | CF-12, DEC-62.12 | I4-15b | Not run |
| AT-60.22 | C (CF-12) | ACC, the owner of a project with a risk/issue and a risk/issue text field | Changes the value of the risk/issue | The history of the risk/issue gets one entry with the before and after values | CF-12 | I4-15b | Not run |
| AT-60.23 | C (CF-12) | ACC, the same with a project long text field | Changes the long text value of the project | The project history gets an edit entry without the old text | CF-12 | I4-15b | Not run |
| AT-60.24 | C (CF-12) | ACC, the same with a risk/issue long text field | Changes the long text value of the risk/issue | The risk/issue history gets an edit entry without the old text | CF-12 | I4-15b | Not run |
| AT-60.25 | C (CF-12) | ACC, an administrator | Creates an organisation project field | The administrator audit gets an entry | CF-12, AC-23 | I4-15a | Not run |
| AT-60.26 | C (CF-12) | ACC, an administrator and an organisation risk/issue field | Changes its label | The administrator audit gets an entry | CF-12, AC-23 | I4-15a | Not run |
| AT-60.27 | C (CF-12) | ACC, the owner of P1 and a project custom field on risks/issues | Retires the field | The administrator audit gets an entry | CF-12, AC-24 | I4-15a | Not run |
| AT-60.28 | C (CF-12) | ACC, the same retired field | The owner restores the field | The administrator audit gets an entry | CF-12, AC-24 | I4-15a | Not run |
| AT-60.29 | C (CF-12, CF-14) | ACC, an administrator and a project custom field on risks/issues | Promotes it to an organisation risk/issue field | The administrator audit gets an entry | CF-12, CF-14 | I4-15a | Not run |
| AT-60.30 | C (CF-12) | ACC, an administrator | Creates an organisation risk/issue field, changes its label, retires it and restores it | The administrator audit gets one entry for each change | CF-12 | I4-15a | Not run |
| AT-60.31 | C (CF-12) | ACC, an administrator and an organisation project field | Changes its label, retires it and restores it | The administrator audit gets one entry for each change | CF-12 | I4-15a | Not run |

## 7. Real-time parents (06, sections 5.11 and 5.14)

### AT-62 Live board propagation and drag

Parent: C. Index: 2 (team board in 3, project page and archive in 4). Increment 4 part: the project page and the archive. A writes, and B watches.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-62.38 | C (RT-01, RT-02) | LIVE and WEB, B (a Portfolio viewer) has the project page open | A (the owner) changes the project status | The page of B shows the new status without a manual refresh | RT-01, RT-02 | I4-03 | Not run |
| AT-62.39 | C (RT-01, RT-02) | LIVE and WEB, B (a Portfolio viewer) has the project page open | A publishes a progress update | The page of B shows the new update without a manual refresh | RT-01, RT-02 | I4-05 | Not run |
| AT-62.40 | C (RT-01, RT-02) | LIVE and WEB, B (a Portfolio viewer) has the project page open | A creates a risk/issue | The register on the page of B shows it without a manual refresh | RT-01, RT-02 | I4-07 | Not run |
| AT-62.41 | C (RT-01, RT-02) | LIVE and WEB, B (a Portfolio viewer) has the project page open | A changes the RAG rating | The page of B shows the new rating without a manual refresh | RT-01, RT-02, PR-05 | I4-04 | Not run |
| AT-62.42 | C (RT-02) | LIVE and WEB, B (a Portfolio viewer) has the project page open | A Contributor moves a task to Done | The counts on the page of B change in place | RT-02, D-03.C | I4-03 | Not run |
| AT-62.43 | C (DEC-29, AC-27 rule 6) | LIVE, B on the project page | A changes the project status | The frame that B receives holds only identifiers and a change type | AC-27 rule 6, DEC-29 | I4-03 | Not run |
| AT-62.44 | C (RT-02) | WEB, B on the project page with a stubbed live connection | Reads the connection indicator | The indicator shows Live | RT-02 | I4-03 | Not run |
| AT-62.45 | C (RT-01, RT-02) | LIVE and WEB, B has the project board open | A archives a task of the board | The card leaves the board of B without a manual refresh | RT-01, RT-02, DEC-29.1 | I4-12a | Not run |
| AT-62.46 | C (RT-01, RT-02) | LIVE and WEB, B has the Platform team board open | A archives a Platform task | The card leaves the team board of B without a manual refresh | RT-01, RT-02, DEC-29.1 | I4-12a | Not run |
| AT-62.47 | C (RT-02) | LIVE and WEB, B has the project board open | A archives a task in To Do | The To Do count of B changes in place | RT-02 | I4-12a | Not run |
| AT-62.48 | C (RT-01, RT-02) | LIVE and WEB, B has the page of a task open | A archives the task | The page of B shows the task as archived without a manual refresh | RT-01, RT-02 | I4-12a | Not run |
| AT-62.49 | P (spec 147, DEC-62.18) | LIVE and WEB, B has the project board open | A restores an archived task of the project | The card shows at the bottom of its column on the board of B | RT-02, KX-04, DEC-62.8 | I4-12a | Not run |
| AT-62.50 | C (RT-01, RT-02, DEC-62.8) | LIVE and WEB, B has the project board open | A archives the project | Every card leaves the board of B without a manual refresh | RT-01, RT-02, DEC-29.1, DEC-62.8 | I4-12b | Not run |
| AT-62.51 | C (RT-01, RT-02, DEC-62.8) | LIVE and WEB, B has the Platform team board open with cards of the project | A archives the project | The cards of the project leave the team board of B | RT-01, RT-02, DEC-62.8 | I4-12b | Not run |
| AT-62.52 | C (DEC-62.8) | LIVE and WEB, B has the board of an archived project open | A restores the project | The cards return to the board of B without a manual refresh | RT-02, DEC-62.8 | I4-12b | Not run |
| AT-62.53 | C (DEC-29, AC-27 rule 6) | LIVE, B has the project board open | A archives the project | Each frame that B receives holds only identifiers and a change type | AC-27 rule 6, DEC-29 | I4-12b | Not run |

### AT-130 Live-update metric

Parent: C. Index: 2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7). Increment 4 part: the project page sample (DEC-50.3).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-130.12 | C (live-update metric) | The sample of AT-130.1 | Reads the change types of the sample | The sample holds project page changes | 04 live update delivery row, DEC-50.3 | I4-17 | Not run |

## 8. RAG and display ID parents (06, sections 5.13 and 5.14)

### AT-93 RAG set, history and reason rules

Parent: C. Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-93.1 | C (DEC-62.11, PR-02) | ACC, a Contributor | Creates a project without a RAG rating | The RAG rating of the project is Not rated | PR-02, DEC-62.11 | I4-04 | Not run |
| AT-93.2 | C (PR-05) | ACC, the owner of a project | Sets Amber with a reason | The project shows Amber | PR-05 | I4-04 | Not run |
| AT-93.3 | C (PR-05) | ACC, the owner of a project | Sets Amber with a reason | The project shows the reason | PR-05 | I4-04 | Not run |
| AT-93.4 | C (PR-05) | ACC, the owner of a project | Sets Amber with a reason | The project shows who set the rating | PR-05 | I4-04 | Not run |
| AT-93.5 | C (PR-05) | ACC, the owner of a project | Sets Amber with a reason | The project shows when the rating was set | PR-05 | I4-04 | Not run |
| AT-93.6 | C (PR-02) | ACC, the owner of a project | Sets Amber without a reason | The system rejects the request | PR-02, PR-05 | I4-04 | Not run |
| AT-93.7 | C (PR-02) | ACC, the owner of a project | Sets Amber with a blank reason | The system rejects the request | PR-02, PR-05 | I4-04 | Not run |
| AT-93.8 | C (DEC-62.11, PR-02) | ACC, the owner of a project | Sets Amber with a reason of 500 characters | The change succeeds | PR-02, DEC-62.11 | I4-04 | Not run |
| AT-93.9 | C (DEC-62.11, PR-02) | ACC, the owner of a project | Sets Amber with a reason of 501 characters | The system rejects the request | PR-02, DEC-62.11 | I4-04 | Not run |
| AT-93.10 | C (DEC-62.11, PR-02) | ACC, a project rated Green | The owner sets Amber with a reason of 501 characters | The rating stays Green | PR-02, DEC-62.11 | I4-04 | Not run |
| AT-93.11 | C (DEC-62.11, PR-02) | ACC, a project rated Green | The owner sets Amber with a reason of 501 characters | The history does not change | PR-02, DEC-62.11 | I4-04 | Not run |
| AT-93.12 | C (PR-05) | ACC, a project rated Green | The owner sets Red with a reason | The project history gets one new entry with the value, the reason, the actor and the time | PR-05 | I4-04 | Not run |
| AT-93.13 | C (PR-05) | ACC, a project with two RAG entries | The owner sets a third rating | The two earlier entries are unchanged | PR-05 | I4-04 | Not run |
| AT-93.14 | C (PR-05) | ACC, the same | The owner reads the project and its history | The latest history entry equals the current rating | PR-05 | I4-04 | Not run |
| AT-93.15 | C (PR-05) | ACC, the owner of a project | Changes the RAG rating | The lifecycle status does not change | PR-05 | I4-04 | Not run |
| AT-93.16 | C (PR-05) | ACC, the owner of a project | Changes the RAG rating | The priority does not change | PR-05 | I4-04 | Not run |
| AT-93.17 | C (PR-05) | ACC, the owner of a project | Changes the RAG rating | The start date and the target date do not change | PR-05 | I4-04 | Not run |
| AT-93.18 | C (PR-05) | ACC, a rated project with tasks | A Contributor moves every task to Done | The RAG rating does not change | PR-05 | I4-04 | Not run |
| AT-93.19 | C (PR-05, DEC-27) | ACC, a rated project | The owner changes the status to Completed | The project keeps its RAG rating | PR-05, DEC-27 | I4-04 | Not run |
| AT-93.20 | C (PR-05, DEC-27) | ACC, a rated Completed project | The owner changes the RAG rating with a reason | The change succeeds | PR-05, AC-10 note 5 | I4-04 | Not run |
| AT-93.21 | C (PR-05, DEC-27) | ACC, a rated Cancelled project | The owner changes the RAG rating with a reason | The change succeeds | PR-05, AC-10 note 5 | I4-04 | Not run |
| AT-93.22 | C (PR-05, DEC-27) | ACC, an archived rated project | The owner sets a RAG rating directly | The system rejects the request | PR-05, DEC-27, LIF-03 | I4-04 | Not run |
| AT-93.23 | C (PR-05, DEC-27) | ACC, the same | An administrator sets a RAG rating directly | The system rejects the request | PR-05, DEC-27, LIF-03 | I4-04 | Not run |
| AT-93.24 | C (PR-05, DEC-27) | ACC, the same | The owner and an administrator each try a change | The rating does not change | PR-05, DEC-27 | I4-04 | Not run |
| AT-93.25 | C (PR-05, DEC-27) | ACC, the same | The owner and an administrator each try a change | The history does not change | PR-05, DEC-27 | I4-04 | Not run |
| AT-93.26 | C (PR-05, DEC-27) | WEB, the owner on the page of an archived project | Reads the RAG section | The section offers no RAG control | PR-05, DEC-27 | I4-04 | Not run |
| AT-93.27 | C (PR-05, DEC-27) | ACC, an archived rated project | The owner restores the project, then changes the rating with a reason | The change succeeds | PR-05, DEC-27, LIF-02 | I4-12c | Not run |
| AT-93.28 | C (DEC-27) | ACC, a project rated Red | The owner returns it to Not rated with a reason | The project shows Not rated | PR-05, DEC-27 | I4-04 | Not run |
| AT-93.29 | C (DEC-27) | ACC, the same | The owner returns it to Not rated with a reason | A new history entry holds Not rated, the reason, the actor and the time | PR-05, DEC-27 | I4-04 | Not run |
| AT-93.30 | C (DEC-27) | ACC, a project rated Red | The owner returns it to Not rated without a reason | The system rejects the request | PR-05, DEC-27 | I4-04 | Not run |
| AT-93.31 | C (PR-05) | WEB, a project page answer with the rating Amber | Opens the project page | The rating shows the text "Amber" | PR-05 | I4-04 | Not run |
| AT-93.32 | C (PR-05) | MANUAL, a project rated Red, one rated Amber, one rated Green and one Not rated | David opens each project page | Each rating shows its text and a colour together | PR-05 | Manual: start the dev stack on the I4-17 fixture data (planned). Sign in as the dev-seed administrator. Open the project page of a Red, an Amber, a Green and a Not rated project. Record for each that the badge shows the rating text and a colour together. Record pass or fail, the commit and the browser version | Not run |
| AT-93.33 | C (PR-02, PR-05) | ACC, a Contributor | Creates a project with the rating Amber and a reason | The project has the rating Amber | PR-02, PR-05, DEC-22 | I4-04 | Not run |
| AT-93.34 | C (PR-02, PR-05) | ACC, a Contributor | Creates a project with the rating Amber and no reason | The request is refused | PR-02, PR-05, DEC-22 | I4-04 | Not run |
| AT-93.35 | C (PR-02, PR-05) | ACC, a Contributor | Creates a project with the rating Amber and no reason | No project is created | PR-02, PR-05, DEC-22 | I4-04 | Not run |

### AT-98 Display IDs

Parent: C. Index: 2 (risks/issues in 4). Increment 4 part: the risk/issue display IDs (bullet 5).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-98.16 | C (DEC-27, KX-02) | ACC, the owner of a project | Creates a risk/issue | The risk/issue has a display ID with the prefix `RI-` | KX-02, DEC-27 | I4-07 | Not run |
| AT-98.17 | C (DEC-27, KX-02) | ACC, the same | Creates two risks/issues in two projects | The two display IDs differ | KX-02, DEC-27 | I4-07 | Not run |
| AT-98.18 | C (DEC-27, KX-02) | ACC, a risk/issue with a known display ID | The owner changes its status and its kind | The display ID does not change | KX-02, DEC-27 | I4-07 | Not run |
| AT-98.19 | C (DEC-27, KX-02) | ACC, the same | The owner corrects its title with a reason | The display ID does not change | KX-02, DEC-27, PUB-01 | I4-07 | Not run |
| AT-98.20 | C (DEC-27, KX-02) | WEB, a register answer with two risks/issues | Opens the register | Each row shows its `RI-` display ID | KX-02 | I4-08 | Not run |
| AT-98.21 | C (DEC-27, KX-02) | WEB, the detail of a risk/issue | Opens the detail | The detail shows the `RI-` display ID | KX-02 | I4-08 | Not run |

### AT-137 Display-ID lookup and CSV identifier

Parent: C / P. Index: 2 (CSV in 6). Increment 4 part: AT-137.12 (DEC-54.1), with the risk/issue absence of bullet 3.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-137.12 | C (FND-01) | ACC, a risk/issue display ID | Searches for an `RI-` term | No risk/issue is in the results | FND-01, DEC-54.1 | I4-07 | Not run |
| AT-137.14 | C (FND-01) | ACC, a readable risk/issue with a unique title word | Searches for that word | No risk/issue is in the results | FND-01 | I4-07 | Not run |

## 9. Access parents (03-access-control, section 5)

### AT-14 Restricted project grants

Parent: C. Index: 1 (grant management in 4). Increment 4 part: grant management.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-14.1 | C (AT-14, AC-03, AC-12) | ACC, a restricted project, its owner and a Contributor without access | The owner adds a user grant for the Contributor, then the Contributor reads the project | The read succeeds | AC-03, AC-12 | I4-09b | Not run |
| AT-14.2 | C (AT-14, AC-03, AC-12) | ACC, a restricted project, its owner and a team without access | The owner adds a team grant, then a member of the team reads the project | The read succeeds | AC-03, AC-12 | I4-09b | Not run |
| AT-14.3 | C (AT-14, AC-12) | ACC, a restricted project and an administrator without a grant to it | The administrator adds a user grant | The grant exists | AC-12 | I4-09b | Not run |
| AT-14.4 | C (AT-14, AC-12) | ACC, a restricted project with a user grant, and an administrator without a grant to it | The administrator removes the grant, then the former grantee reads the project | The read gets the answer for a missing project | AC-12, AC-04 | I4-09b | Not run |
| AT-14.5 | C (AT-14, AC-12) | ACC, a restricted project with a user grant and a team grant, owned by an administrator | The administrator reads the project | The answer lists both grants | AC-12 | `api/tests/test_projects_api.py::test_grant_list` (I4-09b reruns it) | Not run |
| AT-14.6 | C (AC-12) | ACC, a restricted project and a non-owner Contributor with a grant to it | Adds a user grant directly | The request is denied | AC-12 | I4-09b | Not run |
| AT-14.7 | C (AC-12) | ACC, a restricted project, the same | Adds a user grant directly | No grant is added | AC-12 | I4-09b | Not run |
| AT-14.8 | P (spec 147, DEC-62.18) | ACC, a restricted project, its owner and a retired team | Adds a team grant for the retired team | The request is refused | DEC-32.1, AC-03 | I4-09b | Not run |
| AT-14.9 | P (spec 147, DEC-62.18) | ACC, a restricted project, its owner and a retired team | Adds a team grant for the retired team | No grant is added | DEC-32.1, AC-03 | I4-09b | Not run |
| AT-14.10 | P (spec 147, DEC-62.18) | ACC, a restricted project, its owner and a suspended user | Adds a user grant for the suspended user | The request is refused | AC-03, AC-12 | I4-09b | Not run |
| AT-14.11 | P (spec 147, DEC-62.18) | ACC, a restricted project, its owner and a suspended user | Adds a user grant for the suspended user | No grant is added | AC-03, AC-12 | I4-09b | Not run |
| AT-14.12 | P (spec 147, DEC-62.18) | ACC, a restricted project with a user grant for a Contributor | The owner adds the same grant again | The request is refused | AC-03 | I4-09b | Not run |
| AT-14.13 | P (spec 147, DEC-62.18) | ACC, a restricted project with a user grant for a Contributor | The owner adds the same grant again | The grants do not change | AC-03 | I4-09b | Not run |
| AT-14.14 | C (AC-25 rule 20) | ACC, a restricted project and its owner | Adds a user grant | The disclosure revision increments | AC-25 rule 20 | I4-09b | Not run |
| AT-14.15 | C (AC-25 rule 20) | ACC, a restricted project with a user grant, and its owner | Removes the user grant | The disclosure revision increments | AC-25 rule 20 | I4-09b | Not run |
| AT-14.16 | C (AC-25 rule 20, DEC-62.4) | ACC, an organisation project and its owner | Changes the visibility to restricted | The disclosure revision increments | AC-25 rule 20, AC-03, DEC-62.4 | I4-09b | Not run |
| AT-14.17 | P (spec 147, DEC-62.18) | ACC, a restricted project and its owner | Removes a user grant | The administrator audit gets an entry | OPS-03, DEC-28.5 | I4-09b | Not run |
| AT-14.18 | C (AC-12) | WEB, the owner on the page of a restricted project | Opens the access section | The section lists the grants | AC-12 | I4-11 | Not run |
| AT-14.19 | C (AC-12) | WEB, the owner on the page of a restricted project | Opens the access section | The section offers the add and remove controls | AC-12 | I4-11 | Not run |
| AT-14.20 | C (AC-12) | WEB, a non-owner Contributor on the page of a restricted project | Reads the page | The page has no access section | AC-12, AC-02 | I4-11 | Not run |
| AT-14.21 | C (AT-14, AC-12) | ACC, a restricted project with a user grant and a team grant. An administrator is not its owner and has no grant to it | The administrator reads the grant list of the project | The answer lists both grants | AC-12, AC-02 | I4-09b | Not run |
| AT-14.22 | C (AT-14, AC-12) | ACC, a restricted project with a team grant, its owner and a member of the team whose only route is that grant | The owner removes the team grant, then the member reads the project | The read gets the answer for a missing project | AC-03, AC-12, AC-04 | I4-09b | Not run |
| AT-14.23 | C (AC-12) | ACC, a restricted project with a user grant, and a non-owner Contributor with a grant to it | Removes the user grant directly | The request is denied | AC-12 | I4-09b | Not run |
| AT-14.24 | C (AC-12) | ACC, a restricted project with a user grant, and a non-owner Contributor with a grant to it | Removes the user grant directly | The grant remains | AC-12 | I4-09b | Not run |
| AT-14.25 | C (AC-25 rule 20) | ACC, a restricted project and its owner | Adds a team grant | The disclosure revision increments | AC-25 rule 20 | I4-09b | Not run |
| AT-14.26 | C (AC-25 rule 20) | ACC, a restricted project with a team grant, and its owner | Removes the team grant | The disclosure revision increments | AC-25 rule 20 | I4-09b | Not run |
| AT-14.27 | C (AC-25 rule 20, DEC-62.4) | ACC, a restricted project and its owner | Changes the visibility to organisation-visible | The disclosure revision increments | AC-25 rule 20, AC-03, DEC-62.4 | I4-09b | Not run |

### AT-19 Owner transfer

Parent: C (DEC-62.3). Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-19.1 | C (AT-19, D-02, DEC-62.3) | ACC, the owner of a project and an active Contributor who can read it | Transfers the ownership to the Contributor | The Contributor is the owner | D-02, AC-12, DEC-62.3 | I4-10 | Not run |
| AT-19.2 | C (AT-19, D-02) | ACC, after the transfer | The new owner sets the RAG rating with a reason | The change succeeds | D-02, AC-10 | I4-10 | Not run |
| AT-19.3 | C (AT-19, D-02) | ACC, after the transfer | The new owner adds a user grant | The grant exists | D-02, AC-12 | I4-10 | Not run |
| AT-19.4 | C (AT-19, D-02) | ACC, after the transfer, the former owner is a Contributor | The former owner sets the RAG rating directly | The request is denied | D-02, AC-10 | I4-10 | Not run |
| AT-19.5 | C (AT-19, D-02) | ACC, the same | The former owner edits the target date directly | The request is denied | D-02, AC-10 | I4-10 | Not run |
| AT-19.6 | C (AT-19, DEC-62.3) | ACC, a restricted project whose former owner has no grant and no team grant | The former owner reads the project after the transfer | The read gets the answer for a missing project | D-02, AC-04, DEC-62.3 | I4-10 | Not run |
| AT-19.7 | C (AT-19, DEC-62.3) | ACC, a restricted project whose former owner is a member of a granted team | The former owner reads the project after the transfer | The read succeeds | D-02, AC-04, DEC-62.3 | I4-10 | Not run |
| AT-19.8 | C (DEC-62.3) | ACC, a restricted project | The owner transfers the ownership | No grant is added for the former owner | D-02, DEC-62.3 | I4-10 | Not run |
| AT-19.9 | C (AC-12) | ACC, an administrator and a project of another owner | Transfers the ownership to an active Contributor | The Contributor is the owner | AC-12 | I4-10 | Not run |
| AT-19.10 | C (D-02, DEC-62.3) | ACC, the owner and a Portfolio viewer who can read the project | Transfers the ownership to the viewer | The request is refused | D-02, DEC-62.3 | I4-10 | Not run |
| AT-19.11 | C (D-02, DEC-62.3) | ACC, the owner and a Portfolio viewer who can read the project | Transfers the ownership to the viewer | The owner does not change | D-02, DEC-62.3 | I4-10 | Not run |
| AT-19.12 | C (D-02, DEC-62.3) | ACC, the owner and a suspended Contributor | Transfers the ownership to the suspended user | The request is refused | D-02, DEC-62.3 | I4-10 | Not run |
| AT-19.13 | C (D-02, DEC-62.3) | ACC, the owner and a suspended Contributor | Transfers the ownership to the suspended user | The owner does not change | D-02, DEC-62.3 | I4-10 | Not run |
| AT-19.14 | C (AC-12) | ACC, a non-owner Contributor with access to the project | Transfers the ownership to itself directly | The request is denied | AC-12 | I4-10 | Not run |
| AT-19.15 | C (AC-12) | ACC, a non-owner Contributor with access to the project | Transfers the ownership to itself directly | The owner does not change | AC-12 | I4-10 | Not run |
| AT-19.16 | P (spec 147, DEC-62.18) | ACC, the owner | Transfers the ownership to the current owner | The request is refused | AC-12 | I4-10 | Not run |
| AT-19.17 | P (spec 147, DEC-62.18) | ACC, the owner | Transfers the ownership to the current owner | The disclosure revision does not change | AC-12 | I4-10 | Not run |
| AT-19.18 | C (AC-25 rule 20) | ACC, the owner | Transfers the ownership | The disclosure revision increments | AC-25 rule 20 | I4-10 | Not run |
| AT-19.19 | P (spec 147, DEC-62.18) | ACC, the owner | Transfers the ownership | The administrator audit gets an entry | OPS-03, DEC-28.5 | I4-10 | Not run |
| AT-19.20 | P (spec 147, DEC-62.18) | WEB, the owner of a restricted project in the access section | Starts an owner transfer | The confirmation states that the former owner loses access without another route | D-02, DEC-62.3 | I4-11 | Not run |
| AT-19.21 | C (AT-19) | WEB, the same | Confirms the transfer | The page shows the new owner | D-02, AC-12 | I4-11 | Not run |
| AT-19.22 | C (AT-19, D-02, DEC-62.3) | ACC, the owner of a project and an active administrator | Transfers the ownership to the administrator | The administrator is the owner | D-02, AC-12, DEC-62.3 | I4-10 | Not run |
| AT-19.23 | C (AT-19, D-02) | ACC, after the transfer to the administrator, the former owner is a Contributor | The former owner sets the RAG rating directly | The request is denied | D-02, AC-10 | I4-10 | Not run |
| AT-19.24 | C (AT-19, AC-10) | ACC, an administrator who owns a project, and an active Contributor | Transfers the ownership to the Contributor, then sets the RAG rating with a reason | The change succeeds | D-02, AC-10, AC-12 | I4-10 | Not run |
| AT-19.25 | C (AT-19, D-02) | ACC, after a transfer, the former owner is a Contributor, and the project has a published update | The former owner corrects the update with a reason directly | The request is denied | D-02, AC-10, AC-20 | I4-10 | Not run |
| AT-19.26 | C (AT-19, D-02) | ACC, after a transfer, the former owner is a Contributor, and the project has a risk/issue | The former owner withdraws the risk/issue with a reason directly | The request is denied | D-02, AC-11, AC-20 | I4-10 | Not run |

### AT-24 Local permission changes and suspension

Parent: C / P. Index: 1 (membership and role changes and suspension in 2, grant change in 4). Increment 4 part: the grant change.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-24.10 | C (AC-04) | ACC, a restricted project and a signed-in Contributor without access | The owner adds a user grant. The Contributor reads the project in the same session | The read succeeds | AC-04 | I4-09b | Not run |
| AT-24.11 | C (AC-04) | ACC, a restricted project and a signed-in Contributor whose only route is a user grant | The owner removes the grant. The Contributor reads a task of the project in the same session | The read gets the answer for a missing task | AC-04, POL-01 | I4-09b | Not run |
| AT-24.12 | P (spec 147 section d, DEC-62.18) | ACC, an organisation project and a signed-in Contributor without a grant | The owner changes the visibility to restricted. The Contributor reads the project | The read gets the answer for a missing project | AC-03, AC-04, DEC-62.4 | I4-09b | Not run |
| AT-24.13 | P (spec 147 section d, DEC-62.18) | ACC, a restricted project and a signed-in Contributor without a grant | The owner changes the visibility to organisation. The Contributor reads the project | The read succeeds | AC-03, AC-04, DEC-62.4 | I4-09b | Not run |
| AT-24.14 | C (AC-04) | ACC, a restricted project and a Contributor who is an assignee of a task and whose only route is a user grant | The owner removes the grant. The Contributor reads the task | The read gets the answer for a missing task | AC-04 | I4-09b | Not run |
| AT-24.15 | C (AC-04) | ACC, a restricted project and a signed-in member of a team whose only route is a team grant | The owner removes the team grant. The member reads a task of the project in the same session | The read gets the answer for a missing task | AC-04, POL-01 | I4-09b | Not run |

### AT-38 Viewer is read-only

Parent: C. Index: 1 (write attempts and task read in 2, comments in 3, archive, progress updates and risks/issues in 4). Increment 4 part: the overview, progress updates, risks/issues and archive.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-38.17 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Reads the project detail | The read succeeds with the standard fields and the task counts | AC-02, PR-03 | `api/tests/test_projects_api.py::test_viewer_reads_project_detail` (I4-02 reruns it) | Not run |
| AT-38.18 | C (AC-02) | WEB, a Portfolio viewer on the project list | Activates a project row | The project page opens | AC-02, DEC-62.1 | I4-02 | Not run |
| AT-38.19 | C (AC-02) | ACC, a Portfolio viewer who can read the project with two updates | Reads the update list | The list holds both updates | AC-02 | I4-05 | Not run |
| AT-38.20 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk and an issue | Reads the register | The register holds both | AC-02 | I4-07 | Not run |
| AT-38.21 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk/issue | Reads the risk/issue | The read succeeds | AC-02 | I4-07 | Not run |
| AT-38.22 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Sends a project edit directly | The request is denied | AC-02, AC-10 | I4-01 | Not run |
| AT-38.23 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Sends a project edit directly | The project does not change | AC-02, AC-10 | I4-01 | Not run |
| AT-38.24 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Publishes a progress update directly | The request is denied | AC-02, AC-10 | I4-05 | Not run |
| AT-38.25 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Publishes a progress update directly | No update is stored | AC-02 | I4-05 | Not run |
| AT-38.26 | C (AC-02) | ACC, a Portfolio viewer who can read the project with an update | Corrects the update directly | The request is denied | AC-02, PUB-01 | I4-05 | Not run |
| AT-38.27 | C (AC-02) | ACC, a Portfolio viewer who can read the project with an update | Corrects the update directly | The body does not change | AC-02, PUB-01 | I4-05 | Not run |
| AT-38.28 | C (AC-02) | ACC, a Portfolio viewer who can read the project with an update | Withdraws the update directly | The request is denied | AC-02, PUB-01 | I4-05 | Not run |
| AT-38.29 | C (AC-02) | ACC, a Portfolio viewer who can read the project with an update | Withdraws the update directly | The update stays published | AC-02, PUB-01 | I4-05 | Not run |
| AT-38.30 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Creates a risk/issue directly | The request is denied | AC-02, AC-11 | I4-07 | Not run |
| AT-38.31 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Creates a risk/issue directly | No risk/issue is stored | AC-02 | I4-07 | Not run |
| AT-38.32 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk/issue | Changes its status directly | The request is denied | AC-02, AC-11 | I4-07 | Not run |
| AT-38.33 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk/issue | Changes its status directly | The status does not change | AC-02, AC-11 | I4-07 | Not run |
| AT-38.34 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk/issue | Withdraws it directly | The request is denied | AC-02, PUB-01 | I4-07 | Not run |
| AT-38.35 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk/issue | Withdraws it directly | The risk/issue stays in the register | AC-02, PUB-01 | I4-07 | Not run |
| AT-38.36 | C (AC-02) | ACC, a Portfolio viewer who knows the ID of a task | Archives the task directly | The request gets the answer for a missing task | AC-02, AC-14, POL-01 | I4-12a | Not run |
| AT-38.37 | C (AC-02) | ACC, the same | Archives the task directly | The task is not archived | AC-02, AC-14 | I4-12a | Not run |
| AT-38.38 | C (AC-02) | ACC, a Portfolio viewer who knows the ID of an archived task | Restores the task directly | The request gets the answer for a missing task | AC-02, AC-14, POL-01 | I4-12a | Not run |
| AT-38.39 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Archives the project directly | The request is denied | AC-02, AC-13 | I4-12b | Not run |
| AT-38.40 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Archives the project directly | The project is not archived | AC-02, AC-13 | I4-12b | Not run |
| AT-38.41 | C (AC-02) | ACC, a Portfolio viewer who can read an archived project | Restores the project directly | The request is denied | AC-02, AC-13 | I4-12b | Not run |
| AT-38.42 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Adds a user grant directly | The request is denied | AC-02, AC-12 | I4-09b | Not run |
| AT-38.43 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Adds a user grant directly | No grant is added | AC-02, AC-12 | I4-09b | Not run |
| AT-38.44 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Transfers the ownership to itself directly | The request is denied | AC-02, AC-12 | I4-10 | Not run |
| AT-38.45 | C (AC-02) | ACC, a Portfolio viewer who can read the project | Transfers the ownership to itself directly | The owner does not change | AC-02, AC-12 | I4-10 | Not run |
| AT-38.46 | C (AC-02) | WEB, a Portfolio viewer on the project page | Reads the standard fields section | The section offers no edit control | AC-02 | I4-02 | Not run |
| AT-38.47 | C (AC-02) | WEB, the same | Reads the updates section | The section offers no publish, correct or withdraw control | AC-02 | I4-06 | Not run |
| AT-38.48 | C (AC-02) | WEB, the same | Reads the register | The register offers no create, edit or withdraw control | AC-02 | I4-08 | Not run |
| AT-38.49 | C (AC-02) | ACC, a Portfolio viewer who can read an archived project | Restores the project directly | The project stays archived | AC-02, AC-13 | I4-12b | Not run |
| AT-38.50 | C (AC-02, AC-12) | ACC, a Portfolio viewer who can read an organisation project | Changes the visibility to restricted directly | The request is denied | AC-02, AC-12, DEC-62.4 | I4-09b | Not run |
| AT-38.51 | C (AC-02, AC-12) | ACC, the same | Changes the visibility to restricted directly | The visibility does not change | AC-02, AC-12, DEC-62.4 | I4-09b | Not run |
| AT-38.52 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk/issue | Changes its title with a reason directly | The request is denied | AC-02, AC-11, DEC-62.2 | I4-07 | Not run |
| AT-38.53 | C (AC-02) | ACC, a Portfolio viewer who can read the project with a risk/issue | Changes its title with a reason directly | The title does not change | AC-02, AC-11, DEC-62.2 | I4-07 | Not run |
| AT-38.54 | C (AC-02, AC-20) | ACC, a Portfolio viewer who can read the project with a withdrawn update | Restores the update directly | The request is denied | AC-02, AC-20 | I4-05 | Not run |
| AT-38.55 | C (AC-02, AC-20) | ACC, a Portfolio viewer who can read the project with a withdrawn update | Restores the update directly | The update stays withdrawn | AC-02, AC-20 | I4-05 | Not run |
| AT-38.56 | C (AC-02, AC-12) | ACC, a Portfolio viewer who can read the project with a user grant | Removes the grant directly | The request is denied | AC-02, AC-12 | I4-09b | Not run |
| AT-38.57 | C (AC-02, AC-12) | ACC, a Portfolio viewer who can read the project with a user grant | Removes the grant directly | The grant remains | AC-02, AC-12 | I4-09b | Not run |
| AT-38.58 | C (AC-02, AC-20) | ACC, a Portfolio viewer who can read the project with a withdrawn risk/issue | Restores the risk/issue directly | The request is denied | AC-02, AC-20 | I4-07 | Not run |
| AT-38.59 | C (AC-02, AC-20) | ACC, a Portfolio viewer who can read the project with a withdrawn risk/issue | Restores the risk/issue directly | The risk/issue stays withdrawn | AC-02, AC-20 | I4-07 | Not run |
| AT-38.60 | C (AC-02, AC-20) | ACC, a Portfolio viewer who can read the project with an update that the owner corrected | Reads the revisions of the update directly | The request is denied | AC-02, AC-20 | I4-05 | Not run |
| AT-38.61 | C (AC-02, AC-25) | ACC, a Portfolio viewer who can read the project and an organisation project field | Sets the value of the field on the project directly | The request is denied | AC-02, AC-25, AC-10 | I4-15b | Not run |
| AT-38.62 | C (AC-02, AC-25) | ACC, a Portfolio viewer who can read the project and an organisation project field | Sets the value of the field on the project directly | The value does not change | AC-02, AC-25, AC-10 | I4-15b | Not run |
| AT-38.63 | C (AC-02, AC-25) | ACC, a Portfolio viewer who can read the project, a risk/issue and an organisation risk/issue field | Sets the value of the field on the risk/issue directly | The request is denied | AC-02, AC-25, AC-11 | I4-15b | Not run |
| AT-38.64 | C (AC-02, AC-25) | ACC, a Portfolio viewer who can read the project, a risk/issue and an organisation risk/issue field | Sets the value of the field on the risk/issue directly | The value does not change | AC-02, AC-25, AC-11 | I4-15b | Not run |

### AT-39 Grants do not confer Contributor

Parent: C / P. Index: 1 (membership and downgrade in 2, ownership transfer and historical references in 4). Increment 4 part: the ownership transfer (C, DEC-62.3) and the historical references (P).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-39.6 | C (DEC-62.3, D-02) | ACC, a restricted project whose owner also has a user grant | The owner transfers the ownership, then reads the project | The read succeeds through the grant | D-02, DEC-62.3 | I4-10 | Not run |
| AT-39.7 | C (DEC-62.3, AC-01) | ACC, the owner, a Contributor | Transfers the ownership | The role of the former owner stays Contributor | AC-01, D-02, DEC-62.3 | I4-10 | Not run |
| AT-39.8 | P (AT-39, D-02 historical references) | ACC, an update that the former owner published | A reader reads the update list after the transfer | The update still names the former owner as its author | D-02, AC-10 | I4-10 | Not run |
| AT-39.9 | P (AT-39, D-02 historical references) | ACC, a RAG entry that the former owner set | The new owner reads the project history | The entry still names the former owner as its actor | D-02, PR-05 | I4-10 | Not run |
| AT-39.10 | C (AC-10) | ACC, an update that the former owner published | The new owner corrects it with a reason | The correction succeeds | AC-10, PUB-01 | I4-10 | Not run |

### AT-70 Organisation custom field administration

Parent: C. Index: 3 (projects, risks in 4). Increment 4 part: the project and risk/issue record types, with `show_on_cards` refused for them (CF-06). Each denial case names the three users of AT-70, and each user gets the same outcome.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-70.11 | C (AC-23) | ACC, an active and a retired organisation project field | A Contributor, a project owner and a Portfolio viewer each send requests directly. The requests create, relabel, retire and restore organisation project fields | Every request is denied | AC-23 rules 1, 2, 3 and 8 | I4-15a | Not run |
| AT-70.12 | C (AC-23) | ACC, the same | A Contributor, a project owner and a Portfolio viewer each send a change of the "Contributors only" mark of the active organisation project field directly | Every request is denied | AC-23 rules 2 and 8, AC-25 | I4-15a | Not run |
| AT-70.13 | C (AC-23) | ACC, an active and a retired organisation risk/issue field, and a project custom field on risks/issues | A Contributor, a project owner and a Portfolio viewer each send requests directly. The requests create, relabel, retire, restore and promote these fields | Every request is denied | AC-23 rules 1, 2, 3, 4 and 8, CF-14 | I4-15a | Not run |
| AT-70.14 | C (AC-23) | ACC, the same | A Contributor, a project owner and a Portfolio viewer each send a change of the "Contributors only" mark of the active organisation risk/issue field directly | Every request is denied | AC-23 rules 2 and 8, AC-25 | I4-15a | Not run |
| AT-70.15 | C (AC-23) | ACC, after the denied requests | Reads the stored field definitions | No definition changed | AC-23 rule 8 | I4-15a | Not run |
| AT-70.16 | C (AC-23) | ACC, an administrator | Creates an organisation project field, changes its label and its "Contributors only" mark, retires it and restores it | Each request succeeds | AC-23 rules 1, 2 and 3 | I4-15a | Not run |
| AT-70.17 | C (AC-23) | ACC, after these changes | The administrator reads the administrator audit for the field | The audit holds one entry for each change | AC-23 rule 7, CF-12 | I4-15a | Not run |
| AT-70.18 | C (AC-23) | ACC, an administrator | Creates an organisation risk/issue field, changes its label and its "Contributors only" mark, retires it and restores it | Each request succeeds | AC-23 rules 1, 2 and 3 | I4-15a | Not run |
| AT-70.19 | C (AC-23) | ACC, after these changes | The administrator reads the administrator audit for the field | The audit holds one entry for each change | AC-23 rule 7, CF-12 | I4-15a | Not run |
| AT-70.20 | C (AC-23, CF-14) | ACC, an administrator and a project custom field on risks/issues | Promotes the field | The field is an organisation risk/issue field | AC-23 rule 4, CF-14 | I4-15a | Not run |
| AT-70.21 | C (AC-23, CF-14) | ACC, after the promotion | The administrator reads the administrator audit | The audit holds one promotion entry for the field | AC-23 rules 4 and 7, CF-12, CF-14 | I4-15a | Not run |
| AT-70.22 | P (spec 147 section f, DEC-62.18) | ACC, an administrator | Creates an organisation project field with "show on cards" | The system rejects the request | CF-06 | I4-15a | Not run |
| AT-70.23 | P (spec 147 section f, DEC-62.18) | ACC, an administrator | Creates an organisation risk/issue field with "show on cards" | The system rejects the request | CF-06 | I4-15a | Not run |
| AT-70.24 | P (spec 147 section f, DEC-62.18) | ACC, the owner of P1 and a project custom field on risks/issues of P1 | Names its key in the card fields of P1 | The system rejects the request | CF-06 | I4-15a | Not run |
| AT-70.25 | P (spec 147 section f, DEC-62.18) | WEB, the owner on the Project fields section with a risk/issue field | Reads the row of the risk/issue field | The row offers no card control | CF-06 | I4-16b | Not run |

### AT-71 Project custom field administration

Parent: C. Index: 3 (risks in 4). Increment 4 part: project custom fields on risks/issues.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-71.11 | C (AC-24) | ACC, the owner of P1 and an administrator without a grant to P1 | Each creates a project custom field on risks/issues of P1 | The create succeeds | AC-24 rule 1 | I4-15a | Not run |
| AT-71.12 | C (AC-24) | ACC, after the creates | Each changes the label of its field | The change succeeds | AC-24 rule 1 | I4-15a | Not run |
| AT-71.13 | C (AC-24) | ACC, after the label changes | Each retires its field | The field is retired | AC-24 rule 1, CF-09 | I4-15a | Not run |
| AT-71.14 | C (AC-24) | ACC, after the retires | Each restores its field | The field is active | AC-24 rule 1, CF-09 | I4-15a | Not run |
| AT-71.15 | C (AC-24) | ACC, a non-owner Contributor with access to P1, and an active and a retired project custom field on risks/issues of P1 | Sends a create, a label change, a retire and a restore request directly | Every request is denied | AC-24 rules 1 and 4 | I4-15a | Not run |
| AT-71.16 | C (AC-24) | ACC, the same | Reads the field definitions of P1 after the requests | No definition changed | AC-24 | I4-15a | Not run |
| AT-71.17 | C (AC-24, AC-04) | ACC, a former owner of P1 who is now a Portfolio viewer, and an active and a retired project custom field on risks/issues of P1 | Sends a create, a label change, a retire and a restore request directly | Every request is denied | AC-24 rule 3, AC-04 | I4-15a | Not run |
| AT-71.18 | C (AC-24, AC-04) | ACC, the same | Reads the field definitions of P1 after the requests | No definition changed | AC-24, AC-04 | I4-15a | Not run |
| AT-71.19 | C (AC-24, AC-04) | ACC, a former owner of P1 who is now suspended, and an active and a retired project custom field on risks/issues of P1 | Sends a create, a label change, a retire and a restore request with the old session | Every request is denied | AC-24 rule 3, AC-04, OPS-02 | I4-15a | Not run |
| AT-71.20 | C (AC-24, AC-04) | ACC, the same | Reads the field definitions of P1 after the requests | No definition changed | AC-24, AC-04 | I4-15a | Not run |

### AT-74 Custom field values on projects and risks/issues

Parent: C. Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-74.1 | C (AT-74, AC-25) | ACC, a project and a risk/issue, each with an organisation field value, and a non-owner Contributor with access | Edits the project value directly | The request is denied | AC-25, AC-10 | I4-15b | Not run |
| AT-74.2 | C (AT-74, AC-25) | ACC, a project and a risk/issue, each with an organisation field value, the same | Edits the project value directly | The value does not change | AC-25, AC-10 | I4-15b | Not run |
| AT-74.3 | C (AT-74, AC-25) | ACC, a project and a risk/issue, each with an organisation field value, the same | Edits the risk/issue value directly | The request is denied | AC-25, AC-11 | I4-15b | Not run |
| AT-74.4 | C (AT-74, AC-25) | ACC, a project and a risk/issue, each with an organisation field value, the same | Edits the risk/issue value directly | The value does not change | AC-25, AC-11 | I4-15b | Not run |
| AT-74.5 | C (AT-74, AC-11) | ACC, the same values, and the responsible person of the risk/issue, a Contributor who is not the owner | Edits the risk/issue value directly | The request is denied | AC-25, AC-11 | I4-15b | Not run |
| AT-74.6 | C (AT-74, AC-11) | ACC, a project and a risk/issue, each with an organisation field value, the same | Edits the risk/issue value directly | The value does not change | AC-25, AC-11 | I4-15b | Not run |
| AT-74.7 | C (AT-74, AC-10) | ACC, a project and a risk/issue, each with an organisation field value, and the owner | Edits the project value | The project holds the new value | AC-25, AC-10 | I4-15b | Not run |
| AT-74.8 | C (AT-74, AC-10) | ACC, a project and a risk/issue, each with an organisation field value, and an administrator | Edits the project value | The project holds the new value | AC-25, AC-10 | I4-15b | Not run |
| AT-74.9 | C (AT-74, AC-11) | ACC, a project and a risk/issue, each with an organisation field value, and the owner | Edits the risk/issue value | The risk/issue holds the new value | AC-25, AC-11 | I4-15b | Not run |
| AT-74.10 | C (AT-74, AC-11) | ACC, a project and a risk/issue, each with an organisation field value, and an administrator | Edits the risk/issue value | The risk/issue holds the new value | AC-25, AC-11 | I4-15b | Not run |
| AT-74.11 | C (AT-74, AC-10) | WEB, a non-owner Contributor on the project page | Reads the project fields | The fields offer no edit control | AC-25, AC-10 | I4-16b | Not run |
| AT-74.12 | C (AT-74, AC-25) | ACC, the same values, and the responsible person of the risk/issue, a Contributor who is not the owner | Edits the project value directly | The request is denied | AC-25, AC-10 | I4-15b | Not run |
| AT-74.13 | C (AT-74, AC-25) | ACC, the same | Edits the project value directly | The value does not change | AC-25, AC-10 | I4-15b | Not run |

### AT-76 "Contributors only" fields for a Portfolio viewer

Parent: C. Index: 4 (dashboard in 5, PDF and CSV in 6). Increment 4 part: project detail, risk/issue detail and the project list.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-76.1 | C (AC-25) | ACC, a Portfolio viewer and a project with a readable value and a "Contributors only" value | Reads the project detail | The readable value appears | AC-25 rules 3 and 5 | I4-15b | Not run |
| AT-76.2 | C (AC-25 rule 10) | ACC, a Portfolio viewer and a project with a readable value and a "Contributors only" value | Reads the project detail | The "Contributors only" field is absent, not present as an empty value | AC-25 rules 5 and 10 | I4-15b | Not run |
| AT-76.3 | C (AC-25) | ACC, the same, and a task custom field value on a task of the project | Reads the project detail | No task custom field appears | AC-25 | I4-15b | Not run |
| AT-76.4 | C (AC-25) | ACC, a Portfolio viewer and a risk/issue with a readable organisation value, a readable project value and a "Contributors only" value | Reads the risk/issue | The readable organisation value appears | AC-25 rule 3 | I4-15b | Not run |
| AT-76.5 | C (AC-25, DEC-62.17) | ACC, a Portfolio viewer and a risk/issue with a readable organisation value, a readable project value and a "Contributors only" value | Reads the risk/issue | The readable project custom field value appears with its label | AC-25 rule 3, DEC-62.17 | I4-15b | Not run |
| AT-76.6 | C (AC-25 rule 10) | ACC, a Portfolio viewer and a risk/issue with a readable organisation value, a readable project value and a "Contributors only" value | Reads the risk/issue | The "Contributors only" field is absent, not present as an empty value | AC-25 rules 5 and 10 | I4-15b | Not run |
| AT-76.7 | C (AC-25) | ACC, a Portfolio viewer and a project with a readable value and a "Contributors only" value | Reads the project list | The row of the project holds the readable value | AC-25 | I4-15b | Not run |
| AT-76.8 | C (AC-25 rule 10) | ACC, a Portfolio viewer and a project with a readable value and a "Contributors only" value | Reads the project list | The row holds no "Contributors only" field | AC-25 rules 5 and 10 | I4-15b | Not run |
| AT-76.9 | C (AC-25) | ACC, a Contributor with access to the same project | Reads the project detail | The "Contributors only" value appears | AC-25 | I4-15b | Not run |
| AT-76.10 | C (AC-25) | WEB, a Portfolio viewer on the project page | Reads the project fields | The page shows the readable value | AC-25 | I4-16b | Not run |
| AT-76.11 | C (AC-25) | WEB, a Portfolio viewer on the project page | Reads the project fields | The page shows no "Contributors only" field | AC-25 | I4-16b | Not run |
| AT-76.12 | C (AC-25) | WEB, a Portfolio viewer on a risk/issue | Reads the fields of the risk/issue | The view shows the readable values | AC-25 | I4-16b | Not run |
| AT-76.13 | C (AC-25) | WEB, a Portfolio viewer on a risk/issue | Reads the fields of the risk/issue | The view shows no "Contributors only" field | AC-25 | I4-16b | Not run |
| AT-76.14 | C (AC-25) | ACC, a Portfolio viewer, a risk/issue and a task custom field value on a task of its project | Reads the risk/issue | No task custom field appears | AC-25 | I4-15b | Not run |
| AT-76.15 | C (AC-25) | ACC, a Portfolio viewer, a project and a task custom field value on a task of the project | Reads the project list | The row of the project holds no task custom field | AC-25 | I4-15b | Not run |

### AT-77 "Contributors only" field keys in viewer requests

Parent: C. Index: 4 (reports in 5). Increment 4 part: the definition requests. No Increment 4 list route filters, sorts or groups by a custom field (open item 6).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-77.1 | C (AC-25 rule 7) | ACC, a Portfolio viewer and a "Contributors only" organisation project field | Reads the definition of the field by its ID | The answer is the same as for a field that does not exist | AC-25 rule 7, AC-23 rule 9 | I4-15a | Not run |
| AT-77.2 | C (AC-25 rule 7) | ACC, a Portfolio viewer and a "Contributors only" organisation risk/issue field | Reads the definition of the field by its ID | The answer is the same as for a field that does not exist | AC-25 rule 7, AC-23 rule 9 | I4-15a | Not run |
| AT-77.3 | C (AC-23 rule 9) | ACC, a Portfolio viewer who can read a project with readable and "Contributors only" organisation fields | Lists the field definitions | The list holds no "Contributors only" definition | AC-23 rule 9 | I4-15a | Not run |
| AT-77.4 | C (DEC-62.17) | ACC, the same, with a project custom field on risks/issues | Lists the field definitions of the project | The list holds no project custom field definition | AC-24 rule 4, DEC-62.17 | I4-15a | Not run |

### AT-78 Export downloads after a disclosure change

Parent: C. Index: 3 (archive revision checks in 4, export jobs in 6). Increment 4 part: the disclosure revision increment of the archive writes.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-78.6 | C (AC-25 rule 20) | ACC, a task | A Contributor archives the task | The disclosure revision increments | AC-25 rule 20 | I4-12a | Not run |
| AT-78.7 | C (AC-25 rule 20) | ACC, an archived task | A Contributor restores the task | The disclosure revision increments | AC-25 rule 20 | I4-12a | Not run |
| AT-78.8 | C (AC-25 rule 20) | ACC, a project with tasks | The owner archives the project | The disclosure revision increments | AC-25 rule 20 | I4-12b | Not run |
| AT-78.9 | C (AC-25 rule 20) | ACC, an archived project | The owner restores the project | The disclosure revision increments | AC-25 rule 20 | I4-12b | Not run |
| AT-78.10 | C (AC-25 rule 20) | ACC, three Done tasks | A Contributor archives them with the bulk archive | The disclosure revision increments | AC-25 rule 20, BK-02 | I4-14 | Not run |
| AT-78.11 | P (spec 147, DEC-62.18) | ACC, three Done tasks that are already archived | A Contributor sends the bulk archive | The disclosure revision does not change | AC-25 rule 20, DEC-58.3 | I4-14 | Not run |

### AT-83 Viewer live subscriptions

Parent: C. Index: 2 (team board in 3, project page in 4). Increment 4 part: the project page subscription.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-83.6 | C (AC-27 rule 3) | LIVE, a Portfolio viewer who can read a project | Subscribes to the project page | The subscription succeeds | AC-27 rules 2 and 3, AC-02 | I4-03 | Not run |
| AT-83.7 | C (AC-27 rule 2) | LIVE, a Portfolio viewer and a restricted project that the viewer cannot read | Subscribes to its project page | The answer is the same as for a missing project | AC-27 rules 2 and 4 | I4-03 | Not run |

### AT-85 Project page live events for a Portfolio viewer

Parent: C. Index: 4. Increment 4 part: all.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-85.1 | C (AC-27 rule 9, D-03.C) | LIVE, a Portfolio viewer with the project page open | A non-owner Contributor with task access moves a task to Done | The viewer receives a counts event | AC-27 rule 9, D-03.C | I4-03 | Not run |
| AT-85.2 | C (AC-27 rule 6) | LIVE, a Portfolio viewer with the project page open | The same move | No frame holds a task ID | AC-27 rule 6 | I4-03 | Not run |
| AT-85.3 | C (AC-27 rule 6) | LIVE, a Portfolio viewer with the project page open | The same move | No frame holds a task title | AC-27 rule 6 | I4-03 | Not run |
| AT-85.4 | C (AC-27, D-03.C) | LIVE and WEB, the same | The same move | The page of the viewer shows the new counts after the refetch | D-03.C, RT-02 | I4-03 | Not run |
| AT-85.5 | C (AC-27 rule 9) | LIVE, a Portfolio viewer with the project page open | The owner changes a readable organisation project field value | The viewer receives an event | AC-27 rule 9, AC-25 | I4-15b | Not run |
| AT-85.6 | C (AC-25) | LIVE and WEB, the same | The owner changes a readable organisation project field value | The refetch shows the new value | AC-25, RT-02 | I4-15b | Not run |
| AT-85.7 | C (AC-27 rule 9) | LIVE, a Portfolio viewer with the project page open | The owner changes a "Contributors only" organisation project field value | The viewer receives no event | AC-27 rule 9, AC-25 | I4-15b | Not run |
| AT-85.8 | C (AC-27 rule 6, AC-25 rule 10) | LIVE, a Portfolio viewer with the project page open | The owner changes a "Contributors only" organisation project field value | No frame to any recipient holds the field key or the value | AC-27 rule 6, AC-25 rule 10 | I4-03 | Not run |

### AT-87 Live events for a hidden comment and a withdrawn update

Parent: C. Index: 3 (progress update and project page in 4). Increment 4 part: the withdrawn progress update and the project page watchers.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-87.6 | C (AC-27 rule 11) | LIVE, a watcher of the project page | The owner withdraws a progress update | The watcher receives a withdrawal event | AC-27 rule 11 | I4-05 | Not run |
| AT-87.7 | C (AC-27 rule 11, AC-20) | LIVE, the same | The owner withdraws a progress update | The frame holds no text of the update | AC-27 rule 11, AC-20 | I4-05 | Not run |
| AT-87.8 | C (PUB-01, AC-27 rule 11) | LIVE, the same | The owner withdraws a progress update, and the watcher refetches | The refetch does not hold the withdrawn update | PUB-01, AC-27 rule 11 | I4-05 | Not run |
| AT-87.9 | C (AC-29) | WEB, a watcher of the project page | A withdrawal event arrives | The page removes the update | AC-29, PUB-01 | I4-06 | Not run |
| AT-87.10 | C (PUB-01) | WEB, the same | A withdrawal event arrives | The page shows no placeholder for the update | PUB-01 | I4-06 | Not run |
| AT-87.11 | C (AC-27 rule 6, AC-20) | LIVE, the same | The owner corrects a progress update | No frame holds the old or the new text | AC-27 rule 6, AC-20 | I4-05 | Not run |
| AT-87.12 | C (AC-27 rule 11, AC-20) | LIVE, the same | The owner withdraws a risk/issue | The frame holds no text of the risk/issue | AC-27 rule 11, AC-20, PUB-01 | I4-07 | Not run |

### AT-88 Subscription closure on access loss

Parent: C / P. Index: 2 (grant removal in 4). Increment 4 part: the grant removal.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-88.10 | C (AC-27) | LIVE, a user with an open subscription to the board of a restricted project, whose only route is a user grant | An administrator removes the grant with the grant route | The server closes the subscription | AC-27 rule 17, AT-15 | I4-09b | Not run |
| AT-88.11 | P (AC-27, the 5-second value) | LIVE, a user with an open subscription to the board of a restricted project, the same | An administrator removes the grant | The server closes the subscription within 5 seconds after the commit | AC-27 rule 18 | I4-09b | Not run |
| AT-88.12 | C (AC-27) | LIVE, a user with an open subscription to the board of a restricted project, the same | An administrator removes the grant while events of the board flow | No event checked under the old authority reaches the connection after the commit | AC-27 rules 5 and 18 | I4-09b | Not run |
| AT-88.13 | C (AC-27) | WEB, the board of the same user | The subscription closes | The board shows a message that names no project data | AC-27, AC-29 | I4-09b | Not run |
| AT-88.14 | C (AC-27) | LIVE, a user with an open subscription to the board of a restricted project with a user grant and a team grant | An administrator removes the user grant | The subscription stays open | AC-27, D-02 | I4-09b | Not run |
| AT-88.15 | C (AC-27 rule 17) | LIVE, a user with the project page of a restricted project open, whose only route is a user grant | The owner removes the grant | The server closes the project page subscription | AC-27 rule 17 | I4-09b | Not run |
| AT-88.16 | P (spec 147 section d, DEC-62.18) | LIVE, a Contributor without a grant with the board of an organisation project open | The owner changes the visibility to restricted | The server closes the subscription | AC-27 rule 17, AC-25 rule 20 | I4-09b | Not run |
| AT-88.17 | P (spec 147 section d, DEC-62.18) | LIVE, the owner of a restricted project with its page open, with no other route | Transfers the ownership | The server closes the project page subscription of the former owner | AC-27 rule 17, DEC-62.3 | I4-10 | Not run |

### AT-91 RAG rating authority and viewer read

Parent: C. Index: 4 (dashboards and reports in 5, PDF and CSV in 6). Increment 4 part: project detail, the authority checks and the note 8 proof (DEC-61.1).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-91.1 | C (AC-10, AC-02) | ACC, a project rated Amber and a Portfolio viewer who can read it | Sets Red directly | The request is denied | AC-10, AC-02 | I4-04 | Not run |
| AT-91.2 | C (AC-10, AC-02) | ACC, a project rated Amber, the same | Sets Red directly | The rating stays Amber | AC-10, AC-02 | I4-04 | Not run |
| AT-91.3 | C (AC-10) | ACC, a project rated Amber and a non-owner Contributor with access | Sets Red directly | The request is denied | AC-10 notes 2 to 4 | I4-04 | Not run |
| AT-91.4 | C (AC-10) | ACC, a project rated Amber, the same | Sets Red directly | The rating stays Amber | AC-10 | I4-04 | Not run |
| AT-91.5 | C (AC-10, AC-02) | WEB, a Portfolio viewer on the project page | Reads the RAG section | The section offers no RAG control | AC-10, AC-02 | I4-04 | Not run |
| AT-91.6 | C (AC-10) | WEB, a non-owner Contributor on the project page | Reads the RAG section | The section offers no RAG control | AC-10 | I4-04 | Not run |
| AT-91.7 | C (AC-10) | ACC, a project rated Amber and its owner | Changes the rating to Green with a reason | The rating is Green | AC-10, PR-05 | I4-04 | Not run |
| AT-91.8 | C (AC-10) | ACC, a project rated Amber and an administrator | Changes the rating to Red with a reason | The rating is Red | AC-10, PR-05 | I4-04 | Not run |
| AT-91.9 | C (AC-10, AC-04) | ACC, a project rated Amber whose former owner is now a Portfolio viewer | The former owner sets Red directly | The request is denied | AC-10, AC-04 | I4-04 | Not run |
| AT-91.10 | C (AC-10, AC-04) | ACC, a project rated Amber whose former owner is now a Portfolio viewer | The former owner sets Red directly | The rating stays Amber | AC-10, AC-04 | I4-04 | Not run |
| AT-91.11 | C (AC-10, AC-04) | ACC, a project rated Amber whose owner is suspended | The suspended owner sends a RAG change with the old session | The request is denied | AC-10, AC-04, OPS-02 | I4-04 | Not run |
| AT-91.12 | C (AC-10, AC-04) | ACC, a project rated Amber whose owner is suspended | The suspended owner sends a RAG change with the old session | The rating stays Amber | AC-10, AC-04, OPS-02 | I4-04 | Not run |
| AT-91.13 | C (AC-02, PR-05) | ACC, a project rated Amber and a Portfolio viewer who can read it | Reads the project detail | The answer holds the rating Amber | AC-02, PR-05, DEC-27 | I4-04 | Not run |
| AT-91.14 | C (AC-02, PR-05) | ACC, a project rated Amber, the same | Reads the project detail | The answer holds the reason, the date and who set the rating | AC-02, PR-05, DEC-27 | I4-04 | Not run |
| AT-91.15 | C (AC-02, PR-05) | WEB, a Portfolio viewer on the page of a rated project | Reads the RAG section | The section shows the rating | AC-02, PR-05 | I4-04 | Not run |
| AT-91.16 | C (AC-02, PR-05) | WEB, a Portfolio viewer on the page of a rated project | Reads the RAG section | The section shows the reason of the rating | AC-02, PR-05 | I4-04 | Not run |
| AT-91.17 | C (AC-04) | ACC, a rated restricted project and a Contributor who cannot read it | Reads the project detail | The answer is that of a missing project | AC-04, POL-01 | I4-04 | Not run |
| AT-91.18 | C (AC-04) | ACC, a rated restricted project and a Contributor who cannot read it | Reads the project detail | The answer holds no rating or reason | AC-04, POL-01 | I4-04 | Not run |
| AT-91.19 | C (AC-04) | ACC, the same | Reads the project list | The list holds no rating or reason of that project | AC-04, POL-03 | I4-04 | Not run |
| AT-91.20 | C (DEC-61.1, note 8, AC-25 rule 20) | ACC, a restricted project with an owner, a granted Contributor, a granted team member, an ungranted Contributor and a granted Portfolio viewer | The owner sets Amber, changes it to Red, then returns it to Not rated, each with a reason | After each step the disclosure revision value is unchanged | 03 section 2.6 note 8, DEC-61.1, AC-25 rule 20 | I4-04 | Not run |
| AT-91.21 | C (DEC-61.1, note 8) | ACC, the same | The same three steps | After each step the visible projects of each user are unchanged | 03 section 2.6 note 8, DEC-61.1 | I4-04 | Not run |
| AT-91.22 | C (DEC-61.1, note 8) | ACC, the same | The same three steps | After each step the visible tasks of each user are unchanged | 03 section 2.6 note 8, DEC-61.1 | I4-04 | Not run |
| AT-91.23 | C (DEC-61.1, note 8) | ACC, the same | The same three steps | After each step the grant rows of the project are unchanged | 03 section 2.6 note 8, DEC-61.1 | I4-04 | Not run |
| AT-91.24 | P (spec 147, DEC-62.18) | ACC, the same | The same three steps | The outbox holds no `access.changed` row from these steps | 03 section 2.6 note 8, DEC-61.1, AC-25 rule 20 | I4-04 | Not run |
| AT-91.25 | C (DEC-61.1, note 8) | ACC, the same | The same three steps | After each step the project read of each user gives the same status code as before | 03 section 2.6 note 8, DEC-61.1 | I4-04 | Not run |
| AT-91.26 | C (AT-91, AC-10, AC-02) | ACC, a Not rated project, a Portfolio viewer who can read it and a non-owner Contributor with access | Each sets the first rating directly | Every request is denied | AC-10, AC-02 | I4-04 | Not run |
| AT-91.27 | C (AT-91, AC-10) | ACC, the same | Each sets the first rating directly | The project stays Not rated | AC-10, AC-02 | I4-04 | Not run |
| AT-91.28 | C (AT-91, AC-10) | ACC, a Not rated project, its owner and an administrator | Each sets the first rating of its own Not rated project with a reason | Each project holds the rating that was set | AC-10, PR-05 | I4-04 | Not run |

### AT-102 Revocation during hand-off

Parent: C / P. Index: 2 (grant removal in 4). Increment 4 part: the grant removal at the three points.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-102.12 | C (AC-27 rule 24) | LIVE, a user with an open subscription to the board of a restricted project, whose only route is a user grant, and a controlled pause | An administrator removes the grant after the first access check of an event and before the hand-off | The event is not handed to the connection after the commit | AC-27 rules 5, 18 and 24 | I4-09b | Not run |
| AT-102.13 | C (AC-27 rule 24) | LIVE, the same | An administrator removes the grant while events are queued | No queued event is handed to the connection after the commit | AC-27 rules 18 and 24 | I4-09b | Not run |
| AT-102.14 | C (AC-27 rule 24) | LIVE, the same | An administrator removes the grant while the event fan-out is stopped | No event is handed to the connection after the commit | AC-27 rules 18 and 24 | I4-09b | Not run |
| AT-102.15 | C (AC-27 rule 24) | LIVE, the same | An administrator removes the grant at each of the three points | No grace period based on an observed revision applies | AC-27 rule 24 | I4-09b | Not run |
| AT-102.16 | P (AC-27, the 5-second value) | LIVE, the same | An administrator removes the grant at each of the three points | The server closes the subscription or the connection within 5 seconds after the commit | AC-27 rule 18 | I4-09b | Not run |

### AT-103 RAG history access

Parent: C. Index: 4 (PDF and CSV in 6). Increment 4 part: direct reads, the project history and the live refetch.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-103.1 | C (AC-10 note 6) | ACC, a project with three RAG changes and a non-owner Contributor with access | Reads the project history | The request is denied | AC-10 note 6, DEC-27 | I4-04 | Not run |
| AT-103.2 | C (AC-10 note 6) | ACC, a project with three RAG changes and a non-owner Contributor with access | Reads the project history | No earlier entry is returned | AC-10 note 6, DEC-27 | I4-04 | Not run |
| AT-103.3 | C (AC-10 note 6) | ACC, a project with three RAG changes and a Portfolio viewer who can read it | Reads the project history | The request is denied | AC-10 note 6, DEC-27 | I4-04 | Not run |
| AT-103.4 | C (AC-10 note 6) | ACC, a project with three RAG changes and a Portfolio viewer who can read it | Reads the project history | No earlier entry is returned | AC-10 note 6, DEC-27 | I4-04 | Not run |
| AT-103.5 | C (AC-10 note 6) | ACC, a project with three RAG changes and a non-owner Contributor with access | Reads the project detail | The answer holds the current rating | AC-10 note 6, AC-02 | I4-04 | Not run |
| AT-103.6 | C (AC-10 note 6) | ACC, a project with three RAG changes, the same | Reads the project detail | The answer holds no earlier RAG entry | AC-10 note 6 | I4-04 | Not run |
| AT-103.7 | C (AC-10 note 6) | ACC, a project with three RAG changes and a Portfolio viewer who can read it | Reads the project detail | The answer holds the current rating | AC-10 note 6, AC-02 | I4-04 | Not run |
| AT-103.8 | C (AC-10 note 6) | ACC, a project with three RAG changes and a Portfolio viewer who can read it | Reads the project detail | The answer holds no earlier entry | AC-10 note 6, AC-02 | I4-04 | Not run |
| AT-103.9 | C (AC-10 note 6, DEC-29) | LIVE, a Portfolio viewer with the page of the same project open | The owner changes the rating, and the viewer refetches | The refetch holds the current rating | AC-10 note 6, DEC-29 | I4-04 | Not run |
| AT-103.10 | C (AC-10 note 6, DEC-29) | LIVE, a Portfolio viewer with the page of the same project open | The owner changes the rating, and the viewer refetches | The refetch holds no earlier entry | AC-10 note 6, DEC-29 | I4-04 | Not run |
| AT-103.11 | C (AC-10 note 6) | ACC, a project with three RAG changes and its owner | Reads the project history | The history holds the three entries | AC-10 note 6, PR-05 | I4-04 | Not run |
| AT-103.12 | C (AC-10 note 6) | ACC, a project with three RAG changes and an administrator | Reads the project history | The history holds the three entries | AC-10 note 6, PR-05 | I4-04 | Not run |
| AT-103.13 | C (AC-10 note 6) | ACC, a project with three RAG changes | The owner transfers the ownership. The new owner reads the project history | The history holds the three entries | AC-10 note 6, DEC-27 | I4-10 | Not run |
| AT-103.14 | C (AC-10 note 6) | ACC, a project with three RAG changes | The owner transfers the ownership. The former owner reads the project history | The request is denied | AC-10 note 6, DEC-27 | I4-10 | Not run |
| AT-103.15 | C (AC-10 note 6) | ACC, a project with three RAG changes | The owner transfers the ownership. The former owner reads the project history | No earlier entry is returned | AC-10 note 6, DEC-27 | I4-10 | Not run |
| AT-103.16 | C (AC-10 note 6, AC-29) | LIVE and WEB, the owner of the same project with the project page open, and a grant that keeps the read | The owner transfers the ownership | The page of the former owner refetches | AC-10 note 6, AC-29 rule 2 | I4-10 | Not run |
| AT-103.17 | C (AC-10 note 6, AC-29) | LIVE and WEB, the owner of the same project with the project page open, and a grant that keeps the read | The owner transfers the ownership | The page of the former owner shows no RAG history | AC-10 note 6, AC-29 rule 2 | I4-10 | Not run |
| AT-103.18 | C (AC-10 note 6, DEC-29) | LIVE, a non-owner Contributor with the page of a project with three RAG changes open | The owner changes the rating, and the Contributor refetches | The refetch holds the current rating | AC-10 note 6, DEC-29 | I4-04 | Not run |
| AT-103.19 | C (AC-10 note 6, DEC-29) | LIVE, the same | The owner changes the rating, and the Contributor refetches | The refetch holds no earlier entry | AC-10 note 6, DEC-29 | I4-04 | Not run |
| AT-103.20 | C (AC-10 note 6) | ACC, a project with three RAG changes and a grant that keeps the read of the owner | The owner transfers the ownership. The former owner reads the project detail | The answer holds the current rating | AC-10 note 6, AC-02 | I4-10 | Not run |
| AT-103.21 | C (AC-10 note 6) | ACC, the same | The owner transfers the ownership. The former owner reads the project detail | The answer holds no earlier RAG entry | AC-10 note 6 | I4-10 | Not run |

### AT-106 Write authority under concurrent revocation

Parent: C. Index: 2 (bulk team change in 3, RAG change in 4). Increment 4 part: the owner-only RAG change against each revocation (DEC-47.2), the same scenarios through the grant and transfer routes, and the project restore (DEC-62.13). A grant removal proves the commit order only, because an owner write does not depend on a grant (DEC-50.6).

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-106.25 | C (AC-28 rule 5, DEC-47.2) | ACC, the owner of an Active project, with controlled pauses. The revocation is a downgrade of the owner to Portfolio viewer, with SQL (packet 120) | The revocation commits first. Then the RAG change of the owner runs | The RAG change is rejected | AC-28 rules 1, 5 and 8, DEC-29.4 | I4-04 | Not run |
| AT-106.26 | C (AC-28 rule 5, DEC-47.2) | ACC, the same | The revocation commits first. Then the RAG change of the owner runs | The rating does not change | AC-28 rule 5 | I4-04 | Not run |
| AT-106.27 | C (AC-28 rule 5, DEC-47.2) | ACC, the same | The revocation commits first. Then the RAG change of the owner runs | The history does not change | AC-28 rule 5 | I4-04 | Not run |
| AT-106.28 | C (AC-28, DEC-47.2) | ACC, the same | The RAG change commits first. Then the revocation commits | The RAG change stays | AC-28 rules 5 and 8 | I4-04 | Not run |
| AT-106.29 | C (AC-28, DEC-47.2) | ACC, the same | After the RAG change and the revocation, the former owner sends the next RAG change | The request is denied | AC-28, AC-10 | I4-04 | Not run |
| AT-106.30 | C (AC-28 rule 5, DEC-47.2) | ACC, the owner of an Active project, with controlled pauses. The revocation is an owner transfer to another Contributor, with SQL (packet 120) | The revocation commits first. Then the RAG change of the owner runs | The RAG change is rejected | AC-28 rules 1, 5 and 8, DEC-29.4 | I4-04 | Not run |
| AT-106.31 | C (AC-28 rule 5, DEC-47.2) | ACC, the same | The revocation commits first. Then the RAG change of the owner runs | The rating does not change | AC-28 rule 5 | I4-04 | Not run |
| AT-106.32 | C (AC-28 rule 5, DEC-47.2) | ACC, the same | The revocation commits first. Then the RAG change of the owner runs | The history does not change | AC-28 rule 5 | I4-04 | Not run |
| AT-106.33 | C (AC-28, DEC-47.2) | ACC, the same | The RAG change commits first. Then the revocation commits | The RAG change stays | AC-28 rules 5 and 8 | I4-04 | Not run |
| AT-106.34 | C (AC-28, DEC-47.2) | ACC, the same | After the RAG change and the revocation, the former owner sends the next RAG change | The request is denied | AC-28, AC-10 | I4-04 | Not run |
| AT-106.35 | P (spec 147 section d, DEC-62.18) | ACC, the owner of an Active project, with controlled pauses. The revocation is the removal of a grant of another user, with SQL (packet 120) | The grant removal commits first. Then the RAG change of the owner runs | The RAG change commits | AC-28, DEC-50.6 | I4-04 | Not run |
| AT-106.36 | P (spec 147 section d, DEC-62.18) | ACC, the same | The RAG change commits first. Then the grant removal commits | The RAG change commits | AC-28, DEC-50.6 | I4-04 | Not run |
| AT-106.37 | C (DEC-50.6, AC-28) | ACC, a Contributor whose only route to a restricted project is a team grant. The Contributor is a member of that team. The test uses controlled pauses | The grant removal with SQL commits first. Then the task edit of the grantee runs | The edit is rejected | AC-28 rule 5, DEC-50.6 | `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` (I4-04 reruns it) | Not run |
| AT-106.38 | C (DEC-50.6, AC-28) | ACC, a Contributor whose only route to a restricted project is a team grant. The Contributor is a member of that team. The test uses controlled pauses | The grant removal with SQL commits first. Then the task edit of the grantee runs | Nothing commits | AC-28 rule 5, DEC-50.6 | `api/tests/test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` (I4-04 reruns it) | Not run |
| AT-106.39 | C (DEC-50.6, AC-28) | ACC, a Contributor whose only route to a restricted project is a user grant, with controlled pauses | The grant removal with the grant route commits first. Then the task edit of the grantee runs | The edit gets the answer for a missing task | AC-28 rule 5, DEC-50.6 | I4-09b | Not run |
| AT-106.40 | C (DEC-50.6, AC-28) | ACC, a Contributor whose only route to a restricted project is a user grant, with controlled pauses | The grant removal with the grant route commits first. Then the task edit of the grantee runs | Nothing commits | AC-28 rule 5, DEC-50.6 | I4-09b | Not run |
| AT-106.41 | C (DEC-50.6, AC-28) | ACC, the same | The task edit commits first. Then the grant removal with the grant route commits | The edit stays | AC-28, DEC-50.6 | I4-09b | Not run |
| AT-106.42 | C (DEC-50.6, AC-28) | ACC, the same | After the edit and the grant removal, the former grantee sends the next edit | The request is denied | AC-28, AC-04 | I4-09b | Not run |
| AT-106.43 | P (spec 147 section d, DEC-62.18) | ACC, the owner of an Active project, with controlled pauses. The revocation is the removal of a grant with the grant route | The grant removal commits first. Then the RAG change of the owner runs | The RAG change commits | AC-28, DEC-50.6 | I4-09b | Not run |
| AT-106.44 | P (spec 147 section d, DEC-62.18) | ACC, the same | The RAG change commits first. Then the grant removal commits | The RAG change commits | AC-28, DEC-50.6 | I4-09b | Not run |
| AT-106.45 | C (AC-28 rule 8) | ACC, the owner of an Active project, with controlled pauses. The revocation is an owner transfer with the transfer route | The transfer commits first. Then the RAG change of the former owner runs | The request is rejected with a non-disclosing error | AC-28 rules 5 and 8, DEC-62.3 | I4-10 | Not run |
| AT-106.46 | C (AC-28 rule 8) | ACC, the owner of an Active project, with controlled pauses. The revocation is an owner transfer with the transfer route | The transfer commits first. Then the RAG change of the former owner runs | Nothing commits | AC-28 rules 5 and 8, DEC-62.3 | I4-10 | Not run |
| AT-106.47 | C (AC-28 rule 8) | ACC, the same | The RAG change commits first. Then the transfer commits | The RAG change stays | AC-28 rule 8 | I4-10 | Not run |
| AT-106.48 | C (AC-28 rule 8) | ACC, the same | After the RAG change and the transfer, the former owner sends the next RAG change | The request is denied | AC-28, AC-10 | I4-10 | Not run |
| AT-106.49 | C (AC-28 rule 5, DEC-62.13) | ACC, the owner of an archived project with tasks, with controlled pauses. The revocation is a downgrade of the owner to Portfolio viewer | The revocation commits first. Then the restore of the owner runs | The restore is rejected | AC-28 rule 5, DEC-62.13 | I4-12b | Not run |
| AT-106.50 | C (AC-28 rule 5, DEC-62.13) | ACC, the same | The revocation commits first. Then the restore of the owner runs | The project stays archived | AC-28 rule 5, DEC-62.13, KX-04 | I4-12b | Not run |
| AT-106.51 | C (AC-28 rule 5, DEC-62.13) | ACC, the same | The revocation commits first. Then the restore of the owner runs | No task rank changes | AC-28 rule 5, DEC-62.13, KX-04 | I4-12b | Not run |
| AT-106.52 | P (spec 147 section e, DEC-62.18) | ACC, the same | The restore commits first. Then the revocation commits | The restore stays | AC-28 rule 6, DEC-62.13 | I4-12b | Not run |
| AT-106.53 | P (spec 147 section e, DEC-62.18) | ACC, the same | After the restore and the revocation, the former owner sends an archive request | The request is denied | AC-28 rule 6, AC-13 | I4-12b | Not run |
| AT-106.54 | C (AC-28 rule 5, DEC-62.13) | ACC, the owner of an archived project with tasks, with controlled pauses. The revocation is an owner transfer with the transfer route | The revocation commits first. Then the restore of the owner runs | The restore is rejected | AC-28 rule 5, DEC-62.13 | I4-12b | Not run |
| AT-106.55 | C (AC-28 rule 5, DEC-62.13) | ACC, the same | The revocation commits first. Then the restore of the owner runs | The project stays archived | AC-28 rule 5, DEC-62.13, KX-04 | I4-12b | Not run |
| AT-106.56 | C (AC-28 rule 5, DEC-62.13) | ACC, the same | The revocation commits first. Then the restore of the owner runs | No task rank changes | AC-28 rule 5, DEC-62.13, KX-04 | I4-12b | Not run |
| AT-106.57 | P (spec 147 section e, DEC-62.18) | ACC, the same | The restore commits first. Then the revocation commits | The restore stays | AC-28 rule 6, DEC-62.13 | I4-12b | Not run |
| AT-106.58 | P (spec 147 section e, DEC-62.18) | ACC, the same | After the restore and the revocation, the former owner sends an archive request | The request is denied | AC-28 rule 6, AC-13 | I4-12b | Not run |
| AT-106.59 | P (spec 147 section e, DEC-62.18) | ACC, the owner of an archived project with tasks, with controlled pauses. The revocation is the removal of a grant of another user | The grant removal commits first. Then the restore of the owner runs | The restore commits | AC-28, DEC-50.6 | I4-12b | Not run |
| AT-106.60 | P (spec 147 section e, DEC-62.18) | ACC, the same | The restore commits first. Then the grant removal commits | The restore commits | AC-28, DEC-50.6 | I4-12b | Not run |

### AT-107 Client purge on partial access loss

Parent: C. Index: 2 (team board in 3, grant removal and project page in 4). Increment 4 part: the grant removal trigger (DEC-45.15, DEC-55.4) and the repeat with a Portfolio viewer on a project page.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-107.21 | C (AT-107) | LIVE and WEB, a Contributor with two tabs on a team board. One tab drags a task of restricted project R. An editor shows another R task. A user grant is the only route to R | An administrator removes the grant to R with the grant route | The team board stays readable | AC-29, DEC-45.15 | I4-09b | Not run |
| AT-107.22 | C (AC-29) | LIVE and WEB, a Contributor with two tabs on a team board. One tab drags a task of restricted project R. An editor shows another R task. A user grant is the only route to R | An administrator removes the grant to R with the grant route | The connections of the user receive a purge control | AC-29 rule 2 | I4-09b | Not run |
| AT-107.23 | C (AT-107) | LIVE and WEB, a Contributor with two tabs on a team board. One tab drags a task of restricted project R. An editor shows another R task. A user grant is the only route to R | The same removal | The control names only the affected view | AC-29, AC-27 rule 14 | I4-09b | Not run |
| AT-107.24 | C (AT-107) | LIVE and WEB, a Contributor with two tabs on a team board. One tab drags a task of restricted project R. An editor shows another R task. A user grant is the only route to R | The same removal | The control carries no disclosure revision | AC-29, AC-27 rule 14 | I4-09b | Not run |
| AT-107.25 | C (AC-29) | LIVE and WEB, a Contributor with two tabs on a team board. One tab drags a task of restricted project R. An editor shows another R task. A user grant is the only route to R | The same removal | Both tabs remove every R card and value from views, caches and stored query data | AC-29 rules 2 and 9 | I4-09b | Not run |
| AT-107.26 | C (AC-29) | LIVE and WEB, a Contributor with two tabs on a team board. One tab drags a task of restricted project R. An editor shows another R task. A user grant is the only route to R | The same removal | The drag is cancelled | AC-29 | I4-09b | Not run |
| AT-107.27 | C (AC-29) | LIVE and WEB, a Contributor with two tabs on a team board. One tab drags a task of restricted project R. An editor shows another R task. A user grant is the only route to R | The same removal | The editor shows no R data | AC-29 | I4-09b | Not run |
| AT-107.28 | C (AT-107) | LIVE, another user with a grant to R and no open view of R | An administrator removes that grant | The user receives no purge control | AC-29 | I4-09b | Not run |
| AT-107.29 | P (spec 147, DEC-62.18) | LIVE, a team board watcher without a grant who sees the cards of organisation project R | The owner changes the visibility of R to restricted | The watcher receives a purge control | AC-29 rule 2, AC-25 rule 20, DEC-62.4 | I4-09b | Not run |
| AT-107.30 | P (spec 147, DEC-62.18) | LIVE, a team board watcher with a grant to R | The owner changes the visibility of R to restricted | The watcher receives no purge control | AC-29, DEC-62.4 | I4-09b | Not run |
| AT-107.31 | C (AT-107, AC-29) | LIVE, a Portfolio viewer with the project page open that shows a readable organisation project field | An administrator marks the field "Contributors only" | The connection of the viewer receives a purge control | AC-29, AC-25 rule 20 | I4-16a | Not run |
| AT-107.32 | C (AC-29) | LIVE and WEB, the same | The same mark change, then the refetch | The page shows no value of the field | AC-29, AC-25 rule 10 | I4-16a | Not run |
| AT-107.33 | C (AC-29 rule 9) | WEB, the same viewer with the project page in two tabs | The same mark change | Both tabs remove the value from views, caches and stored query data | AC-29 rule 9 | I4-16b | Not run |
| AT-107.34 | C (AT-107) | LIVE, a Portfolio viewer with no project page open | The same mark change | The viewer receives no purge control | AC-29 | I4-16a | Not run |
| AT-107.35 | P (spec 147, DEC-62.18) | LIVE, a Portfolio viewer with the project page open | An administrator marks an organisation task field "Contributors only" | The viewer receives no purge control | AC-25 rule 8, AC-29 | I4-16a | Not run |
| AT-107.36 | P (spec 147 section d, DEC-62.18) | LIVE and WEB, the owner with the project page open in two tabs | An administrator downgrades the owner to Portfolio viewer | Both tabs receive a purge control | AC-29 rules 1 and 2 | I4-10 | Not run |
| AT-107.37 | P (spec 147 section d, DEC-62.18) | LIVE and WEB, the same | The same downgrade | Both tabs remove the RAG history | AC-29 rule 1, AC-10 note 6 | I4-10 | Not run |
| AT-107.38 | P (spec 147 section d, DEC-62.18) | LIVE and WEB, the same | The same downgrade | Both tabs remove the grant list | AC-29 rule 1, AC-12 | I4-10 | Not run |

## 10. Regression parents of the Increment 4 plan

The acceptance mapping of spec 147 (P, DEC-62.18) names these regression rows. The 06 index gives these parents no Increment 4 part. Question Q1 asks David whether their cases count toward Increment 4 acceptance. Until a DEC answers, the acceptance run records them, and section 11 counts them separately.

### AT-01 Project creation and initial owner

Parent: C. Index: 2. Regression part of spec 147 (I4-02, "AT-01 (regression)"). Refer to question Q1.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-01.8 | C (AT-01) | ACC, a Contributor | Creates a project without a RAG rating and without custom values | The created project names the creator as its owner | AC-05, PR-01 | `api/tests/test_project_create_api.py::test_contributors_create_projects` (I4-02 reruns it) | Not run |
| AT-01.9 | C (AT-01, DEC-62.1) | WEB, a Contributor on the project list | Reads the row of a project | The row links to the board of the project | PR-01, DEC-62.1 | `web/src/ProjectList.test.tsx` "a Contributor gets Create project and a board link" (I4-02 reruns it) | Not run |
| AT-01.10 | C (AT-01, DEC-62.1) | WEB, a Contributor who created a project | Opens the project page from the board header | The page names the creator as the owner | AC-05, DEC-62.1 | I4-02 | Not run |

### AT-15 Removal of access routes

Parent: P. Index: 1 (tasks in 2, comments in 3). New regression case of spec 147 (I4-09b): the removal of one route through the grant route. Refer to question Q1.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-15.14 | P (AT-15, D-02, spec 147, DEC-62.18) | ACC, a Contributor with a user grant and a team grant to a restricted project | The owner removes the user grant with the grant route, then the Contributor reads the project | The read succeeds | D-02, AC-04 | I4-09b | Not run |
| AT-15.15 | P (AT-15, D-02, spec 147, DEC-62.18) | ACC, the same | The owner removes the user grant, then the Contributor edits a task of the project | The edit succeeds | D-02, AC-04, AC-08 | I4-09b | Not run |
| AT-15.16 | P (AT-15, D-02, spec 147, DEC-62.18) | ACC, the same, after the removal of the user grant | The owner removes the team grant, then the Contributor reads the project | The read gets the answer for a missing project | D-02, AC-04, POL-01 | I4-09b | Not run |
| AT-15.17 | P (AT-15, D-02, spec 147, DEC-62.18) | ACC, after both removals | The Contributor edits a task of the project directly | The request gets the answer for a missing task | D-02, AC-04, POL-01 | I4-09b | Not run |

### AT-28 Stale write rejection

Parent: C. Index: 2. Regression part of spec 147: the stale project, RAG, update and risk/issue writes. Refer to question Q1.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-28.12 | C (D-05, CON-01) | ACC, editors A and B read revision n. A saves a project edit | B saves a project edit with revision n | The write gets the conflict answer with the current revision | D-05, CON-01 | I4-01 | Not run |
| AT-28.13 | C (D-05, CON-01) | ACC, the same with two changed fields in the write of B | Reads the project | No field of the write of B is committed | D-05, CON-01 | I4-01 | Not run |
| AT-28.14 | C (D-05, CON-01) | ACC, editors A and B read revision n. A saves a RAG change | B sends a RAG change with revision n | The write gets the conflict answer | D-05, CON-01 | I4-04 | Not run |
| AT-28.15 | C (D-05, CON-01) | ACC, the same | Reads the project and its history | The rating holds only the change of A | D-05, CON-01 | I4-04 | Not run |
| AT-28.16 | C (D-05, CON-01) | ACC, the same | Reads the project and its history | The history holds only the change of A | D-05, CON-01 | I4-04 | Not run |
| AT-28.17 | C (D-05, CON-01) | ACC, editors A and B read revision n. A saves a correction of an update | B corrects the update with revision n | The write gets the conflict answer | D-05, CON-01, PUB-01 | I4-05 | Not run |
| AT-28.18 | C (D-05, CON-01) | ACC, the same | Reads the update | The body is the correction of A | D-05, CON-01 | I4-05 | Not run |
| AT-28.19 | C (D-05, CON-01) | ACC, editors A and B read revision n. A saves a risk/issue edit | B edits the risk/issue with revision n | The write gets the conflict answer | D-05, CON-01 | I4-07 | Not run |
| AT-28.20 | C (D-05, CON-01) | ACC, the same | Reads the risk/issue | It holds only the edit of A | D-05, CON-01 | I4-07 | Not run |
| AT-28.21 | C (CON-01) | WEB, the project edit form with unsaved input | The save gets the conflict answer | The form keeps the input | CON-01, D-05 | I4-02 | Not run |
| AT-28.22 | C (CON-01) | WEB, the project edit form with unsaved input | The save gets the conflict answer | The form shows the conflict message | CON-01, D-05 | I4-02 | Not run |

### AT-37 Field boundaries and pagination

Parent: C / P. Index: 2. Regression part of spec 147: the new text limits. DEC-62.11 makes the limits C. The no-silent-truncation paragraph stays P. Spec 147 also maps this row to I4-04. The RAG reason limit of I4-04 is in AT-93.8 to AT-93.11, so AT-37 repeats no case for it. Refer to question Q1.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-37.12 | C (DEC-62.11) | ACC, the owner of a project | Publishes an update of 10,000 characters | The update is published | 01 section 12.1, DEC-62.11 | I4-05 | Not run |
| AT-37.13 | C (DEC-62.11) | ACC, the owner of a project | Publishes an update of 10,001 characters | The request is refused | 01 section 12.1, DEC-62.11 | I4-05 | Not run |
| AT-37.14 | P (01 section 12.1) | ACC, the owner of a project | Publishes an update of 10,001 characters | No update is stored, so no text is truncated | 01 section 12.1 | I4-05 | Not run |
| AT-37.15 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with a title of 250 characters | The risk/issue is created | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.16 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with a title of 251 characters | The request is refused | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.17 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with a title of 251 characters | No risk/issue is stored | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.18 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with a description of 20,000 characters | The risk/issue is created | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.19 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with a description of 20,001 characters | The request is refused | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.20 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with a description of 20,001 characters | No risk/issue is stored | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.21 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with action notes of 10,000 characters | The risk/issue is created | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.22 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with action notes of 10,001 characters | The request is refused | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.23 | C (DEC-62.11) | ACC, the owner of a project | Creates a risk/issue with action notes of 10,001 characters | No risk/issue is stored | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.24 | C (DEC-62.11) | ACC, the owner of a project and a published update | Corrects the update with a reason of 500 characters | The correction succeeds | PUB-01, DEC-62.11 | I4-05 | Not run |
| AT-37.25 | C (DEC-62.11) | ACC, the owner of a project and a published update | Corrects the update with a reason of 501 characters | The request is refused | PUB-01, DEC-62.11 | I4-05 | Not run |
| AT-37.26 | C (DEC-62.11) | ACC, the owner of a project and a published update | Corrects the update with a reason of 501 characters | The update does not change | PUB-01, DEC-62.11 | I4-05 | Not run |
| AT-37.27 | P (01 section 12.1) | ACC, the owner of a project | Publishes an update with Unicode text outside the Basic Multilingual Plane, then reads it | The body reads back unchanged | 01 section 12.1 | I4-05 | Not run |
| AT-37.28 | C (DEC-62.11) | ACC, a project with 201 updates | Reads the update list with a page size of 201 | The request is refused | 01 section 12.1, DEC-62.11 | I4-05 | Not run |
| AT-37.29 | C (DEC-62.11) | ACC, a project with risks/issues | Reads the register with a page size of 201 | The request is refused | 01 section 12.1, DEC-62.11 | I4-07 | Not run |
| AT-37.30 | C (KX-01, POL-01) | ACC, a project with 60 risks/issues, 5 of them withdrawn | An ordinary reader reads the register page by page | The total is 55 | KX-01, POL-01, PUB-03 | I4-07 | Not run |
| AT-37.31 | C (KX-01, POL-01) | ACC, a project with 60 risks/issues, 5 of them withdrawn | An ordinary reader reads the register page by page | No page holds a withdrawn risk/issue | KX-01, POL-01, PUB-03 | I4-07 | Not run |
| AT-37.32 | C (DEC-62.11) | ACC, the owner of a project that 30 users can read | Reads the first page of the responsible person candidates | The page holds 20 candidates | DEC-62.11, DEC-62.10 | I4-07 | Not run |
| AT-37.33 | C (DEC-62.11) | ACC, the owner of a restricted project and 30 enabled users without a grant | Reads the first page of the user grant candidates | The page holds 20 candidates | DEC-62.11, AC-12 | I4-09b | Not run |
| AT-37.34 | C (DEC-62.11) | ACC, the owner of a restricted project with 200 user grants | Adds one more user grant | The grant exists | DEC-62.11, AC-12 | I4-09b | Not run |

### AT-45 Target and update date rules

Parent: C / P. Index: 5. Regression part of spec 147: sentence 3, "Task or grant edits do not refresh a written update". No test on main covers it, because main has no written update. Refer to question Q1.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-45.1 | C (AT-45 sentence 3) | ACC, a project with an update published at a known time | A Contributor edits a task of the project, then a reader reads the latest update | The publication time of the latest update is unchanged | PUB-02, M-05 | I4-05 | Not run |
| AT-45.2 | C (AT-45 sentence 3) | ACC, the same | The owner adds a user grant, then a reader reads the latest update | The publication time of the latest update is unchanged | PUB-02, M-05 | I4-09b | Not run |

### AT-92 Reorder denial and restricted-board reorder

Parent: C (DEC-61.2). Index: 2 (team board in 3). Regression part: note 12 of 03, section 2.6, is C (DEC-61.2). Increment 4 adds no neighbour rule (spec 147, section e). AT-92.26 and AT-92.27 replace AT-92.8 and AT-92.23 with the C basis. They run the same tests. Refer to question Q1 and open item 19.

| ID | Basis | Setup | Action | Expected outcome | Source | Planned evidence | State |
|---|---|---|---|---|---|---|---|
| AT-92.26 | C (DEC-61.2, note 12) | ACC, a project board reorder that names a hidden neighbour. This case replaces AT-92.8 of the Increment 2 catalogue, with the C basis of DEC-61.2 | Sends the reorder | The answer is the same as for a missing neighbour | AC-08 note 12, DEC-61.2 | `api/tests/test_gap_order_api.py::test_at92_8_hidden_neighbour_same_as_missing` (I4-19 reruns it) | Not run |
| AT-92.27 | C (DEC-61.2, note 12) | ACC, a team board reorder that names a hidden neighbour. This case replaces AT-92.23 of the Increment 3 catalogue, with the C basis of DEC-61.2 | Sends the reorder | The answer is the same as for a missing neighbour | AC-08 note 12, DEC-61.2 | `api/tests/test_team_board_order_api.py::test_at92_hidden_neighbour_same_as_missing` (I4-19 reruns it) | Not run |

## 11. Coverage tables

### 11.1 Parents and build packets

Each parent maps to at least one child case. "Build packets" names the build packets of spec 147 that own its cases. A case with a test on main names the packet that reruns it.

| Parent | Group | Index | Child cases | Count | Build packets |
|---|---|---|---|---|---|
| AT-02 | 06 | 4 | AT-02.1–AT-02.60 | 60 | I4-01, I4-02, I4-05, I4-06, I4-07, I4-08 |
| AT-03 | 06 | 4 | AT-03.1–AT-03.10 | 10 | I4-01, I4-02 |
| AT-12 | 06 | 4 | AT-12.1–AT-12.49 | 49 | I4-05, I4-06, I4-07, I4-08 |
| AT-51 | 06 | 4 | AT-51.1–AT-51.6 | 6 | I4-01, I4-02 |
| AT-25 | 06 | 4 | AT-25.1–AT-25.10 | 10 | I4-12b, I4-13 |
| AT-26 | 06 | 4 | AT-26.1–AT-26.11 | 11 | I4-12a, I4-12b |
| AT-27 | 06 | 4 | AT-27.1–AT-27.22 | 22 | I4-12a, I4-12b, I4-13 |
| AT-95 | 06 | 2 (team board, comments and team change in 3, restore in 4) | AT-95.14, AT-95.31–AT-95.35 | 6 | I4-12a, I4-12b |
| AT-120 | 06 | 4 | AT-120.1–AT-120.218 | 218 | I4-12c, I4-14, I4-15b |
| AT-121 | 06 | 4 (reports in 5, exports in 6) | AT-121.1–AT-121.68 | 68 | I4-12a, I4-12c, I4-13 |
| AT-141 | 06, by a DEC | 3. Bulk archive in 4 (DEC-52.5) | AT-141.53–AT-141.71 | 19 | I4-14 |
| AT-143 | 06, by a DEC | 3. Owner transfer in 4 (DEC-52.9) | AT-143.20–AT-143.26 | 7 | I4-10, I4-11 |
| AT-54 | 06 | 3 (projects, risks in 4) | AT-54.12–AT-54.30 | 19 | I4-15a, I4-15b, I4-16b |
| AT-55 | 06 | 3 (projects, risks in 4) | AT-55.45–AT-55.134 | 90 | I4-15b, I4-16b |
| AT-56 | 06 | 3 (required in 4) | AT-56.14–AT-56.39 | 26 | I4-15a, I4-15b, I4-16b |
| AT-57 | 06 | 3 (projects, risks in 4, reports in 5) | AT-57.14–AT-57.23 | 10 | I4-15a, I4-15b, I4-16b |
| AT-58 | 06 | 3 (projects, risks in 4) | AT-58.17–AT-58.37 | 21 | I4-15a, I4-15b |
| AT-59 | 06 | 3 (projects, risks in 4) | AT-59.8–AT-59.16 | 9 | I4-15a |
| AT-60 | 06 | 3 (projects, risks in 4) | AT-60.21–AT-60.31 | 11 | I4-15a, I4-15b |
| AT-62 | 06 | 2 (team board in 3, project page and archive in 4) | AT-62.38–AT-62.53 | 16 | I4-03, I4-04, I4-05, I4-07, I4-12a, I4-12b |
| AT-130 | 06 | 2 (team board and two-board samples in 3, project page sample in 4, export running in 6, final in 7) | AT-130.12 | 1 | I4-17 |
| AT-93 | 06 | 4 | AT-93.1–AT-93.35 | 35 | I4-04, I4-12c, Manual |
| AT-98 | 06 | 2 (risks/issues in 4) | AT-98.16–AT-98.21 | 6 | I4-07, I4-08 |
| AT-137 | 06, by a DEC | 2 (CSV in 6). AT-137.12 in 4 (DEC-54.1) | AT-137.12, AT-137.14 | 2 | I4-07 |
| AT-14 | 03 | 1 (grant management in 4) | AT-14.1–AT-14.27 | 27 | I4-09b, I4-11 |
| AT-19 | 03 | 4 | AT-19.1–AT-19.26 | 26 | I4-10, I4-11 |
| AT-24 | 03 | 1 (membership and role changes and suspension in 2, grant change in 4) | AT-24.10–AT-24.15 | 6 | I4-09b |
| AT-38 | 03 | 1 (write attempts and task read in 2, comments in 3, archive, progress updates and risks/issues in 4) | AT-38.17–AT-38.64 | 48 | I4-01, I4-02, I4-05, I4-06, I4-07, I4-08, I4-09b, I4-10, I4-12a, I4-12b, I4-15b |
| AT-39 | 03 | 1 (membership and downgrade in 2, ownership transfer and historical references in 4) | AT-39.6–AT-39.10 | 5 | I4-10 |
| AT-70 | 03 | 3 (projects, risks in 4) | AT-70.11–AT-70.25 | 15 | I4-15a, I4-16b |
| AT-71 | 03 | 3 (risks in 4) | AT-71.11–AT-71.20 | 10 | I4-15a |
| AT-74 | 03 | 4 | AT-74.1–AT-74.13 | 13 | I4-15b, I4-16b |
| AT-76 | 03 | 4 (dashboard in 5, PDF and CSV in 6) | AT-76.1–AT-76.15 | 15 | I4-15b, I4-16b |
| AT-77 | 03 | 4 (reports in 5) | AT-77.1–AT-77.4 | 4 | I4-15a |
| AT-78 | 03 | 3 (archive revision checks in 4, export jobs in 6) | AT-78.6–AT-78.11 | 6 | I4-12a, I4-12b, I4-14 |
| AT-83 | 03 | 2 (team board in 3, project page in 4) | AT-83.6–AT-83.7 | 2 | I4-03 |
| AT-85 | 03 | 4 | AT-85.1–AT-85.8 | 8 | I4-03, I4-15b |
| AT-87 | 03 | 3 (progress update and project page in 4) | AT-87.6–AT-87.12 | 7 | I4-05, I4-06, I4-07 |
| AT-88 | 03 | 2 (grant removal in 4) | AT-88.10–AT-88.17 | 8 | I4-09b, I4-10, I4-09a (machinery, no own case) |
| AT-91 | 03 | 4 (dashboards and reports in 5, PDF and CSV in 6) | AT-91.1–AT-91.28 | 28 | I4-04 |
| AT-102 | 03 | 2 (grant removal in 4) | AT-102.12–AT-102.16 | 5 | I4-09b, I4-09a (machinery, no own case) |
| AT-103 | 03 | 4 (PDF and CSV in 6) | AT-103.1–AT-103.21 | 21 | I4-04, I4-10 |
| AT-106 | 03 | 2 (bulk team change in 3, RAG change in 4) | AT-106.25–AT-106.60 | 36 | I4-04, I4-09b, I4-10, I4-12b |
| AT-107 | 03 | 2 (team board in 3, grant removal and project page in 4) | AT-107.21–AT-107.38 | 18 | I4-09b, I4-10, I4-16a, I4-16b, I4-09a (machinery, no own case) |
| AT-01 | Regression | 2 | AT-01.8–AT-01.10 | 3 | I4-02 |
| AT-15 | Regression | 1 (tasks in 2, comments in 3) | AT-15.14–AT-15.17 | 4 | I4-09b |
| AT-28 | Regression | 2 | AT-28.12–AT-28.22 | 11 | I4-01, I4-02, I4-04, I4-05, I4-07 |
| AT-37 | Regression | 2 | AT-37.12–AT-37.34 | 23 | I4-05, I4-07, I4-09b, I4-04 (the RAG reason limit, in AT-93.8 to AT-93.11) |
| AT-45 | Regression | 5 | AT-45.1–AT-45.2 | 2 | I4-05, I4-09b |
| AT-92 | Regression | 2 (team board in 3) | AT-92.26–AT-92.27 | 2 | I4-19 |
| **Total** | | **50 parents** | | **1085** | |

### 11.2 Basis and planned evidence

| Kind | Count |
|---|---|
| Basis C | 1024 |
| Basis P | 61 |
| Evidence: a test on main at `17d294d` | 15 |
| Evidence: an Increment 4 build packet | 1069 |
| Evidence: Manual (section 13) | 1 |
| **Total** | **1085** |

The regression parents of section 10 (AT-01, AT-15, AT-28, AT-37, AT-45, AT-92) hold 45 of these cases. Question Q1 asks whether they count toward Increment 4 acceptance.

AT-92.26 and AT-92.27 rerun the tests of AT-92.8 and AT-92.23 of the earlier catalogues with the C basis (open item 19). Until a DEC answers Q1, they count twice across the catalogues. Every total of section 11 and of the packet files includes them. The distinct coverage across the three catalogues is therefore 1083 Increment 4 cases plus the earlier cases.

### 11.3 Cases for each build packet

Each case counts once. A case with a test on main counts for the packet that reruns it. A manual case counts under Manual only.

| Build packet | Cases |
|---|---|
| I4-01 | 26 |
| I4-02 | 16 |
| I4-03 | 11 |
| I4-04 | 93 |
| I4-05 | 61 |
| I4-06 | 8 |
| I4-07 | 85 |
| I4-08 | 8 |
| I4-09a | 0 |
| I4-09b | 71 |
| I4-10 | 51 |
| I4-11 | 7 |
| I4-12a | 37 |
| I4-12b | 49 |
| I4-12c | 227 |
| I4-13 | 53 |
| I4-14 | 22 |
| I4-15a | 59 |
| I4-15b | 174 |
| I4-16a | 4 |
| I4-16b | 19 |
| I4-17 | 1 |
| I4-19 | 2 |
| Manual | 1 |
| **Total** | **1085** |

I4-00 (packet 148) and I4-18 (this packet) are docs packets and own no case. I4-09a builds the before-state machinery that the I4-09b cases of AT-88, AT-102 and AT-107 run on. The spec 147 acceptance mapping names I4-09a for AT-88, AT-102 and AT-107, so section 11.1 shows it in their rows. I4-09a owns no case of its own, and its tests can serve as more evidence for these cases. I4-19 is the acceptance run. It owns the AT-92 regression cases, because no build packet of spec 147 names AT-92.

## 12. Parts that a later increment covers, and parts with no packet

These parts give no Increment 4 case. Each row names the later increment and the deciding source.

| Parent | Part | Later increment | Source |
|---|---|---|---|
| AT-45 | Sentences 1 and 2, the zero-task handling, the reporting timezone and the elapsed-time interpretation | 5 | 06 index "5". Spec 147, "Cases with no packet in Increment 4" |
| AT-46, AT-47, AT-52, AT-94 | The dashboard and report parts | 5 | 06 index. Spec 147, "Cases with no packet in Increment 4" |
| AT-51 | "Attention indicators do not set project status" | 5 | TEST-01. 06 section 2.3, Increment 5 row: the five attention indicators |
| AT-57 | Bullet 1: a retired field leaves new reports | 5 | 06 index "3 (projects, risks in 4, reports in 5)". Spec 147, "Cases with no packet in Increment 4" |
| AT-76 | The viewer dashboard | 5 | 06 index "4 (dashboard in 5, PDF and CSV in 6)" |
| AT-76 | The PDF and the CSV | 6 | 06 index "4 (dashboard in 5, PDF and CSV in 6)" |
| AT-77 | The report filter, sort and group requests | 5 | 06 index "4 (reports in 5)". Spec 147: no Increment 4 route filters projects by a custom field |
| AT-78 | The refusal of the CSV and PDF downloads with an invitation to regenerate, and the queued, running and completed job cases | 6 | 06 index "3 (archive revision checks in 4, export jobs in 6)" |
| AT-91 | The current rating on dashboards and reports | 5 | 06 index "4 (dashboards and reports in 5, PDF and CSV in 6)" |
| AT-91 | The current rating in the PDF and the CSV | 6 | 06 index "4 (dashboards and reports in 5, PDF and CSV in 6)" |
| AT-103 | The RAG history in the CSV and PDF exports | 6 | 06 index "4 (PDF and CSV in 6)" |
| AT-121 | Dashboards, on-screen reports, attention flags and the lifecycle status filter of reports | 5 | 06 index "4 (reports in 5, exports in 6)" |
| AT-121 | CSV rows, PDF entries, `filters_json` and the report metadata | 6 | 06 index "4 (reports in 5, exports in 6)". 02-reporting, section 9.2 |
| AT-130 | The run "with an export running" | 6 | 06 index, DEC-47.5 |
| AT-130 | The final measurement | 7 | 06 index |
| AT-137 | The CSV identifier bullets | 6 | 06 index "2 (CSV in 6)" |
| AT-64 | No Increment 4 part. The Increment 2 row of 06 names "AT-62 and AT-64" for the live project page, but the 06 index gives AT-64 no Increment 4 part | None | 06 index "2 (comment notifications in 3)". Spec 147, "Cases with no packet in Increment 4" |
| AT-108 | AT-108.33, the shared storage after a sign-in in a new tab. No Increment 4 packet stores shared data in the browser | The first packet that stores shared data | DEC-50.10. Spec 147, "Cases with no packet in Increment 4" |
| PUB-04 (P) | The blocked-work prompt. No selected DEC adopts it | None | 01-work-management, PUB-04. Spec 147, "Cases with no packet in Increment 4" |
| AT-39 | The downgrade sentence (P) | 2 (earlier) | 06 index "1 (membership and downgrade in 2, ...)" |

The new cases of spec 147, "Cases with no packet in Increment 4", are in this catalogue:

- AT-141: the bulk archive cases AT-141.53 to AT-141.71 (I4-14).
- AT-143: the owner transfer cases AT-143.20 to AT-143.26 (I4-10, I4-11).
- AT-64: no case. The row above records the reason.

## 13. Manual cases

David runs these cases on the local stack and records the result.

| Case | What David must do |
|---|---|
| AT-93.32 | Start the dev stack on the I4-17 fixture data (planned). Sign in as the dev-seed administrator. Open the project page of a Red, an Amber, a Green and a Not rated project. For each, record that the badge shows the rating text and a colour together. Record pass or fail, the commit and the browser version |

## 14. Open items

These items are not answered here. The acceptance run (I4-19) or a later packet handles them. Items 1 to 8 and item 27 also have a question in section 15.

1. Regression rows: spec 147 maps regression rows of AT-01, AT-15, AT-28, AT-37 and AT-45 sentence 3 to Increment 4. The 06 index gives these parents no Increment 4 part. AT-92 has a regression row for note 12, which DEC-61.2 makes C. Section 10 holds their cases (Q1).
2. Fixture data: 06, sections 5.10, 5.13 and 5.14, say to use FIX-01 data. DEC-55.5 accepts the access fixture for the Increment 3 cases only. I4-17 adds the Increment 4 fixture data. The AT-121 cases name the I4-17 fixture (planned), because FIX-01 asks for every D-06 combination (Q2).
3. PUB-01, PUB-02 and PUB-03 have no parent test of their own. AT-12 names PUB-01 (DEC-02) as a source, so the correction, withdrawal and restoration cases are under AT-12. The row item "Correction does not inadvertently refresh progress age" has no parent either. AT-12.12 is its case (Q3). The PR-02 name, description and date order cases are under AT-02 for the same reason (AT-02.55 to AT-02.60).
4. AT-121 asks for a check of the three archive scopes in My tasks and search. DEC-62.5 gives these two views two values: Unarchived only and Include archived. Archived only is the archived view (DEC-62.6). The catalogue checks Archived only through the archived task lists (Q4).
5. AT-141: the parent text says "Bulk archive of Done tasks is not part of this test". DEC-52.5, the Increment 3 catalogue section 10 and spec 147 still map bulk archive to AT-141. The catalogue writes the cases under AT-141, as spec 147 asks (Q5).
6. AT-77 names report and list requests that filter, sort or group by a field key. No Increment 4 route filters, sorts or groups projects or risks/issues by a custom field (spec 147, section f). The Increment 4 part therefore holds the definition requests only (Q6). Spec 147 also maps AT-77 to the value requests of I4-15b. The catalogue has no I4-15b case for AT-77. No Increment 4 value route takes a field key from a viewer request, so no source names an outcome.
7. AT-56: CF-05 exempts archive and restore, access and ownership management, and PUB-01 correction and withdrawal. DEC-62.14 adds the RAG route. AT-56 does not name these exemptions. TEST-01 lets new cases reference the CF rules, so AT-56.27 to AT-56.30 and AT-56.33 to AT-56.39 test them (Q7).
8. AT-62: 06 names "archive" for the live boards. No C rule names the event of a restore (spec 147, section h). AT-62.49 and the restore case AT-62.52 follow DEC-62.8 and spec 147. AT-62.49 is P (Q8).
9. AT-120: LIF-03 states "Open" as Planned, Active or On Hold, and "Closed" as Completed or Cancelled. Each Open or Closed case names every state of its column, because each state gets the same outcome. The case passes only when it passes in each named state.
10. AT-120: the I4-12c suite reuses Increment 3 tests for the task rows of the Open and Closed columns (spec 147, section e). This catalogue cites I4-12c for every AT-120 case. The acceptance run replaces the label with the tests that I4-12c names.
11. AT-120: the row "Organisation custom field values on the project" needs the project values of I4-15b. Spec 147 places I4-12c after I4-15b for this reason.
12. AT-93.27: the change after a restore needs the restore route of I4-12b. The case cites I4-12c, which runs after it. AT-93.22 to AT-93.25 can set the archive flag with SQL in I4-04.
13. AT-106: the RAG change runs before the transfer route exists. I4-04 sets the downgrade and the owner transfer with SQL, as packet 120 does (DEC-55.3, spec 147, section d). I4-09b and I4-10 repeat the scenarios through their routes.
14. AT-106 and DEC-50.6: an owner or administrator write never depends on a grant. The grant removal cases of the RAG change and the restore prove the commit order only. The grantee task edit pair is the DEC-50.6 case. The cases AT-106.37 and AT-106.38 rerun their test on main, which uses a team grant.
15. AT-107.29 and AT-107.30 test a visibility change. 03 names only a grant removal. Spec 147, section d, adds the visibility test. The cases are P (item 27).
16. AT-88 and AT-102: the 5-second value of AC-27 rule 18 stays P (DEC-62.18). Their 5-second cases are P.
17. AT-83.7: 03 does not name the denied subscription of an unreadable project page. AC-27 rules 2 and 4 decide it, so the case is C.
18. AT-39: "historical references" stays P (DEC-62.3). AT-39.8 and AT-39.9 are P.
19. AT-92.8, AT-92.23, AT-92.24 and AT-92.25 of the earlier catalogues keep the basis P (note 12). DEC-61.2 makes note 12 C. The earlier catalogues do not change. For Increment 4, AT-92.26 replaces AT-92.8, and AT-92.27 replaces AT-92.23. Each runs the same test with the C basis. AT-92.24 and AT-92.25 get no Increment 4 case. This catalogue writes the note 12 regression for the two reorder answers only, and question Q1 covers the regression scope.
20. AT-137.12: at `17d294d`, `api/tests/test_search_api.py::test_text_and_ri_terms` shows the text matches of an `RI-` term, but main has no risk/issue record to leave out. I4-07 adds the case with a risk/issue present.
21. AT-130.12 needs the AT-130 tool with a project page sample. I4-17 adds it. As for AT-130.11 and AT-130.13, the quiet-host run of the acceptance run gives the result.
22. AT-74 names "the risk/issue's named responsible person". DEC-62.10 allows a Portfolio viewer as the responsible person. AT-74.5 uses a Contributor, the case that AT-74 can deny on authority alone. A viewer is denied by AC-02 in any case.
23. AT-91.11 and AT-91.12: a suspended owner cannot use a session for protected requests (AT-24, OPS-02). The cases check the denial and the unchanged rating, not the status code.
24. AT-143: the transfer itself is AT-19. AT-143 holds only the handover parts: the transfer from the inactive-owner list and the list action.
25. AT-12.12 and AT-45: the stale flag of M-05 comes with the dashboards in Increment 5 (spec 147, section a). The Increment 4 cases check the publication time, not the flag.
26. The planned evidence names no test of a build packet. A build packet test plan maps its tests to these case IDs. The acceptance run (I4-19) records each test or a gap.
27. Some cases are P because no C text decides them. Question Q9 asks David to accept them:
    - Access triggers or writes that the parent text does not name. Spec 147, sections d and e, adds them:
        - AT-24.12 and AT-24.13: a visibility change.
        - AT-88.16 and AT-88.17: a visibility change and an owner transfer.
        - AT-106.52, AT-106.53 and AT-106.57 to AT-106.60: the restore-first order and the grant removal pair of a project restore.
        - AT-107.29 and AT-107.30: a visibility change.
        - AT-107.35: a "Contributors only" mark on a task field.
        - AT-107.36 to AT-107.38: the purge after an owner downgrade.
    - Outcomes that only a "New" statement of spec 147 gives:
        - AT-14.8 and AT-14.9: the refusal of a grant to a retired team. DEC-32.1 says only that such a grant gives no access.
        - AT-14.17 and AT-19.19: the `admin_audit` row. OPS-03 and DEC-28.5 decide the off-host security log.
        - AT-141.55: the reason class `invalid` of the preview.
        - AT-70.22 to AT-70.25: the refusal of "show on cards" for project and risk/issue fields. CF-06 gives the setting to task fields only, but it does not decide the refusal.
        - AT-106.35, AT-106.36, AT-106.43 and AT-106.44: the RAG change that commits in both orders against a grant removal.
        - AT-91.24: no `access.changed` outbox row after a RAG change. DEC-61.1 decides only that access does not change.
    - The revocation-first restore cases AT-106.49 to AT-106.51 and AT-106.54 to AT-106.56 stay C. DEC-62.13 ties the restore to AC-28 rule 5 and AT-106.

## 15. Questions for David

Each question names a real inconsistency or an open rule in 06, 03, 07 or spec 147. This catalogue does not answer them. A later DEC packet records the answers.

- **Q1. Regression parents without an Increment 4 index part.**
  - Facts: the 06 index is the C source of the planned increment (06, section 5.2). It gives AT-01, AT-15, AT-28, AT-37, AT-45 and AT-92 no Increment 4 part.
  - Facts: the acceptance mapping of spec 147 (P, DEC-62.18) names regression rows for AT-01, AT-15, AT-28, AT-37 and AT-45 sentence 3. DEC-61.2 makes the hidden neighbour rule of AT-92 C.
  - Facts: the stale RAG write and the new text limits are new features of Increment 4. TEST-01 maps a case to the first increment that delivers its feature.
  - Options: A. a DEC revises the index entries of these parents to name their Increment 4 parts, as DEC-50.3 and DEC-50.4 did. B. a DEC accepts the section 10 cases as Increment 4 cases without an index change. C. section 10 stays regression evidence that does not count toward acceptance.
  - Recommendation: A, because the index is the C source.
- **Q2. Fixture data of the Increment 4 cases.**
  - Facts: 06, sections 5.10, 5.13 and 5.14, say to use FIX-01 data. DEC-55.5 accepts the access fixture with the rows of each test for the Increment 3 cases only.
  - Facts: no Increment 4 fixture exists on main. I4-17 adds it. FIX-01 asks for every D-06 combination in each lifecycle status.
  - Options: A. a DEC extends DEC-55.5 to Increment 4. The AT-121 cases still use the I4-17 fixture, and the I4-17 data gets its own tests. B. the acceptance run repeats every case on the I4-17 fixture.
  - Recommendation: A, because each test states its rows, and B needs new tests for every case.
- **Q3. Correction, withdrawal and PR-02 cases without their own parent.**
  - Facts: PUB-01, PUB-02 and PUB-03 have no AT-nn. AT-12 names PUB-01 (DEC-02) as a source. The row item "Correction does not inadvertently refresh progress age" has no parent.
  - Facts: the PR-02 edits of the name and the description, and the date order rule, have no parent either. The catalogue puts them under AT-02 (AT-02.55 to AT-02.60).
  - Options: A. a DEC accepts AT-12 and AT-02 as the parents of these cases. B. a DEC adds a parent test for PUB-01 to PUB-03, as DEC-55.2 did for Increment 3. A later round moves the cases.
  - Recommendation: A, because AT-12 already names PUB-01, AT-02 names the project records, and no case ID changes.
- **Q4. Archived only in My tasks and search.**
  - Facts: AT-121 (C, D-06) asks for a check of the three archive scopes in My tasks and search. DEC-62.5 gives these views Unarchived only and Include archived. Archived only stays in the archived views (DEC-62.6).
  - Options: A. a DEC states that the archived task lists are the Archived only check of AT-121 for these views. B. Increment 4 adds Archived only to My tasks and search, against DEC-62.5.
  - Recommendation: A, because DEC-62.5 is C and the archived views use the same D-06 table.
- **Q5. Bulk archive under AT-141.**
  - Facts: AT-141 says "Bulk archive of Done tasks is not part of this test. It comes in Increment 4 (DEC-52.5)." The Increment 3 catalogue, section 10, and spec 147 map bulk archive to AT-141 in Increment 4.
  - Options: A. a DEC adds a parent test for bulk archive and a later round moves AT-141.53 to AT-141.71 to it. B. a DEC revises the AT-141 bullet, so that its Increment 4 part is bulk archive.
  - Recommendation: B, because the case IDs stay, and BK-01 and BK-02 already hold the rules of both.
- **Q6. AT-77 list requests in Increment 4.**
  - Facts: AT-77 names report and list requests that filter, sort or group by a "Contributors only" field key. No Increment 4 route filters, sorts or groups projects or risks/issues by a custom field. The index places only "reports" in Increment 5.
  - Facts: spec 147 maps AT-77 to the value requests of I4-15b too. The catalogue has no I4-15b case for AT-77. No Increment 4 value route takes a field key from a viewer request, so no source names an outcome. The value reads of a viewer are AT-76 cases.
  - Options: A. a DEC states that the definition requests are the whole Increment 4 part, and the list part comes with the report filters in Increment 5. B. an Increment 4 packet adds a custom field filter to a project or risk/issue list.
  - Recommendation: A, because B adds a feature that no Increment 4 rule asks for.
- **Q7. CF-05 exemptions as AT-56 cases.**
  - Facts: AT-56 bullet 4 says that the next edit requires a value. CF-05 exempts archive and restore, access and ownership management, and PUB-01 correction and withdrawal. DEC-62.14 exempts the RAG route. AT-56 does not name them.
  - Options: A. a DEC accepts AT-56.27 to AT-56.30 and AT-56.33 to AT-56.39 as AT-56 cases. B. the exemptions stay outside the catalogue, as packet tests.
  - Recommendation: A, because only child cases count toward acceptance, and CF-05 is C.
- **Q8. Live event of a restore.**
  - Facts: AT-62 names archive. DEC-62.8 states the `column.changed` event of a project restore. No C rule states the event of a task restore. Spec 147 gives it as P.
  - Options: A. a DEC confirms the task restore event of spec 147, section h, so that AT-62.49 becomes C. B. AT-62.49 stays a P case.
  - Recommendation: A, because a restore is the reverse of an archive, which AT-62 names.
- **Q9. Cases that neither the parent text nor a C rule decides.**
  - Facts: AT-24 names a membership, grant or role change. AT-24.12 and AT-24.13 test a visibility change. AC-03 and AC-04 (C) decide the read after it.
  - Facts: AT-88 names a grant removal, a team membership removal, a downgrade and a suspension. AT-88.16 and AT-88.17 test a visibility change and an owner transfer. AC-27 rule 17 (C) names both as re-check triggers.
  - Facts: AT-106 names a project-link move, a bulk team change and a RAG change. DEC-62.13 ties the restore to AC-28 rule 5 and AT-106. No C text names the restore-first order or the grant removal pair of a restore (AT-106.52, AT-106.53, AT-106.57 to AT-106.60).
  - Facts: AT-107 names a grant removal and a "Contributors only" mark on a field that a viewer sees. AT-107.29 and AT-107.30 test a visibility change. AT-107.35 tests a mark on a task field. AT-107.36 to AT-107.38 test the purge after an owner downgrade. AC-29 rules 1 and 2 (C) state the purge rule.
  - Facts: spec 147 marks these outcomes "New", and no C rule states them:
    - the retired-team refusal (AT-14.8, AT-14.9)
    - the `admin_audit` row (AT-14.17, AT-19.19)
    - the reason class `invalid` (AT-141.55)
    - the "show on cards" refusal (AT-70.22 to AT-70.25)
    - the RAG change against a grant removal (AT-106.35, AT-106.36, AT-106.43, AT-106.44)
    - no `access.changed` outbox row after a RAG change (AT-91.24).
  - Options: A. a DEC accepts these cases and their outcomes, so that they become C. B. the cases stay P, and they do not count toward acceptance until a DEC accepts them.
  - Recommendation: A, because C rules decide the nearest outcome of each case, and spec 147 states the rest.
