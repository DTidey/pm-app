# Add the risks and issues screen

**Spec file:** `docs/specs/162-risks-issues-screen.md`  
**Spec slug:** risks-issues-screen  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-31

## Problem statement

- Packet 159 (I4-07) added the risks and issues API. The project page shows no risk/issue yet.
- Every reader of a project must read its register of risks and issues, Portfolio viewers included (01 section 2.1, AC-02, AC-04).
- The project page must show separate unresolved risk and issue counts (02, `risk_count` and `issue_count`).
- The owner and administrators must create risks/issues and manage them on the page (AC-11). A text change is a PUB-01 correction with a reason (DEC-62.2).
- Administrators must see withdrawn records, restore them and read the retained text (AC-20).
- An open page must drop a withdrawn record with no reload (AC-27 rule 11, AC-29).
- This packet is build packet I4-08 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.
- The build plan pairs I4-08 with I4-06 (the written updates screen) in one PR. I4-06 merged alone as PR #233, because I4-08 waited for the I4-07 API. So this packet has its own PR.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| Section 2.1 | C | 01-work-management | The register shows each risk/issue with its kind, title, description, responsible person, status and action notes |
| DEC-10 | C | 07-decision-register | The kind and a nonblank title are required. The default status is Open. The statuses are Open, In Progress and Closed. A risk/issue is never a card |
| DEC-27(7) | C | 07-decision-register | Each row and the detail show the `RI-` display ID (AT-98) |
| DEC-62.2 | C | 07-decision-register | A text change is a correction with a reason. A kind, status or responsible person change is a managed edit without a reason. The screen sends them separately |
| DEC-62.10 | C | 07-decision-register | The responsible person picker offers the candidates of `responsible-candidates` only |
| DEC-62.11 | C | 07-decision-register | Title 250, description 20,000, action notes 10,000, reason 500 characters, with counters and no truncation |
| DEC-62.18 | C | 07-decision-register | Builds I4-08 as spec 147 designs it, with the P details of "Changes to P statements of spec 147" |
| PUB-01 | C | 01-work-management | The owner and administrators correct and withdraw with a reason. Readers see an "Edited" marker. Administrators restore |
| PUB-03 | C | 01-work-management | Ordinary readers never see a withdrawn risk/issue or retained text |
| AC-02 | C | 03-access-control | A Portfolio viewer reads the register with no write control (AT-38) |
| AC-04 | C | 03-access-control | The register follows project visibility. The screen reads it through the project routes only |
| AC-11 | C | 03-access-control | Only the owner with the Contributor role and administrators get the write controls. A responsible person gets none |
| AC-20 | C | 03-access-control | Only administrators get the withdrawn list, Restore and the revisions |
| AC-27 rule 11, AC-29 | C | 03-access-control | A `project.changed {change: withdrawn}` frame makes every open page read again. A failed read after a withdrawal shows no record |
| LIF-03 | C | 01-work-management | Create and managed edit only on a project that is not archived. Correct and withdraw in every state |
| CF-12 | C | 01-work-management | The owner and administrators read the history of a record |
| CON-01 | C | ARCHITECTURE.md | A stale edit, correction or withdrawal keeps the user input and shows the conflict |
| 02 counts | C | 02-reporting | The page shows separate unresolved risk and issue counts |

## Scope

In scope:

- The register section of the project page: the counts, the filters, the table with Load more and the detail of one record.
- The create, edit, correct, withdraw and restore Dialogs, with the responsible person picker.
- The history Dialog (owner and administrators) and the revisions Dialog (administrators).
- The administrator list of withdrawn records.
- The live reload on `project.changed {change: risks_issues}` and `{change: withdrawn}`.
- The neutral history text of the five `risk_issue.*` actions in `ProjectHistory.tsx`.

Out of scope / non-goals:

- Custom fields on risks/issues (I4-15b, I4-16b), the access screen (I4-11), the archive screens and search.
- Any API change, migration or new dependency. Main has every route and field that the screen needs.
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main holds the nine routes of packet 159, `ProjectView.risk_count` and `ProjectView.issue_count`.
- Main holds the `project:` topic of packet 153 and the update screen of packet 160.
- The manager view of `GET /api/v1/projects/{project_id}` (the answer with `revision`) goes only to the owner and administrators.

## Proposed behavior / API

### Public interface

