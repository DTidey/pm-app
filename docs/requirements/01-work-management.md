# Work Management Requirements

| | |
|---|---|
| **Document** | 01-work-management.md — part of the Project and Portfolio Management Service document set |
| **Version** | 0.6 (split from Requirements and Functional Specification v1.11, revised for decisions DEC-15–DEC-31, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Status** | Draft for review |
| **Owner role** | Service product owner |

## How to read this document

This document holds the business requirements for projects, tasks, boards, discussion, finding and following work, lifecycle rules, configurable fields and real-time behaviour.

Requirement status markers use the legend in 00-overview: **C** Confirmed, **P** Proposed, **O** Open.

Related documents:

| Topic | Where it lives |
|---|---|
| Overview, status legend, glossary and numbered references | 00-overview |
| Dashboards, reports, PDF, CSV and custom fields in reporting (DB, DASH, M, RP, PDF, FL, EX, CR, RCF) | 02-reporting |
| Permissions (AC-01–AC-29), visibility (VS-01, VS-02, D-02, D-03) and access tests | 03-access-control |
| Sign-in, sessions (SES-01 policy), responsive design, accessibility, browsers, time display, operating targets | 04-non-functional-and-operations |
| Stack, deployment and engineering contracts (ID-01, POL-01–POL-03, CON-01, JOB-01–JOB-05, CSP-01, LOCAL-01/02) | ARCHITECTURE (document number 05) |
| Delivery increments, GATE-I2, first usable slice, functional acceptance tests, fixtures | 06-delivery-and-acceptance |
| Decisions DEC-01–DEC-30, accepted risks (AR-01), findings and open items (OI-01–OI-10). OI-09 and OI-10 are closed by DEC-30 (revised 2026-12-02, DEC-30) | 07-decision-register |

This document does not restate permissions. Where a rule depends on who can act, it refers to the AC-xx rule in 03-access-control. Acceptance tests are in 06-delivery-and-acceptance and 03-access-control.

**Terminology.** In Kanban, a **column** is a workflow-state column (To Do, In Progress, Blocked, Done). A user-defined data item is a **custom field**. The two custom field tiers are **organisation fields** and **project custom fields** (CF-01). Always use the full term "project custom field" for the second tier. Never shorten it to "project field". "Standard project fields" means the built-in project information (PR-02, AC-10). Some inherited text (AC-10, LIF-01 and the project read operations) uses "project fields" to mean the standard information on the project record (PR-02). In this document, that standard information is called **project information** where text is new or revised. Inherited C text keeps its wording.

## 1. Scope

### 1.1 Scope statements

**SC-01  C.** Serve people within one organisation. There is no existing tool to migrate from.

C (DEC-25): No migration from Monday.com or any other tool is required. SC-01 stands. (revised 2026-12-02, DEC-25)

History note: The architecture v0.2 said that the service replaces Monday.com. This was open item OI-01. DEC-25 closed it (refer to 07-decision-register).

**SC-02  C.** Provide one combined project list, a board per project, and team boards combining the team’s project tasks with operational tasks.

**SC-03  C.** Projects can span teams. Each task has one responsible team and can have multiple assignees with equal responsibility.

**SC-04  C.** Use the same columns on all boards: To Do, In Progress, Blocked and Done. The normal flow is To Do → In Progress → Done.

**SC-05  C.** Make information visible to service users by default, with restricted projects granting access to named people or selected teams.

P: Operational work and team-board entry need an explicit exception to the broad visibility default. AC-17/AC-18 (refer to 03-access-control) propose team-member Contributor/administrator access. DEC-01 must have a decision before Increment 2 (refer to 07-decision-register, DEC-01, and 06-delivery-and-acceptance, GATE-I2).

**SC-06  C.** Use Okta sign-in. Automatically create the service profile at the first successful sign-in of a user assigned to the application in Okta.

**SC-07  C.** Deploy on an existing Linux server or VM. Docker containers are supported.

**SC-08  C.** Provide a polished, responsive web application with straightforward maintenance, updates and deployment.

### 1.2 First-release boundaries

C: Named portfolios are deferred. The combined project list provides the initial portfolio overview. Comments and discussion are the extra task feature selected. Project dates and project priority are confirmed. Task due dates, task priority, attachments, labels, checklists, dependencies and effort estimates were not requested.

C: Budgets, resource planning, timesheets, external guests and other integrations remain outside the agreed release. Overall health ratings, historical comparisons, scheduled reporting and saved personal views are outside the first reporting release.

Note (DEC-22): DEC-22 supersedes part of the sentence above. A manual RAG rating on projects is in the first release (PR-02, PR-05). The system never calculates an overall health rating or score. (revised 2026-12-02, DEC-22)

C (DEC-18): The first-release scope is Kanban (project boards and team boards) plus portfolio reporting, as this document set defines. It also includes configurable fields (section 7, DEC-16) and real-time updates (section 8, DEC-17). (revised 2026-12-02, DEC-18)

C (DEC-19): The web UI uses only the same documented, versioned JSON API (OpenAPI). The service layer enforces all rules. External access for other programs is deferred until after the first release. The design must not prevent it. (revised 2026-12-02, DEC-19)

Note (DEC-19 interpretation): The application has one documented service boundary. OpenAPI describes the HTTP requests and responses. A small, versioned live-message schema describes the live messages. Under DEC-29, a live message holds only identifiers and a change type (RT-02). Thus this schema stays small. The schema is in ARCHITECTURE (real-time section). The web UI uses no other interface. (added 2026-12-02, R-050, DEC-29)

C (DEC-21): Custom date, single-select and multi-select fields are valid ways to record task dates, priority, labels and similar data. They have no system behaviour: no attention flags, no deadline reminders and no notifications. The boundary above ("task due dates, task priority … labels … were not requested") stays true for built-in features. (revised 2026-12-02, DEC-21)

Note: A user can sort a board by such a field for the current visit (KX-11, DEC-24). That sort is a temporary display choice, not system behaviour. Refer to the note at the end of section 7 and 02-reporting, RCF-05.

> Superseded by DEC-21 and DEC-24: "Such fields have no system behaviour (no reminders, ordering or flags)."

### 1.3 Out of scope for the first release

The following are not in the first release.

| Item | Basis |
|---|---|
| Calendar view | C, DEC-18 |
| Timeline / Gantt view and any other view type beyond the Kanban boards, the fixed lists in this document and the reports in 02-reporting | C, DEC-18 |
| Automations (trigger–condition–action rules) | C, DEC-18 |
| Formula fields and relation (mirror) fields | C, DEC-18 |
| Task dependencies | C, DEC-18 (also not requested, section 1.2) |
| File attachments | C, DEC-18 (also not requested, section 1.2) |
| Recurring items | C, DEC-18 |
| Time tracking | C, DEC-18 (timesheets also outside, section 1.2) |
| Forms | C, DEC-18 |
| Email notifications (and browser push) | C, DEC-18, NT-01 |
| Progressive web app (PWA) | C, DEC-18 |
| Saved personal views | C (already out of scope, DASH-06), DEC-18 |
| Monday.com import or any other data import | C, DEC-18, DEC-25 (no migration required) |
| External API access for other programs: personal access tokens, service accounts, scopes, webhooks, published client libraries | C, DEC-19 (deferred) |
| Named portfolios, budgets, resource planning, external guests, other integrations | C, section 1.2 |
| Calculated overall health ratings or scores, historical comparisons, scheduled reporting | C, section 1.2, DEC-22 (a manual RAG rating is in scope, PR-05). Refer to 02-reporting. |
| Saving a board sort per user | C, DEC-24 (KX-11) |
| Presence ("who is viewing") | P, RT-07 |
| Search of custom field text | P, CF-13 |

Note: The narrow-screen grouped list (KX-09), My tasks (MY-01) and the inbox (NT-01) are fixed layouts of the agreed workflows. They are not additional view types under DEC-18.

## 2. Projects, progress, risks and issues

**PR-01  C.** Provide a combined list of all projects the current user can view, and allow work from several teams within each project.

**PR-02  C.** Support the project information below. Supporting a field does not make it mandatory at creation. The proposed validation rules are separate.

| Information | Basis | Field behaviour / proposed default |
|---|:---:|---|
| Name and description | P | Require a nonblank name. The description is optional. These are the proposed baseline fields. |
| Accountable owner | C | One owner. The creator is the initial owner under the accepted permissions model. |
| Start and target dates | C | P: Both are optional, date-only values. The target cannot precede the start when both are present. |
| Project priority | C | P: Low, Medium, High. The default is Medium. |
| Manual project status | C | C: Planned, Active, On Hold, Completed, Cancelled. P: Default initial status Planned. |
| RAG rating | C (DEC-22) | Red, Amber or Green, or Not rated. P: optional at creation, default Not rated. Setting or changing it requires a reason (nonblank, at most 500 characters). Store who set it and when. (added 2026-12-02, DEC-22) |
| Written progress update | C | P: Store dated, authored updates and show the latest on the project detail page. |
| Risks and issues | C | Individual tracked records belonging to the project. The proposed fields are below. |
| Visibility and access | C | Organisation-visible by default. Restricted when selected, with person and/or team grants. |
| Custom fields | C (DEC-16) | Organisation fields that target projects (CF-01, CF-02). P: rules in section 7. (added 2026-12-02, DEC-16) |

**PR-03  C.** Show the manually maintained project status and task counts for To Do, In Progress, Blocked and Done in the combined project list.

Task completion does not set the project status. Finishing every task must not automatically mark the project Completed. A percentage-complete formula is unagreed. C: Reporting uses existing project information without an overall health rating.

Note (DEC-22): DEC-22 supersedes part of the last sentence above. Reporting also uses the manual RAG rating (PR-05). The system never calculates an overall health rating or score. (revised 2026-12-02, DEC-22)

**PR-04  C. Support projects involving several teams while retaining one responsible team on each task.**

PR-04.P  P. Infer participating teams from the project’s tasks. Do not require a separate project-team roster.

**PR-05  P.** Manual RAG rating rules (DEC-22):

* The project owner or an administrator sets the RAG rating. The authority is AC-10 (refer to 03-access-control).
* Each change is a new entry in the project history. The entry holds the value, the reason, the actor and the time.
* The latest entry is the current rating.
* Changing the RAG rating never changes lifecycle status, priority or dates.
* Task data never changes the RAG rating.
* Completed and Cancelled projects keep their last RAG rating. The owner or an administrator can still change it, because it is a standard project field under LIF-01.
* An archived project's RAG rating cannot be changed. The owner or an administrator restores the project first (LIF-02). (C, DEC-27)
* The owner or an administrator can return a rated project to Not rated. A reason is required, as for any change. (C, DEC-27)
* Portfolio viewers see the current rating, its reason, the date and who set it. The full RAG history is for the project owner and administrators (03-access-control, AC-10 note). (C, DEC-27)
* The interface shows the RAG rating with text and a colour, never with colour alone.
* The system never calculates a RAG rating, health rating or score. The RAG rating and the five attention indicators are separate and are never combined (refer to 02-reporting).

(added 2026-12-02, DEC-22)

**RI-01  C.** Keep each risk or issue as its own tracked record with its own details. Owners and administrators manage these records.

### 2.1 Proposed risk and issue record

P: Use a common record type with ID, project, kind (Risk or Issue), title, description, optional responsible person, status (Open, In Progress, Closed), action notes and created/updated metadata. Require the project, kind and a nonblank title. The default status is Open. A selected responsible person must be active and able to view the project.

P: A risk or issue can also hold custom field values (CF-02). (added 2026-12-02, DEC-16)

P: Record risks and issues separately from tasks. They do not appear as Kanban cards or increase task counts. This proposal assumes no likelihood, impact, scoring matrix or automatic conversion from a risk into a task.

### 2.2 Project update history

P: Each progress update records author, immutable publication time and text. PUB-01–PUB-03 propose controlled correction/withdrawal with administrator-only revisions. This replaces the earlier corrections-as-new-entries proposal. Genuine new updates append records. Corrections preserve freshness. Publishing never changes project status, priority or dates.

## 3. Tasks, boards and discussion

**TK-01  C.** Support project tasks and operational tasks. A project board shows that project’s tasks across teams. A team board shows its project tasks and operational tasks together.

**TK-02  C.** Give every task exactly one responsible team. A task is not jointly owned by several teams.

**TK-03  C. Allow multiple assignees with equal responsibility.**

TK-03.P  P. Allow zero assignees. Each newly selected person must be an enabled Contributor/administrator with task access. Project-task assignment does not require membership of the responsible team. Operational assignment uses the proposed AC-17 team rule. Existing ineligible references remain recorded, and ON-02/ON-03 flag them.

| Task data | Basis | Rule |
|---|:---:|---|
| Identifier and title | P; C (DEC-26, DEC-27, DEC-28) | Stable ID and required nonblank title. C: Tasks show a readable display ID such as `T-1042`, issued from a sequence (DEC-26). C: Projects use the display ID prefix `P-` and risks/issues use `RI-` (DEC-27). FND-01 gives the rules for search by display ID. (revised 2026-12-02, DEC-26) C: Sequential numbers let a user estimate how many records were created elsewhere. This risk is accepted as AR-01 (07-decision-register, DEC-28). (revised 2026-12-02, R-045, R-032, DEC-28) |
| Description | P | Optional task details. |
| Responsible team | C | C: Exactly one team on every persisted task. P: KX-06 gives the rules for explicit/contextual team selection at creation. Never save a task without a responsible team. |
| Assignees | C | Multiple equal assignees. P: zero or more, with duplicate assignments prevented. |
| Project link | P | Zero or one project. An operational task has no project link. |
| Task status | C | To Do, In Progress, Blocked or Done. P: initially To Do. |
| Comments | C | Discussion attached to the task. The details are below. |
| Archive / metadata | C / P | Archive rights are agreed. P: separate archive flag, timestamps, actors and revision number. |
| Custom fields | C (DEC-16) | Organisation task fields and the project's own task fields (CF-01, CF-02). P: always optional on tasks (CF-05). (added 2026-12-02, DEC-16) |

> Superseded by DEC-27 (identifier row): "P: Project and risk/issue display ID prefixes follow the ARCHITECTURE proposal."

**KB-01  C.** Provide a board per project, and apply the same four workflow columns to every board.

**KB-02  C. A team board contains tasks whose responsible team is the selected team, with project and operational origins together.**

KB-02.P  P. Apply canonical entry and row visibility rules AC-04/AC-17/AC-18 (refer to 03-access-control). Display each permitted task once. Person assignments do not determine its team-board membership.

**KB-03  C.** Represent blocked work by placing its card in a separate Blocked column.

### 3.1 Proposed board behaviour

P: A task has one canonical status and discussion, regardless of which board is used. Permit transitions between any of the four states, including reopening Done. To leave Blocked, the user must choose a destination. This proposal assumes no automatic return state.

P: KX-01–KX-11 specify layout, filters, manual card order, bounded Done display, creation, task detail, non-drag movement, reordering and temporary board sorting. They replace recently-updated card ordering. Manual card order is selected (DEC-23, KX-04, KX-10). Task priority and work-in-progress limits remain unselected. (revised 2026-12-02, DEC-23, DEC-24)

> Superseded by DEC-23: "KX-01–KX-09 specify layout, filters, stable entry-time ordering, … Task priority, manual ranking and work-in-progress limits remain unselected. See OI-03 on manual ranking."

**CO-01  C.** Contributors/administrators with task access can comment. Authors can edit their own comments. Administrators can hide comments while retaining records. Portfolio viewers cannot access task discussions or comment.

P: Use plain-text comments with author, timestamp and edited marker. Authorised task readers see a placeholder for hidden comments. Retained text is administrator-only. A comment author must still have the current role and task access to edit the comment. NT-01–NT-03 propose in-app notifications. Threads, mentions, email and push are outside that proposal.

## 4. Shared records, archives and concurrency

Visibility rules VS-01, VS-02, D-02 and D-03 are in 03-access-control.

**D-01  P.** Store one task record, status and comment stream. The project board and team board are views of the same record. A change made through one view appears in the other within about 1 second for users who view it, without a manual refresh (RT-01). Users who open the view later see the change on load. (revised 2026-12-02, DEC-17)

> Superseded by DEC-17: "A change made through one view appears in the other on its next refresh."

### 4.1 Archive and restore rules

**D-04  P.** Keep project and task archive flags separate from workflow status. 03-access-control (AC-13, AC-14, AC-19) gives the archive/restore rights. The effects below are proposed defaults.

| Action or view | Proposed outcome |
|---|---|
| Archive a project | Exclude the project from unarchived lists/boards and its tasks from ordinary counts. Preserve task archive flags and workflow. LIF-02 defines the proposed read-only state and explicit exceptions. |
| Archive a task | Remove that task from active boards and counts. Preserve its project link, status, comments and assignments. |
| Restore a task | Clear its own archive flag. It stays absent from active boards while its parent project remains archived. |
| Restore a project | Include it in active views again. Only tasks without their own archive flag return to active boards/counts. |
| Browse archived work | Provide an archived view under current visibility. LIF-02 disables ordinary edits, with explicit restore/access/ownership and published-text correction exceptions. No permanent deletion or automatic archive schedule. P: Administrators can also hide comments on archived work. LIF-03 is the canonical list of exceptions. (revised 2026-12-02, N-014, DEC-29) |

Archiving keeps custom field values unchanged. (added 2026-12-02, DEC-16)

**D-06  P.** Parent/child archive truth table. A task is **effectively archived** when its own archive flag is set or its parent project is archived. Lifecycle status (for example Completed) is separate from archive state. It never changes the results below. (added 2026-12-02, R-048)

Archive scope has three values:

* **Unarchived only** is the default for boards, lists, counts, My tasks, search, dashboards, reports and exports.
* **Include archived** adds effectively archived records to the unarchived records. It does not select archived records only.
* **Archived only** is the archived view (D-04, "Browse archived work"). It shows effectively archived records only.

| Parent project | Task archive flag | Unarchived only | Include archived | Archived only | Label shown with the task |
|---|---|---|---|---|---|
| Not archived | Not set | Included | Included | Excluded | None |
| Not archived | Set | Excluded | Included | Included | Archived |
| Archived | Not set | Excluded | Included | Included | Project archived |
| Archived | Set | Excluded | Included | Included | Archived, project archived |
| None (operational task) | Not set | Included | Included | Excluded | None |
| None (operational task) | Set | Excluded | Included | Included | Archived |

* A project is included or excluded by its own archive flag in the same way.
* Active boards (KX-01) always use Unarchived only.
* Under Unarchived only, archived projects are not offered as filter choices. Under the other scopes, a project filter selects that project's tasks first. The table then decides which of them are included.
* Counts, rows and downloads of one view or output use the same set of records. 02-reporting applies this table to dashboards, reports, attention flags and exports.
* Restore effects are in D-04 and LIF-02.

(added 2026-12-02, R-048)

**D-05  P. Use optimistic checks for replacement detail edits. Append genuinely new comments/updates. CON-01 (refer to ARCHITECTURE) proposes separate workflow/scope checks for narrow card moves. Thus unrelated detail edits do not cause conflicts. Reject stale conflicting writes atomically with useful reload feedback. Published-text corrections use the rules in PUB-01/PUB-02.**

Note: Live updates (RT-03) do not replace these checks. A user who sees "Changed by <name>" in an open editor still saves under D-05 and CON-01.

## 5. Proposed conceptual data model

P: The following model translates the agreed behaviours into persistent records. Names are conceptual. PostgreSQL is the confirmed database choice (retained under DEC-15, refer to ARCHITECTURE). Confirmed relationships retain their meaning regardless of implementation details.

P: The application exposes these records only through one documented, versioned internal JSON API (DEC-19). External program access is deferred. (revised 2026-12-02, DEC-19)

> Superseded by DEC-19: "A separately supported public API has not been selected."

| Record | Key information and relationships |
|---|---|
| User | Stable ID, unique Okta issuer + subject, name, email and active/suspended state. Role: Portfolio viewer, Contributor or Service administrator. Preserve historical references. |
| Team | Stable ID, name and optional description. Referenced by tasks and access grants. Retire rather than delete referenced teams. |
| Team membership | Unique user/team pair. A person can belong to several teams. Membership is maintained locally. |
| Project | ID, name, description, owner ID, start/target dates, priority, manual status, visibility, archive flag and revision/actor/time metadata. Custom field values keyed by field key. Current RAG rating with reason, set-by and set-at. RAG changes are kept in the project history (PR-05). (revised 2026-12-02, DEC-16, DEC-22) |
| Project access grant | Project ID plus exactly one grantee: user or team. Enforce uniqueness for each project/grantee pair. |
| Task | ID, display ID (DEC-26), title, description, required team, optional project, workflow/archive state, detail, workflow and scope revisions, and state-entered time. Custom field values keyed by field key. A manual position on the project board and a separate manual position on the team board (KX-04). Proposed task activity is ACT-01. (revised 2026-12-02, DEC-16, DEC-23, DEC-26) |
| Task assignment | Unique task/user pair. No lead-assignee flag or weighting. Responsibility is equal. |
| Task comment | ID, task ID, author, body, revision, created/edited times, hidden flag and moderation actor/time. Retain hidden text securely. |
| Project progress update | ID, project, author, immutable progress_published_at, current text, correction metadata and withdrawn state. PUB-01–PUB-03 preserve protected revisions and freshness. |
| Risk or issue | ID, project, kind/title/description, optional responsible person, status/action notes and metadata. Custom field values keyed by field key. Proposed withdrawal/revision control uses the rules in PUB-01/PUB-03. (revised 2026-12-02, DEC-16) |
| Field definition | Tier (organisation or project), record type, project ID for project custom fields, stable key, label, type, help text, type settings, display flags, display order and state (CF-04). (added 2026-12-02, DEC-16) |
| Application session | Server-managed user/session state, authenticated_at, last_user_activity_at and expiry/revocation under SES-01. Never log session secrets. |

### 5.1 Integrity rules

* C: Each task has one responsible team, and a project can contain tasks from several teams. P: Multiple assignees do not multiply tasks or their counts.
* P: A task belongs to at most one project. Both boards resolve to the same task ID. A permitted project/team change preserves discussion and historical assignments. New assignments must satisfy current eligibility. Ineligible retained assignees are flagged, but they do not receive access.

P: Add task activity, publication revision, personal notification and export-job records under ACT-01, PUB-01, NT-02 and JOB-01. The separate disclosure revision (JOB-04, refer to ARCHITECTURE) protects temporary outputs after permission or publication changes.

* P: Validate active targets for owner changes and active, eligible users for new assignments. After a project move, flag any now-ineligible existing assignees for authorised users. Do not grant them access.
* P: Use stable IDs, constrained status values, foreign-key integrity and transaction boundaries for related changes. Store event timestamps consistently and render them in the agreed display timezone. Project dates remain date-only.
* P: Retiring a referenced team blocks new assignments to it but retains existing records. Reassign its outstanding work before final retirement. This proposal includes no destructive cascading deletion of business records.
* P: The server must validate every custom field value against its field definition and the limits in CF-11. A value must reference only an active field that applies to the record. (added 2026-12-02, DEC-16)
* C (DEC-28): When a task moves to another project, its values in the source project's custom fields are removed from the task. CF-17 defines the rule. Organisation field values are unaffected. (revised 2026-12-02, R-007, DEC-28)

> Superseded by DEC-28: "P: When a task moves to another project, values of the source project's custom fields stay stored but are not shown. They show again if the task returns. Organisation field values are unaffected."

C: The architecture records the selected application stack (refer to ARCHITECTURE). DEC-15 supersedes the v1.11 stack. P: Exact software versions and display timezone remain proposals (refer to ARCHITECTURE and 04-non-functional-and-operations). Field limits are in section 12.1. O: Confirm the host distribution, capacity and deployment settings. (revised 2026-12-02, DEC-15)

> Superseded by DEC-15: "C: Section 13 records the selected application stack" (Python/Django, Django templates with HTMX, Tailwind CSS, PostgreSQL, Gunicorn and Docker Compose).

## 6. User journeys and operations

### 6.1 User journeys

P: These screens and operation boundaries describe an implementation of the agreed workflows. Implement them with the stack in ARCHITECTURE (DEC-15). The React web UI must use only the documented, versioned JSON API (DEC-19). Endpoint paths are recorded in the OpenAPI description, not here. (revised 2026-12-02, DEC-15, DEC-19)

> Superseded by DEC-15/DEC-19: "Implement them using the stack in section 13; endpoint layout and detailed client/server interactions remain implementation choices."

P: Add global search, fixed My tasks and in-app inbox journeys under FND-01, MY-01 and NT-01–NT-03. The everyday interaction baseline is in sections 9 and 10.

| Screen / journey | Expected interaction |
|---|---|
| Sign-in | Sign in through Okta. Handle failure/denial. First successful assigned sign-in creates a Portfolio viewer profile. Administrators assign Contributor access locally. |
| Project overview | List permitted projects with owner, priority, dates, status and four task counts. Active/archived views. Contributors create projects. Portfolio viewers can open project details. |
| Project details | Show standard project fields, progress updates and risks/issues. Portfolio viewers can read these. Owners/administrators manage records, access grants and archive. P: Also show permitted custom field values (CF-07). Owners/administrators manage the project's own project custom fields (CF-01). Open pages update live (RT-01). P: Show the current RAG rating with its reason, who set it and when. Owners/administrators set it under PR-05. (revised 2026-12-02, DEC-16, DEC-17, DEC-22) |
| Project board | Contributors/administrators use KX-01–KX-09 for permitted project tasks across teams: create/open/filter/move. AC-02 gives the viewer exclusion. |
| Team board | Use AC-18 team entry and AC-04/AC-17 row visibility, then KX interaction rules. Identify the origin: project or Operational. Never reveal hidden project labels or counts. |
| Task details | KX-07 provides a stable task URL, editor, status, assignments, discussion and activity. Apply AC-08/AC-15 and proposed lifecycle conditions. Viewers have no access. |
| Administration | Administrators manage user roles/state, teams and memberships. Confirm the operator’s initial administrator setup separately. P: Administrators also manage organisation field definitions (CF-01). The application must provide these administration screens itself. No generic framework administration site is used (DEC-15). (revised 2026-12-02, DEC-15, DEC-16) |

### 6.2 Read-operation contract

| Operation | Inputs and response |
|---|---|
| List projects | Project list → permitted projects, status and counts. Viewer responses include aggregate counts without task records or links. |
| Read project / related records | Project ID → permitted fields, updates and risks/issues for all roles. Access-management data requires owner/administrator authority. |
| Read project or team board | Contributor/administrator plus project/team ID → permitted tasks by status. Reject Portfolio viewers, including direct requests. |
| Read a task / discussion | Contributor/administrator with task access → canonical task and permitted comments. Reject Portfolio viewers even with a known task ID. |
| Get selectable people/teams | Action context → eligible targets. Expose no hidden project details through autocomplete or validation responses. P: Person custom fields use this operation under CF-08. (revised 2026-12-02, DEC-16) C (DEC-28): For person custom fields, each candidate shows name and team only, never email (CF-16). (revised 2026-12-02, R-030, DEC-28) |
| Read field definitions (P) | Record type and optional project ID → active definitions the actor can see, in display order. Retired definitions only for the defining authority. (added 2026-12-02, DEC-16) |
| Subscribe to live changes (P) | Board, task or project ID → a stream of permitted change events under RT-01–RT-07 and AC-27. (added 2026-12-02, DEC-17) P: An event holds only identifiers and a coarse change type. It never holds field values. The client then reads the data again through the read operations above (RT-02, RT-07). (revised 2026-12-02, DEC-29.1) |

### 6.3 Shared service rules

P: Authenticate and authorise requests on the server. Validate references against stored parent records. Enforce role/project rules on every route. Use consistent, non-disclosing responses for missing/inaccessible records. Paginate, but do not change totals. Return IDs/revisions with editable records. Reject invalid or stale writes atomically. Give authorised users useful errors.

### 6.4 Write-operation contract

P: These are logical operations. They are exposed through the documented, versioned JSON API (DEC-19). Paths are recorded in the OpenAPI description. Actor permissions are in 03-access-control. Validation and responses below provide a proposed implementation contract. (revised 2026-12-02, DEC-19)

> Superseded by DEC-19: "REST paths remain unselected."

| Operation | Actor, inputs and outcome |
|---|---|
| Create project | Contributor/administrator submits name, optional fields and visibility. Set creator as owner. The proposed initial status is Planned and the proposed priority is Medium. Return project ID/revision and empty board. |
| Update project / add progress update | Owner or administrator submits fields and expected revision, or new update text. Validate dates/owner. Change manual status only when requested. Return saved values or the appended update. |
| Manage project grants / owner | Owner or administrator changes person/team grants or owner. Validate targets. Apply the resulting access rules to subsequent requests. |
| Create task | Contributor/administrator submits title, one team, optional project and eligible assignees. Use KX-06 contextual defaults. AC-06/AC-17 and LIF-01/02 determine eligibility. Proposed initial task state is To Do. |
| Update task / change status or team | Detail/team changes use appropriate revisions and current policy. Moves use the narrow workflow/scope revision operation CON-01. One canonical task updates board inclusion. There is no copying. |
| Change task project link | An actor who owns every affected project, or an administrator, supplies destination/no project and expected revision. Enforce this within general updates too. Preserve ID/history. Recompute access and board inclusion. P: 03-access-control (AC-15, section 2.1) gives the source access rule: the actor must also be able to read the task. Before confirmation, show the destination audience. State that the task description, comments and activity become visible to that audience. State that the move removes the task's values in the source project's custom fields (CF-17). (revised 2026-12-02, R-007, R-008, DEC-28) P: A detachment (project to operational) also needs operational eligibility. The actor must be a member of the task's responsible team, or an administrator (AC-17). The task keeps its responsible team. At save, the server computes the destination audience and the content that becomes visible again. If either differs from the preview that the user confirmed, the server rejects the save. The user then sees a new preview. The team-membership condition applies only if DEC-01 adopts AC-17. It adds to the confirmed AC-15 rule and does not replace it. (revised 2026-12-02, R-008, DEC-29) |
| Add / edit comment | Contributor/administrator with task access appends a comment. Its author can edit it with expected revision while the author keeps that role/access. Return saved text and metadata. Mark edits. |
| Hide comment | Administrator identifies the comment. Hide its body from ordinary responses while retaining content and moderation metadata for administrators. |
| Create / update risk or issue | Owner/administrator manages a risk/issue under AC-11, immutable project association and detail revision. PUB-01 adds proposed correction/withdrawal. OPT-01 is optional delegated editing and remains unapproved. |
| Archive / restore | Owner/administrator acts on projects. Contributors/administrators with task access act on tasks. Set archive flags and recompute views using the independent parent/child rules. P: Views use the rules in D-06. (revised 2026-12-02, R-048) |
| Manage users, teams, memberships | Administrator submits changes. Prevent duplicate memberships, preserve references and apply local access changes on subsequent requests. Retire teams using the proposed integrity rule. |
| Set RAG rating (P) | Owner or administrator submits Red, Amber, Green or Not rated, with a reason, under PR-05 and AC-10. Append a project history entry. Lifecycle status, priority and dates do not change. (added 2026-12-02, DEC-22) |
| Reorder card (P) | Contributor/administrator with move authority (AC-08) submits the board (project or team) and the new neighbours, or Move to top/bottom. Change only that board's order under KX-10. No workflow or detail revision check. (added 2026-12-02, DEC-23) P: The request also names the intended column. KX-10 defines the result when the card or its neighbours moved. (revised 2026-12-02, R-021) |
| Set custom field values (P) | Included in the update operation of the record. The actor needs the authority in CF-07. Validate values under CF-11. Record activity under CF-12. (added 2026-12-02, DEC-16) |
| Manage field definitions (P) | Administrator (organisation fields) or project owner/administrator (project custom fields) creates, edits, reorders, retires, restores or promotes a definition under CF-04, CF-09, CF-10 and CF-14. (added 2026-12-02, DEC-16) P: A type conversion or option mapping runs in one transaction (CF-10). (revised 2026-12-02, R-027) |

### 6.5 Consistency and errors

P: Commit each operation atomically. Distinguish validation failures and revision conflicts for authorised users. Reject partial changes. General updates cannot change administrator roles, ownership or project links without their own action checks.

P: Section 12.1 proposes field and pagination limits. Error codes are chosen during implementation and recorded in the OpenAPI description. The internal JSON API is a confirmed deliverable for the web UI (DEC-19). A supported API for external programs is deferred. (revised 2026-12-02, DEC-19)

> Superseded by DEC-19: "O: Choose internal transport conventions and error codes during implementation. A separately supported public API is not a confirmed deliverable."

## 7. Configurable fields

C (DEC-16): Provide Monday-style custom fields so that new data needs no code change.

Status: CF-01–CF-03 are C. CF-04–CF-15 are P and need approval under open item OI-05 (refer to 07-decision-register). The CF-15 person sort rule is C (DEC-27). The core rules of CF-16 and CF-17 are C (DEC-28). Their detail rules are P. (revised 2026-12-02, R-045, DEC-28) Permissions that implement CF-07 are AC-23–AC-26 in 03-access-control. Reporting use is RCF-01–RCF-06 in 02-reporting.

### 7.1 Tiers, record types and field types

**CF-01  C.** Two tiers of custom fields: organisation fields (service administrators) and project custom fields (project owner or administrator). (added 2026-12-02, DEC-16)

**CF-02  C.** Record types: project, task, risk/issue. An organisation field targets exactly one record type and applies to every record of that type. A project custom field targets tasks or risks/issues of that one project. A project custom field on the project record itself has no purpose, because there is only one record. (added 2026-12-02, DEC-16)

**CF-03  C.** Field types: text, long text, number, date, single-select (coloured options), multi-select (tags), person, checkbox, URL. (added 2026-12-02, DEC-16)

Note: Formula and relation fields are not in the first release (DEC-18).

### 7.2 Field definitions

**CF-04  P.** A field definition has these attributes:

* a stable key, generated by the system, immutable, and used in the API and CSV
* a label
* a type
* optional help text
* type settings: select options with colours, number decimal places and an optional unit label
* a display order
* a state: active or retired.

P: A definition also holds these display and disclosure settings, where they apply: "required when created" (CF-05), "show on cards" (CF-06), "Contributors only" (CF-07) and "show in summary" (02-reporting, RCF-04). The authority that defines the field sets them. (added 2026-12-02, DEC-16)

**CF-05  P.** All custom fields are optional on tasks. Thus quick task creation (KX-06) stays unchanged. The authority that defines an organisation field on projects or risks/issues can mark it "required when created". A field that becomes required does not make existing records invalid. Users must fill it at their next edit of that record. (added 2026-12-02, DEC-16)

P: The "next edit" rule applies to ordinary edits of the record's own data. It must not block archive/restore, access or ownership management, or PUB-01 correction and withdrawal. (added 2026-12-02, DEC-16)

**CF-06  P.** Display rules:

* Each organisation task field has an administrator setting "show on cards".
* A project owner chooses which of the project's custom fields show on cards on that project board.
* Team boards show organisation fields only.
* Project custom fields always show in task detail.

(added 2026-12-02, DEC-16)

### 7.3 Permissions, people and lifecycle

**CF-07  P.** Permissions are the same as for the record. The detail is in 03-access-control (AC-23–AC-26).

* Editing a value needs the same authority as editing the record: fields on tasks AC-08, fields on projects AC-10, fields on risks/issues AC-11.
* Defining organisation fields: administrators only.
* Defining project custom fields: that project's owner or an administrator.
* Portfolio viewers can read custom field values on projects and risks/issues they can read, except fields marked "Contributors only".
* Viewers never see task fields.
* Lifecycle and archive write locks (LIF-01, LIF-02, AC-19) apply to custom field values in the same way as to the record.

(added 2026-12-02, DEC-16)

**CF-08  P.** Person fields list only enabled users. Selecting a person in a field never grants access to the record. This is the same principle as assignment (AC-04). Inactive people stay stored and show as inactive. (added 2026-12-02, DEC-16)

P: A person field is not an assignment. It does not add the task to My tasks (MY-01) and does not create notifications (NT-01). (added 2026-12-02, DEC-16)

**CF-09  P.** Definitions are never hard-deleted. Retiring a field hides it from forms, cards, filters and new reports and keeps all stored values. An administrator (organisation field) or the owner (project custom field) can restore it. Labels can change at any time because the key is stable. (added 2026-12-02, DEC-16)

**CF-10  P.** Type changes are limited to these safe conversions:

* text → long text
* single-select → multi-select
* number → text
* date → text
* single person → multiple people (person fields, CF-16). (added 2026-12-02, N-015, DEC-29)

Any other change needs a new field. Renaming a select option is allowed. Removing an option requires mapping its values to another option or to empty. (added 2026-12-02, DEC-16)

P: The server applies a type conversion or an option mapping to all stored values in one transaction. There is no partly converted state. Thus reads, filters, sorting and exports never receive mixed values. Batching is used only if measurement shows a need. The server checks the actor's authority (CF-07) inside that transaction. For a project custom field, the server also checks the project's state (LIF-03) there. The change writes one history entry per changed record, as CF-12 defines for each record type. Mapping a value of a "required when created" field to empty does not make the record invalid. CF-05 applies at the next edit. (revised 2026-12-02, R-027) (revised 2026-12-02, N-015, DEC-29)

P: Who can start each job (CF-07):

* A type conversion or an option mapping on an organisation field: an administrator.
* A type conversion or an option mapping on a project custom field: that project's owner or an administrator.
* A change from single person to multiple people uses the same rule.

(added 2026-12-02, N-015, DEC-29)

### 7.4 Limits, history, filters and promotion

**CF-11  P.** Definition limits:

* 50 active organisation fields per record type
* 30 active project custom fields per project
* 100 options per select field.

Value limits:

* text: 500 characters
* long text: 10,000 characters
* URL: 2,000 characters, http or https only
* number: within ±10^15, with at most 6 decimal places.
* person: at most 20 people in one value (CF-16). (added 2026-12-02, R-030, DEC-28)

Values are plain text only. HTML is not interpreted. (added 2026-12-02, DEC-16)

**CF-12  P.** Value changes are recorded in task activity (ACT-01) with before and after values. Long text is the exception: it is recorded as an edit event without the old text, the same rule as descriptions. Definition changes are recorded in the administrator audit. (added 2026-12-02, DEC-16)

P: Per-record audit of value changes, by record type:

* Task: task activity (ACT-01).
* Project: the project history. This is the same history as for RAG changes (PR-05).
* Risk/issue: the history of that risk/issue record.
* Each entry holds the field key, the before and after values, the actor and the time. Long text gives an edit event without the old text.
* A type conversion or an option mapping (CF-10) writes one entry for each changed record, for every record type.
* Who can read project and risk/issue history entries is in 03-access-control. Proposed: the project owner and administrators, as for RAG history. This needs confirmation.

(added 2026-12-02, N-015, DEC-29)

**CF-13  P.** Board filters (KX-03) also offer organisation fields of these types: single-select, multi-select, person, checkbox, date (range) and number (range). Project boards also offer that project's custom fields. Search (FND-01) does not search custom field text in the first release. (added 2026-12-02, DEC-16)

**CF-14  P.** An administrator can promote a project custom field to an organisation field. Stored values are kept. This lets a field that several projects need become reportable without data loss. (added 2026-12-02, DEC-16)

P: Promotion never makes visible the values that CF-17 removed after a project move. 02-reporting, RCF-07, gives the rules for report filter use of a promoted field. (added 2026-12-02, R-007, R-028, DEC-28)

**CF-15  P.** Sortable field types and sort semantics for board Sort by (KX-11):

* text and URL: case-insensitive alphabetical order
* number
* date
* checkbox: unchecked first in ascending order
* single-select: by the option order that the field defines, not alphabetically
* person: by the alphabetically first display name among the selected people. C (DEC-27). (revised 2026-12-02, DEC-27, R-045)

Long text and multi-select fields are not sortable. (added 2026-12-02, DEC-24)

Note: Custom fields never create attention flags, and a custom date field is not a target date (02-reporting, RCF-05). A custom date or select field on tasks has no due-date, priority, reminder or notification behaviour (DEC-21). It does not change the manual card order (KX-04). A user can sort a board by it only for the current visit (KX-11). Sorting by custom fields is available only on boards (DEC-24). (revised 2026-12-02, DEC-21, DEC-23, DEC-24)

> Superseded by DEC-21, DEC-23 and DEC-24: "A custom date or select field on tasks has no due-date, priority or ordering behaviour. KX-02 and KX-04 stay unchanged."

### 7.5 Person fields and project moves

**CF-16  C.** Person field cardinality and picker projection (DEC-28):

* Each person field has a setting: single person or multiple people.
* A value holds at most 20 people.
* The person picker shows name and team only. It never shows email.

(added 2026-12-02, R-030, DEC-28)

P: Detail rules for person fields:

* The definition authority (CF-07) chooses single or multiple when it creates the field.
* A change from single to multiple is a safe conversion under CF-10. A change from multiple to single needs a new field.
* A value cannot hold the same person twice.
* The value stores the user ID. Cards, task detail, filters and sorting show the person's current name. An inactive person shows as inactive (CF-08).
* The picker searches enabled users by name and pages its results (section 12.1).
* A picker response holds only the user ID, the name and the names of the person's teams. It holds no email, role, account state or project membership.
* Who can use the picker is in 03-access-control (AC-26). 02-reporting (RCF-03) gives the rules for person values in exports.

(added 2026-12-02, R-030)

**CF-17  C.** Custom values on a project move (DEC-28):

* When a task moves to another project, its values in the old project's custom fields are removed from the task.
* The removed values stay only in the administrator audit.
* They are never shown in the new project, even after a field promotion (CF-14).

(added 2026-12-02, R-007, DEC-28)

P: Detail rules for project moves:

* The removal happens in the same transaction as the project-link change (AC-15). A move to no project (operational work) also removes these values.
* Organisation field values stay on the task unchanged.
* Task activity records that project custom field values were removed. It does not show the removed values.
* 03-access-control (AC-25 rule 23) gives the rules for earlier activity entries for those fields.
* If the task later returns to the old project, the removed values are not restored.
* The move preview states that the move removes these values (section 6.4, "Change task project link").

(added 2026-12-02, R-007)

## 8. Real-time behaviour

C (DEC-17): Changes made by one user appear for other users who view the same board, task or project within about 1 second, without a manual refresh.

Status: RT-01 is C. RT-02–RT-07 are P and need approval under open item OI-05. The DEC-28 sentence in RT-06 is C. (revised 2026-12-02, R-016, DEC-28) The access rule for live events is AC-27 in 03-access-control. The transport and event design are in ARCHITECTURE (real-time section). Under DEC-29, live events are invalidation-only: the client reads changed data again through the normal API. (revised 2026-12-02, DEC-29.1)

**RT-01  C.** Changes appear for other users viewing the same board, task detail or project page within about 1 second. (added 2026-12-02, DEC-17)

**RT-02  P.** Board behaviour:

* A live event names only the changed task or board column and a coarse change type. It never holds field values. (revised 2026-12-02, DEC-29.1)
* On an event, the client reads the affected cards and column counts again through the normal API. It then updates them in place. (revised 2026-12-02, DEC-29.1)
* While the user drags a card, that card does not move until the drop ends.
* A task that no longer matches the filter leaves the board with a short notice. This also applies when an event says that the task left this board. (revised 2026-12-02, DEC-29.1)
* The "last successful refresh time" in KX-01 becomes a connection indicator. It shows Live, or Reconnecting with the time of the last update received.

(added 2026-12-02, DEC-17)

> Superseded by DEC-29: "Incoming changes update cards and column counts in place."

P: The board can stay readable while the user loses access to one card, one field or one protected value. Then the client removes that data from the board, from its cached pages and from its queued updates at once. The client does not show it again. The access rule is AC-29 in 03-access-control. (added 2026-12-02, R-014)

**RT-03  P.** Open editors: when another user changes a task that is open in an editor, the client reads the task again through the normal API. It then shows "Changed by <name>" and the new values. Never discard unsaved text. The CON-01 conflict rules still apply on save (refer to D-05). (added 2026-12-02, DEC-17) (revised 2026-12-02, DEC-29.1)

P: These are the exceptions to "never discard unsaved text". If the user can no longer read the task, the editor closes with a non-disclosing notice. Then the client discards its unsaved text. If the user can no longer read one field, that field leaves the editor with its unsaved text. Unsaved text in fields that the user can still read is kept. (added 2026-12-02, R-014)

**RT-04  P.** Notifications (NT-01–NT-03) arrive live, and the unread count updates live. When the live connection is down, the client polls at most every 60 seconds. The old NT-03 polling rule becomes this fallback. (added 2026-12-02, DEC-17)

**RT-05  P.** Live traffic, received events and heartbeats are never user activity for the session idle clock (SES-01, refer to 04-non-functional-and-operations). (added 2026-12-02, DEC-17)

**RT-06  P.** Dashboards and reports stay current-position on load and on Refresh. DASH-02, RP-05 and CR-01 are unchanged (refer to 02-reporting). Dashboards and reports do not update live. (added 2026-12-02, DEC-17) C (DEC-28): Dashboards show no "new changes" hint in the first release. RP-08 is withdrawn. Dashboards refresh on load and on Refresh. (revised 2026-12-02, R-016, DEC-28)

> Superseded by DEC-28: "They can show 'New changes available — Refresh'."

**RT-07  P.** After a reconnect, the client reads all its open views again through the normal API. There is no event replay. Presence ("who is viewing") is not in the first release. (added 2026-12-02, DEC-17) (revised 2026-12-02, DEC-29.1)

> Superseded by DEC-29: "After a reconnect, the client receives the missed events. If too many events were missed, the client reloads the board (see ARCHITECTURE, real-time section)."

P: On sign-out or an account switch, the client clears all cached data and queued updates in every open tab before it shows anything else (03-access-control, AC-29). (added 2026-12-02, R-014)

## 9. Daily Kanban interaction contract

P: KX-01–KX-09 are the proposed interaction baseline for the first usable workflow. They preserve the confirmed four states, one responsible team, multiple equal assignees and project-link exception. DEC-03 and DEC-04 record the approval before Increment 2 (refer to 07-decision-register).

P: KX-10 and KX-11 extend this baseline with manual card order (DEC-23) and temporary board sorting (DEC-24). (added 2026-12-02, DEC-23, DEC-24)

### 9.1 Board frame and cards

**KX-01  P.** Desktop board order:

1. page title and project/team context
2. Create task and Refresh actions
3. filter controls and applied-filter summary
4. four labelled columns in the order To Do, In Progress, Blocked, Done.

Show the current authorised scope as ‘Work you can access’. Counts are computed before pagination. Show a connection indicator under RT-02: Live, or Reconnecting with the time of the last update received. A failed load or reconnect keeps an explicit stale/error indicator. (revised 2026-12-02, DEC-17)

> Superseded by DEC-17: "Show last successful refresh time; a failed refresh keeps an explicit stale/error indicator."

**KX-02  P.** Each card shows its stable task ID, title, responsible team, all assignees through a readable compact list, and project name or Operational origin where relevant. Never imply a task deadline or task priority from project fields. Open the task through its title. Offer a labelled Move to control and a task actions menu. A card with no assignee shows Unassigned. Multiple assignees do not create duplicate cards. Cards also show the custom fields selected under CF-06. The task ID shown is the readable display ID, for example `T-1042` (DEC-26). (revised 2026-12-02, DEC-16, DEC-26)

**KX-03  P.** Board filters: title/ID text and one assignment mode (Anyone, Me, Unassigned, or selected eligible people). A project board also filters by responsible team. A team board filters by project and Project/Operational origin. Combine different fields with AND and selected values within one field with OR. Show Clear filters. Restrict every option, count and result to the current actor's scope. A project filter excludes operational work and explains that result. Filters apply to all columns and loaded pages, without saved personal views. CF-13 gives the rules for custom field filters. (revised 2026-12-02, DEC-16)

**KX-04  P.** Load 50 cards per column initially, with Load more and the total matching count. Do not place a 5,000-task board in the browser at once. Card order rules (DEC-23):

* Each board has its own manual order per column. Reordering on a project board does not change the team board, and the reverse.
* A new task goes to the bottom of To Do on every board where it appears.
* A drag to another column places the card at the drop position on the board where the drag happened. On the other board, the card goes to the bottom of the destination column. (C, DEC-27)
* While a board sort is active (KX-11), a drag to another column places the card at the bottom of the destination column on both boards. Move to does the same. (added 2026-12-02, R-024)
* The non-drag Move to control places the card at the bottom of the destination column.
* Comments, edits and assignee changes never change position. Custom field changes never change position.
* A task that leaves a board and later returns goes to the bottom of its column on that board. Examples: a team change, a project-link change or a restore.
* Task priority remains unselected.

(revised 2026-12-02, DEC-23)

> Superseded by DEC-23: "Order each column by current-state entry timestamp ascending, then task ID ascending. New tasks and cross-column moves append to the destination. … Same-column drops do nothing; manual ranking and task priority remain unselected."

Note: DEC-23 closes open item OI-03.

P: Paging guarantees for Load more (KX-04, KX-11):

* A page request is bound to the board, the column, the filters and the sort that the user sees.
* When the column does not change between page requests, every matching card appears once. No card is missing or repeated.
* When the column changes between page requests, the server tells the client that the column changed. The client then reloads the loaded range of that column from the server.
* When a live change removes or adds a card in the loaded range, the client receives the new range from the server. It does not compute the range itself. The user's own move can show at once as a visual move.
* The server decides card positions, also under a sort by a field that is not shown on cards (KX-11).

(added 2026-12-02, R-022, R-023)

**KX-05  P.** Done initially shows tasks that entered their current Done state within the last 30 elapsed days, including the exact UTC cutoff. Label both the recent count and the complete authorised Done count under the other active filters. Show older Done removes only that display window. Older Done work remains searchable and reportable. Reopening a task changes its state normally. The display window never archives or deletes work.

### 9.2 Creation, detail and movement

**KX-06  P.** Create task opens a clearly labelled form: title (required), description (optional), responsible team (required), project/origin, and optional multiple assignees. On a project board, fix the project context. Preselect a team only when exactly one eligible choice exists. Otherwise require an explicit team choice. On a team board, preselect that team and require a Project or Operational choice. A project selection must be visible and writable for task creation. New tasks start in To Do. Show owner/team/visibility implications before the user saves. Preserve entered text on validation errors and prevent duplicate submissions.

**KX-07  P.** Task detail has a stable direct URL. It presents these items in this order: title/ID, status, project or Operational context, responsible team, assignees, custom fields, description, discussion and activity. A desktop side panel can show the same content. Narrow screens use a full page. Return to board restores the applied filters and usable position. The page address and history state hold only IDs and field keys (DEC-29.5). Free-text filter terms stay in the page memory only and are never written to the page address or history state. (revised 2026-12-02, N-017, DEC-29) Use explicit Save/Cancel for detail edits. Show pending, saved, denied and conflict states, and do not discard unsaved text. Show changes by other users under RT-03. Only display project-link controls to an actor who can perform that operation. The server enforces the same rule. (revised 2026-12-02, DEC-16, DEC-17)

**KX-08  P.** Dragging and Move to invoke one narrow workflow operation. Send destination, expected workflow revision and expected scope revision, never stale description or assignment fields. On success, refresh affected columns/counts and record one activity event. If a moved card falls outside the current filter/page, show a saved message and permitted task link. On failure, restore the server state and announce the reason. Recheck current visibility, action authority, archive/lifecycle state and scope revision transactionally. An unrelated description edit can coexist. A competing move or changed scope requires reload.

**KX-09  P.** On phones, use a labelled column selector with counts, plus an optional grouped list. Do not squeeze four columns into the viewport. Keep Create, filters, task detail, comments and Move to available by simple tap and keyboard. Restore focus after dialogs and announce successful/failed moves. Distinguish a genuinely empty column, no filter matches, loading failure and denied access. Apply changes from other users live under RT-02 and RT-03. Refresh after the actor's own save and on explicit Refresh. Do not replace an open editor or move cards underneath an ongoing drag. (revised 2026-12-02, DEC-17)

> Superseded by DEC-17: "Refresh after the actor's own save and on explicit Refresh; do not replace an open editor or move cards underneath an ongoing drag." (refresh-only behaviour)

### 9.3 Manual card order and board sorting

**KX-10  P.** Manual reorder (DEC-23):

* A user can drag a card within a column.
* The card menu also offers non-drag actions: Move up, Move down, Move to top and Move to bottom. These actions work by keyboard and by simple tap (WCAG 2.5.7 alternative).
* Reordering needs the same authority as moving a card (AC-08, refer to 03-access-control).
* A reorder is a narrow operation. It changes only the order on that board. It never conflicts with detail edits. (revised 2026-12-02, R-021)
* The request names the board and the column that the user saw (the intended column). If the card is no longer in that column, for example after a concurrent workflow move, the server rejects the reorder. The user sees a reload notice. The server never applies the reorder in another column or on another board. (added 2026-12-02, R-021)
* If one named neighbour has left the column, the server places the card next to the other named neighbour. If both named neighbours have left, the server rejects the reorder with a reload notice. (added 2026-12-02, R-021)
* When two users reorder in the same column at the same moment and both requests are still valid, both succeed. The last write sets the final position. (revised 2026-12-02, R-021)
* Other viewers see the new order live (RT-01).
* Reorders are not recorded in task activity.
* When filters are active, a reorder places the card relative to its visible neighbours.
* Move to top and Move to bottom work on the whole column, including cards that are not loaded yet.

(added 2026-12-02, DEC-23)

**KX-11  P.** Board Sort by (DEC-24):

* The options are:
  * manual order (the default)
  * task ID
  * title
  * time entered the current column
  * last updated
  * every active custom field of a sortable type (CF-15) that is available on that board, not only the fields shown on cards. C (DEC-27): this includes fields that are not shown on cards. (revised 2026-12-02, DEC-27, R-045)
* A team board offers organisation task fields. A project board also offers that project's custom fields.
* The user can sort ascending or descending. Empty values are always last.
* The sort applies within each column and across paging. Paging uses the guarantees after KX-04. (revised 2026-12-02, R-022)
* The sort is kept in the page address while the user stays on the board, and in the return-to-board state of KX-07. It is never saved per user.
* While a sort is active, drag to reorder within a column is off. The board says "Sorted by <field> — drag to reorder is off".
* While a sort is active, the non-drag reorder actions (Move up, Move down, Move to top, Move to bottom) are also off. (added 2026-12-02, R-024)
* Moving a card to another column still works while a sort is active. The card goes to the bottom of the destination column in the manual order on both boards (KX-04). Clearing the sort shows it there. (revised 2026-12-02, R-024)
* Clearing the sort returns the manual order.
* Sorting by custom fields is available only on boards. Report tables, dashboards, My tasks and search keep their own sort rules.

(added 2026-12-02, DEC-24)

## 10. Finding and following work

P: Search, My tasks and in-app notifications are proposed first-release scope. They need no separate search service, email integration or saved-view system. DEC-03 records approval (refer to 07-decision-register). POL-01 controls their visibility (refer to ARCHITECTURE).

**FND-01  P.** Provide global project/task search by case-insensitive exact/prefix stable ID and name/title text. For tasks, the searchable ID is the readable display ID, for example `T-1042` (DEC-26). Search no discussion, retained revisions or withdrawn text in this release. Portfolio viewers receive permitted projects only. Contributors/administrators also receive permitted tasks. Apply authorisation before matching, suggestions, snippets, totals and pagination. Default to unarchived records. An explicit archive switch includes permitted archived work. Use the existing PostgreSQL service, indexed queries, a 200-character query limit and the one stable sort order in the display-ID lookup rules below. Include search in the approved interactive performance workload. (revised 2026-12-02, DEC-26) (revised 2026-12-02, R-049, DEC-29)

> Superseded (R-049, DEC-29): "stable ordering: exact ID first, then title/name and ID"

P: Display-ID lookup (DEC-26, DEC-27):

* Matching is case-insensitive.
* A term with the `T-` prefix matches task display IDs only. A term with the `P-` prefix matches project display IDs only.
* A prefixed term matches the exact display ID, or display IDs that start with the term. For example, `T-104` matches `T-1042`.
* A number without a prefix matches task and project display numbers. An exact number match comes before any prefix match. For example, `104` lists `T-104` and `P-104` before `T-1042`. A number without a prefix also matches title and name text. (revised 2026-12-02, R-049, DEC-29)
* Risks/issues are not in search in the first release. A term with the `RI-` prefix is treated as ordinary text.
* Order: exact display-ID matches, then display-ID prefix matches, then title/name matches. Within each group, projects come before tasks, then display ID ascending. This is the only sort order for search results. (revised 2026-12-02, R-049, DEC-29)
* The display ID is for people to read and search. API requests identify records by their canonical ID. A canonical ID is not a search term.
* There is no separate direct lookup by display ID. A "lookup" in these rules is a search for a display ID. (revised 2026-12-02, R-049, DEC-29)
* A lookup of a display ID that the actor cannot read has the same result as a display ID that does not exist. Search never shows sequence positions or how many numbers were issued.

(added 2026-12-02, R-049)

**MY-01  P.** Provide a fixed My tasks page for contributors/administrators, as their proposed landing page. Portfolio remains the viewer landing page. Select tasks where the current user is one of the stored assignees and still has task access. Default to unarchived To Do/In Progress/Blocked work whose parent is not archived. Offer state, team, project and work-origin filters and explicit Done/archive inclusion. Show each task once with a direct permitted link. This is a fixed product view, not saved personal filter management.

**NT-01  P.** Provide an in-app inbox and unread count. Notify each newly added eligible assignee of assignment, and current eligible assignees of another person's new comment or workflow-state change. Omit the actor. Assignment replacement notifies only newly added people. Editing an existing comment does not create another notification. This proposal includes no email, browser push, mentions, watchers or external messaging.

**NT-02  P.** Create notification records atomically with the business event and make the recipient/event pair unique. Store recipient, task/event identifiers, created time and read time. Resolve visible labels from current authorised data. Do not copy comment bodies. Recheck recipient state/role and task access for rows, links and unread counts. Revoked or withdrawn targets contribute no displayed content or unread count. An assignment never creates access.

**NT-03  P.** Support unread/all filters, opening the permitted task, individual Mark read and Mark all currently accessible notifications read. Page by newest first. New notifications and the unread count arrive live under RT-04. When the live connection is down, refresh on opening and, while the inbox indicator is visible, at most every 60 seconds. Pause this fallback polling when the page is hidden. Live traffic and polls do not extend idle sessions (RT-05). Proposed notification retention is 90 days. Deleting notifications does not delete task activity. Store no delivery promise while a user is signed out. (revised 2026-12-02, DEC-17)

> Superseded by DEC-17: "Refresh on opening and, while the inbox indicator is visible, at most every 60 seconds; pause polling when the page is hidden. Polls do not extend idle sessions." (polling as the primary mechanism)

### 10.1 Maintenance actions and onboarding

**BK-01  P.** Allow selected-task bulk assignee replacement, responsible-team change and archive, with a proposed limit of 100 explicit selected IDs. Bulk archive is limited to Done tasks initially. Show action, selected count and resulting team/assignees before confirmation. Select all means only the explicitly selected set, never an undisclosed entire filtered population. Bulk project-link changes and bulk workflow-state moves are outside this minimal set.

**BK-02  P.** Recheck current visibility, per-action permission, destination eligibility, lifecycle and revision for every selected task within one atomic transaction. One stale, denied or invalid item prevents the whole batch. Show non-disclosing errors. Commit one activity event per changed task. Never use bulk editing to bypass project-link authority. A team-retirement checklist uses this operation to transfer outstanding work. Remaining Done/history references stay readable under the agreed visibility policy.

**ON-01  P.** Keep confirmed Viewer-first admission. Explain the current role on first sign-in and identify the configured internal support contact. Administrators can select already-admitted, verified profiles for local Contributor promotion and team membership setup, with a preview and audit. Do not pre-match identities by email or infer elevated roles from an Okta assignment. Exact contact details remain a deployment input.

**ACT-01  P.** Add task activity for creation, workflow, responsible-team/project link, assignees and archive/restore changes. Record actor, server time, action and safe before/after identifiers. Write it atomically with the task change. Record title/description edits as edit events. Do not expose old text through ordinary activity. Current task readers can see authorised activity. Restrict full audit to administrators. Resolve old project/team labels against current access and redact inaccessible references. Record history does not introduce historical reporting or flow metrics. Custom field value changes are recorded under CF-12. (revised 2026-12-02, DEC-16)

**ON-02  P.** For planned leavers, transfer project ownership and review task/risk responsibility before departure. For urgent departures, suspend first. Outstanding ownership must never delay revocation. Provide an administrator queue for projects owned by suspended or role-ineligible people, and a task filter for outstanding work with no active eligible assignee. Preserve historical references. Eligibility means an unsuspended Contributor/administrator who can currently read the task, with team membership where required for operational work.

**ON-03  P.** Keep unassigned_outstanding as no stored assignments and state not Done. Add needs_active_assignee as state not Done and no stored assignee currently eligible, applying the selected archive scope. These conditions can possibly overlap. Do not sum them as distinct work. Surface the second condition in authorised task views and the team report/CSV. Report actor-specific totals only. Never show hidden-record counts.

## 11. Publication, lifecycle and ownership decisions

P: The policies below require explicit product decisions. They do not silently amend confirmed ownership or role permissions. 03-access-control is the canonical permission source. This section defines the proposed content and state behaviour.

**PUB-01  P.** The project owner or administrator can correct or withdraw a published progress update or risk/issue, with a required correction/withdrawal reason. Keep immutable original and revised bodies, actor/time and reason in an administrator-only audit. Ordinary readers see the current corrected text with an edited marker, or no withdrawn item. Direct record reads, search, counts, dashboards, report datasets and future export downloads must exclude withdrawn content. An administrator can restore a withdrawn item after review. The restoration is audited and does not manufacture a new progress date.

**PUB-02  P.** Separate immutable progress_published_at from edited_at. Correcting wording preserves progress_published_at and does not reset the 14-day freshness calculation. Publishing a genuinely new update creates a new record and new publication time. After withdrawal, the latest remaining published record supplies the update. If none remains, show No written update, not Stale. Existing report update_at means this progress publication time. Do not permit ordinary backdating in the first release.

**PUB-03  P.** Exclude withdrawn risks/issues from ordinary unresolved counts and register results. Invalidate pending or temporary exports when published content is corrected, withdrawn or restored. Retained audit text is not exposed through project readers, task history or ordinary exports. Already downloaded files and information already shown to a user cannot be recalled. Subsequent server requests must use current policy and content.

**PUB-04  P.** When a project has blocked work, prompt its owner to explain the project-level consequence and next action in the written progress update. Link the viewer's blocked-project indicator to that permitted summary/update. Do not automatically copy task IDs, titles or discussion into viewer-visible text. A separate mandatory blocker-summary field is not added.

### 11.1 Work-state rules

**LIF-01  P.** For an unarchived task in an unarchived Planned, Active or On Hold project, ordinary permitted task work is enabled. Completed or Cancelled projects prohibit these actions until the owner/administrator reopens the project into one of the first three states:

* new tasks
* content/assignee/team/status edits
* new comments
* project-link moves into or out of them.

Project fields and corrections remain owner/administrator actions. Reopening never changes task status automatically.

**LIF-02  P.** Archived projects/tasks are read-only for ordinary business edits. Explicit exceptions:

* existing authorised archive/restore operations
* owner/administrator access/ownership management
* PUB-01 correction/withdrawal/restoration of published project text.

Restoring a task within an archived parent clears only its task archive flag and leaves it absent from ordinary boards. Restoring a project leaves lifecycle and individually archived tasks unchanged. Archive/restore is housekeeping, not completion.

P: LIF-03 is the canonical rule for lifecycle actions. Where LIF-01 or LIF-02 differ from LIF-03, LIF-03 applies. LIF-03 has one archived exception that LIF-02 does not list. An administrator can hide a comment on an archived task or on a task in an archived project (CO-01). Hiding a comment is moderation. It is not an ordinary business edit. (added 2026-12-02, N-014, DEC-29)

**LIF-03  P.** Action-by-state matrix. It applies LIF-01 and LIF-02 to every action. It applies to direct API requests, bulk actions and background jobs, not only to interface controls. AC-19 (03-access-control) enforces it. Who can perform each action is in 03-access-control. (added 2026-12-02, R-026) LIF-03 is the canonical rule for lifecycle actions. LIF-01, LIF-02 and AC-19 refer to it. (revised 2026-12-02, N-014, DEC-29)

States:

* **Open**: an unarchived task in an unarchived Planned, Active or On Hold project, or an unarchived operational task. For project actions, an unarchived project in one of these states.
* **Closed**: an unarchived Completed or Cancelled project and its unarchived tasks.
* **Archived project**: the project is archived. Its tasks are effectively archived (D-06).
* **Archived task**: the task's own archive flag is set, and its project is not archived or it has no project.

| Action | Open | Closed | Archived project | Archived task |
|---|---|---|---|---|
| Create task | Allowed | Denied | Denied | — |
| Edit task details, assignees, responsible team or task custom field values | Allowed | Denied | Denied | Denied |
| Change workflow state (drag, Move to) | Allowed | Denied | Denied | Denied |
| Manual reorder (KX-10) | Allowed | Denied | Denied | Denied |
| Change project link into or out of the project | Allowed | Denied | Denied | Denied |
| Add a comment | Allowed | Denied | Denied | Denied |
| Edit own comment | Allowed | Denied | Denied | Denied |
| Hide a comment (administrator) | Allowed | Allowed | Allowed | Allowed |
| Archive or restore a task | Allowed | Allowed | Allowed. A restored task stays off active boards (LIF-02) | Allowed |
| Edit project information (PR-02), including reopening | Allowed | Allowed | Denied | — |
| Organisation custom field values on the project | Allowed | Allowed | Denied | — |
| Set RAG rating (PR-05) | Allowed | Allowed | Denied | — |
| Add a progress update | Allowed | Allowed | Denied | — |
| Correct, withdraw or restore published text (PUB-01) | Allowed | Allowed | Allowed | — |
| Create or edit a risk/issue, including its custom field values | Allowed | Allowed | Denied | — |
| Project custom field definitions: create, change, retire, restore, promote, show on cards | Allowed | Allowed | Denied | — |
| Access and ownership management | Allowed | Allowed | Allowed | — |
| Archive or restore the project | Allowed | Allowed | Allowed | — |

"—" means that the action does not apply to that state.

* A bulk action (BK-01) checks each selected task against its row. One denied task stops the whole batch (BK-02).
* A definition change on an organisation field (CF-10) updates stored values on records in every state. It is a definition change, not an ordinary edit of those records.
* LIF-01 and LIF-02 do not state the Closed rows for comment editing, comment hiding, progress updates, risks/issues and project custom field definitions. This matrix proposes them. The Closed row for definitions answers the open point on AC-24 rule 9 in 03-access-control.

(added 2026-12-02, R-026)

### 11.2 Optional changes to confirmed authority

**OPT-01  Not adopted (DEC-31.1).** (revised 2026-12-02, DEC-31) Superseded by DEC-31: the marker was "P". GI-03 option: allow a risk/issue's named responsible person to edit only its action notes and record status. This applies only while the person is a Contributor/administrator with project access. Other fields, assignment and withdrawal remain owner/administrator-only. Until this amendment is approved, the confirmed owner/administrator-only rule and AT-02 continue unchanged.

Note (DEC-31): DEC-31.1 does not adopt OPT-01 (DEC-12). The confirmed owner/administrator-only risk management and AT-02 stay. The OPT-01 text above is kept as history. (revised 2026-12-02, DEC-31)

**OPT-02  Not adopted (DEC-31.1).** (revised 2026-12-02, DEC-31) Superseded by DEC-31: the marker was "P". GI-07 option: let administrators select an eligible initial owner during project creation. Contributors still become owner of their own new projects. Record creator and owner separately. Until approved, the confirmed creator-as-initial-owner rule and AT-01 continue unchanged. The first usable workflow does not need this optional convenience.

Note (DEC-31): DEC-31.1 does not adopt OPT-02 (DEC-13). The confirmed create-then-transfer rule and AT-01 stay. The OPT-02 text above is kept as history. (revised 2026-12-02, DEC-31)

## 12. Product design and field limits

**UX-01  C.** Provide a polished, responsive interface that is easy to use and straightforward to maintain.

P: Establish a small reusable design system for typography, spacing, colours, buttons, forms, cards and dialogs. Use clear status labels, project/operational identifiers, readable assignees, useful empty states and explicit saved/error feedback. Review project overview, board and task-detail designs before building all screens.

P: Usability checklist for UX-01. Before the pilot, a review records evidence for each item:

* First-time Contributors complete the core journeys in moderated sessions. Nobody helps them. The journeys are:
  * create a task
  * move a card
  * reorder a card
  * comment
  * find a task by display ID
  * update a project and its RAG rating
  * download a report.

  The review records the number of participants.
* Every write action shows pending, saved, denied and conflict states (KX-07).
* Empty, no-match, loading-failure and denied states are distinct (KX-09).
* Keyboard, pointer and screen-reader sessions include live updates during a drag and during editing. Live announcements must not move focus or interrupt the user's input. The accessibility rules are in 04-non-functional-and-operations.
* Reviewed screens use the shared design-system components.

(added 2026-12-02, R-051)

P: Feedback target. After a drag, Move to, a reorder action or a task-detail Save, the interface shows pending feedback within 100 ms of the input. This applies on the supported browsers and devices in 04-non-functional-and-operations. Pending feedback is not a saved confirmation. The interface shows the saved state only after the server acknowledges the change. The acknowledgement target is in 04-non-functional-and-operations. (added 2026-12-02, R-051)

Responsive behaviour, accessibility, browser support and time display are in 04-non-functional-and-operations.

### 12.1 Proposed validation and loading limits

| Input or view | Initial limit |
|---|---|
| Project name / team name | 200 / 100 Unicode characters. |
| Task or risk/issue title | 250 Unicode characters. Nonblank. |
| Project, task or risk/issue description | 20,000 Unicode characters. |
| Comment / progress update / action notes | 10,000 Unicode characters per entry. |
| Lists and board columns | 50 records per page or initial column load. Maximum 200 per request. Show visible totals and an explicit way to load more. |
| Custom field definitions and values | Refer to CF-11. (added 2026-12-02, DEC-16) |

P: Enforce limits consistently on the server and in the interface. Report errors, and do not silently truncate text. Pagination must not change totals or permissions. Do not impose the planning workload as a business limit on projects, tasks or people.

## 13. Related acceptance tests

Acceptance tests are not repeated here. The tests that verify this document are:

| Area | Tests | Document |
|---|---|---|
| Core workflows | AT-01–AT-13 | 06-delivery-and-acceptance |
| Lifecycle, concurrency and archive | AT-25–AT-29 | 06-delivery-and-acceptance |
| Field boundaries and pagination | AT-37 | 06-delivery-and-acceptance |
| Configurable fields and real-time | AT-54–AT-69 (functional) | 06-delivery-and-acceptance |
| RAG rating, manual order, board Sort by, display IDs, custom fields used as dates/priority/labels | AT-93–AT-99 (functional) | 06-delivery-and-acceptance |
| Archive truth table, action-by-state matrix, person fields, project moves, reorder and paging, display-ID lookup, usability (version 0.3) | AT-120–AT-139 (functional) | 06-delivery-and-acceptance |
| Access, including custom field, live-event, RAG and reorder access | AT-14–AT-24, AT-38, AT-39, AT-41, AT-43, AT-70 onward (including AT-91–AT-92 and AT-100–AT-111) | 03-access-control |

## 14. Changes from specification v1.11

### 14.1 Content moved here

| Content in this document | Source in spec v1.11 |
|---|---|
| Section 1: SC-01–SC-08, first-release boundaries | §1 (status legend moved to 00-overview) |
| Section 2: PR-01–PR-04, RI-01, risk/issue record, update history | §2 |
| Section 3: TK-01–TK-03, KB-01–KB-03, board behaviour, CO-01 | §3 |
| Section 4: D-01, D-04, D-05 | §5 (VS-01, VS-02, D-02, D-03 moved to 03-access-control) |
| Section 5: conceptual model and integrity rules | §7 |
| Section 6: journeys, read operations, shared rules, write operations, consistency | §8, §9 |
| Section 9: KX-01–KX-09 | §33 |
| Section 10: FND-01, MY-01, NT-01–NT-03, BK-01, BK-02, ON-01–ON-03, ACT-01 | §34 |
| Section 11: PUB-01–PUB-04, LIF-01, LIF-02, OPT-01, OPT-02 | §35 |
| Section 12: UX-01, design-system paragraph, validation and loading limits | §17 (responsive, accessibility, browsers and time display moved to 04-non-functional-and-operations) |
| Section 7: CF-01–CF-15 | New (DEC-16, brief rules). CF-15 added in 0.2 (DEC-24) |
| Section 8: RT-01–RT-07 | New (DEC-17, brief rules) |
| Section 1.3: out-of-scope list | New (DEC-18, DEC-19) |
| Section 9.3: KX-10, KX-11 | New in 0.2 (DEC-23, DEC-24, addendum rules) |
| Section 2: PR-05 | New in 0.2 (DEC-22, addendum rules) |
| Section 4.1: D-06 | New in 0.3 (R-048) |
| Section 7.5: CF-16, CF-17 | New in 0.3 (DEC-28, R-007, R-030) |
| Section 11.1: LIF-03 | New in 0.3 (R-026) |

### 14.2 Requirements revised or added

| ID or text | Change | Decision |
|---|---|---|
| First-release boundaries | Added scope statement, internal API statement and out-of-scope list (section 1.3) | DEC-18, DEC-19 |
| PR-02 | Added custom fields row | DEC-16 |
| Risk/issue record | Added custom field values | DEC-16 |
| Task data table | Added custom fields row | DEC-16 |
| D-01 | Changes appear within about 1 second instead of on next refresh | DEC-17 |
| D-04 | Added note that archiving keeps custom field values | DEC-16 |
| §7 model intro | Public API sentence replaced by internal versioned JSON API | DEC-19 |
| Project, Task, Risk or issue records | Added custom field values | DEC-16 |
| Field definition record | Added | DEC-16 |
| Integrity rules | Added value validation and project-move rule for custom values | DEC-16 |
| Stack paragraph (§7 end) | Stack reference now points to ARCHITECTURE | DEC-15 |
| Journeys intro | Stack and API reference | DEC-15, DEC-19 |
| Project details journey | Custom fields and live updates | DEC-16, DEC-17 |
| Administration journey | Field definitions. Application-built administration screens | DEC-15, DEC-16 |
| Get selectable people/teams | Person fields | DEC-16 |
| Read field definitions, Subscribe to live changes | Added read operations | DEC-16, DEC-17 |
| Write-operation intro | Operations exposed through versioned JSON API | DEC-19 |
| Set custom field values, Manage field definitions | Added write operations | DEC-16 |
| Consistency and errors | Internal API confirmed. External API deferred | DEC-19 |
| CF-01–CF-03 | Added (C) | DEC-16 |
| CF-04–CF-14 | Added (P), with added detail on display flags (CF-04), "next edit" exceptions (CF-05), lifecycle locks (CF-07) and person fields not being assignments (CF-08) | DEC-16 |
| RT-01 | Added (C) | DEC-17 |
| RT-02–RT-07 | Added (P) | DEC-17 |
| KX-01 | Refresh time replaced by connection indicator | DEC-17 |
| KX-02 | Cards show custom fields under CF-06 | DEC-16 |
| KX-03 | Custom field filters under CF-13 | DEC-16 |
| KX-07 | Custom fields in task detail. Live changes under RT-03 | DEC-16, DEC-17 |
| KX-09 | Live changes applied. Refresh-only behaviour superseded | DEC-17 |
| NT-03 | Live delivery. Polling becomes fallback | DEC-17 |
| ACT-01 | Custom field value changes under CF-12 | DEC-16 |
| Validation limits table | Added custom field row | DEC-16 |
| Section references | "Section N" references replaced by document and ID references | Writing rule 5 |

### 14.3 Changes in version 0.2 (2026-12-02, addendum 2)

| ID or text | Change | Decision |
|---|---|---|
| Header, related documents | Version 0.2. Decision and open item ranges updated | DEC-20–DEC-26 |
| Terminology note | "Project custom field" is the only term for the second tier. "Standard project fields" defined | Addendum 2 |
| SC-01 | Added no-migration statement. The Monday.com conflict is kept as a history note (OI-01 closed) | DEC-25 |
| First-release boundaries | Health-rating sentence superseded in part by the manual RAG rating | DEC-22 |
| First-release boundaries note | Custom fields as dates, priority and labels are valid and have no system behaviour. Old "no ordering" wording superseded | DEC-21, DEC-24 |
| Out-of-scope list | Import row now cites DEC-25. Health-rating row limited to calculated ratings. Added saved board sort | DEC-22, DEC-24, DEC-25 |
| PR-02 | Added RAG rating row (C) | DEC-22 |
| PR-03 | Health-rating sentence superseded in part | DEC-22 |
| PR-05 | Added (P): RAG rating rules | DEC-22 |
| Board behaviour (section 3.1) | Manual card order selected. Old "manual ranking remain unselected" wording superseded | DEC-23, DEC-24 |
| Task data table, identifier row | Readable display ID (C) | DEC-26 |
| Project and Task records | RAG fields and history. Display ID and one manual position per board | DEC-22, DEC-23, DEC-26 |
| Integrity rules, CF-06, CF-07, CF-11, CF-13, CF-14 | "Project fields" renamed to "project custom fields" (wording only, no rule change) | Addendum 2 |
| Project details journey | Shows the RAG rating | DEC-22 |
| Set RAG rating, Reorder card | Added write operations (P) | DEC-22, DEC-23 |
| CF-15 | Added (P): sortable field types and sort semantics | DEC-24 |
| Section 7 end note | Dates, priority and labels have no system behaviour. Board-only sorting. Old wording superseded | DEC-21, DEC-23, DEC-24 |
| Section 9 intro | Added note that KX-10 and KX-11 extend the baseline | DEC-23, DEC-24 |
| KX-02 | Cards show the readable display ID | DEC-26 |
| KX-04 | Entry-time ordering replaced by per-board manual order. Old text kept as superseded. OI-03 closed | DEC-23 |
| KX-10 | Added (P): manual reorder | DEC-23 |
| KX-11 | Added (P): board Sort by | DEC-24 |
| FND-01 | Task search uses the readable display ID | DEC-26 |
| Related acceptance tests | Added AT-91–AT-92 (03) and AT-93–AT-99 (06) | DEC-21–DEC-24, DEC-26 |

### 14.4 Changes in version 0.3 (2026-12-02, addendum 3: independent review)

| ID or text | Change | Decision or finding |
|---|---|---|
| Header, related documents | Version 0.3. Decision range DEC-01–DEC-28, AR-01, AC-01–AC-29 | DEC-28 |
| Task data table, identifier row | `P-` and `RI-` prefixes marked C. Old proposal kept as superseded. Accepted inference risk AR-01 | R-045 (DEC-27), R-032, DEC-28 |
| D-06 | Added (P): parent/child archive truth table and the three archive scopes | R-048 |
| Integrity rules | Source-project custom values are removed on a move (C). Old "stay stored, show again" rule kept as superseded | R-007, DEC-28 |
| Get selectable people/teams | Person picker shows name and team only (C) | R-030, DEC-28 |
| Change task project link | Source access by reference to 03. Preview of the destination audience and of removed custom values | R-007, R-008, DEC-28 |
| Archive / restore, Reorder card, Manage field definitions | Views use the rules in D-06. Intended column. One-transaction conversion | R-048, R-021, R-027 |
| Section 7 status | CF-15 person sort (C, DEC-27) and CF-16, CF-17 core rules (C, DEC-28) | R-045, DEC-28 |
| CF-10 | Conversion and option mapping in one transaction. Authority and state checked inside it. Required-field rule | R-027 |
| CF-11 | Added person value limit (20 people) | R-030, DEC-28 |
| CF-14 | Promotion never shows values removed under CF-17. Report filters use the rules in RCF-07 | R-007, R-028, DEC-28 |
| CF-15 | Person sort rule marked C | R-045 (DEC-27) |
| CF-16 | Added (C core, P detail): person field cardinality and picker projection | R-030, DEC-28 |
| CF-17 | Added (C core, P detail): custom values on a project move | R-007, DEC-28 |
| RT-02, RT-03, RT-07 | Client purge on partial access loss, sign-out and account switch. Editor exception for unreadable data | R-014 |
| RT-06 | No dashboard "new changes" hint (C). RP-08 withdrawn. Old text kept as superseded | R-016, DEC-28 |
| KX-04 | Sorted cross-column drop goes to the bottom on both boards. Paging guarantees for Load more | R-024, R-022, R-023 |
| KX-10 | "Never conflicts" limited to detail edits. Intended column. Neighbour rules | R-021 |
| KX-11 | DEC-27 clause marked C. Non-drag reorder off while sorted. Cross-column move placement. Paging reference | R-045, R-024, R-022 |
| FND-01 | Added display-ID lookup rules | R-049 |
| LIF-03 | Added (P): action-by-state matrix | R-026 |
| UX-01 | Added usability checklist and feedback target (P) | R-051 |
| Related acceptance tests | Added AT-100–AT-119 (03) and AT-120–AT-139 (06) | Addendum 3 |

### 14.5 Changes in version 0.4 (2026-12-02, addendum 4: re-check of the independent review)

| ID or text | Change | Decision or finding |
|---|---|---|
| Header, related documents | Version 0.4. Decision range DEC-01–DEC-29, open items OI-01–OI-10 | DEC-29 |
| First-release boundaries (DEC-19) | Added interpretation note: one service boundary, OpenAPI for HTTP and a small live-message schema | R-050, DEC-29 |
| D-04, "Browse archived work" | Comment hiding on archived work. LIF-03 is the canonical list of exceptions | N-014, DEC-29 |
| Subscribe to live changes | Events hold identifiers and a change type only. The client reads data again | DEC-29.1 |
| Change task project link | Same-team eligibility for detachment. Previewed audience and content revalidated at save | R-008, DEC-29 |
| CF-10 | Single person → multiple people added to the safe conversions. Who can start each job. One history entry per changed record | N-015, DEC-29 |
| CF-12 | Added per-record audit by record type (task, project, risk/issue) | N-015, DEC-29 |
| Section 8 status, RT-02, RT-03 | Invalidation-only events: the client reads changed data again through the normal API. Old RT-02 bullet kept as superseded | DEC-29.1 |
| RT-07 | Client reads its open views again after a reconnect. No event replay. Old text kept as superseded | DEC-29.1 |
| LIF-02, LIF-03 | LIF-03 is canonical for lifecycle actions. Archived comment-hiding exception reconciled | N-014, DEC-29 |
| FND-01 | One sort order. Exact match for numbers without a prefix before prefix matches. No separate direct lookup. Old ordering text kept as superseded | R-049, DEC-29 |

### 14.6 STE-based (advisory) language pass, 2026-12-02

This pass changes the language only. It does not change scope, conditions, numbers, actors, exceptions, IDs, status markers, revision markers, table columns or heading numbers. The text is STE-based (advisory). It is not STE-compliant.

Level and text type:

* Level: advisory (ASD-STE100 Issue 9). All structural rules apply. Dictionary findings are suggestions, except weak modals and part-of-speech or meaning traps.
* Text type: descriptive (25 words at most for each sentence). The checker ran with `--mode descriptive`. Requirement statements keep their imperative form, because they are instructions to the implementer.

Checker results (`ste_check.py`, descriptive, advisory, shared `--tn` list), before this section was added:

| Finding | Before | After |
|---|---|---|
| Errors | 133 | 8 |
| Review findings | 230 | 202 |

The 8 remaining errors are accepted:

* 5 semicolons are in quoted superseded text. That text is a historical quotation and stays unchanged.
* 1 semicolon is the status marker "P; C" in the task data table. Status markers stay unchanged.
* "has blocked work" (PUB-04) is not a perfect tense. "has" shows possession.
* "housekeeping" (LIF-02) is a noun, not a progressive tense.

The review findings that remain are these types:

* Past participles used as adjectives, and descriptive passives where the actor is not known (rule 3.6).
* "-ing" words used as nouns, modifiers or labels, for example "reporting", "existing", "paging" (rule 3.5).
* "above" and "below" for a position in this document, and "see" with the meaning "see on the screen" (rule 1.3).
* The operation label "Get selectable people/teams" (rule 1.3). It is a name that other text refers to.

Main changes:

* Semicolons replaced by two sentences, or by commas in lists of attributes.
* "may" mapped by meaning: permission to "can", possibility to "can possibly". "may not" did not occur.
* "follow" (meaning "obey" or "use the rules in") changed to "use the rules in", "gives the rules for" or "are the same as". "see" (meaning "refer to") changed to "refer to".
* "admin" and "admins" changed to "administrator" and "administrators".
* Long inline enumerations changed to vertical lists (KX-01, KX-11, LIF-01, LIF-02, UX-01 checklist).
* Sentences longer than 25 words divided. Progressive and perfect tenses changed to simple tenses. Passives changed to active voice where the actor is known.

Technical nouns and verbs kept, in addition to the shared `--tn` list:

* card, field definition, help text, display order, picker, inbox, My tasks, Move to, Load more, Sort by, Live, Reconnecting
* unarchived, transaction, pagination, polling, heartbeat, moderation, timezone, Unicode, housekeeping.

Deliberate deviations:

* British spelling (organisation, authorisation, behaviour, colour) stays, because the requester's organisation uses British English.
* Ordinary words that are not in the STE dictionary (for example "per", "existing", "already", "people") stay, because the level is advisory.
* Slash pairs such as "Contributors/administrators" and "owner/administrator" stay, because the source uses this form for role pairs.
* Quoted superseded text and other quotations stay word for word.

Changed confirmed (C) statements. The approver must examine each one:

| ID | Before | After |
|---|---|---|
| SC-03 | Each task has one responsible team and may have multiple assignees with equal responsibility. | Each task has one responsible team and can have multiple assignees with equal responsibility. |
| SC-07 | Deploy on an existing Linux server or VM; Docker containers are supported. | Deploy on an existing Linux server or VM. Docker containers are supported. |
| Section 1.2, first C paragraph | Named portfolios are deferred; the combined project list provides the initial portfolio overview. … effort estimates have not been requested. | Named portfolios are deferred. The combined project list provides the initial portfolio overview. … effort estimates were not requested. |
| Section 1.2, C (DEC-21) | The boundary above ("task due dates, task priority … labels … have not been requested") stays true for built-in features. | The boundary above ("task due dates, task priority … labels … were not requested") stays true for built-in features. |
| PR-02 | Supporting a field does not make it mandatory at creation; the proposed validation rules are separate. | Supporting a field does not make it mandatory at creation. The proposed validation rules are separate. |
| PR-02 table, Risks and issues | Individual tracked records belonging to the project; proposed fields below. | Individual tracked records belonging to the project. The proposed fields are below. |
| PR-02 table, Visibility and access | Organisation-visible by default; restricted when selected, with person and/or team grants. | Organisation-visible by default. Restricted when selected, with person and/or team grants. |
| TK-01 | A project board shows that project’s tasks across teams; a team board shows its project tasks and operational tasks together. | A project board shows that project’s tasks across teams. A team board shows its project tasks and operational tasks together. |
| Task data table, Identifier and title | Search by display ID follows FND-01. | FND-01 gives the rules for search by display ID. |
| Task data table, Assignees | Multiple equal assignees; P: zero or more … | Multiple equal assignees. P: zero or more … |
| Task data table, Task status | To Do, In Progress, Blocked or Done; P: initially To Do. | To Do, In Progress, Blocked or Done. P: initially To Do. |
| Task data table, Comments | Discussion attached to the task; details below. | Discussion attached to the task. The details are below. |
| CO-01 | Contributors/admins with task access may comment. Authors may edit their own comments; administrators may hide comments while retaining records. | Contributors/administrators with task access can comment. Authors can edit their own comments. Administrators can hide comments while retaining records. |
| Section 5, stack paragraph | C: The architecture records the selected application stack (see ARCHITECTURE; DEC-15 supersedes the v1.11 stack). | C: The architecture records the selected application stack (refer to ARCHITECTURE). DEC-15 supersedes the v1.11 stack. |
| KX-11, first item (C (DEC-27) clause) | The options are: manual order (the default), task ID, title, time entered the current column, last updated, and every active custom field … | The same words as a vertical list after "The options are:". The C (DEC-27) clause is unchanged. |

Modals and meanings that the requester must examine:

* Task data table, Identifier and title: it is not clear if "Search by display ID follows FND-01" is part of the C text. This pass records it as C.
* CO-01, SC-03, section 5 (Team membership), section 6.1 (Project overview, Project details), section 6.2 (Read field definitions), section 6.4 (Add / edit comment), KX-07, ON-01, ACT-01, PUB-01, LIF-03: "may" is read as permission and changed to "can".
* KX-08: "An unrelated description edit may coexist" is read as permission and changed to "can coexist".
* ON-03: "These conditions may overlap" is read as possibility ("can possibly overlap"). "must not be summed" changed to "Do not sum them".
* Task data table, Responsible team: "no task may be saved without it" (prohibition) changed to "Never save a task without a responsible team".
* OPT-02: "This optional convenience need not block the first usable workflow" changed to "The first usable workflow does not need this optional convenience".
* UX-01 checklist: "The number of participants is to record" changed to "The review records the number of participants". The source can possibly mean that the number is not decided at this time.
* CF-05: "can be marked" changed to "The authority that defines an organisation field … can mark it". The actor comes from CF-04 ("The authority that defines the field sets them").
* CF-10 and RT-03: the actor "the server" or "the client" is added to passive sentences. The surrounding text names that actor.

### 14.7 Changes in version 0.5 (2026-12-02, DEC-30)

| ID or text | Change | Decision or finding |
|---|---|---|
| Header, related documents | Version 0.5. Decision range DEC-01–DEC-30. OI-09 and OI-10 closed by DEC-30. No requirement in this document changes | DEC-30 |

### 14.8 Changes in version 0.6 (2026-12-02, DEC-31)

| ID or text | Change | Decision or finding |
|---|---|---|
| Header | Version 0.6. Decision range DEC-15–DEC-31 | DEC-31 |
| OPT-01, OPT-02 | Marked "Not adopted (DEC-31.1)". Text kept as history, with a note | DEC-31.1 |
