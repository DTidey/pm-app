# Add the project page screen

**Spec file:** `docs/specs/152-project-page-screen.md`  
**Spec slug:** project-page-screen  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- Main has no project page. A Portfolio viewer reads a project only as a row of the project list (AC-02, AT-38).
- Packet 150 added `PATCH /api/v1/projects/{project_id}`. No screen calls it, so the owner cannot edit the project information in the web client (AC-10, PR-02).
- The manual status changes only through an explicit edit (PR-03, AT-03). The web client has no control for that edit.
- This packet is build packet I4-02 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-62.1 | C | 07-decision-register | The project page is at `/projects/{project_id}/overview`. The board stays at `/projects/{project_id}` |
| AC-02 | C | 03-access-control | A Portfolio viewer reads the project page. It gets no edit control and no board link (AT-38) |
| AC-10 | C | 03-access-control | Only the owner with the Contributor role and administrators get the edit form |
| AC-03 | C | 03-access-control | A user who cannot read the project gets the same message as for a missing project |
| PR-01 | C | 01-work-management | The project list links each reader to a project screen |
| PR-02 | C | 01-work-management | The page shows and edits the name, description, dates, priority and manual status. The owner is read only. The target cannot precede the start |
| PR-03 | C | 01-work-management | The page shows the manual status and the four task counts. The status changes only through the edit |
| D-03.C | C | 01-work-management | Every reader of the project sees its counts, without task records |
| D-06, DEC-62.7 | C | 01-work-management, 07-decision-register | The page counts use Unarchived only, the default scope. An archived project shows zero and the notice "Project archived" |
| D-05, CON-01 | C | 01-work-management, ARCHITECTURE.md | The edit sends `If-Match`. A stale revision keeps the draft and shows the current values |
| LIF-02 | C | 01-work-management | An archived project has no edit control |
| DEC-62.11 | C | 07-decision-register | The P limits of the project name and description show at input, with no truncation |
| DEC-62.18 | C | 07-decision-register | Builds I4-02 as spec 147 designs it |

## Scope

In scope:

- The route `/projects/{project_id}/overview` in `web/src/route.ts`.
- The project page: the project information, the read-only owner, the manual status, the task counts under Unarchived only and the archived notice.
- The edit form for the owner and administrators, with the packet 150 `PATCH` and `If-Match`.
- The links to the project page from the project list (Portfolio viewers) and from the project board header.
- The counts of an archived project in `GET /api/v1/projects/{project_id}`: zero in each column (Unarchived only).

Out of scope / non-goals:

- The live `project:` topic, its subscribe check and `AccessWatcher` (I4-03).
- The sections of later packets. The page shows no placeholder for them:
  - the RAG rating and the project history (I4-04)
  - written updates (I4-05, I4-06) and risks and issues (I4-07, I4-08)
  - access management (I4-11), archive controls (I4-12b) and custom fields (I4-16b).
- The archive scope choice on the page and the list, and the Include archived counts of the page (I4-13).
- Any new API route, migration or dependency.
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main is at `17d294d`, with packet 150 merged.
- `GET /api/v1/projects/{project_id}` gives `ProjectManagerView`, with `revision`, only to a manager. `project.update` allows a manager on a project that is not archived. So the page shows the edit form only when the answer holds `revision` and `archived` is false. The server checks again on each save.
- No route archives a project on main. Tests set the archive flag directly.

## Proposed behavior / API

### Public interface

- `web/src/route.ts`: the route `{ name: "project", projectId }`, `projectOverviewPath()`.
- `web/src/ProjectOverview.tsx` (new): the page.
- `web/src/ProjectEditForm.tsx` (new): the edit form.
- `web/src/projectsApi.ts`: `ProjectDetail`, `getProjectDetail()`, `updateProject()`, `isProjectDetail()`, `textLength()` and the two limits.
- `web/src/api.ts`: the result kind `dates-not-valid` for `422 project_dates_not_valid`.
- `web/src/App.tsx`, `ProjectList.tsx` and `Board.tsx`: the screen and the links.
- `api/src/pm/modules/projects/service.py`: `_page_counts()` for `get_project()` and `manager_view()`.

### Inputs / outputs

- The page reads `GET /api/v1/projects/{project_id}`. The first read is a user action. A refresh on window focus is a background read.
- The page shows, in this order:
  - the links "All projects" and, for Contributors and administrators, "Open board"
  - the heading `<name> (<display ID>)`
  - the notice "Project archived" for an archived project
  - "Project information": Status, Priority, Start date, Target date, Owner and Visibility. An empty date shows "Not set"
  - the description as plain text, or "No description."
  - "Task counts" with the label "Unarchived only" and the four columns of KX-01
  - "Edit project" for a manager of a project that is not archived, and "Refresh".
- A read that gives `404` or `403` shows "This project was not found." with no project data.
- A failed first read shows a load failure message with "Try Refresh."
- A failed later read keeps the shown project and an open draft, and shows "The project did not reload. Try Refresh."
- The edit form has Name, Description (optional), Start date (optional), Target date (optional), Priority and Status. Save and Cancel.
  - The name and description boxes have no `maxLength`. A counter shows "`<n>` of 200 characters" and "`<n>` of 20,000 characters". The counter counts code points, as the server does.
  - A blank name, a name over 200 characters and a description over 20,000 characters show an error at the field. Nothing is sent and nothing is cut.
  - Save sends only the changed fields, with `If-Match: "<revision>"`. An emptied description or date sends null. Save with no change closes the form and sends nothing.