- `web/src/riskIssuesApi.ts` (new): the types and calls of the packet 159 routes.
- `web/src/RiskIssueRegister.tsx` (new): the register section.
- `web/src/RiskIssueTables.tsx` (new): the register table and the administrator list of withdrawn records.
- `web/src/RiskIssueDetail.tsx` (new): the detail of one record and its live reread.
- `web/src/RiskIssueDialogs.tsx`, `web/src/RiskIssueFields.tsx` and `web/src/riskDraft.ts` (new): the Dialogs, their fields, checks and request bodies.
- `web/src/ResponsiblePicker.tsx` (new): the responsible person picker.
- `web/src/RiskIssueRecords.tsx` (new): the revisions and history Dialogs.
- `web/src/usePagedList.ts` (new): the list rules of `useUpdateList.ts`, shared by both sections. `useUpdateList.ts` keeps its interface.
- `web/src/ProjectOverview.tsx`: shows the section and routes the live changes to it.
- `web/src/ProjectHistory.tsx`: the history text of the five `risk_issue.*` actions. The list chooses the texts, not the action. In the history Dialog of a risk/issue, an unknown or incomplete entry shows "made a change." In the project history, it shows the packet 158 text "changed the project."
- `web/src/historyContract.ts` (new): the API contract of each history action. An entry shows the text of its action only when it meets that contract.
- `web/src/api.ts`: the `422 correction_with_managed_edit` body gives the result `mixed-edit`.
- `web/src/projectsApi.ts`: `ProjectDetail` gets `risk_count` and `issue_count`.

### The section

- Heading "Risks and issues". Every reader of the project sees it.
- The counts "Unresolved risks" and "Unresolved issues" come from `risk_count` and `issue_count` of the project read.
- The filters "Filter by kind" (Risks and issues, Risks, Issues) and "Filter by status" use the `kind` and `status` parameters of the API.
  - The status choices are "Unresolved (Open and In progress)", Open, In progress, Closed and "All statuses".
  - "Unresolved" sends no status, so the API default applies. "All statuses" sends the three statuses.
  - The API offers no sort. The register is newest display number first, as the API answers.
  - A filter change drops the shown rows and their cursor at once. So Load more never sends a cursor of the old filter, and a failed read shows no old row.
  - A filter change is an explicit user action (SES-01 implementation item 3). Its first read sends `X-PM-Interaction: user`.
- The table "Risks and issues register" shows one row for each record: ID, Kind, Title, Status, Responsible person, Updated and the button "Open".
  - A corrected record shows the "Edited" Badge after its title.
  - A suspended responsible person shows as "`<name>` (No longer active)". No person shows "Not set".
- "Load more risks and issues" reads the next page while `next_cursor` is set.
- No row gives "No risk or issue matches the filters."
- A failed read shows "The risks and issues did not load. Try Refresh." Refresh of the page reads the register again.

### The detail

- "Open" shows the detail under the table. Its heading is "`RI-n`: `<title>`", and it gets the focus.
- The detail shows the ID, the kind, the status and the responsible person.
- It shows the creation time and author, the update time and the "Edited" marker with its time. It also shows the description and the action notes as plain text.
- "Close details" closes it.

### Controls by role and state

| Reader | New risk or issue, Edit | Correct text, Withdraw, History | Withdrawn list, Restore, Revisions |
|---|---|---|---|
| Owner (Contributor), project not archived | Yes | Yes | No |
| Owner, archived project | No | Yes | No |
| Administrator, project not archived | Yes | Yes | Yes |
| Administrator, archived project | No | Yes | Yes |
| Contributor who is not the owner, a responsible person included | No | No | No |
| Portfolio viewer | No | No | No |

- The page knows the owner and administrators by the manager view. An administrator has the role `service_administrator`. The server checks each request again.
- LIF-03 allows a create and a managed edit in the Open and Closed lifecycle states. So only the archive flag hides them.

### The Dialogs

- New risk or issue: Kind, Status, Responsible person, Title, Description and Action notes. The button is "Create".
- Edit (a managed edit): Kind, Status and Responsible person. The button is "Save changes". The PATCH names only the changed fields, with no reason. No change shows "Change the kind, the status or the responsible person first."
- Correct text (a correction): Title, Description, Action notes and Reason. The button is "Save correction". The PATCH names only the changed text fields and the reason. No change shows "Change the title, the description or the action notes first."
- Withdraw: Reason. The button is "Withdraw".
- Restore (administrators): Reason. The button is "Restore".
- The local checks:
  - A blank title shows "Enter a title." A blank reason shows "Enter a reason."
  - A text over its limit shows "The `<text>` is too long. Remove `n` characters."
  - Nothing is sent. Every text field shows a counter and has no `maxLength`.
- An edit, a correction and a withdrawal send `If-Match` with the revision of the shown record. A restoration sends none.
- An empty description or action notes text clears the stored text (null).
- On success the Dialog closes, and the status line says "`RI-n` created.", "saved.", "corrected.", "withdrawn." or "restored.". The register and the project read again.
- The answers:
  - `409 revision_conflict` (CON-01): the input stays. The `current` record of the answer becomes the base. A field counts as an edit only while its value differs from the old base. Every other field takes its value from the new base. So the next save names only the edits of the user. The message is "Someone changed the risk or issue after you opened it. Your input is kept. Save again to replace the current version."
  - `409 risk_issue_withdrawn`: "This risk or issue is withdrawn." The record leaves the page.
  - `409 risk_issue_not_withdrawn`: "This risk or issue is not withdrawn."
  - `404`: "This risk or issue is no longer available." The record leaves the page. A create `404` says "This project is no longer available."
  - `403`: "You cannot change this risk or issue." or "You cannot add a risk or issue to this project." The project page reads again.
  - `422` validation: "Check the fields." `422 invalid_reference`: "This person cannot be the responsible person. Choose another person."
  - `422 correction_with_managed_edit`: "Correct the text and change the other fields in separate saves."
  - `503 write_conflict_retry`: "The server was busy, and nothing changed. Try again." Any other failure: "The change was not saved. Try again."
- Each refusal keeps the input.
- The detail can stop showing the record while an Edit, Correct or Withdraw Dialog is open. The Dialog then shows only "This risk or issue is no longer available.", and Save is disabled.
- Focus goes into the Dialog. When it closes, the focus goes back to the button that opened it. After a withdrawal or a restoration it goes to the section heading.

### The responsible person picker

- "Find a person" and "Search people" read `responsible-candidates?q=`, 20 to a page, with "Load more people".
- Each candidate has the button "Choose `<name>`". "Clear responsible person" removes the choice.
- A refused search shows "You cannot choose a responsible person for this project." and offers nobody.

### Administrator views and the history (AC-20, CF-12)

- "Show withdrawn risks and issues" reads `include_withdrawn=true` and shows only the withdrawn records.
- A page with no withdrawn record and a further page shows "No withdrawn risk or issue on this page." above Load more.
- Each row shows the ID, the kind, the title, the withdrawal time and actor and the reason, with Restore and Revisions.
- The revisions Dialog lists the revisions oldest first, each with its kind, time, actor, reason, title, description and action notes.
- The history Dialog (owner and administrators) lists the entries newest first with neutral text:
  - "created the risk with the status Open."
  - "changed the status from Open to Closed, the responsible person from Not set to `<name>`."
  - "corrected the title, action notes."
  - "withdrew the risk or issue." and "restored the risk or issue."
  - An unknown action, an entry without an action or an entry without its fields shows "made a change." A missing value shows as "unknown".

### Live updates

- The page subscribes once, as in packet 160. `risks_issues` and `withdrawn` give the register a new signal and read the project again for the counts.
- A `withdrawn` frame names no record type. So it reads the update lists, the register and the project.
- After a `withdrawn` change, the register keeps the closed read flag of packet 160. A failed read hides the register.
- The open detail reads its record again (`GET /api/v1/risks-issues/{id}`) on each change. A `withdrawn` change hides it until an ok answer. A `404`, a `403` or a record with `withdrawn: true` closes it with "This risk or issue is no longer available." An administrator reads a withdrawn record with `200`, so the detail of an administrator closes too.

### Changes to P statements of spec 147

DEC-62.18 keeps the New statements of spec 147 as P. This packet sets these details, each with its reason:

- I4-08 has its own PR, not a PR with I4-06. I4-06 merged alone as PR #233 before the I4-07 API was on main.
- The register has a detail under the table. Spec 147 names the register, the form, the correction and the withdrawal only. A table row has no room for the description and the action notes, and AT-98.21 asks for a detail.
- The history of a record shows in a Dialog from the history route of packet 159. `ProjectHistory.tsx` gives the text. The project history route returns `project.*` entries only (spec 159).
- The administrator list of withdrawn records filters the `include_withdrawn` pages in the browser, as packet 160 does. A page can then show fewer than 50 rows.
- A `withdrawn` frame reads the update lists, the register and the counts. The frame does not say which record type it names.

## Acceptance criteria