- The answers of a save:
  - `200`: the form closes, and the page shows "Saved." and the saved values from the answer at once. Then it reads the project again in the background, in the session of the write.
  - `422` with a `detail` list: each message shows at its field.
  - `422 project_dates_not_valid`: "The target date cannot be before the start date." shows at the target date.
  - `409 revision_conflict`: the form keeps the draft and takes `current` as its new base. It lists the current values that differ from the old base and shows the conflict message. The page reads the project again. Save again sends the draft against the new revision.
  - A `409` whose `current` is not a project record: the form takes the reread project as its new base.
  - `403` and `404`: the form shows the denial and the page reads the project again. When the new answer has no `revision`, the form closes. It opens again only when the user selects "Edit project".
  - A network error or another status: "The save failed. Try again." The draft stays.
  - `401`: the form hands the reason to the app shell.
- The project list links a Portfolio viewer to the project page. It links Contributors and administrators to the board, as before. The project board header adds the link "Project overview".
- `GET /api/v1/projects/{project_id}` gives zero in each count column for an archived project. The project list is unchanged.

### Examples

```http
PATCH /api/v1/projects/0190f0a4-0000-7000-8000-000000000201
If-Match: "3"
Content-Type: application/json

{"name": "Website relaunch 2", "lifecycle_status": "completed"}
```

## Acceptance criteria

- AC1: `/projects/{id}/overview` (with or without one trailing slash, any letter case of the UUID) is the project page. `/projects/{id}` stays the board. Any other form of the path is "not found".
- AC2: Every reader of the project reads the page: the project information, the read-only owner, the description and the four counts. A Portfolio viewer and a Contributor who is not the owner get no edit control. A Portfolio viewer gets no board link (AT-38 read, AC-02). An unreadable or missing project shows "This project was not found."
- AC3: The counts use Unarchived only (D-06, DEC-62.7). The read of an archived project gives zero in each column for every reader. The page of an archived project shows "Project archived" and no edit control. The project list counts do not change.
- AC4: The owner and administrators edit the name, description, dates, priority and status. Save sends only the changed fields with `If-Match` on the read revision. After a save, the page shows the new values (AT-02, AT-03).
- AC5: A blank name, a name over 200 characters and a description over 20,000 characters show an error and send nothing. No box cuts the text. A server `422` shows at its field. `422 project_dates_not_valid` shows the date order error at the target date.
- AC6: A stale revision keeps the draft, shows the current values and reads the page again. Save again uses the new revision (AT-28 regression). A `403` or `404` save shows the denial and reads the page again.
- AC7: The project list links a Portfolio viewer to the project page and a Contributor or administrator to the board (AT-01 regression). The project board header links to the project page.

## Security considerations

- Auth/authz impact: no new route and no new policy rule. The edit form shows only when the read answer is the manager view. This is a display rule. `PATCH` checks `project.update` in the write transaction (packet 150).
- Data exposure: the page shows only the fields of the answer that the server gives to this reader. The viewer schema has no revision and no grants. A project that the reader cannot read gives the same message as a missing project, so the page discloses nothing about it.
- Counts: the zero counts of an archived project show fewer facts, not more. The counts still come from `counted_project_tasks()` (POL-03).
- Input handling: plain text only. React escapes every value, and the description renders as text. The form cuts nothing. The server checks every value again.
- Session: the follow-up read after a save runs only in the session of the write (packet 051).
- Secrets, file system, network and dependencies: none.

## Edge cases

- A name of 200 characters outside the Basic Multilingual Plane is within the limit. Each character counts once.
- A save during a pending save sends nothing.
- A failed background read while the form is open keeps the draft.
- The owner loses the manager role while the form is open. The save gets `403`, and the reread hides the form.
- An archived project reads with zero counts for its owner and for a viewer.

## Test guidance

- AC1 -> `web/src/route.test.ts`: the overview path tests.
- AC2 -> `web/src/ProjectOverview.test.tsx`: the viewer, non-owner and read status tests. E2E `project-page.spec.ts`, the AT-38 test.
- AC3 -> `api/tests/test_project_page_counts.py`, and the archived test of `ProjectOverview.test.tsx`.
- AC4 -> `ProjectOverview.test.tsx`: the owner and administrator edit tests. E2E `project-page.spec.ts`, the AT-02 and AT-03 test.
- AC5 -> `ProjectOverview.test.tsx`: the limit, blank, `422` and date order tests. `web/src/api.test.ts`: the `dates-not-valid` mapping. E2E: the date order step.
- AC6 -> `ProjectOverview.test.tsx`: the AT-28, denial, sign-out and pending tests.
- AC7 -> `web/src/ProjectList.test.tsx`, the board link test of `web/src/Board.test.tsx` and the viewer step of `e2e/tests/walk-through.spec.ts`.

## Decision log

- 2026-12-30: The counts change lives in the project read, not in `counted_project_tasks()`. The list in the Include archived scope must still count the tasks of an archived project (DEC-62.7). Spec 147 assigns the Unarchived only page counts to I4-02.
- 2026-12-30: The page shows the notice "Project archived" now, because DEC-62.7 (C) names it for the page. The scope choice comes with I4-13.
- 2026-12-30: New (P): the page links Contributors and administrators to the board with "Open board". Spec 147 names only the links from the list and the board. The link adds no data and no action.
- 2026-12-30: New (P): Visibility shows read only. It is a standard field of PR-02 in `ProjectView`. The visibility change comes with I4-11 (DEC-62.4).
- 2026-12-30: The form follows the conflict rule of the task page (packet 019). The draft stays, and Save again replaces the current values.