- AC1: Every reader of the project sees the register. Each row shows the `RI-` ID, kind, title, status, responsible person and update time. A suspended person shows "No longer active". The section shows the unresolved risk and issue counts. The kind and status filters use the API parameters. Load more reads the next page (AT-98.20).
- AC2: The detail shows the `RI-` ID, every field, the dates and the "Edited" marker. The owner and administrators get Edit on a project that is not archived, and Correct text, Withdraw and History in every state. A Contributor who is not the owner and a Portfolio viewer get no write control (AT-98.21, AT-02.24, AT-02.25, AT-38.48).
- AC3: The owner and administrators create a risk/issue with a kind, a nonblank title and an optional responsible person from the candidates. The form checks the limits before it sends and keeps the input after `403`, `404`, `422` and `503` (AT-02.23).
- AC4: A managed edit sends only the changed kind, status or responsible person with `If-Match`. It changes no task count. A correction sends only the changed text with a reason and `If-Match`. A `409 revision_conflict` keeps the input and makes the `current` revision the base. `422 correction_with_managed_edit`, `409 risk_issue_withdrawn`, `403` and `503` show their messages (AT-12.42).
- AC5: A withdrawal needs a reason of at most 500 characters and sends `If-Match`. The record then leaves the register and the detail. A `404` drops the record (AT-12.43).
- AC6: Only administrators get the withdrawn list, Restore and Revisions. Restore needs a reason. The owner and administrators read the history with neutral text. An unknown history action never fails the list.
- AC7: A `project.changed {change: risks_issues}` frame reads the register and the counts again after the 300 ms window. A `{change: withdrawn}` frame removes the withdrawn record from the register and the detail with no reload. A failed read after a withdrawal hides them (AT-62.40, web part).
- AC8: The browser test creates, edits, corrects and withdraws a risk/issue as the owner. A Portfolio viewer reads the register with no write control. The axe-core scans of the register, the detail and two open Dialogs find no WCAG 2.2 A or AA violation.

## Security considerations

- Auth/authz impact: none on the server. The page hides controls by the manager view and the role. The server checks every request (POL-01).
- Data exposure or privacy impact:
  - Only administrators read the withdrawn list and the revisions. A Portfolio viewer and a Contributor who is not the owner never request them.
  - The candidates route goes only to the owner and administrators. Its answer holds the user ID and the name only.
  - A withdrawal frame holds no text. The page reads the register and the detail again and keeps no copy of a withdrawn record.
  - A failed read after a withdrawal hides the register and the detail, so the page fails closed (AC-29).
  - The access purge of packet 153 drops the whole page, the register included.
- Input handling or injection risk: React renders every text as text. No HTML is rendered from server data.
- Secrets or credential handling: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.

## Edge cases

- A status change to Closed under the "Unresolved" filter. The row leaves the register, and the open detail shows the saved record.
- The owner withdraws a record while another tab of the owner has the Correct Dialog open. The Dialog shows "This risk or issue is no longer available." with Save disabled.
- A correction on an archived project succeeds. The Edit button is absent there (spec 147 "Edge cases").
- A responsible person is suspended after the selection. The row and the detail show "No longer active".

## Test guidance

- AC1 to AC6 -> `web/src/RiskIssues.test.tsx`, with the AT IDs in the test names.
- AC7 -> `web/src/RiskIssuesLive.test.tsx` with the fake live server.
- AC8 -> `e2e/tests/risks-issues.spec.ts`.
- Adversarial cases:
  - a double press of Create during a pending save
  - a withdrawal answered with `404`
  - a title with HTML tags
  - a refused candidates search
  - an unknown history action on the record and on the project history
  - a frame of another project
  - failed reads after a withdrawal frame.

## Follow-ups

- ARCHITECTURE.md, section 6.1: the web project page handles the `risks_issues` change value.
- A later API packet can add a filter for withdrawn records only to the administrator list.
- I4-16b adds the custom field values of risks/issues to the form and the detail.
- I4-12c adds the LIF-03 suite cases AT-120.139 and AT-120.144 through these controls.
- Open for the approver: spec 159 asks for a migration "no later than I4-08". It adds a check on `risk_issue_revision.kind` and an index on `risk_issue_id`. This packet adds no migration, so the item stays open.

## Decision log

- 2026-12-31: The list rules of packet 160 move to `usePagedList.ts`. The updates section and the register share them, so the fail-closed rule exists once.
- 2026-12-31: The screen sends a managed edit and a correction in separate Dialogs. So it never sends a mixed PATCH. The `mixed-edit` result still shows its message.
- 2026-12-31: The detail reads its own record on each live change, because a filter can hide a record that still exists.
- 2026-12-31: Review round 2: a new `load` in `usePagedList.ts` drops the shown rows at once. The updates lists change `load` only with the project, so packet 160 behaviour stays.
